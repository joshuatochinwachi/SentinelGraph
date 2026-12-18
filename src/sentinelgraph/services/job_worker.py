"""Postgres-backed async job worker for on-demand wallet ingestion (T4.2)."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

from sqlalchemy import Connection, text

from sentinelgraph.config import Settings
from sentinelgraph.extract.etherscan import EtherscanClient
from sentinelgraph.extract.planner import compute_safe_to_block, ingest_wallet_feed_resumable
from sentinelgraph.load.raw_store import (
    finish_ingestion_run,
    start_ingestion_run,
)
from sentinelgraph.services.risk_service import compute_and_store_r04_score
from sentinelgraph.transform.tx_normalizer import (
    detect_address_kinds,
    normalize_internal_txs,
    normalize_normal_txs,
    normalize_token_transfers,
)


def process_next_queued_job(
    conn: Connection,
    settings: Settings,
    *,
    progress_cb: Callable[[str, dict[str, Any]], None] | None = None,
) -> dict[str, Any] | None:
    """Claim and execute the oldest QUEUED job in ops.jobs."""
    row = conn.execute(
        text(
            """
            SELECT job_id, job_type, chain_id, address, params
            FROM ops.jobs
            WHERE status = 'QUEUED'
            ORDER BY created_at ASC
            LIMIT 1
            FOR UPDATE SKIP LOCKED
            """
        )
    ).fetchone()
    if row is None:
        return None

    job_id = str(row[0])
    job_type = str(row[1])
    chain_id = int(row[2] or settings.default_chain_id)
    address = str(row[3] or "").lower()
    raw_params = row[4] if isinstance(row[4], dict) else {}
    days = int(raw_params.get("days", 180) or 180)

    def _emit(percent: int, stage: str, label: str, records_fetched: int = 0) -> None:
        if progress_cb is not None:
            progress_cb(
                job_id,
                {
                    "percent": percent,
                    "stage": stage,
                    "label": label,
                    "records_fetched": records_fetched,
                },
            )

    conn.execute(
        text("UPDATE ops.jobs SET status = 'RUNNING', started_at = now() WHERE job_id = :jid"),
        {"jid": job_id},
    )
    _emit(5, "INIT", "Initializing Etherscan V2 client...")

    try:
        if job_type == "WALLET_INGEST" and address:
            with EtherscanClient(
                api_key=settings.etherscan_api_key,
                base_url=settings.etherscan_base_url,
                rps=settings.etherscan_rps,
                daily_budget=settings.daily_call_budget,
            ) as client:
                _emit(12, "LATEST_BLOCK", "Resolving latest finalized Ethereum block...")
                latest = client.fetch_latest_block(chain_id)
                safe_to = compute_safe_to_block(latest, settings.finality_buffer_blocks)
                from_blk = 0 if days >= 365 else max(0, safe_to - (days * 7200))
                run_id = start_ingestion_run(conn, "WALLET_INGEST", {"job_id": job_id})
                stats: dict[str, Any] = {}
                total_fetched = 0
                feed_stages = (
                    ("TX", 20, "FETCH_TX", "Extracting normal ETH transactions..."),
                    ("INTERNAL", 40, "FETCH_INTERNAL", "Extracting internal contract transfers..."),
                    ("TOKEN_TRANSFER", 60, "FETCH_TOKEN", "Extracting ERC-20 token transfers..."),
                )
                for rtype, pct, stg, lbl in feed_stages:
                    _emit(pct, stg, lbl, total_fetched)
                    res = ingest_wallet_feed_resumable(
                        conn,
                        client=client,
                        run_id=run_id,
                        address=address,
                        record_type=rtype,
                        target_from_block=from_blk,
                        target_to_block=safe_to,
                        chain_id=chain_id,
                        page_size=1000,
                        max_records_per_wallet=min(2000, settings.max_records_per_wallet),
                    )
                    stats[rtype] = res
                    total_fetched += int(res.get("fetched", 0))
                _emit(
                    75,
                    "NORMALIZE",
                    "Transforming & loading movements into PostgreSQL...",
                    total_fetched,
                )
                normalize_normal_txs(
                    conn, chain_id=chain_id, watched_address=address, run_id=run_id
                )
                normalize_internal_txs(
                    conn, chain_id=chain_id, watched_address=address, run_id=run_id
                )
                normalize_token_transfers(
                    conn, chain_id=chain_id, watched_address=address, run_id=run_id
                )
                _emit(
                    86,
                    "CLASSIFY",
                    "Classifying address kind (User Wallet / Smart Contract)...",
                    total_fetched,
                )
                detect_address_kinds(conn, client=None, chain_id=chain_id)
                finish_ingestion_run(conn, run_id, "SUCCEEDED", stats)
            _emit(93, "SCORE", "Computing deterministic risk rules R-01..R-08...", total_fetched)
            compute_and_store_r04_score(
                conn,
                address=address,
                ruleset_path=Path(settings.ruleset_path),
                chain_id=chain_id,
                window_days=min(365, max(90, days)),
            )
            _emit(100, "DONE", "Ingestion & scoring complete", total_fetched)
            final_prog = {
                **stats,
                "percent": 100,
                "stage": "DONE",
                "label": "Ingestion & scoring complete",
                "records_fetched": total_fetched,
            }
            conn.execute(
                text(
                    """
                    UPDATE ops.jobs
                    SET status = 'SUCCEEDED', progress = CAST(:prog AS jsonb), finished_at = now()
                    WHERE job_id = :jid
                    """
                ),
                {"jid": job_id, "prog": json.dumps(final_prog)},
            )
        else:
            conn.execute(
                text(
                    """
                    UPDATE ops.jobs
                    SET status = 'FAILED', error = 'Unsupported job type', finished_at = now()
                    WHERE job_id = :jid
                    """
                ),
                {"jid": job_id},
            )
        return {"job_id": job_id, "status": "SUCCEEDED"}
    except Exception as exc:
        conn.execute(
            text(
                """
                UPDATE ops.jobs
                SET status = 'FAILED', error = :err, finished_at = now()
                WHERE job_id = :jid
                """
            ),
            {"jid": job_id, "err": str(exc)[:500]},
        )
        return {"job_id": job_id, "status": "FAILED", "error": str(exc)}

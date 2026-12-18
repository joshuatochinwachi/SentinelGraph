"""Automatic background watchlist refresh and DQ check runner."""

from __future__ import annotations

import tempfile
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import yaml
from sqlalchemy import text

from sentinelgraph.config import Settings
from sentinelgraph.db import create_db_engine
from sentinelgraph.dq.checks import run_dq_checks
from sentinelgraph.extract.etherscan import EtherscanClient
from sentinelgraph.extract.ofac import download_ofac_xml, parse_ofac_xml
from sentinelgraph.extract.planner import compute_safe_to_block, ingest_wallet_feed_resumable
from sentinelgraph.load.ofac_loader import load_ofac_snapshot
from sentinelgraph.load.raw_store import finish_ingestion_run, start_ingestion_run
from sentinelgraph.logging_config import get_logger
from sentinelgraph.services.risk_service import compute_and_store_r04_score
from sentinelgraph.transform.tx_normalizer import (
    detect_address_kinds,
    normalize_address,
    normalize_internal_txs,
    normalize_normal_txs,
    normalize_token_transfers,
)

logger = get_logger("sentinelgraph.refresh")


def ensure_initial_dq(settings: Settings) -> None:
    """Populate ops.dq_results on startup if empty."""
    engine = create_db_engine(settings.database_url)
    with engine.begin() as conn:
        cnt = int(conn.execute(text("SELECT count(*) FROM ops.dq_results")).scalar_one())
        if cnt == 0:
            res = run_dq_checks(conn)
            logger.info("dq.startup.seeded", total=len(res))


def refresh_watchlist_if_stale(
    settings: Settings,
    *,
    watchlist_path: Path = Path("config/watchlist.yaml"),
    block_lookback: int = 200000,
) -> dict[str, Any]:
    """Refresh watchlist wallets, run DQ checks, and re-score if older than auto_refresh_hours."""
    if not settings.etherscan_api_key.strip():
        return {"skipped": True, "reason": "no_etherscan_key"}
    if not watchlist_path.exists():
        return {"skipped": True, "reason": "no_watchlist_file"}

    engine = create_db_engine(settings.database_url)
    with engine.connect() as conn:
        latest_cov = conn.execute(
            text("SELECT max(recorded_at) FROM ops.wallet_ingestion_coverage")
        ).scalar_one()

    if latest_cov is not None:
        cutoff = datetime.now(UTC) - timedelta(hours=settings.auto_refresh_hours)
        if latest_cov.tzinfo is None:
            latest_cov = latest_cov.replace(tzinfo=UTC)
        if latest_cov > cutoff:
            return {
                "skipped": True,
                "reason": "fresh",
                "latest_coverage_at": latest_cov.isoformat(),
            }

    data = yaml.safe_load(watchlist_path.read_text(encoding="utf-8")) or {}
    items = data.get("watchlist", [])
    refreshed = 0

    with EtherscanClient(
        api_key=settings.etherscan_api_key,
        base_url=settings.etherscan_base_url,
        rps=settings.etherscan_rps,
        daily_budget=settings.daily_call_budget,
    ) as client:
        latest_block = client.fetch_latest_block(settings.default_chain_id)
        safe_to = compute_safe_to_block(latest_block, settings.finality_buffer_blocks)

        for item in items:
            addr = normalize_address(str(item["address"]))
            if not addr:
                continue
            is_hv = item.get("entity_class") == "HIGH_VOLUME_ENTITY"
            is_ofac = "ofac" in str(item.get("group", "")).lower()
            max_cap = 200 if is_hv else (500 if is_ofac else 5000)
            wallet_from = 0 if is_ofac else max(0, safe_to - (2000 if is_hv else block_lookback))
            with engine.begin() as conn:
                run_id = start_ingestion_run(conn, "WATCHLIST_REFRESH", {"wallet": addr})
                for rtype in ("TX", "INTERNAL", "TOKEN_TRANSFER"):
                    ingest_wallet_feed_resumable(
                        conn,
                        client=client,
                        run_id=run_id,
                        address=addr,
                        record_type=rtype,
                        target_from_block=wallet_from,
                        target_to_block=safe_to,
                        chain_id=settings.default_chain_id,
                        page_size=100,
                        max_records_per_wallet=max_cap,
                    )
                normalize_normal_txs(
                    conn,
                    chain_id=settings.default_chain_id,
                    watched_address=addr,
                    run_id=run_id,
                )
                normalize_internal_txs(
                    conn,
                    chain_id=settings.default_chain_id,
                    watched_address=addr,
                    run_id=run_id,
                )
                normalize_token_transfers(
                    conn,
                    chain_id=settings.default_chain_id,
                    watched_address=addr,
                    run_id=run_id,
                )
                detect_address_kinds(conn, client=None, chain_id=settings.default_chain_id)
                if is_hv:
                    conn.execute(
                        text(
                            """
                            UPDATE core.addresses
                            SET entity_class = 'HIGH_VOLUME_ENTITY', is_watched = TRUE
                            WHERE chain_id = :cid AND address = :addr
                            """
                        ),
                        {"cid": settings.default_chain_id, "addr": addr},
                    )
                compute_and_store_r04_score(
                    conn,
                    address=addr,
                    ruleset_path=Path(settings.ruleset_path),
                    chain_id=settings.default_chain_id,
                    window_days=settings.default_window_days,
                )
                finish_ingestion_run(conn, run_id, "SUCCEEDED", {"wallet": addr})
                refreshed += 1

    with engine.begin() as conn:
        run_dq_checks(conn)

    tmp_file: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".xml", delete=False) as tf:
            tmp_file = Path(tf.name)
        download_ofac_xml(settings.ofac_sdn_url, tmp_file)
        snap = parse_ofac_xml(tmp_file)
        with engine.begin() as conn:
            ofac_res = load_ofac_snapshot(conn, snap, settings.ofac_sdn_url)
        logger.info("ofac.refresh.checked", **ofac_res)
    except Exception as exc:
        logger.warning("ofac.refresh.failed", error=str(exc))
    finally:
        if tmp_file is not None:
            tmp_file.unlink(missing_ok=True)

    logger.info("watchlist.refresh.complete", refreshed=refreshed, safe_to_block=safe_to)
    return {"skipped": False, "refreshed": refreshed, "safe_to_block": safe_to}

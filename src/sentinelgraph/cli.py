"""SentinelGraph CLI entrypoint."""

from __future__ import annotations

import json
from pathlib import Path

import typer
import yaml

from sentinelgraph import __version__
from sentinelgraph.config import get_settings
from sentinelgraph.db import create_db_engine
from sentinelgraph.dq.checks import run_dq_checks
from sentinelgraph.ingest.etherscan import EtherscanClient
from sentinelgraph.ingest.ofac import download_ofac_xml, load_ofac_snapshot, parse_ofac_xml
from sentinelgraph.ingest.planner import compute_safe_to_block, ingest_wallet_feed_resumable
from sentinelgraph.ingest.raw_store import (
    finish_ingestion_run,
    insert_raw_records,
    record_api_fetch,
    record_wallet_coverage,
    start_ingestion_run,
)
from sentinelgraph.normalize.rebuild import rebuild_core_from_raw
from sentinelgraph.normalize.tx_normalizer import (
    detect_address_kinds,
    normalize_address,
    normalize_internal_txs,
    normalize_normal_txs,
    normalize_token_transfers,
)
from sentinelgraph.services.risk_service import compute_and_store_r04_score

app = typer.Typer(name="sg", help="SentinelGraph data engineering and intelligence CLI.")


@app.command()
def version() -> None:
    """Print the SentinelGraph version."""
    typer.echo(f"sentinelgraph {__version__}")


@app.command("ingest-ofac")
def ingest_ofac(
    tmp_file: Path = Path("tests/fixtures/spikes/_tmp_cli_sdn.xml"),
) -> None:
    """Download, parse, and load the OFAC SDN digital currency snapshot."""
    settings = get_settings()
    typer.echo("Downloading OFAC SDN_ADVANCED.XML...")
    download_ofac_xml(settings.ofac_sdn_url, tmp_file)
    try:
        parsed = parse_ofac_xml(tmp_file)
    finally:
        tmp_file.unlink(missing_ok=True)

    engine = create_db_engine(settings.database_url)
    with engine.begin() as conn:
        res = load_ofac_snapshot(conn, parsed, settings.ofac_sdn_url)
    typer.echo(json.dumps(res, indent=2))


@app.command("ingest-wallet")
def ingest_wallet(
    address: str,
    offset: int = 100,
) -> None:
    """Ingest normal transactions for a wallet (Phase 1 walking skeleton)."""
    addr = normalize_address(address)
    if addr is None:
        raise typer.BadParameter(f"Invalid EVM address: {address}")

    settings = get_settings()
    engine = create_db_engine(settings.database_url)

    with (
        EtherscanClient(
            api_key=settings.etherscan_api_key,
            base_url=settings.etherscan_base_url,
            rps=settings.etherscan_rps,
            daily_budget=settings.daily_call_budget,
        ) as client,
        engine.begin() as conn,
    ):
        run_id = start_ingestion_run(conn, "BACKFILL", {"wallet": addr, "offset": offset})
        page_res = client.fetch_normal_txs(
            addr,
            chain_id=settings.default_chain_id,
            offset=offset,
            sort="desc",
        )
        fetch_id = record_api_fetch(
            conn,
            run_id=run_id,
            provider="ETHERSCAN",
            endpoint="txlist",
            chain_id=settings.default_chain_id,
            request_params=page_res.redacted_params,
            http_status=page_res.http_status,
            provider_status=page_res.provider_status,
            record_count=len(page_res.records),
            response_sha256=page_res.response_sha256,
            duration_ms=page_res.duration_ms,
        )
        raw_pairs = [(str(r["hash"]).lower(), r) for r in page_res.records if r.get("hash")]
        inserted = insert_raw_records(
            conn,
            fetch_id=fetch_id,
            provider="ETHERSCAN",
            chain_id=settings.default_chain_id,
            record_type="TX",
            records=raw_pairs,
        )
        blocks = [int(r["blockNumber"]) for r in page_res.records if r.get("blockNumber")]
        from_blk = min(blocks) if blocks else 0
        to_blk = max(blocks) if blocks else 0
        record_wallet_coverage(
            conn,
            chain_id=settings.default_chain_id,
            address=addr,
            provider="ETHERSCAN",
            record_type="TX",
            from_block=from_blk,
            to_block=to_blk,
            status="COMPLETE",
            record_count=len(page_res.records),
            run_id=run_id,
        )
        norm_res = normalize_normal_txs(
            conn,
            chain_id=settings.default_chain_id,
            provider="ETHERSCAN",
            watched_address=addr,
            run_id=run_id,
        )
        stats = {"raw_inserted": inserted, **norm_res}
        finish_ingestion_run(conn, run_id, "SUCCEEDED", stats)
        typer.echo(json.dumps({"wallet": addr, **stats}, indent=2))


@app.command("score")
def score_wallet(
    address: str,
    window_days: int = 90,
) -> None:
    """Run Phase 1 R-04 scoring for an ingested wallet."""
    addr = normalize_address(address)
    if addr is None:
        raise typer.BadParameter(f"Invalid EVM address: {address}")
    settings = get_settings()
    engine = create_db_engine(settings.database_url)
    with engine.begin() as conn:
        res = compute_and_store_r04_score(
            conn,
            address=addr,
            ruleset_path=Path(settings.ruleset_path),
            chain_id=settings.default_chain_id,
            window_days=window_days,
        )
    typer.echo(
        json.dumps(
            {
                "address": res.address,
                "band": res.band,
                "score": str(res.score) if res.score is not None else None,
                "findings": len(res.findings),
                "output_hash": res.output_hash,
            },
            indent=2,
        )
    )


@app.command("dq")
def dq_run() -> None:
    """Run DQ-01 to DQ-12 checks and persist results to ops.dq_results."""
    settings = get_settings()
    engine = create_db_engine(settings.database_url)
    with engine.begin() as conn:
        results = run_dq_checks(conn, freshness_hours=settings.freshness_hours)
    summary = [{"check": r.check_name, "status": r.status, "observed": r.observed} for r in results]
    typer.echo(json.dumps(summary, indent=2))


@app.command("rebuild")
def rebuild_cmd() -> None:
    """Rebuild core transfer tables deterministically from raw.provider_records (AC-ING-07)."""
    settings = get_settings()
    engine = create_db_engine(settings.database_url)
    with engine.begin() as conn:
        summary = rebuild_core_from_raw(conn, chain_id=settings.default_chain_id)
    typer.echo(json.dumps(summary, indent=2))


@app.command("ingest-watchlist")
def ingest_watchlist_cmd(
    watchlist_path: Path = Path("config/watchlist.yaml"),
    block_lookback: int = 100000,
    page_size: int = 1000,
) -> None:
    """Ingest all 3 feeds (TX, INTERNAL, TOKEN_TRANSFER) for watchlist wallets."""
    settings = get_settings()
    data = yaml.safe_load(watchlist_path.read_text(encoding="utf-8")) or {}
    items = data.get("watchlist", [])
    engine = create_db_engine(settings.database_url)

    with EtherscanClient(
        api_key=settings.etherscan_api_key,
        base_url=settings.etherscan_base_url,
        rps=settings.etherscan_rps,
        daily_budget=settings.daily_call_budget,
    ) as client:
        latest_block = client.fetch_latest_block(settings.default_chain_id)
        safe_to = compute_safe_to_block(latest_block, settings.finality_buffer_blocks)

        out: list[dict[str, object]] = []
        for idx, item in enumerate(items, start=1):
            addr = normalize_address(str(item["address"]))
            if not addr:
                continue
            is_hv = item.get("entity_class") == "HIGH_VOLUME_ENTITY"
            is_ofac = "ofac" in str(item.get("group", "")).lower()
            max_cap = 200 if is_hv else (500 if is_ofac else 5000)
            wallet_from = (
                0
                if is_ofac
                else max(0, safe_to - (2000 if is_hv else block_lookback))
            )
            typer.echo(f"[{idx}/{len(items)}] Ingesting {addr} ({item.get('group', '')})...")
            with engine.begin() as conn:
                run_id = start_ingestion_run(conn, "BACKFILL", {"wallet": addr})
                feed_stats = {}
                for rtype in ("TX", "INTERNAL", "TOKEN_TRANSFER"):
                    feed_stats[rtype] = ingest_wallet_feed_resumable(
                        conn,
                        client=client,
                        run_id=run_id,
                        address=addr,
                        record_type=rtype,
                        target_from_block=wallet_from,
                        target_to_block=safe_to,
                        chain_id=settings.default_chain_id,
                        page_size=page_size,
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
                if item.get("entity_class") == "HIGH_VOLUME_ENTITY":
                    from sqlalchemy import text as sa_text

                    conn.execute(
                        sa_text(
                            """
                            UPDATE core.addresses
                            SET entity_class = 'HIGH_VOLUME_ENTITY', is_watched = TRUE
                            WHERE chain_id = :cid AND address = :addr
                            """
                        ),
                        {"cid": settings.default_chain_id, "addr": addr},
                    )
                finish_ingestion_run(conn, run_id, "SUCCEEDED", feed_stats)
                out.append({"address": addr, "feeds": feed_stats})
    typer.echo(json.dumps({"safe_to_block": safe_to, "wallets": len(out)}, indent=2))


@app.command("calibrate")
def calibrate_cmd(
    watchlist_path: Path = Path("config/watchlist.yaml"),
    window_days: int = 90,
) -> None:
    """Score all watchlist wallets and print rule hit-rate calibration table (T3.7)."""
    settings = get_settings()
    data = yaml.safe_load(watchlist_path.read_text(encoding="utf-8")) or {}
    items = data.get("watchlist", [])
    engine = create_db_engine(settings.database_url)
    rows: list[dict[str, object]] = []
    with engine.begin() as conn:
        for item in items:
            addr = normalize_address(str(item["address"]))
            if not addr:
                continue
            res = compute_and_store_r04_score(
                conn,
                address=addr,
                ruleset_path=Path(settings.ruleset_path),
                chain_id=settings.default_chain_id,
                window_days=window_days,
            )
            rows.append(
                {
                    "address": addr,
                    "group": item.get("group", ""),
                    "band": res.band,
                    "score": str(res.score) if res.score is not None else None,
                    "movements": res.movement_count,
                    "rules_fired": [f.rule_id for f in res.findings],
                }
            )
    typer.echo(json.dumps(rows, indent=2))

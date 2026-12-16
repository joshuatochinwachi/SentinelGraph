"""Integration tests for Phase 2 internal & token transfer normalisation."""

from __future__ import annotations

import json
from pathlib import Path

from sqlalchemy import text

from sentinelgraph.db import assert_safe_test_db, create_db_engine
from sentinelgraph.ingest.etherscan import compute_token_transfer_keys
from sentinelgraph.ingest.raw_store import (
    finish_ingestion_run,
    insert_raw_records,
    record_api_fetch,
    start_ingestion_run,
)
from sentinelgraph.normalize.tx_normalizer import (
    normalize_internal_txs,
    normalize_token_transfers,
)

SPIKE_DIR = Path(__file__).resolve().parents[1] / "fixtures" / "spikes"


def test_normalize_internal_and_token_transfers_idempotent() -> None:
    """T2.1 / AC-ING-04: internal and token transfers normalise idempotently with assets."""
    assert_safe_test_db()
    engine = create_db_engine()

    internal_payload = json.loads(
        (SPIKE_DIR / "etherscan_ofac_tornado_router_txlistinternal.json").read_text(
            encoding="utf-8"
        )
    )
    token_payload = json.loads(
        (SPIKE_DIR / "etherscan_high_volume_vitalik_tokentx.json").read_text(encoding="utf-8")
    )

    internal_pairs = [
        (f"{r['hash'].lower()}:{r['traceId']}", r) for r in internal_payload["result"]
    ]
    token_pairs = compute_token_transfer_keys(token_payload["result"], chain_id=1)

    with engine.begin() as conn:
        run_id = start_ingestion_run(conn, "BACKFILL", {"test": "p2_feeds"})
        f_int = record_api_fetch(
            conn,
            run_id=run_id,
            provider="ETHERSCAN",
            endpoint="txlistinternal",
            chain_id=1,
            request_params={"apikey": "***REDACTED***"},
            http_status=200,
            provider_status="1",
            record_count=len(internal_pairs),
            response_sha256="int_sha",
            duration_ms=50,
        )
        f_tok = record_api_fetch(
            conn,
            run_id=run_id,
            provider="ETHERSCAN",
            endpoint="tokentx",
            chain_id=1,
            request_params={"apikey": "***REDACTED***"},
            http_status=200,
            provider_status="1",
            record_count=len(token_pairs),
            response_sha256="tok_sha",
            duration_ms=50,
        )

        insert_raw_records(
            conn,
            fetch_id=f_int,
            provider="ETHERSCAN",
            chain_id=1,
            record_type="INTERNAL",
            records=internal_pairs,
        )
        insert_raw_records(
            conn,
            fetch_id=f_tok,
            provider="ETHERSCAN",
            chain_id=1,
            record_type="TOKEN_TRANSFER",
            records=token_pairs,
        )

        ri1 = normalize_internal_txs(conn, run_id=run_id)
        ri2 = normalize_internal_txs(conn, run_id=run_id)
        rt1 = normalize_token_transfers(conn, run_id=run_id)
        rt2 = normalize_token_transfers(conn, run_id=run_id)

        assert ri1["rejected"] == 0
        assert rt1["rejected"] == 0
        assert ri1["upserted"] == ri2["upserted"]
        assert rt1["upserted"] == rt2["upserted"]

        int_cnt = conn.execute(text("SELECT count(*) FROM core.internal_transfers")).scalar_one()
        tok_cnt = conn.execute(text("SELECT count(*) FROM core.token_transfers")).scalar_one()
        assert int_cnt >= len(internal_pairs)
        assert tok_cnt >= len(token_pairs)

        finish_ingestion_run(conn, run_id, "SUCCEEDED", {"int": ri1, "tok": rt1})

        # Clean up test rows
        conn.execute(text("DELETE FROM core.token_transfers WHERE chain_id = 1"))
        conn.execute(text("DELETE FROM core.internal_transfers WHERE chain_id = 1"))
        conn.execute(text("DELETE FROM core.assets WHERE chain_id = 1"))
        conn.execute(text("DELETE FROM core.addresses WHERE chain_id = 1"))
        conn.execute(
            text("DELETE FROM raw.provider_records WHERE fetch_id IN (:f1, :f2)"),
            {"f1": f_int, "f2": f_tok},
        )
        conn.execute(
            text("DELETE FROM raw.api_fetches WHERE fetch_id IN (:f1, :f2)"),
            {"f1": f_int, "f2": f_tok},
        )
        conn.execute(text("DELETE FROM ops.ingestion_runs WHERE run_id = :r"), {"r": str(run_id)})

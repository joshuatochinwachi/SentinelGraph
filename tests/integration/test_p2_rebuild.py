"""Integration test for AC-ING-07: sg rebuild reproduces core identically from raw."""

from __future__ import annotations

import json
from pathlib import Path

from sqlalchemy import text

from sentinelgraph.db import assert_safe_test_db, create_db_engine
from sentinelgraph.ingest.etherscan import compute_token_transfer_keys
from sentinelgraph.ingest.raw_store import insert_raw_records, record_api_fetch, start_ingestion_run
from sentinelgraph.normalize.rebuild import rebuild_core_from_raw

SPIKE_DIR = Path(__file__).resolve().parents[1] / "fixtures" / "spikes"


def test_rebuild_core_from_raw_identical_counts() -> None:
    """AC-ING-07: rebuild_core_from_raw reproduces identical core counts from raw."""
    assert_safe_test_db()
    engine = create_db_engine()

    tx_payload = json.loads(
        (SPIKE_DIR / "etherscan_ofac_tornado_router_txlist.json").read_text(encoding="utf-8")
    )
    tok_payload = json.loads(
        (SPIKE_DIR / "etherscan_high_volume_vitalik_tokentx.json").read_text(encoding="utf-8")
    )

    tx_pairs = [(r["hash"].lower(), r) for r in tx_payload["result"]]
    tok_pairs = compute_token_transfer_keys(tok_payload["result"], chain_id=1)

    with engine.begin() as conn:
        run_id = start_ingestion_run(conn, "BACKFILL", {"test": "rebuild"})
        f1 = record_api_fetch(
            conn,
            run_id=run_id,
            provider="ETHERSCAN",
            endpoint="txlist",
            chain_id=1,
            request_params={"apikey": "***REDACTED***"},
            http_status=200,
            provider_status="1",
            record_count=len(tx_pairs),
            response_sha256="txsha",
            duration_ms=10,
        )
        f2 = record_api_fetch(
            conn,
            run_id=run_id,
            provider="ETHERSCAN",
            endpoint="tokentx",
            chain_id=1,
            request_params={"apikey": "***REDACTED***"},
            http_status=200,
            provider_status="1",
            record_count=len(tok_pairs),
            response_sha256="toksha",
            duration_ms=10,
        )
        insert_raw_records(
            conn,
            fetch_id=f1,
            provider="ETHERSCAN",
            chain_id=1,
            record_type="TX",
            records=tx_pairs,
        )
        insert_raw_records(
            conn,
            fetch_id=f2,
            provider="ETHERSCAN",
            chain_id=1,
            record_type="TOKEN_TRANSFER",
            records=tok_pairs,
        )

        r1 = rebuild_core_from_raw(conn, chain_id=1)
        c1_tx = int(conn.execute(text("SELECT count(*) FROM core.transactions")).scalar_one())
        c1_tok = int(conn.execute(text("SELECT count(*) FROM core.token_transfers")).scalar_one())

        r2 = rebuild_core_from_raw(conn, chain_id=1)
        c2_tx = int(conn.execute(text("SELECT count(*) FROM core.transactions")).scalar_one())
        c2_tok = int(conn.execute(text("SELECT count(*) FROM core.token_transfers")).scalar_one())

        assert r1["transactions"] == r2["transactions"]
        assert r1["token_transfers"] == r2["token_transfers"]
        assert c1_tx == c2_tx == len(tx_pairs)
        assert c1_tok == c2_tok == len(tok_pairs)

        # Clean up
        conn.execute(text("DELETE FROM core.token_transfers WHERE chain_id = 1"))
        conn.execute(text("DELETE FROM core.transactions WHERE chain_id = 1"))
        conn.execute(text("DELETE FROM core.assets WHERE chain_id = 1"))
        conn.execute(text("DELETE FROM core.addresses WHERE chain_id = 1"))
        conn.execute(
            text("DELETE FROM raw.provider_records WHERE fetch_id IN (:f1, :f2)"),
            {"f1": f1, "f2": f2},
        )
        conn.execute(
            text("DELETE FROM raw.api_fetches WHERE fetch_id IN (:f1, :f2)"),
            {"f1": f1, "f2": f2},
        )
        conn.execute(text("DELETE FROM ops.ingestion_runs WHERE run_id = :r"), {"r": str(run_id)})

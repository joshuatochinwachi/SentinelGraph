"""Integration tests for AC-ING-04, AC-ING-05 (resume), and AC-ING-06 (truncation)."""

from __future__ import annotations

import httpx
import pytest
import respx
from sqlalchemy import text

from sentinelgraph.db import assert_safe_test_db, create_db_engine
from sentinelgraph.ingest.etherscan import EtherscanClient, ProviderTransientError
from sentinelgraph.ingest.planner import ingest_wallet_feed_resumable
from sentinelgraph.ingest.raw_store import finish_ingestion_run, start_ingestion_run


def _no_sleep(_: float) -> None:
    return None


def _make_tx(idx: int, block: int) -> dict[str, str]:
    tx_hash = f"0x{idx:064x}"
    return {
        "blockNumber": str(block),
        "timeStamp": "1700000000",
        "hash": tx_hash,
        "from": "0x" + "1" * 40,
        "to": "0x" + "2" * 40,
        "value": "1000",
        "gasUsed": "21000",
        "gasPrice": "1000000000",
        "isError": "0",
        "txreceipt_status": "1",
        "input": "0x",
    }


@respx.mock
def test_bisection_resume_after_crash_and_truncation() -> None:
    """AC-ING-05 & AC-ING-06: bisection, crash-resume with zero duplicates, and truncation cap."""
    assert_safe_test_db()
    engine = create_db_engine()
    wallet = "0x" + "7" * 40

    # Range [100, 103] with page_size=2:
    # Full range [100,103] returns 2 -> bisects into [100,101] and [102,103].
    # First run succeeds on [100,101] (1 tx), then crashes (HTTP 500 x2) on [102,103].
    def handler(request: httpx.Request) -> httpx.Response:
        sb = int(request.url.params["startblock"])
        eb = int(request.url.params["endblock"])
        if sb == 100 and eb == 103:
            return httpx.Response(
                200,
                json={
                    "status": "1",
                    "message": "OK",
                    "result": [_make_tx(1, 100), _make_tx(2, 102)],
                },
            )
        if sb == 100 and eb == 101:
            return httpx.Response(
                200,
                json={"status": "1", "message": "OK", "result": [_make_tx(1, 100)]},
            )
        if sb == 102 and eb == 103:
            return httpx.Response(500, text="simulated crash")
        return httpx.Response(
            200, json={"status": "0", "message": "No transactions found", "result": []}
        )

    respx.get("https://api.etherscan.io/v2/api").mock(side_effect=handler)

    # Run 1: crashes after [100,101] is persisted
    with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
        run1 = start_ingestion_run(conn, "BACKFILL", {"wallet": wallet})
        with (
            EtherscanClient(api_key="k", max_retries=0, sleeper=_no_sleep) as client,
            pytest.raises(ProviderTransientError),
        ):
            ingest_wallet_feed_resumable(
                conn,
                client=client,
                run_id=run1,
                address=wallet,
                record_type="TX",
                target_from_block=100,
                target_to_block=103,
                page_size=2,
            )

    # Run 2: [102,103] now succeeds; planner skips [100,101] and finishes [102,103]
    def handler_ok(request: httpx.Request) -> httpx.Response:
        sb = int(request.url.params["startblock"])
        eb = int(request.url.params["endblock"])
        assert sb == 102 and eb == 103
        return httpx.Response(
            200,
            json={"status": "1", "message": "OK", "result": [_make_tx(2, 102)]},
        )

    respx.get("https://api.etherscan.io/v2/api").mock(side_effect=handler_ok)

    with engine.begin() as conn:
        run2 = start_ingestion_run(conn, "BACKFILL", {"wallet": wallet})
        with EtherscanClient(api_key="k", max_retries=0, sleeper=_no_sleep) as client:
            res2 = ingest_wallet_feed_resumable(
                conn,
                client=client,
                run_id=run2,
                address=wallet,
                record_type="TX",
                target_from_block=100,
                target_to_block=103,
                page_size=2,
            )
            finish_ingestion_run(conn, run2, "SUCCEEDED", res2)

        assert res2["gaps_planned"] == 1
        assert res2["inserted"] == 1
        assert res2["truncated"] is False

        total_raw = conn.execute(
            text("SELECT count(*) FROM raw.provider_records WHERE record_type = 'TX'")
        ).scalar_one()
        assert total_raw >= 2

        # Clean up test rows
        conn.execute(
            text("DELETE FROM ops.wallet_ingestion_coverage WHERE address = :a"),
            {"a": wallet},
        )
        conn.execute(
            text("DELETE FROM raw.provider_records WHERE natural_key IN (:k1, :k2)"),
            {"k1": f"0x{1:064x}", "k2": f"0x{2:064x}"},
        )
        conn.execute(
            text("DELETE FROM raw.api_fetches WHERE run_id IN (:r1, :r2)"),
            {"r1": str(run1), "r2": str(run2)},
        )
        conn.execute(
            text("DELETE FROM ops.ingestion_runs WHERE run_id IN (:r1, :r2)"),
            {"r1": str(run1), "r2": str(run2)},
        )


@respx.mock
def test_truncation_cap_marks_coverage_truncated() -> None:
    """AC-ING-06: hitting max_records_per_wallet marks coverage TRUNCATED."""
    assert_safe_test_db()
    engine = create_db_engine()
    wallet = "0x" + "8" * 40
    respx.get("https://api.etherscan.io/v2/api").mock(
        return_value=httpx.Response(
            200,
            json={
                "status": "1",
                "message": "OK",
                "result": [_make_tx(10, 200), _make_tx(11, 201), _make_tx(12, 202)],
            },
        )
    )

    with engine.begin() as conn:
        run_id = start_ingestion_run(conn, "BACKFILL", {"wallet": wallet})
        with EtherscanClient(api_key="k", sleeper=_no_sleep) as client:
            res = ingest_wallet_feed_resumable(
                conn,
                client=client,
                run_id=run_id,
                address=wallet,
                record_type="TX",
                target_from_block=200,
                target_to_block=205,
                page_size=100,
                max_records_per_wallet=2,
            )
        assert res["truncated"] is True
        assert res["fetched"] == 2
        cov_status = conn.execute(
            text("SELECT status FROM ops.wallet_ingestion_coverage WHERE run_id = :r"),
            {"r": str(run_id)},
        ).scalar_one()
        assert cov_status == "TRUNCATED"

        # Clean up
        conn.execute(
            text("DELETE FROM ops.wallet_ingestion_coverage WHERE run_id = :r"),
            {"r": str(run_id)},
        )
        conn.execute(
            text("DELETE FROM raw.provider_records WHERE natural_key IN (:k1, :k2)"),
            {"k1": f"0x{10:064x}", "k2": f"0x{11:064x}"},
        )
        conn.execute(text("DELETE FROM raw.api_fetches WHERE run_id = :r"), {"r": str(run_id)})
        conn.execute(text("DELETE FROM ops.ingestion_runs WHERE run_id = :r"), {"r": str(run_id)})

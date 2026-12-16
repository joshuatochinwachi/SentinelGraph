"""Integration tests for DQ-01..DQ-12 (AC-DQ-01, AC-DQ-02) and AC-DBT-03."""

from __future__ import annotations

from sqlalchemy import text

from sentinelgraph.db import assert_safe_test_db, create_db_engine
from sentinelgraph.dq.checks import run_dq_checks


def test_dq_suite_writes_results_and_catches_corrupt_stablecoin() -> None:
    """AC-DQ-01 & AC-DQ-02: run_dq_checks persists 12 checks and FAILS on corrupt stablecoin."""
    assert_safe_test_db()
    engine = create_db_engine()

    with engine.begin() as conn:
        # Deliberately insert a corrupted stablecoin (decimals=NULL) -> DQ-12 must FAIL
        conn.execute(
            text(
                """
                INSERT INTO core.chains (
                  chain_id, name, native_symbol, native_decimals, explorer_tx_url
                )
                VALUES (1, 'Ethereum Mainnet', 'ETH', 18, 'https://etherscan.io/tx/{tx_hash}')
                ON CONFLICT (chain_id) DO NOTHING
                """
            )
        )
        asset_id = conn.execute(
            text(
                """
                INSERT INTO core.assets (
                  chain_id, asset_type, contract_address, is_stablecoin, decimals
                )
                VALUES (1, 'ERC20', '0x0000000000000000000000000000000000000099', TRUE, NULL)
                RETURNING asset_id
                """
            )
        ).scalar_one()

        results = run_dq_checks(conn)
        assert len(results) == 12
        by_name = {r.check_name: r for r in results}
        assert by_name["DQ-12_stablecoin_decimals"].status == "FAIL"
        assert by_name["DQ-08_ofac_snapshot_present"].status == "FAIL"

        persisted = conn.execute(text("SELECT count(*) FROM ops.dq_results")).scalar_one()
        assert int(persisted) >= 12

        # Clean up
        conn.execute(text("DELETE FROM ops.dq_results"))
        conn.execute(text("DELETE FROM core.assets WHERE asset_id = :aid"), {"aid": asset_id})

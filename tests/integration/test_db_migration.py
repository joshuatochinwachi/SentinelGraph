"""Integration tests for Alembic schema constraints and test DB safety guard."""

from __future__ import annotations

from decimal import Decimal

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from sentinelgraph.config import Settings
from sentinelgraph.db import assert_safe_test_db, create_db_engine


def test_assert_safe_test_db_rejects_non_test_env() -> None:
    cfg = Settings(
        sg_env="local",
        database_url="postgresql+psycopg://postgres:postgres@localhost:5432/sentinelgraph_test",
    )
    with pytest.raises(RuntimeError, match="SG_ENV must be 'test'"):
        assert_safe_test_db(cfg)


def test_assert_safe_test_db_rejects_non_test_database() -> None:
    cfg = Settings(
        sg_env="test",
        database_url="postgresql+psycopg://postgres:postgres@localhost:5432/sentinelgraph_dev",
    )
    with pytest.raises(RuntimeError, match="sentinelgraph_test"):
        assert_safe_test_db(cfg)


def test_uint256_roundtrip_and_check_constraints() -> None:
    """AC-DB-02 & AC-DB-03: max uint256 round trip and CHECK constraint rejection."""
    assert_safe_test_db()
    engine = create_db_engine()
    max_uint256 = Decimal(2**256 - 1)
    valid_addr = "0x" + "a" * 40
    valid_hash = "0x" + "b" * 64

    with engine.begin() as conn:
        conn.execute(
            text(
                """
                INSERT INTO core.chains (
                  chain_id, name, native_symbol, native_decimals, explorer_tx_url
                )
                VALUES (999999, 'TestNet', 'ETH', 18, 'https://etherscan.io/tx/{tx_hash}')
                ON CONFLICT (chain_id) DO NOTHING
                """
            )
        )
        conn.execute(
            text(
                """
                INSERT INTO core.transactions (
                  chain_id, tx_hash, block_number, block_time, from_address, to_address,
                  value_wei, status, source_provider
                )
                VALUES (
                  999999, :tx_hash, 1, now(), :addr, :addr,
                  :val, 'SUCCESS', 'TEST'
                )
                """
            ),
            {"tx_hash": valid_hash, "addr": valid_addr, "val": max_uint256},
        )
        stored = conn.execute(
            text(
                """
                SELECT value_wei FROM core.transactions
                WHERE chain_id = 999999 AND tx_hash = :tx_hash
                """
            ),
            {"tx_hash": valid_hash},
        ).scalar_one()
        assert Decimal(stored) == max_uint256

        # Invalid address must fail CHECK constraint
        with pytest.raises(IntegrityError), conn.begin_nested():
            conn.execute(
                text(
                    """
                    INSERT INTO core.addresses (chain_id, address)
                    VALUES (999999, 'not-an-address')
                    """
                )
            )

        # Clean up test rows
        conn.execute(
            text("DELETE FROM core.transactions WHERE chain_id = 999999 AND tx_hash = :tx_hash"),
            {"tx_hash": valid_hash},
        )
        conn.execute(text("DELETE FROM core.chains WHERE chain_id = 999999"))

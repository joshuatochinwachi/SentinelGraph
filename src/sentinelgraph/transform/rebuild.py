"""Rebuild core transfer tables deterministically from immutable raw.provider_records (T2.8)."""

from __future__ import annotations

from pathlib import Path

from sqlalchemy import Connection, text

from sentinelgraph.transform.tx_normalizer import (
    detect_address_kinds,
    normalize_internal_txs,
    normalize_normal_txs,
    normalize_token_transfers,
)


def rebuild_core_from_raw(
    conn: Connection,
    *,
    chain_id: int = 1,
    stablecoins_path: Path = Path("config/stablecoins.yaml"),
) -> dict[str, dict[str, int]]:
    """Clear derived core transfer tables and rebuild identically from raw.provider_records."""
    conn.execute(text("DELETE FROM core.token_transfers WHERE chain_id = :cid"), {"cid": chain_id})
    conn.execute(
        text("DELETE FROM core.internal_transfers WHERE chain_id = :cid"), {"cid": chain_id}
    )
    conn.execute(text("DELETE FROM core.transactions WHERE chain_id = :cid"), {"cid": chain_id})
    conn.execute(text("DELETE FROM core.assets WHERE chain_id = :cid"), {"cid": chain_id})

    tx_res = normalize_normal_txs(conn, chain_id=chain_id)
    int_res = normalize_internal_txs(conn, chain_id=chain_id)
    tok_res = normalize_token_transfers(
        conn,
        chain_id=chain_id,
        stablecoins_path=stablecoins_path,
    )
    kind_res = detect_address_kinds(conn, client=None, chain_id=chain_id)

    return {
        "transactions": tx_res,
        "internal_transfers": int_res,
        "token_transfers": tok_res,
        "address_kinds": kind_res,
    }

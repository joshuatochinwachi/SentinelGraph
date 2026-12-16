"""Normalisation and validation from raw.provider_records to core tables (T1.3)."""

from __future__ import annotations

import json
import re
import uuid
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from typing import Any

from sqlalchemy import Connection, text

ADDR_RE = re.compile(r"^0x[0-9a-f]{40}$")
TX_HASH_RE = re.compile(r"^0x[0-9a-f]{64}$")
# Strip ASCII control characters and Unicode bidirectional formatting characters
_UNSAFE_CHARS_RE = re.compile(r"[\x00-\x1f\x7f\u200e\u200f\u202a-\u202e\u2066-\u2069]")


def sanitize_untrusted_text(value: str | None, max_len: int = 64) -> str | None:
    """Strip control/bidi characters and cap length for *_untrusted fields."""
    if value is None:
        return None
    cleaned = _UNSAFE_CHARS_RE.sub("", value).strip()
    return cleaned[:max_len] if cleaned else None


def normalize_address(value: str | None) -> str | None:
    """Validate and lowercase an EVM address."""
    if not value:
        return None
    low = value.strip().lower()
    return low if ADDR_RE.match(low) else None


def normalize_tx_hash(value: str | None) -> str | None:
    """Validate and lowercase a 32-byte transaction hash."""
    if not value:
        return None
    low = value.strip().lower()
    return low if TX_HASH_RE.match(low) else None


def parse_uint256(value: Any) -> Decimal | None:
    """Parse an integer amount into exact Decimal (>= 0), never float."""
    if value is None or isinstance(value, float):
        return None
    try:
        dec = Decimal(str(value).strip())
    except InvalidOperation:
        return None
    if dec < 0 or dec != dec.to_integral_value():
        return None
    return dec


def ensure_ethereum_chain(conn: Connection) -> None:
    """Ensure Ethereum mainnet (chain_id=1) exists in core.chains."""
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


def _quarantine(
    conn: Connection,
    *,
    run_id: uuid.UUID | None,
    provider: str,
    record_type: str,
    reason: str,
    payload: dict[str, Any],
) -> None:
    conn.execute(
        text(
            """
            INSERT INTO ops.rejected_records (run_id, provider, record_type, reason, payload)
            VALUES (:run_id, :provider, :record_type, :reason, CAST(:payload AS jsonb))
            """
        ),
        {
            "run_id": str(run_id) if run_id else None,
            "provider": provider,
            "record_type": record_type,
            "reason": reason,
            "payload": json.dumps(payload),
        },
    )


def _upsert_address(
    conn: Connection,
    chain_id: int,
    address: str,
    block_number: int,
    block_time: datetime,
    is_watched: bool = False,
) -> None:
    conn.execute(
        text(
            """
            INSERT INTO core.addresses (
              chain_id, address, is_watched, first_seen_block, first_seen_at
            )
            VALUES (:chain_id, :address, :is_watched, :block_number, :block_time)
            ON CONFLICT (chain_id, address) DO UPDATE
            SET is_watched = core.addresses.is_watched OR EXCLUDED.is_watched,
                first_seen_block = LEAST(
                  COALESCE(core.addresses.first_seen_block, EXCLUDED.first_seen_block),
                  EXCLUDED.first_seen_block
                ),
                first_seen_at = LEAST(
                  COALESCE(core.addresses.first_seen_at, EXCLUDED.first_seen_at),
                  EXCLUDED.first_seen_at
                )
            """
        ),
        {
            "chain_id": chain_id,
            "address": address,
            "is_watched": is_watched,
            "block_number": block_number,
            "block_time": block_time,
        },
    )


def normalize_normal_txs(
    conn: Connection,
    *,
    chain_id: int = 1,
    provider: str = "ETHERSCAN",
    watched_address: str | None = None,
    run_id: uuid.UUID | None = None,
) -> dict[str, int]:
    """Normalise raw TX records into core.transactions and core.addresses."""
    ensure_ethereum_chain(conn)
    watched_norm = normalize_address(watched_address) if watched_address else None

    rows = conn.execute(
        text(
            """
            SELECT id, payload
            FROM raw.provider_records
            WHERE provider = :provider
              AND chain_id = :chain_id
              AND record_type = 'TX'
            ORDER BY id ASC
            """
        ),
        {"provider": provider, "chain_id": chain_id},
    ).fetchall()

    upserted = 0
    rejected = 0

    for raw_id, payload in rows:
        tx_hash = normalize_tx_hash(payload.get("hash"))
        from_addr = normalize_address(payload.get("from"))
        raw_to = payload.get("to")
        to_addr = normalize_address(raw_to) if raw_to else None
        if raw_to and to_addr is None:
            _quarantine(
                conn,
                run_id=run_id,
                provider=provider,
                record_type="TX",
                reason="invalid_to_address",
                payload=payload,
            )
            rejected += 1
            continue

        value_wei = parse_uint256(payload.get("value"))
        if tx_hash is None or from_addr is None or value_wei is None:
            _quarantine(
                conn,
                run_id=run_id,
                provider=provider,
                record_type="TX",
                reason="invalid_hash_from_or_value",
                payload=payload,
            )
            rejected += 1
            continue

        try:
            block_num = int(payload["blockNumber"])
            ts_unix = int(payload["timeStamp"])
            block_time = datetime.fromtimestamp(ts_unix, tz=UTC)
        except (KeyError, TypeError, ValueError):
            _quarantine(
                conn,
                run_id=run_id,
                provider=provider,
                record_type="TX",
                reason="invalid_block_or_timestamp",
                payload=payload,
            )
            rejected += 1
            continue

        gas_used = parse_uint256(payload.get("gasUsed"))
        gas_price = parse_uint256(payload.get("gasPrice"))
        fee_wei = gas_used * gas_price if (gas_used is not None and gas_price is not None) else None

        is_error = str(payload.get("isError", "0")) == "1"
        receipt_status = str(payload.get("txreceipt_status", ""))
        if is_error or receipt_status == "0":
            status = "FAILED"
        elif receipt_status == "1" or not is_error:
            status = "SUCCESS"
        else:
            status = "UNKNOWN"

        created_contract = normalize_address(payload.get("contractAddress"))
        is_creation = to_addr is None and created_contract is not None

        raw_input = str(payload.get("input") or "")
        has_input = raw_input not in ("", "0x")
        method_id_raw = str(payload.get("methodId") or "").strip().lower()
        method_id = method_id_raw if re.match(r"^0x[0-9a-f]{8}$", method_id_raw) else None
        func_untrusted = sanitize_untrusted_text(payload.get("functionName"), max_len=128)
        tx_index = int(payload["transactionIndex"]) if payload.get("transactionIndex") else None

        _upsert_address(
            conn,
            chain_id,
            from_addr,
            block_num,
            block_time,
            is_watched=(from_addr == watched_norm),
        )
        if to_addr:
            _upsert_address(
                conn,
                chain_id,
                to_addr,
                block_num,
                block_time,
                is_watched=(to_addr == watched_norm),
            )

        conn.execute(
            text(
                """
                INSERT INTO core.transactions (
                  chain_id, tx_hash, block_number, block_time, tx_index,
                  from_address, to_address, value_wei, fee_wei, status,
                  is_contract_creation, created_contract, method_id,
                  function_name_untrusted, has_input, source_provider, raw_record_id
                )
                VALUES (
                  :chain_id, :tx_hash, :block_number, :block_time, :tx_index,
                  :from_address, :to_address, :value_wei, :fee_wei, :status,
                  :is_contract_creation, :created_contract, :method_id,
                  :function_name_untrusted, :has_input, :source_provider, :raw_record_id
                )
                ON CONFLICT (chain_id, tx_hash) DO NOTHING
                """
            ),
            {
                "chain_id": chain_id,
                "tx_hash": tx_hash,
                "block_number": block_num,
                "block_time": block_time,
                "tx_index": tx_index,
                "from_address": from_addr,
                "to_address": to_addr,
                "value_wei": value_wei,
                "fee_wei": fee_wei,
                "status": status,
                "is_contract_creation": is_creation,
                "created_contract": created_contract,
                "method_id": method_id,
                "function_name_untrusted": func_untrusted,
                "has_input": has_input,
                "source_provider": provider,
                "raw_record_id": raw_id,
            },
        )
        upserted += 1

    return {"upserted": upserted, "rejected": rejected}

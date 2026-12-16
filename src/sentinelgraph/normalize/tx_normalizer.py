"""Normalisation and validation from raw.provider_records to core tables (T1.3)."""

from __future__ import annotations

import json
import re
import uuid
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

import yaml
from sqlalchemy import Connection, text

from sentinelgraph.ingest.etherscan import EtherscanClient, ProviderError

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


def load_stablecoin_allowlist(path: Path) -> set[tuple[int, str]]:
    """Load verified (chain_id, contract_address) stablecoin pairs from YAML."""
    if not path.exists():
        return set()
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    out: set[tuple[int, str]] = set()
    for item in data.get("stablecoins", []):
        cid = int(item["chain_id"])
        addr = normalize_address(str(item["contract_address"]))
        if addr:
            out.add((cid, addr))
    return out


def normalize_internal_txs(
    conn: Connection,
    *,
    chain_id: int = 1,
    provider: str = "ETHERSCAN",
    watched_address: str | None = None,
    run_id: uuid.UUID | None = None,
) -> dict[str, int]:
    """Normalise raw INTERNAL records into core.internal_transfers and core.addresses."""
    ensure_ethereum_chain(conn)
    watched_norm = normalize_address(watched_address) if watched_address else None

    rows = conn.execute(
        text(
            """
            SELECT id, payload
            FROM raw.provider_records
            WHERE provider = :provider
              AND chain_id = :chain_id
              AND record_type = 'INTERNAL'
            ORDER BY id ASC
            """
        ),
        {"provider": provider, "chain_id": chain_id},
    ).fetchall()

    upserted = 0
    rejected = 0

    for raw_id, payload in rows:
        tx_hash = normalize_tx_hash(payload.get("hash"))
        trace_id = str(payload.get("traceId") or "").strip()
        from_addr = normalize_address(payload.get("from"))
        raw_to = payload.get("to")
        to_addr = normalize_address(raw_to) if raw_to else None
        if raw_to and to_addr is None:
            _quarantine(
                conn,
                run_id=run_id,
                provider=provider,
                record_type="INTERNAL",
                reason="invalid_to_address",
                payload=payload,
            )
            rejected += 1
            continue

        value_wei = parse_uint256(payload.get("value"))
        if tx_hash is None or not trace_id or from_addr is None or value_wei is None:
            _quarantine(
                conn,
                run_id=run_id,
                provider=provider,
                record_type="INTERNAL",
                reason="invalid_hash_trace_from_or_value",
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
                record_type="INTERNAL",
                reason="invalid_block_or_timestamp",
                payload=payload,
            )
            rejected += 1
            continue

        is_error = str(payload.get("isError", "0")) == "1"
        call_type = str(payload.get("type") or "").strip().lower() or None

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
                INSERT INTO core.internal_transfers (
                  chain_id, tx_hash, trace_id, block_number, block_time,
                  from_address, to_address, value_wei, call_type, is_error,
                  source_provider, raw_record_id
                )
                VALUES (
                  :chain_id, :tx_hash, :trace_id, :block_number, :block_time,
                  :from_address, :to_address, :value_wei, :call_type, :is_error,
                  :source_provider, :raw_record_id
                )
                ON CONFLICT (chain_id, tx_hash, trace_id) DO NOTHING
                """
            ),
            {
                "chain_id": chain_id,
                "tx_hash": tx_hash,
                "trace_id": trace_id,
                "block_number": block_num,
                "block_time": block_time,
                "from_address": from_addr,
                "to_address": to_addr,
                "value_wei": value_wei,
                "call_type": call_type,
                "is_error": is_error,
                "source_provider": provider,
                "raw_record_id": raw_id,
            },
        )
        upserted += 1

    return {"upserted": upserted, "rejected": rejected}


def normalize_token_transfers(
    conn: Connection,
    *,
    chain_id: int = 1,
    provider: str = "ETHERSCAN",
    watched_address: str | None = None,
    stablecoins_path: Path = Path("config/stablecoins.yaml"),
    run_id: uuid.UUID | None = None,
) -> dict[str, int]:
    """Normalise raw TOKEN_TRANSFER records into core.assets and core.token_transfers."""
    ensure_ethereum_chain(conn)
    watched_norm = normalize_address(watched_address) if watched_address else None
    stablecoins = load_stablecoin_allowlist(stablecoins_path)

    rows = conn.execute(
        text(
            """
            SELECT id, natural_key, payload
            FROM raw.provider_records
            WHERE provider = :provider
              AND chain_id = :chain_id
              AND record_type = 'TOKEN_TRANSFER'
            ORDER BY id ASC
            """
        ),
        {"provider": provider, "chain_id": chain_id},
    ).fetchall()

    upserted = 0
    rejected = 0

    for raw_id, natural_key, payload in rows:
        tx_hash = normalize_tx_hash(payload.get("hash"))
        contract = normalize_address(payload.get("contractAddress"))
        from_addr = normalize_address(payload.get("from"))
        to_addr = normalize_address(payload.get("to"))
        amount_raw = parse_uint256(payload.get("value"))

        if (
            tx_hash is None
            or contract is None
            or from_addr is None
            or to_addr is None
            or amount_raw is None
        ):
            _quarantine(
                conn,
                run_id=run_id,
                provider=provider,
                record_type="TOKEN_TRANSFER",
                reason="invalid_hash_address_or_amount",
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
                record_type="TOKEN_TRANSFER",
                reason="invalid_block_or_timestamp",
                payload=payload,
            )
            rejected += 1
            continue

        raw_dec = payload.get("tokenDecimal")
        decimals: int | None = None
        if raw_dec is not None and str(raw_dec).strip().isdigit():
            decimals = int(str(raw_dec).strip())

        symbol_untrusted = sanitize_untrusted_text(payload.get("tokenSymbol"), max_len=32)
        name_untrusted = sanitize_untrusted_text(payload.get("tokenName"), max_len=64)
        is_stable = (chain_id, contract) in stablecoins

        asset_id = conn.execute(
            text(
                """
                INSERT INTO core.assets (
                  chain_id, asset_type, contract_address,
                  symbol_untrusted, name_untrusted, decimals, is_stablecoin
                )
                VALUES (
                  :chain_id, 'ERC20', :contract,
                  :symbol, :name, :decimals, :is_stable
                )
                ON CONFLICT (chain_id, contract_address) DO UPDATE
                SET symbol_untrusted = COALESCE(
                      core.assets.symbol_untrusted, EXCLUDED.symbol_untrusted
                    ),
                    name_untrusted = COALESCE(core.assets.name_untrusted, EXCLUDED.name_untrusted),
                    decimals = COALESCE(core.assets.decimals, EXCLUDED.decimals),
                    is_stablecoin = core.assets.is_stablecoin OR EXCLUDED.is_stablecoin
                RETURNING asset_id
                """
            ),
            {
                "chain_id": chain_id,
                "contract": contract,
                "symbol": symbol_untrusted,
                "name": name_untrusted,
                "decimals": decimals,
                "is_stable": is_stable,
            },
        ).scalar_one()

        _upsert_address(
            conn,
            chain_id,
            from_addr,
            block_num,
            block_time,
            is_watched=(from_addr == watched_norm),
        )
        _upsert_address(
            conn,
            chain_id,
            to_addr,
            block_num,
            block_time,
            is_watched=(to_addr == watched_norm),
        )

        raw_log_idx = payload.get("logIndex")
        log_index = int(raw_log_idx) if str(raw_log_idx or "").isdigit() else None

        conn.execute(
            text(
                """
                INSERT INTO core.token_transfers (
                  chain_id, tx_hash, transfer_key, log_index,
                  block_number, block_time, asset_id, from_address, to_address,
                  amount_raw, source_provider, raw_record_id
                )
                VALUES (
                  :chain_id, :tx_hash, :transfer_key, :log_index,
                  :block_number, :block_time, :asset_id, :from_address, :to_address,
                  :amount_raw, :source_provider, :raw_record_id
                )
                ON CONFLICT (chain_id, tx_hash, transfer_key) DO NOTHING
                """
            ),
            {
                "chain_id": chain_id,
                "tx_hash": tx_hash,
                "transfer_key": str(natural_key),
                "log_index": log_index,
                "block_number": block_num,
                "block_time": block_time,
                "asset_id": int(asset_id),
                "from_address": from_addr,
                "to_address": to_addr,
                "amount_raw": amount_raw,
                "source_provider": provider,
                "raw_record_id": raw_id,
            },
        )
        upserted += 1

    return {"upserted": upserted, "rejected": rejected}


def detect_address_kinds(
    conn: Connection,
    *,
    client: EtherscanClient | None = None,
    chain_id: int = 1,
    limit: int = 50,
) -> dict[str, int]:
    """Classify UNKNOWN addresses in core.addresses as EOA or CONTRACT (DEC-058)."""
    # Fallback heuristic from already-ingested transactions
    conn.execute(
        text(
            """
            UPDATE core.addresses a
            SET address_kind = 'CONTRACT',
                kind_method = 'tx_heuristic'
            WHERE a.chain_id = :chain_id
              AND a.address_kind = 'UNKNOWN'
              AND (
                EXISTS (
                  SELECT 1 FROM core.transactions t
                  WHERE t.chain_id = a.chain_id AND t.to_address = a.address AND t.has_input = TRUE
                )
                OR EXISTS (
                  SELECT 1 FROM core.transactions t
                  WHERE t.chain_id = a.chain_id AND t.created_contract = a.address
                )
              )
            """
        ),
        {"chain_id": chain_id},
    )

    if client is None:
        return {"classified_rpc": 0}

    unknowns = conn.execute(
        text(
            """
            SELECT address FROM core.addresses
            WHERE chain_id = :chain_id AND address_kind = 'UNKNOWN'
            ORDER BY is_watched DESC, address_id ASC
            LIMIT :limit
            """
        ),
        {"chain_id": chain_id, "limit": limit},
    ).fetchall()

    classified = 0
    for (addr,) in unknowns:
        try:
            code = client.fetch_code(str(addr), chain_id=chain_id)
        except ProviderError:
            continue
        kind = "CONTRACT" if code not in ("", "0x", "0x0") else "EOA"
        conn.execute(
            text(
                """
                UPDATE core.addresses
                SET address_kind = :kind, kind_method = 'eth_getCode'
                WHERE chain_id = :chain_id AND address = :addr
                """
            ),
            {"kind": kind, "chain_id": chain_id, "addr": addr},
        )
        classified += 1

    return {"classified_rpc": classified}

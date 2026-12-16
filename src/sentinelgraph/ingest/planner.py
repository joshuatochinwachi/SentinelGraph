"""Resumable, adaptive-bisection ingestion planner (T2.2, T2.3)."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Any

from sqlalchemy import Connection, text

from sentinelgraph.ingest.etherscan import (
    EtherscanClient,
    EtherscanPageResult,
    compute_token_transfer_keys,
)
from sentinelgraph.ingest.raw_store import (
    insert_raw_records,
    record_api_fetch,
    record_wallet_coverage,
)

FEED_ACTION_MAP = {
    "TX": "txlist",
    "INTERNAL": "txlistinternal",
    "TOKEN_TRANSFER": "tokentx",
}


@dataclass(frozen=True)
class BlockRange:
    """Inclusive block interval [start, end]."""

    start: int
    end: int


def compute_safe_to_block(latest_block: int, finality_buffer_blocks: int = 64) -> int:
    """Return highest block safe from reorgs (AC-ING-08)."""
    return max(0, latest_block - finality_buffer_blocks)


def compute_missing_ranges(
    covered: list[tuple[int, int]],
    target_from: int,
    target_to: int,
) -> list[BlockRange]:
    """Return sorted, non-overlapping [start, end] gaps inside [target_from, target_to]."""
    if target_from > target_to:
        return []
    relevant = sorted(
        (max(target_from, s), min(target_to, e))
        for s, e in covered
        if e >= target_from and s <= target_to
    )
    if not relevant:
        return [BlockRange(target_from, target_to)]

    merged: list[tuple[int, int]] = []
    for s, e in relevant:
        if not merged or s > merged[-1][1] + 1:
            merged.append((s, e))
        else:
            merged[-1] = (merged[-1][0], max(merged[-1][1], e))

    gaps: list[BlockRange] = []
    cursor = target_from
    for s, e in merged:
        if cursor < s:
            gaps.append(BlockRange(cursor, s - 1))
        cursor = max(cursor, e + 1)
    if cursor <= target_to:
        gaps.append(BlockRange(cursor, target_to))
    return gaps


def get_covered_ranges(
    conn: Connection,
    *,
    chain_id: int,
    address: str,
    provider: str,
    record_type: str,
) -> list[tuple[int, int]]:
    """Fetch previously completed or truncated block ranges for a wallet feed."""
    rows = conn.execute(
        text(
            """
            SELECT from_block, to_block
            FROM ops.wallet_ingestion_coverage
            WHERE chain_id = :chain_id
              AND address = :address
              AND provider = :provider
              AND record_type = :record_type
              AND status IN ('COMPLETE', 'TRUNCATED')
            """
        ),
        {
            "chain_id": chain_id,
            "address": address.lower(),
            "provider": provider,
            "record_type": record_type,
        },
    ).fetchall()
    return [(int(r[0]), int(r[1])) for r in rows]


def _extract_raw_pairs(
    record_type: str,
    records: list[dict[str, Any]],
    chain_id: int,
) -> list[tuple[str, dict[str, Any]]]:
    if record_type == "TX":
        return [(str(r["hash"]).lower(), r) for r in records if r.get("hash")]
    if record_type == "INTERNAL":
        return [
            (f"{str(r['hash']).lower()}:{r['traceId']}", r)
            for r in records
            if r.get("hash") and r.get("traceId")
        ]
    if record_type == "TOKEN_TRANSFER":
        return compute_token_transfer_keys(records, chain_id=chain_id)
    raise ValueError(f"Unsupported record_type: {record_type}")


def ingest_wallet_feed_resumable(
    conn: Connection,
    *,
    client: EtherscanClient,
    run_id: uuid.UUID,
    address: str,
    record_type: str,
    target_from_block: int,
    target_to_block: int,
    chain_id: int = 1,
    page_size: int = 1000,
    max_records_per_wallet: int = 50000,
) -> dict[str, Any]:
    """Ingest a single feed over [target_from_block, target_to_block] with bisection & resume."""
    addr = address.lower()
    covered = get_covered_ranges(
        conn,
        chain_id=chain_id,
        address=addr,
        provider="ETHERSCAN",
        record_type=record_type,
    )
    gaps = compute_missing_ranges(covered, target_from_block, target_to_block)

    existing_count = int(
        conn.execute(
            text(
                """
                SELECT COALESCE(sum(record_count), 0)
                FROM ops.wallet_ingestion_coverage
                WHERE chain_id = :cid AND address = :addr
                  AND provider = 'ETHERSCAN' AND record_type = :rtype
                """
            ),
            {"cid": chain_id, "addr": addr, "rtype": record_type},
        ).scalar_one()
    )

    total_fetched = 0
    total_inserted = 0
    truncated = existing_count >= max_records_per_wallet

    def _fetch_page(blk_start: int, blk_end: int) -> EtherscanPageResult:
        if record_type == "TX":
            return client.fetch_normal_txs(
                addr,
                chain_id=chain_id,
                startblock=blk_start,
                endblock=blk_end,
                page=1,
                offset=page_size,
            )
        if record_type == "INTERNAL":
            return client.fetch_internal_txs(
                addr,
                chain_id=chain_id,
                startblock=blk_start,
                endblock=blk_end,
                page=1,
                offset=page_size,
            )
        return client.fetch_token_txs(
            addr,
            chain_id=chain_id,
            startblock=blk_start,
            endblock=blk_end,
            page=1,
            offset=page_size,
        )

    def _process_range(blk_start: int, blk_end: int) -> None:
        nonlocal total_fetched, total_inserted, truncated
        if truncated or blk_start > blk_end:
            return

        page_res = _fetch_page(blk_start, blk_end)
        rec_count = len(page_res.records)

        # If response hit page_size and range can be split, bisect adaptively
        # unless this page alone would already reach max_records_per_wallet.
        would_hit_cap = (
            existing_count + total_fetched + rec_count >= max_records_per_wallet
            and rec_count > 0
        )
        if rec_count >= page_size and blk_start < blk_end and not would_hit_cap:
            mid = (blk_start + blk_end) // 2
            _process_range(blk_start, mid)
            _process_range(mid + 1, blk_end)
            return

        remaining_cap = max(0, max_records_per_wallet - (existing_count + total_fetched))
        records_to_store = page_res.records[:remaining_cap]
        hit_cap = (
            existing_count + total_fetched + rec_count >= max_records_per_wallet and rec_count > 0
        )
        if hit_cap:
            truncated = True

        fetch_id = record_api_fetch(
            conn,
            run_id=run_id,
            provider="ETHERSCAN",
            endpoint=FEED_ACTION_MAP[record_type],
            chain_id=chain_id,
            request_params=page_res.redacted_params,
            http_status=page_res.http_status,
            provider_status=page_res.provider_status,
            record_count=len(records_to_store),
            response_sha256=page_res.response_sha256,
            duration_ms=page_res.duration_ms,
        )
        pairs = _extract_raw_pairs(record_type, records_to_store, chain_id)
        inserted = insert_raw_records(
            conn,
            fetch_id=fetch_id,
            provider="ETHERSCAN",
            chain_id=chain_id,
            record_type=record_type,
            records=pairs,
        )
        record_wallet_coverage(
            conn,
            chain_id=chain_id,
            address=addr,
            provider="ETHERSCAN",
            record_type=record_type,
            from_block=blk_start,
            to_block=blk_end,
            status="TRUNCATED" if hit_cap else "COMPLETE",
            record_count=len(records_to_store),
            truncated=hit_cap,
            run_id=run_id,
        )
        total_fetched += len(records_to_store)
        total_inserted += inserted

    for gap in gaps:
        if truncated:
            break
        _process_range(gap.start, gap.end)

    return {
        "record_type": record_type,
        "gaps_planned": len(gaps),
        "fetched": total_fetched,
        "inserted": total_inserted,
        "truncated": truncated,
    }

"""Backend query services for all Phase 4 REST endpoints (T4.1, T4.2)."""

from __future__ import annotations

import base64
import json
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import yaml
from sqlalchemy import Connection, text

from sentinelgraph.engine.explain import render_score_explanation
from sentinelgraph.engine.graph import (
    build_ego_graph,
    find_bounded_paths,
    find_common_counterparties,
)
from sentinelgraph.engine.models import MovementRecord, load_ruleset
from sentinelgraph.engine.profile import compute_wallet_profile
from sentinelgraph.engine.scoring import score_wallet
from sentinelgraph.services.risk_service import load_wallet_window
from sentinelgraph.transform.tx_normalizer import normalize_address


def _encode_cursor(block_num: int, tx_hash: str, trace_ref: str) -> str:
    raw = json.dumps([block_num, tx_hash, trace_ref]).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii")


def _decode_cursor(cursor: str) -> tuple[int, str, str] | None:
    try:
        data = json.loads(base64.urlsafe_b64decode(cursor.encode("ascii")).decode("utf-8"))
        if isinstance(data, list) and len(data) == 3:
            return int(data[0]), str(data[1]), str(data[2])
    except Exception:
        return None
    return None


def list_watchlist_wallets(
    conn: Connection,
    *,
    chain_id: int = 1,
    band: str | None = None,
    q: str | None = None,
) -> list[dict[str, Any]]:
    """List watched/covered wallets with their latest risk band and score."""
    rows = conn.execute(
        text(
            """
            WITH latest_runs AS (
              SELECT DISTINCT ON (chain_id, address)
                chain_id, address, score, band, coverage_status, movement_count, computed_at
              FROM risk.scoring_runs
              WHERE chain_id = :cid
              ORDER BY chain_id, address, computed_at DESC
            ),
            covered AS (
              SELECT DISTINCT address FROM ops.wallet_ingestion_coverage WHERE chain_id = :cid
            )
            SELECT c.address, a.address_kind, a.entity_class,
                   lr.score, lr.band, lr.coverage_status, lr.movement_count, lr.computed_at
            FROM covered c
            LEFT JOIN core.addresses a ON a.chain_id = :cid AND a.address = c.address
            LEFT JOIN latest_runs lr ON lr.address = c.address
            ORDER BY lr.score DESC NULLS LAST, c.address ASC
            """
        ),
        {"cid": chain_id},
    ).fetchall()

    out: list[dict[str, Any]] = []
    q_low = q.strip().lower() if q else None
    for r in rows:
        addr = str(r[0])
        b = str(r[4]) if r[4] else "UNSCORED"
        if band and b.upper() != band.upper():
            continue
        if q_low and q_low not in addr:
            continue
        out.append(
            {
                "address": addr,
                "address_kind": r[1] or "UNKNOWN",
                "entity_class": r[2] or "NONE",
                "score": float(r[3]) if r[3] is not None else None,
                "band": b,
                "coverage_status": r[5] or "COMPLETE",
                "movement_count": int(r[6]) if r[6] is not None else 0,
                "computed_at": r[7].isoformat() if r[7] else None,
            }
        )
    return out


def get_wallet_profile_data(
    conn: Connection,
    *,
    address: str,
    protocol_registry_path: Path,
    chain_id: int = 1,
    window_days: int = 90,
) -> dict[str, Any] | None:
    """Compute M-01..M-18 profile for a wallet."""
    addr = normalize_address(address)
    if addr is None:
        raise ValueError(f"Invalid address: {address}")
    win = load_wallet_window(conn, address=addr, chain_id=chain_id, window_days=window_days)
    if win.coverage_status == "NONE":
        return None
    protos: list[dict[str, Any]] = []
    if protocol_registry_path.exists():
        raw = yaml.safe_load(protocol_registry_path.read_text(encoding="utf-8")) or {}
        protos = raw.get("protocols", [])
    prof = compute_wallet_profile(win, protocol_registry=protos)
    return {
        "address": prof.address,
        "chain_id": prof.chain_id,
        "address_kind": prof.address_kind,
        "entity_class": prof.entity_class,
        "self_labels": prof.self_labels,
        "warnings": prof.warnings,
        "metrics": prof.metrics,
    }


def get_wallet_transactions_paged(
    conn: Connection,
    *,
    address: str,
    chain_id: int = 1,
    direction: str | None = None,
    asset_class: str | None = None,
    limit: int = 50,
    cursor: str | None = None,
) -> tuple[list[dict[str, Any]], str | None]:
    """Return cursor-paginated movements with stable (block_number, tx_hash, trace_ref) order."""
    addr = address.lower()
    cur_tuple = _decode_cursor(cursor) if cursor else None

    clauses = ["chain_id = :cid"]
    params: dict[str, Any] = {"cid": chain_id, "addr": addr, "lim": limit + 1}

    if direction and direction.upper() == "IN":
        clauses.append("to_address = :addr")
    elif direction and direction.upper() == "OUT":
        clauses.append("from_address = :addr")
    else:
        clauses.append("(from_address = :addr OR to_address = :addr)")

    if asset_class:
        clauses.append("asset_class = :aclass")
        params["aclass"] = asset_class.upper()

    if cur_tuple is not None:
        clauses.append("(block_number, tx_hash, COALESCE(trace_ref, '')) < (:cb, :ch, :ct)")
        params["cb"] = cur_tuple[0]
        params["ch"] = cur_tuple[1]
        params["ct"] = cur_tuple[2]

    where_sql = " AND ".join(clauses)
    rows = conn.execute(
        text(
            f"""
            SELECT movement_id, tx_hash, movement_kind, COALESCE(trace_ref, ''),
                   from_address, to_address, asset_class,
                   amount_raw::text, amount_decimal::text, usd_equiv::text,
                   block_number, block_time
            FROM marts.int_value_movements
            WHERE {where_sql}
            ORDER BY block_number DESC, tx_hash DESC, COALESCE(trace_ref, '') DESC
            LIMIT :lim
            """
        ),
        params,
    ).fetchall()

    has_more = len(rows) > limit
    page_rows = rows[:limit]
    items = [
        {
            "movement_id": str(r[0]),
            "tx_hash": str(r[1]),
            "movement_kind": str(r[2]),
            "trace_ref": str(r[3]) or None,
            "from_address": str(r[4]),
            "to_address": str(r[5]),
            "asset_class": str(r[6]),
            "amount_raw": str(r[7]),
            "amount_decimal": str(r[8]) if r[8] is not None else None,
            "usd_equiv": str(r[9]) if r[9] is not None else None,
            "block_number": int(r[10]),
            "block_time": r[11].isoformat(),
            "explorer_url": f"https://etherscan.io/tx/{r[1]}",
        }
        for r in page_rows
    ]
    next_cursor = (
        _encode_cursor(
            int(page_rows[-1][10]),
            str(page_rows[-1][1]),
            str(page_rows[-1][3]),
        )
        if has_more and page_rows
        else None
    )
    return items, next_cursor


def get_wallet_counterparties_data(
    conn: Connection,
    *,
    address: str,
    chain_id: int = 1,
    limit: int = 25,
) -> list[dict[str, Any]]:
    """Return ranked counterparties from live marts.int_value_movements view."""
    rows = conn.execute(
        text(
            """
            WITH pairs AS (
                SELECT
                    CASE
                        WHEN from_address = :addr THEN to_address
                        ELSE from_address
                    END AS counterparty,
                    tx_hash,
                    CASE WHEN to_address = :addr THEN 1 ELSE 0 END AS is_in,
                    CASE WHEN from_address = :addr THEN 1 ELSE 0 END AS is_out,
                    COALESCE(
                        CASE WHEN asset_class = 'NATIVE' THEN amount_decimal ELSE 0 END,
                        0
                    ) AS val_native,
                    COALESCE(usd_equiv, 0) AS val_usd,
                    block_time
                FROM marts.int_value_movements
                WHERE chain_id = :cid
                  AND (from_address = :addr OR to_address = :addr)
                  AND from_address <> to_address
            )
            SELECT
                p.counterparty,
                COALESCE(a.address_kind, 'UNKNOWN') AS counterparty_kind,
                COUNT(*) AS total_movements,
                COUNT(DISTINCT p.tx_hash) AS distinct_tx_count,
                SUM(p.is_in) AS inbound_count,
                SUM(p.is_out) AS outbound_count,
                SUM(p.val_native)::text AS total_value_native,
                SUM(p.val_usd)::text AS total_value_usd_eq,
                MIN(p.block_time) AS first_seen,
                MAX(p.block_time) AS last_seen
            FROM pairs p
            LEFT JOIN core.addresses a
              ON a.chain_id = :cid AND a.address = p.counterparty
            GROUP BY p.counterparty, a.address_kind
            ORDER BY distinct_tx_count DESC, SUM(p.val_native) DESC, p.counterparty ASC
            LIMIT :lim
            """
        ),
        {"cid": chain_id, "addr": address.lower(), "lim": limit},
    ).fetchall()
    return [
        {
            "counterparty": str(r[0]),
            "kind": str(r[1]),
            "total_movements": int(r[2]),
            "distinct_tx_count": int(r[3]),
            "inbound_count": int(r[4]),
            "outbound_count": int(r[5]),
            "total_value_native": str(r[6]),
            "total_value_usd_eq": str(r[7]),
            "first_seen": r[8].isoformat(),
            "last_seen": r[9].isoformat(),
        }
        for r in rows
    ]


def get_wallet_relationships_data(
    conn: Connection,
    *,
    address: str,
    chain_id: int = 1,
    window_days: int = 90,
    depth: int = 2,
    max_nodes: int = 150,
) -> dict[str, Any] | None:
    """Build bounded ego graph for a wallet."""
    win = load_wallet_window(conn, address=address, chain_id=chain_id, window_days=window_days)
    if win.coverage_status == "NONE":
        return None
    hv_rows = conn.execute(
        text(
            """
            SELECT address FROM core.addresses
            WHERE chain_id = :cid
              AND entity_class IN ('HIGH_VOLUME_ENTITY', 'KNOWN_INFRASTRUCTURE')
            """
        ),
        {"cid": chain_id},
    ).fetchall()
    hv_set = {str(r[0]) for r in hv_rows}
    ego = build_ego_graph(
        address,
        win.movements,
        depth=depth,
        max_nodes=max_nodes,
        high_volume_addresses=hv_set,
    )
    return {
        "center": ego.center,
        "depth": ego.depth,
        "truncated": ego.truncated,
        "nodes": ego.nodes,
        "edges": [
            {
                "source": e.source,
                "target": e.target,
                "movement_count": e.movement_count,
                "distinct_tx_count": e.distinct_tx_count,
                "value_native": e.value_native,
                "value_stable_usd_eq": e.value_stable_usd_eq,
                "sample_tx_hashes": e.sample_tx_hashes,
                "evidence_kind": e.evidence_kind,
            }
            for e in ego.edges
        ],
        "connected_groups": ego.connected_groups,
    }


def _load_window_movements_all(
    conn: Connection,
    *,
    chain_id: int = 1,
    window_days: int = 90,
) -> list[MovementRecord]:
    from decimal import Decimal

    wstart = datetime.now(UTC) - timedelta(days=window_days)
    rows = conn.execute(
        text(
            """
            SELECT movement_id, chain_id, tx_hash, movement_kind, trace_ref,
                   from_address, to_address, asset_id, asset_class,
                   amount_raw, amount_decimal, usd_equiv, block_number, block_time
            FROM marts.int_value_movements
            WHERE chain_id = :cid AND block_time >= :wstart
            ORDER BY block_time ASC, tx_hash ASC
            LIMIT 25000
            """
        ),
        {"cid": chain_id, "wstart": wstart},
    ).fetchall()
    return [
        MovementRecord(
            movement_id=str(r[0]),
            chain_id=int(r[1]),
            tx_hash=str(r[2]),
            movement_kind=str(r[3]),
            trace_ref=r[4],
            from_address=str(r[5]),
            to_address=str(r[6]),
            asset_id=int(r[7]) if r[7] is not None else None,
            asset_class=str(r[8]),
            amount_raw=Decimal(r[9]),
            amount_decimal=Decimal(r[10]) if r[10] is not None else None,
            usd_equiv=Decimal(r[11]) if r[11] is not None else None,
            block_number=int(r[12]),
            block_time=r[13],
        )
        for r in rows
    ]


def get_common_counterparties_data(
    conn: Connection,
    *,
    addr_a: str,
    addr_b: str,
    chain_id: int = 1,
    window_days: int = 90,
) -> dict[str, Any]:
    movs = _load_window_movements_all(conn, chain_id=chain_id, window_days=window_days)
    return find_common_counterparties(addr_a, addr_b, movs)


def get_paths_data(
    conn: Connection,
    *,
    from_addr: str,
    to_addr: str,
    chain_id: int = 1,
    window_days: int = 90,
    max_hops: int = 4,
) -> list[dict[str, Any]]:
    movs = _load_window_movements_all(conn, chain_id=chain_id, window_days=window_days)
    return find_bounded_paths(from_addr, to_addr, movs, max_hops=max_hops)


def get_explanation_data(
    conn: Connection,
    *,
    address: str,
    ruleset_path: Path,
    chain_id: int = 1,
    window_days: int = 90,
) -> dict[str, Any] | None:
    win = load_wallet_window(conn, address=address, chain_id=chain_id, window_days=window_days)
    if win.coverage_status == "NONE":
        return None
    ruleset, _ = load_ruleset(ruleset_path)
    res = score_wallet(win, ruleset)
    return render_score_explanation(res)


def create_ingestion_job(
    conn: Connection,
    *,
    address: str,
    chain_id: int = 1,
    days: int = 180,
    requested_by: str = "api",
    daily_limit: int = 5,
) -> tuple[dict[str, Any] | None, str | None]:
    """Queue an on-demand wallet ingestion job in ops.jobs, respecting daily budget."""
    used_today = int(
        conn.execute(
            text(
                """
                SELECT count(*) FROM ops.jobs
                WHERE requested_by = :req_by
                  AND job_type = 'WALLET_INGEST'
                  AND created_at >= date_trunc('day', now() AT TIME ZONE 'UTC')
                """
            ),
            {"req_by": requested_by},
        ).scalar_one()
    )
    if used_today >= daily_limit:
        return None, "BUDGET_EXCEEDED"

    job_id = uuid.uuid4()
    conn.execute(
        text(
            """
            INSERT INTO ops.jobs (job_id, job_type, status, chain_id, address, params, requested_by)
            VALUES (
              :jid, 'WALLET_INGEST', 'QUEUED', :cid, :addr,
              CAST(:params AS jsonb), :req_by
            )
            """
        ),
        {
            "jid": str(job_id),
            "cid": chain_id,
            "addr": address.lower(),
            "params": json.dumps({"days": days}),
            "req_by": requested_by,
        },
    )
    return {"job_id": str(job_id), "status": "QUEUED", "address": address.lower()}, None

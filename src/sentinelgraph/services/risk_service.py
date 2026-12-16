"""Shared service layer for status, WalletWindow loading, and Phase 3 scoring (T1.7, T3.7)."""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

from sqlalchemy import Connection, text

from sentinelgraph.engine.models import (
    DISC_01_TEXT,
    ActivityEventRecord,
    LabelMatchRecord,
    MovementRecord,
    ScoringResult,
    WalletWindow,
    load_ruleset,
)
from sentinelgraph.engine.scoring import score_wallet
from sentinelgraph.normalize.tx_normalizer import normalize_address


def build_meta(
    *,
    request_id: str,
    chain_id: int = 1,
    window_days: int = 90,
    data_as_of: str | None = None,
    as_of_block: int | None = None,
    coverage_status: str = "NONE",
    truncated: bool = False,
    ruleset_version: str = "2026.12.0",
    label_snapshots: list[dict[str, Any]] | None = None,
    total_count: int = 0,
) -> dict[str, Any]:
    """Build the standard SPEC 10.1 response meta envelope."""
    now = datetime.now(UTC)
    start = now - timedelta(days=window_days)
    return {
        "request_id": request_id,
        "chain_id": chain_id,
        "window": {
            "start": start.isoformat(),
            "end": now.isoformat(),
            "days": window_days,
        },
        "data_as_of": data_as_of or now.isoformat(),
        "as_of_block": as_of_block,
        "coverage": {"status": coverage_status, "truncated": truncated},
        "ruleset_version": ruleset_version,
        "label_snapshots": label_snapshots or [],
        "disclaimer_id": "DISC-01",
        "truncated": truncated,
        "total_count": total_count,
    }


def get_system_status(conn: Connection) -> dict[str, Any]:
    """Return freshness, coverage, label snapshot, and row counts."""
    tx_count = int(conn.execute(text("SELECT count(*) FROM core.transactions")).scalar_one())
    wallet_count = int(
        conn.execute(
            text("SELECT count(DISTINCT address) FROM ops.wallet_ingestion_coverage")
        ).scalar_one()
    )
    latest_cov = conn.execute(
        text("SELECT max(recorded_at) FROM ops.wallet_ingestion_coverage")
    ).scalar_one()

    labels = conn.execute(
        text(
            """
            SELECT name, published_at, snapshot_sha256, record_count, loaded_at
            FROM core.label_sources
            WHERE is_current = TRUE
            ORDER BY source_id DESC
            """
        )
    ).fetchall()
    label_list = [
        {
            "source": row[0],
            "published_at": row[1].isoformat() if row[1] else None,
            "sha256": row[2],
            "record_count": int(row[3]),
            "loaded_at": row[4].isoformat() if row[4] else None,
        }
        for row in labels
    ]

    return {
        "watched_or_covered_wallets": wallet_count,
        "core_transactions": tx_count,
        "latest_coverage_at": latest_cov.isoformat() if latest_cov else None,
        "label_snapshots": label_list,
    }


def load_wallet_window(
    conn: Connection,
    *,
    address: str,
    chain_id: int = 1,
    window_days: int = 90,
) -> WalletWindow:
    """Load a pure WalletWindow bundle from PostgreSQL marts and core."""
    addr = address.lower()
    now = datetime.now(UTC)
    window_start = now - timedelta(days=window_days)
    baseline_start = window_start - timedelta(days=window_days)

    cov_rows = conn.execute(
        text(
            """
            SELECT status, truncated, from_block, to_block, provider, record_type, record_count
            FROM ops.wallet_ingestion_coverage
            WHERE chain_id = :chain_id AND address = :addr
            ORDER BY recorded_at DESC
            """
        ),
        {"chain_id": chain_id, "addr": addr},
    ).fetchall()

    if not cov_rows:
        coverage_status = "NONE"
        truncated = False
        as_of_block = None
        covered_range = None
        providers: list[str] = []
        feed_counts: dict[str, int] = {}
    else:
        statuses = {r[0] for r in cov_rows}
        truncated = any(bool(r[1]) for r in cov_rows) or "TRUNCATED" in statuses
        if truncated:
            coverage_status = "TRUNCATED"
        elif "PARTIAL" in statuses or "FAILED" in statuses:
            coverage_status = "PARTIAL"
        else:
            coverage_status = "COMPLETE"
        as_of_block = max(int(r[3]) for r in cov_rows)
        covered_range = (min(int(r[2]) for r in cov_rows), as_of_block)
        providers = sorted({str(r[4]) for r in cov_rows})
        feed_counts = {}
        for r in cov_rows:
            rt = str(r[5])
            feed_counts[rt] = feed_counts.get(rt, 0) + int(r[6])

    addr_row = conn.execute(
        text(
            """
            SELECT address_kind, entity_class
            FROM core.addresses
            WHERE chain_id = :cid AND address = :addr
            """
        ),
        {"cid": chain_id, "addr": addr},
    ).fetchone()
    address_kind = str(addr_row[0]) if addr_row else "UNKNOWN"
    entity_class = str(addr_row[1]) if addr_row else "NONE"

    self_lbl_rows = conn.execute(
        text(
            """
            SELECT al.label_type, al.label_value, ls.name
            FROM core.address_labels al
            JOIN core.label_sources ls ON ls.source_id = al.source_id
            WHERE al.address = :addr AND al.is_active = TRUE AND ls.is_current = TRUE
            """
        ),
        {"addr": addr},
    ).fetchall()
    self_labels = [{"label_type": r[0], "label_value": r[1], "source": r[2]} for r in self_lbl_rows]

    def _fetch_movements(t_from: datetime, t_to: datetime) -> list[MovementRecord]:
        mrows = conn.execute(
            text(
                """
                SELECT movement_id, chain_id, tx_hash, movement_kind, trace_ref,
                       from_address, to_address, asset_id, asset_class,
                       amount_raw, amount_decimal, usd_equiv, block_number, block_time
                FROM marts.int_value_movements
                WHERE chain_id = :cid
                  AND block_time >= :tfrom AND block_time <= :tto
                  AND (from_address = :addr OR to_address = :addr)
                ORDER BY block_time ASC, tx_hash ASC, movement_id ASC
                """
            ),
            {"cid": chain_id, "tfrom": t_from, "tto": t_to, "addr": addr},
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
            for r in mrows
        ]

    def _fetch_events(t_from: datetime, t_to: datetime) -> list[ActivityEventRecord]:
        erows = conn.execute(
            text(
                """
                SELECT chain_id, wallet, tx_hash, block_time, is_initiator, is_recipient, is_failed
                FROM marts.int_activity_events
                WHERE chain_id = :cid AND wallet = :addr
                  AND block_time >= :tfrom AND block_time <= :tto
                ORDER BY block_time ASC, tx_hash ASC
                """
            ),
            {"cid": chain_id, "addr": addr, "tfrom": t_from, "tto": t_to},
        ).fetchall()
        return [
            ActivityEventRecord(
                chain_id=int(r[0]),
                wallet=str(r[1]),
                tx_hash=str(r[2]),
                block_time=r[3],
                is_initiator=bool(r[4]),
                is_recipient=bool(r[5]),
                is_failed=bool(r[6]),
            )
            for r in erows
        ]

    movements = _fetch_movements(window_start, now)
    baseline_movements = _fetch_movements(baseline_start, window_start)
    events = _fetch_events(window_start, now)
    baseline_events = _fetch_events(baseline_start, window_start)

    match_rows = conn.execute(
        text(
            """
            SELECT movement_id, chain_id, tx_hash, block_number, block_time,
                   from_address, to_address, amount_decimal::text,
                   matched_side, labelled_address, label_type,
                   label_source_name, label_published_at::text, listed_at::text
            FROM marts.mart_label_matches
            WHERE chain_id = :cid
              AND block_time >= :wstart
              AND (from_address = :addr OR to_address = :addr)
            ORDER BY block_number ASC, tx_hash ASC
            """
        ),
        {"cid": chain_id, "wstart": window_start, "addr": addr},
    ).fetchall()
    matches = [
        LabelMatchRecord(
            movement_id=str(r[0]),
            chain_id=int(r[1]),
            tx_hash=str(r[2]),
            block_number=int(r[3]),
            block_time=r[4],
            from_address=str(r[5]),
            to_address=str(r[6]),
            amount_decimal=str(r[7] or "0"),
            matched_side=str(r[8]),
            labelled_address=str(r[9]),
            label_type=str(r[10]),
            label_source_name=str(r[11]),
            label_published_at=r[12],
            listed_at=r[13],
        )
        for r in match_rows
    ]

    sanctioned_rows = conn.execute(
        text(
            """
            SELECT DISTINCT al.address
            FROM core.address_labels al
            JOIN core.label_sources ls ON ls.source_id = al.source_id
            WHERE al.label_type = 'SANCTIONED' AND al.is_active = TRUE AND ls.is_current = TRUE
            """
        )
    ).fetchall()
    sanctioned_set = {str(r[0]) for r in sanctioned_rows}

    return WalletWindow(
        chain_id=chain_id,
        address=addr,
        window_start=window_start,
        window_end=now,
        window_days=window_days,
        as_of_block=as_of_block,
        data_as_of=now,
        coverage_status=coverage_status,
        truncated=truncated,
        address_kind=address_kind,
        entity_class=entity_class,
        self_labels=self_labels,
        movements=movements,
        baseline_movements=baseline_movements,
        activity_events=events,
        baseline_events=baseline_events,
        label_matches=matches,
        sanctioned_addresses=sanctioned_set,
        providers=providers,
        feed_counts=feed_counts,
        covered_block_range=covered_range,
    )


def compute_and_store_r04_score(
    conn: Connection,
    *,
    address: str,
    ruleset_path: Path,
    chain_id: int = 1,
    window_days: int = 90,
) -> ScoringResult:
    """Compute full Phase 3 score (R-01..R-07) and persist to risk.* tables."""
    addr = normalize_address(address)
    if addr is None:
        raise ValueError(f"Invalid address: {address}")

    ruleset, ruleset_sha = load_ruleset(ruleset_path)
    ruleset_version = str(ruleset["ruleset_version"])

    conn.execute(
        text(
            """
            INSERT INTO risk.rulesets (ruleset_version, content_sha256, config, is_current)
            VALUES (:ver, :sha, CAST(:cfg AS jsonb), TRUE)
            ON CONFLICT (ruleset_version) DO NOTHING
            """
        ),
        {"ver": ruleset_version, "sha": ruleset_sha, "cfg": json.dumps(ruleset)},
    )

    window = load_wallet_window(
        conn,
        address=addr,
        chain_id=chain_id,
        window_days=window_days,
    )
    label_source_ids = [
        int(r[0])
        for r in conn.execute(
            text("SELECT source_id FROM core.label_sources WHERE is_current = TRUE")
        ).fetchall()
    ]
    result = score_wallet(window, ruleset, label_source_ids=label_source_ids)

    run_id = uuid.uuid4()
    conn.execute(
        text(
            """
            INSERT INTO risk.scoring_runs (
              scoring_run_id, chain_id, address, window_start, window_end,
              as_of_block, ruleset_version, label_source_ids, coverage_status,
              movement_count, score, band, input_hash, output_hash
            )
            VALUES (
              :run_id, :chain_id, :addr, :wstart, :wend,
              :as_of_block, :rver, :ls_ids, :cov,
              :mcount, :score, :band, :ihash, :ohash
            )
            """
        ),
        {
            "run_id": str(run_id),
            "chain_id": chain_id,
            "addr": addr,
            "wstart": window.window_start,
            "wend": window.window_end,
            "as_of_block": window.as_of_block,
            "rver": result.ruleset_version,
            "ls_ids": label_source_ids,
            "cov": result.coverage_status,
            "mcount": result.movement_count,
            "score": result.score,
            "band": result.band,
            "ihash": result.input_hash,
            "ohash": result.output_hash,
        },
    )

    for finding in result.findings:
        fid = uuid.uuid4()
        conn.execute(
            text(
                """
                INSERT INTO risk.findings (
                  finding_id, scoring_run_id, rule_id, severity, confidence,
                  evidence_kind, occurrences, score_contribution,
                  headline, reasoning, limitations
                )
                VALUES (
                  :fid, :run_id, :rule_id, :severity, :confidence,
                  :ev_kind, :occ, :contrib, :headline, :reasoning, :limitations
                )
                """
            ),
            {
                "fid": str(fid),
                "run_id": str(run_id),
                "rule_id": finding.rule_id,
                "severity": finding.severity,
                "confidence": finding.confidence,
                "ev_kind": finding.evidence_kind,
                "occ": finding.occurrences,
                "contrib": finding.score_contribution,
                "headline": finding.headline,
                "reasoning": finding.reasoning,
                "limitations": finding.limitations,
            },
        )
        for ev in finding.evidence:
            conn.execute(
                text(
                    """
                    INSERT INTO risk.finding_evidence (
                      finding_id, evidence_type, evidence_kind, chain_id,
                      tx_hash, trace_ref, address_from, address_to, amount_display, block_time
                    )
                    VALUES (
                      :fid, :etype, :ekind, :cid,
                      :tx_hash, :trace_ref, :afrom, :ato, :amt, :btime
                    )
                    """
                ),
                {
                    "fid": str(fid),
                    "etype": ev.evidence_type,
                    "ekind": ev.evidence_kind,
                    "cid": ev.chain_id,
                    "tx_hash": ev.tx_hash,
                    "trace_ref": ev.trace_ref,
                    "afrom": ev.address_from,
                    "ato": ev.address_to,
                    "amt": ev.amount_display,
                    "btime": ev.block_time,
                },
            )

    return result


def get_wallet_risk(
    conn: Connection,
    *,
    address: str,
    ruleset_path: Path,
    chain_id: int = 1,
    window_days: int = 90,
    recompute: bool = False,
) -> dict[str, Any] | None:
    """Return latest stored risk score (or recompute), or None if wallet has no coverage."""
    addr = normalize_address(address)
    if addr is None:
        raise ValueError(f"Invalid address: {address}")

    has_cov = conn.execute(
        text(
            """
            SELECT 1 FROM ops.wallet_ingestion_coverage
            WHERE chain_id = :chain_id AND address = :addr
            LIMIT 1
            """
        ),
        {"chain_id": chain_id, "addr": addr},
    ).scalar_one_or_none()
    if has_cov is None:
        return None

    if recompute:
        compute_and_store_r04_score(
            conn,
            address=addr,
            ruleset_path=ruleset_path,
            chain_id=chain_id,
            window_days=window_days,
        )

    run = conn.execute(
        text(
            """
            SELECT scoring_run_id, coverage_status, movement_count, score, band,
                   ruleset_version, as_of_block, computed_at, output_hash
            FROM risk.scoring_runs
            WHERE chain_id = :chain_id AND address = :addr
            ORDER BY computed_at DESC
            LIMIT 1
            """
        ),
        {"chain_id": chain_id, "addr": addr},
    ).fetchone()

    if run is None:
        compute_and_store_r04_score(
            conn,
            address=addr,
            ruleset_path=ruleset_path,
            chain_id=chain_id,
            window_days=window_days,
        )
        run = conn.execute(
            text(
                """
                SELECT scoring_run_id, coverage_status, movement_count, score, band,
                       ruleset_version, as_of_block, computed_at, output_hash
                FROM risk.scoring_runs
                WHERE chain_id = :chain_id AND address = :addr
                ORDER BY computed_at DESC
                LIMIT 1
                """
            ),
            {"chain_id": chain_id, "addr": addr},
        ).fetchone()
        assert run is not None

    run_id = str(run[0])
    findings_rows = conn.execute(
        text(
            """
            SELECT finding_id, rule_id, severity, confidence, evidence_kind,
                   occurrences, score_contribution, headline, reasoning, limitations
            FROM risk.findings
            WHERE scoring_run_id = :rid
            ORDER BY score_contribution DESC, rule_id ASC
            """
        ),
        {"rid": run_id},
    ).fetchall()

    findings_out: list[dict[str, Any]] = []
    for f in findings_rows:
        ev_rows = conn.execute(
            text(
                """
                SELECT tx_hash, block_time, address_from, address_to, amount_display, evidence_kind
                FROM risk.finding_evidence
                WHERE finding_id = :fid
                ORDER BY evidence_id ASC
                """
            ),
            {"fid": str(f[0])},
        ).fetchall()
        findings_out.append(
            {
                "finding_id": str(f[0]),
                "rule_id": f[1],
                "severity": f[2],
                "confidence": f[3],
                "evidence_kind": f[4],
                "occurrences": int(f[5]),
                "score_contribution": float(f[6]),
                "headline": f[7],
                "reasoning": f[8],
                "limitations": f[9],
                "evidence": [
                    {
                        "tx_hash": e[0],
                        "block_time": e[1].isoformat() if e[1] else None,
                        "from_address": e[2],
                        "to_address": e[3],
                        "amount_display": e[4],
                        "evidence_kind": e[5],
                        "explorer_url": f"https://etherscan.io/tx/{e[0]}" if e[0] else None,
                    }
                    for e in ev_rows
                ],
            }
        )

    return {
        "scoring_run_id": run_id,
        "address": addr,
        "coverage_status": run[1],
        "movement_count": int(run[2]),
        "score": float(run[3]) if run[3] is not None else None,
        "band": run[4],
        "ruleset_version": run[5],
        "as_of_block": int(run[6]) if run[6] is not None else None,
        "computed_at": run[7].isoformat(),
        "output_hash": run[8],
        "disclaimer": DISC_01_TEXT,
        "findings": findings_out,
    }

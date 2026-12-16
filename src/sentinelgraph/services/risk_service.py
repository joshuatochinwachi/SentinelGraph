"""Shared status and R-04 risk scoring service (T1.7)."""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from sqlalchemy import Connection, text

from sentinelgraph.engine.r04 import (
    DISC_01_TEXT,
    LabelMatchInput,
    ScoringResult,
    load_ruleset,
    score_wallet_r04,
)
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


def compute_and_store_r04_score(
    conn: Connection,
    *,
    address: str,
    ruleset_path: Path,
    chain_id: int = 1,
    window_days: int = 90,
) -> ScoringResult:
    """Compute R-04 score from DB marts/core and persist to risk.* tables."""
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

    cov_rows = conn.execute(
        text(
            """
            SELECT status, truncated, to_block
            FROM ops.wallet_ingestion_coverage
            WHERE chain_id = :chain_id AND address = :addr
            ORDER BY recorded_at DESC
            """
        ),
        {"chain_id": chain_id, "addr": addr},
    ).fetchall()

    if not cov_rows:
        coverage_status = "NONE"
        as_of_block = None
    else:
        statuses = {r[0] for r in cov_rows}
        if any(r[1] for r in cov_rows) or "TRUNCATED" in statuses:
            coverage_status = "TRUNCATED"
        elif "PARTIAL" in statuses or "FAILED" in statuses:
            coverage_status = "PARTIAL"
        else:
            coverage_status = "COMPLETE"
        as_of_block = max(int(r[2]) for r in cov_rows)

    now = datetime.now(UTC)
    window_start = now - timedelta(days=window_days)

    movement_count = int(
        conn.execute(
            text(
                """
                SELECT count(*)
                FROM marts.int_value_movements
                WHERE chain_id = :chain_id
                  AND block_time >= :wstart
                  AND (from_address = :addr OR to_address = :addr)
                """
            ),
            {"chain_id": chain_id, "wstart": window_start, "addr": addr},
        ).scalar_one()
    )

    match_rows = conn.execute(
        text(
            """
            SELECT
              movement_id, chain_id, tx_hash, block_number, block_time,
              from_address, to_address, amount_decimal::text,
              matched_side, labelled_address, label_type,
              label_source_name, label_published_at::text
            FROM marts.mart_label_matches
            WHERE chain_id = :chain_id
              AND block_time >= :wstart
              AND (from_address = :addr OR to_address = :addr)
            ORDER BY block_number ASC, tx_hash ASC
            """
        ),
        {"chain_id": chain_id, "wstart": window_start, "addr": addr},
    ).fetchall()

    matches = [
        LabelMatchInput(
            movement_id=str(r[0]),
            chain_id=int(r[1]),
            tx_hash=str(r[2]),
            block_number=int(r[3]),
            block_time_iso=r[4].isoformat(),
            from_address=str(r[5]),
            to_address=str(r[6]),
            amount_decimal=str(r[7]),
            matched_side=str(r[8]),
            labelled_address=str(r[9]),
            label_type=str(r[10]),
            label_source_name=str(r[11]),
            label_published_at=r[12],
        )
        for r in match_rows
    ]

    label_source_ids = [
        int(r[0])
        for r in conn.execute(
            text("SELECT source_id FROM core.label_sources WHERE is_current = TRUE")
        ).fetchall()
    ]

    result = score_wallet_r04(
        chain_id=chain_id,
        address=addr,
        movement_count=movement_count,
        coverage_status=coverage_status,
        label_matches=matches,
        ruleset=ruleset,
        label_source_ids=label_source_ids,
    )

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
            "wstart": window_start,
            "wend": now,
            "as_of_block": as_of_block,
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
                      tx_hash, address_from, address_to, amount_display, block_time
                    )
                    VALUES (
                      :fid, :etype, :ekind, :cid,
                      :tx_hash, :afrom, :ato, :amt, :btime
                    )
                    """
                ),
                {
                    "fid": str(fid),
                    "etype": ev.evidence_type,
                    "ekind": ev.evidence_kind,
                    "cid": ev.chain_id,
                    "tx_hash": ev.tx_hash,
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

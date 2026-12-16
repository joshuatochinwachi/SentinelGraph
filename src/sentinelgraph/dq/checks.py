"""Python data quality suite DQ-01 to DQ-12 persisted to ops.dq_results (T2.6)."""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
from typing import Any

from sqlalchemy import Connection, text


@dataclass(frozen=True)
class DqCheckResult:
    """Single DQ check outcome."""

    check_name: str
    scope: str
    status: str  # PASS | WARN | FAIL
    observed: dict[str, Any]


def _scalar_int(conn: Connection, sql: str, params: dict[str, Any] | None = None) -> int:
    return int(conn.execute(text(sql), params or {}).scalar_one())


def run_dq_checks(
    conn: Connection,
    *,
    run_id: uuid.UUID | None = None,
    freshness_hours: int = 36,
) -> list[DqCheckResult]:
    """Execute DQ-01 to DQ-12 and persist results to ops.dq_results (AC-DQ-01)."""
    results: list[DqCheckResult] = []

    # DQ-01: address regex check
    bad_addr = _scalar_int(
        conn,
        "SELECT count(*) FROM core.addresses WHERE address !~ '^0x[0-9a-f]{40}$'",
    )
    results.append(
        DqCheckResult(
            "DQ-01_address_format",
            "core.addresses",
            "FAIL" if bad_addr > 0 else "PASS",
            {"invalid_count": bad_addr},
        )
    )

    # DQ-02: tx_hash regex check
    bad_hash = _scalar_int(
        conn,
        "SELECT count(*) FROM core.transactions WHERE tx_hash !~ '^0x[0-9a-f]{64}$'",
    )
    results.append(
        DqCheckResult(
            "DQ-02_tx_hash_format",
            "core.transactions",
            "FAIL" if bad_hash > 0 else "PASS",
            {"invalid_count": bad_hash},
        )
    )

    # DQ-03: non-negative amounts
    neg_amt = (
        _scalar_int(conn, "SELECT count(*) FROM core.transactions WHERE value_wei < 0")
        + _scalar_int(conn, "SELECT count(*) FROM core.internal_transfers WHERE value_wei < 0")
        + _scalar_int(conn, "SELECT count(*) FROM core.token_transfers WHERE amount_raw < 0")
    )
    results.append(
        DqCheckResult(
            "DQ-03_non_negative_amounts",
            "core",
            "FAIL" if neg_amt > 0 else "PASS",
            {"negative_count": neg_amt},
        )
    )

    # DQ-04: no future timestamps (> 15 min ahead of now)
    future_ts = _scalar_int(
        conn,
        "SELECT count(*) FROM core.transactions WHERE block_time > now() + interval '15 minutes'",
    )
    results.append(
        DqCheckResult(
            "DQ-04_no_future_timestamps",
            "core.transactions",
            "FAIL" if future_ts > 0 else "PASS",
            {"future_count": future_ts},
        )
    )

    # DQ-05: cross-provider reconciliation placeholder/summary
    cov_count = _scalar_int(conn, "SELECT count(*) FROM ops.wallet_ingestion_coverage")
    results.append(
        DqCheckResult(
            "DQ-05_provider_coverage_present",
            "ops.wallet_ingestion_coverage",
            "PASS" if cov_count > 0 else "WARN",
            {"coverage_rows": cov_count},
        )
    )

    # DQ-06: raw lineage check
    missing_raw = _scalar_int(
        conn,
        "SELECT count(*) FROM core.transactions WHERE raw_record_id IS NULL",
    )
    results.append(
        DqCheckResult(
            "DQ-06_raw_lineage",
            "core.transactions",
            "WARN" if missing_raw > 0 else "PASS",
            {"missing_raw_record_id": missing_raw},
        )
    )

    # DQ-07: token transfer asset FK integrity
    orphan_tok = _scalar_int(
        conn,
        """
        SELECT count(*) FROM core.token_transfers tt
        LEFT JOIN core.assets a ON a.asset_id = tt.asset_id
        WHERE a.asset_id IS NULL
        """,
    )
    results.append(
        DqCheckResult(
            "DQ-07_token_asset_fk",
            "core.token_transfers",
            "FAIL" if orphan_tok > 0 else "PASS",
            {"orphan_count": orphan_tok},
        )
    )

    # DQ-08: active OFAC_SDN label snapshot present
    ofac_cnt = _scalar_int(
        conn,
        """
        SELECT COALESCE(sum(record_count), 0)
        FROM core.label_sources
        WHERE name = 'OFAC_SDN' AND is_current = TRUE
        """,
    )
    results.append(
        DqCheckResult(
            "DQ-08_ofac_snapshot_present",
            "core.label_sources",
            "FAIL" if ofac_cnt == 0 else "PASS",
            {"active_ofac_records": ofac_cnt},
        )
    )

    # DQ-09: ingestion freshness
    stale_check = _scalar_int(
        conn,
        """
        SELECT count(*) FROM ops.wallet_ingestion_coverage
        WHERE recorded_at >= now() - (:hrs || ' hours')::interval
        """,
        {"hrs": freshness_hours},
    )
    results.append(
        DqCheckResult(
            "DQ-09_coverage_freshness",
            "ops.wallet_ingestion_coverage",
            "PASS" if stale_check > 0 else "WARN",
            {"recent_coverage_rows": stale_check, "freshness_hours": freshness_hours},
        )
    )

    # DQ-10: truncated coverage visibility
    trunc_cnt = _scalar_int(
        conn,
        "SELECT count(*) FROM ops.wallet_ingestion_coverage WHERE truncated = TRUE",
    )
    results.append(
        DqCheckResult(
            "DQ-10_truncated_coverage",
            "ops.wallet_ingestion_coverage",
            "WARN" if trunc_cnt > 0 else "PASS",
            {"truncated_rows": trunc_cnt},
        )
    )

    # DQ-11: quarantined rejected records
    rej_cnt = _scalar_int(conn, "SELECT count(*) FROM ops.rejected_records")
    results.append(
        DqCheckResult(
            "DQ-11_rejected_records",
            "ops.rejected_records",
            "WARN" if rej_cnt > 0 else "PASS",
            {"rejected_count": rej_cnt},
        )
    )

    # DQ-12: stablecoin decimals known
    bad_stable = _scalar_int(
        conn,
        "SELECT count(*) FROM core.assets WHERE is_stablecoin = TRUE AND decimals IS NULL",
    )
    results.append(
        DqCheckResult(
            "DQ-12_stablecoin_decimals",
            "core.assets",
            "FAIL" if bad_stable > 0 else "PASS",
            {"missing_decimals": bad_stable},
        )
    )

    for item in results:
        conn.execute(
            text(
                """
                INSERT INTO ops.dq_results (run_id, check_name, scope, status, observed)
                VALUES (:run_id, :check_name, :scope, :status, CAST(:observed AS jsonb))
                """
            ),
            {
                "run_id": str(run_id) if run_id else None,
                "check_name": item.check_name,
                "scope": item.scope,
                "status": item.status,
                "observed": json.dumps(item.observed),
            },
        )

    return results

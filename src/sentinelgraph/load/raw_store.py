"""Immutable raw-layer persistence and ingestion coverage tracking (T1.2)."""

from __future__ import annotations

import json
import uuid
from typing import Any

from sqlalchemy import Connection, text


def start_ingestion_run(
    conn: Connection,
    run_type: str,
    params: dict[str, Any] | None = None,
    git_sha: str | None = None,
) -> uuid.UUID:
    """Insert a RUNNING row in ops.ingestion_runs and return its run_id."""
    run_id = uuid.uuid4()
    conn.execute(
        text(
            """
            INSERT INTO ops.ingestion_runs (run_id, run_type, status, params, git_sha)
            VALUES (:run_id, :run_type, 'RUNNING', CAST(:params AS jsonb), :git_sha)
            """
        ),
        {
            "run_id": str(run_id),
            "run_type": run_type,
            "params": json.dumps(params or {}),
            "git_sha": git_sha,
        },
    )
    return run_id


def finish_ingestion_run(
    conn: Connection,
    run_id: uuid.UUID,
    status: str,
    stats: dict[str, Any] | None = None,
    error: str | None = None,
) -> None:
    """Finalize an ops.ingestion_runs row."""
    conn.execute(
        text(
            """
            UPDATE ops.ingestion_runs
            SET status = :status,
                stats = CAST(:stats AS jsonb),
                error = :error,
                finished_at = now()
            WHERE run_id = :run_id
            """
        ),
        {
            "run_id": str(run_id),
            "status": status,
            "stats": json.dumps(stats or {}),
            "error": error,
        },
    )


def record_api_fetch(
    conn: Connection,
    *,
    run_id: uuid.UUID | None,
    provider: str,
    endpoint: str,
    chain_id: int | None,
    request_params: dict[str, Any],
    http_status: int | None,
    provider_status: str | None,
    record_count: int,
    response_sha256: str | None,
    duration_ms: int | None,
    error: str | None = None,
) -> int:
    """Persist an API fetch audit row (request_params must already be redacted)."""
    fetch_id = conn.execute(
        text(
            """
            INSERT INTO raw.api_fetches (
              run_id, provider, endpoint, chain_id, request_params,
              http_status, provider_status, record_count, response_sha256,
              duration_ms, error
            )
            VALUES (
              :run_id, :provider, :endpoint, :chain_id, CAST(:request_params AS jsonb),
              :http_status, :provider_status, :record_count, :response_sha256,
              :duration_ms, :error
            )
            RETURNING fetch_id
            """
        ),
        {
            "run_id": str(run_id) if run_id else None,
            "provider": provider,
            "endpoint": endpoint,
            "chain_id": chain_id,
            "request_params": json.dumps(request_params),
            "http_status": http_status,
            "provider_status": provider_status,
            "record_count": record_count,
            "response_sha256": response_sha256,
            "duration_ms": duration_ms,
            "error": error,
        },
    ).scalar_one()
    return int(fetch_id)


def insert_raw_records(
    conn: Connection,
    *,
    fetch_id: int,
    provider: str,
    chain_id: int,
    record_type: str,
    records: list[tuple[str, dict[str, Any]]],
) -> int:
    """Idempotently insert (natural_key, payload) pairs into raw.provider_records.

    Returns the number of newly inserted rows.
    """
    inserted = 0
    stmt = text(
        """
        INSERT INTO raw.provider_records (
          fetch_id, provider, chain_id, record_type, natural_key, payload
        )
        VALUES (
          :fetch_id, :provider, :chain_id, :record_type,
          :natural_key, CAST(:payload AS jsonb)
        )
        ON CONFLICT (provider, chain_id, record_type, natural_key) DO NOTHING
        RETURNING id
        """
    )
    for natural_key, payload in records:
        res = conn.execute(
            stmt,
            {
                "fetch_id": fetch_id,
                "provider": provider,
                "chain_id": chain_id,
                "record_type": record_type,
                "natural_key": natural_key,
                "payload": json.dumps(payload),
            },
        ).scalar_one_or_none()
        if res is not None:
            inserted += 1
    return inserted


def record_wallet_coverage(
    conn: Connection,
    *,
    chain_id: int,
    address: str,
    provider: str,
    record_type: str,
    from_block: int,
    to_block: int,
    status: str,
    record_count: int,
    truncated: bool = False,
    run_id: uuid.UUID | None = None,
) -> None:
    """Insert a coverage record in ops.wallet_ingestion_coverage."""
    conn.execute(
        text(
            """
            INSERT INTO ops.wallet_ingestion_coverage (
              chain_id, address, provider, record_type, from_block, to_block,
              status, record_count, truncated, run_id
            )
            VALUES (
              :chain_id, :address, :provider, :record_type, :from_block, :to_block,
              :status, :record_count, :truncated, :run_id
            )
            """
        ),
        {
            "chain_id": chain_id,
            "address": address.lower(),
            "provider": provider,
            "record_type": record_type,
            "from_block": from_block,
            "to_block": to_block,
            "status": status,
            "record_count": record_count,
            "truncated": truncated,
            "run_id": str(run_id) if run_id else None,
        },
    )

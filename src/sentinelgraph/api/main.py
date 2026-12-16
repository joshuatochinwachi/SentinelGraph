"""FastAPI application entrypoint (T1.7)."""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Query
from fastapi.responses import JSONResponse

from sentinelgraph import __version__
from sentinelgraph.config import get_settings
from sentinelgraph.db import create_db_engine
from sentinelgraph.normalize.tx_normalizer import normalize_address
from sentinelgraph.services.risk_service import build_meta, get_system_status, get_wallet_risk

app = FastAPI(
    title="SentinelGraph API",
    version=__version__,
    description="Deterministic blockchain wallet intelligence REST API.",
)


def _error_response(
    status_code: int,
    *,
    code: str,
    message: str,
    hint: str = "",
    details: dict[str, Any] | None = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": code,
                "message": message,
                "hint": hint,
                "details": details or {},
                "request_id": str(uuid.uuid4()),
            }
        },
    )


@app.get("/health")
def health() -> dict[str, str]:
    """Liveness probe."""
    return {"status": "ok", "version": __version__}


@app.get("/api/v1/status")
def api_status() -> dict[str, Any]:
    """Return system freshness, coverage, and label snapshot status."""
    engine = create_db_engine()
    with engine.connect() as conn:
        data = get_system_status(conn)
    return {
        "data": data,
        "meta": build_meta(
            request_id=str(uuid.uuid4()),
            label_snapshots=data["label_snapshots"],
            total_count=data["watched_or_covered_wallets"],
        ),
    }


@app.get("/api/v1/wallets/{address}/risk")
def wallet_risk(
    address: str,
    window_days: int = Query(default=90, ge=1, le=365),
    recompute: bool = Query(default=False),
) -> Any:
    """Return deterministic rule-based risk score for a wallet."""
    norm = normalize_address(address)
    if norm is None:
        return _error_response(
            422,
            code="INVALID_ADDRESS",
            message=f"Invalid EVM address: {address}",
            hint="Provide a 42-character 0x-prefixed hex address.",
        )

    settings = get_settings()
    engine = create_db_engine(settings.database_url)
    with engine.begin() as conn:
        risk_data = get_wallet_risk(
            conn,
            address=norm,
            ruleset_path=Path(settings.ruleset_path),
            chain_id=settings.default_chain_id,
            window_days=window_days,
            recompute=recompute,
        )
        if risk_data is None:
            return _error_response(
                404,
                code="WALLET_NOT_INGESTED",
                message=f"No ingestion coverage found for wallet {norm}.",
                hint=(
                    f"Ingest the wallet first via POST /api/v1/wallets/{norm}/ingestion "
                    f"or `sg ingest-wallet {norm}`."
                ),
            )
        status_info = get_system_status(conn)

    return {
        "data": risk_data,
        "meta": build_meta(
            request_id=str(uuid.uuid4()),
            chain_id=settings.default_chain_id,
            window_days=window_days,
            data_as_of=risk_data["computed_at"],
            as_of_block=risk_data["as_of_block"],
            coverage_status=risk_data["coverage_status"],
            truncated=risk_data["coverage_status"] == "TRUNCATED",
            ruleset_version=risk_data["ruleset_version"],
            label_snapshots=status_info["label_snapshots"],
            total_count=len(risk_data["findings"]),
        ),
    }

"""Complete FastAPI REST API entrypoint (T4.1, SPEC Section 10)."""

from __future__ import annotations

import asyncio
import json
import time
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import asdict
from pathlib import Path
from typing import Any

from fastapi import BackgroundTasks, Depends, FastAPI, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from pydantic import BaseModel, Field
from sqlalchemy import text

from sentinelgraph import __version__
from sentinelgraph.ai_client.grounding import check_grounding
from sentinelgraph.ai_client.loop import load_active_providers, run_agent_turn
from sentinelgraph.api.auth import verify_api_key_and_rate_limit
from sentinelgraph.config import get_settings
from sentinelgraph.db import create_db_engine
from sentinelgraph.engine.models import load_ruleset
from sentinelgraph.logging_config import configure_logging, get_logger
from sentinelgraph.services.api_service import (
    create_ingestion_job,
    get_common_counterparties_data,
    get_explanation_data,
    get_paths_data,
    get_wallet_counterparties_data,
    get_wallet_profile_data,
    get_wallet_relationships_data,
    get_wallet_transactions_paged,
    list_watchlist_wallets,
)
from sentinelgraph.services.job_worker import process_next_queued_job
from sentinelgraph.services.refresh_service import ensure_initial_dq, refresh_watchlist_if_stale
from sentinelgraph.services.risk_service import build_meta, get_system_status, get_wallet_risk
from sentinelgraph.transform.tx_normalizer import normalize_address

settings_boot = get_settings()
configure_logging(settings_boot.log_level)
logger = get_logger("sentinelgraph.api")


async def _auto_refresh_loop() -> None:
    """Check every 5 min and refresh watchlist & DQ whenever >= 1h old."""
    while True:
        try:
            cfg = get_settings()
            await asyncio.to_thread(ensure_initial_dq, cfg)
            res = await asyncio.to_thread(refresh_watchlist_if_stale, cfg)
            if not res.get("skipped"):
                logger.info("scheduler.refresh.ran", **res)
        except asyncio.CancelledError:
            break
        except Exception as exc:
            logger.error(
                "scheduler.refresh.error",
                error_type=type(exc).__name__,
                error=str(exc),
            )
        await asyncio.sleep(300)


@asynccontextmanager
async def _lifespan(_: FastAPI) -> AsyncIterator[None]:
    task: asyncio.Task[None] | None = None
    if settings_boot.sg_env != "test":
        task = asyncio.create_task(_auto_refresh_loop())
        logger.info("scheduler.started", interval_hours=settings_boot.auto_refresh_hours)
    try:
        yield
    finally:
        if task is not None:
            task.cancel()


app = FastAPI(
    title="SentinelGraph API",
    version=__version__,
    description="Deterministic blockchain wallet intelligence REST API.",
    lifespan=_lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings_boot.cors_origins.split(",") if o.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _error_response(
    status_code: int,
    *,
    code: str,
    message: str,
    hint: str = "",
    details: dict[str, Any] | None = None,
) -> JSONResponse:
    logger.warning(
        "api.domain_error",
        status_code=status_code,
        code=code,
        message=message,
    )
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


_QUIET_PATHS = {"/health", "/ready", "/favicon.ico"}


@app.middleware("http")
async def _request_logging_middleware(request: Request, call_next: Any) -> Any:
    req_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())[:8]
    start = time.perf_counter()
    path = request.url.path
    try:
        response = await call_next(request)
    except Exception as exc:
        duration_ms = round((time.perf_counter() - start) * 1000, 1)
        logger.error(
            "api.request.exception",
            request_id=req_id,
            method=request.method,
            path=path,
            duration_ms=duration_ms,
            error_type=type(exc).__name__,
            error=str(exc),
            exc_info=True,
        )
        return JSONResponse(
            status_code=500,
            headers={"X-Request-ID": req_id},
            content={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "An unexpected internal error occurred.",
                    "hint": f"Check Railway logs for request_id={req_id}.",
                    "details": {"error_type": type(exc).__name__},
                    "request_id": req_id,
                }
            },
        )

    duration_ms = round((time.perf_counter() - start) * 1000, 1)
    response.headers["X-Request-ID"] = req_id
    if path not in _QUIET_PATHS or response.status_code >= 400:
        if response.status_code >= 500:
            logger.error(
                "api.request.failed",
                request_id=req_id,
                method=request.method,
                path=path,
                status=response.status_code,
                duration_ms=duration_ms,
            )
        elif response.status_code >= 400:
            logger.warning(
                "api.request.rejected",
                request_id=req_id,
                method=request.method,
                path=path,
                status=response.status_code,
                duration_ms=duration_ms,
            )
        else:
            logger.info(
                "api.request.ok",
                request_id=req_id,
                method=request.method,
                path=path,
                status=response.status_code,
                duration_ms=duration_ms,
            )
    return response


def _require_auth(request: Request) -> None:
    cfg = get_settings()
    err_code, retry = verify_api_key_and_rate_limit(
        request,
        allowed_hashes_csv=cfg.api_keys_hashed,
        rate_limit_per_minute=cfg.rate_limit_per_minute,
    )
    if err_code == "UNAUTHORIZED":
        from fastapi import HTTPException

        raise HTTPException(
            status_code=401,
            detail={
                "code": "UNAUTHORIZED",
                "message": "Missing or invalid X-API-Key header.",
                "hint": "Provide a valid API key in the X-API-Key header.",
                "details": {},
                "request_id": str(uuid.uuid4()),
            },
        )
    if err_code == "RATE_LIMITED":
        from fastapi import HTTPException

        raise HTTPException(
            status_code=429,
            detail={
                "code": "RATE_LIMITED",
                "message": "Per-key rate limit exceeded.",
                "hint": f"Retry after {retry} seconds.",
                "details": {"retry_after_seconds": retry},
                "request_id": str(uuid.uuid4()),
            },
        )


@app.exception_handler(401)
@app.exception_handler(429)
async def _http_error_handler(_: Request, exc: Any) -> JSONResponse:
    detail = getattr(exc, "detail", {})
    if isinstance(detail, dict) and "code" in detail:
        return JSONResponse(status_code=exc.status_code, content={"error": detail})
    return _error_response(exc.status_code, code="UNAUTHORIZED", message=str(detail))


def _envelope(data: Any, *, total_count: int = 0, **meta_kw: Any) -> dict[str, Any]:
    return {
        "data": data,
        "meta": build_meta(
            request_id=str(uuid.uuid4()),
            total_count=total_count,
            **meta_kw,
        ),
    }


def _not_ingested_resp(addr: str) -> JSONResponse:
    return _error_response(
        404,
        code="WALLET_NOT_INGESTED",
        message=f"No ingestion coverage found for wallet {addr}.",
        hint=f"Ingest via POST /api/v1/wallets/{addr}/ingestion or sg ingest-wallet.",
    )


@app.get("/", include_in_schema=False)
def api_root() -> dict[str, Any]:
    """Human-friendly API index for browser visitors."""
    return {
        "service": "SentinelGraph REST API",
        "version": __version__,
        "status": "online",
        "web_ui": "https://sentinelgraph.joshuatochinwachi.online",
        "interactive_docs": "/docs",
        "mcp_server": "https://sentinelgraph-mcp.joshuatochinwachi.online/mcp",
        "endpoints": {
            "health": "/health",
            "ready": "/ready",
            "system_status": "/api/v1/status",
            "watchlist": "/api/v1/wallets",
            "wallet_summary": "/api/v1/wallets/{address}",
            "wallet_risk": "/api/v1/wallets/{address}/risk",
            "wallet_relationships": "/api/v1/wallets/{address}/relationships",
            "request_ingestion": "POST /api/v1/wallets/{address}/ingestion",
            "ai_investigator": "POST /api/v1/chat",
            "rules": "/api/v1/rules",
            "data_quality": "/api/v1/data-quality/latest",
        },
    }


@app.get("/favicon.ico", include_in_schema=False)
def api_favicon() -> Response:
    """Serve SentinelGraph logo as favicon."""
    for candidate in (Path("public/sg-logo.png"), Path("/app/public/sg-logo.png")):
        if candidate.exists():
            return FileResponse(candidate, media_type="image/jpeg")
    return Response(status_code=204)


@app.get("/health")
def health() -> dict[str, str]:
    """Liveness probe."""
    return {"status": "ok", "version": __version__}


@app.get("/ready")
def ready() -> Any:
    """Readiness probe verifying PostgreSQL connectivity."""
    try:
        engine = create_db_engine()
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"status": "ready", "version": __version__}
    except Exception as exc:
        return _error_response(503, code="INTERNAL_ERROR", message=f"DB unavailable: {exc}")


@app.get("/api/v1/status", dependencies=[Depends(_require_auth)])
def api_status() -> dict[str, Any]:
    """Return system freshness, coverage, and label snapshot status."""
    engine = create_db_engine()
    with engine.connect() as conn:
        data = get_system_status(conn)
    return _envelope(
        data,
        label_snapshots=data["label_snapshots"],
        total_count=data["watched_or_covered_wallets"],
    )


@app.get("/api/v1/wallets", dependencies=[Depends(_require_auth)])
def api_list_wallets(
    band: str | None = None,
    q: str | None = None,
) -> dict[str, Any]:
    """List covered/watched wallets with latest risk score and band."""
    engine = create_db_engine()
    with engine.connect() as conn:
        items = list_watchlist_wallets(conn, band=band, q=q)
    return _envelope({"wallets": items}, total_count=len(items))


@app.get("/api/v1/wallets/{address}", dependencies=[Depends(_require_auth)])
def api_wallet_summary(address: str, window_days: int = Query(default=90, ge=1, le=365)) -> Any:
    """Wallet summary: kind, labels, latest score, and coverage."""
    norm = normalize_address(address)
    if norm is None:
        return _error_response(
            422, code="INVALID_ADDRESS", message=f"Invalid EVM address: {address}"
        )
    settings = get_settings()
    engine = create_db_engine(settings.database_url)
    with engine.begin() as conn:
        risk = get_wallet_risk(
            conn,
            address=norm,
            ruleset_path=Path(settings.ruleset_path),
            chain_id=settings.default_chain_id,
            window_days=window_days,
        )
        if risk is None:
            return _not_ingested_resp(norm)
        prof = get_wallet_profile_data(
            conn,
            address=norm,
            protocol_registry_path=Path(settings.protocol_registry_path),
            chain_id=settings.default_chain_id,
            window_days=window_days,
        )
    return _envelope({"summary": risk, "profile_meta": prof}, total_count=1)


@app.get("/api/v1/wallets/{address}/profile", dependencies=[Depends(_require_auth)])
def api_wallet_profile(address: str, window_days: int = Query(default=90, ge=1, le=365)) -> Any:
    """Full behavioural profile M-01..M-18."""
    norm = normalize_address(address)
    if norm is None:
        return _error_response(
            422, code="INVALID_ADDRESS", message=f"Invalid EVM address: {address}"
        )
    settings = get_settings()
    engine = create_db_engine(settings.database_url)
    with engine.connect() as conn:
        prof = get_wallet_profile_data(
            conn,
            address=norm,
            protocol_registry_path=Path(settings.protocol_registry_path),
            chain_id=settings.default_chain_id,
            window_days=window_days,
        )
    if prof is None:
        return _not_ingested_resp(norm)
    return _envelope(
        prof, coverage_status=prof["metrics"]["M-18_coverage"]["status"], total_count=1
    )


@app.get("/api/v1/wallets/{address}/activity", dependencies=[Depends(_require_auth)])
def api_wallet_activity(
    address: str,
    window_days: int = Query(default=90, ge=1, le=365),
    granularity: str = Query(default="DAY"),
) -> Any:
    """Activity series and hour/day histograms."""
    norm = normalize_address(address)
    if norm is None:
        return _error_response(
            422, code="INVALID_ADDRESS", message=f"Invalid EVM address: {address}"
        )
    settings = get_settings()
    engine = create_db_engine(settings.database_url)
    with engine.connect() as conn:
        prof = get_wallet_profile_data(
            conn,
            address=norm,
            protocol_registry_path=Path(settings.protocol_registry_path),
            chain_id=settings.default_chain_id,
            window_days=window_days,
        )
    if prof is None:
        return _not_ingested_resp(norm)
    m = prof["metrics"]
    return _envelope(
        {
            "granularity": granularity.upper(),
            "daily_series": m["M-16_daily_series"],
            "hour_of_day_utc": m["M-16_hour_of_day_utc"],
            "day_of_week": m["M-16_day_of_week"],
        },
        total_count=len(m["M-16_daily_series"]),
    )


@app.get("/api/v1/wallets/{address}/transactions", dependencies=[Depends(_require_auth)])
def api_wallet_transactions(
    address: str,
    direction: str | None = None,
    asset: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    cursor: str | None = None,
) -> Any:
    """Cursor-paginated movements for a wallet."""
    norm = normalize_address(address)
    if norm is None:
        return _error_response(
            422, code="INVALID_ADDRESS", message=f"Invalid EVM address: {address}"
        )
    engine = create_db_engine()
    with engine.connect() as conn:
        items, next_cursor = get_wallet_transactions_paged(
            conn,
            address=norm,
            direction=direction,
            asset_class=asset,
            limit=limit,
            cursor=cursor,
        )
    return _envelope(
        {"transactions": items, "next_cursor": next_cursor},
        total_count=len(items),
    )


@app.get("/api/v1/wallets/{address}/counterparties", dependencies=[Depends(_require_auth)])
def api_wallet_counterparties(
    address: str,
    limit: int = Query(default=25, ge=1, le=200),
) -> Any:
    """Ranked counterparties for a wallet."""
    norm = normalize_address(address)
    if norm is None:
        return _error_response(
            422, code="INVALID_ADDRESS", message=f"Invalid EVM address: {address}"
        )
    engine = create_db_engine()
    with engine.connect() as conn:
        items = get_wallet_counterparties_data(conn, address=norm, limit=limit)
    return _envelope({"counterparties": items}, total_count=len(items))


@app.get("/api/v1/wallets/{address}/risk", dependencies=[Depends(_require_auth)])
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
            return _not_ingested_resp(norm)
        status_info = get_system_status(conn)

    return _envelope(
        risk_data,
        chain_id=settings.default_chain_id,
        window_days=window_days,
        data_as_of=risk_data["computed_at"],
        as_of_block=risk_data["as_of_block"],
        coverage_status=risk_data["coverage_status"],
        truncated=risk_data["coverage_status"] == "TRUNCATED",
        ruleset_version=risk_data["ruleset_version"],
        label_snapshots=status_info["label_snapshots"],
        total_count=len(risk_data["findings"]),
    )


@app.post("/api/v1/wallets/{address}/risk/scorings", dependencies=[Depends(_require_auth)])
def trigger_wallet_scoring(
    address: str,
    window_days: int = Query(default=90, ge=1, le=365),
) -> Any:
    """Trigger a fresh deterministic scoring run."""
    return wallet_risk(address=address, window_days=window_days, recompute=True)


@app.get("/api/v1/wallets/{address}/findings", dependencies=[Depends(_require_auth)])
def api_wallet_findings(
    address: str,
    window_days: int = Query(default=90, ge=1, le=365),
    rule_id: str | None = None,
) -> Any:
    """Return findings with concrete evidence rows."""
    norm = normalize_address(address)
    if norm is None:
        return _error_response(
            422, code="INVALID_ADDRESS", message=f"Invalid EVM address: {address}"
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
        )
    if risk_data is None:
        return _not_ingested_resp(norm)
    findings = risk_data["findings"]
    if rule_id:
        findings = [f for f in findings if f["rule_id"] == rule_id.upper()]
    return _envelope({"findings": findings}, total_count=len(findings))


@app.get("/api/v1/wallets/{address}/explanation", dependencies=[Depends(_require_auth)])
def api_wallet_explanation(
    address: str,
    window_days: int = Query(default=90, ge=1, le=365),
) -> Any:
    """Backend-generated explanation of the wallet's risk factors."""
    norm = normalize_address(address)
    if norm is None:
        return _error_response(
            422, code="INVALID_ADDRESS", message=f"Invalid EVM address: {address}"
        )
    settings = get_settings()
    engine = create_db_engine(settings.database_url)
    with engine.connect() as conn:
        exp = get_explanation_data(
            conn,
            address=norm,
            ruleset_path=Path(settings.ruleset_path),
            chain_id=settings.default_chain_id,
            window_days=window_days,
        )
    if exp is None:
        return _not_ingested_resp(norm)
    return _envelope(exp, total_count=len(exp["factors"]))


@app.get("/api/v1/wallets/{address}/risk-interactions", dependencies=[Depends(_require_auth)])
def api_wallet_risk_interactions(
    address: str,
    window_days: int = Query(default=90, ge=1, le=365),
    include_indirect: bool = Query(default=True),
) -> Any:
    """Direct (R-04) and optional indirect (R-05) high-risk interactions."""
    norm = normalize_address(address)
    if norm is None:
        return _error_response(
            422, code="INVALID_ADDRESS", message=f"Invalid EVM address: {address}"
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
        )
    if risk_data is None:
        return _not_ingested_resp(norm)
    allowed_rules = {"R-04", "R-05"} if include_indirect else {"R-04"}
    interactions = [f for f in risk_data["findings"] if f["rule_id"] in allowed_rules]
    return _envelope({"interactions": interactions}, total_count=len(interactions))


@app.get("/api/v1/wallets/{address}/relationships", dependencies=[Depends(_require_auth)])
def api_wallet_relationships(
    address: str,
    depth: int = Query(default=2, ge=1, le=3),
    max_nodes: int = Query(default=150, ge=1, le=300),
    window_days: int = Query(default=90, ge=1, le=365),
) -> Any:
    """Bounded ego graph with OBSERVED edges and INFERRED connected groups."""
    norm = normalize_address(address)
    if norm is None:
        return _error_response(
            422, code="INVALID_ADDRESS", message=f"Invalid EVM address: {address}"
        )
    engine = create_db_engine()
    with engine.connect() as conn:
        graph = get_wallet_relationships_data(
            conn,
            address=norm,
            window_days=window_days,
            depth=depth,
            max_nodes=max_nodes,
        )
    if graph is None:
        return _not_ingested_resp(norm)
    return _envelope(graph, truncated=graph["truncated"], total_count=len(graph["edges"]))


@app.get(
    "/api/v1/wallets/{addr_a}/common-counterparties/{addr_b}",
    dependencies=[Depends(_require_auth)],
)
def api_common_counterparties(
    addr_a: str,
    addr_b: str,
    window_days: int = Query(default=90, ge=1, le=365),
) -> Any:
    """Shared counterparties and Jaccard similarity between two wallets."""
    na, nb = normalize_address(addr_a), normalize_address(addr_b)
    if na is None or nb is None:
        return _error_response(422, code="INVALID_ADDRESS", message="Invalid EVM address(es)")
    engine = create_db_engine()
    with engine.connect() as conn:
        data = get_common_counterparties_data(conn, addr_a=na, addr_b=nb, window_days=window_days)
    return _envelope(data, total_count=data["shared_count"])


@app.get("/api/v1/paths", dependencies=[Depends(_require_auth)])
def api_paths(
    from_address: str = Query(..., alias="from"),
    to_address: str = Query(..., alias="to"),
    max_hops: int = Query(default=4, ge=1, le=4),
    window_days: int = Query(default=90, ge=1, le=365),
) -> Any:
    """Bounded observed transfer paths between two wallets."""
    nf, nt = normalize_address(from_address), normalize_address(to_address)
    if nf is None or nt is None:
        return _error_response(422, code="INVALID_ADDRESS", message="Invalid EVM address(es)")
    engine = create_db_engine()
    with engine.connect() as conn:
        paths = get_paths_data(
            conn, from_addr=nf, to_addr=nt, window_days=window_days, max_hops=max_hops
        )
    return _envelope({"paths": paths}, total_count=len(paths))


_LIVE_JOB_PROGRESS: dict[str, dict[str, Any]] = {}


def _run_queued_jobs_bg() -> None:
    """Execute queued ingestion jobs in the background for Railway single-API deploys."""
    settings = get_settings()
    engine = create_db_engine(settings.database_url)
    active_jid: str | None = None

    def _on_progress(jid: str, payload: dict[str, Any]) -> None:
        nonlocal active_jid
        active_jid = jid
        _LIVE_JOB_PROGRESS[jid] = payload

    try:
        with engine.begin() as conn:
            result = process_next_queued_job(conn, settings, progress_cb=_on_progress)
        if result:
            logger.info(
                "job.bg.done",
                job_id=result.get("job_id"),
                status=result.get("status"),
                address=result.get("address"),
            )
    except Exception as exc:
        logger.error(
            "job.bg.failed",
            error_type=type(exc).__name__,
            error=str(exc),
            exc_info=True,
        )
    finally:
        if active_jid is not None:
            _LIVE_JOB_PROGRESS.pop(active_jid, None)


@app.post(
    "/api/v1/wallets/{address}/ingestion",
    status_code=202,
    dependencies=[Depends(_require_auth)],
)
def api_request_ingestion(
    address: str,
    request: Request,
    background_tasks: BackgroundTasks,
    days: int = Query(default=180, ge=1, le=365),
) -> Any:
    """Queue an on-demand ingestion job (budgeted per key per day)."""
    norm = normalize_address(address)
    if norm is None:
        return _error_response(
            422, code="INVALID_ADDRESS", message=f"Invalid EVM address: {address}"
        )
    settings = get_settings()
    req_by = request.headers.get("X-API-Key", "local")[:12]
    engine = create_db_engine(settings.database_url)
    with engine.begin() as conn:
        job, err = create_ingestion_job(
            conn,
            address=norm,
            chain_id=settings.default_chain_id,
            days=days,
            requested_by=req_by,
            daily_limit=settings.ingest_requests_per_key_per_day,
        )
    if err == "BUDGET_EXCEEDED":
        return _error_response(
            429,
            code="BUDGET_EXCEEDED",
            message="Daily ingestion request budget exceeded.",
        )
    logger.info("job.queued", job_id=job.get("job_id") if job else None, address=norm, days=days)
    background_tasks.add_task(_run_queued_jobs_bg)
    return _envelope(job, total_count=1)


@app.get("/api/v1/jobs/{job_id}", dependencies=[Depends(_require_auth)])
def api_job_status(job_id: str) -> Any:
    """Retrieve status and progress for an async ingestion job."""
    engine = create_db_engine()
    with engine.connect() as conn:
        row = conn.execute(
            text(
                """
                SELECT job_id, job_type, status, address, progress, error, created_at, finished_at
                FROM ops.jobs
                WHERE job_id = :jid
                """
            ),
            {"jid": job_id},
        ).fetchone()
    if row is None:
        return _error_response(404, code="NOT_FOUND", message=f"Job {job_id} not found.")
    status_val = str(row[2])
    progress_val = row[4]
    if status_val in ("QUEUED", "RUNNING"):
        live = _LIVE_JOB_PROGRESS.get(job_id)
        if live is not None:
            progress_val = live
        elif not isinstance(progress_val, dict):
            progress_val = {
                "percent": 4 if status_val == "QUEUED" else 8,
                "stage": status_val,
                "label": (
                    "Queued — starting ingestion worker..."
                    if status_val == "QUEUED"
                    else "Running ingestion pipeline..."
                ),
                "records_fetched": 0,
            }
    return _envelope(
        {
            "job_id": str(row[0]),
            "job_type": str(row[1]),
            "status": status_val,
            "address": row[3],
            "progress": progress_val,
            "error": row[5],
            "created_at": row[6].isoformat() if row[6] else None,
            "finished_at": row[7].isoformat() if row[7] else None,
        },
        total_count=1,
    )


@app.get("/api/v1/ruleset", dependencies=[Depends(_require_auth)])
def api_ruleset() -> dict[str, Any]:
    """Return current ruleset version, SHA-256, and configuration."""
    settings = get_settings()
    cfg, sha = load_ruleset(Path(settings.ruleset_path))
    return _envelope(
        {"ruleset_version": cfg["ruleset_version"], "sha256": sha, "config": cfg},
        ruleset_version=cfg["ruleset_version"],
        total_count=1,
    )


@app.get("/api/v1/rules", dependencies=[Depends(_require_auth)])
def api_rules() -> dict[str, Any]:
    """Return rule catalogue."""
    settings = get_settings()
    cfg, _ = load_ruleset(Path(settings.ruleset_path))
    rules = [{"rule_id": k, **v} for k, v in cfg["rules"].items()]
    return _envelope({"rules": rules}, total_count=len(rules))


@app.get("/api/v1/rules/{rule_id}", dependencies=[Depends(_require_auth)])
def api_rule_detail(rule_id: str) -> Any:
    """Return single rule configuration."""
    settings = get_settings()
    cfg, _ = load_ruleset(Path(settings.ruleset_path))
    rid = rule_id.upper()
    if rid not in cfg["rules"]:
        return _error_response(404, code="NOT_FOUND", message=f"Unknown rule {rid}")
    return _envelope({"rule_id": rid, **cfg["rules"][rid]}, total_count=1)


@app.get("/api/v1/labels/sources", dependencies=[Depends(_require_auth)])
def api_label_sources() -> dict[str, Any]:
    """Return active label sources."""
    engine = create_db_engine()
    with engine.connect() as conn:
        status = get_system_status(conn)
    return _envelope(
        {"sources": status["label_snapshots"]}, total_count=len(status["label_snapshots"])
    )


@app.get("/api/v1/labels/{address}", dependencies=[Depends(_require_auth)])
def api_address_labels(address: str) -> Any:
    """Return active labels for an EVM address."""
    norm = normalize_address(address)
    if norm is None:
        return _error_response(
            422, code="INVALID_ADDRESS", message=f"Invalid EVM address: {address}"
        )
    engine = create_db_engine()
    with engine.connect() as conn:
        rows = conn.execute(
            text(
                """
                SELECT al.label_type, al.label_value, al.source_ref,
                       al.listed_at, al.tickers, ls.name
                FROM core.address_labels al
                JOIN core.label_sources ls ON ls.source_id = al.source_id
                WHERE al.address = :addr AND al.is_active = TRUE AND ls.is_current = TRUE
                """
            ),
            {"addr": norm},
        ).fetchall()
    items = [
        {
            "label_type": r[0],
            "label_value": r[1],
            "source_ref": r[2],
            "listed_at": r[3].isoformat() if r[3] else None,
            "tickers": r[4],
            "source": r[5],
        }
        for r in rows
    ]
    return _envelope({"address": norm, "labels": items}, total_count=len(items))


@app.get("/api/v1/evidence/{finding_id}", dependencies=[Depends(_require_auth)])
def api_finding_evidence(finding_id: str) -> Any:
    """Return concrete evidence rows for a finding."""
    engine = create_db_engine()
    with engine.connect() as conn:
        rows = conn.execute(
            text(
                """
                SELECT evidence_id, evidence_type, evidence_kind, tx_hash,
                       address_from, address_to, amount_display, block_time
                FROM risk.finding_evidence
                WHERE finding_id = :fid
                ORDER BY evidence_id ASC
                """
            ),
            {"fid": finding_id},
        ).fetchall()
    if not rows:
        return _error_response(
            404, code="NOT_FOUND", message=f"No evidence for finding {finding_id}"
        )
    items = [
        {
            "evidence_id": int(r[0]),
            "evidence_type": r[1],
            "evidence_kind": r[2],
            "tx_hash": r[3],
            "from_address": r[4],
            "to_address": r[5],
            "amount_display": r[6],
            "block_time": r[7].isoformat() if r[7] else None,
        }
        for r in rows
    ]
    return _envelope({"finding_id": finding_id, "evidence": items}, total_count=len(items))


@app.get("/api/v1/data-quality/latest", dependencies=[Depends(_require_auth)])
def api_dq_latest() -> dict[str, Any]:
    """Return latest DQ check results from ops.dq_results."""
    engine = create_db_engine()
    with engine.connect() as conn:
        rows = conn.execute(
            text(
                """
                SELECT DISTINCT ON (check_name)
                  check_name, scope, status, observed, checked_at
                FROM ops.dq_results
                ORDER BY check_name, checked_at DESC
                """
            )
        ).fetchall()
    items = [
        {
            "check_name": r[0],
            "scope": r[1],
            "status": r[2],
            "observed": r[3],
            "checked_at": r[4].isoformat(),
        }
        for r in rows
    ]
    return _envelope({"checks": items}, total_count=len(items))


class ChatRequest(BaseModel):
    """Request body for POST /api/v1/chat."""

    message: str = Field(..., min_length=1, max_length=2000)
    session_id: str | None = None


@app.post("/api/v1/chat", dependencies=[Depends(_require_auth)])
async def api_chat(req: ChatRequest) -> Any:
    """Run AI investigator turn with real tool calls, grounding check, and trace persistence."""
    settings = get_settings()
    if not settings.enable_chat:
        return _error_response(503, code="PROVIDER_UNAVAILABLE", message="Chat is disabled.")

    providers = load_active_providers(Path(settings.llm_providers_config))
    if not providers:
        return _error_response(503, code="PROVIDER_UNAVAILABLE", message="No LLM keys configured.")

    collected_outputs: list[dict[str, Any]] = []
    engine = create_db_engine(settings.database_url)
    history: list[dict[str, str]] = []
    if req.session_id:
        with engine.connect() as conn:
            hist_rows = conn.execute(
                text(
                    """
                    SELECT user_message, final_answer
                    FROM ops.chat_traces
                    WHERE session_id = :sid
                    ORDER BY created_at DESC
                    LIMIT 6
                    """
                ),
                {"sid": req.session_id},
            ).fetchall()
        for u_msg, a_msg in reversed(hist_rows):
            if u_msg:
                history.append({"role": "user", "content": str(u_msg)})
            if a_msg:
                history.append({"role": "assistant", "content": str(a_msg)})

    async def _executor(name: str, args: dict[str, Any]) -> dict[str, Any]:
        with engine.begin() as conn:
            if name == "get_data_status":
                out: dict[str, Any] = get_system_status(conn)
            elif name == "list_watchlist_wallets":
                band = args.get("band")
                out = {"wallets": list_watchlist_wallets(conn, band=str(band) if band else None)}
            elif name == "get_wallet_profile":
                addr = normalize_address(str(args.get("address", "")))
                if addr is None:
                    out = {"error": {"code": "INVALID_ADDRESS"}}
                else:
                    p = get_wallet_profile_data(
                        conn,
                        address=addr,
                        protocol_registry_path=Path(settings.protocol_registry_path),
                        chain_id=settings.default_chain_id,
                        window_days=int(args.get("window_days", 90)),
                    )
                    out = p if p is not None else {"error": {"code": "WALLET_NOT_INGESTED"}}
            elif name == "get_wallet_risk_score":
                addr = normalize_address(str(args.get("address", "")))
                if addr is None:
                    out = {"error": {"code": "INVALID_ADDRESS"}}
                else:
                    r = get_wallet_risk(
                        conn,
                        address=addr,
                        ruleset_path=Path(settings.ruleset_path),
                        chain_id=settings.default_chain_id,
                        window_days=int(args.get("window_days", 90)),
                        recompute=bool(args.get("recompute", False)),
                    )
                    out = r if r is not None else {"error": {"code": "WALLET_NOT_INGESTED"}}
            elif name == "get_wallet_relationships":
                addr = normalize_address(str(args.get("address", "")))
                if addr is None:
                    out = {"error": {"code": "INVALID_ADDRESS"}}
                else:
                    g = get_wallet_relationships_data(
                        conn,
                        address=addr,
                        window_days=int(args.get("window_days", 90)),
                        depth=min(3, max(1, int(args.get("depth", 2)))),
                    )
                    out = g if g is not None else {"error": {"code": "WALLET_NOT_INGESTED"}}
            elif name == "get_common_counterparties":
                na = normalize_address(str(args.get("address_a", "")))
                nb = normalize_address(str(args.get("address_b", "")))
                if na is None or nb is None:
                    out = {"error": {"code": "INVALID_ADDRESS"}}
                else:
                    out = get_common_counterparties_data(
                        conn,
                        addr_a=na,
                        addr_b=nb,
                        window_days=int(args.get("window_days", 90)),
                    )
            elif name == "find_connection_paths":
                nf = normalize_address(str(args.get("from_address", "")))
                nt = normalize_address(str(args.get("to_address", "")))
                if nf is None or nt is None:
                    out = {"error": {"code": "INVALID_ADDRESS"}}
                else:
                    paths = get_paths_data(
                        conn,
                        from_addr=nf,
                        to_addr=nt,
                        window_days=int(args.get("window_days", 90)),
                        max_hops=min(4, max(1, int(args.get("max_hops", 4)))),
                    )
                    out = {"paths": paths}
            else:
                out = {"error": {"code": "NOT_FOUND", "message": f"Unknown tool {name}"}}
        collected_outputs.append(out)
        return out

    chat_start = time.perf_counter()
    try:
        turn = await run_agent_turn(
            req.message,
            tool_executor=_executor,
            providers=providers,
            history=history,
            max_iterations=settings.max_tool_iterations,
        )
    except Exception as exc:
        logger.error(
            "ai.chat.failed",
            duration_ms=round((time.perf_counter() - chat_start) * 1000, 1),
            error_type=type(exc).__name__,
            error=str(exc),
            exc_info=True,
        )
        return _error_response(
            503,
            code="PROVIDER_UNAVAILABLE",
            message=f"AI provider call failed ({type(exc).__name__}): {exc}",
        )
    grounding = check_grounding(turn.answer, collected_outputs, user_message=req.message)
    logger.info(
        "ai.chat.ok",
        provider=turn.provider,
        model=turn.model,
        tool_count=len(turn.tool_trace),
        grounded=grounding.grounded,
        checked_tx=grounding.checked_tx_count,
        checked_addr=grounding.checked_address_count,
        ungrounded=len(grounding.ungrounded_tx_hashes) + len(grounding.ungrounded_addresses),
        duration_ms=round((time.perf_counter() - chat_start) * 1000, 1),
    )

    trace_id = str(uuid.uuid4())
    sess_id = req.session_id or str(uuid.uuid4())
    with engine.begin() as conn:
        conn.execute(
            text(
                """
                INSERT INTO ops.chat_traces (
                  trace_id, session_id, model, user_message, tool_calls, final_answer, grounding
                )
                VALUES (
                  :tid, :sid, :model, :msg, CAST(:tc AS jsonb), :ans, CAST(:gr AS jsonb)
                )
                """
            ),
            {
                "tid": trace_id,
                "sid": sess_id,
                "model": f"{turn.provider}/{turn.model}",
                "msg": req.message,
                "tc": json.dumps([asdict(t) for t in turn.tool_trace]),
                "ans": turn.answer,
                "gr": json.dumps(asdict(grounding)),
            },
        )

    return _envelope(
        {
            "trace_id": trace_id,
            "session_id": sess_id,
            "provider": turn.provider,
            "model": turn.model,
            "answer": turn.answer,
            "tool_trace": [asdict(t) for t in turn.tool_trace],
            "grounding": asdict(grounding),
        },
        total_count=len(turn.tool_trace),
    )

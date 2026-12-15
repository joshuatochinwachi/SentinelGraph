"""FastAPI application entrypoint."""

from __future__ import annotations

from fastapi import FastAPI

from sentinelgraph import __version__

app = FastAPI(
    title="SentinelGraph API",
    version=__version__,
    description="Deterministic blockchain wallet intelligence REST API.",
)


@app.get("/health")
def health() -> dict[str, str]:
    """Liveness probe."""
    return {"status": "ok", "version": __version__}

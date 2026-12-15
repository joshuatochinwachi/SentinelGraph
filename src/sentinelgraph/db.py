"""Database engine helpers and test-environment safety guards."""

from __future__ import annotations

from urllib.parse import urlparse

from sqlalchemy import Engine, create_engine

from sentinelgraph.config import Settings, get_settings


def get_db_name(database_url: str) -> str:
    """Extract database name from a PostgreSQL connection URL."""
    parsed = urlparse(database_url)
    return parsed.path.lstrip("/").split("?")[0]


def assert_safe_test_db(settings: Settings | None = None) -> None:
    """Refuse to run destructive test operations outside SG_ENV=test and sentinelgraph_test."""
    cfg = settings or get_settings()
    if cfg.sg_env != "test":
        raise RuntimeError(f"Refusing test DB operation: SG_ENV must be 'test', got {cfg.sg_env!r}")
    db_name = get_db_name(cfg.database_url)
    if db_name != "sentinelgraph_test":
        raise RuntimeError(
            f"Refusing test DB operation: database must be 'sentinelgraph_test', got {db_name!r}"
        )


def create_db_engine(database_url: str | None = None) -> Engine:
    """Create a SQLAlchemy engine using the configured DATABASE_URL."""
    url = database_url or get_settings().database_url
    return create_engine(url, pool_pre_ping=True)

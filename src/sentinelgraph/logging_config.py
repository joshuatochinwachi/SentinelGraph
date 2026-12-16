"""Structured, non-spammy logging configuration for SentinelGraph API and MCP."""

from __future__ import annotations

import logging
import sys

import structlog

_QUIET_PATHS = ("/health", "/ready", "/favicon.ico")


class _HealthProbeFilter(logging.Filter):
    """Suppress repetitive 2xx/3xx/404 probe noise from uvicorn.access."""

    def filter(self, record: logging.LogRecord) -> bool:
        msg = record.getMessage()
        if any(f'"{p} ' in msg or f" {p} " in msg for p in _QUIET_PATHS):
            return " 500 " in msg or " 502 " in msg or " 503 " in msg
        return True


def configure_logging(level: str = "INFO") -> None:
    """Configure stdlib + structlog to stdout with clean single-line output."""
    numeric_level = getattr(logging, level.upper(), logging.INFO)

    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=numeric_level,
        force=True,
    )

    for noisy in ("httpx", "httpcore"):
        logging.getLogger(noisy).setLevel(logging.WARNING)

    uvicorn_access = logging.getLogger("uvicorn.access")
    uvicorn_access.addFilter(_HealthProbeFilter())

    structlog.configure(
        processors=[
            structlog.stdlib.add_log_level,
            structlog.stdlib.add_logger_name,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.dev.ConsoleRenderer(colors=False),
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> structlog.stdlib.BoundLogger:
    """Return a bound structlog logger."""
    return structlog.get_logger(name)

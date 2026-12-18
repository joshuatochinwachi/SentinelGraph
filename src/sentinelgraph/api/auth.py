"""API key authentication and per-key sliding-window rate limiting (T4.1)."""

from __future__ import annotations

import hashlib
import time
from collections import defaultdict, deque

from fastapi import Request


class InMemoryRateLimiter:
    """Per-key sliding 60-second rate limiter."""

    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def check_and_record(self, key_id: str, limit_per_minute: int) -> tuple[bool, int]:
        """Return (allowed, retry_after_seconds)."""
        now = time.monotonic()
        q = self._hits[key_id]
        while q and now - q[0] >= 60.0:
            q.popleft()
        if len(q) >= limit_per_minute:
            retry = max(1, int(60.0 - (now - q[0])))
            return False, retry
        q.append(now)
        return True, 0


_RATE_LIMITER = InMemoryRateLimiter()


def hash_api_key(raw_key: str) -> str:
    """Return SHA-256 hex digest of an API key."""
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()


def verify_api_key_and_rate_limit(
    request: Request,
    *,
    allowed_hashes_csv: str,
    rate_limit_per_minute: int = 60,
) -> tuple[str | None, int | None]:
    """Validate X-API-Key (if API_KEYS_HASHED is configured) and enforce rate limit.

    Returns (error_code, retry_after_seconds) or (None, None) when allowed.
    """
    allowed = {h.strip().lower() for h in allowed_hashes_csv.split(",") if h.strip()}
    raw_key = request.headers.get("X-API-Key", "").strip()

    if allowed:
        if not raw_key:
            return "UNAUTHORIZED", None
        key_hash = hash_api_key(raw_key)
        if key_hash not in allowed:
            return "UNAUTHORIZED", None
        key_id = key_hash[:12]
    else:
        # Local/test mode without configured API_KEYS_HASHED
        xff = request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
        client_host = xff or (request.client.host if request.client else "anonymous")
        key_id = hash_api_key(raw_key)[:12] if raw_key else f"ip:{client_host}"

    ok, retry = _RATE_LIMITER.check_and_record(key_id, rate_limit_per_minute)
    if not ok:
        return "RATE_LIMITED", retry
    return None, None

"""Etherscan V2 API client (Phase 1: normal transactions)."""

from __future__ import annotations

import hashlib
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import httpx

from sentinelgraph.ingest.limiter import DailyBudgetTracker, TokenBucketLimiter


class ProviderError(RuntimeError):
    """Base error for blockchain data provider failures."""


class ProviderAuthError(ProviderError):
    """Permanent provider error (invalid API key, unsupported chain)."""


class ProviderRateLimitError(ProviderError):
    """Transient provider rate-limit error (including HTTP 200 in-body rate limit)."""


class ProviderTransientError(ProviderError):
    """Transient HTTP 5xx, timeout, or transport failure."""


@dataclass(frozen=True)
class EtherscanPageResult:
    """Result of a single Etherscan V2 API page request."""

    records: list[dict[str, Any]]
    http_status: int
    provider_status: str
    response_sha256: str
    duration_ms: int
    redacted_params: dict[str, Any]


def redact_params(params: dict[str, Any]) -> dict[str, Any]:
    """Return a copy of request parameters with any API key redacted."""
    return {k: ("***REDACTED***" if "key" in k.lower() else v) for k, v in params.items()}


class EtherscanClient:
    """Rate-limited, budget-aware Etherscan V2 client."""

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.etherscan.io/v2/api",
        rps: float = 2.5,
        daily_budget: int = 80000,
        max_retries: int = 3,
        backoff_base: float = 1.0,
        timeout: float = 20.0,
        http_client: httpx.Client | None = None,
        limiter: TokenBucketLimiter | None = None,
        budget: DailyBudgetTracker | None = None,
        sleeper: Callable[[float], None] = time.sleep,
    ) -> None:
        if not api_key:
            raise ValueError("ETHERSCAN_API_KEY is required")
        self.api_key = api_key
        self.base_url = base_url
        self.max_retries = max_retries
        self.backoff_base = backoff_base
        self._sleeper = sleeper
        self._owns_client = http_client is None
        self._client = http_client or httpx.Client(timeout=timeout)
        self.limiter = limiter or TokenBucketLimiter(rps, sleeper=sleeper)
        self.budget = budget or DailyBudgetTracker(daily_budget)

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> EtherscanClient:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def fetch_normal_txs(
        self,
        address: str,
        chain_id: int = 1,
        startblock: int = 0,
        endblock: int = 99999999,
        page: int = 1,
        offset: int = 1000,
        sort: str = "asc",
    ) -> EtherscanPageResult:
        """Fetch one page of normal transactions (`txlist`) with in-body error handling."""
        params: dict[str, Any] = {
            "chainid": str(chain_id),
            "module": "account",
            "action": "txlist",
            "address": address.lower(),
            "startblock": str(startblock),
            "endblock": str(endblock),
            "page": str(page),
            "offset": str(offset),
            "sort": sort,
            "apikey": self.api_key,
        }
        redacted = redact_params(params)

        last_exc: Exception | None = None
        for attempt in range(self.max_retries + 1):
            self.limiter.acquire()
            self.budget.consume(1)
            t0 = time.monotonic()
            try:
                resp = self._client.get(self.base_url, params=params)
            except httpx.HTTPError as exc:
                last_exc = ProviderTransientError(f"Transport error: {exc}")
                if attempt < self.max_retries:
                    self._sleeper(self.backoff_base * (2**attempt))
                    continue
                raise last_exc from exc

            duration_ms = int((time.monotonic() - t0) * 1000)
            raw_bytes = resp.content
            sha256 = hashlib.sha256(raw_bytes).hexdigest()

            if resp.status_code >= 500 or resp.status_code == 429:
                last_exc = ProviderTransientError(f"HTTP {resp.status_code}")
                if attempt < self.max_retries:
                    self._sleeper(self.backoff_base * (2**attempt))
                    continue
                raise last_exc

            if resp.status_code >= 400:
                raise ProviderAuthError(f"HTTP {resp.status_code}: {resp.text[:200]}")

            data = resp.json()
            status = str(data.get("status", ""))
            message = str(data.get("message", ""))
            result = data.get("result")

            if status == "1" and isinstance(result, list):
                return EtherscanPageResult(
                    records=result,
                    http_status=resp.status_code,
                    provider_status=status,
                    response_sha256=sha256,
                    duration_ms=duration_ms,
                    redacted_params=redacted,
                )

            result_text = str(result or "")
            combined = f"{message} {result_text}".lower()

            if "no transactions found" in combined or "no records found" in combined:
                return EtherscanPageResult(
                    records=[],
                    http_status=resp.status_code,
                    provider_status=status,
                    response_sha256=sha256,
                    duration_ms=duration_ms,
                    redacted_params=redacted,
                )

            if "rate limit" in combined:
                last_exc = ProviderRateLimitError(f"In-body rate limit: {result_text or message}")
                if attempt < self.max_retries:
                    self._sleeper(self.backoff_base * (2**attempt))
                    continue
                raise last_exc

            if "invalid api key" in combined or "notok" in message.lower():
                raise ProviderAuthError(f"Provider error: {message} - {result_text[:200]}")

            raise ProviderError(f"Unexpected Etherscan response: {message} - {result_text[:200]}")

        raise last_exc or ProviderError("Etherscan request failed")

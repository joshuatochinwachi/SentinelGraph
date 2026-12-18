"""Etherscan V2 API extraction client (txlist, txlistinternal, tokentx, eth_getCode)."""

from __future__ import annotations

import hashlib
import time
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import httpx

from sentinelgraph.extract.limiter import DailyBudgetTracker, TokenBucketLimiter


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


def compute_token_transfer_keys(
    records: list[dict[str, Any]],
    chain_id: int = 1,
) -> list[tuple[str, dict[str, Any]]]:
    """Compute deterministic surrogate natural keys for Etherscan tokentx (DEC-052).

    Etherscan V2 tokentx omits logIndex. Key is:
    sha256(chain_id:tx_hash:block_number:contract:from:to:value:occurrence_ordinal)
    where occurrence_ordinal disambiguates identical transfers in the same tx.
    """
    counts: dict[tuple[str, str, str, str, str, str], int] = defaultdict(int)
    out: list[tuple[str, dict[str, Any]]] = []
    for rec in records:
        tx_hash = str(rec.get("hash") or "").strip().lower()
        block_num = str(rec.get("blockNumber") or "").strip()
        contract = str(rec.get("contractAddress") or "").strip().lower()
        from_addr = str(rec.get("from") or "").strip().lower()
        to_addr = str(rec.get("to") or "").strip().lower()
        value_raw = str(rec.get("value") or "").strip()

        base_tuple = (tx_hash, block_num, contract, from_addr, to_addr, value_raw)
        ordinal = counts[base_tuple]
        counts[base_tuple] += 1

        raw_key = (
            f"{chain_id}:{tx_hash}:{block_num}:{contract}:"
            f"{from_addr}:{to_addr}:{value_raw}:{ordinal}"
        )
        key_hash = hashlib.sha256(raw_key.encode("utf-8")).hexdigest()
        out.append((key_hash, rec))
    return out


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

    def _request_with_retry(self, params: dict[str, Any]) -> tuple[dict[str, Any], int, str, int]:
        """Execute an Etherscan V2 GET request with rate limiting, budget, and retries."""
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
            sha256 = hashlib.sha256(resp.content).hexdigest()

            if resp.status_code >= 500 or resp.status_code == 429:
                last_exc = ProviderTransientError(f"HTTP {resp.status_code}")
                if attempt < self.max_retries:
                    self._sleeper(self.backoff_base * (2**attempt))
                    continue
                raise last_exc

            if resp.status_code >= 400:
                raise ProviderAuthError(f"HTTP {resp.status_code}: {resp.text[:200]}")

            data = resp.json()
            if not isinstance(data, dict):
                raise ProviderError("Unexpected non-dict Etherscan response")
            return data, resp.status_code, sha256, duration_ms

        raise last_exc or ProviderError("Etherscan request failed")

    def _fetch_account_action(
        self,
        action: str,
        address: str,
        *,
        chain_id: int = 1,
        startblock: int = 0,
        endblock: int = 99999999,
        page: int = 1,
        offset: int = 1000,
        sort: str = "asc",
    ) -> EtherscanPageResult:
        """Fetch one page from Etherscan account module (`txlist`, `txlistinternal`, `tokentx`)."""
        params: dict[str, Any] = {
            "chainid": str(chain_id),
            "module": "account",
            "action": action,
            "address": address.lower(),
            "startblock": str(startblock),
            "endblock": str(endblock),
            "page": str(page),
            "offset": str(offset),
            "sort": sort,
            "apikey": self.api_key,
        }
        redacted = redact_params(params)

        for attempt in range(self.max_retries + 1):
            data, http_status, sha256, duration_ms = self._request_with_retry(params)
            status = str(data.get("status", ""))
            message = str(data.get("message", ""))
            result = data.get("result")

            if status == "1" and isinstance(result, list):
                return EtherscanPageResult(
                    records=result,
                    http_status=http_status,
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
                    http_status=http_status,
                    provider_status=status,
                    response_sha256=sha256,
                    duration_ms=duration_ms,
                    redacted_params=redacted,
                )

            if "rate limit" in combined:
                if attempt < self.max_retries:
                    self._sleeper(self.backoff_base * (2**attempt))
                    continue
                raise ProviderRateLimitError(f"In-body rate limit: {result_text or message}")

            if "invalid api key" in combined or "notok" in message.lower():
                raise ProviderAuthError(f"Provider error: {message} - {result_text[:200]}")

            raise ProviderError(f"Unexpected Etherscan response: {message} - {result_text[:200]}")

        raise ProviderError("Etherscan account request failed")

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
        """Fetch one page of normal transactions (`txlist`)."""
        return self._fetch_account_action(
            "txlist",
            address,
            chain_id=chain_id,
            startblock=startblock,
            endblock=endblock,
            page=page,
            offset=offset,
            sort=sort,
        )

    def fetch_internal_txs(
        self,
        address: str,
        chain_id: int = 1,
        startblock: int = 0,
        endblock: int = 99999999,
        page: int = 1,
        offset: int = 1000,
        sort: str = "asc",
    ) -> EtherscanPageResult:
        """Fetch one page of internal transfers (`txlistinternal`)."""
        return self._fetch_account_action(
            "txlistinternal",
            address,
            chain_id=chain_id,
            startblock=startblock,
            endblock=endblock,
            page=page,
            offset=offset,
            sort=sort,
        )

    def fetch_token_txs(
        self,
        address: str,
        chain_id: int = 1,
        startblock: int = 0,
        endblock: int = 99999999,
        page: int = 1,
        offset: int = 1000,
        sort: str = "asc",
    ) -> EtherscanPageResult:
        """Fetch one page of ERC-20 token transfers (`tokentx`)."""
        return self._fetch_account_action(
            "tokentx",
            address,
            chain_id=chain_id,
            startblock=startblock,
            endblock=endblock,
            page=page,
            offset=offset,
            sort=sort,
        )

    def fetch_code(self, address: str, chain_id: int = 1) -> str:
        """Call proxy eth_getCode to classify EOA vs CONTRACT (DEC-058)."""
        params: dict[str, Any] = {
            "chainid": str(chain_id),
            "module": "proxy",
            "action": "eth_getCode",
            "address": address.lower(),
            "tag": "latest",
            "apikey": self.api_key,
        }
        data, _, _, _ = self._request_with_retry(params)
        if "error" in data and isinstance(data["error"], dict):
            raise ProviderError(f"eth_getCode error: {data['error']}")
        return str(data.get("result") or "0x")

    def fetch_latest_block(self, chain_id: int = 1) -> int:
        """Call proxy eth_blockNumber and return the latest block height as int."""
        params: dict[str, Any] = {
            "chainid": str(chain_id),
            "module": "proxy",
            "action": "eth_blockNumber",
            "apikey": self.api_key,
        }
        data, _, _, _ = self._request_with_retry(params)
        if "error" in data and isinstance(data["error"], dict):
            raise ProviderError(f"eth_blockNumber error: {data['error']}")
        raw_hex = str(data.get("result") or "0x0")
        return int(raw_hex, 16)

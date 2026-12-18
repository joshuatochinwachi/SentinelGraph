"""Keyed Blockscout PRO (/v2/api) extraction adapter for DQ-05 reconciliation (T2.4)."""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import httpx

from sentinelgraph.extract.etherscan import ProviderAuthError, ProviderError, ProviderTransientError
from sentinelgraph.extract.limiter import DailyBudgetTracker, TokenBucketLimiter


@dataclass(frozen=True)
class ReconciliationResult:
    """Comparison of Etherscan vs Blockscout token-transfer coverage (AC-ING-10 / DQ-05)."""

    address: str
    status: str  # PASS | WARN
    etherscan_tx_count: int
    blockscout_tx_count: int
    only_in_etherscan: list[str]
    only_in_blockscout: list[str]


class BlockscoutClient:
    """Rate-limited keyed Blockscout PRO client (/v2/api)."""

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.blockscout.com",
        rps: float = 4.0,
        daily_budget: int = 2000,
        timeout: float = 20.0,
        http_client: httpx.Client | None = None,
        limiter: TokenBucketLimiter | None = None,
        budget: DailyBudgetTracker | None = None,
        sleeper: Callable[[float], None] = time.sleep,
    ) -> None:
        if not api_key:
            raise ValueError("BLOCKSCOUT_API_KEY is required")
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self._owns_client = http_client is None
        self._client = http_client or httpx.Client(timeout=timeout)
        self.limiter = limiter or TokenBucketLimiter(rps, sleeper=sleeper)
        self.budget = budget or DailyBudgetTracker(daily_budget)

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def __enter__(self) -> BlockscoutClient:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def fetch_token_txs(
        self,
        address: str,
        *,
        chain_id: int = 1,
        startblock: int = 0,
        endblock: int = 99999999,
        page: int = 1,
        offset: int = 100,
    ) -> list[dict[str, Any]]:
        """Fetch ERC-20 token transfers via Blockscout PRO Etherscan-compatible /v2/api."""
        self.limiter.acquire()
        self.budget.consume(1)
        url = f"{self.base_url}/v2/api"
        params = {
            "chain_id": str(chain_id),
            "module": "account",
            "action": "tokentx",
            "address": address.lower(),
            "startblock": str(startblock),
            "endblock": str(endblock),
            "page": str(page),
            "offset": str(offset),
            "apikey": self.api_key,
        }
        try:
            resp = self._client.get(url, params=params)
        except httpx.HTTPError as exc:
            raise ProviderTransientError(f"Blockscout transport error: {exc}") from exc

        if resp.status_code in (401, 403):
            raise ProviderAuthError(f"Blockscout auth error HTTP {resp.status_code}")
        if resp.status_code >= 500 or resp.status_code == 429:
            raise ProviderTransientError(f"Blockscout transient HTTP {resp.status_code}")
        resp.raise_for_status()

        data = resp.json()
        result = data.get("result")
        if str(data.get("status", "")) == "1" and isinstance(result, list):
            return result
        msg = f"{data.get('message', '')} {result or ''}".lower()
        if "no transactions found" in msg or "no records found" in msg or result == []:
            return []
        raise ProviderError(f"Blockscout unexpected response: {msg[:200]}")


def reconcile_wallet_tokentx(
    address: str,
    etherscan_tx_hashes: set[str],
    blockscout_records: list[dict[str, Any]],
) -> ReconciliationResult:
    """Compare Etherscan vs Blockscout token-transfer tx_hash sets (AC-ING-10)."""
    bs_hashes = {
        str(r.get("hash") or "").strip().lower() for r in blockscout_records if r.get("hash")
    }
    es_hashes = {h.strip().lower() for h in etherscan_tx_hashes if h}

    only_es = sorted(es_hashes - bs_hashes)
    only_bs = sorted(bs_hashes - es_hashes)
    status = "PASS" if (not only_es and not only_bs) else "WARN"

    return ReconciliationResult(
        address=address.lower(),
        status=status,
        etherscan_tx_count=len(es_hashes),
        blockscout_tx_count=len(bs_hashes),
        only_in_etherscan=only_es[:20],
        only_in_blockscout=only_bs[:20],
    )

"""Unit tests for Etherscan V2 adapter, rate limiter, and in-body error handling."""

from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest
import respx

from sentinelgraph.extract.etherscan import (
    EtherscanClient,
    ProviderAuthError,
    ProviderRateLimitError,
)
from sentinelgraph.extract.limiter import TokenBucketLimiter

FIXTURE_PATH = (
    Path(__file__).resolve().parents[1]
    / "fixtures"
    / "spikes"
    / "etherscan_ofac_tornado_router_txlist.json"
)


class FakeClock:
    """Deterministic fake clock & sleeper for AC-ING-03 rate-limit testing."""

    def __init__(self) -> None:
        self.now = 100.0
        self.call_times: list[float] = []

    def clock(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += seconds


def test_rate_limiter_never_exceeds_configured_rps() -> None:
    """AC-ING-03: client never exceeds configured requests per second."""
    fc = FakeClock()
    limiter = TokenBucketLimiter(rate_per_sec=2.5, clock=fc.clock, sleeper=fc.sleep)

    timestamps: list[float] = []
    for _ in range(10):
        limiter.acquire()
        timestamps.append(fc.clock())

    deltas = [b - a for a, b in zip(timestamps[:-1], timestamps[1:], strict=True)]
    assert all(d >= 0.4 - 1e-9 for d in deltas)


@respx.mock
def test_fetch_normal_txs_uses_recorded_fixture_and_redacts_key() -> None:
    """AC-ING-01: parses real txlist fixture and redacts apikey in metadata."""
    fixture_payload = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    route = respx.get("https://api.etherscan.io/v2/api").mock(
        return_value=httpx.Response(200, json=fixture_payload)
    )

    fc = FakeClock()
    with EtherscanClient(api_key="super-secret-key", sleeper=fc.sleep) as client:
        res = client.fetch_normal_txs("0x8589427373d6d84e98730d7795d8f6f8731fda16")

    assert route.called
    assert len(res.records) == len(fixture_payload["result"])
    assert res.redacted_params["apikey"] == "***REDACTED***"
    assert "super-secret-key" not in str(res.redacted_params)


@respx.mock
def test_in_body_empty_result_returns_empty_list() -> None:
    """AC-ING-02: 'No transactions found' in HTTP 200 is a normal empty result."""
    respx.get("https://api.etherscan.io/v2/api").mock(
        return_value=httpx.Response(
            200,
            json={"status": "0", "message": "No transactions found", "result": []},
        )
    )

    fc = FakeClock()
    with EtherscanClient(api_key="k", sleeper=fc.sleep) as client:
        res = client.fetch_normal_txs("0x000000000000000000000000000000000000dead")
    assert res.records == []


@respx.mock
def test_in_body_rate_limit_retries_then_raises() -> None:
    """AC-ING-02: HTTP 200 in-body rate limit is retried and never stored as data."""
    route = respx.get("https://api.etherscan.io/v2/api").mock(
        return_value=httpx.Response(
            200,
            json={"status": "0", "message": "NOTOK", "result": "Max rate limit reached"},
        )
    )

    fc = FakeClock()
    with (
        EtherscanClient(api_key="k", max_retries=2, backoff_base=0.5, sleeper=fc.sleep) as client,
        pytest.raises(ProviderRateLimitError),
    ):
        client.fetch_normal_txs("0x000000000000000000000000000000000000dead")
    assert route.call_count == 3


@respx.mock
def test_in_body_invalid_key_fails_fast() -> None:
    """AC-ING-02: HTTP 200 invalid API key raises ProviderAuthError without retrying."""
    route = respx.get("https://api.etherscan.io/v2/api").mock(
        return_value=httpx.Response(
            200,
            json={"status": "0", "message": "NOTOK", "result": "Invalid API Key"},
        )
    )

    fc = FakeClock()
    with (
        EtherscanClient(api_key="bad", max_retries=3, sleeper=fc.sleep) as client,
        pytest.raises(ProviderAuthError),
    ):
        client.fetch_normal_txs("0x000000000000000000000000000000000000dead")
    assert route.call_count == 1

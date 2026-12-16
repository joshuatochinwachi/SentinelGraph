"""Unit tests for Phase 2 planner (gap detection, finality buffer) and Blockscout DQ-05."""

from __future__ import annotations

import httpx
import respx

from sentinelgraph.ingest.blockscout import BlockscoutClient, reconcile_wallet_tokentx
from sentinelgraph.ingest.planner import (
    BlockRange,
    compute_missing_ranges,
    compute_safe_to_block,
)


def _no_sleep(_: float) -> None:
    return None


def test_finality_buffer_respected() -> None:
    """AC-ING-08: only blocks <= latest - finality_buffer_blocks are ingested."""
    assert compute_safe_to_block(21_000_100, finality_buffer_blocks=64) == 21_000_036
    assert compute_safe_to_block(20, finality_buffer_blocks=64) == 0


def test_gap_detection_merges_covered_ranges() -> None:
    covered = [(100, 200), (150, 250), (400, 500)]
    gaps = compute_missing_ranges(covered, target_from=50, target_to=600)
    assert gaps == [
        BlockRange(50, 99),
        BlockRange(251, 399),
        BlockRange(501, 600),
    ]
    assert compute_missing_ranges([(50, 600)], target_from=50, target_to=600) == []


@respx.mock
def test_blockscout_reconcile_pass_and_warn() -> None:
    """AC-ING-10 / DQ-05: Blockscout PRO tokentx reconciliation returns PASS or WARN."""
    addr = "0x" + "1" * 40
    h1 = "0x" + "a" * 64
    h2 = "0x" + "b" * 64
    respx.get("https://api.blockscout.com/v2/api").mock(
        return_value=httpx.Response(
            200,
            json={
                "status": "1",
                "message": "OK",
                "result": [{"hash": h1}, {"hash": h2}],
            },
        )
    )

    with BlockscoutClient(api_key="bs-key", sleeper=_no_sleep) as bs:
        rows = bs.fetch_token_txs(addr)

    ok = reconcile_wallet_tokentx(addr, {h1, h2}, rows)
    assert ok.status == "PASS"
    assert ok.only_in_etherscan == []
    assert ok.only_in_blockscout == []

    warn = reconcile_wallet_tokentx(addr, {h1}, rows)
    assert warn.status == "WARN"
    assert warn.only_in_blockscout == [h2]

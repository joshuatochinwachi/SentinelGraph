"""Unit tests for R-04 rule, minimal scoring, determinism, and language policy."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

from sentinelgraph.engine.r04 import (
    DISC_01_TEXT,
    LabelMatchInput,
    load_banned_vocabulary,
    load_ruleset,
    score_wallet_r04,
)

ROOT = Path(__file__).resolve().parents[2]
RULESET_PATH = ROOT / "config" / "ruleset.yaml"
VOCAB_PATH = ROOT / "config" / "vocabulary.yaml"


def _sample_match(tx_hash: str = "0x" + "a" * 64, block: int = 100) -> LabelMatchInput:
    return LabelMatchInput(
        movement_id=f"m-{block}",
        chain_id=1,
        tx_hash=tx_hash,
        block_number=block,
        block_time_iso="2026-12-01T00:00:00+00:00",
        from_address="0x" + "1" * 40,
        to_address="0x" + "2" * 40,
        amount_decimal="1.5",
        matched_side="TO",
        labelled_address="0x" + "2" * 40,
        label_type="SANCTIONED",
        label_source_name="OFAC_SDN",
        label_published_at="2026-12-10",
    )


def test_r04_positive_and_determinism() -> None:
    """AC-ENG-02, AC-ENG-03, AC-ENG-04: R-04 triggers, has evidence, and is deterministic."""
    ruleset, _ = load_ruleset(RULESET_PATH)
    wallet = "0x" + "1" * 40
    matches = [_sample_match("0x" + "b" * 64, 200), _sample_match("0x" + "a" * 64, 100)]

    r1 = score_wallet_r04(
        chain_id=1,
        address=wallet,
        movement_count=15,
        coverage_status="COMPLETE",
        label_matches=matches,
        ruleset=ruleset,
        label_source_ids=[1],
    )
    r2 = score_wallet_r04(
        chain_id=1,
        address=wallet,
        movement_count=15,
        coverage_status="COMPLETE",
        label_matches=list(reversed(matches)),
        ruleset=ruleset,
        label_source_ids=[1],
    )

    assert r1.band == "ELEVATED"
    assert r1.score == Decimal("45.00")
    assert len(r1.findings) == 1
    assert len(r1.findings[0].evidence) == 2
    assert r1.output_hash == r2.output_hash
    assert r1.input_hash == r2.input_hash


def test_r04_negative_returns_low_zero() -> None:
    ruleset, _ = load_ruleset(RULESET_PATH)
    res = score_wallet_r04(
        chain_id=1,
        address="0x" + "1" * 40,
        movement_count=15,
        coverage_status="COMPLETE",
        label_matches=[],
        ruleset=ruleset,
    )
    assert res.band == "LOW"
    assert res.score == Decimal("0.00")
    assert res.findings == []


def test_insufficient_data_when_below_min_movements() -> None:
    """AC-ENG-06: < min_activity_movements returns INSUFFICIENT_DATA with None score."""
    ruleset, _ = load_ruleset(RULESET_PATH)
    res = score_wallet_r04(
        chain_id=1,
        address="0x" + "1" * 40,
        movement_count=3,
        coverage_status="COMPLETE",
        label_matches=[_sample_match()],
        ruleset=ruleset,
    )
    assert res.band == "INSUFFICIENT_DATA"
    assert res.score is None


def test_language_policy_no_banned_terms() -> None:
    """AC-ENG-09: banned vocabulary never appears in backend templates or disclaimer."""
    ruleset, _ = load_ruleset(RULESET_PATH)
    banned = load_banned_vocabulary(VOCAB_PATH)
    res = score_wallet_r04(
        chain_id=1,
        address="0x" + "1" * 40,
        movement_count=15,
        coverage_status="COMPLETE",
        label_matches=[_sample_match()],
        ruleset=ruleset,
    )
    text_blob = " ".join(
        [
            DISC_01_TEXT,
            res.findings[0].headline,
            res.findings[0].reasoning,
            res.findings[0].limitations,
        ]
    ).lower()
    for term in banned:
        assert term not in text_blob, f"Banned term {term!r} found in output text"

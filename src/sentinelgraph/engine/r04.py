"""R-04 Direct Sanctioned Interaction and minimal deterministic scoring (T1.6)."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any

import yaml

DISC_01_TEXT = (
    "This is an automated, rule-based review-priority indicator computed from public "
    "blockchain data as of the stated time. It is not a determination of wrongdoing, "
    "identity or intent. Patterns have legitimate explanations. Verify evidence "
    "independently before acting."
)


@dataclass(frozen=True)
class LabelMatchInput:
    """Observed movement touching an active labelled address."""

    movement_id: str
    chain_id: int
    tx_hash: str
    block_number: int
    block_time_iso: str
    from_address: str
    to_address: str
    amount_decimal: str
    matched_side: str
    labelled_address: str
    label_type: str
    label_source_name: str
    label_published_at: str | None


@dataclass(frozen=True)
class EvidenceItem:
    """Concrete observed evidence row for a finding."""

    evidence_type: str
    evidence_kind: str
    chain_id: int
    tx_hash: str
    address_from: str
    address_to: str
    amount_display: str
    block_time: str
    explorer_url: str


@dataclass(frozen=True)
class FindingResult:
    """Deterministic rule finding with backend-generated neutral text."""

    rule_id: str
    severity: str
    confidence: str
    evidence_kind: str
    occurrences: int
    score_contribution: Decimal
    headline: str
    reasoning: str
    limitations: str
    evidence: list[EvidenceItem]


@dataclass(frozen=True)
class ScoringResult:
    """Deterministic wallet scoring output."""

    chain_id: int
    address: str
    ruleset_version: str
    coverage_status: str
    movement_count: int
    score: Decimal | None
    band: str
    findings: list[FindingResult]
    input_hash: str
    output_hash: str
    disclaimer_id: str
    disclaimer_text: str


def load_ruleset(path: Path) -> tuple[dict[str, Any], str]:
    """Load ruleset YAML and return (config_dict, content_sha256)."""
    raw = path.read_bytes()
    sha256 = hashlib.sha256(raw).hexdigest()
    data = yaml.safe_load(raw.decode("utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Invalid ruleset YAML")
    return data, sha256


def load_banned_vocabulary(path: Path) -> list[str]:
    """Load banned vocabulary terms from config/vocabulary.yaml."""
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    terms = data.get("banned_terms", [])
    return [str(t).lower() for t in terms]


def _canonical_hash(obj: Any) -> str:
    encoded = json.dumps(obj, sort_keys=True, default=str).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _band_for_score(score: Decimal, ruleset: dict[str, Any]) -> str:
    val = float(score)
    bands = ruleset["scoring"]["bands"]
    for band_name in ("LOW", "MODERATE", "ELEVATED", "HIGH"):
        lo, hi = bands[band_name]
        if float(lo) <= val < float(hi):
            return band_name
    return "HIGH"


def evaluate_r04(
    wallet: str,
    label_matches: list[LabelMatchInput],
    ruleset: dict[str, Any],
    explorer_template: str = "https://etherscan.io/tx/{tx_hash}",
) -> FindingResult | None:
    """Evaluate R-04 (Direct sanctioned-list interaction) deterministically."""
    sanctioned = [m for m in label_matches if m.label_type == "SANCTIONED"]
    if not sanctioned:
        return None

    # Stable deterministic sort
    sanctioned_sorted = sorted(
        sanctioned,
        key=lambda m: (m.block_number, m.tx_hash, m.movement_id),
    )

    r04_cfg = ruleset["rules"]["R-04"]
    base_weight = Decimal(str(r04_cfg["base_weight"]))
    max_contrib = Decimal(str(r04_cfg.get("rule_cap", base_weight)))
    confidence = "HIGH"
    mult = Decimal(str(ruleset["scoring"]["confidence_multiplier"][confidence]))

    raw_contrib = (base_weight * mult).quantize(Decimal("0.01"))
    contribution = min(raw_contrib, max_contrib)

    cap = int(ruleset["global"].get("evidence_cap_per_finding", 25))
    evidence = [
        EvidenceItem(
            evidence_type="TRANSACTION",
            evidence_kind="OBSERVED",
            chain_id=m.chain_id,
            tx_hash=m.tx_hash,
            address_from=m.from_address,
            address_to=m.to_address,
            amount_display=f"{m.amount_decimal} ETH",
            block_time=m.block_time_iso,
            explorer_url=explorer_template.format(tx_hash=m.tx_hash),
        )
        for m in sanctioned_sorted[:cap]
    ]

    unique_counterparties = sorted({m.labelled_address for m in sanctioned_sorted})
    sources = sorted({m.label_source_name for m in sanctioned_sorted})
    pub_dates = sorted({m.label_published_at for m in sanctioned_sorted if m.label_published_at})
    date_note = f" (snapshot date {pub_dates[0]})" if pub_dates else ""

    headline = (
        f"Observed {len(sanctioned_sorted)} direct transfer(s) involving "
        f"{len(unique_counterparties)} address(es) on {', '.join(sources)}{date_note}"
    )
    reasoning = (
        f"R-04 triggered because wallet {wallet.lower()} has observed transfers with "
        f"address(es) present on {', '.join(sources)}. Base weight {base_weight} x "
        f"confidence multiplier {mult} = {contribution} points (capped at {max_contrib})."
    )
    limitations = (
        "Sanctions lists are address-level, lagging indicators and do not establish "
        "ownership, intent, or knowledge of counterparty status at the time of transfer."
    )

    return FindingResult(
        rule_id="R-04",
        severity=str(r04_cfg["severity"]),
        confidence=confidence,
        evidence_kind="OBSERVED",
        occurrences=len(sanctioned_sorted),
        score_contribution=contribution,
        headline=headline,
        reasoning=reasoning,
        limitations=limitations,
        evidence=evidence,
    )


def score_wallet_r04(
    *,
    chain_id: int,
    address: str,
    movement_count: int,
    coverage_status: str,
    label_matches: list[LabelMatchInput],
    ruleset: dict[str, Any],
    label_source_ids: list[int] | None = None,
) -> ScoringResult:
    """Compute minimal Phase 1 deterministic score using R-04 only."""
    addr = address.lower()
    ruleset_version = str(ruleset["ruleset_version"])
    min_movements = int(ruleset["global"].get("min_activity_movements", 10))

    sorted_matches = sorted(
        label_matches,
        key=lambda m: (m.block_number, m.tx_hash, m.movement_id),
    )
    input_hash = _canonical_hash(
        {
            "chain_id": chain_id,
            "address": addr,
            "movement_count": movement_count,
            "coverage_status": coverage_status,
            "ruleset_version": ruleset_version,
            "label_source_ids": sorted(label_source_ids or []),
            "label_matches": [asdict(m) for m in sorted_matches],
        }
    )

    if coverage_status in ("NONE", "TRUNCATED") or movement_count < min_movements:
        findings: list[FindingResult] = []
        score: Decimal | None = None
        band = "INSUFFICIENT_DATA"
    else:
        r04 = evaluate_r04(addr, sorted_matches, ruleset)
        findings = [r04] if r04 is not None else []
        total = sum((f.score_contribution for f in findings), Decimal("0.00"))
        score = min(total, Decimal("100.00")).quantize(Decimal("0.01"))
        band = _band_for_score(score, ruleset)

    output_hash = _canonical_hash(
        {
            "score": str(score) if score is not None else None,
            "band": band,
            "findings": [asdict(f) for f in findings],
        }
    )

    return ScoringResult(
        chain_id=chain_id,
        address=addr,
        ruleset_version=ruleset_version,
        coverage_status=coverage_status,
        movement_count=movement_count,
        score=score,
        band=band,
        findings=findings,
        input_hash=input_hash,
        output_hash=output_hash,
        disclaimer_id="DISC-01",
        disclaimer_text=DISC_01_TEXT,
    )

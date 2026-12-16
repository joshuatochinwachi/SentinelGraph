"""Deterministic additive risk scoring using SPEC 9.6 formula (T3.6)."""

from __future__ import annotations

from dataclasses import asdict, replace
from decimal import Decimal
from typing import Any

from sentinelgraph.engine.models import (
    DISC_01_TEXT,
    FindingResult,
    ScoreBreakdownItem,
    ScoringResult,
    WalletWindow,
    canonical_hash,
)
from sentinelgraph.engine.rules import evaluate_all_rules


def _band_for_score(score: Decimal, bands: dict[str, list[float]]) -> str:
    val = float(score)
    for band_name in ("LOW", "MODERATE", "ELEVATED", "HIGH"):
        lo, hi = bands[band_name]
        if float(lo) <= val < float(hi):
            return band_name
    return "HIGH"


def score_wallet(
    window: WalletWindow,
    ruleset: dict[str, Any],
    *,
    label_source_ids: list[int] | None = None,
) -> ScoringResult:
    """Compute full deterministic score (R-01..R-07) with SPEC 9.6 formula."""
    addr = window.address.lower()
    ruleset_version = str(ruleset["ruleset_version"])
    gcfg = ruleset["global"]
    scfg = ruleset["scoring"]
    min_movements = int(gcfg.get("min_activity_movements", 10))

    movs_sorted = sorted(
        window.movements,
        key=lambda m: (m.block_time, m.tx_hash, m.movement_id),
    )
    events_sorted = sorted(window.activity_events, key=lambda e: (e.block_time, e.tx_hash))
    matches_sorted = sorted(
        window.label_matches,
        key=lambda m: (m.block_number, m.tx_hash, m.movement_id),
    )

    input_hash = canonical_hash(
        {
            "chain_id": window.chain_id,
            "address": addr,
            "coverage_status": window.coverage_status,
            "entity_class": window.entity_class,
            "ruleset_version": ruleset_version,
            "label_source_ids": sorted(label_source_ids or []),
            "movements": [asdict(m) for m in movs_sorted],
            "events": [asdict(e) for e in events_sorted],
            "label_matches": [asdict(m) for m in matches_sorted],
        }
    )

    warnings: list[str] = []
    if window.entity_class in ("HIGH_VOLUME_ENTITY", "KNOWN_INFRASTRUCTURE"):
        warnings.append(window.entity_class)
    if window.truncated or window.coverage_status == "TRUNCATED":
        warnings.append("TRUNCATED")
    if window.coverage_status == "PARTIAL":
        warnings.append("PARTIAL_COVERAGE")
    if len(movs_sorted) < min_movements:
        warnings.append("LOW_ACTIVITY")

    limitations = [
        (
            "This score is a rule-based review-priority indicator, "
            "not a probability or validated model."
        ),
        "Absence of findings is not reassurance of safety.",
        (
            f"Coverage status for this window is {window.coverage_status} "
            f"(truncated={window.truncated})."
        ),
    ]

    insufficient = (
        window.coverage_status in ("NONE", "TRUNCATED")
        or len(movs_sorted) < min_movements
        or window.entity_class in ("HIGH_VOLUME_ENTITY", "KNOWN_INFRASTRUCTURE")
    )

    if insufficient:
        scored_findings: list[FindingResult] = []
        breakdown: list[ScoreBreakdownItem] = []
        score: Decimal | None = None
        band = "INSUFFICIENT_DATA"
    else:
        raw_findings = evaluate_all_rules(window, ruleset)
        rec_cfg = scfg["recurrence"]
        rec_base = Decimal(str(rec_cfg["base"]))
        rec_step = Decimal(str(rec_cfg["step"]))
        rec_max = Decimal(str(rec_cfg["max"]))
        conf_mults = scfg["confidence_multiplier"]
        total_cap = Decimal(str(scfg.get("total_cap", 100)))

        scored_findings = []
        breakdown = []
        total = Decimal("0.00")

        for f in raw_findings:
            rcfg = ruleset["rules"][f.rule_id]
            base_w = Decimal(str(rcfg["base_weight"]))
            rule_cap = Decimal(str(rcfg.get("rule_cap", base_w)))
            cmult = Decimal(str(conf_mults[f.confidence]))
            rfac = min(rec_max, rec_base + rec_step * Decimal(max(0, f.occurrences - 1)))
            contrib = min(rule_cap, (base_w * cmult * rfac).quantize(Decimal("0.01")))
            total += contrib

            scored_findings.append(replace(f, score_contribution=contrib))
            breakdown.append(
                ScoreBreakdownItem(
                    rule_id=f.rule_id,
                    occurrences=f.occurrences,
                    base_weight=base_w,
                    confidence=f.confidence,
                    confidence_multiplier=cmult,
                    recurrence_factor=rfac,
                    rule_cap=rule_cap,
                    contribution=contrib,
                )
            )

        score = min(total_cap, total).quantize(Decimal("0.01"))
        band = _band_for_score(score, scfg["bands"])

    output_hash = canonical_hash(
        {
            "score": str(score) if score is not None else None,
            "band": band,
            "findings": [asdict(f) for f in scored_findings],
            "breakdown": [asdict(b) for b in breakdown],
        }
    )

    return ScoringResult(
        chain_id=window.chain_id,
        address=addr,
        ruleset_version=ruleset_version,
        coverage_status=window.coverage_status,
        movement_count=len(movs_sorted),
        score=score,
        band=band,
        findings=scored_findings,
        breakdown=breakdown,
        warnings=warnings,
        limitations=limitations,
        input_hash=input_hash,
        output_hash=output_hash,
        disclaimer_id=str(gcfg.get("disclaimer_id", "DISC-01")),
        disclaimer_text=DISC_01_TEXT,
    )

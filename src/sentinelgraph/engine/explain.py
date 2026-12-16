"""Backend template explanation generator (T3.6, SPEC 9.6)."""

from __future__ import annotations

from typing import Any

from sentinelgraph.engine.models import ScoringResult


def render_score_explanation(result: ScoringResult) -> dict[str, Any]:
    """Render deterministic, neutral-language explanation for a ScoringResult."""
    if result.band == "INSUFFICIENT_DATA":
        summary = (
            f"Wallet {result.address} received band INSUFFICIENT_DATA "
            f"(coverage={result.coverage_status}, movements={result.movement_count}). "
            f"Absence of findings is not reassurance."
        )
    elif not result.findings:
        summary = (
            f"Wallet {result.address} received review priority score {result.score} / 100 "
            f"(band {result.band}). No patterns detected under the current rules for this "
            f"window and coverage ({result.coverage_status})."
        )
    else:
        summary = (
            f"Wallet {result.address} received review priority score {result.score} / 100 "
            f"(band {result.band}, rule-based, not a probability) across "
            f"{len(result.findings)} rule finding(s)."
        )

    factors = [
        {
            "rule_id": f.rule_id,
            "severity": f.severity,
            "confidence": f.confidence,
            "evidence_kind": f.evidence_kind,
            "score_contribution": float(f.score_contribution),
            "headline": f.headline,
            "reasoning": f.reasoning,
            "limitations": f.limitations,
            "tx_references": [
                {"tx_hash": ev.tx_hash, "explorer_url": ev.explorer_url}
                for ev in f.evidence
                if ev.tx_hash
            ],
        }
        for f in result.findings
    ]

    return {
        "address": result.address,
        "band": result.band,
        "score": float(result.score) if result.score is not None else None,
        "summary": summary,
        "warnings": result.warnings,
        "limitations": result.limitations,
        "disclaimer": result.disclaimer_text,
        "factors": factors,
    }

"""Typed domain models and config loaders for the deterministic intelligence engine."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

import yaml

ZERO_ADDRESS = "0x0000000000000000000000000000000000000000"

DISC_01_TEXT = (
    "This is an automated, rule-based review-priority indicator computed from public "
    "blockchain data as of the stated time. It is not a determination of wrongdoing, "
    "identity or intent. Patterns have legitimate explanations. Verify evidence "
    "independently before acting."
)


@dataclass(frozen=True)
class MovementRecord:
    """Single value movement from int_value_movements."""

    movement_id: str
    chain_id: int
    tx_hash: str
    movement_kind: str  # NATIVE_TX | INTERNAL | TOKEN
    trace_ref: str | None
    from_address: str
    to_address: str
    asset_id: int | None
    asset_class: str  # NATIVE | STABLECOIN | ERC20
    amount_raw: Decimal
    amount_decimal: Decimal | None
    usd_equiv: Decimal | None
    block_number: int
    block_time: datetime


@dataclass(frozen=True)
class ActivityEventRecord:
    """Single distinct (wallet, tx_hash) event from int_activity_events."""

    chain_id: int
    wallet: str
    tx_hash: str
    block_time: datetime
    is_initiator: bool
    is_recipient: bool
    is_failed: bool


@dataclass(frozen=True)
class LabelMatchRecord:
    """Observed movement touching an active labelled address."""

    movement_id: str
    chain_id: int
    tx_hash: str
    block_number: int
    block_time: datetime
    from_address: str
    to_address: str
    amount_decimal: str
    matched_side: str
    labelled_address: str
    label_type: str
    label_source_name: str
    label_published_at: str | None
    listed_at: str | None = None


@dataclass(frozen=True)
class WalletWindow:
    """Pure in-memory input bundle for the intelligence engine (SPEC 9.1)."""

    chain_id: int
    address: str
    window_start: datetime
    window_end: datetime
    window_days: int
    as_of_block: int | None
    data_as_of: datetime
    coverage_status: str  # COMPLETE | PARTIAL | TRUNCATED | NONE
    truncated: bool
    address_kind: str = "UNKNOWN"
    entity_class: str = "NONE"
    self_labels: list[dict[str, Any]] = field(default_factory=list)
    movements: list[MovementRecord] = field(default_factory=list)
    baseline_movements: list[MovementRecord] = field(default_factory=list)
    activity_events: list[ActivityEventRecord] = field(default_factory=list)
    baseline_events: list[ActivityEventRecord] = field(default_factory=list)
    label_matches: list[LabelMatchRecord] = field(default_factory=list)
    address_kinds: dict[str, str] = field(default_factory=dict)
    address_first_seen: dict[str, datetime] = field(default_factory=dict)
    address_degrees: dict[str, int] = field(default_factory=dict)
    extended_movements: list[MovementRecord] = field(default_factory=list)
    sanctioned_addresses: set[str] = field(default_factory=set)
    providers: list[str] = field(default_factory=list)
    feed_counts: dict[str, int] = field(default_factory=dict)
    covered_block_range: tuple[int, int] | None = None


@dataclass(frozen=True)
class EvidenceItem:
    """Concrete evidence row for a finding."""

    evidence_type: str  # TRANSACTION | TRANSFER | LABEL_MATCH | WINDOW_STAT
    evidence_kind: str  # OBSERVED | INFERRED
    chain_id: int
    tx_hash: str
    trace_ref: str | None
    address_from: str
    address_to: str
    amount_display: str
    block_time: str
    explorer_url: str


@dataclass(frozen=True)
class FindingResult:
    """Deterministic rule finding."""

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
    detail: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ScoreBreakdownItem:
    """Formula breakdown for one rule contribution."""

    rule_id: str
    occurrences: int
    base_weight: Decimal
    confidence: str
    confidence_multiplier: Decimal
    recurrence_factor: Decimal
    rule_cap: Decimal
    contribution: Decimal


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
    breakdown: list[ScoreBreakdownItem]
    warnings: list[str]
    limitations: list[str]
    input_hash: str
    output_hash: str
    disclaimer_id: str
    disclaimer_text: str


@dataclass(frozen=True)
class ProfileResult:
    """Wallet behavioural profile covering M-01 to M-18."""

    chain_id: int
    address: str
    address_kind: str
    entity_class: str
    self_labels: list[dict[str, Any]]
    warnings: list[str]
    metrics: dict[str, Any]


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
    return [str(t).lower() for t in data.get("banned_terms", [])]


def canonical_hash(obj: Any) -> str:
    """Compute deterministic SHA-256 over canonical JSON."""
    encoded = json.dumps(obj, sort_keys=True, default=str).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()

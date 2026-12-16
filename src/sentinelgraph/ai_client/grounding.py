"""AI output grounding check against tool results (T4.5, AC-AI-03)."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any

TX_HASH_RE = re.compile(r"\b0x[0-9a-fA-F]{64}\b")
ADDR_RE = re.compile(r"\b0x[0-9a-fA-F]{40}\b")


@dataclass(frozen=True)
class GroundingReport:
    """Result of verifying AI-cited hashes and addresses against tool outputs."""

    grounded: bool
    ungrounded_tx_hashes: list[str]
    ungrounded_addresses: list[str]
    checked_tx_count: int
    checked_address_count: int


def check_grounding(
    answer_text: str,
    tool_outputs: list[dict[str, Any]],
    *,
    user_message: str = "",
) -> GroundingReport:
    """Flag any tx_hash or address in the AI answer absent from tool_outputs (or user prompt)."""
    corpus = (json.dumps(tool_outputs, default=str) + " " + user_message).lower()

    cited_hashes = sorted({h.lower() for h in TX_HASH_RE.findall(answer_text)})
    cited_addrs = sorted({a.lower() for a in ADDR_RE.findall(answer_text)})

    bad_hashes = [h for h in cited_hashes if h not in corpus]
    bad_addrs = [a for a in cited_addrs if a not in corpus]

    return GroundingReport(
        grounded=(not bad_hashes and not bad_addrs),
        ungrounded_tx_hashes=bad_hashes,
        ungrounded_addresses=bad_addrs,
        checked_tx_count=len(cited_hashes),
        checked_address_count=len(cited_addrs),
    )

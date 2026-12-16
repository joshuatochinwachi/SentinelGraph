"""Deterministic detection rules R-01 to R-07 (T3.3, T3.4)."""

from __future__ import annotations

import math
from collections import defaultdict, deque
from datetime import timedelta
from decimal import Decimal
from typing import Any

from sentinelgraph.engine.models import (
    ZERO_ADDRESS,
    EvidenceItem,
    FindingResult,
    MovementRecord,
    WalletWindow,
)


def _ev_from_movement(
    m: MovementRecord,
    *,
    evidence_kind: str = "OBSERVED",
    explorer_template: str = "https://etherscan.io/tx/{tx_hash}",
) -> EvidenceItem:
    unit = (
        "USD-eq"
        if m.asset_class == "STABLECOIN"
        else ("ETH" if m.asset_class == "NATIVE" else "ERC20")
    )
    amt = (
        f"{m.usd_equiv} {unit}"
        if m.usd_equiv is not None
        else (
            f"{m.amount_decimal} {unit}" if m.amount_decimal is not None else f"{m.amount_raw} raw"
        )
    )
    return EvidenceItem(
        evidence_type="TRANSFER",
        evidence_kind=evidence_kind,
        chain_id=m.chain_id,
        tx_hash=m.tx_hash,
        trace_ref=m.trace_ref,
        address_from=m.from_address,
        address_to=m.to_address,
        amount_display=amt,
        block_time=m.block_time.isoformat(),
        explorer_url=explorer_template.format(tx_hash=m.tx_hash),
    )


def evaluate_r01(window: WalletWindow, ruleset: dict[str, Any]) -> FindingResult | None:
    """R-01 RAPID_PASS_THROUGH: FIFO inflow-to-outflow matching within max_hold_minutes."""
    cfg = ruleset["rules"]["R-01"]
    if not cfg.get("enabled", True):
        return None
    p = cfg["params"]
    addr = window.address.lower()
    max_hold = timedelta(minutes=int(p["max_hold_minutes"]))
    forward_frac = Decimal(str(p["forward_fraction"]))
    max_retained = Decimal(str(p["max_retained_fraction"]))
    min_occ = int(p["min_occurrences"])
    high_occ = int(p.get("high_confidence_occurrences", 3 * min_occ))
    cap = int(ruleset["global"].get("evidence_cap_per_finding", 25))

    movs = sorted(window.movements, key=lambda m: (m.block_time, m.tx_hash, m.movement_id))
    matched_evidence: list[EvidenceItem] = []
    occurrences = 0

    for asset_class, min_val_dec in (
        ("NATIVE", Decimal(str(p["min_value_native_eth"]))),
        ("STABLECOIN", Decimal(str(p["min_value_stable_usd"]))),
    ):
        inflows = [
            m
            for m in movs
            if m.asset_class == asset_class
            and m.to_address == addr
            and (m.usd_equiv if asset_class == "STABLECOIN" else m.amount_decimal) is not None
            and (m.usd_equiv if asset_class == "STABLECOIN" else m.amount_decimal) >= min_val_dec  # type: ignore[operator]
        ]
        outflows = [
            m
            for m in movs
            if m.asset_class == asset_class
            and m.from_address == addr
            and (m.usd_equiv if asset_class == "STABLECOIN" else m.amount_decimal) is not None
        ]
        if not inflows or not outflows:
            continue

        total_in = sum(
            (
                (m.usd_equiv if asset_class == "STABLECOIN" else m.amount_decimal) or Decimal("0")
                for m in inflows
            ),
            Decimal("0"),
        )
        total_out = sum(
            (
                (m.usd_equiv if asset_class == "STABLECOIN" else m.amount_decimal) or Decimal("0")
                for m in outflows
            ),
            Decimal("0"),
        )
        if total_in <= 0:
            continue
        retained_frac = abs(total_in - total_out) / total_in
        if retained_frac > max_retained:
            continue

        # FIFO matching
        out_idx = 0
        out_remaining = [
            (m.usd_equiv if asset_class == "STABLECOIN" else m.amount_decimal) or Decimal("0")
            for m in outflows
        ]
        for inf in inflows:
            inf_val = (
                inf.usd_equiv if asset_class == "STABLECOIN" else inf.amount_decimal
            ) or Decimal("0")
            needed = inf_val * forward_frac
            matched_amt = Decimal("0")
            pair_outs: list[MovementRecord] = []

            while out_idx < len(outflows) and matched_amt < needed:
                outf = outflows[out_idx]
                if outf.block_time < inf.block_time:
                    out_idx += 1
                    continue
                if outf.block_time - inf.block_time > max_hold:
                    break
                avail = out_remaining[out_idx]
                if avail <= 0:
                    out_idx += 1
                    continue
                take = min(avail, needed - matched_amt)
                out_remaining[out_idx] -= take
                matched_amt += take
                pair_outs.append(outf)
                if out_remaining[out_idx] <= 0:
                    out_idx += 1

            if matched_amt >= needed:
                occurrences += 1
                if len(matched_evidence) < cap:
                    matched_evidence.append(_ev_from_movement(inf))
                    for po in pair_outs:
                        if len(matched_evidence) < cap:
                            matched_evidence.append(_ev_from_movement(po))

    if occurrences < min_occ:
        return None

    confidence = "HIGH" if occurrences >= high_occ else "MEDIUM"
    return FindingResult(
        rule_id="R-01",
        severity=str(cfg["severity"]),
        confidence=confidence,
        evidence_kind="INFERRED",
        occurrences=occurrences,
        score_contribution=Decimal("0"),
        headline=(
            f"Observed {occurrences} rapid pass-through inflow(s) where at least "
            f"{int(forward_frac * 100)}% of value exited within {p['max_hold_minutes']} minutes"
        ),
        reasoning=(
            f"R-01 matched {occurrences} FIFO inflow-to-outflow sequence(s) within "
            f"{p['max_hold_minutes']} minutes (threshold {min_occ})."
        ),
        limitations=(
            "Fast forwarding of funds is also normal behaviour for payment, exchange and "
            "automated trading services. This pattern does not indicate who controls the "
            "wallet or why funds moved."
        ),
        evidence=matched_evidence[:cap],
    )


def evaluate_r02(window: WalletWindow, ruleset: dict[str, Any]) -> FindingResult | None:
    """R-02 HIGH_FREQUENCY_BURST: rolling short-window burst + baseline MAD deviation."""
    cfg = ruleset["rules"]["R-02"]
    if not cfg.get("enabled", True):
        return None
    p = cfg["params"]
    burst_win = timedelta(minutes=int(p["burst_window_minutes"]))
    burst_min = int(p["burst_min_tx"])
    daily_floor = int(p["daily_floor"])
    k_mad = float(p["mad_multiplier_k"])
    min_base_days = int(p["min_baseline_days"])
    cap = int(ruleset["global"].get("evidence_cap_per_finding", 25))

    events = sorted(window.activity_events, key=lambda e: (e.block_time, e.tx_hash))
    if not events:
        return None

    # Detector (a): rolling window
    abs_txs: list[str] = []
    q: deque[int] = deque()
    for i, ev in enumerate(events):
        q.append(i)
        while q and ev.block_time - events[q[0]].block_time > burst_win:
            q.popleft()
        if len(q) >= burst_min and not abs_txs:
            abs_txs = [events[idx].tx_hash for idx in q]

    # Detector (b): baseline deviation
    base_daily: dict[str, set[str]] = defaultdict(set)
    for bev in window.baseline_events:
        base_daily[bev.block_time.date().isoformat()].add(bev.tx_hash)

    has_baseline = len(base_daily) >= min_base_days
    win_daily: dict[str, list[str]] = defaultdict(list)
    for ev in events:
        win_daily[ev.block_time.date().isoformat()].append(ev.tx_hash)

    baseline_flagged_txs: list[str] = []
    if has_baseline:
        counts = sorted(len(v) for v in base_daily.values())
        mid = len(counts) // 2
        med = float(counts[mid]) if len(counts) % 2 == 1 else (counts[mid - 1] + counts[mid]) / 2.0
        devs = sorted(abs(c - med) for c in counts)
        mad = float(devs[mid]) if len(devs) % 2 == 1 else (devs[mid - 1] + devs[mid]) / 2.0
        thresh = max(float(daily_floor), med + k_mad * mad)
        for day_key in sorted(win_daily.keys()):
            distinct_day = sorted(set(win_daily[day_key]))
            if len(distinct_day) > thresh:
                baseline_flagged_txs.extend(distinct_day)

    if not abs_txs and not baseline_flagged_txs:
        return None

    if abs_txs and baseline_flagged_txs:
        confidence = "HIGH"
    elif baseline_flagged_txs:
        confidence = "MEDIUM"
    else:
        confidence = "LOW"

    flagged_hashes = sorted(set(abs_txs + baseline_flagged_txs))
    ev_by_hash = {e.tx_hash: e for e in events}
    evidence = [
        EvidenceItem(
            evidence_type="TRANSACTION",
            evidence_kind="OBSERVED",
            chain_id=window.chain_id,
            tx_hash=h,
            trace_ref=None,
            address_from=window.address.lower(),
            address_to="",
            amount_display="burst tx",
            block_time=ev_by_hash[h].block_time.isoformat(),
            explorer_url=f"https://etherscan.io/tx/{h}",
        )
        for h in flagged_hashes[:cap]
    ]
    baseline_note = "" if has_baseline else " (no adequate baseline existed)"
    mode = (
        "both detectors"
        if confidence == "HIGH"
        else ("baseline deviation" if baseline_flagged_txs else "absolute rolling window")
    )
    return FindingResult(
        rule_id="R-02",
        severity=str(cfg["severity"]),
        confidence=confidence,
        evidence_kind="INFERRED",
        occurrences=len(flagged_hashes),
        score_contribution=Decimal("0"),
        headline=(
            f"Observed high-frequency transaction burst ({len(flagged_hashes)} txs){baseline_note}"
        ),
        reasoning=f"R-02 triggered via {mode}{baseline_note}.",
        limitations=(
            "High frequency can be benign automation. "
            "The rule detects volume of activity, not intent."
        ),
        evidence=evidence,
    )


def evaluate_r03(window: WalletWindow, ruleset: dict[str, Any]) -> FindingResult | None:
    """R-03 LARGE_UNEXPECTED_TRANSFER: movements >= max(abs_floor, multiple * p95_baseline)."""
    cfg = ruleset["rules"]["R-03"]
    if not cfg.get("enabled", True):
        return None
    p = cfg["params"]
    mult = Decimal(str(p["p95_multiple"]))
    high_mult = Decimal(str(p["high_confidence_multiple"]))
    min_base = int(p["min_baseline_movements"])
    cap = int(ruleset["global"].get("evidence_cap_per_finding", 25))

    flagged: list[MovementRecord] = []
    highest_conf = "LOW"
    insufficient_baseline = False

    for asset_class, floor_dec in (
        ("NATIVE", Decimal(str(p["abs_floor_native_eth"]))),
        ("STABLECOIN", Decimal(str(p["abs_floor_stable_usd"]))),
    ):
        base_vals = sorted(
            (m.usd_equiv if asset_class == "STABLECOIN" else m.amount_decimal) or Decimal("0")
            for m in window.baseline_movements
            if m.asset_class == asset_class
            and (m.usd_equiv if asset_class == "STABLECOIN" else m.amount_decimal) is not None
        )
        has_base = len(base_vals) >= min_base
        if has_base:
            idx = int(math.floor((len(base_vals) - 1) * 0.95))
            p95 = base_vals[idx]
            threshold = max(floor_dec, mult * p95)
        else:
            insufficient_baseline = True
            p95 = Decimal("0")
            threshold = floor_dec

        for m in sorted(window.movements, key=lambda x: (x.block_time, x.tx_hash, x.movement_id)):
            if m.asset_class != asset_class:
                continue
            val = m.usd_equiv if asset_class == "STABLECOIN" else m.amount_decimal
            if val is not None and val >= threshold:
                flagged.append(m)
                if has_base and p95 > 0 and val >= high_mult * p95:
                    highest_conf = "HIGH"
                elif has_base and highest_conf != "HIGH":
                    highest_conf = "MEDIUM"

    if not flagged:
        return None

    note = (
        " (INSUFFICIENT_BASELINE: absolute floor only)"
        if insufficient_baseline and highest_conf == "LOW"
        else ""
    )
    return FindingResult(
        rule_id="R-03",
        severity=str(cfg["severity"]),
        confidence=highest_conf,
        evidence_kind="OBSERVED",
        occurrences=len(flagged),
        score_contribution=Decimal("0"),
        headline=f"Observed {len(flagged)} large transfer(s) exceeding threshold{note}",
        reasoning=(
            f"R-03 flagged {len(flagged)} movement(s) above max(floor, {mult}x baseline p95){note}."
        ),
        limitations=(
            "A large transfer is unusual relative to this wallet's own history only. "
            "It may be entirely legitimate."
        ),
        evidence=[_ev_from_movement(m) for m in flagged[:cap]],
    )


def evaluate_r04(window: WalletWindow, ruleset: dict[str, Any]) -> FindingResult | None:
    """R-04 SANCTIONED_DIRECT_INTERACTION: direct contact or self-labelled SANCTIONED."""
    cfg = ruleset["rules"]["R-04"]
    if not cfg.get("enabled", True):
        return None
    cap = int(ruleset["global"].get("evidence_cap_per_finding", 25))
    self_sanctioned = any(lbl.get("label_type") == "SANCTIONED" for lbl in window.self_labels)
    sanctioned = sorted(
        (m for m in window.label_matches if m.label_type == "SANCTIONED"),
        key=lambda m: (m.block_number, m.tx_hash, m.movement_id),
    )
    if not sanctioned and not self_sanctioned:
        return None

    evidence = [
        EvidenceItem(
            evidence_type="LABEL_MATCH",
            evidence_kind="OBSERVED",
            chain_id=m.chain_id,
            tx_hash=m.tx_hash,
            trace_ref=m.movement_id,
            address_from=m.from_address,
            address_to=m.to_address,
            amount_display=f"{m.amount_decimal} ETH",
            block_time=m.block_time.isoformat(),
            explorer_url=f"https://etherscan.io/tx/{m.tx_hash}",
        )
        for m in sanctioned[:cap]
    ]
    sources = sorted(
        {m.label_source_name for m in sanctioned}
        | {str(lbl.get("source", "OFAC_SDN")) for lbl in window.self_labels}
    )
    headline = (
        f"Wallet address itself is present on {', '.join(sources)}"
        if self_sanctioned and not sanctioned
        else (
            f"Observed {len(sanctioned)} direct transfer(s) involving "
            f"address(es) on {', '.join(sources)}"
        )
    )
    return FindingResult(
        rule_id="R-04",
        severity=str(cfg["severity"]),
        confidence="HIGH",
        evidence_kind="OBSERVED",
        occurrences=max(1, len(sanctioned)),
        score_contribution=Decimal("0"),
        headline=headline,
        reasoning=f"R-04 matched active SANCTIONED label(s) from {', '.join(sources)}.",
        limitations=(
            "The address list is a snapshot from the stated date. Interaction with a listed "
            "address does not by itself indicate that this wallet or its controller engaged in "
            "unlawful activity. Unsolicited incoming transfers are a known tactic."
        ),
        evidence=evidence,
    )


def evaluate_r05(window: WalletWindow, ruleset: dict[str, Any]) -> FindingResult | None:
    """R-05 INDIRECT_HIGH_RISK_EXPOSURE: 2-hop path through hub-excluded intermediary."""
    cfg = ruleset["rules"]["R-05"]
    if not cfg.get("enabled", True) or not window.sanctioned_addresses:
        return None
    p = cfg["params"]
    addr = window.address.lower()
    hub_cap = int(ruleset["global"].get("hub_degree_cap", 1000))
    max_gap = timedelta(days=int(p["max_gap_days"]))
    tight_gap = timedelta(hours=int(p["tight_gap_hours"]))
    small_deg = int(p["small_degree"])
    max_interm = int(p["max_intermediaries"])
    cap = int(ruleset["global"].get("evidence_cap_per_finding", 25))

    # Direct movements between wallet and non-hub intermediaries M
    wallet_legs: dict[str, list[MovementRecord]] = defaultdict(list)
    for m in window.movements:
        other = m.to_address if m.from_address == addr else m.from_address
        if other in (addr, ZERO_ADDRESS) or other in window.sanctioned_addresses:
            continue
        if window.address_degrees.get(other, 0) > hub_cap:
            continue
        wallet_legs[other].append(m)

    if not wallet_legs:
        return None

    # Movements between M and sanctioned addresses in extended_movements
    interm_sanc: dict[str, list[MovementRecord]] = defaultdict(list)
    for m in window.extended_movements:
        if m.from_address in wallet_legs and m.to_address in window.sanctioned_addresses:
            interm_sanc[m.from_address].append(m)
        elif m.to_address in wallet_legs and m.from_address in window.sanctioned_addresses:
            interm_sanc[m.to_address].append(m)

    paths_found = 0
    best_conf = "LOW"
    evidence: list[EvidenceItem] = []

    for interm in sorted(interm_sanc.keys())[:max_interm]:
        for leg1 in sorted(wallet_legs[interm], key=lambda x: (x.block_time, x.tx_hash)):
            for leg2 in sorted(interm_sanc[interm], key=lambda x: (x.block_time, x.tx_hash)):
                gap = abs(leg1.block_time - leg2.block_time)
                if gap <= max_gap:
                    paths_found += 1
                    if gap <= tight_gap and window.address_degrees.get(interm, 0) < small_deg:
                        best_conf = "MEDIUM"
                    if len(evidence) + 2 <= cap:
                        evidence.append(_ev_from_movement(leg1, evidence_kind="INFERRED"))
                        evidence.append(_ev_from_movement(leg2, evidence_kind="INFERRED"))
                    break

    if paths_found == 0:
        return None

    return FindingResult(
        rule_id="R-05",
        severity=str(cfg["severity"]),
        confidence=best_conf,
        evidence_kind="INFERRED",
        occurrences=paths_found,
        score_contribution=Decimal("0"),
        headline=(
            f"Inferred {paths_found} 2-hop exposure path(s) to sanctioned address(es) "
            "via hub-excluded intermediaries"
        ),
        reasoning=f"R-05 found {paths_found} 2-hop path(s) within {p['max_gap_days']} days.",
        limitations=(
            "A two-step path through an intermediary does not show that funds are related. "
            "Intermediaries often serve many unrelated users."
        ),
        evidence=evidence,
    )


def evaluate_r06(window: WalletWindow, ruleset: dict[str, Any]) -> FindingResult | None:
    """R-06 FAN_OUT_FAN_IN_LAYERING_CANDIDATE: fan-out -> forwarding -> fan-in."""
    cfg = ruleset["rules"]["R-06"]
    if not cfg.get("enabled", True):
        return None
    p = cfg["params"]
    addr = window.address.lower()
    min_leg = Decimal(str(p["min_leg_value_native_eth"]))
    min_branches = int(p["min_branches"])
    fan_out_win = timedelta(hours=int(p["fan_out_window_hours"]))
    fwd_frac = Decimal(str(p["forward_fraction"]))
    fwd_win = timedelta(hours=int(p["forward_window_hours"]))
    min_fwd_share = float(p["min_forwarding_share"])
    min_conv = int(p["min_converging"])
    max_dest_set = int(p["max_destination_set"])
    cap = int(ruleset["global"].get("evidence_cap_per_finding", 25))

    # Stage 1: fan-out from source wallet
    out_legs = sorted(
        (
            m
            for m in window.movements
            if m.from_address == addr
            and m.asset_class == "NATIVE"
            and m.amount_decimal is not None
            and m.amount_decimal >= min_leg
            and m.to_address not in (addr, ZERO_ADDRESS)
        ),
        key=lambda m: (m.block_time, m.tx_hash),
    )
    if len(out_legs) < min_branches:
        return None

    # Find burst of >= min_branches distinct receivers within fan_out_window_hours
    fan_out_legs: list[MovementRecord] = []
    for i, start_leg in enumerate(out_legs):
        cluster = [
            leg for leg in out_legs[i:] if leg.block_time - start_leg.block_time <= fan_out_win
        ]
        distinct_recv = {leg.to_address for leg in cluster}
        if len(distinct_recv) >= min_branches:
            fan_out_legs = cluster
            break

    if not fan_out_legs:
        return None

    # Stage 2 & 3: forwarding from branch receivers in extended_movements
    branch_map: dict[str, MovementRecord] = {}
    for leg in fan_out_legs:
        if leg.to_address not in branch_map:
            branch_map[leg.to_address] = leg

    fwd_legs: list[MovementRecord] = []
    dest_counts: dict[str, int] = defaultdict(int)
    for m in sorted(window.extended_movements, key=lambda x: (x.block_time, x.tx_hash)):
        if (
            m.from_address not in branch_map
            or m.asset_class != "NATIVE"
            or m.amount_decimal is None
        ):
            continue
        in_leg = branch_map[m.from_address]
        in_amt = in_leg.amount_decimal or Decimal("0")
        if (
            in_leg.block_time <= m.block_time <= in_leg.block_time + fwd_win
            and m.amount_decimal >= in_amt * fwd_frac
            and m.to_address != addr
        ):
            fwd_legs.append(m)
            dest_counts[m.to_address] += 1

    if len(fwd_legs) < math.ceil(len(branch_map) * min_fwd_share):
        return None

    top_dests = sorted(dest_counts.items(), key=lambda x: (-x[1], x[0]))[:max_dest_set]
    converging = sum(c for _, c in top_dests)
    confidence = "MEDIUM" if converging >= min_conv else "LOW"

    all_ev = [
        _ev_from_movement(m, evidence_kind="INFERRED")
        for m in (list(branch_map.values()) + fwd_legs)[:cap]
    ]
    return FindingResult(
        rule_id="R-06",
        severity=str(cfg["severity"]),
        confidence=confidence,
        evidence_kind="INFERRED",
        occurrences=converging if confidence == "MEDIUM" else len(fwd_legs),
        score_contribution=Decimal("0"),
        headline=(
            f"Fan-out to {len(branch_map)} branches with {len(fwd_legs)} "
            f"rapid forward(s) ({converging} converging)"
        ),
        reasoning=(
            f"R-06 observed fan-out ({len(branch_map)} branches) "
            f"and forwarding ({len(fwd_legs)} legs)."
        ),
        limitations=(
            "The pattern resembles layering but is also produced by payment distribution "
            "and exchange operations. It is a candidate for further investigation, "
            "not a conclusion."
        ),
        evidence=all_ev,
    )


def evaluate_r07(window: WalletWindow, ruleset: dict[str, Any]) -> FindingResult | None:
    """R-07 NOVEL_COUNTERPARTY_BURST: surge in new outbound non-dust counterparties."""
    cfg = ruleset["rules"]["R-07"]
    if not cfg.get("enabled", True):
        return None
    p = cfg["params"]
    addr = window.address.lower()
    min_novel = int(p["min_novel_counterparties"])
    min_share = float(p["min_novel_share"])
    max_base_share = float(p["max_baseline_novel_share"])
    dust_eth = Decimal(str(p["dust_threshold_native_eth"]))
    cap = int(ruleset["global"].get("evidence_cap_per_finding", 25))

    base_cps = {
        m.to_address
        for m in window.baseline_movements
        if m.from_address == addr and m.to_address not in (addr, ZERO_ADDRESS)
    }
    out_movs = sorted(
        (
            m
            for m in window.movements
            if m.from_address == addr
            and m.to_address not in (addr, ZERO_ADDRESS)
            and not (
                m.asset_class == "NATIVE"
                and m.amount_decimal is not None
                and m.amount_decimal < dust_eth
            )
        ),
        key=lambda m: (m.block_time, m.tx_hash, m.movement_id),
    )
    win_cps = {m.to_address for m in out_movs}
    if not win_cps:
        return None

    novel_cps = win_cps - base_cps
    novel_share = len(novel_cps) / len(win_cps)
    if len(novel_cps) < min_novel or novel_share < min_share:
        return None

    has_baseline = len(base_cps) > 0
    if has_baseline:
        confidence = (
            "MEDIUM" if (1.0 - novel_share) <= max_base_share or len(base_cps) >= 5 else "LOW"
        )
    else:
        confidence = "LOW"

    first_contacts: list[MovementRecord] = []
    seen: set[str] = set()
    for m in out_movs:
        if m.to_address in novel_cps and m.to_address not in seen:
            seen.add(m.to_address)
            first_contacts.append(m)

    return FindingResult(
        rule_id="R-07",
        severity=str(cfg["severity"]),
        confidence=confidence,
        evidence_kind="OBSERVED",
        occurrences=len(novel_cps),
        score_contribution=Decimal("0"),
        headline=(
            f"Initiated transfers to {len(novel_cps)} novel counterparties "
            f"({round(novel_share * 100, 1)}% of outbound)"
        ),
        reasoning=(
            f"R-07 triggered: {len(novel_cps)} novel counterparties "
            f"(share {novel_share:.2f} >= {min_share})."
        ),
        limitations="Contact with many new addresses can reflect ordinary changes in use.",
        evidence=[_ev_from_movement(m) for m in first_contacts[:cap]],
    )


def evaluate_all_rules(window: WalletWindow, ruleset: dict[str, Any]) -> list[FindingResult]:
    """Evaluate R-01..R-07 with common skip conditions (SPEC 9.3)."""
    if window.coverage_status == "NONE":
        return []
    if window.entity_class in ("HIGH_VOLUME_ENTITY", "KNOWN_INFRASTRUCTURE"):
        return []

    evaluators = (
        evaluate_r01,
        evaluate_r02,
        evaluate_r03,
        evaluate_r04,
        evaluate_r05,
        evaluate_r06,
        evaluate_r07,
    )
    findings: list[FindingResult] = []
    for fn in evaluators:
        res = fn(window, ruleset)
        if res is not None:
            findings.append(res)
    return findings

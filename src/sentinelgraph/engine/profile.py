"""Wallet behavioural profile metrics M-01 to M-18 (T3.1)."""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from datetime import datetime
from decimal import Decimal
from typing import Any

from sentinelgraph.engine.models import ZERO_ADDRESS, ProfileResult, WalletWindow


def _percentile(sorted_vals: list[Decimal], p: float) -> Decimal:
    if not sorted_vals:
        return Decimal("0")
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    idx = (len(sorted_vals) - 1) * p
    lo = int(math.floor(idx))
    hi = int(math.ceil(idx))
    if lo == hi:
        return sorted_vals[lo]
    frac = Decimal(str(idx - lo))
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * frac


def _median(sorted_vals: list[Decimal]) -> Decimal:
    return _percentile(sorted_vals, 0.5)


def compute_wallet_profile(
    window: WalletWindow,
    protocol_registry: list[dict[str, Any]] | None = None,
) -> ProfileResult:
    """Compute deterministic behavioural profile M-01..M-18 from WalletWindow."""
    addr = window.address.lower()
    events = sorted(window.activity_events, key=lambda e: (e.block_time, e.tx_hash))
    movements = sorted(
        window.movements,
        key=lambda m: (m.block_time, m.tx_hash, m.movement_id),
    )

    # M-01, M-02, M-03: distinct tx counts
    tx_all = {e.tx_hash for e in events}
    tx_init = {e.tx_hash for e in events if e.is_initiator}
    tx_failed = {e.tx_hash for e in events if e.is_initiator and e.is_failed}

    # M-04..M-09: movement counts & exact Decimal volumes
    mov_in = [m for m in movements if m.to_address == addr]
    mov_out = [m for m in movements if m.from_address == addr]

    native_in = sum(
        (m.amount_decimal or Decimal("0") for m in mov_in if m.asset_class == "NATIVE"),
        Decimal("0"),
    )
    native_out = sum(
        (m.amount_decimal or Decimal("0") for m in mov_out if m.asset_class == "NATIVE"),
        Decimal("0"),
    )
    native_vals = sorted(
        m.amount_decimal
        for m in movements
        if m.asset_class == "NATIVE" and m.amount_decimal is not None
    )

    stable_in = sum(
        (m.usd_equiv or Decimal("0") for m in mov_in if m.asset_class == "STABLECOIN"),
        Decimal("0"),
    )
    stable_out = sum(
        (m.usd_equiv or Decimal("0") for m in mov_out if m.asset_class == "STABLECOIN"),
        Decimal("0"),
    )
    stable_vals = sorted(
        m.usd_equiv for m in movements if m.asset_class == "STABLECOIN" and m.usd_equiv is not None
    )

    other_tok_movs = [m for m in movements if m.asset_class == "ERC20"]
    other_tok_assets = {m.asset_id for m in other_tok_movs if m.asset_id is not None}

    # M-10, M-11: active days & rate
    active_dates = sorted({e.block_time.date().isoformat() for e in events})
    active_days = len(active_dates)
    window_days = max(1, window.window_days)
    activity_rate = round(active_days / window_days, 4)
    tx_per_active_day = round(len(tx_all) / active_days, 4) if active_days > 0 else 0.0

    # M-12, M-13: inter-event times & burstiness
    inter_secs: list[float] = []
    if len(events) >= 2:
        inter_secs = sorted(
            (b.block_time - a.block_time).total_seconds()
            for a, b in zip(events[:-1], events[1:], strict=True)
        )
    mean_inter = round(sum(inter_secs) / len(inter_secs), 2) if inter_secs else None
    median_inter: float | None = None
    if inter_secs:
        mid = len(inter_secs) // 2
        median_inter = (
            round(inter_secs[mid], 2)
            if len(inter_secs) % 2 == 1
            else round((inter_secs[mid - 1] + inter_secs[mid]) / 2.0, 2)
        )

    burstiness: float | None = None
    if len(events) >= 10 and inter_secs:
        mu = sum(inter_secs) / len(inter_secs)
        var = sum((x - mu) ** 2 for x in inter_secs) / len(inter_secs)
        sigma = math.sqrt(var)
        if sigma + mu > 0:
            burstiness = round((sigma - mu) / (sigma + mu), 4)

    # M-14: unique counterparties (exclude self and zero address)
    cp_set: set[str] = set()
    for m in movements:
        if m.from_address == addr and m.to_address not in (addr, ZERO_ADDRESS):
            cp_set.add(m.to_address)
        if m.to_address == addr and m.from_address not in (addr, ZERO_ADDRESS):
            cp_set.add(m.from_address)

    kind_counts = Counter(window.address_kinds.get(cp, "UNKNOWN") for cp in cp_set)

    # M-15: outbound shares
    total_mov_dir = len(mov_in) + len(mov_out)
    outbound_share_count = round(len(mov_out) / total_mov_dir, 4) if total_mov_dir > 0 else 0.0
    total_native = native_in + native_out
    outbound_share_native = round(float(native_out / total_native), 4) if total_native > 0 else 0.0

    # M-16: activity pattern
    daily_counts: dict[str, int] = defaultdict(int)
    hour_hist = [0] * 24
    dow_hist = [0] * 7
    for e in events:
        daily_counts[e.block_time.date().isoformat()] += 1
        hour_hist[e.block_time.hour] += 1
        dow_hist[e.block_time.weekday()] += 1
    longest_dormant_sec = max(inter_secs) if inter_secs else None

    # M-17: protocol interactions
    addr_to_proto: dict[str, str] = {}
    for proto in protocol_registry or []:
        pname = str(proto.get("name", ""))
        for paddr in proto.get("addresses", []):
            addr_to_proto[str(paddr).lower()] = pname

    proto_stats: dict[str, dict[str, Any]] = {}
    for m in movements:
        other = m.to_address if m.from_address == addr else m.from_address
        if other in addr_to_proto:
            pname = addr_to_proto[other]
            if pname not in proto_stats:
                proto_stats[pname] = {
                    "protocol": pname,
                    "count": 0,
                    "first_seen": m.block_time.isoformat(),
                    "last_seen": m.block_time.isoformat(),
                }
            proto_stats[pname]["count"] += 1
            proto_stats[pname]["last_seen"] = m.block_time.isoformat()

    # M-18 & warnings
    warnings: list[str] = []
    if window.entity_class in ("HIGH_VOLUME_ENTITY", "KNOWN_INFRASTRUCTURE"):
        warnings.append(window.entity_class)
    if window.truncated or window.coverage_status == "TRUNCATED":
        warnings.append("TRUNCATED")
    if window.coverage_status == "PARTIAL":
        warnings.append("PARTIAL_COVERAGE")
    if len(movements) < 10:
        warnings.append("LOW_ACTIVITY")

    first_event_dt: datetime | None = events[0].block_time if events else None
    last_event_dt: datetime | None = events[-1].block_time if events else None
    horizon_age_days = (
        (window.data_as_of - first_event_dt).days if first_event_dt is not None else 0
    )

    metrics: dict[str, Any] = {
        "M-01_tx_count_total": len(tx_all),
        "M-02_tx_count_initiated": len(tx_init),
        "M-03_tx_count_failed": len(tx_failed),
        "M-04_movement_count_in": len(mov_in),
        "M-04_movement_count_out": len(mov_out),
        "M-05_volume_native_in_eth": str(native_in),
        "M-05_volume_native_out_eth": str(native_out),
        "M-06_volume_stable_usd_in": str(stable_in),
        "M-06_volume_stable_usd_out": str(stable_out),
        "M-06_assumption": "Allowlisted stablecoins valued at 1.00 USD per unit",
        "M-07_other_token_transfer_count": len(other_tok_movs),
        "M-07_other_token_distinct_assets": len(other_tok_assets),
        "M-08_avg_value_native_eth": (
            str((sum(native_vals, Decimal("0")) / len(native_vals)).quantize(Decimal("0.000001")))
            if native_vals
            else "0"
        ),
        "M-08_median_value_native_eth": str(_median(native_vals)),
        "M-08_p95_value_native_eth": str(_percentile(native_vals, 0.95)),
        "M-09_avg_value_stable_usd": (
            str((sum(stable_vals, Decimal("0")) / len(stable_vals)).quantize(Decimal("0.01")))
            if stable_vals
            else "0"
        ),
        "M-09_median_value_stable_usd": str(_median(stable_vals)),
        "M-10_active_days": active_days,
        "M-10_activity_rate": activity_rate,
        "M-11_tx_per_active_day": tx_per_active_day,
        "M-12_mean_inter_event_seconds": mean_inter,
        "M-12_median_inter_event_seconds": median_inter,
        "M-13_burstiness": burstiness,
        "M-14_unique_counterparties": len(cp_set),
        "M-14_counterparty_kinds": {
            "EOA": kind_counts.get("EOA", 0),
            "CONTRACT": kind_counts.get("CONTRACT", 0),
            "UNKNOWN": kind_counts.get("UNKNOWN", 0),
        },
        "M-15_outbound_share_count": outbound_share_count,
        "M-15_outbound_share_value_native": outbound_share_native,
        "M-16_daily_series": [{"date": d, "tx_count": c} for d, c in sorted(daily_counts.items())],
        "M-16_hour_of_day_utc": hour_hist,
        "M-16_day_of_week": dow_hist,
        "M-16_first_seen_in_window": first_event_dt.isoformat() if first_event_dt else None,
        "M-16_last_seen_in_window": last_event_dt.isoformat() if last_event_dt else None,
        "M-16_longest_dormant_seconds": (
            round(longest_dormant_sec, 2) if longest_dormant_sec is not None else None
        ),
        "M-16_known_horizon_age_days": horizon_age_days,
        "M-17_protocol_interactions": sorted(
            proto_stats.values(), key=lambda x: (-x["count"], x["protocol"])
        ),
        "M-18_coverage": {
            "status": window.coverage_status,
            "truncated": window.truncated,
            "covered_block_range": list(window.covered_block_range)
            if window.covered_block_range
            else None,
            "data_as_of": window.data_as_of.isoformat(),
            "providers": window.providers,
            "feed_counts": window.feed_counts,
        },
    }

    return ProfileResult(
        chain_id=window.chain_id,
        address=addr,
        address_kind=window.address_kind,
        entity_class=window.entity_class,
        self_labels=window.self_labels,
        warnings=warnings,
        metrics=metrics,
    )

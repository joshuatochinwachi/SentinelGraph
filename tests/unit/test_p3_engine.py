"""Unit tests for Phase 3 intelligence engine (M-01..M-18, R-01..R-07, graph, scoring)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path

from sentinelgraph.engine.graph import (
    build_ego_graph,
    find_bounded_paths,
    find_common_counterparties,
)
from sentinelgraph.engine.models import (
    ActivityEventRecord,
    LabelMatchRecord,
    MovementRecord,
    WalletWindow,
    load_banned_vocabulary,
    load_ruleset,
)
from sentinelgraph.engine.profile import compute_wallet_profile
from sentinelgraph.engine.scoring import score_wallet

ROOT = Path(__file__).resolve().parents[2]
RULESET_PATH = ROOT / "config" / "ruleset.yaml"
VOCAB_PATH = ROOT / "config" / "vocabulary.yaml"

T0 = datetime(2026, 12, 1, 0, 0, tzinfo=UTC)


def _syn_addr(n: int) -> str:
    return f"0x{n:040x}"


def _syn_hash(n: int) -> str:
    return f"0x{n:064x}"


def _mov(
    idx: int,
    src: str,
    dst: str,
    eth: str,
    dt: datetime,
    asset_class: str = "NATIVE",
) -> MovementRecord:
    dec = Decimal(eth)
    return MovementRecord(
        movement_id=f"m-{idx}",
        chain_id=1,
        tx_hash=_syn_hash(idx),
        movement_kind="NATIVE_TX" if asset_class == "NATIVE" else "TOKEN",
        trace_ref=None,
        from_address=src,
        to_address=dst,
        asset_id=None if asset_class == "NATIVE" else 1,
        asset_class=asset_class,
        amount_raw=dec * Decimal(10**18),
        amount_decimal=dec,
        usd_equiv=dec if asset_class == "STABLECOIN" else None,
        block_number=1000 + idx,
        block_time=dt,
    )


def _ev(
    idx: int, wallet: str, dt: datetime, *, initiator: bool = True, failed: bool = False
) -> ActivityEventRecord:
    return ActivityEventRecord(
        chain_id=1,
        wallet=wallet,
        tx_hash=_syn_hash(idx),
        block_time=dt,
        is_initiator=initiator,
        is_recipient=not initiator,
        is_failed=failed,
    )


def test_profile_metrics_m01_to_m18_and_distinct_tx_counting() -> None:
    """AC-ENG-01 & SCN-20: hand-calculated metrics; 1 tx with 2 movements counts once."""
    w = _syn_addr(1)
    cp1 = _syn_addr(2)
    movs = [
        MovementRecord(
            movement_id="m1",
            chain_id=1,
            tx_hash=_syn_hash(1),
            movement_kind="NATIVE_TX",
            trace_ref=None,
            from_address=w,
            to_address=cp1,
            asset_id=None,
            asset_class="NATIVE",
            amount_raw=Decimal(2 * 10**18),
            amount_decimal=Decimal("2"),
            usd_equiv=None,
            block_number=100,
            block_time=T0,
        ),
        MovementRecord(
            movement_id="m2",
            chain_id=1,
            tx_hash=_syn_hash(1),  # same tx_hash!
            movement_kind="INTERNAL",
            trace_ref="0_0",
            from_address=cp1,
            to_address=w,
            asset_id=None,
            asset_class="NATIVE",
            amount_raw=Decimal(1 * 10**18),
            amount_decimal=Decimal("1"),
            usd_equiv=None,
            block_number=100,
            block_time=T0,
        ),
    ]
    evs = [_ev(1, w, T0)]
    win = WalletWindow(
        chain_id=1,
        address=w,
        window_start=T0 - timedelta(days=90),
        window_end=T0 + timedelta(days=1),
        window_days=90,
        as_of_block=100,
        data_as_of=T0 + timedelta(days=1),
        coverage_status="COMPLETE",
        truncated=False,
        movements=movs,
        activity_events=evs,
        address_kinds={cp1: "EOA"},
    )
    prof = compute_wallet_profile(win)
    assert prof.metrics["M-01_tx_count_total"] == 1
    assert prof.metrics["M-04_movement_count_in"] == 1
    assert prof.metrics["M-04_movement_count_out"] == 1
    assert prof.metrics["M-05_volume_native_in_eth"] == "1"
    assert prof.metrics["M-05_volume_native_out_eth"] == "2"
    assert prof.metrics["M-14_unique_counterparties"] == 1


def test_r01_rapid_pass_through_positive_and_negative() -> None:
    """SCN-01 & SCN-02: rapid inflows+outflows trigger R-01; slow exit does not."""
    ruleset, _ = load_ruleset(RULESET_PATH)
    w = _syn_addr(10)
    movs: list[MovementRecord] = []
    evs: list[ActivityEventRecord] = []
    idx = 1
    for day in range(1, 6):
        dt_in = T0 + timedelta(days=day)
        dt_out = dt_in + timedelta(minutes=20)
        movs.append(_mov(idx, _syn_addr(20 + day), w, "5", dt_in))
        evs.append(_ev(idx, w, dt_in, initiator=False))
        idx += 1
        movs.append(_mov(idx, w, _syn_addr(99), "4.9", dt_out))
        evs.append(_ev(idx, w, dt_out, initiator=True))
        idx += 1

    win = WalletWindow(
        chain_id=1,
        address=w,
        window_start=T0,
        window_end=T0 + timedelta(days=10),
        window_days=10,
        as_of_block=2000,
        data_as_of=T0 + timedelta(days=10),
        coverage_status="COMPLETE",
        truncated=False,
        movements=movs,
        activity_events=evs,
    )
    res = score_wallet(win, ruleset)
    assert any(f.rule_id == "R-01" for f in res.findings)
    r01 = next(f for f in res.findings if f.rule_id == "R-01")
    assert r01.occurrences == 5
    assert r01.confidence == "MEDIUM"

    # Slow exit (3 days later) -> R-01 does not fire
    slow_movs = []
    for i, m in enumerate(movs):
        slow_movs.append(
            _mov(
                i + 1,
                m.from_address,
                m.to_address,
                str(m.amount_decimal),
                T0 + timedelta(days=i * 3),
            )
        )
    slow_win = WalletWindow(
        chain_id=1,
        address=w,
        window_start=T0,
        window_end=T0 + timedelta(days=40),
        window_days=40,
        as_of_block=2000,
        data_as_of=T0 + timedelta(days=40),
        coverage_status="COMPLETE",
        truncated=False,
        movements=slow_movs,
        activity_events=evs,
    )
    slow_res = score_wallet(slow_win, ruleset)
    assert not any(f.rule_id == "R-01" for f in slow_res.findings)


def test_r02_burst_r03_large_r04_r05_r06_r07_and_determinism() -> None:
    """AC-ENG-02..09: R-02, R-03, R-04, R-05, R-06, R-07, hub exclusion, and determinism."""
    ruleset, _ = load_ruleset(RULESET_PATH)
    w = _syn_addr(100)
    sanc = _syn_addr(999)
    interm = _syn_addr(200)
    dest = _syn_addr(300)

    movs: list[MovementRecord] = []
    evs: list[ActivityEventRecord] = []
    ext: list[MovementRecord] = []

    # 30 burst txs in 10 min + novel counterparties + 50 ETH large transfer + fan-out
    for i in range(1, 32):
        dt = T0 + timedelta(seconds=i * 15)
        amt = "50" if i == 1 else "1.5"
        recv = _syn_addr(400 + i)
        movs.append(_mov(i, w, recv, amt, dt))
        evs.append(_ev(i, w, dt))

    # Indirect 2-hop via interm <-> sanc + fan-out forwarding to dest
    movs.append(_mov(50, interm, w, "2", T0 + timedelta(hours=1)))
    evs.append(_ev(50, w, T0 + timedelta(hours=1), initiator=False))
    ext.append(_mov(51, sanc, interm, "2", T0 + timedelta(minutes=30)))
    for b in range(1, 22):
        ext.append(_mov(60 + b, _syn_addr(400 + b), dest, "1.4", T0 + timedelta(hours=2)))

    win = WalletWindow(
        chain_id=1,
        address=w,
        window_start=T0,
        window_end=T0 + timedelta(days=1),
        window_days=1,
        as_of_block=5000,
        data_as_of=T0 + timedelta(days=1),
        coverage_status="COMPLETE",
        truncated=False,
        movements=movs,
        activity_events=evs,
        extended_movements=ext,
        sanctioned_addresses={sanc},
        address_degrees={interm: 5},
        label_matches=[
            LabelMatchRecord(
                movement_id="m-50",
                chain_id=1,
                tx_hash=_syn_hash(50),
                block_number=1050,
                block_time=T0 + timedelta(hours=1),
                from_address=sanc,
                to_address=w,
                amount_decimal="2",
                matched_side="FROM",
                labelled_address=sanc,
                label_type="SANCTIONED",
                label_source_name="OFAC_SDN",
                label_published_at="2026-12-10",
            )
        ],
    )

    r1 = score_wallet(win, ruleset)
    r2 = score_wallet(win, ruleset)
    assert r1.output_hash == r2.output_hash
    rule_ids = {f.rule_id for f in r1.findings}
    assert {"R-02", "R-03", "R-04", "R-05", "R-06", "R-07"}.issubset(rule_ids)
    assert r1.score is not None and r1.score <= Decimal("100.00")

    # High-volume entity emits no findings (AC-ENG-07)
    hv_win = WalletWindow(
        chain_id=1,
        address=w,
        window_start=T0,
        window_end=T0 + timedelta(days=1),
        window_days=1,
        as_of_block=5000,
        data_as_of=T0 + timedelta(days=1),
        coverage_status="COMPLETE",
        truncated=False,
        entity_class="HIGH_VOLUME_ENTITY",
        movements=movs,
        activity_events=evs,
    )
    hv_res = score_wallet(hv_win, ruleset)
    assert hv_res.band == "INSUFFICIENT_DATA"
    assert hv_res.findings == []

    # Language policy check (AC-ENG-09)
    banned = load_banned_vocabulary(VOCAB_PATH)
    blob = " ".join(
        [r1.disclaimer_text]
        + [f.headline + " " + f.reasoning + " " + f.limitations for f in r1.findings]
    ).lower()
    for term in banned:
        assert term not in blob


def test_graph_analytics_observed_vs_inferred_and_hub_exclusion() -> None:
    """AC-ENG-08: edges are OBSERVED, groups are INFERRED, hubs are not expanded."""
    w = _syn_addr(1)
    hub = _syn_addr(2)
    leaf_behind_hub = _syn_addr(3)
    peer = _syn_addr(4)

    movs = [
        _mov(1, w, hub, "1", T0),
        _mov(2, hub, leaf_behind_hub, "1", T0 + timedelta(minutes=5)),
        _mov(3, w, peer, "2", T0 + timedelta(minutes=10)),
    ]
    ego = build_ego_graph(w, movs, depth=2, high_volume_addresses={hub})
    node_addrs = {n["address"] for n in ego.nodes}
    assert hub in node_addrs
    assert peer in node_addrs
    assert leaf_behind_hub not in node_addrs  # hub was not expanded!
    assert all(e.evidence_kind == "OBSERVED" for e in ego.edges)
    assert all(g["evidence_kind"] == "INFERRED" for g in ego.connected_groups)

    common = find_common_counterparties(w, leaf_behind_hub, movs)
    assert hub in common["shared_counterparties"]
    paths = find_bounded_paths(w, leaf_behind_hub, movs, max_hops=3)
    assert len(paths) == 1
    assert paths[0]["hops"] == 2

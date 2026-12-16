"""Deterministic NetworkX graph intelligence module (T3.5, SPEC 9.5)."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any

import networkx as nx

from sentinelgraph.engine.models import ZERO_ADDRESS, MovementRecord


@dataclass(frozen=True)
class GraphEdge:
    """Observed directed edge between two addresses."""

    source: str
    target: str
    movement_count: int
    distinct_tx_count: int
    value_native: str
    value_stable_usd_eq: str
    sample_tx_hashes: list[str]
    evidence_kind: str = "OBSERVED"


@dataclass(frozen=True)
class EgoGraphResult:
    """Bounded ego graph with explicit OBSERVED edges and INFERRED connected groups."""

    center: str
    depth: int
    nodes: list[dict[str, Any]]
    edges: list[GraphEdge]
    connected_groups: list[dict[str, Any]]
    truncated: bool


def build_directed_graph(movements: list[MovementRecord]) -> nx.DiGraph:
    """Aggregate movements into a deterministic NetworkX DiGraph."""
    agg: dict[tuple[str, str], dict[str, Any]] = {}
    for m in sorted(movements, key=lambda x: (x.block_time, x.tx_hash, x.movement_id)):
        if m.from_address == m.to_address or ZERO_ADDRESS in (m.from_address, m.to_address):
            continue
        key = (m.from_address, m.to_address)
        if key not in agg:
            agg[key] = {
                "movement_count": 0,
                "tx_hashes": set(),
                "value_native": Decimal("0"),
                "value_stable": Decimal("0"),
                "samples": [],
            }
        entry = agg[key]
        entry["movement_count"] += 1
        entry["tx_hashes"].add(m.tx_hash)
        if m.asset_class == "NATIVE" and m.amount_decimal is not None:
            entry["value_native"] += m.amount_decimal
        if m.usd_equiv is not None:
            entry["value_stable"] += m.usd_equiv
        if m.tx_hash not in entry["samples"] and len(entry["samples"]) < 5:
            entry["samples"].append(m.tx_hash)

    g = nx.DiGraph()
    for (src, dst), d in sorted(agg.items()):
        g.add_edge(
            src,
            dst,
            movement_count=d["movement_count"],
            distinct_tx_count=len(d["tx_hashes"]),
            value_native=d["value_native"],
            value_stable=d["value_stable"],
            sample_tx_hashes=d["samples"],
        )
    return g


def build_ego_graph(
    center: str,
    movements: list[MovementRecord],
    *,
    depth: int = 2,
    expand_top_n: int = 25,
    max_nodes: int = 150,
    max_edges: int = 600,
    hub_degree_cap: int = 1000,
    high_volume_addresses: set[str] | None = None,
) -> EgoGraphResult:
    """Build bounded ego graph with hub exclusion and INFERRED connected groups."""
    c = center.lower()
    hv = {a.lower() for a in (high_volume_addresses or set())}
    full_g = build_directed_graph(movements)
    if c not in full_g:
        full_g.add_node(c)

    visited: set[str] = {c}
    frontier: list[str] = [c]
    truncated = False

    for _ in range(max(1, min(depth, 3))):
        next_frontier: list[str] = []
        for node in sorted(frontier):
            deg = full_g.degree(node)
            if node != c and (deg > hub_degree_cap or node in hv):
                continue  # Hub exclusion: keep endpoint, do not expand

            neighbors: list[tuple[Decimal, int, str]] = []
            for nbr in set(full_g.successors(node)) | set(full_g.predecessors(node)):
                val = Decimal("0")
                cnt = 0
                if full_g.has_edge(node, nbr):
                    ed = full_g[node][nbr]
                    val += ed["value_native"] + ed["value_stable"]
                    cnt += ed["distinct_tx_count"]
                if full_g.has_edge(nbr, node):
                    ed = full_g[nbr][node]
                    val += ed["value_native"] + ed["value_stable"]
                    cnt += ed["distinct_tx_count"]
                neighbors.append((val, cnt, nbr))

            neighbors.sort(key=lambda x: (-x[0], -x[1], x[2]))
            for _, _, nbr in neighbors[:expand_top_n]:
                if nbr not in visited:
                    if len(visited) >= max_nodes:
                        truncated = True
                        break
                    visited.add(nbr)
                    next_frontier.append(nbr)
            if truncated:
                break
        frontier = next_frontier
        if not frontier or truncated:
            break

    sub = full_g.subgraph(visited)
    edges: list[GraphEdge] = []
    for u, v, data in sorted(sub.edges(data=True), key=lambda e: (e[0], e[1])):
        if len(edges) >= max_edges:
            truncated = True
            break
        edges.append(
            GraphEdge(
                source=u,
                target=v,
                movement_count=int(data["movement_count"]),
                distinct_tx_count=int(data["distinct_tx_count"]),
                value_native=str(data["value_native"]),
                value_stable_usd_eq=str(data["value_stable"]),
                sample_tx_hashes=list(data["sample_tx_hashes"]),
                evidence_kind="OBSERVED",
            )
        )

    nodes = [
        {
            "address": n,
            "is_center": n == c,
            "is_hub": full_g.degree(n) > hub_degree_cap or n in hv,
            "degree": int(full_g.degree(n)),
        }
        for n in sorted(visited)
    ]

    # Connected groups on hub-excluded subgraph (INFERRED)
    non_hub_nodes = [n for n in visited if not (full_g.degree(n) > hub_degree_cap or n in hv)]
    hub_excluded = sub.subgraph(non_hub_nodes).to_undirected()
    groups = [
        {
            "group_id": idx,
            "evidence_kind": "INFERRED",
            "description": "Wallets connected by observed transfers (hub-excluded)",
            "addresses": sorted(comp),
        }
        for idx, comp in enumerate(
            sorted(nx.connected_components(hub_excluded), key=lambda s: (-len(s), min(s))),
            start=1,
        )
        if len(comp) >= 2
    ]

    return EgoGraphResult(
        center=c,
        depth=depth,
        nodes=nodes,
        edges=edges,
        connected_groups=groups,
        truncated=truncated,
    )


def find_common_counterparties(
    addr_a: str,
    addr_b: str,
    movements: list[MovementRecord],
) -> dict[str, Any]:
    """Compute shared counterparties and Jaccard similarity between two wallets."""
    a, b = addr_a.lower(), addr_b.lower()
    cp_a: set[str] = set()
    cp_b: set[str] = set()
    for m in movements:
        if m.from_address == a and m.to_address not in (a, ZERO_ADDRESS):
            cp_a.add(m.to_address)
        elif m.to_address == a and m.from_address not in (a, ZERO_ADDRESS):
            cp_a.add(m.from_address)
        if m.from_address == b and m.to_address not in (b, ZERO_ADDRESS):
            cp_b.add(m.to_address)
        elif m.to_address == b and m.from_address not in (b, ZERO_ADDRESS):
            cp_b.add(m.from_address)

    shared = sorted(cp_a & cp_b)
    union_sz = len(cp_a | cp_b)
    jaccard = round(len(shared) / union_sz, 4) if union_sz > 0 else 0.0
    return {
        "address_a": a,
        "address_b": b,
        "counterparties_a": len(cp_a),
        "counterparties_b": len(cp_b),
        "shared_count": len(shared),
        "jaccard_similarity": jaccard,
        "shared_counterparties": shared,
        "evidence_kind": "OBSERVED",
    }


def find_bounded_paths(
    from_addr: str,
    to_addr: str,
    movements: list[MovementRecord],
    *,
    max_hops: int = 4,
    max_paths: int = 10,
) -> list[dict[str, Any]]:
    """Find shortest bounded paths (BFS) ordered by hops then address."""
    src, dst = from_addr.lower(), to_addr.lower()
    g = build_directed_graph(movements)
    if src not in g or dst not in g:
        return []
    paths: list[dict[str, Any]] = []
    for path in nx.all_simple_paths(g, source=src, target=dst, cutoff=max_hops):
        edges = [
            {
                "from": u,
                "to": v,
                "distinct_tx_count": int(g[u][v]["distinct_tx_count"]),
                "sample_tx_hashes": list(g[u][v]["sample_tx_hashes"]),
                "evidence_kind": "OBSERVED",
            }
            for u, v in zip(path[:-1], path[1:], strict=True)
        ]
        paths.append(
            {"hops": len(path) - 1, "nodes": path, "edges": edges, "evidence_kind": "INFERRED"}
        )
        if len(paths) >= max_paths:
            break
    paths.sort(key=lambda p: (p["hops"], p["nodes"]))
    return paths

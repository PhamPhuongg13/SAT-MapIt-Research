"""Check certificates and compare the certified prefix with the tiny oracle."""

import random

import pytest

from src.cgra_bounded_oracle import minimum_ii_oracle
from src.cgra_bt_direction_c_bounds import (
    certified_bounds_report,
    certified_lower_ii_bound,
    solve_certified_bounds_o6_min_ii,
)
from src.cgra_compact_o456 import solve_compact_min_ii
from src.fixed_ii_reference import validate_mapping


def certificates(nodes, edges, links, kind):
    return [c for c in certified_bounds_report(nodes, edges, links)["certificates"]
            if c["kind"] == kind]


def test_resource_certificate():
    (proof,) = certificates(range(5), [], {0: {1}, 1: set()}, "res_mii")
    assert proof["bound"] == 3
    assert proof["covers_prefix"]
    assert proof["node_count"] > proof["pe_count"] * proof["ii"]


def test_exact_recurrence_certificate():
    edges = [(0, 1, 0), (1, 2, 0), (2, 0, 2)]
    (proof,) = certificates(range(3), edges, {0: {1}, 1: {0}}, "rec_mii")
    cycle = proof["cycle"]
    assert set(cycle) == set(edges)
    assert all(a[1] == b[0] for a, b in zip(cycle, cycle[1:] + cycle[:1]))
    assert proof["latency"] == 3 and proof["distance"] == 2
    assert proof["ii"] * proof["distance"] < proof["latency"]
    assert proof["bound"] == 2


def test_negative_cycle_certificate_uses_upper_delay():
    edges = [(0, 1, 0), (1, 2, 0), (2, 3, 0), (0, 3, 0)]
    links = {p: set(range(4)) - {p} for p in range(4)}
    proofs = certificates(range(4), edges, links, "difference_constraints")
    assert certified_lower_ii_bound(range(4), edges, links) == 3
    assert [p["ii"] for p in proofs] == [1, 2]
    for proof in proofs:
        cycle = proof["cycle"]
        ii = proof["ii"]
        arcs = {(u, v, (1 - d) * ii) for u, v, d in edges}
        arcs |= {(v, u, d * ii - 1) for u, v, d in edges}
        assert set(cycle) <= arcs
        assert all(a[1] == b[0] for a, b in zip(cycle, cycle[1:] + cycle[:1]))
        assert sum(w for _, _, w in cycle) == proof["total_weight"] < 0


def test_directed_two_hop_ball_certificate():
    links = {0: {1}, 1: set(), 2: {3}, 3: set()}
    edges = [(0, 1, 0), (1, 2, 0)]
    proofs = certificates(range(3), edges, links, "pe_ball")
    proof = next(p for p in proofs if p["direction"] == "out")
    assert proof["hops"] == 2 and proof["root"] == 0
    assert proof["nodes"] == [0, 1, 2]
    assert proof["pe_ball_sizes"] == {0: 2, 1: 1, 2: 2, 3: 1}
    assert proof["capacity"] == 2 and proof["bound"] == 2


@pytest.mark.parametrize("direction", ["out", "in"])
def test_local_bandwidth_certificate(direction):
    links = {0: {1}, 1: set(), 2: {3}, 3: set()}
    edges = [(0, leaf, 0) if direction == "out" else (leaf, 0, 0) for leaf in (1, 2)]
    # A duplicate dependency is still just one consumer.
    edges.append(edges[0])
    proofs = certificates(range(3), edges, links, "local_bandwidth")
    (proof,) = [p for p in proofs if p["direction"] == direction]
    time = 1 if direction == "out" else -1
    assert proof["windows"] == [(1, time, time), (2, time, time)]
    assert proof["residues"] == [0]
    assert proof["capacity"] == 1 and proof["bound"] == 2


def test_tight_neighbors_collide_even_when_the_full_ball_fits():
    # Each length-two recurrence forces its consumer one cycle after the root.
    edges = [(0, v, 0) for v in (1, 2, 3)] + [(v, 0, 1) for v in (1, 2, 3)]
    links = {0: {1}, 1: {0}, 2: set()}
    report = certified_bounds_report(range(4), edges, links)
    proof = next(p for p in report["certificates"]
                 if p["kind"] == "local_bandwidth" and p["direction"] == "out")
    assert proof["ii"] == 2
    assert proof["windows"] == [(1, 1, 1), (2, 1, 1), (3, 1, 1)]
    assert proof["capacity"] == 2
    assert not any(p["kind"] == "pe_ball" and p["ii"] == 2
                   for p in report["certificates"])


@pytest.mark.parametrize("seed", range(120))
def test_no_false_pruning_against_independent_oracle(seed):
    rng = random.Random(seed)
    n = rng.randint(2, 5)
    nodes = tuple(range(n))
    pe_count = rng.randint(1, 4)
    links = {p: {q for q in range(pe_count) if p != q and rng.random() < 0.45}
             for p in range(pe_count)}
    # Plant a legal A1 witness on one PE at II=n and R=n. Forward edges have
    # distance zero, back edges wrap once, and a self-edge reads the next iteration.
    edges = [(u, v, int(u >= v)) for u in nodes for v in nodes if rng.random() < 0.24]
    if seed % 5 == 0:
        edges += [(u, (u + 1) % n, int(u == n - 1)) for u in nodes]
    if seed % 7 == 0:
        edges += [(0, v, 0) for v in range(1, n)]
    for model, registers in (("A0", None), ("A1", n)):
        optimum = minimum_ii_oracle(nodes, edges, links, model=model,
                                    registers=registers, max_ii=n)
        assert isinstance(optimum, int)
        assert certified_lower_ii_bound(nodes, edges, links, registers) <= optimum


@pytest.mark.parametrize("registers", [None, 0, 1, 4])
def test_o6_wrapper_preserves_minimum_and_search_limits(registers):
    nodes = range(4)
    edges = [(0, 1, 0), (1, 2, 0), (2, 3, 0), (0, 3, 0)]
    links = {p: set(range(4)) - {p} for p in range(4)}
    baseline = solve_compact_min_ii(nodes, edges, links, registers, max_ii=5)
    result = solve_certified_bounds_o6_min_ii(nodes, iter(edges), links, registers, max_ii=5)
    assert (result["status"], result["minimum_ii"]) == (baseline["status"], baseline["minimum_ii"])
    if result["minimum_ii"] is not None:
        assert validate_mapping(nodes, edges, links, result["minimum_ii"], result["mapping"])[0]
    assert result["certified_skipped_iis"] == [1, 2]
    bounded = solve_certified_bounds_o6_min_ii(nodes, edges, links, registers, min_ii=2, max_ii=2)
    assert bounded["status"] == "SEARCH_LIMIT_REACHED"
    assert bounded["minimum_ii"] is None and bounded["certified_skipped_iis"] == [2]


def test_incompatible_parallel_dependencies_and_empty_graph():
    nodes, edges, links = [0, 1], [(0, 1, 0), (0, 1, 1)], {0: {1}, 1: set()}
    for model, registers in (("A0", None), ("A1", 0)):
        assert minimum_ii_oracle(nodes, edges, links, model=model, registers=registers, max_ii=4) is None
        report = certified_bounds_report(nodes, edges, links, registers, max_ii=4)
        assert report["lower_bound"] == 5
        assert [p["ii"] for p in report["certificates"]] == [1, 2, 3, 4]
    assert certified_lower_ii_bound([], [], {0: set()}) == 1

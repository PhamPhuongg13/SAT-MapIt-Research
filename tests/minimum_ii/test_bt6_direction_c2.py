"""Differential soundness checks for generalized Direction C2 certificates."""

import random

from src.cgra_bounded_oracle import BOUNDED_UNRESOLVED, minimum_ii_oracle
from src.cgra_bt6_direction_c2_bounds import (
    _difference_constraints, certified_c2_lower_ii_bound, solve_c2_o6_min_ii,
)
from src.cgra_compact_o456 import solve_compact_min_ii


def test_difference_constraint_witness_is_negative_cycle():
    edges = [(0, 1, 0), (1, 2, 0), (2, 3, 0), (0, 3, 0)]
    cert, domains = _difference_constraints(tuple(range(4)), edges, 1)
    assert cert["total_weight"] < 0
    assert domains is None


def test_local_capacity_certificate_handles_shared_and_overlapping_consumers():
    nodes = tuple(range(6))
    edges = [(0, v, 0) for v in (1, 2, 3, 4)] + [(5, 2, 0), (5, 3, 0)]
    links = {0: {1}, 1: set(), 2: {3}, 3: set()}
    # The check is applicable to each hub independently; duplicate/shared
    # consumers remain one operation in every local capacity calculation.
    assert certified_c2_lower_ii_bound(nodes, edges, links, max_ii=6) >= 2


def test_no_false_pruning_vs_oracle_on_160_adversarial_graphs():
    checked = 0
    for seed in range(160):
        rng = random.Random(920_000 + seed)
        n = rng.randint(2, 5)
        nodes = tuple(range(n))
        pe_count = rng.randint(1, 4)
        links = {p: {q for q in range(pe_count) if q != p and rng.random() < 0.45}
                 for p in range(pe_count)}
        edges = [(u, v, int(u >= v)) for u in nodes for v in nodes
                 if rng.random() < (0.18 + (seed % 4) * 0.04)]
        if seed % 3 == 0:
            edges.extend((u, (u + 1) % n, int(u == n - 1)) for u in nodes)
        if seed % 5 == 0:
            edges.extend((0, v, 0) for v in range(1, n))
        # Differentially exercise a randomized subset of arbitrary graphs and
        # planted near-stars, fanouts, shared consumers, and short SCCs.
        lower = certified_c2_lower_ii_bound(nodes, edges, links, max_ii=n)
        for model, registers in (("A0", None), ("A1", n)):
            optimum = minimum_ii_oracle(
                nodes, edges, links, model=model, registers=registers,
                max_ii=n, search_budget=250_000, wall_clock_budget=2.0,
            )
            assert optimum != BOUNDED_UNRESOLVED, (seed, model)
            if isinstance(optimum, int):
                assert lower <= optimum, (seed, model, lower, optimum, nodes, edges, links)
            checked += 1
    assert checked >= 150


def test_o6_entrypoint_preserves_minimum_ii():
    nodes = tuple(range(4))
    edges = ((0, 1, 0), (1, 2, 0), (2, 3, 0), (0, 3, 0))
    links = {p: set(range(4)) - {p} for p in range(4)}
    baseline = solve_compact_min_ii(nodes, edges, links, max_ii=5)
    result = solve_c2_o6_min_ii(nodes, edges, links, max_ii=5)
    assert (result["status"], result["minimum_ii"]) == (
        baseline["status"], baseline["minimum_ii"]
    )

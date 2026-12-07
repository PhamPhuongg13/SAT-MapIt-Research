"""Exact graph coloring verification tests: adversarial + exhaustive n=0..5 (RA-06)."""

from itertools import combinations

from src import register_allocator as learn_ra
from src import register_allocator_verified as vra
from tests.register_allocation.oracles import (
    coloring_bruteforce_oracle,
    coloring_sat_oracle,
    is_valid_coloring,
)


def _complete_graph(n):
    return {u: set(range(n)) - {u} for u in range(n)}


def _cycle_graph(n):
    return {u: {(u - 1) % n, (u + 1) % n} for u in range(n)}


def _star_graph(k):
    g = {0: set(range(1, k + 1))}
    for i in range(1, k + 1):
        g[i] = {0}
    return g


def test_adversarial_graphs():
    cases = [
        ("empty", {}, 0, True),
        ("isolated_r0", {0: set()}, 0, False),
        ("isolated_r1", {0: set()}, 1, True),
        ("K2_r1", {0: {1}, 1: {0}}, 1, False),
        ("K3_r2", _complete_graph(3), 2, False),
        ("K3_r3", _complete_graph(3), 3, True),
        ("K4_r3", _complete_graph(4), 3, False),
        ("K4_r4", _complete_graph(4), 4, True),
        ("C4_r2", _cycle_graph(4), 2, True),
        ("C5_r2", _cycle_graph(5), 2, False),
        ("C5_r3", _cycle_graph(5), 3, True),
        ("star_K1_5_r2", _star_graph(5), 2, True),
        ("star_K1_5_r1", _star_graph(5), 1, False),
        ("K3_3_r2", {0: {3,4,5}, 1: {3,4,5}, 2: {3,4,5}, 3: {0,1,2}, 4: {0,1,2}, 5: {0,1,2}}, 2, True),
        ("self_loop", {0: {0}}, 4, False),
        # Classic greedy-ordering trap (crown/prism 6 vertices, 3-colorable vs 2-colorable)
        ("crown6_r2", {0: {4,5}, 1: {3,5}, 2: {3,4}, 3: {1,2}, 4: {0,2}, 5: {0,1}}, 2, True),
    ]
    for name, graph, budget, expected_sat in cases:
        v_res = vra.color_interference_graph(graph, budget)
        sat_res = coloring_sat_oracle(graph, budget)
        assert (v_res["status"] == vra.STATUS_PROVEN_FEASIBLE) == expected_sat, f"Failed {name}"
        assert (sat_res is not None) == expected_sat, f"SAT oracle mismatch {name}"
        if expected_sat:
            assert is_valid_coloring(graph, v_res["coloring"], budget)
        # Check no self-loop case in learn_ra (learn_ra assumes simple graphs)
        if not any(u in nbrs for u, nbrs in graph.items()):
            l_res = learn_ra.allocate_registers(graph, budget)
            assert (l_res is not None) == expected_sat, f"Learning mismatch {name}"
            if expected_sat:
                assert is_valid_coloring(graph, l_res, budget)


def test_exhaustive_all_graphs_n0_to_n5():
    """Enumerate all 1,100 labeled simple graphs on 0..5 vertices across budgets 0..n."""
    graphs_checked = 0
    budget_checks = 0
    for n in range(0, 6):
        all_pairs = list(combinations(range(n), 2))
        for mask in range(1 << len(all_pairs)):
            g = {u: set() for u in range(n)}
            for idx, (u, v) in enumerate(all_pairs):
                if (mask >> idx) & 1:
                    g[u].add(v)
                    g[v].add(u)
            graphs_checked += 1
            for r in range(n + 1):
                v_res = vra.color_interference_graph(g, r)
                l_res = learn_ra.allocate_registers(g, r)
                bf_res = coloring_bruteforce_oracle(g, r)
                sat_res = coloring_sat_oracle(g, r)
                v_sat = v_res["status"] == vra.STATUS_PROVEN_FEASIBLE
                assert v_sat == (l_res is not None) == (bf_res is not None) == (sat_res is not None)
                if v_sat:
                    assert is_valid_coloring(g, v_res["coloring"], r)
                    assert is_valid_coloring(g, l_res, r)
                budget_checks += 1
    assert graphs_checked == 1100
    assert budget_checks == 6505


def test_coloring_timeout_not_reported_as_infeasible():
    # A 0.0s timeout on a non-trivial graph returns TIMEOUT (success=None), never UNSAT.
    g = _complete_graph(8)
    res = vra.color_interference_graph(g, 7, timeout_seconds=-1.0)
    assert res["status"] == vra.STATUS_TIMEOUT
    assert res["coloring"] is None

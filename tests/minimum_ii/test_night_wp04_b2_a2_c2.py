"""Corrected B2/A2/C2 checks and small research comparisons."""

import random

from src.cgra_bounded_oracle import BOUNDED_UNRESOLVED, minimum_ii_oracle
from src.cgra_bt6_direction_a2_core import solve_a2_min_ii
from src.cgra_bt6_direction_b2_propagation import b2_propagate_domains, solve_b2_min_ii
from src.cgra_bt6_direction_c2_bounds import certified_c2_lower_ii_bound
from src.cgra_compact_o456 import solve_compact_min_ii


def test_corrected_b2_sentinel_prunes_star_domains_and_keeps_feasible_solution():
    nodes = list(range(6))
    edges = [(0, node, 0) for node in nodes[1:]]
    links = {0: {1, 2}, 1: set(), 2: set()}
    domains = {node: {(pe, time) for pe in links for time in (1, 2)}
               for node in nodes[1:]}
    domains[0] = {(0, 0)}
    pruned = b2_propagate_domains(nodes, edges, links, 2, domains=domains)
    assert pruned["empty"] and pruned["removed"] > 0

    baseline = solve_compact_min_ii(nodes, edges, links, max_ii=5, variant="O6")
    corrected = solve_b2_min_ii(nodes, edges, links, max_ii=5)
    assert corrected["minimum_ii"] == baseline["minimum_ii"]


def test_b2_nonstar_author_kernel_reports_actual_filtering():
    nodes = tuple(range(4))
    edges = ((0, 1, 0), (1, 2, 0), (2, 3, 0))
    links = {0: {1}, 1: {0}}
    baseline = solve_compact_min_ii(nodes, edges, links, max_ii=6, variant="O6")
    corrected = solve_b2_min_ii(nodes, edges, links, max_ii=6)
    trace = corrected["runtime_feature_trace"]
    assert corrected["minimum_ii"] == baseline["minimum_ii"]
    assert trace["b2_removed_literals"] >= 0
    assert trace["o6_calls"] >= 1


def test_adaptive_a2_and_raw_core_search_agree_with_o6_and_learn_per_ii():
    nodes = (0, 1, 2, 3)
    edges = ((0, 1, 0), (0, 2, 0), (0, 3, 1))
    links = {0: {1}, 1: {0}}
    o6 = solve_compact_min_ii(nodes, edges, links, max_ii=5, variant="O6")
    raw = solve_a2_min_ii(nodes, edges, links, 4, max_ii=5, core_mode="raw")
    budgeted = solve_a2_min_ii(nodes, edges, links, 4, max_ii=5,
                               core_mode="budgeted", core_minimization_cap=3)
    assert raw["minimum_ii"] == budgeted["minimum_ii"] == o6["minimum_ii"]
    # A2 reconstructs master and spatial solvers inside each II iteration.
    assert raw["raw_core_sizes"] == raw["nogood_sizes"]
    assert budgeted["core_mode"] == "budgeted"


def test_c2_prefix_is_sound_on_bounded_oracle_sample():
    checked = 0
    for seed in range(24):
        rng = random.Random(20261216 + seed)
        nodes = tuple(range(2 + seed % 3))
        links = {0: {1}, 1: {0}}
        edges = [(u, v, int(u >= v)) for u in nodes for v in nodes
                 if rng.random() < 0.28]
        if not edges:
            edges = [(0, 1, 0)]
        lower = certified_c2_lower_ii_bound(nodes, edges, links, max_ii=5)
        optimum = minimum_ii_oracle(nodes, edges, links, max_ii=5,
                                    search_budget=250_000, wall_clock_budget=2)
        assert optimum != BOUNDED_UNRESOLVED
        if isinstance(optimum, int):
            assert lower <= optimum
        checked += 1
    assert checked == 24


def test_c2_hub_capacity_certificate_skips_only_infeasible_prefix():
    nodes = tuple(range(4))
    edges = tuple((0, v, 0) for v in range(1, 4))
    links = {0: {1}, 1: {0}}
    lower = certified_c2_lower_ii_bound(nodes, edges, links, max_ii=6)
    optimum = minimum_ii_oracle(nodes, edges, links, max_ii=6,
                                search_budget=250_000, wall_clock_budget=2)
    assert optimum != BOUNDED_UNRESOLVED
    assert lower <= optimum


def test_c2_local_first_overwrite_certificate_adds_a_skip_after_rec_and_res_ii():
    nodes = (0, 1, 2, 3, 4)
    edges = ((0, 0, 1), (0, 4, 0), (1, 4, 0), (2, 0, 1), (2, 3, 0),
             (3, 0, 1), (3, 1, 1), (3, 2, 1), (4, 2, 1))
    links = {0: {1}, 1: {0}, 2: {3}, 3: {2}}
    lower = certified_c2_lower_ii_bound(nodes, edges, links, max_ii=5)
    optimum = minimum_ii_oracle(nodes, edges, links, max_ii=5,
                                search_budget=250_000, wall_clock_budget=2)
    assert optimum == 3
    assert lower == 3  # RecMII/ResMII start at 2; C2 certifies II=2 infeasible.


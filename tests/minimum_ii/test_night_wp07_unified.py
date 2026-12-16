"""Adversarial and bounded-oracle checks for the NIGHT-WP07 composition."""

from itertools import product

from src.cgra_bounded_oracle import fixed_ii_witness, minimum_ii_oracle
from src.cgra_night_unified import solve_night_unified_min_ii
from src.cgra_b3p_phase_lifted import solve_b3p_fixed_ii
from src.fixed_ii_reference import validate_mapping


def test_fixed_ii_adversarial_graphs_return_only_valid_witnesses():
    cases = [
        ((5, 19), ((5, 19, 0), (19, 5, 1)), {2: {7}, 7: {2}, 11: set()}),
        ((3, 8, 21), ((3, 8, 0), (8, 21, 0), (21, 3, 1)), {0: {1}, 1: {0}}),
        ((0, 1, 2, 3), ((0, 2, 0), (1, 2, 0), (1, 3, 0)), {0: {1}, 1: set(), 2: {3}, 3: set()}),
        ((40,), ((40, 40, 2),), {9: set()}),
        ((1, 2), (), {4: set()}),
    ]
    for nodes, edges, links in cases:
        for ii in (1, 2, 3):
            oracle = fixed_ii_witness(nodes, edges, links, ii, search_budget=100_000)
            result = solve_b3p_fixed_ii(nodes, edges, links, ii=ii, fallback=False,
                budget_seconds=1, search_budget=100_000)
            if result.get("mapping") is not None:
                assert oracle is not None
                assert validate_mapping(nodes, edges, links, ii, result["mapping"])[0]


def test_minimum_ii_matches_bounded_a0_a1_oracle_with_disconnected_nodes():
    checked = 0
    for nodes, recurrence, model, registers in product(((11,), (3, 9)),
            (False, True), ("A0", "A1"), (0, 1, 2)):
        edges = ((nodes[0], nodes[0], 1),) if recurrence else ()
        links = {2: set(), 7: set()}
        reg_count = registers if model == "A1" else None
        expected = minimum_ii_oracle(nodes, edges, links, model=model,
            registers=reg_count, max_ii=3, search_budget=100_000)
        actual = solve_night_unified_min_ii(nodes, edges, links, reg_count,
            max_ii=3, wall_timeout=4, per_ii_budget_seconds=.1)
        if expected is not None:
            assert actual["minimum_ii"] == expected
            assert actual["status"] == "PROVEN_FEASIBLE"
            assert validate_mapping(nodes, edges, links, expected, actual["mapping"])[0]
        checked += 1
    assert checked >= 24


def test_temporal_inconsistency_is_never_claimed_feasible():
    result = solve_night_unified_min_ii((17,), ((17, 17, 2),), {4: set()},
        max_ii=3, wall_timeout=3)
    assert result["status"] != "PROVEN_FEASIBLE"


def test_register_coloring_failure_is_not_promoted_to_a_witness():
    nodes, edges, links = (0, 1, 2), ((0, 0, 1), (1, 1, 1)), {0: {1}, 1: {0}}
    assert minimum_ii_oracle(nodes, edges, links, model="A0", max_ii=5) == 2
    assert minimum_ii_oracle(nodes, edges, links, model="A1", registers=0, max_ii=5) is None
    result = solve_night_unified_min_ii(nodes, edges, links, 0, max_ii=5, wall_timeout=5)
    assert result["status"] != "PROVEN_FEASIBLE"


def test_deadline_interruption_remains_unknown_at_unresolved_ii():
    result = solve_night_unified_min_ii((4,), (), {0: set()},
        max_ii=1, wall_timeout=1e-9, per_ii_budget_seconds=1e-9)
    assert result["status"] == "UNKNOWN"
    assert result["unresolved_ii"] >= 1

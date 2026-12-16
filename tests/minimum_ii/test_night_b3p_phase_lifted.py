from itertools import product

import pytest

from src.cgra_b3p_phase_lifted import solve_b3p_fixed_ii, solve_b3p_min_ii
from src.cgra_bounded_oracle import fixed_ii_witness, minimum_ii_oracle
from src.fixed_ii_reference import validate_mapping
from src.register_allocator_verified import STATUS_PROVEN_FEASIBLE


LINKS = {0: {1}, 1: {0}, 2: set()}


def test_fixed_ii_matches_phase_lift_oracle_on_120_tiny_cases():
    checked = 0
    topologies = ({0: {1}, 1: {0}}, {0: set(), 1: set()},
                  {0: {1}, 1: set()}, {0: set(), 1: {0}}, {0: {1}, 1: {0}},
                  {0: set(), 1: {0}}, {0: {1}, 1: set()}, {0: set(), 1: set()},
                  {0: {1}, 1: {0}}, {0: {1}, 1: {0}})
    for ii, edge, topology in product(
        (1, 2, 3), ((0, 1, 0), (1, 0, 1), (0, 0, 1), (0, 1, 2)), topologies
    ):
        nodes = (0, 1)
        oracle = fixed_ii_witness(nodes, (edge,), topology, ii, search_budget=100_000)
        result = solve_b3p_fixed_ii(nodes, (edge,), topology, ii=ii, fallback=False,
                                    budget_seconds=1, search_budget=100_000)
        if result["status"] == STATUS_PROVEN_FEASIBLE:
            assert oracle is not None
            assert validate_mapping(nodes, (edge,), topology, ii, result["mapping"])[0]
        elif oracle is not None:
            assert result["status"] == "UNKNOWN"
        checked += 1
    assert checked == 120


def test_minimum_ii_crosschecks_at_least_50_a0_a1_oracle_cases():
    checked = 0
    for nodes, recurrence, topology, model, registers in product(
        ((0,), (3, 8)), (False, True),
        ({0: set(), 3: set(), 8: set()}, {0: {1}, 1: {0}, 3: set(), 8: set()}),
        ("A0", "A1"), (0, 1, 2, 3),
    ):
        edges = ((nodes[0], nodes[0], 1),) if recurrence else ()
        reg_arg = None if model == "A0" else registers
        expected = minimum_ii_oracle(nodes, edges, topology, model=model,
                                     registers=reg_arg, max_ii=3, search_budget=100_000)
        actual = solve_b3p_min_ii(nodes, edges, topology, reg_arg, max_ii=3,
                                  budget_seconds=3, search_budget=100_000)
        if expected is None:
            assert actual["status"] != STATUS_PROVEN_FEASIBLE
        else:
            assert actual["minimum_ii"] == expected
            assert actual["status"] == STATUS_PROVEN_FEASIBLE
        checked += 1
    assert checked >= 50


def test_temporal_inconsistency_and_isolated_pe_are_not_false_unsat():
    # Constructive failure is unknown; same-II O6 may certify the impossible cycle.
    impossible = solve_b3p_fixed_ii((0,), ((0, 0, 2),), {0: set()}, ii=2,
                                    budget_seconds=2, search_budget=10_000)
    assert impossible["status"] != STATUS_PROVEN_FEASIBLE
    isolated = solve_b3p_min_ii((17,), (), {5: set()}, max_ii=1, budget_seconds=2)
    assert isolated["status"] == STATUS_PROVEN_FEASIBLE
    assert isolated["mapping"][17][0] == 5


def test_deadline_returns_unknown_without_claiming_fixed_ii_infeasible():
    result = solve_b3p_fixed_ii(tuple(range(20)), (), {0: set()}, ii=1,
                                budget_seconds=1e-9, search_budget=1, fallback=False)
    assert result["status"] == "UNKNOWN"
    assert result["unresolved_ii"] == 1


def test_temporal_closure_can_be_disabled_for_ablation():
    nodes, edges, links = (0, 1), ((0, 1, 0),), {0: {1}, 1: {0}}
    for closure in (True, False):
        result = solve_b3p_fixed_ii(nodes, edges, links, ii=2, fallback=False,
                                    closure=closure, budget_seconds=1, search_budget=10_000)
        assert result["status"] == STATUS_PROVEN_FEASIBLE
        assert validate_mapping(nodes, edges, links, 2, result["mapping"])[0]

"""Differential and fallback checks for Direction A2."""

import json
import random

import pytest

from docs.overnight.independent_review.remediation.strict_ra_validator import (
    ProblemSpec, validate_abstract_placement,
)
from docs.overnight.supervisor.stage6_validator import check_allocation
from src.cgra_a1_official_runner import _allocation_witness
from src.cgra_bounded_oracle import BOUNDED_UNRESOLVED, minimum_ii_oracle
from src.cgra_bt6_direction_a2_core import solve_a2_min_ii


def _graphs():
    yield (0,), ((0, 0, 1),), {0: set()}
    yield (0, 1, 2), ((0, 1, 0), (1, 2, 0), (2, 0, 1)), {0: set(), 1: {0}}
    yield (0, 1, 2, 3), ((0, 1, 0), (0, 2, 0), (0, 3, 1)), {0: {1}, 1: {0}}
    rng = random.Random(20261216)
    for _ in range(40):
        count = rng.randint(1, 4)
        nodes = tuple(range(count))
        links = {0: {1}, 1: {0}}
        edges = [(u, v, 0) for u in nodes for v in nodes
                 if u < v and rng.random() < .3]
        edges += [(u, v, rng.randint(1, 2)) for u in nodes for v in nodes
                  if rng.random() < .06]
        yield nodes, tuple(edges), links


CASES = tuple(_graphs())


@pytest.mark.parametrize("index,graph", tuple(enumerate(CASES)))
@pytest.mark.parametrize("model", ("A0", "A1"))
def test_matches_bounded_oracle_and_validates_a1_witness(index, graph, model):
    nodes, edges, links = graph
    registers = index % 3 if model == "A1" else None
    expected = minimum_ii_oracle(
        nodes, edges, links, model=model, registers=registers,
        max_ii=4, search_budget=20_000_000,
    )
    assert expected != BOUNDED_UNRESOLVED
    raw_result = solve_a2_min_ii(
        nodes, edges, links, registers, max_ii=4, core_mode="raw",
    )
    result = solve_a2_min_ii(
        nodes, edges, links, registers, max_ii=4,
        core_mode="budgeted", core_minimization_cap=3,
    )
    assert raw_result["minimum_ii"] == expected
    assert result["minimum_ii"] == expected
    if expected is not None and registers is not None:
        ii = result["minimum_ii"]
        problem = ProblemSpec(
            list(nodes), dict.fromkeys(nodes, "add"), [], list(edges), set(), set(),
            [], [], {}, links,
        )
        witness = {
            "ii": ii, "register_count": registers, "horizon": result["horizon"],
            "placements": [{"node": node, "pe": pe, "time": time, "cycle": time % ii}
                           for node, (pe, time) in result["mapping"].items()],
            "folded_mapping": {str(node): list(slot)
                               for node, slot in result["folded_mapping"].items()},
            "allocation": _allocation_witness(result["register_allocation"]),
        }
        witness = json.loads(json.dumps(witness))
        checked_ii, placements = validate_abstract_placement(problem, witness, max_ii=4)
        assert checked_ii == ii
        check_allocation(problem, witness, placements, ii, registers)


def test_raw_budgeted_and_mus_core_policies_are_selectable():
    nodes = tuple(range(12))
    links = {pe: {q for q in range(16) if q != pe and
                  ((q // 4 == pe // 4 and abs(q % 4 - pe % 4) in (1, 3)) or
                   (q % 4 == pe % 4 and abs(q // 4 - pe // 4) in (1, 3)))}
             for pe in range(16)}
    graph = (nodes, tuple((0, leaf, 0) for leaf in nodes[1:]), links)
    raw = solve_a2_min_ii(*graph, 4, max_ii=3, core_mode="raw")
    budgeted = solve_a2_min_ii(
        *graph, 4, max_ii=3, core_mode="budgeted", core_minimization_cap=2,
    )
    assert raw["minimum_ii"] == budgeted["minimum_ii"] == 3
    assert raw["core_mode"] == "raw" and budgeted["core_mode"] == "budgeted"
    assert budgeted["core_minimization_cap"] == 2
    assert raw["raw_core_sizes"] and budgeted["raw_core_sizes"]
    assert raw["nogood_sizes"] == raw["raw_core_sizes"]
    assert budgeted["nogood_sizes"] != budgeted["raw_core_sizes"]


def test_decomposition_budget_falls_back_to_o6_at_same_ii():
    graph = ((0, 1, 2), ((0, 1, 0),), {0: {1}, 1: {0}})
    result = solve_a2_min_ii(
        *graph, min_ii=2, max_ii=2, decomposition_timeout=0,
        wall_timeout=5,
    )
    assert result["minimum_ii"] == 2
    assert result["o6_fallback_calls"] == 1
    assert result["fallback_ii"] == 2
    assert result["o6_fallback_status"] == "PROVEN_FEASIBLE"


def test_iteration_budget_uses_exact_same_ii_fallback():
    graph = ((0, 1), (), {0: set(), 1: set()})
    result = solve_a2_min_ii(
        *graph, min_ii=2, max_ii=2, max_decomposition_iterations=0,
        wall_timeout=5,
    )
    assert result["minimum_ii"] == 2
    assert result["fallback_ii"] == 2


def test_fallback_proves_same_ii_infeasible_without_unknown():
    graph = ((0, 1, 2), ((0, 1, 0), (0, 2, 0)), {0: set(), 1: set()})
    result = solve_a2_min_ii(
        *graph, min_ii=2, max_ii=2, max_decomposition_iterations=0,
        wall_timeout=5,
    )
    assert result["status"] == "SEARCH_LIMIT_REACHED"
    assert result["minimum_ii"] is None
    assert "unresolved_ii" not in result
    assert result["fallback_ii"] == 2


def test_certified_fanout_capacity_prunes_fixed_ii():
    result = solve_a2_min_ii((0, 1, 2), ((0, 1, 0), (0, 2, 0)),
                             {0: set(), 1: set()}, min_ii=1, max_ii=3)
    assert result["minimum_ii"] == 3
    assert result["fanout_capacity_prunes"] == 1

"""Differential and certificate checks for temporal Benders decomposition."""

import json
import random
from time import perf_counter

import pytest
from pysat.solvers import Solver

from docs.overnight.supervisor.stage6_validator import check_allocation
from docs.overnight.independent_review.remediation.strict_ra_validator import ProblemSpec, validate_abstract_placement
from src.cgra_a1_official_runner import _allocation_witness
from src.cgra_bounded_oracle import BOUNDED_UNRESOLVED, minimum_ii_oracle
from src.cgra_bt_direction_a_benders import _minimal_core, solve_benders_min_ii


def validate_witness(nodes, edges, links, registers, result, max_ii):
    problem = ProblemSpec(list(nodes), {}, [], list(edges), set(), set(), [], [], {}, links)
    ii = result["minimum_ii"]
    witness = {
        "ii": ii,
        "placements": [{"node": node, "pe": pe, "time": time, "cycle": time % ii}
                       for node, (pe, time) in result["mapping"].items()],
        "horizon": result["horizon"],
        "folded_mapping": result["folded_mapping"],
        "allocation": _allocation_witness(result["register_allocation"]),
        "register_count": registers,
    }
    witness = json.loads(json.dumps(witness))
    _, placements = validate_abstract_placement(problem, witness, max_ii=max_ii)
    if registers is not None:
        check_allocation(problem, witness, placements, ii, registers)


def cases():
    yield (0,), ((0, 0, 1),), {0: set()}
    yield (0, 1, 2), ((0, 1, 0), (1, 2, 0), (2, 0, 1)), {0: set(), 1: {0}}
    yield (0, 1, 2), ((0, 1, 0), (1, 2, 0), (0, 2, 0)), {0: set()}
    yield (0, 1, 2, 3), ((0, 1, 0), (2, 3, 0)), {0: set()}
    yield tuple(range(6)), tuple((0, v, 0) for v in range(1, 5)), {0: {1}, 1: set()}
    rng = random.Random(20261216)
    for _ in range(32):
        nodes = tuple(range(rng.randint(1, 5)))
        pes = range(rng.randint(1, 3))
        links = {u: {v for v in pes if u != v and rng.random() < .6} for u in pes}
        edges = [(u, v, 0) for u in nodes for v in nodes if u < v and rng.random() < .4]
        edges += [(u, v, rng.randint(1, 2)) for u in nodes for v in nodes if rng.random() < .12]
        yield nodes, tuple(edges), links


@pytest.mark.parametrize("index,graph", list(enumerate(cases())))
@pytest.mark.parametrize("model", ["A0", "A1"])
def test_bounded_oracle_and_independent_witness(index, graph, model):
    registers = index % 3 if model == "A1" else None
    expected = minimum_ii_oracle(*graph, model=model, registers=registers, max_ii=4, search_budget=20_000_000)
    assert expected != BOUNDED_UNRESOLVED
    result = solve_benders_min_ii(*graph, registers, max_ii=4)
    assert result["minimum_ii"] == expected
    if expected is None:
        assert result["status"] == "SEARCH_LIMIT_REACHED"
    else:
        assert result["status"] == "PROVEN_FEASIBLE"
        validate_witness(*graph, registers, result, 4)


def test_core_is_inclusion_minimal():
    with Solver(name="g3", bootstrap_with=[[-1, -2], [3, 4]]) as spatial:
        assumptions = [1, 2, 3, 4]
        assert not spatial.solve(assumptions=assumptions)
        core = _minimal_core(spatial, perf_counter() + 3)
        assert set(core) == {1, 2}
        assert not spatial.solve(assumptions=core)
        assert all(spatial.solve(assumptions=[other for other in core if other != lit])
                   for lit in core)


def test_spatial_nogood_is_smaller_than_full_temporal_vector():
    graph = ((0, 1, 2, 3), ((0, 1, 0),), {0: set(), 1: set()})
    result = solve_benders_min_ii(*graph, min_ii=2, max_ii=2)
    assert result["minimum_ii"] == 2
    assert any(0 < size < len(graph[0]) for size in result["nogood_sizes"])


def test_ra_cuts_can_prove_a_bounded_failure():
    graph = ((0, 1, 2), ((0, 1, 0), (1, 2, 0), (0, 2, 0)), {0: set()})
    result = solve_benders_min_ii(*graph, 0, max_ii=3)
    assert result["status"] == "SEARCH_LIMIT_REACHED"
    assert result["ra_cuts"] > 0


def test_wall_timeout_keeps_lower_ii_unresolved():
    result = solve_benders_min_ii((0, 1), (), {0: set()}, wall_timeout=0)
    assert (result["status"], result["minimum_ii"], result["reason"]) == (
        "UNKNOWN", None, "WALL_TIMEOUT",
    )


def test_ra_timeout_keeps_lower_ii_unresolved():
    graph = ((0, 1, 2), ((0, 1, 0), (1, 2, 0), (0, 2, 0)), {0: set()})
    result = solve_benders_min_ii(*graph, 1, max_ii=4, ra_timeout=0)
    assert (result["status"], result["minimum_ii"], result["unresolved_ii"],
            result["reason"], result["ra_cuts"]) == ("UNKNOWN", None, 3, "RA_TIMEOUT", 0)

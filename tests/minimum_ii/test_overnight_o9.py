"""Tier-0 checks for progressive preservation and minimum-II proof status."""

from itertools import product

import pytest
from pysat.solvers import Solver

from src import cgra_v3_research as v3
from src.cgra_compact_o456 import iter_compact_c3_clauses
from src.cgra_encoding_stage6 import _iter_c1_stream, _iter_c2_stream
from src.cgra_progressive_cegar_o9 import PROMOTIONS, solve_progressive_min_ii
from src.fixed_ii_reference import validate_mapping

NODES = tuple("abcdef")
EDGES = tuple((u, v, 0) for u, v in ("ab", "af", "cd", "ce", "cf", "df"))
LINKS = {0: {1}, 1: {0, 2}, 2: {1}}


@pytest.mark.parametrize("promotion", PROMOTIONS)
def test_promoted_projection(promotion):
    ii = 3
    edges = (("u", "v", 1), ("u", "v", 0), ("w", "w", 1))
    links = {0: {1}, 1: set(), 2: set()}
    positions = {
        "u": [(0, 2)],
        "v": [(0, t) for t in range(-1, 6)] + [(1, t) for t in range(-1, 6)],
        "w": [(0, 0), (0, 3), (2, 0)],
        "z": [(0, 1), (0, 4), (2, 1)],
    }
    # Parallel edges at different distances cannot both satisfy this window.
    # Also check each separately so valid placements exercise the eager clauses.
    info = {}
    placements = {}
    for node, candidates in positions.items():
        placements[node] = []
        for pe, time in candidates:
            lit = 100 + 7 * len(info)
            placements[node].append(lit)
            info[lit] = node, pe, time % ii, -(time // ii) - 1

    for graph in (edges, edges[::2], edges[1:]):
        stats = {}
        deferred = {}
        with Solver(name="g3") as solver:
            solver.append_formula(_iter_c1_stream(placements, max(info) + 1, "hybrid", 6, stats))
            solver.append_formula(_iter_c2_stream(placements, info, stats["next_var"], "hybrid", 6, stats))
            solver.append_formula(iter_compact_c3_clauses(
                placements, info, graph, links, ii, stats["next_var"], deferred=deferred,
            ))
            if graph == edges[1:]:
                overwritten = [placements["u"][0], placements["v"][-1],
                               placements["w"][0], placements["z"][-1]]
                assert solver.solve(assumptions=overwritten)
            for _, v, distance in graph[:2]:
                if v == "v":
                    solver.append_formula(deferred["promote"](
                        v, distance, placements["u"][0], promotion == "threshold",
                    ))
            for chosen in product(*placements.values()):
                mapping = {
                    node: (pe, cycle - (iteration + 1) * ii)
                    for node, pe, cycle, iteration in (info[lit] for lit in chosen)
                }
                valid, _ = validate_mapping(placements, graph, links, ii, mapping)
                assert solver.solve(assumptions=list(chosen)) is valid


@pytest.mark.parametrize("promotion", PROMOTIONS)
@pytest.mark.parametrize("registers", [None, 0, 4])
@pytest.mark.parametrize("max_ii", [1, 4])
def test_minimum_ii_matches_eager(promotion, registers, max_ii):
    args = NODES, EDGES, LINKS, registers
    eager = v3.solve_v3_adaptive_min_ii(*args, max_ii=max_ii, policy_override="always_eager")
    result = solve_progressive_min_ii(*args, max_ii=max_ii, promotion=promotion)
    assert (result["status"], result["minimum_ii"]) == (eager["status"], eager["minimum_ii"])
    if result["minimum_ii"] is not None:
        assert validate_mapping(NODES, EDGES, LINKS, result["minimum_ii"], result["mapping"])[0]


@pytest.mark.parametrize("promotion", PROMOTIONS)
def test_repeated_violation_promotes(promotion):
    result = solve_progressive_min_ii(NODES, EDGES, LINKS, min_ii=3, max_ii=3, promotion=promotion)
    trace = result["runtime_feature_trace"]
    assert result["status"] == v3.STATUS_PROVEN_FEASIBLE
    assert trace["cegar_cuts"] > 0
    assert trace["progressive"][3]["promotions"] > 0
    assert trace["progressive"][3]["promotion_clauses"] > 0


def test_refinement_budget_leaves_ii_unresolved():
    result = solve_progressive_min_ii(NODES, EDGES, LINKS, min_ii=3, max_ii=4, max_refinements=0)
    assert result["status"] == v3.STATUS_TIMEOUT
    assert result["unresolved_ii"] == result["certified_lb"] == 3
    assert result["minimum_ii"] is None
    assert list(result["runtime_feature_trace"]["progressive"]) == [3]


@pytest.mark.parametrize("stage,status", [("SAT", v3.STATUS_UNKNOWN), ("RA", v3.STATUS_TIMEOUT)])
def test_incomplete_solver_does_not_advance_ii(monkeypatch, stage, status):
    if stage == "SAT":
        monkeypatch.setattr(v3.Solver, "solve", lambda self: None)
    else:
        monkeypatch.setattr(v3, "register_allocation", lambda *args, **kwargs: {"status": status})
    result = solve_progressive_min_ii(("u",), (), {0: set()}, 4, max_ii=2)
    assert result["status"] == status
    assert result["unresolved_ii"] == result["certified_lb"] == 1
    assert result["minimum_ii"] is None


@pytest.mark.parametrize("promotion", PROMOTIONS)
def test_promoted_groups_can_prove_bounded_unsat(promotion):
    edges = (
        ("a", "c", 0), ("a", "f", 0), ("b", "e", 0), ("b", "f", 0),
        ("c", "f", 0), ("e", "f", 0), ("c", "a", 1), ("e", "a", 1), ("f", "e", 1),
    )
    result = solve_progressive_min_ii(
        NODES, edges, LINKS, min_ii=2, max_ii=2, promotion=promotion, promote_after=1,
    )
    eager = v3.solve_v3_adaptive_min_ii(
        NODES, edges, LINKS, min_ii=2, max_ii=2, policy_override="always_eager",
    )
    assert result["status"] == eager["status"] == v3.SEARCH_LIMIT_REACHED
    assert result["minimum_ii"] is None
    assert result["certified_lb"] == 3
    assert result["runtime_feature_trace"]["progressive"][2]["promotions"] > 0

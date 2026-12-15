"""Exhaustive primary-X projection oracle for modulo-phase preservation."""

from itertools import product

import pytest
from pysat.solvers import Solver

from src.cgra_encoding_stage6 import _iter_c1_stream, _iter_c2_stream, iter_factorized_c3_clauses
from src.cgra_phase_o14 import VARIANTS, iter_o14_clauses, solve_o14_min_ii
from src.cgra_v3_research import solve_v3_adaptive_min_ii
from src.fixed_ii_reference import validate_mapping


def projections(positions, edges, connections, ii, variant):
    placements = {node: [] for node in positions}
    info = {}
    for node, candidates in positions.items():
        for pe, time in candidates:
            lit = 101 + 37 * len(info)
            placements[node].append(lit)
            info[lit] = node, pe, time % ii, -(time // ii) - 1
    expected = set()
    for chosen in product(*placements.values()):
        mapping = {node: (info[x][1], info[x][2] - (info[x][3] + 1) * ii)
                   for node, x in zip(placements, chosen)}
        if validate_mapping(placements, edges, connections, ii, mapping)[0]:
            expected.add(tuple(sorted(chosen)))

    stats = {}
    start = max(info, default=0) + 1
    with Solver(name="g3") as solver:
        solver.append_formula(_iter_c1_stream(placements, start, "hybrid", 6, stats))
        solver.append_formula(_iter_c2_stream(placements, info, stats["next_var"], "hybrid", 6, stats))
        solver.append_formula(iter_o14_clauses(
            placements, info, edges, connections, ii, stats["next_var"], variant=variant,
        ))
        actual = set()
        while solver.solve():
            chosen = tuple(sorted(lit for lit in solver.get_model() if lit in info))
            assert len(chosen) == len(placements)
            assert chosen not in actual
            actual.add(chosen)
            solver.add_clause([-lit for lit in chosen])
    assert actual == expected
    return actual


@pytest.mark.parametrize("ii,delay", [(ii, d) for ii in range(1, 5) for d in range(1, ii + 1)])
@pytest.mark.parametrize("distance", [0, 1])
@pytest.mark.parametrize("variant", VARIANTS)
def test_all_delays_wraparound_and_intermediate_writers(ii, delay, distance, variant):
    links = {0: {1}, 1: set(), 2: set()}
    for start in range(ii):
        end = start + delay - distance * ii
        positions = {
            "u": [(0, start - ii), (0, start), (0, start + ii)],
            "v": [(1, end - ii), (1, end), (1, end + ii)],
            "w": [(2, 0)] + [(0, start + step + repeat * ii)
                              for step in range(1, ii) for repeat in (-1, 0, 1)],
        }
        projections(positions, [("u", "v", distance)], links, ii, variant)


@pytest.mark.parametrize("variant", VARIANTS)
@pytest.mark.parametrize("edges", [
    [("u", "u", 0)], [("u", "u", 1)],
    [("u", "v", 0), ("u", "v", 1)],
    [("u", "v", 1), ("u", "v", 1)], [("v", "u", 1)], [],
])
def test_sparse_domains_self_parallel_edges_and_multiple_offsets(variant, edges):
    positions = {"u": [(0, -7), (1, 0), (0, 5)], "v": [], "w": [(0, -3), (1, 6)]}
    for dest in ([], [(0, -3), (1, 5), (1, 9)]):
        positions["v"] = dest
        links = {0: {1}, 1: {0}, 2: set()}
        baseline = projections(positions, edges, links, 3, variant)
        assert isinstance(baseline, set)


@pytest.mark.parametrize("variant", VARIANTS)
@pytest.mark.parametrize("registers", [None, 0, 1, 4])
@pytest.mark.parametrize("max_ii", [2, 5])
def test_minimum_ii_matches_o0(variant, registers, max_ii):
    args = (("a", "b", "c"), (("a", "b", 0), ("b", "c", 0)),
            {0: {1}, 1: set()}, registers)
    expected = solve_v3_adaptive_min_ii(*args, max_ii=max_ii, policy_override="always_eager")
    actual = solve_o14_min_ii(*args, max_ii=max_ii, variant=variant)
    assert (actual["status"], actual["minimum_ii"]) == (expected["status"], expected["minimum_ii"])


def test_sparse_auxiliary_ids_start_above_primary_domain():
    placements = {"u": [7, 1009], "v": [31, 9001]}
    info = {7: ("u", 0, 0, 0), 1009: ("u", 1, 1, 0),
            31: ("v", 1, 1, 0), 9001: ("v", 0, 0, 0)}
    stats = {}
    clauses = list(iter_o14_clauses(placements, info, [("u", "v", 0)],
                                    {0: {1}, 1: set()}, 2, 10002,
                                    variant="O14-D", stats=stats))
    aux = {abs(lit) for clause in clauses for lit in clause if abs(lit) not in info}
    assert not aux.intersection(info)
    assert not aux or min(aux) >= 10002
    assert stats["next_var"] >= 10002

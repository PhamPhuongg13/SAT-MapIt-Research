"""Exhaustive Tier-0 primary-X projection checks for O6 shared guards."""

import pytest
from pysat.solvers import Solver

from src.cgra_compact_o456 import iter_compact_c3_clauses
from src.cgra_encoding_stage6 import _iter_c1_stream, _iter_c2_stream
from src.cgra_o6_plus import VARIANTS, iter_o6_plus_clauses
from src.cgra_v3_research import iter_factorized_c3_clauses


def formula(positions, edges, ii, variant):
    placements, info = {n: [] for n in positions}, {}
    for node, candidates in positions.items():
        for pe, time in candidates:
            q, cycle = divmod(time, ii)
            lit = 101 + 13 * len(info)
            placements[node].append(lit)
            info[lit] = node, pe, cycle, -q - 1
    cursor = max(info, default=0) + 17
    stats = {}
    if variant == "O0":
        clauses = list(_iter_c1_stream(placements, cursor, "hybrid", 6, stats))
        clauses += list(_iter_c2_stream(placements, info, stats["next_var"], "hybrid", 6, stats))
        clauses += list(iter_factorized_c3_clauses(
            placements, info, edges, {0: {1}, 1: {2}, 2: set()}, ii,
            stats["next_var"], stats=stats,
        ))
    elif variant == "O6":
        clauses = list(_iter_c1_stream(placements, cursor, "hybrid", 6, stats))
        clauses += list(_iter_c2_stream(placements, info, stats["next_var"], "hybrid", 6, stats))
        clauses += list(iter_compact_c3_clauses(
            placements, info, edges, {0: {1}, 1: {2}, 2: set()}, ii,
            stats["next_var"], variant="O6", stats=stats,
        ))
    else:
        clauses = list(iter_o6_plus_clauses(
            placements, info, edges, {0: {1}, 1: {2}, 2: set()}, ii,
            cursor, variant=variant, stats=stats,
        ))
    return clauses, info, placements, cursor


def projections(positions, edges, ii, variant):
    clauses, info, placements, _ = formula(positions, edges, ii, variant)
    found = set()
    with Solver(name="g3", bootstrap_with=clauses) as solver:
        while solver.solve():
            chosen = tuple(sorted(lit for lit in solver.get_model() if lit in info))
            assert all(len(set(chosen) & set(lits)) == 1 for lits in placements.values())
            assert chosen not in found
            found.add(chosen)
            solver.add_clause([-lit for lit in chosen])
    return found


@pytest.mark.parametrize("ii", [1, 2, 3, 4])
@pytest.mark.parametrize("edges", [
    [], [("u", "v", 0)], [("u", "v", 1)], [("u", "u", 1)],
    [("u", "v", 0), ("u", "v", 1)], [("v", "u", 0)],
])
def test_sparse_projection_matches_o0_and_o6(ii, edges):
    positions = {
        "u": [(0, -4), (1, -1), (0, 0), (1, 7)],
        "v": [(1, -3), (0, 0), (2, 1), (1, 6)],
        "w": [(0, 1), (2, 0), (0, 1 + ii)],
    }
    expected = projections(positions, edges, ii, "O0")
    assert projections(positions, edges, ii, "O6") == expected
    for variant in VARIANTS:
        assert projections(positions, edges, ii, variant) == expected


@pytest.mark.parametrize("writer_can_move", [True, False])
def test_wraparound_shared_occupancy_and_cardinality(writer_can_move):
    ii = 3
    positions = {
        "u": [(0, 2)], "v": [(1, 5)],
        "w": [(0, 3 * q) for q in range(7)],
        "z": [(0, 9), (3, 0)],
    }
    if writer_can_move:
        positions["w"].append((2, 0))
    edges = [("u", "v", 0)]
    expected = projections(positions, edges, ii, "O0")
    assert len(expected) == int(writer_can_move)
    for variant in VARIANTS:
        assert projections(positions, edges, ii, variant) == expected


@pytest.mark.parametrize("variant", VARIANTS)
def test_auxiliary_ids_are_unique_and_contiguous(variant):
    positions = {"u": [(0, -5), (0, 2)], "v": [(1, -1), (0, 4)],
                 "w": [(0, 0), (2, 3), (0, 6)]}
    clauses, info, _, start = formula(positions, [("u", "v", 0)], 3, variant)
    used_aux = {abs(lit) for clause in clauses for lit in clause} - info.keys()
    assert used_aux == set(range(start, max(used_aux, default=start - 1) + 1))
    assert all(len(clause) == len(set(clause)) for clause in clauses)


@pytest.mark.parametrize("variant", VARIANTS)
@pytest.mark.parametrize("positions", [{"u": []}, {"u": [(0, 0)], "v": [(0, 3)]}])
def test_empty_domain_and_periodic_collision_remain_unsat(variant, positions):
    assert projections(positions, [], 3, variant) == set()

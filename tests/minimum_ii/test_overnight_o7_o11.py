"""Compare complete primary-X projections for the C05 encodings."""

import pytest
from pysat.solvers import Solver

from src.cgra_compact_o456 import iter_compact_c3_clauses
from src.cgra_encoding_stage6 import _iter_c1_stream, _iter_c2_stream, iter_factorized_c3_clauses
from src.cgra_o7_o11 import VARIANTS, iter_o7_o11_clauses, solve_o7_o11_min_ii
from src.cgra_v3_research import solve_v3_adaptive_min_ii


def formula(positions, edges, ii, variant, *, exact=False):
    placements = {node: [] for node in positions}
    info = {}
    for node, candidates in positions.items():
        for pe, time in candidates:
            q, cycle = divmod(time, ii)
            lit = 101 + 13 * len(info)
            placements[node].append(lit)
            info[lit] = node, pe, cycle, -q - 1
    links = {0: {1}, 1: {2}, 2: set(), 3: set()}
    # Leave a reserved interval above X to catch resets to max(X) + 1.
    start = max(info, default=0) + 17
    stats = {}
    if variant in VARIANTS:
        clauses = list(iter_o7_o11_clauses(
            placements, info, edges, links, ii, start, variant=variant,
            stats=stats, exact_occupancy=exact,
        ))
    else:
        clauses = list(_iter_c1_stream(placements, start, "hybrid", 6, stats))
        clauses.extend(_iter_c2_stream(placements, info, stats["next_var"], "hybrid", 6, stats))
        c3 = iter_factorized_c3_clauses if variant == "O0" else iter_compact_c3_clauses
        clauses.extend(c3(placements, info, edges, links, ii, stats["next_var"], stats=stats))
    used = {abs(lit) for clause in clauses for lit in clause}
    assert used - info.keys() == set(range(start, stats["next_var"]))
    assert all(len(clause) == len(set(clause)) for clause in clauses if variant in VARIANTS)
    return clauses, info, placements


def projections(positions, edges, ii, variant, *, exact=False):
    clauses, info, placements = formula(positions, edges, ii, variant, exact=exact)
    found = set()
    with Solver(name="g3", bootstrap_with=clauses) as solver:
        while solver.solve():
            chosen = tuple(sorted(lit for lit in solver.get_model() if lit in info))
            assert all(len(set(chosen).intersection(ids)) == 1 for ids in placements.values())
            assert chosen not in found
            found.add(chosen)
            solver.add_clause([-lit for lit in chosen])
    return found


@pytest.mark.parametrize("ii", [1, 2, 3, 4])
@pytest.mark.parametrize("edges", [
    [], [("u", "v", 0)], [("u", "v", 1)], [("u", "u", 1)],
    [("u", "v", 0), ("u", "v", 1)], [("v", "u", 0)],
])
def test_sparse_primary_projection(ii, edges):
    positions = {
        "u": [(0, -4), (1, -1), (0, 0), (1, 7)],
        "v": [(1, -3), (0, 0), (2, 1), (1, 6)],
        "w": [(0, 1), (2, 0), (0, 1 + ii)],
    }
    expected = projections(positions, edges, ii, "O0")
    assert projections(positions, edges, ii, "O6") == expected
    for variant in VARIANTS:
        assert projections(positions, edges, ii, variant) == expected
    assert projections(positions, edges, ii, "O7+O6", exact=True) == expected


@pytest.mark.parametrize("writer_can_move", [True, False])
def test_wraparound_multi_writer_and_periodic_capacity(writer_can_move):
    ii = 3
    positions = {
        "u": [(0, 2)],
        "v": [(1, 5)],
        "w": [(0, 3 * q) for q in range(7)],
        "z": [(0, 9), (3, 0)],
    }
    if writer_can_move:
        positions["w"].append((2, 0))
    edges = [("u", "v", 0)]
    expected = projections(positions, edges, ii, "O0")
    assert len(expected) == int(writer_can_move)
    for variant in ("O6", *VARIANTS):
        assert projections(positions, edges, ii, variant) == expected
    assert projections(positions, edges, ii, "O7+O6", exact=True) == expected


def test_occupancy_reverse_clause_controls_positive_queries():
    positions = {"u": [(0, 0)], "v": [(0, 2), (1, 2)], "w": [(0, 1), (0, 4), (2, 1)]}
    args = positions, [("u", "v", 0)], 3, "O7+O6"
    one_way, _, ids = formula(*args)
    exact, _, _ = formula(*args, exact=True)
    reverse, = [clause for clause in exact if clause not in one_way]
    occ = -reverse[0]
    assert reverse[1:] == ids["w"][:2]
    for clauses, permits_phantom in ((one_way, True), (exact, False)):
        with Solver(name="g3", bootstrap_with=clauses) as solver:
            assert solver.solve(assumptions=[ids["v"][0], ids["w"][-1], occ]) == permits_phantom
            assert not solver.solve(assumptions=[ids["w"][0], -occ])


@pytest.mark.parametrize("positions", [{"u": []}, {"u": [(0, 0)], "v": [(0, 3)]}])
def test_empty_domain_and_periodic_collision_are_unsat(positions):
    for variant in ("O0", "O6", *VARIANTS):
        assert projections(positions, [], 3, variant) == set()


@pytest.mark.parametrize("variant", VARIANTS)
@pytest.mark.parametrize("cap", [2, 5])
def test_a1_minimum_ii(variant, cap):
    args = ("abcd", [("a", "b", 0), ("b", "c", 0), ("c", "d", 0), ("a", "d", 0)], {0: set()}, 4)
    baseline = solve_v3_adaptive_min_ii(*args, max_ii=cap, policy_override="always_eager")
    candidate = solve_o7_o11_min_ii(*args, max_ii=cap, variant=variant)
    assert (candidate["status"], candidate["minimum_ii"]) == (baseline["status"], baseline["minimum_ii"])

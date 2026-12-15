"""Tier-0 primary-placement projection checks for O15/O16."""

import pytest
from pysat.solvers import Solver

from src.cgra_compact_o456 import iter_compact_c3_clauses
from src.cgra_encoding_stage6 import _iter_c1_stream, _iter_c2_stream
from src.cgra_nextwrite_producer_o15_o16 import VARIANTS, iter_o15_o16_c3_clauses
from src.cgra_v3_research import iter_factorized_c3_clauses


def formula(positions, edges, ii, variant):
    placements = {node: [] for node in positions}
    info = {}
    for node, candidates in positions.items():
        for pe, time in candidates:
            q, cycle = divmod(time, ii)
            lit = 101 + 13 * len(info)
            placements[node].append(lit)
            info[lit] = node, pe, cycle, -q - 1
    links = {0: {1}, 1: {2}, 2: set(), 3: set()}
    start = max(info, default=0) + 17
    stats = {}
    clauses = list(_iter_c1_stream(placements, start, "hybrid", 6, stats))
    clauses.extend(_iter_c2_stream(placements, info, stats["next_var"], "hybrid", 6, stats))
    if variant == "O0":
        generator, kwargs = iter_factorized_c3_clauses, {}
    elif variant == "O6":
        generator, kwargs = iter_compact_c3_clauses, {"variant": "O6"}
    else:
        generator, kwargs = iter_o15_o16_c3_clauses, {"variant": variant}
    clauses.extend(generator(placements, info, edges, links, ii, stats["next_var"], stats=stats, **kwargs))
    assert {abs(l) for c in clauses for l in c} - info.keys() == set(range(start, stats["next_var"]))
    return clauses, info, placements


def projections(positions, edges, ii, variant):
    clauses, info, placements = formula(positions, edges, ii, variant)
    found = set()
    with Solver(name="g3", bootstrap_with=clauses) as solver:
        while solver.solve():
            chosen = tuple(sorted(lit for lit in solver.get_model() if lit in info))
            assert all(len(set(chosen).intersection(ids)) == 1 for ids in placements.values())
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
    for variant in VARIANTS:
        assert projections(positions, edges, ii, variant) == expected


def test_high_fanout_parallel_edges_same_pe_and_wraparound():
    ii = 4
    positions = {"p": [(0, 3)], "same": [(0, 5)], "a": [(1, 4)], "b": [(1, 5)], "c": [(1, 6)], "d": [(1, 7)],
                 "writer": [(2, 0), (3, 1)]}
    edges = [("p", "same", 0), ("p", "a", 0), ("p", "b", 0),
             ("p", "c", 0), ("p", "d", 0), ("p", "a", 0)]
    expected = projections(positions, edges, ii, "O0")
    for variant in VARIANTS:
        assert projections(positions, edges, ii, variant) == expected


def test_required_polarity_is_support_implies_required():
    positions = {"u": [(0, 0)], "v": [(1, 2), (1, 3)], "w": [(0, 1), (2, 1)]}
    clauses, info, _ = formula(positions, [("u", "v", 0)], 3, "O16")
    source, dest = info and [*info][:2]
    # A selected cross-PE support must activate a Required auxiliary. The
    # chosen Required must then imply the corresponding prefix no-write guard.
    support_clause = next(c for c in clauses if -source in c and -dest in c and len(c) == 3)
    required = next(l for l in support_clause if abs(l) > max(info))
    assert required > 0
    with Solver(name="g3", bootstrap_with=clauses) as solver:
        assert not solver.solve(assumptions=[source, dest, -required])


@pytest.mark.parametrize("variant", VARIANTS)
def test_matches_o6_projection(variant):
    positions = {"u": [(0, 2)], "v": [(1, 5)], "w": [(0, 3), (2, 0)], "z": [(0, 0), (1, 3)]}
    edges = [("u", "v", 0), ("u", "v", 0), ("u", "z", 1)]
    expected = projections(positions, edges, 3, "O0")
    assert projections(positions, edges, 3, "O6") == expected
    assert projections(positions, edges, 3, variant) == expected

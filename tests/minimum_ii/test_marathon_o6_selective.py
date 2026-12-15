"""Tier-0 projection and wraparound checks for selective O6 hybrids."""

from itertools import product

import pytest
from pysat.solvers import Solver

from src.cgra_compact_o456 import solve_compact_min_ii
from src.cgra_encoding_stage6 import _iter_c1_stream, _iter_c2_stream
from src.cgra_o6_selective import VARIANTS, iter_o6_selective_clauses, solve_o6_selective_min_ii
from src.fixed_ii_reference import validate_mapping


def _check_projection(ii, edges, links, positions, variant):
    placements, info = {}, {}
    for node, candidates in positions.items():
        placements[node] = []
        for pe, absolute_time in candidates:
            lit = 113 + 31 * len(info)
            placements[node].append(lit)
            info[lit] = node, pe, absolute_time % ii, -(absolute_time // ii) - 1
    expected = set()
    for chosen in product(*placements.values()):
        mapping = {node: (info[lit][1], info[lit][2] - (info[lit][3] + 1) * ii)
                   for node, lit in zip(placements, chosen)}
        if validate_mapping(placements, edges, links, ii, mapping)[0]:
            expected.add(tuple(sorted(chosen)))
    stats = {}
    with Solver(name="g3") as solver:
        solver.append_formula(_iter_c1_stream(placements, max(info) + 1, "hybrid", 6, stats))
        solver.append_formula(_iter_c2_stream(placements, info, stats["next_var"], "hybrid", 6, stats))
        solver.append_formula(iter_o6_selective_clauses(
            placements, info, edges, links, ii, stats["next_var"], variant=variant,
        ))
        actual = set()
        while solver.solve():
            chosen = tuple(sorted(lit for lit in solver.get_model() if lit in info))
            assert len(chosen) == len(placements)
            actual.add(chosen)
            solver.add_clause([-lit for lit in chosen])
    assert actual == expected


@pytest.mark.parametrize("variant", VARIANTS)
@pytest.mark.parametrize("ii", [1, 2, 4])
def test_projection_wraparound_sparse_and_multiple_offsets(variant, ii):
    # Includes an II=1 case, sparse placement domains, repeated offsets, and
    # intermediate writes crossing the modulo boundary.
    positions = {
        "u": [(0, -2 * ii), (0, 0), (0, 2 * ii), (1, ii - 1)],
        "v": [(1, -ii + 1), (1, 1), (0, ii + 1)],
        "w": [(0, 1), (0, ii + 1), (0, 2 * ii + 1)],
    }
    links = {0: {1}, 1: {0}, 2: set()}
    edges = [("u", "v", 0), ("u", "v", 1), ("w", "w", 0)]
    _check_projection(ii, edges, links, positions, variant)


@pytest.mark.parametrize("variant", VARIANTS)
@pytest.mark.parametrize("registers", [None, 0, 4])
def test_minimum_ii_matches_compact_o6(variant, registers):
    nodes = tuple("abcdef")
    edges = tuple((u, v, 0) for u, v in ("ab", "af", "cd", "ce", "cf", "df"))
    links = {0: {1}, 1: {0, 2}, 2: {1}}
    expected = solve_compact_min_ii(nodes, edges, links, registers, max_ii=5, variant="O6")
    actual = solve_o6_selective_min_ii(nodes, edges, links, registers, max_ii=5, variant=variant)
    assert (actual["status"], actual["minimum_ii"]) == (expected["status"], expected["minimum_ii"])

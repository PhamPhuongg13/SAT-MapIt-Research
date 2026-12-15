"""Exhaust primary placements against both the eager baseline and the absolute oracle."""

from itertools import product

import pytest
from pysat.solvers import Solver

from src.cgra_compact_o456 import VARIANTS, iter_compact_c3_clauses, solve_compact_min_ii
from src.cgra_encoding_stage6 import _iter_c1_stream, _iter_c2_stream, iter_factorized_c3_clauses
from src.cgra_v3_research import solve_v3_adaptive_min_ii
from src.fixed_ii_reference import validate_mapping


def projections(positions, edges, connections, ii, variant):
    placements = {node: [] for node in positions}
    info = {}
    for node, candidates in positions.items():
        for pe, time in candidates:
            lit = 101 + 13 * len(info)
            placements[node].append(lit)
            info[lit] = node, pe, time % ii, -(time // ii) - 1

    expected = set()
    for chosen in product(*placements.values()):
        mapping = {
            node: (pe, cycle - (iteration + 1) * ii)
            for node, pe, cycle, iteration in (info[lit] for lit in chosen)
        }
        if validate_mapping(placements, edges, connections, ii, mapping)[0]:
            expected.add(tuple(sorted(chosen)))

    stats = {}
    start = max(info, default=0) + 1
    with Solver(name="g3") as solver:
        solver.append_formula(_iter_c1_stream(placements, start, "hybrid", 6, stats))
        solver.append_formula(_iter_c2_stream(placements, info, stats["next_var"], "hybrid", 6, stats))
        c3 = iter_factorized_c3_clauses if variant == "O0" else iter_compact_c3_clauses
        options = {} if variant == "O0" else {"variant": variant}
        solver.append_formula(c3(placements, info, edges, connections, ii, stats["next_var"], **options))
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
@pytest.mark.parametrize("writer_count", [0, 1, 2])
@pytest.mark.parametrize("distance", [0, 1])
def test_all_delays_and_writer_slots(ii, delay, writer_count, distance):
    connections = {0: {1}, 1: set(), 2: set()}
    for start in range(ii):
        end = start + delay - distance * ii
        positions = {
            "u": [(pe, start) for pe in (0, 1)],
            "v": [(pe, time) for pe in connections for time in (end - ii, end, end + ii)],
        }
        if writer_count:
            positions["w"] = [(2, 0)] + [
                (0, start + step + repeat * ii)
                for step in range(1, ii + 1 if ii == 1 else ii)
                for repeat in range(writer_count)
            ]
        edges = [("u", "v", distance)]
        baseline = projections(positions, edges, connections, ii, "O0")
        for variant in VARIANTS:
            assert projections(positions, edges, connections, ii, variant) == baseline


@pytest.mark.parametrize("ii", range(1, 5))
@pytest.mark.parametrize("edges", [
    [("u", "u", 0)], [("u", "u", 1)], [("u", "u", 2)],
    [("u", "v", 0), ("u", "v", 1)], [("u", "v", 1), ("u", "v", 1)],
    [("v", "u", 1)], [],
])
def test_sparse_self_parallel_and_empty_domains(ii, edges):
    for destination in ([], [(0, -3), (1, 5), (1, 9)]):
        positions = {"u": [(0, -4), (1, 2), (0, 8)], "v": destination}
        connections = {0: {0, 1}, 1: set()}
        baseline = projections(positions, edges, connections, ii, "O0")
        for variant in VARIANTS:
            assert projections(positions, edges, connections, ii, variant) == baseline


@pytest.mark.parametrize("ii", [2, 3, 4])
def test_multi_writer_slot_with_sequential_resource_amo(ii):
    positions = {
        "u": [(0, ii - 1)],
        "v": [(1, 2 * ii - 1)],
        "w": [(2, 0)] + [(0, i * ii) for i in range(4)],
        "z": [(3, 0)] + [(0, i * ii) for i in range(4)],
    }
    connections = {0: {1}, 1: set(), 2: set(), 3: set()}
    edges = [("u", "v", 0)]
    baseline = projections(positions, edges, connections, ii, "O0")
    assert len(baseline) == 1
    for variant in VARIANTS:
        assert projections(positions, edges, connections, ii, variant) == baseline


@pytest.mark.parametrize("variant", VARIANTS)
@pytest.mark.parametrize("registers", [None, 0, 1, 4])
@pytest.mark.parametrize("max_ii", [2, 5])
def test_minimum_ii(variant, registers, max_ii):
    args = (
        ("a", "b", "c", "d"),
        (("a", "b", 0), ("b", "c", 0), ("c", "d", 0), ("a", "d", 0)),
        {0: set()}, registers,
    )
    baseline = solve_v3_adaptive_min_ii(*args, max_ii=max_ii, policy_override="always_eager")
    compact = solve_compact_min_ii(*args, max_ii=max_ii, variant=variant)
    for key in ("status", "minimum_ii"):
        assert compact[key] == baseline[key]

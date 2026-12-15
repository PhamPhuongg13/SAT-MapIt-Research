"""Soundness and RA-stress checks for integrated O6 register constraints."""

from itertools import product

from pysat.solvers import Solver
import pytest

from src.cgra_o6_ra import iter_o6_ra_clauses, solve_o6_ra_min_ii
from src.cgra_encoding_stage6 import _iter_c1_stream, _iter_c2_stream
from src.cgra_compact_o456 import iter_compact_c3_clauses
from src.fixed_ii_reference import validate_mapping
from src.register_allocator_verified import STATUS_PROVEN_FEASIBLE, register_allocation

CONNECTIONS = {0: {1}, 1: {0}}
STRESS = (
    ("dual_fanout_r0", 6, [(0, 1, 0), (0, 2, 0), (5, 1, 1), (5, 4, 1)], 0, 4),
    ("fanout_recurrence_r1", 6,
     [(0, 2, 0), (0, 4, 0), (0, 5, 0), (2, 5, 0), (3, 1, 1), (5, 1, 1), (5, 3, 1)], 1, 4),
    ("cyclic_pressure_r2", 7,
     [(0, 5, 0), (1, 2, 0), (2, 1, 1), (2, 4, 0), (4, 1, 1), (4, 2, 1),
      (5, 1, 1), (5, 4, 1), (6, 3, 1), (6, 5, 1)], 2, 5),
    ("long_live_fanout_r2", 7,
     [(0, 4, 0), (0, 5, 0), (1, 0, 1), (1, 3, 0), (2, 3, 0), (3, 5, 0),
      (3, 6, 0), (4, 1, 1), (4, 3, 1), (5, 6, 0)], 2, 6),
    ("long_live_fanout_r4", 7,
     [(0, 4, 0), (0, 5, 0), (1, 0, 1), (1, 3, 0), (2, 3, 0), (3, 5, 0),
      (3, 6, 0), (4, 1, 1), (4, 3, 1), (5, 6, 0)], 4, 6),
)


@pytest.mark.parametrize("registers", [0, 1, 2])
def test_integrated_clauses_never_prune_a_valid_fixed_mapping(registers):
    # Sparse domains force endpoint, wraparound, self-recurrence and writer cases.
    positions = {
        "u": [(0, 0), (0, 2), (1, 1)],
        "v": [(0, 1), (0, 3), (1, 0)],
        "w": [(0, 2), (0, 0), (1, 3)],
    }
    edges = [("u", "v", 0), ("u", "u", 1)]
    for ii in (2, 3, 4):
        info, placements = {}, {node: [] for node in positions}
        for node, choices in positions.items():
            for pe, time in choices:
                lit = 100 + len(info)
                placements[node].append(lit)
                info[lit] = (node, pe, time % ii, -(time // ii) - 1)
        stats = {}
        clauses = list(_iter_c1_stream(placements, 1000, "hybrid", 6, stats))
        clauses += list(_iter_c2_stream(placements, info, stats["next_var"], "hybrid", 6, stats))
        clauses += list(iter_o6_ra_clauses(
            placements, info, edges, CONNECTIONS, ii, stats["next_var"],
            stats={}, register_count=registers,
        ))
        with Solver(name="g3", bootstrap_with=clauses) as solver:
            for selected in product(*placements.values()):
                mapping = {
                    node: (info[lit][1], info[lit][2] - (info[lit][3] + 1) * ii)
                    for node, lit in zip(placements, selected)
                }
                valid, _ = validate_mapping(placements, edges, CONNECTIONS, ii, mapping)
                if not valid:
                    continue
                folded = {node: (info[lit][1], info[lit][2], info[lit][3])
                          for node, lit in zip(placements, selected)}
                ra = register_allocation(folded, edges, ii, registers, nodes=placements,
                                         connections=CONNECTIONS)
                if ra["status"] == STATUS_PROVEN_FEASIBLE:
                    assert solver.solve(assumptions=list(selected))


def test_static_r0_clauses_preserve_every_allocator_feasible_stress_mapping():
    # R=0 static clauses are checked against every primary model in a tiny domain.
    positions = {"u": [(0, 0), (0, 1)], "v": [(0, 2), (1, 2)], "w": [(0, 1), (1, 0)]}
    edges = [("u", "v", 0)]
    ii = 3
    info, placements = {}, {node: [] for node in positions}
    for node, choices in positions.items():
        for pe, cycle in choices:
            lit = len(info) + 1
            placements[node].append(lit)
            info[lit] = (node, pe, cycle, -1)
    base = {}
    clauses = list(_iter_c1_stream(placements, 20, "hybrid", 6, base))
    clauses += list(_iter_c2_stream(placements, info, base["next_var"], "hybrid", 6, base))
    clauses += list(iter_compact_c3_clauses(
        placements, info, edges, CONNECTIONS, ii, base["next_var"], variant="O6",
    ))
    clauses += list(iter_o6_ra_clauses(
        placements, info, edges, CONNECTIONS, ii, base["next_var"],
        stats={}, register_count=0,
    ))
    with Solver(name="g3", bootstrap_with=clauses) as solver:
        for selected in product(*placements.values()):
            mapping = {node: (info[lit][1], info[lit][2])
                       for node, lit in zip(placements, selected)}
            valid, _ = validate_mapping(placements, edges, CONNECTIONS, ii, mapping)
            if not valid:
                continue
            folded = {node: (info[lit][1], info[lit][2], info[lit][3])
                      for node, lit in zip(placements, selected)}
            ra = register_allocation(folded, edges, ii, 0, nodes=placements,
                                     connections=CONNECTIONS)
            if ra["status"] == STATUS_PROVEN_FEASIBLE:
                assert solver.solve(assumptions=list(selected))


def test_ra_stress_finishes_for_ra0_g05_and_certified_core():
    for name, size, edges, registers, maximum in STRESS:
        for mode in ("RA-0", "RA-1", "RA-2"):
            result = solve_o6_ra_min_ii(
                range(size), edges, CONNECTIONS, registers, ra_mode=mode,
                max_ii=maximum, ra_timeout_seconds=1,
                static_r0=False, pressure=False,
            )
            assert result["minimum_ii"] == maximum, (name, mode, result)
            if mode == "RA-2":
                assert result["runtime_feature_trace"]["ra_cuts_g05"] > 0
                assert result["ra_cut_stats"]["cut_count"] > 0
                assert result["ra_cut_stats"]["cut_proof_seconds"] >= 0

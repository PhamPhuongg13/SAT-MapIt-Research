"""Review cases reconstructed from the brief and compact-domain cross-checks."""

import os
import subprocess
import sys
from itertools import product
from pathlib import Path

import pytest
from pysolvers import error as SatBackendError

from src import cgra_min_ii_verified as minimum
from src.cgra_verified import recurrence_cycles as original_cycles
from src.fixed_ii_reference import validate_mapping
from src.minimum_ii_domain import _strong_components, offset_time_domains, recurrence_cycles
from tests.minimum_ii.oracle import fixed_ii_witness, minimum_ii_oracle
from tests.register_allocation.simulator import simulate_allocation


def verify_result(nodes, edges, links, R, result):
    II = result["II"]
    mapping = result["mapping"]
    horizon = result["horizon"]
    assert validate_mapping(nodes, edges, links, II, mapping) == (True, [])
    for node, (pe, t) in mapping.items():
        assert t >= 0
        assert result["folded_mapping"][node] == (pe, (t - horizon) % II, (horizon - 1 - t) // II)
    ra = result["register_allocation"]
    assert simulate_allocation(
        nodes, edges, links, II, R, mapping, ra["assignments"], ra["outregs"],
        convention="absolute",
    ).valid_steady_state


def test_high_01_long_path_end_to_end():
    nodes = list(range(1005))
    edges = [(n, n + 1, 0) for n in nodes[:-1]]
    links = {n: {n + 1} for n in nodes[:-1]}
    links[nodes[-1]] = set()
    assert minimum.compute_rec_ii(nodes, edges) == 0
    answer = minimum.solve_minimum_ii(nodes, edges, links, 0, max_II=1)
    assert answer["minimum_ii"] == 1
    fixed = answer["per_ii_results"][1]
    assert fixed["mapping"][0] == (0, 0)
    assert fixed["mapping"][1004] == (1004, 1004)
    # Stage 2 validator checks every edge; the allocator supplies an OR witness for each.
    assert validate_mapping(nodes, edges, links, 1, fixed["mapping"]) == (True, [])
    assert len(fixed["register_allocation"]["assignments"]) == len(edges)
    assert all(read["type"] == "OR" for read in fixed["register_allocation"]["assignments"].values())
    print("HIGH-01: 1005-node DAG, mII=1, PROVEN_FEASIBLE at II=1, 1004 OR reads")


def test_high_02_huge_distance_end_to_end():
    nodes, edges, links = [0, 1], [(0, 1, 2**63)], {0: {1}, 1: set()}
    result = minimum.solve_minimum_ii(nodes, edges, links, 0, max_II=1)
    assert result["minimum_ii"] == 1
    fixed = result["per_ii_results"][1]
    assert fixed["mapping"] == {0: (0, 2**63 - 1), 1: (1, 0)}
    assert fixed["horizon"] == 2**63
    # The physical simulator advances through absolute time, so check the
    # single edge and its OR witness directly to avoid unrolling 2**63 cycles.
    assert validate_mapping(nodes, edges, links, 1, fixed["mapping"]) == (True, [])
    assert fixed["folded_mapping"] == {0: (0, 0, 0), 1: (1, 0, 2**63 - 1)}
    assert fixed["register_allocation"]["assignments"][(0, 1, 2**63)]["type"] == "OR"
    print("HIGH-02: distance=2**63, times=(2**63-1,0), delay=1, PROVEN_FEASIBLE at II=1")


def test_scc_enumeration_matches_direct_cycle_enumeration():
    nodes = list(range(4))
    # Parallel edges, multiple cycles in one SCC, self-loop, isolated node.
    edges = [(0, 1, 0), (0, 1, 2), (1, 2, 0), (1, 0, 1), (2, 0, 2), (2, 2, 1)]
    latency = dict.fromkeys(nodes, 1)
    assert sorted(recurrence_cycles(nodes, edges, latency)) == sorted(original_cycles(nodes, edges, latency))
    assert minimum.compute_rec_ii(nodes, edges) == 2
    assert list(recurrence_cycles([0], [(0, 0, 7)], {0: 1})) == [(1, 7)]
    # One-way SCC boundary must not merge a downstream singleton.
    outgoing = {0: [(1, 0)], 1: [(0, 1), (2, 0)], 2: []}
    incoming = {0: [1], 1: [0], 2: [1]}
    assert list(map(set, _strong_components(range(3), outgoing, incoming))) == [{0, 1}, {2}]

    n = 1005
    nodes = list(range(n))
    edges = [(i, i + 1, 0) for i in range(n - 1)] + [(n - 1, 0, n)]
    assert minimum.compute_rec_ii(nodes, edges) == 1


def test_offset_ranges_both_tree_directions_and_disconnected():
    D = 2**72
    # Root 0 first traverses the first edge backwards, then the second forwards.
    edges = [(1, 0, D), (1, 2, 0), (2, 0, D)]
    nodes = list(range(4))
    domains, horizon = offset_time_domains(nodes, edges[:2], 2)
    assert domains == {0: (0, 2), 1: (2 * D - 2, 2 * D + 1),
                       2: (2 * D - 1, 2 * D + 3), 3: (0, 2)}
    assert horizon == 2 * D + 3
    domains, horizon = offset_time_domains(nodes, edges, 2)
    links = {n: set(nodes) - {n} for n in nodes}
    answer = minimum.solve_fixed_ii_with_ra(nodes, edges, links, 2, 1)
    assert answer["status"] == "PROVEN_FEASIBLE"
    assert validate_mapping(nodes, edges, links, 2, answer["mapping"]) == (True, [])
    assert answer["horizon"] == horizon
    assert answer["register_allocation"]["proven_feasible"]
    for node, (_, t) in answer["mapping"].items():
        assert domains[node][0] <= t < domains[node][1]

    # Adding a conflicting edge outside the spanning tree must remain fatal.
    bad = minimum.solve_fixed_ii_with_ra(nodes, edges + [(2, 0, D+1)], links, 2, 1)
    assert bad["status"] == "PROVEN_INFEASIBLE"


def test_offset_domain_differential(monkeypatch):
    monkeypatch.setattr(minimum, "LEGACY_DOMAIN_PLACEMENTS", 0)
    monkeypatch.setattr(minimum, "_try_one_slot_witness", lambda *args: False)
    nodes = [0, 1]
    cases = 0
    for ab, ba, loop, bits, R in product((None, 0, 1, 2), (None, 0, 1, 2),
                                         (None, 1), range(4), (0, 1)):
        if ab == ba == 0:
            continue
        edges = [(u, v, d) for u, v, d in ((0, 1, ab), (1, 0, ba), (0, 0, loop)) if d is not None]
        links = {0: {1} if bits & 1 else set(), 1: {0} if bits & 2 else set()}
        for II in (1, 2):
            witness = fixed_ii_witness(nodes, edges, links, II, R)
            result = minimum.solve_fixed_ii_with_ra(nodes, edges, links, II, R)
            assert result["status"] == ("PROVEN_FEASIBLE" if witness is not None else "PROVEN_INFEASIBLE")
            if witness is not None:
                verify_result(nodes, edges, links, R, result)
        answer = minimum.solve_minimum_ii(nodes, edges, links, R, max_II=2)
        assert answer["minimum_ii"] == minimum_ii_oracle(nodes, edges, links, R, 2)
        cases += 1
    assert cases == 240
    print("Offset-only cross-check: 240 inputs, 480 fixed-II, 240 minimum-II, zero mismatch")


def test_offset_domain_keeps_wrapping_register_live_ranges(monkeypatch):
    monkeypatch.setattr(minimum, "LEGACY_DOMAIN_PLACEMENTS", 0)
    # A full-period recurrence needs an IR because B writes at the other phase.
    nodes, edges, links = ["A", "B"], [("A", "A", 1)], {0: set()}
    answer = minimum.solve_fixed_ii_with_ra(nodes, edges, links, 2, 1)
    assert answer["status"] == "PROVEN_FEASIBLE"
    verify_result(nodes, edges, links, 1, answer)
    assert answer["register_allocation"]["assignments"][("A", "A", 1)]["type"] == "IR"


@pytest.mark.parametrize("exception,reason", [(OverflowError, "RESOURCE_LIMIT: OverflowError"),
    (MemoryError, "RESOURCE_LIMIT: MemoryError"), (RecursionError, "RESOURCE_LIMIT: RecursionError"),
    (SatBackendError, "SAT_BACKEND: failure")])
def test_resource_or_backend_failure_is_unresolved(monkeypatch, exception, reason):
    class BrokenSolver(minimum.Solver):
        def solve(self):
            raise exception("failure")

    monkeypatch.setattr(minimum, "Solver", BrokenSolver)
    answer = minimum.solve_minimum_ii([0], [], {0: []}, 0, max_II=2)
    assert answer["status"] == "UNKNOWN"
    assert answer["failure_reason"] == reason
    assert answer["minimum_ii"] is None
    assert answer["examined_ii"] == [1]
    assert answer["mappings_blocked"] == 0


def test_unsupported_backend_is_unresolved():
    answer = minimum.solve_minimum_ii([0], [], {0: []}, 0, max_II=2, solver_name="no-such-solver")
    assert answer["status"] == "UNSUPPORTED"
    assert answer["minimum_ii"] is None
    assert answer["examined_ii"] == [1]


def test_failed_one_slot_trial_cannot_prove_infeasibility(monkeypatch):
    monkeypatch.setattr(minimum, "LEGACY_DOMAIN_PLACEMENTS", 0)
    nodes, edges, links = [0, 1], [(0, 1, 0)], {0: set(), 1: {0}}
    result = minimum.solve_minimum_ii(nodes, edges, links, 0, max_II=1)
    assert result["minimum_ii"] == 1
    assert result["mapping"] == {0: (1, 0), 1: (0, 1)}


def test_unproven_one_slot_allocation_cannot_certify_minimum(monkeypatch):
    monkeypatch.setattr(minimum, "LEGACY_DOMAIN_PLACEMENTS", 0)
    monkeypatch.setattr(minimum, "register_allocation", lambda *a, **kw: {
        "model": "M_abstract", "status": "TIMEOUT", "failure_reason": "COLORING_TIMEOUT",
    })
    answer = minimum.solve_minimum_ii([0], [], {0: []}, 0, max_II=1)
    assert answer["status"] == "TIMEOUT"
    assert answer["minimum_ii"] is None
    assert answer["mappings_blocked"] == 0


@pytest.mark.parametrize("distances,times,delays", [
    ((0, 0, 2), (0, 1, 2), (1, 1, 2)),
    ((0, 1, 1), (0, 1, 0), (1, 1, 2)),
])
def test_official_parser_recurrence_variants(tmp_path, distances, times, delays):
    root = os.getenv("SAT_MAPIT_OFFICIAL_DIR")
    if root is None:
        pytest.skip("set SAT_MAPIT_OFFICIAL_DIR")
    assert subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD"], text=True).strip() == (
        "82c30993b087fb1b836f7e5d485bcc6db04b6fe7"
    )
    nodes = [0, 1, 2]
    edges = [(n, (n + 1) % 3, distances[n]) for n in nodes]
    links = {n: set(nodes) - {n} for n in nodes}
    nodefile, edgefile = tmp_path / "nodes", tmp_path / "edges"
    nodefile.write_text("0 instruction phi 0 -1 -1 -1\n1 instruction add 0 -1 -1 -1\n2 instruction add 0 -1 -1 -1\n")
    edgefile.write_text("".join(f"{u} {v} {d} 1\n" for u, v, d in edges))
    script = """
from mapper import Mapper
from parser import Parser
import sys
p = Parser()
p.parseNodeFile(sys.argv[1])
p.parseEdgeFile(sys.argv[2])
g = p.getDFG()
assert [(e.source.id,e.destination.id,e.distance) for e in g.edges] == [(0,1,int(sys.argv[3])),(1,2,int(sys.argv[4])),(2,0,int(sys.argv[5]))]
assert Mapper(3,1,0,g,"stage4_review").getStartingII() == 3
"""
    official = subprocess.check_output(
        [sys.executable, "-c", script, str(nodefile), str(edgefile), *map(str, distances)],
        cwd=Path(root) / "mapper", text=True, timeout=10,
    )
    assert "REC 3" in official and "RES 1" in official
    witness = {n: (n, times[n]) for n in nodes}
    assert tuple(times[v] + d * 2 - times[u] for u, v, d in edges) == delays
    assert validate_mapping(nodes, edges, links, 2, witness) == (True, [])
    result = minimum.solve_minimum_ii(nodes, edges, links, 0, max_II=2)
    assert result["minimum_ii"] == minimum_ii_oracle(nodes, edges, links, 0, 2) == 2
    verify_result(nodes, edges, links, 0, result["per_ii_results"][2])
    print(f"Official parser → getStartingII: {distances}: REC 3, RES 1; verified minimum 2")

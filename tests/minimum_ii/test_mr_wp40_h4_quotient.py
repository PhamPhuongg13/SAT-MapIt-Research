"""WP40 H4 quotient differential and independent witness checks."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "docs/overnight/supervisor"))
sys.path.insert(0, str(ROOT / "docs/overnight/independent_review/remediation"))
import stage6_validator
import strict_ra_validator

from src.cgra_bounded_oracle import minimum_ii_oracle
from src.cgra_direction_h4_quotient import (
    canonical_reconstruct_group, solve_direction_h4a_min_ii,
    solve_direction_h4b_min_ii, solve_direction_h4ab_min_ii,
)
from src.cgra_physical_stage6 import torus_connections
from src.cgra_symmetry_breaking import detect_structural_twin_groups
from src.fixed_ii_reference import validate_mapping

LINKS = torus_connections(2, 2)


def _problem(nodes, edges):
    return strict_ra_validator.ProblemSpec(list(nodes), {n: "add" for n in nodes}, [],
        list(edges), set(), set(), [], [], {}, LINKS)


def _witness(result, nodes, edges, ii, registers):
    alloc = result["register_allocation"]
    alloc = {key: alloc[key] for key in ("model", "status", "proven_feasible", "allocation", "graphs", "live_ranges", "outregs")}
    def string_keys(value):
        if isinstance(value, dict): return {str(k): string_keys(v) for k, v in value.items()}
        if isinstance(value, (tuple, list)): return [string_keys(v) for v in value]
        return value
    alloc = string_keys(alloc)
    alloc["assignments"] = [{"edge": list(e), **v} for e, v in result["register_allocation"]["assignments"].items()]
    return {"ii": ii, "placements": [{"node": n, "pe": p, "cycle": t % ii, "time": t} for n, (p, t) in result["mapping"].items()],
        "horizon": result["horizon"], "folded_mapping": {str(n): list(result["folded_mapping"][n]) for n in nodes},
        "register_count": registers, "allocation": alloc}


def test_tiny_oracle_differential_a0_a1():
    cases = [
        ([0, 1, 2, 3], [(0, 1, 0), (0, 2, 0), (0, 3, 0)]),
        ([0, 1, 2, 3], [(0, 1, 0), (1, 2, 0), (2, 3, 0)]),
        ([0, 1, 2, 3], [(0, 2, 0), (1, 2, 0), (0, 3, 0), (1, 3, 0)]),
        ([0, 1, 2], [(0, 1, 1), (0, 2, 1)]),
        ([0, 1], [(0, 0, 1)]),
        ([0, 1, 2, 3], [(0, 2, 0), (1, 2, 0), (2, 3, 0)]),
    ]
    solvers = (solve_direction_h4a_min_ii, solve_direction_h4b_min_ii, solve_direction_h4ab_min_ii)
    for nodes, edges in cases:
        for model, registers in [("A0", None)] + [("A1", r) for r in (0, 1, 2, 4, 10)]:
            expected = minimum_ii_oracle(nodes, edges, LINKS, model=model, registers=registers,
                                        max_ii=4, wall_clock_budget=25)
            for solve in solvers:
                actual = solve(nodes, edges, LINKS, registers, min_ii=1, max_ii=4, wall_timeout=20,
                               ra_timeout_seconds=3)
                assert actual["minimum_ii"] == expected, (solve.__name__, nodes, edges, model, registers, expected, actual)
                assert {"initial_vars", "final_vars", "initial_clauses", "final_clauses", "initial_literals",
                        "final_literals", "lazy_c3_cuts", "binary_cuts", "ternary_cuts", "full_cuts",
                        "ra_cuts", "sat_calls"} <= actual["runtime_feature_trace"].keys()


def test_oracle_differential_mesh_king_and_asymmetric_directed_links():
    mesh = {0: {1, 2}, 1: {0, 3}, 2: {0, 3}, 3: {1, 2}}
    king = {p: set(range(4)) - {p} for p in range(4)}
    asymmetric = {0: {1}, 1: {2}, 2: {0, 3}, 3: set()}
    cases = [
        (mesh, [0, 1, 2, 3], [(0, 1, 0), (0, 2, 0), (0, 3, 0)]),
        (king, [0, 1, 2], [(0, 1, 0), (1, 2, 0)]),
        (asymmetric, [0, 1, 2], [(0, 1, 0), (0, 2, 1)]),
    ]
    for links, nodes, edges in cases:
        for model, registers in [("A0", None)] + [("A1", r) for r in (0, 1, 2, 4, 10)]:
            expected = minimum_ii_oracle(nodes, edges, links, model=model, registers=registers,
                                         max_ii=4, wall_clock_budget=20)
            for solve in (solve_direction_h4a_min_ii, solve_direction_h4b_min_ii,
                          solve_direction_h4ab_min_ii):
                actual = solve(nodes, edges, links, registers, max_ii=4, wall_timeout=15,
                               ra_timeout_seconds=3)
                assert actual["minimum_ii"] == expected, (solve.__name__, links, edges, model, registers, expected, actual)


def test_lifted_witnesses_pass_independent_validators():
    nodes, edges = [0, 1, 2, 3], [(0, 1, 0), (0, 2, 0), (0, 3, 0)]
    for solve in (solve_direction_h4a_min_ii, solve_direction_h4b_min_ii, solve_direction_h4ab_min_ii):
        result = solve(nodes, edges, LINKS, 4, max_ii=4, wall_timeout=20)
        assert result["minimum_ii"]
        witness = _witness(result, nodes, edges, result["minimum_ii"], 4)
        problem = _problem(nodes, edges)
        strict_ra_validator.validate_abstract_placement(problem, witness, max_ii=4)
        strict_ra_validator.validate_strict_witness(problem, witness, 4, "research-stage4-ra", max_ii=4)
        stage6_validator.check_allocation(problem, witness, result["mapping"], result["minimum_ii"], 4)


def test_projection_boundaries_and_counterexamples():
    assert canonical_reconstruct_group((3, 2), [(0, 2), (0, 1)]) == {2: (0, 1), 3: (0, 2)}
    # Equal degree does not imply a twin; asymmetric neighborhoods remain labeled.
    assert detect_structural_twin_groups([0, 1, 2, 3], [(0, 2, 0), (1, 3, 0)]) == []
    # Cross-edge relation between these groups is complete and symmetric at distance 0.
    assert (0, 1) in detect_structural_twin_groups([0, 1, 2, 3], [(0, 2, 0), (1, 2, 0), (0, 3, 0), (1, 3, 0)])
    valid = {0: (0, 0), 1: (0, 1), 2: (1, 1), 3: (1, 2)}
    swapped = {0: (0, 1), 1: (0, 0), 2: (1, 1), 3: (1, 2)}
    assert validate_mapping([0, 1, 2, 3], [(0, 2, 0), (1, 3, 0)], {0: {1}, 1: {0}}, 3, valid)[0]
    assert not validate_mapping([0, 1, 2, 3], [(0, 2, 0), (1, 3, 0)], {0: {1}, 1: {0}}, 3, swapped)[0]


def test_h4_preserves_ra_timeout_and_unknown_without_advancing_ii(monkeypatch):
    import src.cgra_direction_h4_quotient as h4

    nodes, edges = [0, 1], [(0, 1, 0)]
    for ra_status, exp_status, exp_reason in (("TIMEOUT", "TIMEOUT", "RA_TIMEOUT"), ("UNKNOWN", "UNKNOWN", "RA_UNKNOWN")):
        monkeypatch.setattr(h4, "register_allocation", lambda *a, _s=ra_status, **kw: {"status": _s})
        for solve in (solve_direction_h4a_min_ii, solve_direction_h4b_min_ii):
            res = solve(nodes, edges, {0: {1}, 1: {0}}, 4, min_ii=1, max_ii=4, wall_timeout=10.0)
            assert res["status"] == exp_status
            assert res["reason"] == exp_reason
            assert res["unresolved_ii"] == 1
            assert res["minimum_ii"] is None

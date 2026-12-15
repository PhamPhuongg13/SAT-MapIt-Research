"""Exhaustive oracle, soundness, and diagnostic tests for Stage 6 S3 search & RA."""

from itertools import product
from random import Random

from pysat.solvers import Solver
import pytest

from src import cgra_search_stage6 as s3
from src.cgra_min_ii_verified import solve_fixed_ii_with_ra, solve_minimum_ii
from src.fixed_ii_reference import validate_mapping
from src.register_allocator_verified import (
    STATUS_CONSERVATIVE_REJECT,
    STATUS_PROVEN_FEASIBLE,
    STATUS_PROVEN_INFEASIBLE,
    STATUS_TIMEOUT,
    STATUS_UNKNOWN,
    register_allocation,
)
from tests.minimum_ii.oracle import fixed_ii_witness


def _project_models(clauses, primary_vars):
    """Enumerate all satisfying primary-variable truth assignments."""
    primary_list = sorted(primary_vars)
    solutions = set()
    with Solver(name="g3", bootstrap_with=clauses) as solver:
        while solver.solve():
            model = set(solver.get_model())
            solutions.add(tuple(v in model for v in primary_list))
            solver.add_clause([-v if v in model else v for v in primary_list])
    return solutions


def _assert_feasible_witness(nodes, edges, connections, II, register_count, result):
    assert result["status"] == STATUS_PROVEN_FEASIBLE
    mapping = result["mapping"]
    assert mapping is not None
    valid, reasons = validate_mapping(nodes, edges, connections, II, mapping)
    assert valid, reasons
    ra = register_allocation(
        mapping, edges, II, register_count,
        nodes=nodes, connections=connections, iteration_convention="absolute",
    )
    assert ra["status"] == STATUS_PROVEN_FEASIBLE
    assert ra["proven_feasible"] is True


# =====================================================
# 1. E01: PySAT backend probing & parity
# =====================================================


def test_e01_available_solvers_and_parity_on_tiny_graphs():
    solvers = s3.available_pysat_solvers()
    assert "g3" in solvers
    assert len(solvers) >= 1
    assert s3.available_pysat_solvers(("g3", "nonexistent_solver_xyz")) == ["g3"]

    cases = [
        (["A", "B", "C"], [("A", "B", 0), ("B", "C", 0)], {0: {1}, 1: {0}}, 2, True),
        (["A", "B", "C"], [("A", "B", 0), ("B", "C", 0), ("C", "A", 1)], {0: set()}, 2, False),
        (["A", "B"], [("A", "B", 0)], {0: set()}, 1, False),
        (["A", "B"], [("A", "B", 0)], {0: {1}, 1: set()}, 1, True),
    ]
    for nodes, edges, conns, ii, expected_sat in cases:
        prob = s3._build_fixed_ii_cnf(nodes, edges, conns, ii)
        if prob["unsat"]:
            assert not expected_sat
            continue
        primary = sorted(prob["var_info"])
        outcomes = []
        for name in solvers:
            res = s3.solve_with_backend(prob["clauses"], primary, name)
            outcomes.append(res["sat"])
            assert res["solve_s"] >= 0.0
            assert isinstance(res["stats"], dict)
            if res["sat"]:
                assert res["model"] is not None
                assert len(res["model"]) == len(primary)
            else:
                assert res["model"] is None
        assert set(outcomes) == {expected_sat}


def test_e01_solve_with_backend_without_accum_stats(monkeypatch):
    class _MinimalSolver:
        def __init__(self, name=None, bootstrap_with=None):
            self._inner = Solver(name="g3", bootstrap_with=bootstrap_with)

        def __enter__(self):
            return self

        def __exit__(self, *args):
            self._inner.delete()

        def solve(self):
            return self._inner.solve()

        def get_model(self):
            return self._inner.get_model()

    monkeypatch.setattr(s3, "Solver", _MinimalSolver)
    res = s3.solve_with_backend([[1, 2], [-1]], [1, 2], "g3")
    assert res["sat"] is True
    assert set(res["model"]) == {-1, 2}
    assert res["stats"] == {}


# =====================================================
# 2. E13: Bounded CNF preprocessing projection parity
# =====================================================


def test_e13_exhaustive_witness_projection_parity():
    rng = Random(20261215)
    for _ in range(80):
        n_prim = rng.randint(2, 4)
        n_aux = rng.randint(1, 3)
        primary = list(range(1, n_prim + 1))
        all_vars = list(range(1, n_prim + n_aux + 1))
        clauses = []
        for _ in range(rng.randint(3, 12)):
            k = rng.choice([1, 2, 2, 3])
            clause = [rng.choice([-1, 1]) * rng.choice(all_vars) for _ in range(k)]
            # Inject occasional duplicate literals and tautologies
            if rng.random() < 0.2:
                clause.append(clause[0])
            if rng.random() < 0.15:
                v = rng.choice(all_vars)
                clause.extend([v, -v])
            clauses.append(clause)

        reduced, forced_units, stats = s3.preprocess_cnf_bounded(clauses, primary, max_rounds=5)
        expected_models = _project_models(clauses, primary)
        if stats["unsat"]:
            assert expected_models == set()
        else:
            reconstructed = reduced + [[u] for u in forced_units]
            actual_models = _project_models(reconstructed, primary)
            assert actual_models == expected_models


def test_e13_preserves_pure_primary_and_detects_unit_unsat():
    # Variable 1, 3 are primary (pure positive); 2 is aux (pure positive)
    clauses = [[1, 2], [-1, 1], [1, 3, 3]]
    reduced, forced, stats = s3.preprocess_cnf_bounded(clauses, primary_vars=[1, 3])
    assert stats["unsat"] is False
    assert stats["tautologies_removed"] == 1
    assert stats["duplicates_removed"] == 1
    assert stats["pure_aux_eliminated"] == 1
    assert forced == []
    # [1, 2] dropped via pure aux 2; [-1, 1] dropped as tautology; [1, 3] kept!
    assert reduced == [[1, 3]]
    assert _project_models(reduced, [1, 3]) == _project_models(clauses, [1, 3])

    # Pure primary literal without aux must NOT be dropped
    clauses_prim_only = [[1, 3]]
    red2, forced2, stats2 = s3.preprocess_cnf_bounded(clauses_prim_only, primary_vars=[1, 3])
    assert stats2["pure_aux_eliminated"] == 0
    assert red2 == [[1, 3]]
    assert forced2 == []
    assert _project_models(red2, [1, 3]) == {(False, True), (True, False), (True, True)}

    # Unit propagation chain leading to UNSAT
    unsat_clauses = [[1], [-1, 2], [-2, 3], [-3]]
    red_u, _, stats_u = s3.preprocess_cnf_bounded(unsat_clauses, primary_vars=[1, 2, 3])
    assert stats_u["unsat"] is True
    assert red_u == [[]]


# =====================================================
# 3. G04 + G05 + E02: Localized RA cuts & incremental vs rebuild
# =====================================================


def test_g04_never_blocks_non_proven_infeasible():
    dummy_var_info = {1: ("A", 0, 0, 0), 2: ("B", 0, 1, 0)}
    dummy_mapping = {"A": (0, 0), "B": (0, 1)}
    for status in (
        STATUS_UNKNOWN,
        STATUS_TIMEOUT,
        STATUS_CONSERVATIVE_REJECT,
        STATUS_PROVEN_FEASIBLE,
    ):
        alloc = {"status": status, "proven_infeasible": False, "model": "M_abstract"}
        assert s3.extract_ra_conflict_clause(dummy_mapping, dummy_var_info, [], 2, alloc) is None


def test_g04_localized_conflict_clause_on_multicomponent_pe_failure():
    # PE 0 runs A0 -> B0 (delay 2, Z0 intervening) -> needs 1 IR on PE 0 (fails at R=0)
    # PE 1 runs X1 -> Y1 (delay 1) -> unrelated component
    nodes = ["A0", "B0", "Z0", "X1", "Y1"]
    edges = [("A0", "B0", 0), ("X1", "Y1", 0)]
    conns = {0: set(), 1: set()}
    II = 3
    prob = s3._build_fixed_ii_cnf(nodes, edges, conns, II)
    horizon = prob["horizon"]
    var_info = prob["var_info"]

    mapping = {"A0": (0, 0), "Z0": (0, 1), "B0": (0, 2), "X1": (1, 0), "Y1": (1, 1)}
    assert validate_mapping(nodes, edges, conns, II, mapping) == (True, [])
    alloc = register_allocation(
        mapping, edges, II, 0, nodes=nodes, connections=conns, iteration_convention="absolute",
    )
    assert alloc["status"] == STATUS_PROVEN_INFEASIBLE
    assert alloc["failed_pe"] == 0

    cut = s3.extract_ra_conflict_clause(mapping, var_info, edges, II, alloc, horizon=horizon)
    assert cut is not None
    blocked_nodes = {var_info[abs(lit)][0] for lit in cut}
    assert blocked_nodes == {"A0", "B0", "Z0"}
    assert len(cut) == 3 < len(mapping)


def test_g05_exhaustive_parity_with_oracle_and_strictly_fewer_cuts():
    # 1. Disconnected two-component graph on 2 isolated PEs with R=0:
    # Each component has A -> B, A -> C (3 nodes), forcing >=1 IR on whichever PE hosts it.
    nodes = ["A0", "B0", "C0", "A1", "B1", "C1"]
    edges = [("A0", "B0", 0), ("A0", "C0", 0), ("A1", "B1", 0), ("A1", "C1", 0)]
    conns = {0: set(), 1: set()}
    for ii in (3, 4):
        v1 = solve_fixed_ii_with_ra(nodes, edges, conns, ii, 0)
        g01 = s3.solve_fixed_ii_lazy_ra_cuts(nodes, edges, conns, ii, 0, use_localized_cuts=False)
        g05 = s3.solve_fixed_ii_lazy_ra_cuts(nodes, edges, conns, ii, 0, use_localized_cuts=True)
        g05_prep = s3.solve_fixed_ii_lazy_ra_cuts(
            nodes, edges, conns, ii, 0, use_localized_cuts=True, preprocess=True,
        )
        assert v1["status"] == g01["status"] == g05["status"] == g05_prep["status"] == STATUS_PROVEN_INFEASIBLE
        assert g05["mappings_blocked"] < g01["mappings_blocked"] < v1["mappings_blocked"]
        assert g05["localized_cuts"] == g05["mappings_blocked"]

    # 2. Tiny graphs across R=0, 1, 2 verified against V1 and brute-force oracle
    tiny_cases = [
        (["A", "B", "X", "Y"], [("A", "B", 0), ("X", "Y", 0)], {0: set()}, 4, 0),
        (["A", "B", "X", "Y"], [("A", "B", 0), ("X", "Y", 0)], {0: set()}, 4, 1),
        (["A", "B", "C", "D"], [("A", "B", 0), ("A", "C", 0), ("A", "D", 0)], {0: set()}, 4, 1),
        (["A", "B", "C", "D"], [("A", "B", 0), ("A", "C", 0), ("A", "D", 0)], {0: set()}, 4, 2),
        (["A", "B", "C"], [("A", "B", 0), ("A", "C", 0)], {0: {1}, 1: {0}}, 2, 0),
        (["A", "B", "C"], [("A", "B", 0), ("A", "C", 0)], {0: set()}, 3, 0),
        (["A", "B", "C"], [("A", "B", 0), ("A", "C", 0)], {0: set()}, 3, 1),
    ]
    for nodes_t, edges_t, conns_t, ii_t, r_t in tiny_cases:
        oracle_sat = fixed_ii_witness(nodes_t, edges_t, conns_t, ii_t, r_t) is not None
        v1 = solve_fixed_ii_with_ra(nodes_t, edges_t, conns_t, ii_t, r_t)
        g01 = s3.solve_fixed_ii_lazy_ra_cuts(nodes_t, edges_t, conns_t, ii_t, r_t, use_localized_cuts=False)
        g05 = s3.solve_fixed_ii_lazy_ra_cuts(nodes_t, edges_t, conns_t, ii_t, r_t, use_localized_cuts=True)

        expected = STATUS_PROVEN_FEASIBLE if oracle_sat else STATUS_PROVEN_INFEASIBLE
        assert v1["status"] == expected
        assert g01["status"] == expected
        assert g05["status"] == expected
        assert g05["mappings_blocked"] <= g01["mappings_blocked"]
        if oracle_sat:
            _assert_feasible_witness(nodes_t, edges_t, conns_t, ii_t, r_t, g05)


def test_e02_incremental_vs_rebuild_parity():
    nodes = ["A0", "B0", "C0", "A1", "B1", "C1"]
    edges = [("A0", "B0", 0), ("A0", "C0", 0), ("A1", "B1", 0), ("A1", "C1", 0)]
    conns = {0: set(), 1: set()}
    cmp_unsat = s3.solve_same_ii_incremental_vs_rebuild(nodes, edges, conns, 3, 0)
    assert cmp_unsat["identical_outcome"] is True
    assert cmp_unsat["status"] == STATUS_PROVEN_INFEASIBLE
    assert cmp_unsat["incremental"]["calls"] >= 2
    assert cmp_unsat["rebuild"]["calls"] >= 2
    assert cmp_unsat["incremental"]["total_s"] >= 0.0
    assert cmp_unsat["rebuild"]["total_s"] >= 0.0

    cmp_sat = s3.solve_same_ii_incremental_vs_rebuild(
        ["A", "B", "X", "Y"], [("A", "B", 0), ("X", "Y", 0)], {0: set()}, 4, 1,
    )
    assert cmp_sat["identical_outcome"] is True
    assert cmp_sat["status"] == STATUS_PROVEN_FEASIBLE
    _assert_feasible_witness(
        ["A", "B", "X", "Y"], [("A", "B", 0), ("X", "Y", 0)], {0: set()}, 4, 1,
        {"status": cmp_sat["status"], "mapping": cmp_sat["incremental"]["mapping"]},
    )


# =====================================================
# 4. F09 + J12 + F08: BoundGapTracker, greedy, hybrid
# =====================================================


def test_f09_bound_gap_tracker_invariants():
    tracker = s3.BoundGapTracker(lb=2, ub=None)
    assert tracker.gap is None
    assert tracker.relative_gap is None
    assert tracker.is_closed is False

    e1 = tracker.record(lb=2, ub=5, event="incumbent")
    assert len(e1) == 4 and e1[1:] == (2, 5, "incumbent")
    assert tracker.gap == 3
    assert tracker.relative_gap == pytest.approx(0.6)
    assert tracker.is_closed is False

    e2 = tracker.record(lb=5, ub=5, event="closed")
    assert e2[1:] == (5, 5, "closed")
    assert tracker.gap == 0
    assert tracker.is_closed is True

    with pytest.raises(ValueError, match="Bound inversion"):
        s3.BoundGapTracker(lb=4, ub=3)
    with pytest.raises(ValueError, match="Bound inversion"):
        tracker.record(lb=6, ub=5, event="bad")


def test_j12_greedy_incumbent_and_never_unsat():
    nodes = ["A", "B", "C", "D"]
    edges = [("A", "B", 0), ("A", "C", 0), ("B", "D", 0), ("C", "D", 0)]
    conns = {0: {1}, 1: {0}}
    greedy_ok = s3.greedy_incumbent_mapper(nodes, edges, conns, register_count=1, max_ii=6)
    assert greedy_ok["found"] is True
    assert greedy_ok["status"] == STATUS_PROVEN_FEASIBLE
    _assert_feasible_witness(nodes, edges, conns, greedy_ok["II"], 1, greedy_ok)

    # Impossible at max_ii=1 -> must return UNKNOWN, never PROVEN_INFEASIBLE
    greedy_fail = s3.greedy_incumbent_mapper(nodes, edges, {0: set()}, register_count=0, max_ii=1)
    assert greedy_fail["found"] is False
    assert greedy_fail["status"] == STATUS_UNKNOWN
    assert greedy_fail["II"] is None
    assert greedy_fail["mapping"] is None


def test_f08_hybrid_incumbent_fallback_and_nonmonotone():
    # 1. Valid incumbent + exact search parity with V1
    nodes = ["A", "B", "X", "Y"]
    edges = [("A", "B", 0), ("X", "Y", 0)]
    conns = {0: set()}
    hyb = s3.solve_hybrid_min_ii(nodes, edges, conns, 1, max_II=5)
    v1 = solve_minimum_ii(nodes, edges, conns, 1, max_II=5)
    assert hyb["status"] == v1["status"] == STATUS_PROVEN_FEASIBLE
    assert hyb["minimum_ii"] == v1["minimum_ii"] == 4
    assert hyb["gap_tracker"].is_closed is True
    assert all(lb <= ub for _, lb, ub, _ in hyb["gap_tracker"].history if ub is not None)
    _assert_feasible_witness(nodes, edges, conns, 4, 1, hyb)

    # 2. Greedy-fail fallback to full exact search (greedy_restarts=0 disables greedy)
    hyb_fallback = s3.solve_hybrid_min_ii(
        ["A", "B", "C"], [("A", "B", 0), ("A", "C", 0)], {0: set()}, 1,
        max_II=4, greedy_restarts=0,
    )
    assert hyb_fallback["greedy_result"] is None
    assert hyb_fallback["status"] == STATUS_PROVEN_FEASIBLE
    assert hyb_fallback["minimum_ii"] == 3
    assert hyb_fallback["gap_tracker"].is_closed is True

    # 3. Non-monotone toy test: LB=2, II=2 feasible, II=3 infeasible, II=4 feasible (greedy finds UB=4)
    # Hybrid must still scan [LB=2 .. UB-1=3] in ascending order and return minimum_ii=2.
    def _mock_greedy(*args, **kwargs):
        return {
            "found": True,
            "status": STATUS_PROVEN_FEASIBLE,
            "II": 4,
            "mapping": {"A": (0, 0), "B": (0, 1)},
            "register_allocation": {"status": STATUS_PROVEN_FEASIBLE, "proven_feasible": True},
            "mII": 2,
            "examined_ii": [4],
            "attempts": 1,
            "elapsed_s": 0.0,
        }

    orig_fixed = s3.solve_fixed_ii_lazy_ra_cuts

    def _mock_nonmonotone(n, e, c, ii, r, **kw):
        if ii == 3:
            return {
                "status": STATUS_PROVEN_INFEASIBLE,
                "II": 3,
                "horizon": 3,
                "mapping": None,
                "folded_mapping": None,
                "register_allocation": None,
                "mappings_tested": 1,
                "mappings_blocked": 1,
                "sat_time_seconds": 0.0,
                "ra_time_seconds": 0.0,
                "failure_reason": "MOCK_INFEASIBLE",
            }
        return orig_fixed(n, e, c, ii, r, **kw)

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(s3, "greedy_incumbent_mapper", _mock_greedy)
        mp.setattr(s3, "solve_fixed_ii_lazy_ra_cuts", _mock_nonmonotone)
        nm_res = s3.solve_hybrid_min_ii(["A", "B"], [("A", "B", 0)], {0: set()}, 0, max_II=4)
        assert nm_res["status"] == STATUS_PROVEN_FEASIBLE
        assert nm_res["certified_lb"] == 2
        assert nm_res["incumbent_ii"] == 4
        assert nm_res["minimum_ii"] == 2
        assert nm_res["examined_ii"] == [2]
        assert nm_res["gap_tracker"].is_closed is True


# =====================================================
# 5. Local diagnostic printout (E01 solvers & G05 vs G01)
# =====================================================


def test_local_diagnostic_summary(capsys):
    # Synthetic high-pressure graph: 3-component fanouts on 2 isolated PEs (R=0, R=1)
    nodes = ["A0", "B0", "C0", "A1", "B1", "C1"]
    edges = [("A0", "B0", 0), ("A0", "C0", 0), ("A1", "B1", 0), ("A1", "C1", 0)]
    conns = {0: set(), 1: set()}

    prob = s3._build_fixed_ii_cnf(nodes, edges, conns, 4)
    primary = sorted(prob["var_info"])
    solver_rows = []
    for name in s3.available_pysat_solvers():
        res = s3.solve_with_backend(prob["clauses"], primary, name)
        solver_rows.append(f"{name}:{res['solve_s']*1000:.2f}ms")

    g01_r0 = s3.solve_fixed_ii_lazy_ra_cuts(nodes, edges, conns, 4, 0, use_localized_cuts=False)
    g05_r0 = s3.solve_fixed_ii_lazy_ra_cuts(nodes, edges, conns, 4, 0, use_localized_cuts=True)
    g01_r1 = s3.solve_fixed_ii_lazy_ra_cuts(nodes, edges, conns, 3, 1, use_localized_cuts=False)
    g05_r1 = s3.solve_fixed_ii_lazy_ra_cuts(nodes, edges, conns, 3, 1, use_localized_cuts=True)

    print("DIAG_E01:", ", ".join(solver_rows))
    print(
        f"DIAG_G05_R0_II4: G01_blocked={g01_r0['mappings_blocked']} "
        f"G05_blocked={g05_r0['mappings_blocked']} cut_sizes={g05_r0['cut_sizes']}"
    )
    print(
        f"DIAG_G05_R1_II3: G01_blocked={g01_r1['mappings_blocked']} "
        f"G05_blocked={g05_r1['mappings_blocked']} "
        f"G01_status={g01_r1['status']} G05_status={g05_r1['status']}"
    )
    captured = capsys.readouterr()
    assert "DIAG_E01:" in captured.out
    assert "DIAG_G05_R0_II4:" in captured.out


def test_m01_extract_ra_conflict_clause_rejects_empty_or_mismatched_and_ambiguous_horizon():
    nodes = ["A0", "B0", "Z0", "X1", "Y1"]
    edges = [("A0", "B0", 0), ("X1", "Y1", 0)]
    conns = {0: set(), 1: set()}
    II = 3
    prob = s3._build_fixed_ii_cnf(nodes, edges, conns, II)
    horizon = prob["horizon"]
    var_info = prob["var_info"]

    mapping = {"A0": (0, 0), "Z0": (0, 1), "B0": (0, 2), "X1": (1, 0), "Y1": (1, 1)}
    alloc = register_allocation(
        mapping, edges, II, 0, nodes=nodes, connections=conns, iteration_convention="absolute",
    )
    assert alloc["status"] == STATUS_PROVEN_INFEASIBLE
    selected = [
        lit for n, (pe, t) in mapping.items()
        for lit, info in var_info.items()
        if info == (n, pe, (t - horizon) % II, (horizon - 1 - t) // II)
    ]

    with pytest.raises(ValueError):
        s3.extract_ra_conflict_clause({}, var_info, edges, II, alloc, selected_literals=selected, horizon=horizon)
    with pytest.raises(ValueError):
        s3.extract_ra_conflict_clause({"A0": (0, 0)}, var_info, edges, II, alloc, selected_literals=selected, horizon=horizon)
    with pytest.raises(ValueError):
        s3.extract_ra_conflict_clause({}, var_info, edges, II, alloc)

    # Ambiguous horizon=None when var_info has both iteration=0 and iteration=1 at II=2, H=4
    ambig_var_info = {
        1: ("A", 0, 0, 1),
        2: ("B", 0, 1, 1),
        4: ("A", 0, 0, 0),
        5: ("B", 0, 1, 0),
    }
    ambig_mapping = {"A": (0, 0), "B": (0, 1)}
    with pytest.raises(ValueError, match="ambiguous"):
        s3._resolve_mapping_literals(ambig_mapping, ambig_var_info, 2, horizon=None)
    assert s3._resolve_mapping_literals(ambig_mapping, ambig_var_info, 2, horizon=4) == {"A": 1, "B": 2}
    assert s3._resolve_mapping_literals(ambig_mapping, ambig_var_info, 2, horizon=2) == {"A": 4, "B": 5}

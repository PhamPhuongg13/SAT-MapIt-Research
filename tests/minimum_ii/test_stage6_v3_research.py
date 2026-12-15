"""Correctness, projection-equivalence, and soundness tests for R7-R10 & Research V3."""

from pysat.solvers import Solver

from src.cgra_domain_stage6 import build_sparse_placements, tight_offset_time_domains
from src.cgra_encoding_stage6 import _iter_c1_stream, _iter_c2_stream, iter_factorized_c3_clauses
from src.cgra_fixed_ii_verified import decode_mapping
from src.cgra_min_ii_verified import solve_minimum_ii
from src.cgra_physical_stage6 import torus_connections
from src.cgra_v3_research import (
    extract_certified_ra_core_cut,
    hall_matching_resource_check,
    iter_interval_factorized_c3_clauses,
    select_v3_policy,
    solve_v3_adaptive_min_ii,
)
from src.fixed_ii_reference import validate_mapping
from src.register_allocator_verified import (
    STATUS_PROVEN_FEASIBLE,
    STATUS_PROVEN_INFEASIBLE,
    STATUS_TIMEOUT,
    STATUS_UNKNOWN,
    register_allocation,
)


def test_r7_hall_matching_detects_local_bottleneck():
    # 3 nodes A,B,C, but at II=2 on 1 PE {0: set()} only 2 slots (0,0) and (0,1) exist -> Hall failure!
    nodes = ("A", "B", "C")
    edges = (("A", "B", 0),)
    conns = {0: set()}
    domains, horizon, _ = tight_offset_time_domains(nodes, edges, 2)
    sparse = build_sparse_placements(nodes, domains, conns, 2, horizon)
    hall = hall_matching_resource_check(sparse["placements"], sparse["var_info"], nodes)
    assert hall["feasible"] is False
    assert hall["matching_size"] == 2
    assert hall["required"] == 3
    assert len(hall["hall_witness"]["deficient_nodes"]) > len(hall["hall_witness"]["neighbor_slots"])


def test_r8_interval_factorized_c3_exact_primary_projection():
    conns = torus_connections(2, 2)
    nodes = ("A", "B", "C", "D")
    edges = (("A", "B", 0), ("B", "C", 0), ("A", "C", 0), ("C", "D", 0))
    for ii in (3, 4, 5):
        domains, horizon, _ = tight_offset_time_domains(nodes, edges, ii)
        sparse = build_sparse_placements(nodes, domains, conns, ii, horizon)
        pl, vi = sparse["placements"], sparse["var_info"]

        def _all_primary_models(use_interval):
            with Solver(name="g3") as s:
                nxt = max(vi) + 1
                c1s, c2s, c3s = {}, {}, {}
                for cl in _iter_c1_stream(pl, nxt, "hybrid", 6, c1s):
                    s.add_clause(cl)
                nxt = c1s["next_var"]
                for cl in _iter_c2_stream(pl, vi, nxt, "hybrid", 6, c2s):
                    s.add_clause(cl)
                nxt = c2s["next_var"]
                fn = iter_interval_factorized_c3_clauses if use_interval else iter_factorized_c3_clauses
                for cl in fn(pl, vi, edges, conns, ii, nxt, stats=c3s):
                    s.add_clause(cl)
                prim_sets = set()
                pvars = set(vi)
                while s.solve():
                    m = s.get_model()
                    chosen = tuple(sorted(l for l in m if l > 0 and l in pvars))
                    prim_sets.add(chosen)
                    s.add_clause([-l for l in chosen])
                return prim_sets

        assert _all_primary_models(False) == _all_primary_models(True)


def test_r9_certified_ra_core_cut_soundness_and_no_cut_on_timeout():
    nodes = ("A", "B", "C", "D")
    edges = (("A", "B", 0), ("B", "C", 0), ("C", "D", 0), ("A", "D", 0))
    conns = {0: set()}
    ii = 4
    domains, horizon, _ = tight_offset_time_domains(nodes, edges, ii)
    sparse = build_sparse_placements(nodes, domains, conns, ii, horizon)
    pl, vi = sparse["placements"], sparse["var_info"]

    # Force a valid mapping on single PE with R=0 where A->D requires IR
    mapping = {"A": (0, 0), "B": (0, 1), "C": (0, 2), "D": (0, 3)}
    assert validate_mapping(nodes, edges, conns, ii, mapping)[0]
    folded = {n: (pe, (t - horizon) % ii, (horizon - 1 - t) // ii) for n, (pe, t) in mapping.items()}
    alloc = register_allocation(folded, edges, ii, 0, nodes=nodes, connections=conns)
    assert alloc["status"] == STATUS_PROVEN_INFEASIBLE
    cut = extract_certified_ra_core_cut(mapping, vi, edges, ii, 0, alloc, horizon=horizon)
    from src.cgra_search_stage6 import extract_ra_conflict_clause
    g05_cut = extract_ra_conflict_clause(mapping, vi, edges, ii, alloc, horizon=horizon)
    assert cut is not None and len(cut) >= 2 and cut == g05_cut

    # Timeout/unknown/feasible/unproven must NEVER emit a cut
    assert extract_certified_ra_core_cut(
        mapping, vi, edges, ii, 0, {"status": STATUS_TIMEOUT, "proven_infeasible": False}, horizon=horizon
    ) is None
    assert extract_certified_ra_core_cut(
        mapping, vi, edges, ii, 0, {"status": "UNKNOWN", "proven_infeasible": False}, horizon=horizon
    ) is None
    assert extract_certified_ra_core_cut(
        mapping, vi, edges, ii, 0, {"status": "PROVEN_FEASIBLE", "proven_infeasible": False}, horizon=horizon
    ) is None
    assert extract_certified_ra_core_cut(
        mapping, vi, edges, ii, 0, {"status": STATUS_PROVEN_INFEASIBLE, "proven_infeasible": False}, horizon=horizon
    ) is None


def test_r10_v3_adaptive_min_ii_parity_and_trace():
    conns = torus_connections(2, 2)
    nodes = ("A", "B", "C", "D")
    edges = (("A", "B", 0), ("B", "C", 0), ("A", "C", 0), ("C", "D", 1))
    for r in (None, 0, 2):
        v3 = solve_v3_adaptive_min_ii(nodes, edges, conns, register_count=r, min_ii=1, max_ii=6)
        assert v3["status"] == STATUS_PROVEN_FEASIBLE
        assert v3["runtime_feature_trace"]["certified_lb_calls"] == 1
        assert v3["runtime_feature_trace"]["hall_checks"] >= 1
        assert v3["minimum_ii"] in v3["runtime_feature_trace"]["policy_decisions"]
        if r is not None:
            ref = solve_minimum_ii(nodes, edges, conns, r, max_II=6)
            assert v3["minimum_ii"] == ref["minimum_ii"]
        assert validate_mapping(nodes, edges, conns, v3["minimum_ii"], v3["mapping"])[0]

    # Verify policy switches to lazy_cegar when threshold exceeded
    p_eager = select_v3_policy({"estimated_preservation": 10_000, "estimated_pairs": 1_000})
    p_lazy = select_v3_policy({"estimated_preservation": 3_000_000, "estimated_pairs": 600_000})
    assert p_eager["use_lazy"] is False
    assert p_lazy["use_lazy"] is True


def test_forced_policies_execute_exactly_and_agree_on_ii():
    conns = torus_connections(2, 2)
    nodes = ("A", "B", "C", "D", "E")
    edges = (("A", "B", 0), ("B", "C", 0), ("A", "C", 0), ("C", "D", 0), ("D", "E", 0), ("E", "A", 1))
    expect = {
        "always_eager": ("factorized_streaming", "factorized"),
        "always_lazy": ("lazy_cegar", "lazy_pairwise_plus_cegar"),
        "eager_interval": ("interval_streaming", "interval_factorized"),
    }
    iis = set()
    for pol, (mode, gen) in expect.items():
        # huge threshold must NOT matter for forced policies; tiny one must not either
        for thr in (0, 10**12):
            r = solve_v3_adaptive_min_ii(nodes, edges, conns, register_count=None, min_ii=1, max_ii=8,
                                         policy_override=pol, cegar_lit_threshold=thr)
            assert r["status"] == STATUS_PROVEN_FEASIBLE
            tr = r["runtime_feature_trace"]
            assert tr["policy_override"] == pol
            assert set(tr["policy_decisions"].values()) == {mode}
            assert set(tr["c3_generators"].values()) == {gen}
            iis.add(r["minimum_ii"])
    assert len(iis) == 1
    import pytest
    with pytest.raises(ValueError):
        solve_v3_adaptive_min_ii(nodes, edges, conns, policy_override="bogus")

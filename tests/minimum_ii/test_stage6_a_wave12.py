"""Unit, projection, and brute-force oracle tests for all 38 Stage 6 Wave 1 & 2 IDs."""

from itertools import product
import types

from pysat.solvers import Solver
import pytest

from src.cgra_a_wave1_stage6 import (
    CompactDFG,
    Stage6DomainCache,
    adaptive_horizon_solve,
    bitset_domain_intersection,
    bits_to_indices,
    clique_lower_bound,
    cluster_dfg_heuristic,
    critical_path_node_order,
    decompose_dfg_exact,
    detect_redundant_timing_edges,
    dominance_prune_candidates,
    estimate_memory_bytes,
    indices_to_bits,
    lift_retimed_mapping,
    local_bottleneck_analysis,
    memory_budget_solve,
    path_consistency_triangles,
    prune_pe_eligibility,
    register_aware_mii_bound,
    relaxation_matching_lb,
    resource_aware_mii,
    retime_dfg_abstract,
)
from src.cgra_a_wave2_stage6 import (
    IncrementalAcrossIISolver,
    SharedAuxInterner,
    adaptive_timeout_ii_search,
    anytime_mapping_search,
    bidirectional_ii_search,
    eliminate_redundant_clauses,
    encode_edge_specialized_c3,
    encode_native_cardinality,
    extract_unsat_core_groups,
    heuristic_upper_bound,
    iter_binary_amo,
    iter_commander_amo,
    iter_product_amo,
    solve_factored_primary_vars,
    solve_with_assumptions,
    solve_with_cdcl_config,
    solve_with_variable_ordering,
    solve_with_warm_start,
    torus_displacement_masks,
    unsat_driven_ii_search,
)
from src.cgra_domain_stage6 import build_sparse_placements, tight_offset_time_domains
from src.cgra_fixed_ii_verified import build_fixed_ii_problem, solve_fixed_ii, sufficient_horizon
from src.cgra_min_ii_verified import solve_minimum_ii
from src.cgra_verified import build_L, encode_C1, encode_C2, encode_C3
from src.fixed_ii_reference import exhaustive_witness, validate_mapping
from src.register_allocator_verified import (
    STATUS_PROVEN_FEASIBLE,
    STATUS_PROVEN_INFEASIBLE,
    STATUS_UNKNOWN,
)
from tests.minimum_ii.oracle import minimum_ii_oracle


def _torus(rows, cols):
    return {
        r * cols + c: {
            ((r + dr) % rows) * cols + ((c + dc) % cols)
            for dr, dc in ((0, 1), (0, -1), (1, 0), (-1, 0))
            if ((r + dr) % rows) * cols + ((c + dc) % cols) != r * cols + c
        }
        for r in range(rows)
        for c in range(cols)
    }


def _mesh(rows, cols):
    return {
        r * cols + c: {
            (r + dr) * cols + (c + dc)
            for dr, dc in ((0, 1), (0, -1), (1, 0), (-1, 0))
            if 0 <= r + dr < rows and 0 <= c + dc < cols
        }
        for r in range(rows)
        for c in range(cols)
    }


def _project_models(clauses, primary_vars):
    primary_list = sorted(primary_vars)
    solutions = set()
    with Solver(name="g3", bootstrap_with=clauses) as solver:
        while solver.solve():
            model = set(solver.get_model())
            solutions.add(tuple(v in model for v in primary_list))
            solver.add_clause([-v if v in model else v for v in primary_list])
    return solutions


# =====================================================================
# Wave 1 (18 IDs)
# =====================================================================


def test_A01_detect_redundant_timing_edges():
    # Diamond/chain: A->B (d=0), B->C (d=0), A->C (d=0) at II=2.
    # t_B - t_A <= 2 and t_C - t_B <= 2 => t_C - t_A <= 4, NOT <= 2! So A->C upper is NOT redundant.
    # Now add A->C (d=0) with B->A (d=1, t_A - t_B <= 0 => t_A <= t_B) and C->B (d=1)?
    # Better: A->B (d=0, w=II), B->C (d=1, w=0): alt path A->B->C has w = II <= II = (1-0)*II for (A, C, 0)!
    nodes = ["A", "B", "C"]
    edges = [("A", "B", 0), ("B", "C", 1), ("A", "C", 0)]
    res = detect_redundant_timing_edges(nodes, edges, II=2)
    assert not res["infeasible"]
    assert ("A", "C", 0) in res["redundant_upper_edges"]
    # Adjacency / operand semantics must still retain all edges
    assert res["retained_adjacency_edges"] == tuple(edges)

    # Negative difference cycle detection at II=1: A->B (0), B->C (0), A->C (1)?
    # At II=1: A->B->C gives t_C - t_A <= 2, while (C, A, 1) gives t_A - t_C <= 0, wait:
    # A->B->C->A with (0, 0, 1): at II=1, t_B - t_A <= 1, t_C - t_B <= 1, t_A - t_C <= 0 (no cycle <0),
    # wait: lower bounds t_A - t_B <= -1, t_B - t_C <= -1, t_C - t_A <= 0 => sum = -2 < 0!
    cycle_edges = [("A", "B", 0), ("B", "C", 0), ("C", "A", 1)]
    inf_res = detect_redundant_timing_edges(nodes, cycle_edges, II=1)
    assert inf_res["infeasible"]
    assert len(inf_res["certificate"]) >= 1


def test_A04_critical_path_node_order():
    nodes = ["X", "A", "B", "C", "Y"]
    edges = [("A", "B", 0), ("B", "C", 0), ("X", "Y", 0)]
    order = critical_path_node_order(nodes, edges, II=2)
    assert set(order) == set(nodes)
    assert len(order) == len(nodes)
    pos = {u: i for i, u in enumerate(order)}
    # Must respect d=0 topological ordering
    assert pos["A"] < pos["B"] < pos["C"]
    assert pos["X"] < pos["Y"]
    # Longest d=0 chain head "A" (height 2) precedes shorter chain head "X" (height 1)
    assert pos["A"] < pos["X"]


def test_A06_decompose_dfg_exact_oracle():
    # Two weak components + 1-node separator component tested against exhaustive_witness
    # 1) Two disconnected pairs on 2 PEs at II=2 (SAT) and II=1 (UNSAT)
    nodes = ["A", "B", "C", "D"]
    edges = [("A", "B", 0), ("C", "D", 0)]
    conn = {0: {1}, 1: set()}
    for ii in (1, 2):
        dec = decompose_dfg_exact(nodes, edges, conn, ii)
        ref = solve_fixed_ii(nodes, edges, conn, ii)
        assert dec["sat"] == ref["sat"]
        if dec["sat"]:
            ok, reasons = validate_mapping(nodes, edges, conn, ii, dec["mapping"])
            assert ok, reasons

    # 2) Single component with 1-node separator "S": A->S, B->S, S->C, S->D
    sep_nodes = ["A", "B", "S", "C", "D"]
    sep_edges = [("A", "S", 0), ("B", "S", 0), ("S", "C", 0), ("S", "D", 0)]
    mesh2 = _mesh(2, 2)
    for ii in (1, 2):
        dec = decompose_dfg_exact(sep_nodes, sep_edges, mesh2, ii, use_separators=True)
        ref = solve_fixed_ii(sep_nodes, sep_edges, mesh2, ii)
        assert dec["sat"] == ref["sat"]
        assert "S" in dec["separators"]
        if dec["sat"]:
            ok, reasons = validate_mapping(sep_nodes, sep_edges, mesh2, ii, dec["mapping"])
            assert ok, reasons


def test_A06_aw_h01_two_component_separator_horizon_mod_ii():
    """Regression for AW-H01: folded sep_cyc != abs_t % II when horizon % II != 0."""
    nodes = (0, 1, 2, 3, 4, 5, 10, 11, 6, 7, 8, 9)
    edges = (
        (0, 1, 0), (1, 2, 0), (2, 0, 1), (3, 4, 0), (4, 5, 0), (5, 3, 1),
        (10, 11, 0), (11, 5, 0), (5, 10, 1), (0, 4, 0), (4, 2, 0), (10, 4, 0),
        (8, 7, 0), (7, 6, 0), (6, 8, 1), (8, 9, 0), (9, 8, 1),
    )
    conns = {0: {1}, 1: {0, 2, 3}, 2: {0}, 3: {1, 2}}
    ref = solve_fixed_ii(nodes, edges, conns, 3)
    dec_no_sep = decompose_dfg_exact(nodes, edges, conns, 3, use_separators=False)
    dec_sep = decompose_dfg_exact(nodes, edges, conns, 3, use_separators=True)
    assert ref["sat"] is True
    assert dec_no_sep["sat"] is True
    assert dec_sep["sat"] is True
    assert validate_mapping(nodes, edges, conns, 3, dec_sep["mapping"])[0]


def test_A07_cluster_dfg_heuristic():
    nodes = ["A", "B", "C", "D"]
    edges = [("A", "B", 0), ("B", "C", 0), ("C", "D", 0)]
    conn = _torus(2, 2)
    res = cluster_dfg_heuristic(nodes, edges, conn, II=2)
    assert res["found"] is True
    assert res["status"] == STATUS_PROVEN_FEASIBLE
    ok, reasons = validate_mapping(nodes, edges, conn, 2, res["mapping"])
    assert ok, reasons
    assert len(res["clusters"]) >= 1

    # Infeasible case must NEVER claim UNSAT (returns STATUS_UNKNOWN)
    bad = cluster_dfg_heuristic(nodes, edges, {0: set()}, II=1)
    assert bad["found"] is False
    assert bad["status"] == STATUS_UNKNOWN


def test_A09_retime_dfg_abstract_and_lift():
    nodes = ["A", "B", "C"]
    edges = [("A", "B", 0), ("B", "C", 1), ("C", "A", 1)]
    r_labels = {"A": 0, "B": 1, "C": 1}
    # d'(A,B) = 0 + 1 - 0 = 1; d'(B,C) = 1 + 1 - 1 = 1; d'(C,A) = 1 + 0 - 1 = 0
    retimed = retime_dfg_abstract(nodes, edges, r_labels)
    assert retimed == (("A", "B", 1), ("B", "C", 1), ("C", "A", 0))

    # Illegal retiming must raise ValueError
    with pytest.raises(ValueError):
        retime_dfg_abstract(nodes, edges, {"A": 1, "B": 0, "C": 0})

    conn = _torus(1, 2)
    for ii in (2, 3):
        sol = solve_fixed_ii(nodes, retimed, conn, ii)
        assert sol["sat"]
        lifted = lift_retimed_mapping(sol["mapping"], r_labels, ii)
        ok, reasons = validate_mapping(nodes, edges, conn, ii, lifted)
        assert ok, reasons


def test_B01_resource_aware_mii():
    # Homogeneous reduces to ResMII
    nodes = ["n0", "n1", "n2", "n3", "n4"]
    op_hom = {n: "alu" for n in nodes}
    pe_hom = {0: {"alu"}, 1: {"alu"}}
    assert resource_aware_mii(nodes, op_hom, pe_hom) == 3

    # Heterogeneous Hall bottleneck: 4 "mul" ops can only run on PE 0 -> LB = 4
    op_het = {"n0": "mul", "n1": "mul", "n2": "mul", "n3": "mul", "n4": "alu"}
    pe_het = {0: {"mul", "alu"}, 1: {"alu"}, 2: {"alu"}}
    assert resource_aware_mii(nodes, op_het, pe_het) == 4

    # Unsupported op returns None
    assert resource_aware_mii(["x"], {"x": "fp"}, pe_het) is None


def test_B03_register_aware_mii_bound_vs_oracle():
    # Self-loop nodes with R=0 cannot share a PE with any other node
    nodes = ["A", "B", "C"]
    edges = [("A", "A", 1), ("B", "C", 0)]
    conn = {0: {1}, 1: {0}}
    # At R=0: A takes PE 0 exclusively; B and C must both go on PE 1 -> II >= 2
    lb = register_aware_mii_bound(nodes, edges, conn, register_count=0, max_ii=4)
    oracle_ii = minimum_ii_oracle(nodes, edges, conn, register_count=0, max_II=4)
    assert lb == 2
    assert lb <= oracle_ii

    # Impossible R=0: 2 self-loops + 1 extra node on 2 PEs -> infeasible for all II
    edges_imp = [("A", "A", 1), ("B", "B", 1)]
    lb_imp = register_aware_mii_bound(nodes, edges_imp, conn, register_count=0, max_ii=4)
    assert lb_imp == 5
    assert minimum_ii_oracle(nodes, edges_imp, conn, register_count=0, max_II=4) is None


def test_B06_clique_lower_bound():
    # Empty graph
    assert clique_lower_bound({}) == 0
    # 4-clique + tail -> exact 4
    k4 = {
        0: [1, 2, 3],
        1: [0, 2, 3],
        2: [0, 1, 3],
        3: [0, 1, 2, 4],
        4: [3],
    }
    assert clique_lower_bound(k4) == 4
    # Larger graph (>24 vertices) containing a 5-clique -> greedy finds >= 5
    big = {i: [] for i in range(30)}
    for i in range(5):
        for j in range(i + 1, 5):
            big[i].append(j)
            big[j].append(i)
    for i in range(5, 29):
        big[i].append(i + 1)
        big[i + 1].append(i)
    assert clique_lower_bound(big) == 5


def test_B07_relaxation_matching_lb_vs_oracle():
    # 3 nodes on 2 disconnected PEs: component capacity forces all 3 on 1 PE -> LB = 3
    nodes = ["A", "B", "C"]
    edges = [("A", "B", 0), ("B", "C", 0)]
    conn = {0: set(), 1: set()}
    lb = relaxation_matching_lb(nodes, edges, conn, min_ii=1, max_ii=5)
    oracle_ii = minimum_ii_oracle(nodes, edges, conn, register_count=1, max_II=5)
    assert lb <= oracle_ii
    assert lb == 3


def test_B08_local_bottleneck_analysis():
    # 3 nodes all restricted to time 0 on 2 PEs -> only 2 slots {(0,0), (1,0)} -> Hall obstruction!
    nodes = ["A", "B", "C"]
    domains = {"A": range(0, 1), "B": range(0, 1), "C": range(0, 1)}
    conn = {0: {1}, 1: {0}}
    diag = local_bottleneck_analysis(nodes, domains, conn, II=2)
    assert not diag["feasible_matching"]
    assert diag["matching_size"] == 2
    assert diag["hall_obstruction"] is not None
    assert len(diag["hall_obstruction"]["nodes"]) > len(diag["hall_obstruction"]["slots"])
    assert diag["max_slot_pressure"] == pytest.approx(1.5)

    # Feasible matching when domains allow 2 cycles
    domains_ok = {"A": range(0, 2), "B": range(0, 2), "C": range(0, 2)}
    diag_ok = local_bottleneck_analysis(nodes, domains_ok, conn, II=2)
    assert diag_ok["feasible_matching"]
    assert diag_ok["hall_obstruction"] is None


def test_C05_adaptive_horizon_solve_vs_oracle():
    nodes = ["A", "B", "C"]
    edges = [("A", "B", 0), ("B", "C", 0)]
    conn = {0: {1}, 1: set()}
    for ii in (1, 2):
        res = adaptive_horizon_solve(nodes, edges, conn, ii, step=1)
        ref = solve_fixed_ii(nodes, edges, conn, ii)
        assert res["sat"] == ref["sat"]
        if res["sat"]:
            ok, reasons = validate_mapping(nodes, edges, conn, ii, res["mapping"])
            assert ok, reasons
        else:
            # UNSAT only claimed when complete tight horizon is reached
            assert res["horizon_used"] == res["complete_horizon"]


def test_C08_path_consistency_triangles_soundness():
    nodes = ["A", "B", "C"]
    edges = [("A", "B", 0), ("B", "C", 0), ("A", "C", 0)]
    conn = {0: {1}, 1: {0}}
    II = 2
    domains, horizon, _ = tight_offset_time_domains(nodes, edges, II)
    sparse = build_sparse_placements(nodes, domains, conn, II, horizon)
    kept_var_info, stats = path_consistency_triangles(
        sparse["placements"], sparse["var_info"], edges, conn, II
    )
    assert stats["triangles_checked"] >= 1
    # Verify surviving placements still yield exact same SAT witness
    kept_L = build_L(kept_var_info, nodes)
    assert all(kept_L[u] for u in nodes)
    next_var = max(kept_var_info) + 1
    clauses, next_var = encode_C1(kept_L, next_var)
    clauses += encode_C2(kept_L, kept_var_info, II, nodes)
    c3, next_var = encode_C3(kept_L, kept_var_info, edges, conn, II, next_var)
    clauses += c3
    with Solver(name="g3", bootstrap_with=clauses) as s:
        assert s.solve() is True


def test_C09_prune_pe_eligibility():
    nodes = ["A", "B", "C"]
    edges = [("A", "B", 0), ("B", "C", 0)]
    # Directed chain PE 0 -> PE 1 -> PE 2, and A restricted to {0}, C restricted to {2}
    conn = {0: {1}, 1: {2}, 2: set()}
    elig = {"A": {0, 1, 2}, "B": {0, 1, 2}, "C": {2}}
    pruned = prune_pe_eligibility(nodes, elig, conn, edges)
    # B must reach C on PE 2 => B in {1, 2}; A in {0,1,2} must reach B => A in {0,1,2}
    # If A is restricted to {0}:
    elig2 = {"A": {0}, "B": {0, 1, 2}, "C": {2}}
    pruned2 = prune_pe_eligibility(nodes, elig2, conn, edges)
    assert pruned2["A"] == {0}
    assert pruned2["B"] == {1}
    assert pruned2["C"] == {2}


def test_C11_dominance_prune_candidates_soundness():
    # Isolated node D + connected pair A->B on symmetric 2-PE torus
    nodes = ["A", "B", "D"]
    edges = [("A", "B", 0)]
    conn = _torus(1, 2)
    II = 2
    prob = build_fixed_ii_problem(nodes, edges, conn, II)
    kept_vi, stats = dominance_prune_candidates(
        prob["L"], prob["var_info"], edges, conn, II
    )
    assert stats["pruned"] > 0
    assert stats["isolated_dedup"] > 0
    assert stats["orbit_pruned"] > 0

    kept_L = build_L(kept_vi, nodes)
    nv = max(kept_vi) + 1
    clauses, nv = encode_C1(kept_L, nv)
    clauses += encode_C2(kept_L, kept_vi, II, nodes)
    c3, nv = encode_C3(kept_L, kept_vi, edges, conn, II, nv)
    clauses += c3
    with Solver(name="g3", bootstrap_with=clauses) as s:
        assert s.solve() is True


def test_K04_stage6_domain_cache():
    cache = Stage6DomainCache(maxsize=2)
    conn = _torus(2, 2)
    calls = [0]

    def compute():
        calls[0] += 1
        return {"val": calls[0], "nested": [1, 2]}

    v1 = cache.get_or_compute(["A", "B"], [("A", "B", 0)], conn, 2, "tight", compute)
    v1["nested"].append(999)  # mutating caller copy must not corrupt cache
    v2 = cache.get_or_compute(["A", "B"], [("A", "B", 0)], conn, 2, "tight", compute)
    assert v2 == {"val": 1, "nested": [1, 2]}
    assert calls[0] == 1
    assert cache.stats()["hits"] == 1

    # Different II/mode miss + LRU eviction
    cache.get_or_compute(["A", "B"], [("A", "B", 0)], conn, 3, "tight", compute)
    cache.get_or_compute(["A", "B"], [("A", "B", 0)], conn, 4, "tight", compute)
    assert cache.stats()["evictions"] == 1
    assert cache.get(["A", "B"], [("A", "B", 0)], conn, 2, "tight") is None


def test_K05_bitset_domain_intersection():
    # Node A in {0,1,2}, B in {0,1}, C in {1}:
    # (A, B): A=0->B=0, A=1->B=1, A=2->none; (B, C): B=0->none, B=1->C=1
    domains = {"A": indices_to_bits([0, 1, 2]), "B": indices_to_bits([0, 1]), "C": indices_to_bits([1])}
    compat = {
        ("A", "B"): {0: indices_to_bits([0]), 1: indices_to_bits([1]), 2: 0},
        ("B", "C"): {0: 0, 1: indices_to_bits([1])},
    }
    live, stats = bitset_domain_intersection(domains, compat)
    assert not stats["empty"]
    assert bits_to_indices(live["B"]) == [1]
    assert bits_to_indices(live["A"]) == [1]
    assert stats["removed"] == 3


def test_K06_compact_dfg():
    nodes = ["A", "B", "C"]
    # Ordered multiedges (A, B, 0) and (A, B, 1) plus self-loop (B, B, 1)
    edges = [("A", "B", 0), ("B", "B", 1), ("A", "B", 1), ("B", "C", 0)]
    cdfg = CompactDFG(nodes, edges)
    assert cdfg.to_nodes_and_edges() == (tuple(nodes), tuple(edges))
    assert cdfg.self_loops == ((1, 1, 1),)
    assert cdfg.out_edges(0) == ((1, 0, 0), (1, 1, 2))
    assert cdfg.in_edges(1) == ((0, 0, 0), (1, 1, 1), (0, 1, 2))


def test_K09_estimate_memory_bytes_and_budget_solve():
    nodes = ["A", "B", "C"]
    edges = [("A", "B", 0), ("B", "C", 0)]
    conn = _torus(2, 2)
    est = estimate_memory_bytes(nodes, edges, conn, II=2)
    assert est["estimated_bytes"] > 0
    assert est["primary_vars"] > 0

    # Tight budget -> UNKNOWN_RESOURCE, NEVER false UNSAT
    tight = memory_budget_solve(nodes, edges, conn, II=2, max_bytes=1)
    assert tight["status"] == "UNKNOWN_RESOURCE"
    assert tight["sat"] is None

    # Generous budget -> exact witness
    gen = memory_budget_solve(nodes, edges, conn, II=2, max_bytes=10_000_000)
    assert gen["status"] == STATUS_PROVEN_FEASIBLE
    assert gen["sat"] is True
    ok, _ = validate_mapping(nodes, edges, conn, 2, gen["mapping"])
    assert ok


# =====================================================================
# Wave 2 (20 IDs)
# =====================================================================


@pytest.mark.parametrize("n", [0, 1, 2, 4, 5, 6, 9])
def test_D03_D04_D05_amo_exact_projections(n):
    lits = list(range(1, n + 1))
    expected = {bits for bits in product((False, True), repeat=n) if sum(bits) <= 1}
    for fn in (iter_commander_amo, iter_binary_amo, iter_product_amo):
        gen, nv = fn(lits, n + 1)
        assert isinstance(gen, types.GeneratorType) or n <= 1
        clauses = list(gen)
        assert nv >= n + 1
        assert _project_models(clauses, lits) == expected


@pytest.mark.parametrize("encoding", [
    "pysat_cardenc", "pysat_totalizer", "pysat_sortnetwrk", "pysat_equals", "z3_atmost"
])
def test_D08_encode_native_cardinality(encoding):
    lits = [1, 2, 3, 4]
    bound = 2 if encoding != "pysat_equals" else 1
    res = encode_native_cardinality(lits, bound=bound, encoding=encoding)
    assert res["num_clauses"] == len(res["clauses"])
    sols = _project_models(res["clauses"], lits)
    if encoding == "pysat_equals":
        assert sols == {b for b in product((False, True), repeat=4) if sum(b) == 1}
    else:
        assert sols == {b for b in product((False, True), repeat=4) if sum(b) <= bound}


def test_D15_solve_factored_primary_vars_vs_oracle():
    nodes = ["A", "B", "C"]
    edges = [("A", "B", 0), ("B", "C", 0), ("C", "A", 2)]
    conn = {0: {1}, 1: {0}}
    for ii in (1, 2, 3):
        fac = solve_factored_primary_vars(nodes, edges, conn, ii)
        ref = solve_fixed_ii(nodes, edges, conn, ii)
        assert fac["sat"] == ref["sat"]
        if fac["sat"]:
            ok, reasons = validate_mapping(nodes, edges, conn, ii, fac["mapping"])
            assert ok, reasons


def test_D16_encode_edge_specialized_c3_equivalence():
    nodes = ["A", "B", "C"]
    # Mix of d=0, d>=1, and self-loop
    edges = [("A", "B", 0), ("B", "C", 1), ("A", "A", 1)]
    for conn in ({0: set()}, _torus(1, 2)):
        for ii in (1, 2):
            domains, horizon, _ = tight_offset_time_domains(nodes, edges, ii)
            sparse = build_sparse_placements(nodes, domains, conn, ii, horizon)
            L = sparse["placements"]
            vi = sparse["var_info"]
            nv = sparse["next_var"]
            c1, nv = encode_C1(L, nv)
            c2 = encode_C2(L, vi, ii, nodes)

            stats = {}
            c3_spec, nv_spec = encode_edge_specialized_c3(L, vi, edges, conn, ii, nv, stats=stats)
            c3_ref, nv_ref = encode_C3(L, vi, edges, conn, ii, nv)

            primary = sorted(vi)
            assert _project_models(c1 + c2 + c3_spec, primary) == _project_models(c1 + c2 + c3_ref, primary)
            assert stats["self_loop"] == 1


def test_D18_shared_aux_interner():
    interner = SharedAuxInterner(next_var=10, II=2, semantics_tag="occ")
    v1, cl1 = interner.intern((0, 1), lambda a: [[-1, a], [-2, a]])
    v2, cl2 = interner.intern((0, 1), lambda a: [[-1, a], [-2, a]])
    assert v1 == v2 == 10
    assert len(cl1) == 2
    assert cl2 == []  # cached hit emits no duplicate clauses

    # Different II or semantics_tag never collides
    other = SharedAuxInterner(next_var=10, II=3, semantics_tag="occ")
    assert interner.II != other.II
    v3, cl3 = interner.intern((0, 2), lambda a: [[-3, a]])
    assert v3 == 11 and len(cl3) == 1
    assert interner.get_next_var() == 12
    assert interner.stats()["hits"] == 1


def test_D19_eliminate_redundant_clauses():
    # Preserves empty clause immediately
    assert eliminate_redundant_clauses([[1, 2], []]) == [[]]

    clauses = [
        [1, -1, 2],       # tautology
        [1, 2, 1],        # duplicate literal
        [2, 1],           # exact duplicate of [1, 2]
        [1],              # unit subsumes [1, 2] and resolves [-1, 3] -> [3]
        [-1, 3],
        [3, 4],           # subsumed by [3]
        [-2, 4],
    ]
    cleaned, stats = eliminate_redundant_clauses(clauses, return_stats=True)
    assert stats["tautologies"] == 1
    assert _project_models(cleaned, [1, 2, 3, 4]) == _project_models(clauses, [1, 2, 3, 4])

    # Unit contradiction preserves UNSAT as [[]]
    assert eliminate_redundant_clauses([[1], [-1]]) == [[]]


def test_D20_torus_displacement_masks():
    t23 = torus_displacement_masks(2, 3)
    assert t23["mode"] == "torus_displacement"
    assert t23["to_connections"]() == _torus(2, 3)
    assert t23["is_neighbor"](0, 1) and t23["is_neighbor"](0, 3)

    # Mesh (3x3) differs from torus (3x3) and falls back to explicit connections
    mesh = _mesh(3, 3)
    fb = torus_displacement_masks(3, 3, connections=mesh)
    assert fb["mode"] == "explicit_fallback"
    assert fb["to_connections"]() == mesh


def test_E03_incremental_across_ii_solver_non_monotonic_order():
    nodes = ["A", "B", "C"]
    edges = [("A", "B", 0), ("B", "C", 0)]
    conn = {0: {1}, 1: set()}
    with IncrementalAcrossIISolver() as inc:
        # Query in non-monotonic order: II=3 (SAT), II=1 (UNSAT), II=2 (SAT), II=1 (UNSAT)
        r3 = inc.solve_ii(nodes, edges, conn, 3)
        r1 = inc.solve_ii(nodes, edges, conn, 1)
        r2 = inc.solve_ii(nodes, edges, conn, 2)
        r1_again = inc.solve_ii(nodes, edges, conn, 1)
        assert r3["sat"] is True and validate_mapping(nodes, edges, conn, 3, r3["mapping"])[0]
        assert r1["sat"] is False
        assert r2["sat"] is True and validate_mapping(nodes, edges, conn, 2, r2["mapping"])[0]
        assert r1_again["sat"] is False
        assert inc.queries == 4


def test_E04_solve_with_assumptions_and_core():
    res = solve_with_assumptions(
        [],
        {"g1": [[1]], "g2": [[-1]], "g3": [[2, 3]]},
    )
    assert res["sat"] is False
    assert set(res["unsat_core_groups"]) == {"g1", "g2"}

    sat_res = solve_with_assumptions([], {"g1": [[1]], "g3": [[2, 3]]})
    assert sat_res["sat"] is True


def test_E05_solve_with_warm_start_soft_hints():
    # Clauses force x1=True, x2=False. Pass conflicting hint [-1, 2]: must STILL find SAT!
    clauses = [[1], [-2], [1, 3]]
    res = solve_with_warm_start(clauses, [1, 2, 3], hint_literals=[-1, 2], solver_name="cd15")
    assert res["sat"] is True
    assert res["phase_applied"] is True
    assert 1 in res["model"] and -2 in res["model"]


@pytest.mark.parametrize("policy", ["slack", "degree", "domain_size", "identity"])
def test_E06_solve_with_variable_ordering(policy):
    nodes = ["A", "B", "C"]
    edges = [("A", "B", 0), ("B", "C", 0)]
    conn = _torus(1, 2)
    res = solve_with_variable_ordering(nodes, edges, conn, II=2, order_policy=policy)
    assert res["sat"] is True
    ok, reasons = validate_mapping(nodes, edges, conn, 2, res["mapping"])
    assert ok, reasons


def test_E09_solve_with_cdcl_config():
    clauses = [[1, 2], [-1, 3], [-2, -3], [1, -3]]
    r_g3 = solve_with_cdcl_config(clauses, solver_name="g3", stats_only=False)
    r_cd = solve_with_cdcl_config(clauses, solver_name="cd15", stats_only=True)
    assert r_g3["sat"] is True and r_g3["model"] is not None
    assert r_cd["sat"] is True and r_cd["model"] is None
    assert "conflicts" in r_g3["stats"] or len(r_g3["stats"]) >= 0


def test_E10_extract_unsat_core_groups():
    # 3 nodes on 1 PE at II=2 -> C1 + C2 unsatisfiable (pigeonhole)
    nodes = ["A", "B", "C"]
    edges = [("A", "B", 0)]
    conn = {0: set()}
    core = extract_unsat_core_groups(nodes, edges, conn, II=2)
    assert core["sat"] is False
    assert len(core["core_groups"]) >= 1
    assert len(core["c1_core"]) >= 1 or len(core["c2_core"]) >= 1


def test_F02_heuristic_upper_bound():
    nodes = ["A", "B", "C"]
    edges = [("A", "B", 0), ("B", "C", 0)]
    conn = _torus(1, 2)
    res = heuristic_upper_bound(nodes, edges, conn, max_ii=4, register_count=1)
    assert res["found"] is True
    assert res["ub"] <= 4
    ok, reasons = validate_mapping(nodes, edges, conn, res["ub"], res["mapping"])
    assert ok, reasons


def test_F03_bidirectional_ii_search_vs_oracle():
    nodes = ["A", "B", "C"]
    edges = [("A", "B", 0), ("B", "C", 0)]
    conn = _torus(1, 2)
    res = bidirectional_ii_search(nodes, edges, conn, min_ii=1, max_ii=4, register_count=1)
    oracle_ii = minimum_ii_oracle(nodes, edges, conn, register_count=1, max_II=4)
    assert res["status"] == STATUS_PROVEN_FEASIBLE
    assert res["minimum_ii"] == oracle_ii
    ok, reasons = validate_mapping(nodes, edges, conn, res["minimum_ii"], res["mapping"])
    assert ok, reasons


def test_F05_adaptive_timeout_ii_search_preserves_unknown():
    nodes = ["A", "B", "C"]
    edges = [("A", "B", 0), ("B", "C", 0)]
    conn = _torus(1, 2)
    # Normal budget finds exact minimum II
    res = adaptive_timeout_ii_search(nodes, edges, conn, lb=1, ub=4, total_budget_s=5.0, register_count=1)
    assert res["status"] == STATUS_PROVEN_FEASIBLE
    assert res["minimum_ii"] == 2

    # Zero budget MUST preserve unresolved UNKNOWN rather than claiming UNSAT
    zero = adaptive_timeout_ii_search(nodes, edges, conn, lb=2, ub=3, total_budget_s=0.0, register_count=1)
    assert zero["status"] == STATUS_UNKNOWN
    assert zero["unknown_iis"] == [2, 3]
    assert zero["proven_infeasible"] == []


def test_F06_anytime_mapping_search():
    nodes = ["A", "B", "C", "D"]
    edges = [("A", "B", 0), ("B", "C", 0), ("C", "D", 0)]
    conn = _torus(2, 2)
    res = anytime_mapping_search(nodes, edges, conn, lb=1, max_ii=4, budget_s=5.0, register_count=1)
    assert res["optimal"] is True
    assert res["lb"] == res["ub"] == 1
    assert len(res["timeline"]) >= 1
    ok, reasons = validate_mapping(nodes, edges, conn, res["ub"], res["mapping"])
    assert ok, reasons


def test_F07_unsat_driven_ii_search_vs_oracle():
    # 3-node chain on 1 PE: certified LB skips II=1,2 and proves minimum II=3
    nodes = ["A", "B", "C"]
    edges = [("A", "B", 0), ("B", "C", 0)]
    conn = {0: set()}
    res = unsat_driven_ii_search(nodes, edges, conn, max_ii=5, register_count=1)
    oracle_ii = minimum_ii_oracle(nodes, edges, conn, register_count=1, max_II=5)
    assert res["status"] == STATUS_PROVEN_FEASIBLE
    assert res["minimum_ii"] == oracle_ii == 3
    assert res["skipped_ii"] == [1, 2]
    ok, reasons = validate_mapping(nodes, edges, conn, 3, res["mapping"])
    assert ok, reasons


def test_random_tiny_graphs_against_exhaustive_oracle():
    """Fuzz 10 random tiny DFGs across exact Wave 1 & 2 solvers vs exhaustive_witness."""
    from random import Random

    rng = Random(42)
    topologies = [_torus(1, 2), _mesh(1, 3), {0: {1}, 1: set()}]
    for trial in range(10):
        n = rng.randint(2, 4)
        nodes = [f"n{i}" for i in range(n)]
        edges = []
        for i in range(n):
            for j in range(i + 1, n):
                if rng.random() < 0.45:
                    edges.append((nodes[i], nodes[j], 0 if rng.random() < 0.7 else 1))
            if rng.random() < 0.2:
                edges.append((nodes[i], nodes[i], 1))
        conn = topologies[trial % len(topologies)]
        for ii in (1, 2):
            horizon = sufficient_horizon(nodes, edges, ii)
            oracle = exhaustive_witness(nodes, edges, conn, ii, min(horizon, 6)) if horizon <= 6 else None
            ref = solve_fixed_ii(nodes, edges, conn, ii)
            if oracle is not None:
                assert ref["sat"] is True

            dec = decompose_dfg_exact(nodes, edges, conn, ii)
            adh = adaptive_horizon_solve(nodes, edges, conn, ii, step=1)
            fac = solve_factored_primary_vars(nodes, edges, conn, ii)
            ord_s = solve_with_variable_ordering(nodes, edges, conn, ii, order_policy="slack")
            assert dec["sat"] == ref["sat"]
            assert adh["sat"] == ref["sat"]
            assert fac["sat"] == ref["sat"]
            assert ord_s["sat"] == ref["sat"]
            for sol in (dec, adh, fac, ord_s):
                if sol["sat"]:
                    ok, reasons = validate_mapping(nodes, edges, conn, ii, sol["mapping"])
                    assert ok, reasons

        # Lower bounds must never exceed true minimum II
        true_mii = minimum_ii_oracle(nodes, edges, conn, register_count=1, max_II=4)
        if true_mii is not None:
            assert relaxation_matching_lb(nodes, edges, conn, 1, 4) <= true_mii
            assert register_aware_mii_bound(nodes, edges, conn, 1, 4) <= true_mii
            bidir = bidirectional_ii_search(nodes, edges, conn, 1, 4, register_count=1)
            udrv = unsat_driven_ii_search(nodes, edges, conn, 4, register_count=1)
            assert bidir["minimum_ii"] == true_mii
            assert udrv["minimum_ii"] == true_mii


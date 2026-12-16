"""Unit, brute-force oracle, and adversarial tests for all 37 Stage 6 Wave 3 & 4 IDs."""

from itertools import permutations, product

import pytest

from src.cgra_a_wave3_stage6 import (
    analyze_routing_register_tradeoff,
    audit_periodic_register_reuse,
    color_interference_graph,
    cyclic_register_pressure_lb,
    find_multihop_spacetime_routes,
    minimize_storage_lifetime_fixed_ii,
    register_aware_placement_order,
    route_congestion_aware,
    sat_color_interference_graph,
    score_topology_aware_placement,
    solve_adaptive_routing,
    solve_joint_place_and_route,
    solve_joint_sat_ra_tiny,
    solve_sat_routing_bounded,
    solve_topology_aware,
    solve_with_ra_priority,
    subdivide_edges_with_route_nodes,
    validate_buffered_routing,
    validate_spacetime_routes,
)
from src.cgra_a_wave4_stage6 import (
    enumerate_pareto_frontier,
    large_neighborhood_search,
    local_search_refine,
    minimize_makespan,
    minimize_registers_fixed_ii,
    minimize_routing_hops,
    minimize_schedule_latency,
    solve_bandwidth_constrained,
    solve_cp_backtracking,
    solve_cpsat_fixed_ii,
    solve_graph_matching_spatial,
    solve_greedy_q,
    solve_heterogeneous_pe,
    solve_lexicographic_multi_obj,
    solve_logic_benders,
    solve_milp_fixed_ii,
    solve_memory_port_constrained,
    solve_multicycle_ops,
    solve_pb_fixed_ii,
    solve_smt_fixed_ii,
    solve_spacetime_decoupled,
)
from src.cgra_min_ii_verified import solve_fixed_ii_with_ra
from src.fixed_ii_reference import exhaustive_witness, validate_mapping
from src.register_allocator_verified import (
    STATUS_PROVEN_FEASIBLE,
    STATUS_PROVEN_INFEASIBLE,
    STATUS_UNKNOWN,
    register_allocation,
    verify_coloring,
)
from tests.minimum_ii.oracle import fixed_ii_witness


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


def _enumerate_valid_mappings(nodes, edges, connections, II, horizon):
    """Independent brute-force enumerator over [0, horizon) for tiny oracle checks."""
    placements = [(pe, t) for pe in connections for t in range(horizon)]
    out = []
    for choices in permutations(placements, len(nodes)):
        m = dict(zip(nodes, choices))
        ok, _ = validate_mapping(nodes, edges, connections, II, m)
        if ok:
            out.append(m)
    return out


# =====================================================================
# Wave 3 (16 IDs: G02-G14, H01-H10)
# =====================================================================


def test_G02_ra_priority_ordering_and_completeness():
    nodes = ["A", "B", "C", "D"]
    edges = [("A", "B", 0), ("A", "C", 0), ("B", "D", 0), ("A", "A", 1)]
    domains = {"A": range(2), "B": range(3), "C": range(4), "D": range(4)}
    order = register_aware_placement_order(nodes, edges, domains)
    assert set(order) == set(nodes)
    assert order[0] == "A"  # self-loop + highest fanout

    conns = _mesh(1, 2)
    res_sat = solve_with_ra_priority(nodes, edges, conns, II=2, register_count=1)
    ref_sat = solve_fixed_ii_with_ra(nodes, edges, conns, II=2, register_count=1)
    assert res_sat["status"] == ref_sat["status"] == STATUS_PROVEN_FEASIBLE
    ok, _ = validate_mapping(nodes, edges, conns, 2, res_sat["mapping"])
    assert ok

    res_unsat = solve_with_ra_priority(nodes, edges, conns, II=2, register_count=0)
    assert res_unsat["status"] == STATUS_PROVEN_INFEASIBLE


def test_G03_joint_sat_ra_tiny_matches_reference_and_oracle():
    cases = [
        # Single PE, span-2 chain requiring 1 IR at II=3
        (["A", "B", "C"], [("A", "B", 0), ("B", "C", 0), ("A", "C", 0)], {0: set()}, 3, 0),
        (["A", "B", "C"], [("A", "B", 0), ("B", "C", 0), ("A", "C", 0)], {0: set()}, 3, 1),
        # 2-PE line with self-loop + cross-edge
        (["A", "B", "C"], [("A", "A", 1), ("A", "B", 0), ("B", "C", 0)], _mesh(1, 2), 2, 0),
        (["A", "B", "C"], [("A", "A", 1), ("A", "B", 0), ("B", "C", 0)], _mesh(1, 2), 2, 1),
        # Two self-loops on 1 PE requiring R=2
        (["A", "B"], [("A", "A", 1), ("B", "B", 1)], {0: set()}, 2, 1),
        (["A", "B"], [("A", "A", 1), ("B", "B", 1)], {0: set()}, 2, 2),
        # Triangle d=0 on 2 PEs at II=2
        (["A", "B", "C"], [("A", "B", 0), ("B", "C", 0), ("A", "C", 0)], _mesh(1, 2), 2, 0),
        (["A", "B", "C"], [("A", "B", 0), ("B", "C", 0), ("A", "C", 0)], _mesh(1, 2), 2, 1),
    ]
    for nodes, edges, conns, ii, r in cases:
        joint = solve_joint_sat_ra_tiny(nodes, edges, conns, ii, r)
        ref = solve_fixed_ii_with_ra(nodes, edges, conns, ii, r)
        oracle = fixed_ii_witness(nodes, edges, conns, ii, r)
        assert (joint["status"] == STATUS_PROVEN_FEASIBLE) == (ref["status"] == STATUS_PROVEN_FEASIBLE)
        assert (joint["status"] == STATUS_PROVEN_FEASIBLE) == (oracle is not None)
        if joint["status"] == STATUS_PROVEN_FEASIBLE:
            ok, _ = validate_mapping(nodes, edges, conns, ii, joint["mapping"])
            assert ok
            assert joint["register_allocation"]["status"] == STATUS_PROVEN_FEASIBLE


def test_G06_minimize_storage_lifetime_fixed_ii_exact():
    # On 2 PEs at II=2, A->B->C with A->C: can place A,C on diff PEs or same PE with IR span.
    nodes = ["A", "B", "C"]
    edges = [("A", "B", 0), ("B", "C", 0), ("A", "C", 0)]
    conns = {0: set()}  # 1 PE forces A->C on PE 0 with span=2 at II=3, total_span=2
    res = minimize_storage_lifetime_fixed_ii(nodes, edges, conns, II=3, register_count=1, objective="total")
    assert res["status"] == STATUS_PROVEN_FEASIBLE
    assert res["total_span"] == 2
    assert res["max_span"] == 2

    # On 2 PEs at II=3, we can avoid IR completely (total_span == 0)
    res2 = minimize_storage_lifetime_fixed_ii(nodes, edges, _mesh(1, 2), II=3, register_count=1, objective="total")
    assert res2["status"] == STATUS_PROVEN_FEASIBLE
    assert res2["total_span"] == 0


def test_G07_audit_periodic_register_reuse_and_fallback():
    # Two disjoint periodic intervals on PE 0 at II=4: [0, 2) and [2, 4) reuse reg 0 cleanly
    live_ranges = {0: {"u": (0, 2), "v": (2, 4)}}
    good_alloc = {"allocation": {0: {"u": 0, "v": 0}}}
    audit_ok = audit_periodic_register_reuse(good_alloc, live_ranges, II=4, register_count=1)
    assert audit_ok["valid"] is True
    assert audit_ok["reuse_savings"] == 1
    assert audit_ok["reused_registers"] == 1

    # Corrupt allocation (overlapping intervals assigned same reg) -> fallback repairs!
    live_overlap = {0: {"u": (0, 2), "v": (1, 3)}}
    bad_alloc = {"allocation": {0: {"u": 0, "v": 0}}}
    audit_fix = audit_periodic_register_reuse(bad_alloc, live_overlap, II=4, register_count=2)
    assert audit_fix["valid"] is False
    assert audit_fix["fallback_used"] is True
    assert audit_fix["fallback_status"] == STATUS_PROVEN_FEASIBLE
    assert audit_fix["allocation"][0]["u"] != audit_fix["allocation"][0]["v"]


def test_G11_G12_G13_non_clique_chromatic_obstruction_and_coloring():
    # Non-clique circular-arc obstruction: 5-cycle at II=5:
    # Intervals [0,2), [1,3), [2,4), [3,5), [4,6) -> max overlap = 2 (LB=2),
    # interference graph is C_5 (clique size = 2, chromatic number = 3)!
    live_ranges = {0: {"a": (0, 2), "b": (1, 3), "c": (2, 4), "d": (3, 5), "e": (4, 6)}}
    lb = cyclic_register_pressure_lb(live_ranges, II=5, register_count=2)
    assert lb["lower_bound"] == 2
    assert lb["rejected"] is False  # LB=2 cannot reject R=2!

    lb_rej = cyclic_register_pressure_lb(live_ranges, II=5, register_count=1)
    assert lb_rej["rejected"] is True
    assert lb_rej["status"] == STATUS_PROVEN_INFEASIBLE

    c5 = {
        "a": {"e", "b"},
        "b": {"a", "c"},
        "c": {"b", "d"},
        "d": {"c", "e"},
        "e": {"d", "a"},
    }
    # G11: heuristics return STATUS_UNKNOWN on R=2, exact_bnb proves PROVEN_INFEASIBLE!
    for m in ("greedy", "dsatur"):
        h_res = color_interference_graph(c5, R=2, method=m)
        assert h_res["status"] == STATUS_UNKNOWN
        assert h_res["proven_infeasible"] is False
    ex_res = color_interference_graph(c5, R=2, method="exact_bnb")
    assert ex_res["status"] == STATUS_PROVEN_INFEASIBLE
    assert ex_res["proven_infeasible"] is True
    ex_sat = color_interference_graph(c5, R=3, method="exact_bnb")
    assert ex_sat["status"] == STATUS_PROVEN_FEASIBLE
    assert verify_coloring(c5, ex_sat["coloring"], 3)

    # G12: SAT coloring with color-0 symmetry anchor
    sat2 = sat_color_interference_graph(c5, R=2)
    assert sat2["status"] == STATUS_PROVEN_INFEASIBLE
    sat3 = sat_color_interference_graph(c5, R=3)
    assert sat3["status"] == STATUS_PROVEN_FEASIBLE
    assert verify_coloring(c5, sat3["coloring"], 3)

    # Greedy-trap bipartite tree: u0 and u3 at distance 3 both have deg=3 -> greedy colors both 0, failing R=2!
    trap = {
        "u0": {"x", "l1", "l2"},
        "u3": {"y", "l3", "l4"},
        "x": {"u0", "y"},
        "y": {"u3", "x"},
        "l1": {"u0"},
        "l2": {"u0"},
        "l3": {"u3"},
        "l4": {"u3"},
    }
    g_trap = color_interference_graph(trap, R=2, method="greedy")
    assert g_trap["status"] == STATUS_UNKNOWN
    bnb_trap = color_interference_graph(trap, R=2, method="exact_bnb")
    assert bnb_trap["status"] == STATUS_PROVEN_FEASIBLE
    assert verify_coloring(trap, bnb_trap["coloring"], 2)
    sat_trap = sat_color_interference_graph(trap, R=2)
    assert sat_trap["status"] == STATUS_PROVEN_FEASIBLE
    assert verify_coloring(trap, sat_trap["coloring"], 2)


def test_G14_analyze_routing_register_tradeoff():
    nodes = ["A", "B", "C"]
    edges = [("A", "B", 0), ("B", "C", 0), ("A", "C", 0)]
    res0 = analyze_routing_register_tradeoff(nodes, edges, _mesh(1, 2), II=2, R=0)
    assert res0["direct_feasible"] is True
    assert res0["routed_feasible"] is True
    assert res0["recommendation"] in ("DIRECT_PREFERRED", "TRADEOFF")


def test_H01_subdivide_edges_with_route_nodes():
    nodes = ["A", "B"]
    edges = [("A", "B", 1)]
    # 1x3 mesh: PE 0 - PE 1 - PE 2 (PE 0 cannot reach PE 2 in 1 hop)
    conns = _mesh(1, 3)
    sub = subdivide_edges_with_route_nodes(nodes, edges, conns, max_hops=2)
    assert len(sub["route_nodes"]) == 1
    assert sum(d for _, _, d in sub["edges"]) == 1
    assert sub["scope"] == "R_ROUTE_SUBDIVIDE"


def test_H02_spacetime_routes_and_validator():
    # A at (0, 0), B at (2, 2) on 1x3 line 0-1-2 at II=3 -> 2-hop route via (1, 1)
    conns = _mesh(1, 3)
    mapping = {"A": (0, 0), "B": (2, 2)}
    edges = [("A", "B", 0)]
    res = find_multihop_spacetime_routes(mapping, edges, conns, II=3, max_hops=2)
    assert res["feasible"] is True
    assert res["total_hops"] == 2
    ok, _ = validate_spacetime_routes(mapping, res["routes"], edges, conns, II=3, max_hops=2)
    assert ok

    # Adversarial: put compute node C at (1, 1) -> blocks router slot (1, 1)
    mapping_blocked = {"A": (0, 0), "B": (2, 2), "C": (1, 1)}
    res_blk = find_multihop_spacetime_routes(mapping_blocked, edges, conns, II=3, max_hops=2)
    assert res_blk["feasible"] is False

    # Validator catches invalid link or collision
    bad_routes = {("A", "B", 0): [(0, 0), (2, 1), (2, 2)]}
    ok_bad, reasons = validate_spacetime_routes(mapping, bad_routes, edges, conns, II=3, max_hops=2)
    assert not ok_bad and any(r["kind"] == "bad_link" for r in reasons)


def test_H03_solve_sat_routing_bounded():
    # 4 nodes in a star/tree where A connects to B, C, D on 1x4 line:
    # At II=1, PE 0 only has 1 neighbor (PE 1), so A->B, A->C, A->D cannot ALL be 1-hop!
    # Wait: with max_hops=2 on 1x4 line? Wait at II=1, 2-hop route uses PE 1 at every cycle,
    # so only 1 node can use PE 1! Better: II=2 on 1x4 line where A at PE 0, B at PE 1, C at PE 2, D at PE 3
    # Actually simplest: 1x3 line 0-1-2 with A->B->C and A->C where A,B,C on 1x3 line at II=1:
    # At II=1, 3 nodes on 3 PEs -> each PE is occupied by a compute node!Wait: at II=2 on 1x3 line,
    # PE 1 can route at cycle 1 if compute nodes are on 0, 1, 2? Let's test 4-PE Y-graph or 2-node 1x3 line with
    # A pinned or 3-star on 1x4 line at II=2:
    nodes = ["A", "B", "C", "D"]
    edges = [("A", "B", 0), ("A", "C", 0), ("A", "D", 0)]
    conns = {0: {1}, 1: {0, 2, 3}, 2: {1}, 3: {1}}  # Star center PE 1
    # At II=1, 4 nodes on 4 PEs -> every PE has 1 op -> A cannot reach 3 neighbors from degree-1 PE,
    # Wait A on PE 1 CAN reach 0, 2, 3 in 1 hop! What if center PE 1 has degree 2 (1x4 line)?
    line4 = _mesh(1, 4)
    # On 1x4 line at II=1, max degree is 2, so 3-fanout (A->B,C,D) is UNSAT for max_hops=1!
    res_h1 = solve_sat_routing_bounded(nodes, edges, line4, II=1, max_hops=1)
    assert res_h1["status"] == STATUS_PROVEN_INFEASIBLE
    # At II=2 with max_hops=2 on 1x4 line, idle cycle exists so 2-hop routing succeeds!
    res_h2 = solve_sat_routing_bounded(nodes, edges, line4, II=2, max_hops=2)
    assert res_h2["status"] == STATUS_PROVEN_FEASIBLE
    ok, _ = validate_spacetime_routes(res_h2["mapping"], res_h2["routes"], edges, line4, II=2, max_hops=2)
    assert ok


def test_H05_route_congestion_aware():
    # Two edges A->B and C->D sharing intermediate path on 2x2 mesh at II=3
    conns = _mesh(2, 2)  # 0-1, 0-2, 1-3, 2-3
    mapping = {"A": (0, 0), "B": (3, 2), "C": (0, 1), "D": (3, 3)}
    edges = [("A", "B", 0), ("C", "D", 0)]
    # With link_cap=1, A->B uses 0->1->3 (cycles 0,1) or 0->2->3 (cycles 0,1); C->D uses cycles 1,2
    res = route_congestion_aware(mapping, edges, conns, II=3, link_cap=1, max_hops=2)
    assert res["feasible"] is True
    assert res["max_link_load"] <= 1


def test_H07_H08_joint_place_route_and_adaptive_routing():
    nodes = ["A", "B", "C", "D"]
    edges = [("A", "B", 0), ("A", "C", 0), ("A", "D", 0)]
    line4 = _mesh(1, 4)
    # H07: at II=2 on line4, direct sequential succeeds OR joint succeeds
    j_res = solve_joint_place_and_route(nodes, edges, line4, II=2, max_hops=2)
    assert j_res["status"] == STATUS_PROVEN_FEASIBLE

    # H08: adaptive routing on (nodes, edges) at II=1..2 on line4:
    # At II=1, direct is UNSAT (max degree 2 < 3) AND 2-hop is also UNSAT at II=1 (all PEs busy every cycle),
    # then widens to II=2! Ensure direct UNSAT at II=1 didn't prematurely terminate.
    a_res = solve_adaptive_routing(nodes, edges, line4, min_ii=1, max_ii=2, max_hops=2)
    assert a_res["status"] == STATUS_PROVEN_FEASIBLE
    assert 1 in a_res["direct_unsat_iis"]


def test_AW_H02_greedy_backtracking_reproducer1(monkeypatch):
    """Regression for AW-H02 Reproducer 1: backtracking router + budget-honest STATUS_UNKNOWN."""
    conns = {0: {1, 2}, 1: {0, 3}, 2: {0, 3}, 3: {1, 2}, 4: {1}, 5: {0}}
    nodes = tuple(f"n{i}" for i in range(10))
    edges = (
        ("n3", "n0", 0), ("n0", "n3", 1), ("n3", "n2", 0), ("n2", "n3", 1),
        ("n3", "n4", 0), ("n4", "n3", 1), ("n5", "n1", 0), ("n1", "n5", 1),
        ("n5", "n2", 0), ("n2", "n5", 1), ("n5", "n4", 0), ("n4", "n5", 1),
        ("n7", "n6", 0), ("n6", "n7", 1), ("n6", "n2", 0), ("n9", "n8", 0),
        ("n8", "n9", 1), ("n8", "n0", 0), ("n0", "n1", 1), ("n2", "n1", 1),
    )
    witness_map = {
        "n0": (0, 2), "n1": (3, 2), "n2": (1, 2), "n4": (2, 2),
        "n7": (4, 0), "n6": (4, 1), "n9": (5, 0), "n8": (5, 1),
        "n3": (0, 1), "n5": (3, 1),
    }
    routed = find_multihop_spacetime_routes(witness_map, edges, conns, II=2, max_hops=2)
    assert routed["feasible"] is True
    assert routed["complete"] is True
    assert validate_spacetime_routes(witness_map, routed["routes"], edges, conns, II=2, max_hops=2)[0]

    for res in (
        solve_sat_routing_bounded(nodes, edges, conns, II=2, max_hops=2),
        solve_joint_place_and_route(nodes, edges, conns, II=2, max_hops=2),
        solve_adaptive_routing(nodes, edges, conns, min_ii=2, max_ii=2, max_hops=2),
    ):
        assert res["status"] == STATUS_PROVEN_FEASIBLE
        assert validate_spacetime_routes(res["mapping"], res["routes"], edges, conns, II=2, max_hops=2)[0]

    m05 = minimize_routing_hops(nodes, edges, conns, II=2, max_hops=2)
    assert m05["status"] == STATUS_PROVEN_FEASIBLE
    assert validate_spacetime_routes(m05["mapping"], m05["routes"], edges, conns, II=2, max_hops=2)[0]

    # Budget exhaustion must yield STATUS_UNKNOWN, never false PROVEN_INFEASIBLE
    monkeypatch.setattr(
        "src.cgra_a_wave3_stage6.find_multihop_spacetime_routes",
        lambda *a, **kw: {"feasible": False, "complete": False, "routes": None},
    )
    monkeypatch.setattr(
        "src.cgra_a_wave4_stage6.find_multihop_spacetime_routes",
        lambda *a, **kw: {"feasible": False, "complete": False, "routes": None},
    )
    assert solve_sat_routing_bounded(["A", "B"], [("A", "B", 0)], _mesh(1, 2), II=1, max_hops=2)["status"] == STATUS_UNKNOWN
    assert solve_adaptive_routing(["A", "B"], [("A", "B", 0)], _mesh(1, 2), 1, 1, max_hops=2)["status"] == STATUS_UNKNOWN
    assert minimize_routing_hops(["A", "B"], [("A", "B", 0)], _mesh(1, 2), II=1, max_hops=2)["status"] == STATUS_UNKNOWN


def test_AW_H02_horizon_large_distance_reproducer2():
    """Regression for AW-H02 Reproducer 2: exact difference-constraint horizon for d > max_hops."""
    nodes = (0, 1, 2, 3)
    edges = ((0, 1, 6), (1, 2, 6), (2, 3, 6))
    conns = {0: {1}, 1: {0, 2}, 2: {1, 3}, 3: {2}}

    h03 = solve_sat_routing_bounded(nodes, edges, conns, II=2, max_hops=2)
    assert h03["status"] == STATUS_PROVEN_FEASIBLE
    assert validate_spacetime_routes(h03["mapping"], h03["routes"], edges, conns, II=2, max_hops=2)[0]

    m05 = minimize_routing_hops(nodes, edges, conns, II=2, max_hops=2)
    assert m05["status"] == STATUS_PROVEN_FEASIBLE
    assert m05["min_hops"] == 1
    assert validate_spacetime_routes(m05["mapping"], m05["routes"], edges, conns, II=2, max_hops=2)[0]


def test_H09_validate_buffered_routing():
    # PE 1 executes compute node C at cycle 1, while route A(0,0)->B(2,3) waits on PE 1 across [1, 2)
    mapping = {"A": (0, 0), "C": (1, 1), "B": (2, 3)}
    edges = [("A", "B", 0)]
    routes = {("A", "B", 0): [(0, 0), (1, 1), (1, 2), (2, 3)]}
    res0 = validate_buffered_routing(mapping, routes, edges, II=4, register_count=0)
    assert res0["valid"] is False
    res1 = validate_buffered_routing(mapping, routes, edges, II=4, register_count=1)
    assert res1["valid"] is True


def test_H10_score_topology_aware_placement():
    edges = [("A", "B", 0), ("B", "C", 0)]
    mesh = _mesh(2, 2)
    torus = _torus(2, 2)
    m_far = {"A": (0, 0), "B": (3, 1), "C": (0, 2)}  # 0->3 is 2 hops in 2x2 mesh, 2 hops in 2x2 torus (Wait: in 2x2 torus 0->3 is 2 hops; in 1x4 torus 0->3 is 1 hop!)
    torus14 = _torus(1, 4)
    mesh14 = _mesh(1, 4)
    sc_mesh = score_topology_aware_placement(m_far, edges, mesh14, rows=1, cols=4)
    sc_torus = score_topology_aware_placement(m_far, edges, torus14, rows=1, cols=4)
    assert sc_torus["total_hop_distance"] < sc_mesh["total_hop_distance"]

    best = solve_topology_aware(["A", "B", "C"], edges, mesh, II=2, rows=2, cols=2)
    assert best["status"] == STATUS_PROVEN_FEASIBLE


# =====================================================================
# Wave 4 (21 IDs: I, J, L, M)
# =====================================================================


@pytest.mark.parametrize("nodes,edges,conns,ii", [
    (["A", "B", "C"], [("A", "B", 0), ("B", "C", 0), ("A", "C", 0)], _mesh(1, 2), 2),
    (["A", "B", "C"], [("A", "B", 0), ("B", "C", 0), ("C", "A", 1)], _mesh(1, 2), 2),  # 3-cycle d=1 UNSAT at II=2!
    (["A", "B"], [("A", "A", 1), ("B", "B", 1), ("A", "B", 0)], _mesh(1, 2), 1),
    (["A", "B", "C", "D"], [("A", "B", 0), ("A", "C", 0), ("B", "D", 0), ("C", "D", 0)], _mesh(2, 2), 2),
])
def test_I01_I02_I03_I04_I05_I07_I10_match_oracle(nodes, edges, conns, ii):
    oracle = exhaustive_witness(nodes, edges, conns, ii, horizon=2 * len(nodes) * ii + ii)
    expected_sat = oracle is not None

    for fn in (
        solve_smt_fixed_ii,
        solve_milp_fixed_ii,
        solve_cp_backtracking,
        solve_cpsat_fixed_ii,
        solve_pb_fixed_ii,
        solve_logic_benders,
        solve_spacetime_decoupled,
    ):
        res = fn(nodes, edges, conns, ii)
        assert (res["status"] == STATUS_PROVEN_FEASIBLE) == expected_sat, f"{fn.__name__} mismatch"
        if expected_sat:
            ok, reasons = validate_mapping(nodes, edges, conns, ii, res["mapping"])
            assert ok, f"{fn.__name__} invalid mapping: {reasons}"


def test_I02_I04_honest_backend_reporting(monkeypatch):
    monkeypatch.setattr("src.cgra_a_wave4_stage6._has_package", lambda _name: False)
    milp = solve_milp_fixed_ii(["A"], [], {0: set()}, 1)
    assert milp["scipy_installed"] is False
    assert milp["backend"] == "Z3_MILP_FALLBACK"

    cpsat = solve_cpsat_fixed_ii(["A"], [], {0: set()}, 1)
    assert cpsat["ortools_installed"] is False
    assert cpsat["backend"] == "Z3_PB_CP_FALLBACK"

    # Regression for AW-M01: even if _has_package returns True, Z3 fallback must be labeled honestly
    monkeypatch.setattr("src.cgra_a_wave4_stage6._has_package", lambda _name: True)
    for nodes, edges, conns in (
        ([], [], {0: set()}),
        (["A"], [], {0: set()}),
        (["A", "B"], [("A", "B", 0)], _mesh(1, 2)),
        (["A", "B"], [("A", "B", 0), ("B", "A", 1)], {0: set()}),
    ):
        m_res = solve_milp_fixed_ii(nodes, edges, conns, 1)
        c_res = solve_cpsat_fixed_ii(nodes, edges, conns, 1)
        assert m_res["backend"] == "Z3_MILP_FALLBACK"
        assert c_res["backend"] == "Z3_PB_CP_FALLBACK"


def test_I07_logic_benders_with_ra():
    nodes = ["A", "B", "C"]
    edges = [("A", "B", 0), ("B", "C", 0), ("A", "C", 0)]
    res0 = solve_logic_benders(nodes, edges, {0: set()}, II=3, register_count=0)
    assert res0["status"] == STATUS_PROVEN_INFEASIBLE
    res1 = solve_logic_benders(nodes, edges, {0: set()}, II=3, register_count=1)
    assert res1["status"] == STATUS_PROVEN_FEASIBLE
    assert res1["register_allocation"]["status"] == STATUS_PROVEN_FEASIBLE


def test_I09_solve_graph_matching_spatial():
    nodes = ["A", "B", "C"]
    edges = [("A", "B", 0), ("B", "C", 0)]
    conns = _mesh(1, 3)
    sat = solve_graph_matching_spatial({"A": 0, "B": 1, "C": 2}, nodes, edges, conns, II=2)
    assert sat["status"] == STATUS_PROVEN_FEASIBLE
    ok, _ = validate_mapping(nodes, edges, conns, 2, sat["mapping"])
    assert ok

    unsat = solve_graph_matching_spatial({"A": 0, "B": 0, "C": 1}, nodes, edges, conns, II=2)
    assert unsat["status"] == STATUS_PROVEN_INFEASIBLE


def test_J01_J02_J03_q_heuristics():
    nodes = ["A", "B", "C", "D"]
    edges = [("A", "B", 0), ("A", "C", 0), ("B", "D", 0), ("C", "D", 0)]
    conns = _mesh(2, 2)

    j1 = solve_greedy_q(nodes, edges, conns, max_ii=4, restarts=4)
    assert j1["scope"] == "Q_HEURISTIC"
    assert j1["status"] == STATUS_PROVEN_FEASIBLE
    assert validate_mapping(nodes, edges, conns, j1["II"], j1["mapping"])[0]

    j2 = local_search_refine(nodes, edges, conns, II=2, max_steps=300, seed=42)
    assert j2["scope"] == "Q_HEURISTIC"
    if j2["status"] == STATUS_PROVEN_FEASIBLE:
        assert validate_mapping(nodes, edges, conns, 2, j2["mapping"])[0]

    j3 = large_neighborhood_search(nodes, edges, conns, II=2, freeze_frac=0.5, seed=7)
    assert j3["scope"] == "Q_HEURISTIC"
    assert j3["status"] == STATUS_PROVEN_FEASIBLE
    assert validate_mapping(nodes, edges, conns, 2, j3["mapping"])[0]


def test_L04_heterogeneous_pe():
    nodes = ["M1", "M2", "A1", "A2"]
    edges = [("M1", "A1", 0), ("M2", "A2", 0)]
    conns = _mesh(1, 2)  # PE 0, PE 1
    pe_ops = {0: {"MUL"}, 1: {"ADD"}}
    node_ops = {"M1": "MUL", "M2": "MUL", "A1": "ADD", "A2": "ADD"}

    # At II=1: two MULs need 2 slots on PE 0 -> UNSAT!
    r1 = solve_heterogeneous_pe(nodes, edges, conns, pe_ops, node_ops, II=1)
    assert r1["status"] == STATUS_PROVEN_INFEASIBLE
    # At II=2: feasible (M1, M2 on PE 0 at cycles 0, 1; A1, A2 on PE 1 at cycles 1, 2)!
    r2 = solve_heterogeneous_pe(nodes, edges, conns, pe_ops, node_ops, II=2)
    assert r2["status"] == STATUS_PROVEN_FEASIBLE
    assert r2["mapping"]["M1"][0] == 0 and r2["mapping"]["M2"][0] == 0
    assert r2["mapping"]["A1"][0] == 1 and r2["mapping"]["A2"][0] == 1


def test_L05_multicycle_ops():
    nodes = ["A", "B"]
    edges = [("A", "B", 0)]
    conns = {0: set()}
    durations = {"A": 2, "B": 1}

    # Unpipelined total occupancy = 3 on 1 PE => adjusted_res_ii = 3
    u2 = solve_multicycle_ops(nodes, edges, conns, durations, pipelined=False, II=2)
    assert u2["adjusted_res_ii"] == 3
    assert u2["status"] == STATUS_PROVEN_INFEASIBLE
    u3 = solve_multicycle_ops(nodes, edges, conns, durations, pipelined=False, II=3)
    assert u3["status"] == STATUS_PROVEN_FEASIBLE
    assert u3["mapping"]["B"][1] - u3["mapping"]["A"][1] >= 2

    # Pipelined issue occupancy = 2 on 1 PE => adjusted_res_ii = 2
    p2 = solve_multicycle_ops(nodes, edges, conns, durations, pipelined=True, II=2)
    assert p2["adjusted_res_ii"] == 2
    assert p2["status"] == STATUS_PROVEN_FEASIBLE


def test_L05_aw_l01_simultaneous_completion_rout_conflict():
    """Regression for AW-L01: cross-PE ROUT preservation forbids simultaneous completion cycle."""
    nodes = ["U", "V1", "V2", "W"]
    edges = [("U", "V1", 0), ("U", "V2", 0), ("W", "V1", 0)]
    conns = {0: {1}, 1: {0}}
    durations = {"U": 2, "V1": 1, "V2": 1, "W": 1}
    # At II=2 with 4 nodes on 2 PEs, U's PE holds another duration-1 node completing on U's write cycle
    r2 = solve_multicycle_ops(nodes, edges, conns, durations, pipelined=True, II=2)
    assert r2["status"] == STATUS_PROVEN_INFEASIBLE
    # At II=3, the co-located node can finish on a distinct cycle mod 3
    r3 = solve_multicycle_ops(nodes, edges, conns, durations, pipelined=True, II=3)
    assert r3["status"] == STATUS_PROVEN_FEASIBLE


def test_L06_memory_port_constrained():
    nodes = ["LD1", "LD2", "OP"]
    edges = [("LD1", "OP", 0), ("LD2", "OP", 0)]
    conns = _mesh(1, 2)
    port_groups = {"P0": {0, 1}}  # Both PEs share 1 memory port with cap=1
    # At II=1, LD1 and LD2 both fire at cycle 0 -> exceeds port_cap=1!
    r1 = solve_memory_port_constrained(nodes, edges, conns, ["LD1", "LD2"], port_groups, port_cap=1, II=1)
    assert r1["status"] == STATUS_PROVEN_INFEASIBLE
    # At II=2, LD1 and LD2 can fire in different cycles -> feasible!
    r2 = solve_memory_port_constrained(nodes, edges, conns, ["LD1", "LD2"], port_groups, port_cap=1, II=2)
    assert r2["status"] == STATUS_PROVEN_FEASIBLE
    assert (r2["mapping"]["LD1"][1] % 2) != (r2["mapping"]["LD2"][1] % 2)


def test_L07_bandwidth_constrained():
    # Two parallel cross-PE edges on 2 PEs at II=1 both traverse the same directed link at cycle 0:
    # link_cap=1 must be PROVEN_INFEASIBLE, link_cap=2 must be PROVEN_FEASIBLE!
    conns = _mesh(1, 2)
    r_cap1 = solve_bandwidth_constrained(["A", "B"], [("A", "B", 0), ("A", "B", 0)], conns, link_cap=1, II=1)
    assert r_cap1["status"] == STATUS_PROVEN_INFEASIBLE
    r_cap2 = solve_bandwidth_constrained(["A", "B"], [("A", "B", 0), ("A", "B", 0)], conns, link_cap=2, II=1)
    assert r_cap2["status"] == STATUS_PROVEN_FEASIBLE

    nodes4 = ["A", "B", "C", "D"]
    edges4 = [("A", "B", 0), ("A", "C", 0), ("B", "D", 0), ("C", "D", 0)]
    r4 = solve_bandwidth_constrained(nodes4, edges4, conns, link_cap=1, II=2)
    assert r4["status"] == STATUS_PROVEN_FEASIBLE


def test_M02_M03_M04_M05_exact_optimality_vs_oracle():
    nodes = ["A", "B", "C"]
    edges = [("A", "B", 0), ("B", "C", 0), ("A", "C", 0)]
    conns = _mesh(1, 2)
    ii = 2

    # Brute-force all valid mappings in horizon=8
    all_valid = _enumerate_valid_mappings(nodes, edges, conns, ii, horizon=8)
    oracle_min_ms = min(max(t for _, t in m.values()) - min(t for _, t in m.values()) + 1 for m in all_valid)

    # M03
    ms_res = minimize_makespan(nodes, edges, conns, ii)
    assert ms_res["status"] == STATUS_PROVEN_FEASIBLE
    assert ms_res["makespan"] == oracle_min_ms

    # M02
    lat_res = minimize_schedule_latency(nodes, edges, conns, ii, trip_count=5)
    assert lat_res["status"] == STATUS_PROVEN_FEASIBLE
    assert lat_res["schedule_latency"] == (5 - 1) * ii + oracle_min_ms

    # M04: on single PE {0: set()} at II=3, A->B->C + A->C requires R=1
    r_res = minimize_registers_fixed_ii(nodes, edges, {0: set()}, II=3, max_r=4)
    assert r_res["status"] == STATUS_PROVEN_FEASIBLE
    assert r_res["min_registers"] == 1

    # M05: on 1x2 mesh at II=1 for A->B (d=0), min hops = 1 (cannot share PE at II=1)
    h_res = minimize_routing_hops(["A", "B"], [("A", "B", 0)], conns, II=1, max_hops=2)
    assert h_res["status"] == STATUS_PROVEN_FEASIBLE
    assert h_res["min_hops"] == 1


def test_M09_M10_lexicographic_and_pareto_frontier_vs_oracle():
    nodes = ["A", "B", "C"]
    edges = [("A", "B", 0), ("B", "C", 0), ("A", "C", 0)]
    conns = _mesh(1, 2)

    # M09: Lexicographic min II -> min R -> min makespan
    lex = solve_lexicographic_multi_obj(nodes, edges, conns, min_ii=1, max_ii=3, max_r=3)
    assert lex["status"] == STATUS_PROVEN_FEASIBLE
    assert lex["II"] == 2
    assert lex["R"] == 0
    assert lex["makespan"] == 3

    # M10: Pareto frontier verified against independent brute-force oracle for II in 2..4, R in 0..2
    pareto = enumerate_pareto_frontier(nodes, edges, {0: set()}, min_ii=2, max_ii=4, max_r=2)
    assert pareto["status"] == STATUS_PROVEN_FEASIBLE
    frontier = pareto["frontier"]
    assert len(frontier) >= 1

    # Independent brute-force Pareto set
    brute_pts = []
    for ii in range(2, 5):
        ms_map = _enumerate_valid_mappings(nodes, edges, {0: set()}, ii, horizon=8)
        for r in range(0, 3):
            feasible_ms = []
            for m in ms_map:
                ra = register_allocation(m, edges, ii, r, nodes=nodes, connections={0: set()}, iteration_convention="absolute")
                if ra["status"] == STATUS_PROVEN_FEASIBLE:
                    feasible_ms.append(max(t for _, t in m.values()) - min(t for _, t in m.values()) + 1)
            if feasible_ms:
                brute_pts.append((ii, r, min(feasible_ms)))
    oracle_pareto = sorted(
        p for p in brute_pts
        if not any(q != p and q[0] <= p[0] and q[1] <= p[1] and q[2] <= p[2] for q in brute_pts)
    )
    assert [(p["II"], p["R"], p["makespan"]) for p in frontier] == oracle_pareto

    for p in frontier:
        ok, _ = validate_mapping(nodes, edges, {0: set()}, p["II"], p["mapping"])
        assert ok
        ra = register_allocation(p["mapping"], edges, p["II"], p["R"], nodes=nodes, connections={0: set()}, iteration_convention="absolute")
        assert ra["status"] == STATUS_PROVEN_FEASIBLE


def test_REV01_unknown_ra_never_claimed_optimal_or_infeasible(monkeypatch):
    import src.cgra_a_wave4_stage6 as w4
    from src.register_allocator_verified import STATUS_TIMEOUT

    nodes = ["A", "B", "C"]
    edges = [("A", "B", 0), ("B", "C", 0), ("A", "C", 0)]
    conns = {0: set()}

    # 1. _solve_min_makespan_core must return STATUS_UNKNOWN on non-proven-infeasible RA
    monkeypatch.setattr(
        w4,
        "register_allocation",
        lambda *args, **kwargs: {
            "status": STATUS_TIMEOUT,
            "proven_feasible": False,
            "proven_infeasible": False,
        },
    )
    ms_res = w4._solve_min_makespan_core(nodes, edges, conns, II=3, register_count=1)
    assert ms_res["status"] == STATUS_UNKNOWN
    assert ms_res["makespan"] is None

    # 2. minimize_registers_fixed_ii must not claim min_registers if smaller R returned UNKNOWN
    monkeypatch.setattr(
        w4,
        "solve_fixed_ii_lazy_ra_cuts",
        lambda n, e, c, ii, r, **kw: (
            {"status": STATUS_UNKNOWN, "mapping": None, "register_allocation": None}
            if r == 0
            else {"status": STATUS_PROVEN_FEASIBLE, "mapping": {"A": (0, 0)}, "register_allocation": {"status": STATUS_PROVEN_FEASIBLE}}
        ),
    )
    r_res = minimize_registers_fixed_ii(nodes, edges, conns, II=3, max_r=2)
    assert r_res["status"] == STATUS_UNKNOWN
    assert r_res["min_registers"] is None
    assert r_res["upper_bound_registers"] == 1

    # 3. solve_lexicographic_multi_obj must return STATUS_UNKNOWN if an earlier II is unresolved
    monkeypatch.setattr(
        w4,
        "minimize_registers_fixed_ii",
        lambda n, e, c, ii, **kw: (
            {"status": STATUS_UNKNOWN, "min_registers": None, "mapping": None, "register_allocation": None}
            if ii == 2
            else {"status": STATUS_PROVEN_FEASIBLE, "min_registers": 1, "mapping": {}, "register_allocation": None}
        ),
    )
    lex_res = solve_lexicographic_multi_obj(nodes, edges, conns, min_ii=2, max_ii=4, max_r=2)
    assert lex_res["status"] == STATUS_UNKNOWN

    # 4. solve_lexicographic_multi_obj must return STATUS_UNKNOWN if _solve_min_makespan_core is UNKNOWN
    monkeypatch.setattr(
        w4,
        "minimize_registers_fixed_ii",
        lambda n, e, c, ii, **kw: {"status": STATUS_PROVEN_FEASIBLE, "min_registers": 1, "mapping": {}, "register_allocation": None},
    )
    monkeypatch.setattr(
        w4,
        "_solve_min_makespan_core",
        lambda *args, **kwargs: {"status": STATUS_UNKNOWN, "II": 2, "mapping": None, "makespan": None, "register_allocation": None},
    )
    lex_ms_unknown = solve_lexicographic_multi_obj(nodes, edges, conns, min_ii=2, max_ii=3, max_r=2)
    assert lex_ms_unknown["status"] == STATUS_UNKNOWN

    # 5. enumerate_pareto_frontier must return STATUS_UNKNOWN if any (II, R) is unresolved
    monkeypatch.setattr(
        w4,
        "_solve_min_makespan_core",
        lambda n, e, c, ii, register_count=None, **kw: (
            {"status": STATUS_UNKNOWN, "II": ii, "mapping": None, "makespan": None, "register_allocation": None}
            if (ii == 3 and register_count == 0)
            else {"status": STATUS_PROVEN_FEASIBLE, "II": ii, "mapping": {"A": (0, 0), "B": (0, 1), "C": (0, 2)}, "makespan": 3, "register_allocation": None}
        ),
    )
    pareto_res = enumerate_pareto_frontier(nodes, edges, conns, min_ii=2, max_ii=4, max_r=1)
    assert pareto_res["status"] == STATUS_UNKNOWN
    assert {"II": 3, "R": 0, "status": STATUS_UNKNOWN} in pareto_res["unresolved_points"]


def test_CODEX_P0_01_multicycle_z3_unknown_not_infeasible(monkeypatch):
    import z3
    import src.cgra_a_wave4_stage6 as w4

    class UnknownSolver:
        def add(self, *args):
            pass
        def check(self):
            return z3.unknown

    monkeypatch.setattr(w4.z3, "Solver", lambda *args, **kwargs: UnknownSolver())
    res = solve_multicycle_ops(["A"], [], {0: set()}, {"A": 1}, pipelined=True, II=1)
    assert res["status"] == STATUS_UNKNOWN
    assert res["mapping"] is None

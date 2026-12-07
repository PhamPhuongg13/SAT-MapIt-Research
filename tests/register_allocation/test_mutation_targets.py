"""Targeted unit/regression tests covering all 24 critical mutation targets (RA-13)."""

from src import register_allocator_verified as vra
from tests.register_allocation.oracles import is_valid_coloring
from tests.register_allocation.simulator import simulate_allocation


def test_mutation_targets_intermediate_and_merging():
    # Kills M1 (no modulo), M2 (wrong range), M3 (return False), M4 (no same-PE check),
    # M5 (use cycle_d on wrap), M6 (min instead of max), M7 (no merge)
    # Wrap-around IR: 0@3 -> 2@1 (d=1, intervening 1@0) at II=4, R=1
    m_wrap = {0: (0, 3, 0), 1: (0, 0, 0), 2: (0, 1, 0)}
    r_wrap = vra.register_allocation(m_wrap, [(0, 2, 1)], II=4, register_count=1)
    assert r_wrap["success"] is True
    assert r_wrap["live_ranges"] == {0: {0: (3, 5)}}
    assert r_wrap["assignments"][(0, 2, 1)] == {"type": "IR", "pe": 0, "register": 0}

    # Merging max vs min + both edge orders (kills M07!) + cross-PE skipped (kills M04):
    # 0@0 -> 2@2 (delta=2) AND 0@0 -> 3@3 (delta=3) on PE0, plus cross-PE 0@0 -> 4@1 on PE1
    m_merge = {0: (0, 0, 0), 1: (0, 1, 0), 2: (0, 2, 0), 3: (0, 3, 0), 4: (1, 1, 0)}
    for e_merge in [
        [(0, 2, 0), (0, 3, 0), (0, 4, 0), (2, 0, 1)],
        [(0, 3, 0), (0, 2, 0), (0, 4, 0), (2, 0, 1)],
    ]:
        r_merge = vra.register_allocation(
            m_merge, e_merge, II=4, register_count=2, connections={0: {1}, 1: {0}}
        )
        assert r_merge["success"] is True
        assert r_merge["live_ranges"] == {0: {0: (0, 3), 2: (2, 4)}}
        # [0, 3) and [2, 4) overlap -> MUST have 2 colors (kills M5, M6, M7, M12)
        assert r_merge["graphs"][0][0] == {2}
        assert r_merge["graphs"][0][2] == {0}
        r_merge_fail = vra.register_allocation(
            m_merge, e_merge, II=4, register_count=1, connections={0: {1}, 1: {0}}
        )
        assert r_merge_fail["success"] is False

    # Disjoint 2-interval case on PE0 with R=1 (kills M13 false interference edge):
    m_disj = {0: (0, 0, 0), 1: (0, 1, 0), 2: (0, 2, 0), 3: (0, 3, 0)}
    r_disj = vra.register_allocation(m_disj, [(0, 2, 0), (2, 0, 1)], II=4, register_count=1)
    assert r_disj["success"] is True
    assert r_disj["graphs"][0] == {0: set(), 2: set()}


def test_mutation_targets_overlap_and_symmetry():
    # Kills M8 (only shift 0), M9 (no -II), M10 (no +II), M11 (<= instead of <), M13 (false edge), M14 (one-way edge)
    # Periodic wrap overlap: a=[0,2), b=[3,5) at II=4 (b shifted -4 = [-1,1) overlaps [0,2))
    assert vra.is_overlap((0, 2), (3, 5), 4) is True
    assert vra.is_overlap((3, 5), (0, 2), 4) is True
    # Touching endpoints at II=4: [0,2) and [2,4) MUST NOT overlap (kills M11)
    assert vra.is_overlap((0, 2), (2, 4), 4) is False
    # Disjoint wrap: [3, 5) and [1, 3) at II=4 -> NO overlap (kills M13)
    assert vra.is_overlap((3, 5), (1, 3), 4) is False
    # Graph symmetry check (kills M14)
    m = {0: (0, 0, 0), 1: (0, 1, 0), 2: (0, 2, 0), 3: (0, 3, 0)}
    g = vra.register_allocation(m, [(0, 2, 0), (1, 3, 0)], 4, 2)["graphs"][0]
    assert g[0] == {1} and g[1] == {0}


def test_mutation_targets_coloring_and_assignment():
    # Kills M15 (reg == R), M16 (ignore neighbor), M17 (no backtracking), M18 (deg+1 > R),
    # M19 (wrong assigned reg), M20 (wrong delay sign), M21 (no outreg write), M22 (always OR),
    # M23 (shared state), M24 (partial uncolored success)
    # 1. M15 & M16 & M21 & M22 & M19:
    m = {0: (0, 0, 0), 1: (0, 1, 0), 2: (0, 2, 0), 3: (0, 3, 0)}
    e = [(0, 2, 0), (1, 3, 0)]
    res = vra.register_allocation(m, e, 4, 2)
    assert res["success"] is True
    assert 0 <= res["outregs"][0] < 2
    assert 0 <= res["outregs"][1] < 2
    assert res["outregs"][0] != res["outregs"][1]
    assert res["assignments"][(0, 2, 0)]["register"] == res["outregs"][0]
    assert res["assignments"][(1, 3, 0)]["register"] == res["outregs"][1]
    assert simulate_allocation([0, 1, 2, 3], e, {0: set()}, 4, 2, m, res["assignments"], producer_outregs=res["outregs"]).valid_steady_state

    # 2. M17 (backtracking required): 4-cycle with 1 chord or 3-colorable graph where greedy fails
    # Graph: 0-1, 1-2, 2-3, 3-0, 0-2? Wait: a 2-colorable crown or P4 with precolored tie:
    # Actually test color_interference_graph directly on a 3-colorable graph where degree order needs backtracking:
    # 6-vertex graph (3-prism / Mycielski or wheel/bipartite):
    # Vertices 0..5, edges: (0,1),(1,2),(2,3),(3,4),(4,5),(5,0),(0,3),(1,4) -> 2-colorable? Wait (0,3) makes 4-cycle 0-1-2-3-0 (even), (1,4) makes 1-2-3-4-1 (even), 0-3-4-5-0 (even).
    # What about bipartite crown (0,4),(0,5),(1,3),(1,5),(2,3),(2,4) with extra node 6 connected to 0,3 -> 3-colorable?
    # Even simpler: 3-colorable graph with 2 colors failed and 3 colors needs backtracking:
    # Use a 6-node graph where greedy on degree fails for k=3:
    # Two triangles (0,1,2) and (3,4,5) linked by (0,3), (1,4), (2,5)? No, that's 3-colorable easily.
    # Classic backtracking trap: K4 minus an edge? No, chordal graphs are greedy-easy.
    # Envelope / bipartite crown with 8 vertices where max-degree-first greedy uses 3 colors instead of 2:
    # 2. M17 (backtracking required by DSATUR):
    dsatur_trap = {
        0: {1, 5, 6}, 1: {0, 2, 7}, 2: {1, 3, 4, 7}, 3: {2, 4, 5},
        4: {2, 3, 5}, 5: {0, 3, 4}, 6: {0}, 7: {1, 2},
    }
    c_trap = vra.color_interference_graph(dsatur_trap, 3)
    assert c_trap["status"] == vra.STATUS_PROVEN_FEASIBLE
    assert is_valid_coloring(dsatur_trap, c_trap["coloring"], 3)

    # 3. M18 (max_deg + 1 > R false negative): star K1,3 with R=2
    star = {0: {1, 2, 3}, 1: {0}, 2: {0}, 3: {0}}
    c_star = vra.color_interference_graph(star, 2)
    assert c_star["status"] == vra.STATUS_PROVEN_FEASIBLE
    assert is_valid_coloring(star, c_star["coloring"], 2)

    # 4. M20 (reverse vs forward iteration convention)
    m_it = {0: (0, 2, 1), 1: (0, 0, 0)}  # reverse: t0 = H - 2*3 + 2, t1 = H - 1*3 + 0 => t1 - t0 = 1
    r_it = vra.register_allocation(m_it, [(0, 1, 0)], II=3, register_count=0, iteration_convention="reverse")
    assert r_it["success"] is True

    # 5. M23 (repeated calls no state contamination)
    r_a = vra.register_allocation(m, e, 4, 2)
    r_b = vra.register_allocation({0: (0, 0, 0)}, [], 2, 1)
    assert r_a["graphs"] != r_b["graphs"]
    assert r_b["outregs"] == {0: -1}

    # 6. M24 (uncolored vertex caught)
    c_unsat = vra.color_interference_graph({0: {1, 2}, 1: {0, 2}, 2: {0, 1}}, 2)
    assert c_unsat["status"] == vra.STATUS_PROVEN_INFEASIBLE

    # 7. M25 (_solve_general_single_destination physical IR non-clobbering)
    # 3 overlapping delay-3 dependencies on 1 PE at II=6: requires >= 2 IRs even when OR survives IR writes
    m_gen_unsat = {i: (0, i, 0) for i in range(6)}
    e_gen_unsat = [(0, 3, 0), (1, 4, 0), (2, 5, 0)]
    r_gen_unsat = vra.register_allocation(
        m_gen_unsat, e_gen_unsat, 6, 1,
        hardware_model=vra.HardwareSpec(output_write_mode="single_destination", ir_preserves_or=True),
    )
    assert r_gen_unsat["status"] == vra.STATUS_PROVEN_INFEASIBLE
    assert r_gen_unsat["proven_infeasible"] is True

    # 8. M26 (conservative rejection never labeled proven infeasible)
    m9 = {0: (0, 0, 0), 1: (0, 1, 0), 2: (0, 2, 0), 3: (1, 1, 0)}
    r_cons = vra.register_allocation(
        m9, [(0, 2, 0), (0, 3, 0)], 3, 1, connections={0: {1}, 1: {0}},
        hardware_model=vra.HardwareSpec(output_write_mode="single_destination", ir_preserves_or=False),
    )
    assert r_cons["status"] == vra.STATUS_CONSERVATIVE_REJECT
    assert r_cons["success"] is None
    assert r_cons["proven_infeasible"] is False

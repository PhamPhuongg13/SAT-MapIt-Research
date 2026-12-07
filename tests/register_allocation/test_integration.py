"""Regression & Stage 2 -> Stage 3 integration tests + paper running example (RA-14)."""

from src import register_allocator_verified as vra
from src.cgra_fixed_ii_verified import solve_fixed_ii
from tests.register_allocation.oracles import ra_z3_constraint_oracle
from tests.register_allocation.simulator import simulate_allocation


def test_stage2_to_stage3_integration_pipeline():
    # DFG -> Fixed-II SAT Mapping -> Verified RA -> Independent Dynamic Simulation
    nodes = ["A", "B", "C", "D", "E"]
    edges = [("A", node, 0) for node in nodes[1:]]
    connections = {0: {1, 2}, 1: {0}, 2: {0}}

    sat_res = solve_fixed_ii(nodes, edges, connections, II=2)
    assert sat_res["sat"] is True

    ra_res = vra.register_allocation(
        mapping=sat_res["mapping"],
        edges=edges,
        II=2,
        register_count=2,
        nodes=nodes,
        connections=connections,
        iteration_convention="absolute",
    )
    assert ra_res["success"] is True
    sim = simulate_allocation(
        nodes, edges, connections, 2, 2, sat_res["mapping"],
        ra_res["assignments"], producer_outregs=ra_res["outregs"],
        convention="absolute",
    )
    assert sim.valid_steady_state is True


def test_paper_running_example_end_to_end_ra():
    # Paper Section 4.2 running example (Figure 3(b), II=3, 2x2 torus, 11 nodes)
    # Literals from PDF p.12:
    # v_{11,1,0,0}, v_{6,2,0,0}, v_{7,3,0,0},
    # v_{2,0,1,0}, v_{1,1,1,1}, v_{8,2,1,0}, v_{3,3,1,1},
    # v_{9,0,2,0}, v_{10,1,2,1}, v_{4,2,2,1}, v_{5,3,2,1}
    # Check against Stage 2's test_paper_running_example coordinates!
    II = 3
    mapping = {
        11: (1, 0, 0),
        6: (2, 0, 0),
        7: (3, 0, 0),
        2: (0, 1, 0),
        1: (1, 1, 1),
        8: (2, 1, 0),
        3: (3, 1, 1),
        9: (0, 2, 0),
        10: (1, 2, 1),
        4: (2, 2, 1),
        5: (3, 2, 1),
    }
    # Edges from tests/test_paper_running_example.py (let's verify exact edges!)
    edges = [
        (1, 10, 0), (10, 11, 0), (10, 1, 1),
        (3, 7, 0), (3, 5, 0), (5, 6, 0), (4, 6, 0),
        (7, 8, 0), (6, 8, 0), (8, 9, 0), (2, 9, 0),
        (7, 3, 1), (6, 4, 1), (9, 2, 1),
    ]
    # Wait: let's verify 2x2 torus connectivity
    conns = {0: {1, 2}, 1: {0, 3}, 2: {0, 3}, 3: {1, 2}}
    # Note: let's check if all edges satisfy Stage 2 validity on this mapping
    nodes = list(range(1, 12))
    res = vra.register_allocation(
        mapping=mapping,
        edges=edges,
        II=II,
        register_count=4,
        nodes=nodes,
        connections=conns,
        iteration_convention="reverse",
    )
    assert res["success"] is True
    z3r = ra_z3_constraint_oracle(nodes, edges, conns, II, 4, mapping, convention="reverse")
    assert z3r["feasible"] is True
    sim = simulate_allocation(
        nodes, edges, conns, II, 4, mapping,
        res["assignments"], producer_outregs=res["outregs"],
        convention="reverse",
    )
    assert sim.valid_steady_state is True

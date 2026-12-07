"""Differential verification tests comparing Official, Original, Learning, Verified, and Oracles (RA-10)."""

from src import register_allocator_verified as vra
from tests.register_allocation.official_adapter import (
    get_pinned_official_dir,
    run_learning_ra,
    run_official_ra_subprocess,
    run_original_ra,
    run_verified_ra,
)
from tests.register_allocation.oracles import ra_bruteforce_oracle, ra_z3_constraint_oracle
from tests.register_allocation.simulator import simulate_allocation


def test_differential_core_matrix():
    official_dir = get_pinned_official_dir()

    scenarios = [
        # 1. Simple chain on 1 PE needing 1 IR
        ("simple_1pe_ir", [0, 1, 2], [(0, 2, 0)], {0: set()}, 3, 1, 1, 1, {0: (0,0,0), 1: (0,1,0), 2: (0,2,0)}, True),
        # 2. Same scenario with R=0 (infeasible)
        ("simple_1pe_r0", [0, 1, 2], [(0, 2, 0)], {0: set()}, 3, 0, 1, 1, {0: (0,0,0), 1: (0,1,0), 2: (0,2,0)}, False),
        # 3. 2x2 diamond with loop-carried edge
        ("diamond_2x2", [0, 1, 2, 3], [(0, 1, 0), (0, 2, 0), (1, 3, 0), (2, 3, 0), (3, 0, 1)],
         {0: {1, 2}, 1: {0, 3}, 2: {0, 3}, 3: {1, 2}}, 3, 2, 2, 2,
         {0: (0,0,0), 1: (1,1,0), 2: (2,1,0), 3: (0,2,0)}, True),
        # 4. High fan-out on same PE (1 producer, 3 IR consumers, R=1) -> Official fails, Verified/Oracle succeed
        ("fanout_3_same_pe_r1", [0, 1, 2, 3, 4], [(0, 2, 0), (0, 3, 0), (0, 4, 0)],
         {0: set()}, 5, 1, 1, 1, {0: (0,0,0), 1: (0,1,0), 2: (0,2,0), 3: (0,3,0), 4: (0,4,0)}, True),
    ]

    for name, nodes, edges, conns, II, rc, cols, rows, mapping, expected in scenarios:
        z3r = ra_z3_constraint_oracle(nodes, edges, conns, II, rc, mapping)
        bfr = ra_bruteforce_oracle(nodes, edges, conns, II, rc, mapping)
        vr = run_verified_ra(mapping, edges, II, rc, nodes=nodes, connections=conns)
        lr = run_learning_ra(mapping, edges, II, rc)

        assert z3r["feasible"] == bfr["feasible"] == vr["success"] == (lr["status"] == "SAT") == expected, name
        if expected:
            sim = simulate_allocation(
                nodes, edges, conns, II, rc, mapping,
                vr["assignments"], producer_outregs=vr["outregs"],
            )
            assert sim.valid_steady_state is True, name

        if official_dir is not None and name != "fanout_3_same_pe_r1":
            off = run_official_ra_subprocess(official_dir, mapping, edges, II, rc, cols=cols, rows=rows)
            orig = run_original_ra(mapping, edges, II, rc, cols=cols, rows=rows)
            if expected:
                assert off["status"] == orig["status"] == "SAT", name
            else:
                # Official exits on R=0 because colors_needed=1 > 0
                assert off["status"] == orig["status"] == "EXIT_0", name

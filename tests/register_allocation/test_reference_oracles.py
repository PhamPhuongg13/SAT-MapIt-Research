"""Tests cross-checking the two independent RA reference oracles (RA-09)."""

from tests.register_allocation.oracles import ra_bruteforce_oracle, ra_z3_constraint_oracle
from tests.register_allocation.simulator import HardwareModel, simulate_allocation


def test_oracles_agree_across_hardware_modes():
    cases = [
        # Simple same-PE IR feasible at R=1
        ([0, 1, 2], [(0, 2, 0)], {0: set()}, 3, 1, {0: (0,0,0), 1: (0,1,0), 2: (0,2,0)}),
        # Two overlapping IRs infeasible at R=1, feasible at R=2
        ([0, 1, 2, 3], [(0, 2, 0), (1, 3, 0)], {0: set()}, 4, 1, {0: (0,0,0), 1: (0,1,0), 2: (0,2,0), 3: (0,3,0)}),
        ([0, 1, 2, 3], [(0, 2, 0), (1, 3, 0)], {0: set()}, 4, 2, {0: (0,0,0), 1: (0,1,0), 2: (0,2,0), 3: (0,3,0)}),
        # Cross-PE + same-PE IR where node 1 has cross-PE consumer 4
        ([0, 1, 2, 3, 4], [(0, 2, 0), (0, 3, 0), (1, 4, 0)], {0: {1}, 1: {0}}, 3, 1,
         {0: (0,0,0), 1: (0,1,0), 2: (0,2,0), 3: (1,1,0), 4: (1,2,0)}),
    ]
    for nodes, edges, conns, II, rc, mapping in cases:
        for mode in ("always_write_or", "single_destination"):
            hw = HardwareModel(output_write_mode=mode)
            bf = ra_bruteforce_oracle(nodes, edges, conns, II, rc, mapping, hw=hw)
            z3r = ra_z3_constraint_oracle(nodes, edges, conns, II, rc, mapping, hw=hw)
            assert z3r["status"] in ("PROVEN_FEASIBLE", "PROVEN_INFEASIBLE")
            assert bf["feasible"] == z3r["feasible"]
            if bf["feasible"]:
                for oracle_res in (bf, z3r):
                    sim = simulate_allocation(
                        nodes, edges, conns, II, rc, mapping,
                        oracle_res["witness"]["assignments"],
                        producer_outregs=oracle_res["witness"]["outregs"],
                        hw=hw,
                    )
                    assert sim.valid_steady_state is True

    # RA-CE-009 explicit check:
    # - R=1, always_write_or (M_abstract): feasible via simultaneous OR + IR[0] on node 0
    # - R=1, single_destination (M_isa_general): feasible via node 0 writing OR and node 1 writing dummy IR[0]
    # - R=0, single_destination: infeasible (node 1 cannot avoid clobbering OR)
    m9 = {0: (0, 0, 0), 1: (0, 1, 0), 2: (0, 2, 0), 3: (1, 1, 0)}
    e9 = [(0, 2, 0), (0, 3, 0)]
    c9 = {0: {1}, 1: {0}}
    hw_abs = HardwareModel(output_write_mode="always_write_or")
    hw_gen = HardwareModel(output_write_mode="single_destination")
    assert ra_bruteforce_oracle([0, 1, 2, 3], e9, c9, 3, 1, m9, hw=hw_abs)["feasible"] is True
    assert ra_z3_constraint_oracle([0, 1, 2, 3], e9, c9, 3, 1, m9, hw=hw_abs)["feasible"] is True
    assert ra_bruteforce_oracle([0, 1, 2, 3], e9, c9, 3, 0, m9, hw=hw_gen)["feasible"] is False
    assert ra_z3_constraint_oracle([0, 1, 2, 3], e9, c9, 3, 0, m9, hw=hw_gen)["feasible"] is False
    bf_gen = ra_bruteforce_oracle([0, 1, 2, 3], e9, c9, 3, 1, m9, hw=hw_gen)
    z3_gen = ra_z3_constraint_oracle([0, 1, 2, 3], e9, c9, 3, 1, m9, hw=hw_gen)
    assert bf_gen["feasible"] is True and z3_gen["feasible"] is True
    for oracle_res in (bf_gen, z3_gen):
        sim9 = simulate_allocation(
            [0, 1, 2, 3], e9, c9, 3, 1, m9,
            oracle_res["witness"]["assignments"],
            producer_outregs=oracle_res["witness"]["outregs"],
            hw=hw_gen,
        )
        assert sim9.valid_steady_state is True


def test_oracles_agree_under_wbr_and_nop_clobber():
    from src import register_allocator_verified as vra
    # Agent G Findings 1 & 3 regression: WBR cross-PE OR & nop_preserves_or=False delta=1
    m_wbr = {0: (0, 0, 0), 1: (0, 1, 0), 2: (1, 1, 0)}
    e_wbr = [(0, 2, 0)]
    c_wbr = {0: {1}, 1: {0}}
    hw_wbr = HardwareModel(rw_order="write_before_read")
    assert ra_bruteforce_oracle([0, 1, 2], e_wbr, c_wbr, 2, 1, m_wbr, hw=hw_wbr)["feasible"] is False
    assert ra_z3_constraint_oracle([0, 1, 2], e_wbr, c_wbr, 2, 1, m_wbr, hw=hw_wbr)["feasible"] is False

    m_nop = {0: (0, 0, 0), 1: (1, 1, 0)}
    e_nop = [(0, 1, 0)]
    hw_nop = HardwareModel(nop_preserves_or=False)
    bf_nop = ra_bruteforce_oracle([0, 1], e_nop, c_wbr, 2, 1, m_nop, hw=hw_nop)
    z3_nop = ra_z3_constraint_oracle([0, 1], e_nop, c_wbr, 2, 1, m_nop, hw=hw_nop)
    vr_nop = vra.register_allocation(m_nop, e_nop, 2, 1, connections=c_wbr, hardware_model=vra.HardwareSpec(nop_preserves_or=False))
    assert bf_nop["feasible"] is True and z3_nop["feasible"] is True and vr_nop["success"] is True
    assert simulate_allocation([0, 1], e_nop, c_wbr, 2, 1, m_nop, vr_nop["assignments"], producer_outregs=vr_nop["outregs"], hw=hw_nop).valid_steady_state is True

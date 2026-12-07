"""Tests for register assignment, ISA semantics, and single-dest conflicts (RA-07)."""

from src import register_allocator as learn_ra
from src import register_allocator_verified as vra
from tests.register_allocation.official_adapter import run_original_ra
from tests.register_allocation.simulator import HardwareModel, simulate_allocation


def test_cross_pe_plus_same_pe_ir_architecture_split():
    # Valid Stage 2 mapping:
    # PE0: 0@0, 1@1, 2@2; PE1: 3@1, 4@2
    # 0->2 (same-PE IR), 0->3 (cross-PE OR, delta=1), 1->4 (cross-PE OR, delta=1)
    mapping = {0: (0, 0, 0), 1: (0, 1, 0), 2: (0, 2, 0), 3: (1, 1, 0), 4: (1, 2, 0)}
    edges = [(0, 2, 0), (0, 3, 0), (1, 4, 0)]
    conns = {0: {1}, 1: {0}}
    nodes = list(mapping.keys())

    # Under always_write_or: feasible and simulates cleanly
    v_abs = vra.register_allocation(mapping, edges, II=3, register_count=1, connections=conns)
    assert v_abs["success"] is True
    sim_abs = simulate_allocation(
        nodes, edges, conns, 3, 1, mapping, v_abs["assignments"],
        producer_outregs=v_abs["outregs"],
        hw=HardwareModel(output_write_mode="always_write_or"),
    )
    assert sim_abs.valid_steady_state is True

    # Under conservative single_destination: returns CONSERVATIVE_REJECT (not PROVEN_INFEASIBLE!)
    v_cons = vra.register_allocation(
        mapping, edges, II=3, register_count=1, connections=conns,
        hardware_model=vra.HardwareSpec(output_write_mode="single_destination", ir_preserves_or=False),
    )
    assert v_cons["status"] == vra.STATUS_CONSERVATIVE_REJECT
    assert v_cons["success"] is None
    assert v_cons["proven_infeasible"] is False
    assert v_cons["failure_reason"] == "SIMULTANEOUS_OR_IR_CONSERVATIVE_CONFLICT"

    # Under general single_destination: proven infeasible (1->4 requires 1 to write OR)
    v_gen = vra.register_allocation(
        mapping, edges, II=3, register_count=1, connections=conns,
        hardware_model=vra.HardwareSpec(output_write_mode="single_destination", ir_preserves_or=True),
    )
    assert v_gen["status"] == vra.STATUS_PROVEN_INFEASIBLE
    assert v_gen["success"] is False
    assert v_gen["proven_infeasible"] is True

    # Official/original RA returns SAT, which fails simulation under single_destination!
    o_res = run_original_ra(mapping, edges, II=3, register_count=1, cols=2, rows=1)
    assert o_res["status"] == "SAT"
    sim_orig_isa = simulate_allocation(
        nodes, edges, conns, 3, 1, mapping, o_res["assignments"],
        producer_outregs=o_res["outregs"],
        hw=HardwareModel(output_write_mode="single_destination"),
    )
    assert sim_orig_isa.valid_steady_state is False


def test_duplicate_operand_same_producer_on_same_pe():
    # Node 2 consumes node 0 for both LOp and ROp (e.g. x*x) with intervening node 1
    mapping = {0: (0, 0, 0), 1: (0, 1, 0), 2: (0, 2, 0)}
    edges = [(0, 2, 0)]
    op_inputs = {0: (-1, -1, -1), 1: (-1, -1, -1), 2: (0, 0, -1)}
    o_res = run_original_ra(mapping, edges, II=3, register_count=1, cols=1, rows=1, operand_inputs=op_inputs)
    assert o_res["status"] == "SAT"
    assert o_res["inst_ops"][2]["opA"] == o_res["inst_ops"][2]["opB"] == 0


def test_general_single_destination_and_conservative_edge_cases():
    # 1. R=0 in M_isa_conservative conflict returns PROVEN_INFEASIBLE (since 0 registers cannot preserve anything)
    m_conf = {0: (0, 0, 0), 1: (0, 1, 0), 2: (0, 2, 0), 3: (1, 1, 0), 4: (1, 2, 0)}
    e_conf = [(0, 2, 0), (0, 3, 0), (1, 4, 0)]
    conns = {0: {1}, 1: {0}}
    r_cons_r0 = vra.register_allocation(
        m_conf, e_conf, II=3, register_count=0, connections=conns,
        hardware_model=vra.HardwareSpec(output_write_mode="single_destination", ir_preserves_or=False),
    )
    assert r_cons_r0["status"] == vra.STATUS_PROVEN_INFEASIBLE
    assert r_cons_r0["proven_infeasible"] is True

    # 2. M_isa_conservative coloring failure at R=1 returns CONSERVATIVE_REJECT (not PROVEN_INFEASIBLE)
    m_ov = {0: (0, 0, 0), 1: (0, 1, 0), 2: (0, 2, 0), 3: (0, 3, 0)}
    r_cons_col = vra.register_allocation(
        m_ov, [(0, 2, 0), (1, 3, 0)], II=4, register_count=1,
        hardware_model=vra.HardwareSpec(output_write_mode="single_destination", ir_preserves_or=False),
    )
    assert r_cons_col["status"] == vra.STATUS_CONSERVATIVE_REJECT
    assert r_cons_col["success"] is None
    assert r_cons_col["proven_infeasible"] is False

    # 3. M_isa_general with R=0, nop_preserves_or=False, write_before_read, and timeout_seconds
    m_ir = {0: (0, 0, 0), 1: (0, 1, 0), 2: (0, 2, 0)}
    r_gen_r0 = vra.register_allocation(
        m_ir, [(0, 2, 0)], II=3, register_count=0,
        hardware_model=vra.HardwareSpec(output_write_mode="single_destination", ir_preserves_or=True),
    )
    assert r_gen_r0["status"] == vra.STATUS_PROVEN_INFEASIBLE

    m_idle = {0: (0, 0, 0), 2: (0, 2, 0)}
    r_gen_nop = vra.register_allocation(
        m_idle, [(0, 2, 0)], II=3, register_count=1,
        hardware_model=vra.HardwareSpec(output_write_mode="single_destination", ir_preserves_or=True, nop_preserves_or=False),
    )
    assert r_gen_nop["status"] == vra.STATUS_PROVEN_FEASIBLE
    assert r_gen_nop["assignments"][(0, 2, 0)]["type"] == "IR"

    r_gen_wbr = vra.register_allocation(
        m_idle, [(0, 2, 0)], II=3, register_count=1,
        hardware_model=vra.HardwareSpec(rw_order="write_before_read", output_write_mode="single_destination", ir_preserves_or=True),
    )
    assert r_gen_wbr["status"] == vra.STATUS_PROVEN_FEASIBLE
    assert simulate_allocation(
        [0, 2], [(0, 2, 0)], {0: set()}, 3, 1, m_idle,
        r_gen_wbr["assignments"], producer_outregs=r_gen_wbr["outregs"],
        hw=HardwareModel(rw_order="write_before_read", output_write_mode="single_destination"),
    ).valid_steady_state is True

    # Under WBR + nop_preserves_or=False, idle cycle 1 clobbers OR so IR is mandatory
    r_gen_wbr_nop_false = vra.register_allocation(
        m_idle, [(0, 2, 0)], II=3, register_count=1,
        hardware_model=vra.HardwareSpec(
            rw_order="write_before_read", output_write_mode="single_destination",
            ir_preserves_or=True, nop_preserves_or=False,
        ),
    )
    assert r_gen_wbr_nop_false["status"] == vra.STATUS_PROVEN_FEASIBLE
    assert r_gen_wbr_nop_false["assignments"][(0, 2, 0)]["type"] == "IR"

    r_gen_wbr_nop = vra.register_allocation(
        {0: (0, 0, 0), 1: (1, 1, 0)}, [(0, 1, 0)], II=2, register_count=1, connections=conns,
        hardware_model=vra.HardwareSpec(rw_order="write_before_read", output_write_mode="single_destination", ir_preserves_or=True, nop_preserves_or=True),
    )
    # node 0@0 -> 1@1 cross-PE OR under WBR preserves OR since pe0 is idle at cycle 1 & nop_preserves_or=True
    assert r_gen_wbr_nop["status"] == vra.STATUS_PROVEN_FEASIBLE

    r_gen_to0 = vra.register_allocation(
        m_ir, [(0, 2, 0)], II=3, register_count=1,
        hardware_model=vra.HardwareSpec(output_write_mode="single_destination", ir_preserves_or=True),
        timeout_seconds=0.0,
    )
    assert r_gen_to0["status"] == vra.STATUS_TIMEOUT

    r_gen_t1 = vra.register_allocation(
        m_ir, [(0, 2, 0)], II=3, register_count=1,
        hardware_model=vra.HardwareSpec(output_write_mode="single_destination", ir_preserves_or=True),
        timeout_seconds=1.0,
    )
    assert r_gen_t1["status"] == vra.STATUS_PROVEN_FEASIBLE

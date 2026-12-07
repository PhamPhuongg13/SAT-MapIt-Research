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

    # Under single_destination ISA: infeasible because node 0 must feed cross-PE OR and same-PE IR
    v_isa = vra.register_allocation(
        mapping, edges, II=3, register_count=1, connections=conns,
        hardware_model=vra.HardwareSpec(output_write_mode="single_destination"),
    )
    assert v_isa["success"] is False
    assert v_isa["failure_reason"] == "SIMULTANEOUS_OR_IR_UNSUPPORTED_IN_SINGLE_DEST"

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

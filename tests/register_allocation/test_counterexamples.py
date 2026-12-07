"""Deterministic regression tests for all confirmed Stage 3 counterexamples (RA-CE-001..008)."""

import json
from pathlib import Path
import pytest

from src import register_allocator as learn_ra
from src import register_allocator_original as orig_ra
from src import register_allocator_verified as vra
from tests.register_allocation.official_adapter import (
    get_pinned_official_dir,
    run_official_ra_subprocess,
    run_original_ra,
)
from tests.register_allocation.oracles import ra_bruteforce_oracle, ra_z3_constraint_oracle
from tests.register_allocation.simulator import HardwareModel, simulate_allocation


CE_DIR = Path("docs/03_register_allocation/counterexamples")


def test_ra_ce_001_tmp_max_drops_vertices_silent_corruption():
    """RA-CE-001: Official/Original tmp_max bug drops isolated interval -> silent corruption."""
    mapping = {0: (0, 0, 0), 1: (0, 1, 0), 2: (0, 2, 0), 3: (0, 3, 0), 4: (0, 4, 0)}
    edges = [(0, 2, 0), (2, 4, 0), (3, 0, 1)]
    op_inputs = {0: (3, -1, -1), 1: (-1, -1, -1), 2: (0, -1, -1), 3: (-1, -1, -1), 4: (2, -1, -1)}
    nodes = [0, 1, 2, 3, 4]
    conns = {0: set()}

    orig = run_original_ra(mapping, edges, II=5, register_count=2, cols=1, rows=1, operand_inputs=op_inputs)
    assert orig["status"] == "SAT"
    assert orig["outregs"][0] == -1  # Dropped from peo! Left as ROUT!
    sim_orig = simulate_allocation(nodes, edges, conns, 5, 2, mapping, orig["assignments"], producer_outregs=orig["outregs"])
    assert sim_orig.valid_steady_state is False
    assert any(e["kind"] == "TOKEN_MISMATCH" for e in sim_orig.errors)

    official_dir = get_pinned_official_dir()
    if official_dir is not None:
        off = run_official_ra_subprocess(official_dir, mapping, edges, II=5, register_count=2, cols=1, rows=1, operand_inputs=op_inputs)
        assert off["status"] == "SAT"
        assert off["outregs"][0] == -1

    vr = vra.register_allocation(mapping, edges, II=5, register_count=2, nodes=nodes, connections=conns)
    assert vr["success"] is True
    assert simulate_allocation(nodes, edges, conns, 5, 2, mapping, vr["assignments"], producer_outregs=vr["outregs"]).valid_steady_state
    assert ra_z3_constraint_oracle(nodes, edges, conns, 5, 2, mapping)["feasible"] is True


def test_ra_ce_002_unmerged_intervals_overwrite_and_false_negative():
    """RA-CE-002: Unmerged same-producer intervals cause false negative at R=2 and silent corruption at R=3."""
    mapping = {0: (0, 0, 0), 1: (0, 1, 0), 2: (0, 2, 0), 3: (0, 3, 0)}
    edges = [(0, 3, 0), (0, 2, 0), (2, 0, 1)]
    op_inputs = {0: (2, -1, -1), 1: (-1, -1, -1), 2: (0, -1, -1), 3: (0, -1, -1)}
    nodes = [0, 1, 2, 3]
    conns = {0: set()}

    # R=2: Official/Original false negative (EXIT_0) while oracle & verified succeed
    orig_r2 = run_original_ra(mapping, edges, II=4, register_count=2, cols=1, rows=1, operand_inputs=op_inputs)
    assert orig_r2["status"] == "EXIT_0"
    vr_r2 = vra.register_allocation(mapping, edges, II=4, register_count=2, nodes=nodes, connections=conns)
    assert vr_r2["success"] is True
    assert ra_bruteforce_oracle(nodes, edges, conns, 4, 2, mapping)["feasible"] is True

    # R=3: Official/Original returns SAT with outreg[0] == outreg[2] == 0 -> silent corruption!
    orig_r3 = run_original_ra(mapping, edges, II=4, register_count=3, cols=1, rows=1, operand_inputs=op_inputs)
    assert orig_r3["status"] == "SAT"
    assert orig_r3["outregs"][0] == orig_r3["outregs"][2] == 0
    sim_orig_r3 = simulate_allocation(nodes, edges, conns, 4, 3, mapping, orig_r3["assignments"], producer_outregs=orig_r3["outregs"])
    assert sim_orig_r3.valid_steady_state is False

    vr_r3 = vra.register_allocation(mapping, edges, II=4, register_count=3, nodes=nodes, connections=conns)
    assert vr_r3["success"] is True
    assert simulate_allocation(nodes, edges, conns, 4, 3, mapping, vr_r3["assignments"], producer_outregs=vr_r3["outregs"]).valid_steady_state


def test_ra_ce_003_need_register_crashes_on_same_cycle_self_loop():
    """RA-CE-003: Official/Original needRegister exits on valid self-loop time_s == time_d."""
    mapping = {0: (0, 0, 0)}
    edges = [(0, 0, 1)]
    op_inputs = {0: (0, -1, -1)}
    orig = run_original_ra(mapping, edges, II=1, register_count=0, cols=1, rows=1, operand_inputs=op_inputs)
    assert orig["status"] == "EXIT_0"

    vr = vra.register_allocation(mapping, edges, II=1, register_count=0, nodes=[0], connections={0: set()})
    assert vr["success"] is True
    assert simulate_allocation([0], edges, {0: set()}, 1, 0, mapping, vr["assignments"], producer_outregs=vr["outregs"]).valid_steady_state


def test_ra_ce_004_asymmetric_wrap_around_overlap():
    """RA-CE-004: Official/Original generateOverlaps adds false edge depending on edge order."""
    mapping = {0: (0, 0, 0), 1: (0, 1, 0), 2: (0, 2, 0), 3: (0, 3, 0)}
    op_inputs = {0: (2, -1, -1), 1: (-1, -1, -1), 2: (0, -1, -1), 3: (-1, -1, -1)}
    nodes = [0, 1, 2, 3]

    orig_ab = run_original_ra(mapping, [(2, 0, 1), (0, 2, 0)], II=4, register_count=1, cols=1, rows=1, operand_inputs=op_inputs)
    orig_ba = run_original_ra(mapping, [(0, 2, 0), (2, 0, 1)], II=4, register_count=1, cols=1, rows=1, operand_inputs=op_inputs)
    assert orig_ab["status"] == "EXIT_0"
    assert orig_ba["status"] == "SAT"

    vr_ab = vra.register_allocation(mapping, [(2, 0, 1), (0, 2, 0)], II=4, register_count=1, nodes=nodes, connections={0: set()})
    vr_ba = vra.register_allocation(mapping, [(0, 2, 0), (2, 0, 1)], II=4, register_count=1, nodes=nodes, connections={0: set()})
    assert vr_ab["success"] is True and vr_ba["success"] is True


def test_ra_ce_005_max_degree_plus_1_false_negative():
    """RA-CE-005: Official/Original exit on P3 (R=2) and K1,4 (R=4) because max_degree+1 > R."""
    # P3 at II=5, R=2
    m_p3 = {i: (0, i, 0) for i in range(5)}
    e_p3 = [(0, 2, 0), (1, 3, 0), (2, 4, 0)]
    orig = run_original_ra(m_p3, e_p3, II=5, register_count=2, cols=1, rows=1)
    assert orig["status"] == "EXIT_0"
    vr = vra.register_allocation(m_p3, e_p3, II=5, register_count=2, nodes=list(range(5)), connections={0: set()})
    assert vr["success"] is True
    assert simulate_allocation(list(range(5)), e_p3, {0: set()}, 5, 2, m_p3, vr["assignments"], producer_outregs=vr["outregs"]).valid_steady_state

    # K1,4 at II=9, R=4 (paper's actual rf_size=4)
    m_k14 = {i: (0, i, 0) for i in range(9)}
    e_k14 = [(0, 8, 0), (1, 3, 0), (3, 5, 0), (5, 7, 0), (7, 0, 1)]
    orig4 = run_original_ra(m_k14, e_k14, II=9, register_count=4, cols=1, rows=1)
    assert orig4["status"] == "EXIT_0"
    vr4 = vra.register_allocation(m_k14, e_k14, II=9, register_count=4, nodes=list(range(9)), connections={0: set()})
    assert vr4["success"] is True


def test_ra_ce_006_single_destination_isa_simultaneous_or_ir():
    """RA-CE-006: Simultaneous cross-PE OR + same-PE IR fails under Single-Destination ISA."""
    mapping = {0: (0, 0, 0), 1: (0, 1, 0), 2: (0, 2, 0), 3: (1, 1, 0), 4: (1, 2, 0)}
    edges = [(0, 2, 0), (0, 3, 0), (1, 4, 0)]
    conns = {0: {1}, 1: {0}}
    nodes = [0, 1, 2, 3, 4]

    # Abstract model succeeds
    vr_abs = vra.register_allocation(mapping, edges, II=3, register_count=1, nodes=nodes, connections=conns)
    assert vr_abs["success"] is True
    assert simulate_allocation(nodes, edges, conns, 3, 1, mapping, vr_abs["assignments"], producer_outregs=vr_abs["outregs"]).valid_steady_state

    # Single-destination ISA: Official/Original/Learning produce invalid witness; Verified detects conflict
    orig = run_original_ra(mapping, edges, II=3, register_count=1, cols=2, rows=1)
    assert orig["status"] == "SAT"
    assert not simulate_allocation(
        nodes, edges, conns, 3, 1, mapping, orig["assignments"], producer_outregs=orig["outregs"],
        hw=HardwareModel(output_write_mode="single_destination"),
    ).valid_steady_state

    lr = learn_ra.register_allocation(mapping, edges, II=3, register_count=1)
    assert lr["success"] is True
    assert not simulate_allocation(
        nodes, edges, conns, 3, 1, mapping, lr["assignments"],
        hw=HardwareModel(output_write_mode="single_destination"),
    ).valid_steady_state

    vr_isa = vra.register_allocation(
        mapping, edges, II=3, register_count=1, nodes=nodes, connections=conns,
        hardware_model=vra.HardwareSpec(output_write_mode="single_destination"),
    )
    assert vr_isa["success"] is False
    assert vr_isa["failure_reason"] == "SIMULTANEOUS_OR_IR_UNSUPPORTED_IN_SINGLE_DEST"
    assert ra_z3_constraint_oracle(
        nodes, edges, conns, 3, 1, mapping,
        hw=HardwareModel(output_write_mode="single_destination"),
    )["feasible"] is False


def test_ra_ce_007_official_shared_class_state_and_oob_color_range():
    """RA-CE-007: Official RegisterAllocator shares class-level interference_graphs dict."""
    orig_ra.RegisterAllocator.interference_graphs.clear()
    try:
        m1 = {0: (0, 0, 0), 1: (0, 1, 0), 2: (0, 2, 0)}
        ra1 = orig_ra.adapt_mapping(m1, [(0, 2, 0)], {0:(-1,-1,-1), 1:(-1,-1,-1), 2:(0,-1,-1)}, 3, 1, 1, 2)
        g1 = ra1.generate_interference_graphs(ra1.kernel, 1, ra1.DFG, ra1.instructions, 2)
        ra1.add_interference_graphs(g1)

        m2 = {10: (0, 0, 0)}
        ra2 = orig_ra.adapt_mapping(m2, [], {10:(-1,-1,-1)}, 2, 1, 1, 2)
        g2 = ra2.generate_interference_graphs(ra2.kernel, 1, ra2.DFG, ra2.instructions, 2)
        ra2.add_interference_graphs(g2)

        # ra2 sees ra1's PE 0 interference graph!
        assert len(ra2.interference_graphs[0].intervals) == 1
        assert ra2.interference_graphs[0].intervals[0].source.nodeid == 0
    finally:
        orig_ra.RegisterAllocator.interference_graphs.clear()


def test_ra_ce_008_learning_ra_validation_and_translation_gaps():
    """RA-CE-008: Learning RA skips delay validation on cross-PE/OR edges, overwrites C2, fails shifted is_overlap."""
    # 1. Invalid cross-PE delay=2 on II=1? Wait cross-PE delay=0 on II=2
    assert learn_ra.register_allocation({0: (0, 0, 0), 1: (1, 0, 0)}, [(0, 1, 0)], II=2, register_count=1)["success"] is True
    with pytest.raises(ValueError):
        vra.register_allocation({0: (0, 0, 0), 1: (1, 0, 0)}, [(0, 1, 0)], II=2, register_count=1)

    # 2. C2 resource collision silently overwritten in learning RA
    assert learn_ra.register_allocation({0: (0, 0, 0), 1: (0, 0, 1)}, [], II=2, register_count=1)["success"] is True
    with pytest.raises(ValueError, match="Resource collision"):
        vra.register_allocation({0: (0, 0, 0), 1: (0, 0, 1)}, [], II=2, register_count=1)

    # 3. Periodic translation invariance failure in learning is_overlap
    assert learn_ra.is_overlap((0, 1), (1, 3), 2) is True
    assert learn_ra.is_overlap((0, 1), (3, 5), 2) is False
    assert vra.is_overlap((0, 1), (3, 5), 2) is True


def test_counterexample_json_files_present_and_valid():
    files = sorted(CE_DIR.glob("RA-CE-*.json"))
    assert len(files) >= 8
    for f in files:
        data = json.loads(f.read_text())
        assert data["id"].startswith("RA-CE-")
        assert data["classification"] == "CONFIRMED"

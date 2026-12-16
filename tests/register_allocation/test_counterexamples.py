"""Deterministic regression tests for all confirmed Stage 3 counterexamples (RA-CE-001..009)."""

import json
from pathlib import Path
import subprocess
import sys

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
    official_dir = get_pinned_official_dir()
    mapping = {0: (0, 0, 0), 1: (0, 1, 0), 2: (0, 2, 0), 3: (0, 3, 0), 4: (0, 4, 0)}
    edges = [(0, 2, 0), (2, 4, 0), (3, 0, 1)]
    op_inputs = {0: (3, -1, -1), 1: (-1, -1, -1), 2: (0, -1, -1), 3: (-1, -1, -1), 4: (2, -1, -1)}
    nodes = [0, 1, 2, 3, 4]
    conns = {0: set()}

    orig = run_original_ra(mapping, edges, II=5, register_count=2, cols=1, rows=1, operand_inputs=op_inputs)
    assert orig["status"] == "SAT"
    assert orig["outregs"][0] == -1
    sim_orig = simulate_allocation(nodes, edges, conns, 5, 2, mapping, orig["assignments"], producer_outregs=orig["outregs"])
    assert sim_orig.valid_steady_state is False
    assert any(e["kind"] == "TOKEN_MISMATCH" for e in sim_orig.errors)

    if official_dir is not None:
        off = run_official_ra_subprocess(official_dir, mapping, edges, II=5, register_count=2, cols=1, rows=1, operand_inputs=op_inputs)
        assert off["status"] == "SAT"
        assert off["outregs"][0] == -1
        assert simulate_allocation(nodes, edges, conns, 5, 2, mapping, off["assignments"], producer_outregs=off["outregs"]).valid_steady_state is False

    vr = vra.register_allocation(mapping, edges, II=5, register_count=2, nodes=nodes, connections=conns)
    assert vr["status"] == vra.STATUS_PROVEN_FEASIBLE
    assert simulate_allocation(nodes, edges, conns, 5, 2, mapping, vr["assignments"], producer_outregs=vr["outregs"]).valid_steady_state
    assert ra_z3_constraint_oracle(nodes, edges, conns, 5, 2, mapping)["feasible"] is True


def test_ra_ce_002_unmerged_intervals_overwrite_and_false_negative():
    """RA-CE-002: Unmerged same-producer intervals cause false negative at R=2 and silent corruption at R=3."""
    official_dir = get_pinned_official_dir()
    mapping = {0: (0, 0, 0), 1: (0, 1, 0), 2: (0, 2, 0), 3: (0, 3, 0)}
    edges = [(0, 3, 0), (0, 2, 0), (2, 0, 1)]
    op_inputs = {0: (2, -1, -1), 1: (-1, -1, -1), 2: (0, -1, -1), 3: (0, -1, -1)}
    nodes = [0, 1, 2, 3]
    conns = {0: set()}

    orig_r2 = run_original_ra(mapping, edges, II=4, register_count=2, cols=1, rows=1, operand_inputs=op_inputs)
    if official_dir is not None:
        off_r2 = run_official_ra_subprocess(official_dir, mapping, edges, II=4, register_count=2, cols=1, rows=1, operand_inputs=op_inputs)
        assert off_r2["status"] == "EXIT_0"
    assert orig_r2["status"] == "EXIT_0"
    vr_r2 = vra.register_allocation(mapping, edges, II=4, register_count=2, nodes=nodes, connections=conns)
    assert vr_r2["status"] == vra.STATUS_PROVEN_FEASIBLE
    assert ra_bruteforce_oracle(nodes, edges, conns, 4, 2, mapping)["feasible"] is True

    orig_r3 = run_original_ra(mapping, edges, II=4, register_count=3, cols=1, rows=1, operand_inputs=op_inputs)
    if official_dir is not None:
        off_r3 = run_official_ra_subprocess(official_dir, mapping, edges, II=4, register_count=3, cols=1, rows=1, operand_inputs=op_inputs)
        assert off_r3["status"] == "SAT"
    assert orig_r3["status"] == "SAT"
    assert orig_r3["outregs"][0] == orig_r3["outregs"][2] == 0
    if official_dir is not None:
        assert off_r3["outregs"][0] == off_r3["outregs"][2] == 0
        assert simulate_allocation(nodes, edges, conns, 4, 3, mapping, off_r3["assignments"], producer_outregs=off_r3["outregs"]).valid_steady_state is False

    vr_r3 = vra.register_allocation(mapping, edges, II=4, register_count=3, nodes=nodes, connections=conns)
    assert vr_r3["status"] == vra.STATUS_PROVEN_FEASIBLE
    assert simulate_allocation(nodes, edges, conns, 4, 3, mapping, vr_r3["assignments"], producer_outregs=vr_r3["outregs"]).valid_steady_state


def test_ra_ce_003_need_register_crashes_on_same_cycle_self_loop():
    """RA-CE-003: Official/Original needRegister exits on valid self-loop time_s == time_d."""
    official_dir = get_pinned_official_dir()
    mapping = {0: (0, 0, 0)}
    edges = [(0, 0, 1)]
    op_inputs = {0: (0, -1, -1)}

    orig = run_original_ra(mapping, edges, II=1, register_count=0, cols=1, rows=1, operand_inputs=op_inputs)
    if official_dir is not None:
        off = run_official_ra_subprocess(official_dir, mapping, edges, II=1, register_count=0, cols=1, rows=1, operand_inputs=op_inputs)
        assert off["status"] == "EXIT_0"
    assert orig["status"] == "EXIT_0"

    vr = vra.register_allocation(mapping, edges, II=1, register_count=0, nodes=[0], connections={0: set()})
    assert vr["status"] == vra.STATUS_PROVEN_FEASIBLE
    assert simulate_allocation([0], edges, {0: set()}, 1, 0, mapping, vr["assignments"], producer_outregs=vr["outregs"]).valid_steady_state


def test_ra_ce_004_asymmetric_wrap_around_overlap():
    """RA-CE-004: Official/Original generateOverlaps adds false edge depending on edge order."""
    official_dir = get_pinned_official_dir()
    mapping = {0: (0, 0, 0), 1: (0, 1, 0), 2: (0, 2, 0), 3: (0, 3, 0)}
    op_inputs = {0: (2, -1, -1), 1: (-1, -1, -1), 2: (0, -1, -1), 3: (-1, -1, -1)}
    nodes = [0, 1, 2, 3]

    orig_ab = run_original_ra(mapping, [(2, 0, 1), (0, 2, 0)], II=4, register_count=1, cols=1, rows=1, operand_inputs=op_inputs)
    orig_ba = run_original_ra(mapping, [(0, 2, 0), (2, 0, 1)], II=4, register_count=1, cols=1, rows=1, operand_inputs=op_inputs)
    assert orig_ab["status"] == "EXIT_0"
    assert orig_ba["status"] == "SAT"
    if official_dir is not None:
        off_ab = run_official_ra_subprocess(official_dir, mapping, [(2, 0, 1), (0, 2, 0)], II=4, register_count=1, cols=1, rows=1, operand_inputs=op_inputs)
        off_ba = run_official_ra_subprocess(official_dir, mapping, [(0, 2, 0), (2, 0, 1)], II=4, register_count=1, cols=1, rows=1, operand_inputs=op_inputs)
        assert off_ab["status"] == "EXIT_0"
        assert off_ba["status"] == "SAT"

    vr_ab = vra.register_allocation(mapping, [(2, 0, 1), (0, 2, 0)], II=4, register_count=1, nodes=nodes, connections={0: set()})
    vr_ba = vra.register_allocation(mapping, [(0, 2, 0), (2, 0, 1)], II=4, register_count=1, nodes=nodes, connections={0: set()})
    assert vr_ab["status"] == vr_ba["status"] == vra.STATUS_PROVEN_FEASIBLE


def test_ra_ce_005_max_degree_plus_1_false_negative():
    """RA-CE-005: Official/Original exit on P3 (R=2) and K1,4 (R=4) because max_degree+1 > R."""
    official_dir = get_pinned_official_dir()
    m_p3 = {i: (0, i, 0) for i in range(5)}
    e_p3 = [(0, 2, 0), (1, 3, 0), (2, 4, 0)]
    orig = run_original_ra(m_p3, e_p3, II=5, register_count=2, cols=1, rows=1)
    assert orig["status"] == "EXIT_0"
    if official_dir is not None:
        off = run_official_ra_subprocess(official_dir, m_p3, e_p3, II=5, register_count=2, cols=1, rows=1)
        assert off["status"] == "EXIT_0"

    vr = vra.register_allocation(m_p3, e_p3, II=5, register_count=2, nodes=list(range(5)), connections={0: set()})
    assert vr["status"] == vra.STATUS_PROVEN_FEASIBLE
    assert simulate_allocation(list(range(5)), e_p3, {0: set()}, 5, 2, m_p3, vr["assignments"], producer_outregs=vr["outregs"]).valid_steady_state

    m_k14 = {i: (0, i, 0) for i in range(9)}
    e_k14 = [(0, 8, 0), (1, 3, 0), (3, 5, 0), (5, 7, 0), (7, 0, 1)]
    orig4 = run_original_ra(m_k14, e_k14, II=9, register_count=4, cols=1, rows=1)
    assert orig4["status"] == "EXIT_0"
    if official_dir is not None:
        off4 = run_official_ra_subprocess(official_dir, m_k14, e_k14, II=9, register_count=4, cols=1, rows=1)
        assert off4["status"] == "EXIT_0"
    vr4 = vra.register_allocation(m_k14, e_k14, II=9, register_count=4, nodes=list(range(9)), connections={0: set()})
    assert vr4["status"] == vra.STATUS_PROVEN_FEASIBLE


def test_ra_ce_006_single_destination_isa_simultaneous_or_ir():
    """RA-CE-006: Simultaneous cross-PE OR + same-PE IR fails under non-always-OR single-destination."""
    official_dir = get_pinned_official_dir()
    mapping = {0: (0, 0, 0), 1: (0, 1, 0), 2: (0, 2, 0), 3: (1, 1, 0), 4: (1, 2, 0)}
    edges = [(0, 2, 0), (0, 3, 0), (1, 4, 0)]
    conns = {0: {1}, 1: {0}}
    nodes = [0, 1, 2, 3, 4]

    # Abstract / OpenEdgeCGRA RTL model succeeds
    vr_abs = vra.register_allocation(mapping, edges, II=3, register_count=1, nodes=nodes, connections=conns)
    assert vr_abs["status"] == vra.STATUS_PROVEN_FEASIBLE
    assert simulate_allocation(nodes, edges, conns, 3, 1, mapping, vr_abs["assignments"], producer_outregs=vr_abs["outregs"]).valid_steady_state

    # Official/Original/Learning pass M_abstract (and ISA port validation) but fail hypothetical single_destination
    orig = run_original_ra(mapping, edges, II=3, register_count=1, cols=2, rows=1)
    assert orig["status"] == "SAT" and orig["isa_valid"]
    if official_dir is not None:
        off = run_official_ra_subprocess(official_dir, mapping, edges, II=3, register_count=1, cols=2, rows=1)
        assert off["status"] == "SAT" and off["isa_valid"]
        assert not simulate_allocation(
            nodes, edges, conns, 3, 1, mapping, off["assignments"], producer_outregs=off["outregs"],
            hw=HardwareModel(output_write_mode="single_destination"),
        ).valid_steady_state

    lr = learn_ra.register_allocation(mapping, edges, II=3, register_count=1)
    assert lr["success"] is True
    assert not simulate_allocation(
        nodes, edges, conns, 3, 1, mapping, lr["assignments"],
        hw=HardwareModel(output_write_mode="single_destination"),
    ).valid_steady_state

    # Conservative single-dest returns CONSERVATIVE_REJECT; General single-dest proves INFEASIBLE
    vr_cons = vra.register_allocation(
        mapping, edges, II=3, register_count=1, nodes=nodes, connections=conns,
        hardware_model=vra.HardwareSpec(output_write_mode="single_destination", ir_preserves_or=False),
    )
    assert vr_cons["status"] == vra.STATUS_CONSERVATIVE_REJECT
    assert vr_cons["success"] is None and vr_cons["proven_infeasible"] is False

    vr_gen = vra.register_allocation(
        mapping, edges, II=3, register_count=1, nodes=nodes, connections=conns,
        hardware_model=vra.HardwareSpec(output_write_mode="single_destination", ir_preserves_or=True),
    )
    assert vr_gen["status"] == vra.STATUS_PROVEN_INFEASIBLE
    assert vr_gen["proven_infeasible"] is True
    assert ra_z3_constraint_oracle(
        nodes, edges, conns, 3, 1, mapping,
        hw=HardwareModel(output_write_mode="single_destination"),
    )["feasible"] is False


def test_ra_ce_007_official_shared_class_state_and_oob_color_range():
    """RA-CE-007: Official RegisterAllocator shares class-level interference_graphs dict."""
    official_dir = get_pinned_official_dir()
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

        assert len(ra2.interference_graphs[0].intervals) == 1
        assert ra2.interference_graphs[0].intervals[0].source.nodeid == 0
    finally:
        orig_ra.RegisterAllocator.interference_graphs.clear()

    # Also verify directly in pinned official RegisterAllocator when available.
    if official_dir is None:
        return
    script = f"""
import sys
from types import SimpleNamespace
sys.path.insert(0, {str(official_dir / 'mapper')!r})
import RegisterAllocator as off_ra
dfg1 = SimpleNamespace(edges=[SimpleNamespace(source=SimpleNamespace(id=0), destination=SimpleNamespace(id=2))], constants=[])
insts1 = {{0: [
    SimpleNamespace(instruction_id=0, nodeid=0, outreg=-1, time=0, pe=0, LOp=-1, ROp=-1, predicate=-1, opA=-1, opB=-1, muxflag=-1),
    SimpleNamespace(instruction_id=1, nodeid=1, outreg=-1, time=1, pe=0, LOp=-1, ROp=-1, predicate=-1, opA=-1, opB=-1, muxflag=-1),
    SimpleNamespace(instruction_id=2, nodeid=2, outreg=-1, time=2, pe=0, LOp=0, ROp=-1, predicate=-1, opA=-1, opB=-1, muxflag=-1),
]}}
ra1 = off_ra.RegisterAllocator(dfg1, {{}}, {{0:{{0:0}}, 1:{{0:1}}, 2:{{0:2}}}}, insts1, 1, 1, 2)
ra1.addInterferenceGraphs(ra1.generateInterferenceGraphs(ra1.kernel, 1, dfg1, insts1, 2))
ra2 = off_ra.RegisterAllocator(SimpleNamespace(edges=[], constants=[]), {{}}, {{0:{{0:10}}, 1:{{}}}}, {{0:[SimpleNamespace(instruction_id=10, nodeid=10, outreg=-1, time=0, pe=0, LOp=-1, ROp=-1, predicate=-1, opA=-1, opB=-1, muxflag=-1)]}}, 1, 1, 2)
assert len(ra2.interference_graphs[0].intervals) == 1
assert ra2.interference_graphs[0].intervals[0].source.nodeid == 0
"""
    proc = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, check=False)
    assert proc.returncode == 0, proc.stderr


def test_ra_ce_008_learning_ra_validation_and_translation_gaps():
    """RA-CE-008: Learning RA skips delay checks on non-IR/cross-PE edges, overwrites C2, fails shifted is_overlap."""
    assert learn_ra.register_allocation({0: (0, 0, 0), 1: (1, 0, 0)}, [(0, 1, 0)], II=2, register_count=1)["success"] is True
    try:
        vra.register_allocation({0: (0, 0, 0), 1: (1, 0, 0)}, [(0, 1, 0)], II=2, register_count=1)
        raise AssertionError("Expected ValueError")
    except ValueError:
        pass

    assert learn_ra.register_allocation({0: (0, 0, 0), 1: (0, 0, 1)}, [], II=2, register_count=1)["success"] is True
    try:
        vra.register_allocation({0: (0, 0, 0), 1: (0, 0, 1)}, [], II=2, register_count=1)
        raise AssertionError("Expected ValueError")
    except ValueError:
        pass

    assert learn_ra.is_overlap((0, 1), (1, 3), 2) is True
    assert learn_ra.is_overlap((0, 1), (3, 5), 2) is False
    assert vra.is_overlap((0, 1), (3, 5), 2) is True


def test_ra_ce_009_general_single_dest_dummy_ir_and_oracle_domain():
    """RA-CE-009: General single-destination allows consumer-free node 1 to write dummy R0 so 0 keeps OR."""
    II = 3
    rc = 1
    mapping = {0: (0, 0, 0), 1: (0, 1, 0), 2: (0, 2, 0), 3: (1, 1, 0)}
    edges = [(0, 2, 0), (0, 3, 0)]
    conns = {0: {1}, 1: {0}}
    nodes = [0, 1, 2, 3]

    # 1. M_isa_conservative returns CONSERVATIVE_REJECT (never PROVEN_INFEASIBLE)
    vr_cons = vra.register_allocation(
        mapping, edges, II, rc, nodes=nodes, connections=conns,
        hardware_model=vra.HardwareSpec(output_write_mode="single_destination", ir_preserves_or=False),
    )
    assert vr_cons["status"] == vra.STATUS_CONSERVATIVE_REJECT
    assert vr_cons["success"] is None
    assert vr_cons["proven_infeasible"] is False

    # 2. Exact M_isa_general finds feasible allocation (0 writes OR, 1 writes dummy R0)
    vr_gen = vra.register_allocation(
        mapping, edges, II, rc, nodes=nodes, connections=conns,
        hardware_model=vra.HardwareSpec(output_write_mode="single_destination", ir_preserves_or=True),
    )
    assert vr_gen["status"] == vra.STATUS_PROVEN_FEASIBLE
    assert vr_gen["success"] is True
    assert vr_gen["outregs"][0] == -1 and vr_gen["outregs"][1] == 0

    hw_sd = HardwareModel(output_write_mode="single_destination")
    assert simulate_allocation(nodes, edges, conns, II, rc, mapping, vr_gen["assignments"], producer_outregs=vr_gen["outregs"], hw=hw_sd).valid_steady_state is True

    # 3. Both fixed brute-force and Z3 constraint oracles agree (feasible=True)
    bf = ra_bruteforce_oracle(nodes, edges, conns, II, rc, mapping, hw=hw_sd)
    z3r = ra_z3_constraint_oracle(nodes, edges, conns, II, rc, mapping, hw=hw_sd)
    assert bf["feasible"] is True and z3r["feasible"] is True
    assert simulate_allocation(nodes, edges, conns, II, rc, mapping, bf["witness"]["assignments"], producer_outregs=bf["witness"]["outregs"], hw=hw_sd).valid_steady_state is True
    assert simulate_allocation(nodes, edges, conns, II, rc, mapping, z3r["witness"]["assignments"], producer_outregs=z3r["witness"]["outregs"], hw=hw_sd).valid_steady_state is True


def test_counterexample_json_files_present_and_valid():
    files = sorted(CE_DIR.glob("RA-CE-*.json"))
    assert len(files) >= 9
    for f in files:
        data = json.loads(f.read_text())
        assert data["id"].startswith("RA-CE-")
        assert data["classification"] == "CONFIRMED"
        assert "::test_ra_ce_" in data["reproduction_command"]

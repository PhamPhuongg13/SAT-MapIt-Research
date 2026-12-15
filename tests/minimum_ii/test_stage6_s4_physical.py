"""Stage 6 S4 (L01, L02, L03) tests: Physical ISA, branch-(II-1), and RF contracts."""

from __future__ import annotations

import copy
from itertools import product
import json
from pathlib import Path

from pysat.solvers import Solver
import pytest

from src.cgra_domain_stage6 import tight_offset_time_domains
from src.cgra_fixed_ii_verified import build_fixed_ii_problem, decode_mapping
from src.minimum_ii_domain import build_offset_problem
from src.cgra_physical_stage6 import (
    PHYSICAL_PARTIAL,
    PhysicalDFGSpec,
    PhysicalISAContract,
    PhysicalValidationError,
    check_branch_placement,
    compare_abstract_vs_branch_contract,
    encode_branch_cycle_constraint,
    parse_assembly_sections,
    simulate_physical_assembly,
    torus_connections,
    validate_physical_assembly,
    validate_physical_register_file,
)
from src.fixed_ii_reference import validate_mapping

REPO_ROOT = Path(__file__).resolve().parents[2]
BITCOUNT_CAPTURE = (
    REPO_ROOT
    / "docs/overnight/results/raw"
    / "q-034a13a78cd6af8397bd58961f84143eef4c9163679caf2d657ee43fd3d561f3"
    / "prod_ra1-bit-count1-original-R4-r01"
)


def _bit_count1_spec() -> PhysicalDFGSpec:
    """Native bit_count1 DFG specification aligned with Original capture."""
    return PhysicalDFGSpec(
        nodes=(0, 1, 2, 3, 4, 5),
        opcodes={0: "phi", 1: "phi", 2: "add", 3: "add", 4: "and", 5: "beq"},
        operands={
            0: (4, 31),
            1: (2, 17),
            2: (1, 100),
            3: (0, 101),
            4: (3, 0),
            5: (4, 20),
        },
        edges=(
            (0, 3, 0),
            (0, 4, 0),
            (1, 2, 0),
            (3, 4, 0),
            (4, 5, 0),
            (2, 1, 1),
            (4, 0, 1),
        ),
        constants={100: 1, 101: -1},
        livein_edges=((20, 5), (31, 0)),
        liveout_edges=((2, 42),),
        init_immediates={(7, "ROUT"): 0},
        rows=4,
        cols=4,
    )


def _load_bit_count1_capture() -> tuple[dict, str]:
    witness = json.loads((BITCOUNT_CAPTURE / "placement-witness.json").read_text())
    log = (BITCOUNT_CAPTURE / "stdout.log").read_text()
    return witness, log


def _ssub_loop_fixture() -> tuple[PhysicalDFGSpec, dict, str]:
    """Small deterministic loop fixture with non-commutative SSUB and Init immediate.

    Semantics (PE 0 computes acc += 3 while PE 1 decrements n via SSUB n - 1):
      Init (T=0):   PE 0: SADD ROUT, -1, 0   | PE 1: LWD R0
      Kernel (T=1): PE 0: SADD ROUT, ROUT, 3 | PE 1: SSUB ROUT, R0, 1
      Kernel (T=2): PE 0: NOP                | PE 1: BNE ROUT, ZERO, 1
    Wait: since R0 on PE 1 is loop-invariant if not updated, use PE 1 R0/ROUT?
    No: on PE 1, keep counter in ROUT via Init SADD ROUT, -1, <k>? Better: load
    initial counter with LWD R0 on PE 1 is invariant, so let's do:
      PE 0: acc += 1 (SADD ROUT, ROUT, 1), Init SADD ROUT, -1, 0
      PE 1: x = R0 - 1 (SSUB ROUT, R0, 1) -> checked via liveout on PE 1 Fini!
    Even better: single-iteration or 2-node loop where Init loads R0 on PE 1,
    PE 1 computes SSUB ROUT, R0, 1 (T=1) and BEQ RCL, ZERO, 1 (T=2, exits when PE 0 != 0)!
    Let's make a true multi-iteration loop on PE 0 & PE 1:
      nodes: 0 (phi on PE 0), 1 (sub on PE 0: c - 1), 2 (add on PE 1: acc + 3), 3 (beq on PE 1)
      Wait: PE 0 initializes ROUT=0? No, let's test BOTH bit_count1 mutations AND a
      clean non-commutative SSUB loop without phi-prologue quirks!
    """
    # 1-iteration / multi-step loop:
    # PE 0: node 0 (sub: R0 - 1) at cyc 0 -> ROUT
    # PE 1: node 1 (add: ROUT + 3) at cyc 0 -> ROUT (init ROUT=0 at T=0)
    # PE 0: node 2 (beq: ROUT vs ZERO -> exits if ROUT == 0, else loops?Wait if R0 is LWD, use BEQ to loop 1 iter if R0==1!)
    # For non-commutative SSUB test with live-in R0 and R1:
    # PE 0 cyc 0 (node 0, sub): SSUB ROUT, R0, R1  (computes a - b)
    # PE 0 cyc 1 (node 1, beq): BNE ROUT, ROUT, 1  (always false -> runs 1 iter and exits!)
    # Init T=0: PE 0 LWD R0, PE 0? Only 1 op per PE per cycle -> Init T=0 PE 0 LWD R0, T=1 PE 0 LWD R1, Kernel T=2..3!
    spec = PhysicalDFGSpec(
        nodes=(0, 1),
        opcodes={0: "sub", 1: "beq"},
        operands={0: (10, 11), 1: (0, 20)},
        edges=((0, 1, 0),),
        constants={20: 0},
        livein_edges=((10, 0), (11, 0)),
        liveout_edges=((0, 99),),
        init_immediates={(1, "ROUT"): 5},
        rows=1,
        cols=2,
        connections={0: {1}, 1: {0}},
    )
    witness = {
        "ii": 2,
        "register_count": 2,
        "placements": [
            {"node": 0, "pe": 0, "cycle": 0, "time": 0},
            {"node": 1, "pe": 0, "cycle": 1, "time": 1},
        ],
        "instructions": [
            {"node": 0, "pe": 0, "cycle": 0, "registers": [-1, "R0", "R1", -1]},
            {"node": 1, "pe": 0, "cycle": 1, "registers": [-1, "ROUT", "0", -1]},
        ],
    }
    asm = "\n".join([
        "Init: 0 - 1",
        "Kernel: 2 - 3",
        "Fini: 4 - 4",
        "T = 0",
        "LWD R0",
        "SADD ROUT, -1, 5",
        "T = 1",
        "LWD R1",
        "NOP",
        "T = 2",
        "SSUB ROUT, R0, R1",
        "NOP",
        "T = 3",
        "BNE ROUT, ZERO, 2",  # wait: branch expects '0' if operand 20 is constant 0
        "NOP",
        "T = 4",
        "SWD ROUT",
        "NOP",
    ])
    return spec, witness, asm


# ============================================================================
# L01: Physical ISA Contract & 7-Mutation Rejection Suite
# ============================================================================


def test_l01_bit_count1_baseline_accepted_under_physical_partial():
    spec = _bit_count1_spec()
    witness, log = _load_bit_count1_capture()
    contract = PhysicalISAContract(register_count=4)
    verdict = validate_physical_assembly(spec, witness, log, contract)
    assert verdict["valid"] is True
    assert verdict["scope"] == PHYSICAL_PARTIAL
    assert verdict["ii"] == 4
    assert verdict["register_count"] == 4
    assert verdict["kernel_bindings"] == 6
    assert verdict["init_loads"] == 2
    assert verdict["init_immediates"] == 1
    assert verdict["liveout_stores"] == 1
    assert "prologue/epilogue" in verdict["scope_limitations"]


@pytest.mark.parametrize(
    "label,before,after,expected_substr",
    [
        ("1_register_bound_R999", "LWD R1\n", "LWD R999\n", "out of range"),
        ("2_missing_livein_load_NOP", "LWD R1\n", "NOP\n", "missing Init LWD R1"),
        ("3_wrong_immediate", "SADD ROUT, ROUT, 1\n", "SADD ROUT, ROUT, 999\n", "ordered operand/constant mismatch"),
        ("4_wrong_source_operand", "SADD ROUT, ROUT, 1\n", "SADD ROUT, ZERO, 1\n", "ordered operand/constant mismatch"),
        ("5_branch_polarity_inversion", "BNE RCR, R0, 1\n", "BEQ RCR, R0, 1\n", "branch polarity mismatch"),
        ("6_operand_swap_ordered", "LAND ROUT, ROUT, R0\n", "LAND ROUT, R0, ROUT\n", "ordered operand/constant mismatch"),
        ("7_altered_init_immediate", "SADD ROUT, -1, 0\n", "SADD ROUT, -1, 999\n", "Init immediate mismatch"),
    ],
)
def test_l01_all_7_critical_mutations_rejected(label, before, after, expected_substr):
    spec = _bit_count1_spec()
    witness, log = _load_bit_count1_capture()
    assert log.count(before) == 1, f"fixture line missing for {label}: {before!r}"
    mutated_log = log.replace(before, after, 1)
    contract = PhysicalISAContract(register_count=4)

    with pytest.raises(PhysicalValidationError, match=expected_substr):
        validate_physical_assembly(spec, witness, mutated_log, contract)


def test_l01_kernel_opcode_replaced_with_nop_and_missing_init_rejected():
    spec = _bit_count1_spec()
    witness, log = _load_bit_count1_capture()
    contract = PhysicalISAContract(register_count=4)

    # Kernel op replaced with NOP
    bad_kernel_nop = log.replace("SADD ROUT, ROUT, 1\n", "NOP\n", 1)
    with pytest.raises(PhysicalValidationError, match="opcode mismatch"):
        validate_physical_assembly(spec, witness, bad_kernel_nop, contract)

    # Init immediate replaced with NOP
    bad_init_nop = log.replace("SADD ROUT, -1, 0\n", "NOP\n", 1)
    with pytest.raises(PhysicalValidationError, match="missing Init immediate"):
        validate_physical_assembly(spec, witness, bad_init_nop, contract)


def test_l01_non_commutative_ssub_swap_and_reference_simulation():
    spec, witness, asm = _ssub_loop_fixture()
    # Adjust branch line to match constant '0' in ordered operand binding
    asm = asm.replace("BNE ROUT, ZERO, 2", "BNE ROUT, 0, 2")
    contract = PhysicalISAContract(register_count=2, rows=1, cols=2)

    # Reference simulation: R0=5, R1=5 => 5 - 5 = 0, branch 0 != 0 is False => exits with output 0!
    verdict = validate_physical_assembly(
        spec,
        witness,
        asm,
        contract,
        reference_inputs=[
            {"livein_values": {(0, "R0"): 5, (0, "R1"): 5}, "expected_outputs": {(0, "ROUT"): 0}},
        ],
    )
    assert verdict["valid"] is True
    assert verdict["scope"] == PHYSICAL_PARTIAL
    assert verdict["simulation_cases_passed"] == 1

    # 1) Assembly-only non-commutative SSUB operand swap MUST be rejected.
    swapped_asm = asm.replace("SSUB ROUT, R0, R1", "SSUB ROUT, R1, R0")
    with pytest.raises(PhysicalValidationError, match="ordered operand/constant mismatch"):
        validate_physical_assembly(spec, witness, swapped_asm, contract)

    # 2) Even if BOTH witness and assembly swap a DFG-edge + live-in operand on SSUB,
    # positional DFG edge binding rejects it!
    sub_edge_spec = PhysicalDFGSpec(
        nodes=(0, 1, 2),
        opcodes={0: "add", 1: "sub", 2: "beq"},
        operands={0: (10, 20), 1: (0, 11), 2: (1, 21)},
        edges=((0, 1, 0), (1, 2, 0)),
        constants={20: 1, 21: 0},
        livein_edges=((10, 0), (11, 1)),
        liveout_edges=((1, 99),),
        rows=1,
        cols=1,
        connections={0: set()},
    )
    sub_edge_witness = {
        "ii": 3,
        "register_count": 2,
        "placements": [
            {"node": 0, "pe": 0, "cycle": 0, "time": 0},
            {"node": 1, "pe": 0, "cycle": 1, "time": 1},
            {"node": 2, "pe": 0, "cycle": 2, "time": 2},
        ],
        "instructions": [
            {"node": 0, "pe": 0, "cycle": 0, "registers": [-1, "R0", "1", -1]},
            {"node": 1, "pe": 0, "cycle": 1, "registers": [-1, "ROUT", "R1", -1]},
            {"node": 2, "pe": 0, "cycle": 2, "registers": [-1, "ROUT", "0", -1]},
        ],
    }
    sub_edge_asm = "\n".join([
        "Init: 0 - 1",
        "Kernel: 2 - 4",
        "Fini: 5 - 5",
        "T = 0",
        "LWD R0",
        "T = 1",
        "LWD R1",
        "T = 2",
        "SADD ROUT, R0, 1",
        "T = 3",
        "SSUB ROUT, ROUT, R1",
        "T = 4",
        "BNE ROUT, 0, 2",
        "T = 5",
        "SWD ROUT",
    ])
    c1 = PhysicalISAContract(register_count=2, rows=1, cols=1)
    assert validate_physical_assembly(
        sub_edge_spec,
        sub_edge_witness,
        sub_edge_asm,
        c1,
        reference_inputs=[
            {"livein_values": {(0, "R0"): 4, (0, "R1"): 5}, "expected_outputs": {(0, "ROUT"): 0}},
        ],
    )["valid"] is True

    both_swapped_w = copy.deepcopy(sub_edge_witness)
    both_swapped_w["instructions"][1]["registers"] = [-1, "R1", "ROUT", -1]
    both_swapped_asm = sub_edge_asm.replace("SSUB ROUT, ROUT, R1", "SSUB ROUT, R1, ROUT")
    with pytest.raises(PhysicalValidationError, match="live-in 11->1|same-PE edge 0->1"):
        validate_physical_assembly(sub_edge_spec, both_swapped_w, both_swapped_asm, c1)

    # 3) Altered init immediate on PE 1 (5 -> 42) MUST be rejected.
    bad_init_asm = asm.replace("SADD ROUT, -1, 5", "SADD ROUT, -1, 42")
    with pytest.raises(PhysicalValidationError, match="Init immediate mismatch"):
        validate_physical_assembly(spec, witness, bad_init_asm, contract)


def test_l01_token_whitelist_and_multi_iteration_simulator():
    contract = PhysicalISAContract(register_count=4)
    assert contract.validate_token("R0", role="src") == ("REG", 0)
    assert contract.validate_token("R3", role="dst", allow_immediate=False) == ("REG", 3)
    assert contract.validate_token("ROUT", role="src") == ("ROUT", "ROUT")
    assert contract.validate_token("ZERO", role="src") == ("SPECIAL", "ZERO")
    assert contract.validate_token("RCR", role="src") == ("NEIGHBOR", "RCR")
    assert contract.validate_token("SELF", role="src") == ("SPECIAL", "SELF")
    with pytest.raises(PhysicalValidationError, match="out of range"):
        contract.validate_token("R999", role="src")
    with pytest.raises(PhysicalValidationError, match="out of range"):
        contract.validate_token("R4", role="dst", allow_immediate=False)
    with pytest.raises(PhysicalValidationError, match="disallowed ISA token"):
        contract.validate_token("BOGUS", role="src")

    # Multi-iteration countdown loop on 1x2 CGRA:
    # PE 0: counter starts at 4 (Init T=0: SADD ROUT, -1, 4), decrements by 1 each iter (SSUB ROUT, ROUT, 1)
    # PE 1: accumulator starts at 0 (Init T=0: SADD ROUT, -1, 0), adds 3 each iter (SADD ROUT, ROUT, 3)
    # PE 0 at T=2 (II=2, cycle 1): BNE ROUT, ZERO, 1 (loops while counter != 0)
    # Fini T=3: PE 1 SWD ROUT -> expected 4 * 3 = 12!
    loop_asm = "\n".join([
        "Init: 0 - 0",
        "Kernel: 1 - 2",
        "Fini: 3 - 3",
        "T = 0",
        "SADD ROUT, -1, 4",
        "SADD ROUT, -1, 0",
        "T = 1",
        "SSUB ROUT, ROUT, 1",
        "SADD ROUT, ROUT, 3",
        "T = 2",
        "BNE ROUT, ZERO, 1",
        "NOP",
        "T = 3",
        "NOP",
        "SWD ROUT",
    ])
    out = simulate_physical_assembly(loop_asm, {}, register_count=2, rows=1, cols=2)
    assert out[(1, "ROUT")] == 12


# ============================================================================
# L02: Branch-at-(II-1) Constraint, Brute-Force Oracle & Phase Rotation
# ============================================================================


def _bruteforce_branch_witness(nodes, edges, connections, II, branch_nodes, horizon):
    """Independent absolute-time brute-force oracle with branch-at-(II-1)."""
    slots = [(pe, t) for pe in connections for t in range(horizon)]
    for choices in product(slots, repeat=len(nodes)):
        mapping = dict(zip(nodes, choices))
        ok, _ = validate_mapping(nodes, edges, connections, II, mapping)
        if not ok:
            continue
        if all(mapping[bn][1] % II == II - 1 for bn in branch_nodes):
            return mapping
    return None


@pytest.mark.parametrize("II", [1, 2, 3])
@pytest.mark.parametrize(
    "nodes,edges,branch_nodes,connections",
    [
        ((0, 1), ((0, 1, 0),), (1,), {0: {1}, 1: {0}}),
        ((0, 1), ((0, 1, 0), (1, 0, 1)), (1,), {0: {1}, 1: {0}}),
        # Two branches with dependency: on 1 PE, both at II-1 collides for any II!
        ((0, 1), ((0, 1, 0),), (0, 1), {0: set()}),
        # Two branches on 2 PEs: feasible iff II >= 2 (delay 1..II -> II possible across PEs)
        ((0, 1), ((0, 1, 0),), (0, 1), {0: {1}, 1: {0}}),
        # Three branches on 2 PEs: impossible at any II because cycle II-1 only has 2 PEs!
        ((0, 1, 2), ((0, 1, 0),), (0, 1, 2), {0: {1}, 1: {0}}),
    ],
)
def test_l02_branch_constraint_matches_bruteforce_oracle(nodes, edges, branch_nodes, connections, II):
    problem = build_fixed_ii_problem(nodes, edges, connections, II, domain_policy="legacy", c3_encoding="support")
    horizon = problem["horizon"]
    oracle_witness = _bruteforce_branch_witness(nodes, edges, connections, II, branch_nodes, horizon)

    branch_clauses = problem["clauses"] + encode_branch_cycle_constraint(
        problem["L"], problem["var_info"], branch_nodes, II, horizon=horizon,
    )
    with Solver(name="g3", bootstrap_with=branch_clauses) as solver:
        sat = solver.solve()
        mapping = decode_mapping(solver.get_model(), problem["var_info"], II, horizon) if sat else None

    assert sat == (oracle_witness is not None)
    if sat:
        valid, reasons = validate_mapping(nodes, edges, connections, II, mapping)
        assert valid, reasons
        check_branch_placement(mapping, branch_nodes, II)


def test_l02_horizon_non_multiple_of_ii_and_phase_rotation_diagnostic():
    # Single-branch graph where V1 abstract finds branch at cycle != II-1; rotation suffices.
    nodes = (0, 1, 2)
    edges = ((0, 1, 0), (1, 2, 0), (2, 0, 1))
    connections = {0: {1}, 1: {0}}
    II = 3
    res_single = compare_abstract_vs_branch_contract(
        nodes, edges, connections, II, (2,),
        abstract_mapping={0: (0, 0), 1: (0, 1), 2: (1, 2)},
    )
    assert res_single["phase_rotation_status"] == "DIRECT"
    assert res_single["branch_constrained_sat"] is True

    res_shifted = compare_abstract_vs_branch_contract(
        nodes, edges, connections, II, (2,),
        abstract_mapping={0: (0, 1), 1: (0, 2), 2: (1, 3)},  # branch at cycle 0 != 2
    )
    assert res_shifted["phase_rotation_status"] == "ROTATION_SUFFICIENT"
    assert res_shifted["shift"] == 2
    assert res_shifted["rotated_mapping"][2][1] % II == 2
    assert res_shifted["branch_constrained_sat"] is True

    # Two-branch graph on 1 PE at II=3:
    # V1 abstract IS SAT (branch 0 at t=0, branch 1 at t=1),
    # Global phase rotation is IMPOSSIBLE (different cycles {0, 1}),
    # Explicit branch-(II-1) + C3 is UNSAT!
    res_multi = compare_abstract_vs_branch_contract(
        (0, 1), ((0, 1, 0),), {0: set()}, 3, (0, 1),
    )
    assert res_multi["abstract_sat"] is True
    assert res_multi["phase_rotation_status"] == "ROTATION_IMPOSSIBLE_MULTI_BRANCH"
    assert res_multi["rotation_sufficient"] is False
    assert res_multi["branch_constrained_sat"] is False

    # bit_count1 at II=3 and II=4 under V1 abstract + branch-(II-1) + C3
    bc_spec = _bit_count1_spec()
    for bc_ii in (3, 4):
        bc_res = compare_abstract_vs_branch_contract(
            bc_spec.nodes, bc_spec.edges, bc_spec.resolved_connections(), bc_ii, (5,),
            domain_policy="offset",
        )
        assert bc_res["abstract_sat"] is True
        assert bc_res["branch_constrained_sat"] is True
        assert bc_res["branch_constrained_mapping"][5][1] % bc_ii == bc_ii - 1


def test_l02_check_branch_placement_rejects_wrong_cycle_and_target():
    with pytest.raises(PhysicalValidationError, match="expected II - 1"):
        check_branch_placement({5: (14, 1)}, (5,), 4)

    bad_blocks = {
        1: [["NOP"]] * 16,
        2: [["NOP"]] * 16,
        3: [["NOP"]] * 16,
        4: [["NOP"] for _ in range(14)] + [["BNE", "RCR", "R0", "99"], ["NOP"]],
    }
    with pytest.raises(PhysicalValidationError, match="kernel_start"):
        check_branch_placement(
            {5: (14, 3)}, (5,), 4, opcodes={5: "beq"}, asm_blocks=bad_blocks, kernel_start=1,
        )


# ============================================================================
# L03: Physical Register File Capacity, Single-Dest, Wrap & Live-Out
# ============================================================================


def _tiny_rf_spec(edges=((0, 1, 0), (2, 3, 0)), livein=(), liveout=()) -> PhysicalDFGSpec:
    return PhysicalDFGSpec(
        nodes=(0, 1, 2, 3),
        opcodes={0: "add", 1: "add", 2: "add", 3: "add"},
        operands={0: (), 1: (0,), 2: (), 3: (2,)},
        edges=edges,
        livein_edges=livein,
        liveout_edges=liveout,
        rows=1,
        cols=2,
        connections={0: {1}, 1: {0}},
    )


def test_l03_single_destination_and_capacity_violations_rejected():
    spec = _tiny_rf_spec()
    base_witness = {
        "ii": 4,
        "register_count": 2,
        "placements": [
            {"node": 0, "pe": 0, "cycle": 0, "time": 0},
            {"node": 1, "pe": 0, "cycle": 2, "time": 2},
            {"node": 2, "pe": 1, "cycle": 0, "time": 0},
            {"node": 3, "pe": 1, "cycle": 1, "time": 1},
        ],
        "instructions": [
            {"node": 0, "pe": 0, "cycle": 0, "registers": [0, -1, -1, -1]},
            {"node": 1, "pe": 0, "cycle": 2, "registers": [-1, "R0", -1, -1]},
            {"node": 2, "pe": 1, "cycle": 0, "registers": [-1, -1, -1, -1]},
            {"node": 3, "pe": 1, "cycle": 1, "registers": [-1, "ROUT", -1, -1]},
        ],
    }
    ok = validate_physical_register_file(spec, base_witness, 2)
    assert ok["valid"] is True
    assert ok["scope"] == PHYSICAL_PARTIAL

    # 1. Capacity violation: R2 when register_count=2
    cap_w = copy.deepcopy(base_witness)
    cap_w["instructions"][0]["registers"][0] = 2
    cap_w["instructions"][1]["registers"][1] = "R2"
    with pytest.raises(PhysicalValidationError, match="out of range"):
        validate_physical_register_file(spec, cap_w, 2)

    # 2. Explicit simultaneous ROUT + IR destination token
    dual_w = copy.deepcopy(base_witness)
    dual_w["instructions"][0]["registers"][0] = "ROUT+R0"
    with pytest.raises(PhysicalValidationError, match="single-destination"):
        validate_physical_register_file(spec, dual_w, 2)

    # 3. Producer writes R0, same-PE consumer reads ROUT (violates single-dest)
    rout_read_w = copy.deepcopy(base_witness)
    rout_read_w["instructions"][1]["registers"][1] = "ROUT"
    with pytest.raises(PhysicalValidationError, match="single-destination"):
        validate_physical_register_file(spec, rout_read_w, 2)

    # 4. Cross-PE producer writes R0 instead of ROUT
    cross_spec = _tiny_rf_spec(edges=((0, 3, 0), (2, 1, 0)))
    cross_w = {
        "ii": 2,
        "register_count": 2,
        "placements": [
            {"node": 0, "pe": 0, "cycle": 0, "time": 0},
            {"node": 3, "pe": 1, "cycle": 1, "time": 1},
            {"node": 2, "pe": 1, "cycle": 0, "time": 0},
            {"node": 1, "pe": 0, "cycle": 1, "time": 1},
        ],
        "instructions": [
            {"node": 0, "pe": 0, "cycle": 0, "registers": [0, -1, -1, -1]},  # writes R0, not ROUT!
            {"node": 3, "pe": 1, "cycle": 1, "registers": [-1, "RCL", -1, -1]},
            {"node": 2, "pe": 1, "cycle": 0, "registers": [-1, -1, -1, -1]},
            {"node": 1, "pe": 0, "cycle": 1, "registers": [-1, "RCR", -1, -1]},
        ],
    }
    with pytest.raises(PhysicalValidationError, match="single-destination"):
        validate_physical_register_file(cross_spec, cross_w, 2)


def test_l03_periodic_modulo_wrap_overlap_and_non_overlap():
    # Single PE, II=4:
    # Producer 0 at t=3 -> consumer 1 at t=5 (delay=2, slots {3, 0})
    # Producer 2 at t=0 -> consumer 3 at t=2 (delay=2, slots {0, 1})
    # Sharing R0 MUST be rejected because modulo wrap overlaps at cycle 0!
    spec = PhysicalDFGSpec(
        nodes=(0, 1, 2, 3),
        opcodes={0: "add", 1: "add", 2: "add", 3: "add"},
        operands={0: (), 1: (0,), 2: (), 3: (2,)},
        edges=((0, 1, 0), (2, 3, 0)),
        rows=1,
        cols=1,
        connections={0: set()},
    )
    wrap_overlap_w = {
        "ii": 4,
        "register_count": 1,
        "placements": [
            {"node": 0, "pe": 0, "cycle": 3, "time": 3},
            {"node": 1, "pe": 0, "cycle": 1, "time": 5},
            {"node": 2, "pe": 0, "cycle": 0, "time": 0},
            {"node": 3, "pe": 0, "cycle": 2, "time": 2},
        ],
        "instructions": [
            {"node": 0, "pe": 0, "cycle": 3, "registers": [0, -1, -1, -1]},
            {"node": 1, "pe": 0, "cycle": 1, "registers": [-1, "R0", -1, -1]},
            {"node": 2, "pe": 0, "cycle": 0, "registers": [0, -1, -1, -1]},
            {"node": 3, "pe": 0, "cycle": 2, "registers": [-1, "R0", -1, -1]},
        ],
    }
    with pytest.raises(PhysicalValidationError, match=r"overlap at cycles \[0\]"):
        validate_physical_register_file(spec, wrap_overlap_w, 1)

    # Disjoint read-before-write boundary:
    # Producer 0 at t=0 -> consumer 1 at t=2 (slots {0, 1})
    # Producer 2 at t=2 -> consumer 3 at t=4 (slots {2, 3})
    # Both share R0 cleanly under read-before-write!
    disjoint_w = {
        "ii": 4,
        "register_count": 1,
        "placements": [
            {"node": 0, "pe": 0, "cycle": 0, "time": 0},
            {"node": 1, "pe": 0, "cycle": 2, "time": 2},
            {"node": 2, "pe": 0, "cycle": 2, "time": 2},  # Wait: node 1 & 2 can't collide on PE 0 cyc 2
        ],
    }
    # Put producer 2 at cyc 2 -> consumer 3 at cyc 0 (d=1) and consumer 1 at cyc 1 -> disjoint {0} & {2,3}
    disjoint_w = {
        "ii": 4,
        "register_count": 1,
        "placements": [
            {"node": 0, "pe": 0, "cycle": 0, "time": 0},
            {"node": 1, "pe": 0, "cycle": 1, "time": 1},
            {"node": 2, "pe": 0, "cycle": 2, "time": 2},
            {"node": 3, "pe": 0, "cycle": 0, "time": 4},  # collides cyc 0? No, node 3 at cyc 3!
        ],
    }
    disjoint_w["placements"][3] = {"node": 3, "pe": 0, "cycle": 3, "time": 3}
    # Use 2 disjoint back-to-back intervals: 0->2 (slots {0,1})? Can't place 2 at cyc 2 if 1 is at cyc 2.
    # Instead: 0 at cyc 0 -> 1 at cyc 1 (slot {0}), 2 at cyc 1 -> conflict.
    # On PE 0: 0 at cyc 0 -> 1 at cyc 2 (Wait: slot 2 is free if 2 is at cyc 2 -> NO, 1 is at cyc 2!).
    # Wait: 0 at cyc 0 -> 1 at cyc 2 (slot {0,1}), 2 at cyc 3 -> 3 at cyc 0 (delay=1, slot {3}) -> disjoint {0,1} & {3}, no cycle collision!
    # Wait: if 0 is at cyc 0 and 3 is at cyc 0 -> collision!
    # With II=4 and 4 distinct cycles: 0@0 -> 1@1 ({0}), 2@2 -> 3@3 ({2}) — disjoint!
    disjoint_w["placements"] = [
        {"node": 0, "pe": 0, "cycle": 0, "time": 0},
        {"node": 1, "pe": 0, "cycle": 1, "time": 1},
        {"node": 2, "pe": 0, "cycle": 2, "time": 2},
        {"node": 3, "pe": 0, "cycle": 3, "time": 3},
    ]
    disjoint_w["instructions"] = [
        {"node": 0, "pe": 0, "cycle": 0, "registers": [0, -1, -1, -1]},
        {"node": 1, "pe": 0, "cycle": 1, "registers": [-1, "R0", -1, -1]},
        {"node": 2, "pe": 0, "cycle": 2, "registers": [0, -1, -1, -1]},
        {"node": 3, "pe": 0, "cycle": 3, "registers": [-1, "R0", -1, -1]},
    ]
    ok = validate_physical_register_file(spec, disjoint_w, 1)
    assert ok["valid"] is True
    assert ok["scope"] == PHYSICAL_PARTIAL


def test_l03_livein_clobber_and_liveout_consistency_rejected():
    # Live-in LWD R0 on PE 0 cannot be overwritten by kernel node 0 writing R0!
    spec = PhysicalDFGSpec(
        nodes=(0, 1),
        opcodes={0: "add", 1: "add"},
        operands={0: (10,), 1: (0,)},
        edges=((0, 1, 0),),
        livein_edges=((10, 0),),
        liveout_edges=((1, 99),),
        rows=1,
        cols=1,
        connections={0: set()},
    )
    clobber_livein_w = {
        "ii": 2,
        "register_count": 2,
        "placements": [
            {"node": 0, "pe": 0, "cycle": 0, "time": 0},
            {"node": 1, "pe": 0, "cycle": 1, "time": 1},
        ],
        "instructions": [
            {"node": 0, "pe": 0, "cycle": 0, "registers": [0, "R0", -1, -1]},  # clobbers LWD R0!
            {"node": 1, "pe": 0, "cycle": 1, "registers": [-1, "R0", -1, -1]},
        ],
    }
    with pytest.raises(PhysicalValidationError, match="livein:0:R0"):
        validate_physical_register_file(
            spec, clobber_livein_w, 2, init_loads={(0, "R0")}, fini_stores={(0, "ROUT")},
        )

    # Fix node 0 to write R1 (disjoint from LWD R0): valid!
    clean_w = copy.deepcopy(clobber_livein_w)
    clean_w["instructions"][0]["registers"][0] = 1
    clean_w["instructions"][1]["registers"][1] = "R1"
    ok = validate_physical_register_file(
        spec, clean_w, 2, init_loads={(0, "R0")}, fini_stores={(0, "ROUT")}, kernel_last_cycle=1,
    )
    assert ok["valid"] is True
    assert ok["scope"] == PHYSICAL_PARTIAL

    # Live-out mismatch: node 1 outputs ROUT, but Fini tries SWD R1
    with pytest.raises(PhysicalValidationError, match="live-out mismatch"):
        validate_physical_register_file(
            spec, clean_w, 2, init_loads={(0, "R0")}, fini_stores={(0, "R1")}, kernel_last_cycle=1,
        )

    # Live-out ROUT clobbered before end of kernel
    spec_rev = PhysicalDFGSpec(
        nodes=(0, 1),
        opcodes={0: "add", 1: "add"},
        operands={0: (10,), 1: (0,)},
        edges=(),
        livein_edges=((10, 0),),
        liveout_edges=((0, 99),),
        rows=1,
        cols=1,
        connections={0: set()},
    )
    tail_clobber_w = {
        "ii": 2,
        "register_count": 2,
        "placements": [
            {"node": 0, "pe": 0, "cycle": 0, "time": 0},
            {"node": 1, "pe": 0, "cycle": 1, "time": 1},
        ],
        "instructions": [
            {"node": 0, "pe": 0, "cycle": 0, "registers": [-1, "R0", -1, -1]},  # live-out ROUT
            {"node": 1, "pe": 0, "cycle": 1, "registers": [-1, "R0", -1, -1]},  # overwrites ROUT at cyc 1!
        ],
    }
    with pytest.raises(PhysicalValidationError, match="live-out ROUT.*clobbered"):
        validate_physical_register_file(
            spec_rev, tail_clobber_w, 2, init_loads={(0, "R0")}, fini_stores={(0, "ROUT")}, kernel_last_cycle=1,
        )


def test_h01_max_delay_zero_reg_live_range_and_liveout_reg_tail_clobber_rejected():
    # Reproducer A (max_delay == 0 live-in + live-out R0 clobber):
    # 1-PE II=2, Init LWD R0, node 0@cyc0 reads R0 & writes R0 (max_delay=0),
    # node 1@cyc1 writes R0=999, Fini SWD R0.
    spec_a = PhysicalDFGSpec(
        nodes=(0, 1),
        opcodes={0: "add", 1: "add"},
        operands={0: (10, 20), 1: (21, 22)},
        edges=(),
        constants={20: 1, 21: 0, 22: 999},
        livein_edges=((10, 0),),
        liveout_edges=((0, 99),),
        rows=1,
        cols=1,
        connections={0: set()},
    )
    witness_a = {
        "ii": 2,
        "register_count": 1,
        "placements": [
            {"node": 0, "pe": 0, "cycle": 0, "time": 0},
            {"node": 1, "pe": 0, "cycle": 1, "time": 1},
        ],
        "instructions": [
            {"node": 0, "pe": 0, "cycle": 0, "registers": [0, "R0", "1", -1]},
            {"node": 1, "pe": 0, "cycle": 1, "registers": [0, "0", "999", -1]},
        ],
    }
    asm_a = "\n".join([
        "Init: 0 - 0",
        "Kernel: 1 - 2",
        "Fini: 3 - 3",
        "T = 0",
        "LWD R0",
        "T = 1",
        "SADD R0, R0, 1",
        "T = 2",
        "SADD R0, 0, 999",
        "T = 3",
        "SWD R0",
    ])
    assert simulate_physical_assembly(asm_a, {(0, "R0"): 5}, register_count=1, rows=1, cols=1) == {(0, "R0"): 999}
    with pytest.raises(PhysicalValidationError, match="livein:0:R0"):
        validate_physical_assembly(spec_a, witness_a, asm_a, PhysicalISAContract(register_count=1, rows=1, cols=1))

    # Even without Init LWD, node 0 (max_delay=0, liveout R0) cannot be tail-clobbered by node 1 writing R0!
    spec_a_noli = PhysicalDFGSpec(
        nodes=(0, 1),
        opcodes={0: "add", 1: "add"},
        operands={0: (20, 21), 1: (20, 22)},
        edges=(),
        constants={20: 0, 21: 7, 22: 999},
        liveout_edges=((0, 99),),
        rows=1,
        cols=1,
        connections={0: set()},
    )
    witness_a_noli = copy.deepcopy(witness_a)
    witness_a_noli["instructions"][0]["registers"] = [0, "0", "7", -1]
    asm_a_noli = "\n".join([
        "Kernel: 0 - 1",
        "Fini: 2 - 2",
        "T = 0",
        "SADD R0, 0, 7",
        "T = 1",
        "SADD R0, 0, 999",
        "T = 2",
        "SWD R0",
    ])
    with pytest.raises(PhysicalValidationError, match="live-out R0.*clobbered"):
        validate_physical_assembly(
            spec_a_noli, witness_a_noli, asm_a_noli, PhysicalISAContract(register_count=1, rows=1, cols=1),
        )

    # Reproducer A2 (max_delay > 0 live-out R1 tail clobber):
    # 1-PE II=4, 0@cyc0 writes R1 (1@cyc1 reads R1), 2@cyc2 writes R1=999 (3@cyc3 reads R1), Fini SWD R1.
    spec_a2 = PhysicalDFGSpec(
        nodes=(0, 1, 2, 3),
        opcodes={0: "add", 1: "add", 2: "add", 3: "add"},
        operands={0: (20, 21), 1: (0, 20), 2: (20, 22), 3: (2, 20)},
        edges=((0, 1, 0), (2, 3, 0)),
        constants={20: 0, 21: 42, 22: 999},
        liveout_edges=((0, 99),),
        rows=1,
        cols=1,
        connections={0: set()},
    )
    witness_a2 = {
        "ii": 4,
        "register_count": 2,
        "placements": [
            {"node": 0, "pe": 0, "cycle": 0, "time": 0},
            {"node": 1, "pe": 0, "cycle": 1, "time": 1},
            {"node": 2, "pe": 0, "cycle": 2, "time": 2},
            {"node": 3, "pe": 0, "cycle": 3, "time": 3},
        ],
        "instructions": [
            {"node": 0, "pe": 0, "cycle": 0, "registers": [1, "0", "42", -1]},
            {"node": 1, "pe": 0, "cycle": 1, "registers": [-1, "R1", "0", -1]},
            {"node": 2, "pe": 0, "cycle": 2, "registers": [1, "0", "999", -1]},
            {"node": 3, "pe": 0, "cycle": 3, "registers": [-1, "R1", "0", -1]},
        ],
    }
    asm_a2 = "\n".join([
        "Kernel: 0 - 3",
        "Fini: 4 - 4",
        "T = 0",
        "SADD R1, 0, 42",
        "T = 1",
        "SADD ROUT, R1, 0",
        "T = 2",
        "SADD R1, 0, 999",
        "T = 3",
        "SADD ROUT, R1, 0",
        "T = 4",
        "SWD R1",
    ])
    assert simulate_physical_assembly(asm_a2, {}, register_count=2, rows=1, cols=1) == {(0, "R1"): 999}
    with pytest.raises(PhysicalValidationError, match="live-out R1.*clobbered"):
        validate_physical_assembly(spec_a2, witness_a2, asm_a2, PhysicalISAContract(register_count=2, rows=1, cols=1))
    with pytest.raises(PhysicalValidationError, match="live-out R1.*clobbered"):
        validate_physical_register_file(spec_a2, witness_a2, 2, fini_stores={(0, "R1")}, kernel_last_cycle=3)


def test_l01_l02_l03_review_regressions():
    # L01: encode_branch_cycle_constraint requires explicit horizon when horizon % II != 0 could misalign
    nodes = (0, 1)
    edges = ((0, 1, 0),)
    connections = {0: {1}, 1: {0}}
    domains, horizon, cert = tight_offset_time_domains(nodes, edges, 3)
    assert cert is None and horizon == 4
    problem = build_offset_problem(
        nodes, edges, connections, 3, {n: (r.start, r.stop) for n, r in domains.items()}, horizon,
    )
    assert problem["horizon"] == 4
    with pytest.raises(ValueError, match="horizon"):
        encode_branch_cycle_constraint(problem["L"], problem["var_info"], (1,), 3, horizon=None)
    with Solver(
        name="g3",
        bootstrap_with=problem["clauses"] + encode_branch_cycle_constraint(
            problem["L"], problem["var_info"], (1,), 3, horizon=problem["horizon"],
        ),
    ) as solver:
        assert solver.solve() is True
        mapping = decode_mapping(solver.get_model(), problem["var_info"], 3, problem["horizon"])
        assert mapping[1][1] % 3 == 2

    # L02: reversed Init cycle range must be rejected
    with pytest.raises(PhysicalValidationError, match="invalid Init range"):
        parse_assembly_sections("Init: 2 - 1\nKernel: 2 - 2\nT = 2\nNOP\n", pe_count=1)

    # L03: witness registers slot for constant operand must match "CONST" or constant literal
    spec, witness, asm = _ssub_loop_fixture()
    asm = asm.replace("BNE ROUT, ZERO, 2", "BNE ROUT, 0, 2")
    contract = PhysicalISAContract(register_count=2, rows=1, cols=2)

    const_ok_w = copy.deepcopy(witness)
    const_ok_w["instructions"][1]["registers"][2] = "CONST"
    assert validate_physical_assembly(spec, const_ok_w, asm, contract)["valid"] is True

    bad_const_w = copy.deepcopy(witness)
    bad_const_w["instructions"][1]["registers"][2] = "R0"
    with pytest.raises(PhysicalValidationError, match="constant operand 20 witness slot mismatch"):
        validate_physical_assembly(spec, bad_const_w, asm, contract)

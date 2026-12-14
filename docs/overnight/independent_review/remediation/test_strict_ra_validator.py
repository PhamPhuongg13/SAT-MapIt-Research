#!/usr/bin/env python3
"""Adversarial & 139-witness test suite for strict_ra_validator.py (Stage 5 Finding H-02, Section 11.2, & Codex Audit)."""

from __future__ import annotations

import copy
import csv
import json
import sys
from pathlib import Path

WORKTREE = Path(__file__).resolve().parents[4]
REM_DIR = Path(__file__).resolve().parent
EVID = WORKTREE / "docs/overnight/independent_review/evidence"
RES = WORKTREE / "docs/overnight/results"
BM_ORIG = Path("/Users/vuphuongpham/.gemini/antigravity/brain/743022d1-6f8d-4ab6-8c72-7c04c789e52c/scratch/upstream_benchmarks_ro/Original")

sys.path.insert(0, str(REM_DIR))

from strict_ra_validator import (
    STATUS_M_ABSTRACT_RA,
    STATUS_ORIGINAL_PHYSICAL_RA,
    STATUS_PRE_RA,
    ProblemSpec,
    ValidationError,
    load_problem_from_dir,
    validate_strict_witness,
)

PREFIX_BY_BM = {
    "bit-count1": ("BitCount", "bit_count1"),
    "reverse-bits1": ("ReverseBits", "ReverseBits1"),
    "stringsearch1": ("StringSearch", "stringsearch1"),
    "gsm1": ("GSM", "gsm1"),
    "sha-transform1": ("SHA1", "sha_transform1"),
    "sha11": ("SHA2", "sha11"),
}


def load_bench_specs():
    return {bm: load_problem_from_dir(BM_ORIG / folder, prefix) for bm, (folder, prefix) in PREFIX_BY_BM.items()}


def expect_reject(fn, label: str) -> dict:
    try:
        res = fn()
        raise AssertionError(f"Negative test {label!r} FAILED to reject! Returned: {res}")
    except ValidationError as exc:
        return {"test": label, "rejected": True, "reason": str(exc)}


def run_negative_adversarial_suite(specs) -> list[dict]:
    prob = specs["bit-count1"]
    orig_dir = RES / "raw/q-034a13a78cd6af8397bd58961f84143eef4c9163679caf2d657ee43fd3d561f3/prod_ra1-bit-count1-original-R4-r01"
    good_orig = json.loads((orig_dir / "placement-witness.json").read_text())
    good_asm = (orig_dir / "stdout.log").read_text()

    ok_res = validate_strict_witness(prob, good_orig, 4, "original", stdout_log_text=good_asm)
    assert ok_res["status"] == STATUS_ORIGINAL_PHYSICAL_RA

    neg_results = []

    # 1. Malformed register token (INVALID_REGISTER_TOKEN)
    w1 = copy.deepcopy(good_orig)
    for inst in w1["instructions"]:
        inst["registers"] = ["INVALID_REGISTER_TOKEN"] * 4
    neg_results.append(expect_reject(lambda: validate_strict_witness(prob, w1, 4, "original", stdout_log_text=good_asm),
                                     "neg_1_malformed_register_token"))

    # 2a. Wrong same-PE producer register
    w2a = copy.deepcopy(good_orig)
    for inst in w2a["instructions"]:
        if inst["node"] == 3:
            inst["registers"][1] = "R2"
    neg_results.append(expect_reject(lambda: validate_strict_witness(prob, w2a, 4, "original", stdout_log_text=good_asm),
                                     "neg_2a_wrong_same_pe_producer_register"))

    # 2b. Wrong neighbor direction token
    w2b = copy.deepcopy(good_orig)
    for inst in w2b["instructions"]:
        if inst["node"] == 5:
            inst["registers"][1] = "RCL"
    neg_results.append(expect_reject(lambda: validate_strict_witness(prob, w2b, 4, "original", stdout_log_text=good_asm),
                                     "neg_2b_wrong_neighbor_direction_token"))

    # 3. Overlapping physical register live ranges on same PE
    w3 = copy.deepcopy(good_orig)
    for inst in w3["instructions"]:
        if inst["node"] == 3:
            inst["registers"][0] = 0
        if inst["node"] == 4:
            inst["registers"][1] = "R0"
    neg_results.append(expect_reject(lambda: validate_strict_witness(prob, w3, 4, "original", stdout_log_text=good_asm),
                                     "neg_3_overlapping_physical_live_ranges"))

    # 4. Incorrect branch cycle (Research bit-count1 cycle=1 rejected under branch-last enforcement)
    res_dir = RES / "raw/q-034a13a78cd6af8397bd58961f84143eef4c9163679caf2d657ee43fd3d561f3/prod_ra1-bit-count1-research-R4-r01"
    good_res_w = json.loads((res_dir / "placement-witness.json").read_text())
    neg_results.append(expect_reject(lambda: validate_strict_witness(prob, good_res_w, 4, "research-stage4-ra", enforce_branch_last_on_abstract=True),
                                     "neg_4_incorrect_branch_cycle_non_last"))

    # 5. Missing live-ins (Init LWD removed)
    bad_asm_no_lwd = "\n".join(ln for ln in good_asm.splitlines() if not ln.strip().startswith("LWD"))
    neg_results.append(expect_reject(lambda: validate_strict_witness(prob, good_orig, 4, "original", stdout_log_text=bad_asm_no_lwd),
                                     "neg_5_missing_livein_lwd_in_assembly"))

    # 6. Bad constants ("999" undeclared, AND Codex case "1" -> "0" undeclared)
    w6a = copy.deepcopy(good_orig)
    for inst in w6a["instructions"]:
        if inst["node"] == 2:
            inst["registers"][2] = "999"
    neg_results.append(expect_reject(lambda: validate_strict_witness(prob, w6a, 4, "original", stdout_log_text=good_asm),
                                     "neg_6a_bad_undeclared_constant_999"))

    w6b = copy.deepcopy(good_orig)
    for inst in w6b["instructions"]:
        if inst["node"] == 2:
            inst["registers"][2] = "0"
    neg_results.append(expect_reject(lambda: validate_strict_witness(prob, w6b, 4, "original", stdout_log_text=good_asm),
                                     "neg_6b_codex_undeclared_constant_0"))

    # 7a. Bogus all-NOP assembly
    bogus_asm_nop = "\n".join("NOP" if ln.strip() in ("SADD ROUT, -1, 0", "ADD ROUT, ROUT, ZERO", "BNE RCR, R0, 1") else ln for ln in good_asm.splitlines())
    neg_results.append(expect_reject(lambda: validate_strict_witness(prob, good_orig, 4, "original", stdout_log_text=bogus_asm_nop),
                                     "neg_7a_bogus_all_nop_assembly"))

    # 7b. Duplicate nodes
    w7b = copy.deepcopy(good_orig)
    w7b["placements"].append(copy.deepcopy(w7b["placements"][0]))
    neg_results.append(expect_reject(lambda: validate_strict_witness(prob, w7b, 4, "original", stdout_log_text=good_asm),
                                     "neg_7b_duplicate_nodes"))

    # 8. Codex Loophole 1a: Original omitted stdout log MUST fail
    neg_results.append(expect_reject(lambda: validate_strict_witness(prob, good_orig, 4, "original", stdout_log_text=None),
                                     "neg_8_codex_original_missing_stdout_log"))

    # 9. Codex Loophole 1b: Fabricated GARBAGE / 1-cycle Kernel / LWD garbage MUST fail
    garbage_asm = "Init: 0 - 0\nKernel: 1 - 1\nFini: 2 - 2\nT = 0\nLWD garbage\n" + "\n".join(["NOP"] * 15) + "\nT = 1\n" + "\n".join(["GARBAGE"] * 16)
    neg_results.append(expect_reject(lambda: validate_strict_witness(prob, good_orig, 4, "original", stdout_log_text=garbage_asm),
                                     "neg_9_codex_garbage_asm_and_1cycle_kernel"))

    # 10. Codex Loophole 2a: Removing node 5's required cross-PE RCR token (-1) MUST fail
    w10 = copy.deepcopy(good_orig)
    for inst in w10["instructions"]:
        if inst["node"] == 5:
            inst["registers"][1] = -1
    neg_results.append(expect_reject(lambda: validate_strict_witness(prob, w10, 4, "original", stdout_log_text=good_asm),
                                     "neg_10_codex_dropped_cross_pe_rcr_token"))

    # 11. Codex Loophole 2b: Removing node 0's outreg register (0 -> -1) while consumers need R0 MUST fail
    w11 = copy.deepcopy(good_orig)
    for inst in w11["instructions"]:
        if inst["node"] == 0:
            inst["registers"][0] = -1
    neg_results.append(expect_reject(lambda: validate_strict_witness(prob, w11, 4, "original", stdout_log_text=good_asm),
                                     "neg_11_codex_dropped_producer_outreg"))

    # 12. Codex Loophole 2c: Non-mux instruction with int 0 in slot 3 (muxflag) MUST fail
    w12 = copy.deepcopy(good_orig)
    for inst in w12["instructions"]:
        if inst["node"] == 0:
            inst["registers"][3] = 0
    neg_results.append(expect_reject(lambda: validate_strict_witness(prob, w12, 4, "original", stdout_log_text=good_asm),
                                     "neg_12_codex_int_in_nonmux_slot3"))

    # 13. Codex Loophole 3: One-PE II=6 with 3 pairwise-overlapping periodic register lifetimes MUST fail R=1 (and R=2)!
    neighbors = {r * 4 + c: {((r + dr) % 4) * 4 + ((c + dc) % 4) for dr, dc in ((0, 1), (0, -1), (1, 0), (-1, 0))} for r in range(4) for c in range(4)}
    c_prob = ProblemSpec(
        nodes=[0, 1, 2, 3, 4, 5],
        opcodes={i: "add" for i in range(6)},
        branch_nodes=[],
        edges=[(0, 1, 0), (2, 3, 0), (4, 5, 0)],
        livein_nodes=set(), liveout_nodes=set(), livein_edges=[], liveout_edges=[], constants_by_dst={},
        neighbors=neighbors,
    )
    h_c, ii_c = 12, 6
    times_c = {0: 0, 1: 3, 2: 2, 3: 5, 4: 4, 5: 7}
    c_wit = {
        "ii": ii_c,
        "register_count": 1,
        "horizon": h_c,
        "placements": [{"node": n, "pe": 0, "cycle": t % ii_c, "time": t} for n, t in times_c.items()],
        "folded_mapping": {str(n): [0, (t - h_c) % ii_c, (h_c - 1 - t) // ii_c] for n, t in times_c.items()},
    }
    neg_results.append(expect_reject(lambda: validate_strict_witness(c_prob, c_wit, 1, "research-stage4-ra"),
                                     "neg_13a_codex_3_clique_interference_R1_rejected"))
    c_wit_r2 = copy.deepcopy(c_wit); c_wit_r2["register_count"] = 2
    neg_results.append(expect_reject(lambda: validate_strict_witness(c_prob, c_wit_r2, 2, "research-stage4-ra"),
                                     "neg_13b_codex_3_clique_interference_R2_rejected"))
    c_wit_r3 = copy.deepcopy(c_wit); c_wit_r3["register_count"] = 3
    r3_ok = validate_strict_witness(c_prob, c_wit_r3, 3, "research-stage4-ra")
    assert r3_ok["status"] == STATUS_M_ABSTRACT_RA

    # 14. Negative folded stage (t >= horizon) MUST fail
    bad_h_wit = copy.deepcopy(c_wit_r3); bad_h_wit["horizon"] = 6
    bad_h_wit["folded_mapping"] = {str(n): [0, (t - 6) % ii_c, (6 - 1 - t) // ii_c] for n, t in times_c.items()}
    neg_results.append(expect_reject(lambda: validate_strict_witness(c_prob, bad_h_wit, 3, "research-stage4-ra"),
                                     "neg_14_codex_negative_folded_stage"))

    # 15. Codex Final-Verify #1a: Bare BNE in assembly MUST fail
    bare_bne = good_asm.replace("BNE RCR, R0, 1", "BNE")
    neg_results.append(expect_reject(lambda: validate_strict_witness(prob, good_orig, 4, "original", stdout_log_text=bare_bne),
                                     "neg_15_codex_asm_bare_bne"))

    # 16. Codex Final-Verify #1b: BNE INVALID, INVALID, 99999 MUST fail
    inv_bne = good_asm.replace("BNE RCR, R0, 1", "BNE INVALID, INVALID, 99999")
    neg_results.append(expect_reject(lambda: validate_strict_witness(prob, good_orig, 4, "original", stdout_log_text=inv_bne),
                                     "neg_16_codex_asm_bne_invalid_target_99999"))

    # 17. Codex Final-Verify #1c: Removing Fini section despite live-out MUST fail
    no_fini = good_asm.replace("Fini: 5 - 5", "Done: 5 - 5")
    neg_results.append(expect_reject(lambda: validate_strict_witness(prob, good_orig, 4, "original", stdout_log_text=no_fini),
                                     "neg_17_codex_missing_fini_liveout"))

    # 18. Codex Final-Verify #2: Removing node 4's R0 read when ROUT from node 0 was clobbered by node 3 MUST fail
    w18 = copy.deepcopy(good_orig)
    for inst in w18["instructions"]:
        if inst["node"] == 4:
            inst["registers"][2] = "ZERO"
    neg_results.append(expect_reject(lambda: validate_strict_witness(prob, w18, 4, "original", stdout_log_text=good_asm),
                                     "neg_18_codex_dropped_node4_R0_clobbered_rout"))

    # 19. Codex V2 #1: SWD INVALID in Fini section MUST fail
    bad_swd = good_asm.replace("SWD ROUT", "SWD INVALID")
    neg_results.append(expect_reject(lambda: validate_strict_witness(prob, good_orig, 4, "original", stdout_log_text=bad_swd),
                                     "neg_19_codex_asm_swd_invalid_operand"))

    # 20. Codex V2 #2: Dropping R0 from LAND ROUT, ROUT, R0 in emitted ASM alone MUST fail
    bad_land = good_asm.replace("LAND ROUT, ROUT, R0", "LAND ROUT, ROUT, ZERO")
    neg_results.append(expect_reject(lambda: validate_strict_witness(prob, good_orig, 4, "original", stdout_log_text=bad_land),
                                     "neg_20_codex_asm_dropped_r0_in_land"))

    return neg_results


def validate_all_139_witnesses(specs) -> dict:
    with (EVID / "remediated_artifact_index.csv").open(encoding="utf-8", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["witness_resolved_path"]]

    counts_by_scope = {}
    branch_last_summary = {}
    failures = []

    for r in rows:
        prob = specs[r["candidate_id"]]
        w = json.loads((RES / r["witness_resolved_path"]).read_text())
        if r["mapper"] == "original":
            mode = "original"
            reg = int(r["R"])
            asm = (RES / r["stdout_resolved_path"]).read_text(errors="replace")
            enforce_bl = True
        elif r["mapper"] == "research-stage4-ra":
            mode = "research-stage4-ra"
            reg = int(r["R"])
            asm = None
            enforce_bl = False
        else:
            mode = "pre-ra"
            reg = None
            asm = None
            enforce_bl = False

        try:
            verdict = validate_strict_witness(prob, w, reg, mode, stdout_log_text=asm, enforce_branch_last_on_abstract=enforce_bl)
            st = verdict["status"]
            counts_by_scope[st] = counts_by_scope.get(st, 0) + 1
        except ValidationError as exc:
            failures.append({"run_id": r["run_id"], "mode": mode, "error": str(exc)})

        if r["mapper"] == "research-stage4-ra":
            try:
                validate_strict_witness(prob, w, int(r["R"]), mode, enforce_branch_last_on_abstract=True)
                branch_last_summary["research_full_ra_branch_last_pass"] = branch_last_summary.get("research_full_ra_branch_last_pass", 0) + 1
            except ValidationError:
                branch_last_summary["research_full_ra_branch_last_fail"] = branch_last_summary.get("research_full_ra_branch_last_fail", 0) + 1

    return {
        "total_witnesses_validated": len(rows),
        "counts_by_strict_scope": counts_by_scope,
        "all_139_passed_under_native_scope": len(failures) == 0 and len(rows) == 139,
        "failures": failures,
        "research_full_ra_under_branch_last_enforcement": branch_last_summary,
    }


def main():
    specs = load_bench_specs()
    neg = run_negative_adversarial_suite(specs)
    pos = validate_all_139_witnesses(specs)

    report = {
        "all_negative_adversarial_tests_rejected": all(x["rejected"] for x in neg),
        "negative_test_count": len(neg),
        "negative_tests": neg,
        "positive_139_witness_audit": pos,
    }
    out_p = EVID / "strict_139_validation_report.json"
    out_p.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "negative_tests_rejected": f"{sum(x['rejected'] for x in neg)}/{len(neg)}",
        "positive_summary": pos,
    }, indent=2))


if __name__ == "__main__":
    main()

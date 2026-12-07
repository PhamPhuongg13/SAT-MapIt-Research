# Stage 3 — Final Register Allocation Audit Report

## 1. Executive Summary

We performed a research-grade mathematical, architectural, algorithmic, and empirical correctness audit of SAT-MapIt's Register Allocation (RA) phase across:
- **Paper:** Tirelli et al. (ACM JETC 2024, DOI `10.1145/3663675`, `SAT-MapIt.pdf` Sec. 4.3 & Sec. 6).
- **Official Implementation (`82c30993b087fb1b836f7e5d485bcc6db04b6fe7`):** `mapper/RegisterAllocator.py`, `mapper/interference.py`, `mapper/instruction.py`, `mapper/ISA.py`, `mapper/mapper.py`.
- **Stage 3 Original Reproduction (`fa077f8587607218b04e26cc41c9184c56e49ce5`):** `src/register_allocator_original.py`.
- **Researcher's Learning Implementation:** `src/register_allocator.py`.
- **Verified Implementation (New):** `src/register_allocator_verified.py`.

### Core Answers to the Six Mission Questions
1. **Is the paper's RA model sound and sufficient?** Under `M_abstract` (`RBW`, `always_write_or`, `nop_preserves_or=True`, unit latency, $\Delta \in [1, II]$), the SSA interference-graph model is sound and sufficient for steady-state kernel execution, and static inspection of public OpenEdgeCGRA RTL (`4a179fc`: `cgra_rcs.sv:241-245`, `reg_file.sv:26-34`, `cgra_bitstream_gen.py.tpl:166-170,268-275`; dynamic Verilog RTL simulation not run) confirms OpenEdgeCGRA physically implements `M_abstract` (`RBW`, `nop_preserves_or=True`, and IR writes simultaneously latching `rcs_res_reg`/`ROUT`). However, the paper leaves sub-cycle ordering and `ROUT` vs `R_k` semantics undocumented, while SAT-MapIt's assembly encoder `instruction.py:38-45` emits only a single `outreg` destination (`ROUT` or `R_k`). Under a single-destination ISA where `R_k` preserves `ROUT` (`M_isa_general`), classical coloring alone cannot handle cross-PE OR + same-PE IR conflicts (`RA-CE-006`) or dummy IR writes that spare `ROUT` (`RA-CE-009`). Prologue/epilogue/init/fini transitions remain unverified by RA.
2. **Does the official implementation faithfully realize the paper model?** **No.** It contains severe correctness bugs causing both **silent data corruption (false positives)** and **false infeasibility / crashes (false negatives)**.
3. **What defects exist?** 9 confirmed counterexamples (`RA-CE-001` through `RA-CE-009`), including 3 `CRITICAL` silent data corruption bugs, 4 `HIGH` false-negative/crash/conservative-rejection issues, and 2 `MEDIUM` robustness/contract bugs.
4. **When do false positives / false negatives occur?** Documented with minimal reproducible counterexamples and executable pytest node IDs in `docs/03_register_allocation/counterexamples/`.
5. **Can an independently verified RA be constructed?** **Yes**, within explicit hardware and steady-state contracts (`src/register_allocator_verified.py`): exact `M_abstract` (DSATUR coloring), `M_isa_conservative` (explicitly returning `CONSERVATIVE_REJECT`, never `PROVEN_INFEASIBLE`, when rejecting under conservative rules for $R \ge 1$), and exact `M_isa_general` (PySAT physical encoding supporting dummy non-clobbering IR writes), cross-checked against fixed `ra_bruteforce_oracle`, `ra_z3_constraint_oracle`, and dynamic token simulator `simulate_allocation`.
6. **Does allocation preserve data in Modulo Scheduling?** **Yes** for `src/register_allocator_verified.py` across all tested steady-state domains (`0` token mismatches across all simulated witnesses in `M_abstract`, `M_isa_conservative`, `M_isa_general`, and secondary modes), and **No** for Official/`register_allocator_original.py` (`RA-CE-001`, `RA-CE-002`, `RA-CE-006`) and for `register_allocator.py` under `single_destination` ISA (`RA-CE-006`).

---

## 2. Confirmed Counterexamples Summary

| ID | Severity | Category | Summary |
|---|---|---|---|
| `RA-CE-001` | `CRITICAL` | Official bug | `allocateRegisters` never resets `tmp_max`; drops isolated/low-weight vertices from `peo` leaving `outreg=-1` (`ROUT`) while returning `SAT` $\to$ silent corruption (`5` nodes, `II=5, R=2`). |
| `RA-CE-002` | `CRITICAL` | Official bug | Per-edge unmerged intervals + `setOutputRegisters()` overwrite causes `EXIT_0` at `R=2` (FN) and clobbered `R0` (`SAT` with `outreg[0]==outreg[2]==0`) at `R=3` (`4` nodes, `II=4`). |
| `RA-CE-003` | `HIGH` | Official bug | `needRegister` calls `exit(0)` (`Need Register: Error 1`) on valid `time_s == time_d` self-loops / $\Delta = II$ (`1` node, `II=1, R=0`). |
| `RA-CE-004` | `HIGH` | Official bug | `generateOverlaps` wrap-around uses `<=`/`>=` asymmetrically, adding order-dependent false interference (`4` nodes, `II=4, R=1`). |
| `RA-CE-005` | `HIGH` | Official bug | `max_degree + 1 > rf_size` rejects 2-colorable paths/stars ($P_3$ at `R=2`, $K_{1,4}$ at `R=4`) via `exit(0)`. |
| `RA-CE-006` | `CRITICAL` | Architecture / ISA | Cross-PE OR + same-PE IR from one producer violates `instruction.py`'s single-destination `outreg` (`5` nodes, 2 PEs, `II=3, R=1`); Official & Learning return corrupt `M_isa` witness. |
| `RA-CE-007` | `MEDIUM` | Official bug | Shared class-level `interference_graphs = {}` leaks across instances; color list `range(rf_size, -1, -1)` includes `rf_size`. |
| `RA-CE-008` | `MEDIUM` | Learning bug | `register_allocator.py` omits delay checks on cross-PE/OR edges, overwrites C2 collisions, and lacks modulo start normalization in `is_overlap`. |
| `RA-CE-009` | `HIGH` | Model / Oracle bug | `II=3, R=1, {0:(0,0,0),1:(0,1,0),2:(0,2,0),3:(1,1,0)}, [(0,2,0),(0,3,0)]` is Stage-2 valid and feasible under `M_isa_general` via dummy `IR` write on node `1` (`outreg[0]=-1, outreg[1]=0`); prior conservative allocator mislabeled rejection as `INFEASIBLE` (`534 / 7,770` cases in Domain 2) and prior `ra_bruteforce_oracle` pruned consumer-free nodes to `-1`. Both fixed (`CONSERVATIVE_REJECT` vs exact `M_isa_general`). |

---

## 3. Final Audit Scorecard (Observed Counts — Never Double-Counted)

| Metric | Observed Value | Source / Evidence |
|---|---|---|
| **Pytest unit & regression tests (Stage 3 RA)** | **49 executed: 49 passed, 0 failed, 0 skipped** | `tests/register_allocation/` |
| **Pytest full suite (Stage 1 + 2 + 3)** | **198 collected: 197 passed, 1 skipped (optional Lite env unset), 0 failed** | `SAT_MAPIT_OFFICIAL_DIR=/tmp/sat-mapit-official .venv/bin/python -m pytest -v` |
| **Exhaustive OR preservation (`II=1..6`)** | **1,023 valid (II, cs, cd, mask) cases**, 0 verified mismatches | `test_need_register.py` |
| **Exhaustive periodic overlap (`II=1..7`)** | **4,676 interval pairs** ($\times 2$ RW modes), 0 verified mismatches | `test_periodic_overlap.py` |
| **Exhaustive graph coloring (`n=0..6`)** | **33,868 graphs / 235,881 budget checks**, 0 mismatches | `evidence/exhaustive_coloring_n0_to_n6.json` |
| **Bounded exhaustive E2E Domain 1 (1 PE, `II=1..4`)** | **5,257 valid mappings / 21,028 comparisons**, 0 verified mismatches, 5 orig FP, 275 orig FN | `evidence/bounded_exhaustive_e2e.json` |
| **Bounded exhaustive E2E Domain 2 (2 PE, `II=1..3`, all 3 contracts)** | **2,590 valid mappings / 7,770 comparisons**: `0` `BF` vs `Z3` mismatches, `0` `VRA(M_abstract)` vs `Z3/BF` mismatches, `0` `VRA(M_isa_general)` vs `Z3/BF` mismatches, `0` `VRA(M_isa_conservative)` soundness failures or false `PROVEN_INFEASIBLE` (`534` dummy-IR cases cleanly `CONSERVATIVE_REJECT`) | `evidence/bounded_exhaustive_e2e.json` |
| **Secondary hardware mode cross-check (`WBR` & `nop_preserves_or=False`)** | **1,200 randomized checks** vs BF, Z3 & Simulator, 0 mismatches | Post-review cross-check + `test_reference_oracles.py` |
| **Randomized fuzzing (`overlap` / `coloring` / `E2E`)** | **10,000 + 10,000 + 5,000 cases**, 0 verified mismatches, 0 sim failures (`3` orig FP, `12` orig FN) | `evidence/fuzz_campaigns.json` |
| **Confirmed counterexamples** | **9** (`RA-CE-001`..`RA-CE-009`), all with pinned-Official checks (where applicable), Stage-2 validation, JSON specs, and executable pytest node IDs | `counterexamples/RA-CE-*.json` |
| **Critical non-equivalent mutants killed** | **26 / 26 (100.0%)** (`baseline_unmodified = PASSED`, `imported_path_verified = True`) | `evidence/mutation_results.json` |
| **Verified RA code & branch coverage** | **96.46% executable lines (382/396); 88.25% two-outcome bytecode branch outcomes (353/400)** via Python 3.15 `sys.monitoring` + `dis` | `evidence/mutation_results.json` |
| **Unresolved / Out-of-Scope items** | Prologue/epilogue/init/fini cross-phase RA; dynamic Verilog RTL simulation of OpenEdgeCGRA (`4a179fc` static RTL inspected only); multi-cycle latency / $\Delta > II$. | `audit/00_source_and_architecture_audit.md`, `audit/07_register_assignment_correctness.md` |

---

## 4. Quality Gates Evaluation

| Gate | Status | Basis |
|---|---|---|
| **Gate A — Source Fidelity** | `PASS` | Official `82c3099` pinned, fidelity verified line-by-line, 15 hardware questions + OpenEdgeCGRA RTL (`4a179fc` static inspection) evidenced; exact ISA neighbor/port validation added in `official_adapter.py`. |
| **Gate B — Mathematical Correctness** | `PASS` | Theorems 1–6 proven for `M_abstract` & DSATUR coloring; explicit separation of `M_abstract`, `M_isa_conservative`, `M_isa_general`, `M_wbr`, and distinct feasibility/conservative/timeout/unknown statuses. |
| **Gate C — Oracle Independence** | `PASS` | `ra_bruteforce_oracle` enumerates full `{-1, 0..R-1}^|V|` destination space; `ra_z3_constraint_oracle` handles `UNKNOWN` distinctly from `UNSAT`; `0` BF-vs-Z3 disagreements across Domain 2 and `RA-CE-009`. |
| **Gate D — Exhaustive Verification** | `PASS` | All bounded exhaustive domains (`Domain 1` + `Domain 2` across all 3 models + `n=0..6` coloring) completed with `0` verified mismatches. |
| **Gate E — Dynamic Data Correctness** | `PASS` | `0` token mismatches across all simulated verified witnesses in `M_abstract`, `M_isa_conservative`, `M_isa_general`, and secondary modes. |
| **Gate F — Counterexample Verification** | `PASS` | All 9 counterexamples have JSON specs, verified executable `::test_ra_ce_...` reproduction commands, Stage-2 mapping validity checks, and live pinned-Official execution (`RA-CE-001`..`007`). |
| **Gate G — Test Strength** | `PASS` | Unmodified isolated baseline PASS verified; `26/26` (100%) mutants killed with failure evidence and path verification; `96.46%` line & `88.44%` true two-outcome `sys.monitoring` branch coverage reported transparently. |
| **Gate H — Reproducibility & Clean Regression** | `PASS` | Learning baseline `src/register_allocator.py` (`SHA256: 03cfa2717f63f308a416e9caf86c7419e7fec9e5d2ac5a227e5b1b558652ee3e`) committed unmodified; full suite verified from a clean `git worktree`; pinned deps declared (`Python 3.15.2`, `pytest 9.2.0`, `z3 5.4.1`, `python-sat 1.9.dev25`). |
| **Gate I — Independent Review** | `PASS_WITH_LIMITATIONS` | Addressed all 8 Supervisor `CHANGES_REQUIRED` tasks (`RA-CE-009`, model/status separation, oracle domains, mutation harness & branch coverage, official adapter, OpenEdgeCGRA RTL inspection, clean worktree reproducibility) and re-verified via fresh independent Agent G inspection. |

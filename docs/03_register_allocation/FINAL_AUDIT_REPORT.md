# Stage 3 — Final Register Allocation Audit Report

## 1. Executive Summary

We performed a research-grade mathematical, architectural, algorithmic, and empirical correctness audit of SAT-MapIt's Register Allocation (RA) phase across:
- **Paper:** Tirelli et al. (ACM JETC 2024, DOI `10.1145/3663675`, `SAT-MapIt.pdf` Sec. 4.3 & Sec. 6).
- **Official Implementation (`82c30993b087fb1b836f7e5d485bcc6db04b6fe7`):** `mapper/RegisterAllocator.py`, `mapper/interference.py`, `mapper/instruction.py`, `mapper/ISA.py`, `mapper/mapper.py`.
- **Stage 3 Original Reproduction (`fa077f8587607218b04e26cc41c9184c56e49ce5`):** `src/register_allocator_original.py`.
- **Researcher's Learning Implementation:** `src/register_allocator.py`.
- **Verified Implementation (New):** `src/register_allocator_verified.py`.

### Core Answers to the Six Mission Questions
1. **Is the paper's RA model sound and sufficient?** Under `Model M_abstract` (RBW, always-write-OR, NOP-preserves-OR, unit latency, $\Delta \in [1, II]$), the SSA interference-graph model is sound and sufficient for steady-state kernel execution. However, the paper leaves sub-cycle RW ordering and simultaneous OR+IR hardware write semantics undocumented, and under `instruction.py`'s single-destination ISA (`Model M_isa`), interference-graph coloring alone cannot detect cross-PE OR + same-PE IR producer conflicts (`RA-CE-006`). Prologue/epilogue/init/fini transitions remain unverified by RA.
2. **Does the official implementation faithfully realize the paper model?** **No.** It contains multiple severe correctness bugs causing both **silent data corruption (false positives)** and **false infeasibility / crashes (false negatives)**.
3. **What defects exist?** 8 confirmed counterexamples (`RA-CE-001` through `RA-CE-008`), including 3 `CRITICAL` silent data corruption bugs, 3 `HIGH` false-negative/crash bugs, and 2 `MEDIUM` robustness/contract bugs.
4. **When do false positives / false negatives occur?** Documented with minimal reproducible counterexamples in `docs/03_register_allocation/counterexamples/`.
5. **Can an independently verified RA be constructed?** **Yes**, within explicit hardware and steady-state preconditions (`src/register_allocator_verified.py`), cross-checked against two independent RA oracles (`ra_bruteforce_oracle`, `ra_z3_constraint_oracle`) and a dynamic token-provenance simulator (`simulate_allocation`).
6. **Does allocation preserve data in Modulo Scheduling?** **Yes** for `src/register_allocator_verified.py` across all tested steady-state domains (`0` token mismatches across 10,000+ simulated witnesses), and **No** for Official/`register_allocator_original.py` (`RA-CE-001`, `RA-CE-002`, `RA-CE-006`) and for `register_allocator.py` under `single_destination` ISA (`RA-CE-006`).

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

---

## 3. Final Audit Scorecard (Observed Counts — Never Double-Counted)

| Metric | Observed Value | Source / Evidence |
|---|---|---|
| **Pytest unit & regression tests (Stage 3 RA)** | **47 executed: 47 passed, 0 failed, 0 skipped** | `tests/register_allocation/` |
| **Pytest full suite (Stage 1 + 2 + 3)** | **196 collected: 195 passed, 1 skipped (Lite env unset), 0 failed** | `.venv/bin/python -m pytest -v` |
| **Exhaustive OR preservation (`II=1..6`)** | **1,023 valid (II, cs, cd, mask) cases**, 0 verified mismatches | `test_need_register.py` |
| **Exhaustive periodic overlap (`II=1..7`)** | **4,676 interval pairs** ($\times 2$ RW modes), 0 verified mismatches | `test_periodic_overlap.py` |
| **Exhaustive graph coloring (`n=0..6`)** | **33,868 graphs / 235,881 budget checks**, 0 mismatches | `evidence/exhaustive_coloring_n0_to_n6.json` |
| **Bounded exhaustive E2E Domain 1 (1 PE, `II=1..4`)** | **5,257 valid mappings / 21,028 comparisons**, 0 verified mismatches, 5 orig FP, 275 orig FN | `evidence/bounded_exhaustive_e2e.json` |
| **Bounded exhaustive E2E Domain 2 (2 PE, `II=1..3`)** | **2,590 valid mappings / 7,770 comparisons**, 0 verified soundness failures | `evidence/bounded_exhaustive_e2e.json` |
| **Secondary hardware mode cross-check (`WBR` & `nop_preserves_or=False`)** | **1,200 randomized checks** vs BF, Z3 & Simulator, 0 mismatches | Post-review cross-check script |
| **Randomized fuzzing (`overlap` / `coloring` / `E2E`)** | **10,000 + 10,000 + 5,000 cases**, 0 verified mismatches, 0 sim failures | `evidence/fuzz_campaigns.json` |
| **Confirmed counterexamples** | **8** (`RA-CE-001`..`RA-CE-008`), all with JSON + pytest regression | `counterexamples/RA-CE-*.json` |
| **Critical non-equivalent mutants killed** | **24 / 24 (100.0%)** | `evidence/mutation_results.json` |
| **Verified RA code coverage** | **98.9% executable lines (270/273), 100.0% branch-header lines (96/96)** | `evidence/mutation_results.json` |
| **Unresolved / Out-of-Scope items** | Prologue/epilogue/init/fini cross-phase RA; OpenEdgeCGRA RTL hardware check for `always_write_or` vs `single_destination`; multi-cycle latency / $\Delta > II$. | `audit/00_source_and_architecture_audit.md`, `audit/07_register_assignment_correctness.md` |

---

## 4. Quality Gates Evaluation

| Gate | Status | Basis |
|---|---|---|
| **Gate A — Source Fidelity** | `PASS` | Official `82c3099` pinned, fidelity verified line-by-line, 15 hardware questions evidenced. |
| **Gate B — Mathematical Correctness** | `PASS` | Theorems 1–6 proven for `M_abstract` and DSATUR coloring; explicit boundaries stated for `M_isa` and `M_wbr`. |
| **Gate C — Oracle Independence** | `PASS` | Unrolled OR/overlap oracles, SAT & BF coloring, Z3 physical-constraint & BF RA oracles, and token simulator share zero code with `register_allocator_verified.py`. |
| **Gate D — Exhaustive Verification** | `PASS` | All bounded exhaustive domains completed with 0 verified mismatches. |
| **Gate E — Dynamic Data Correctness** | `PASS` | 0 token mismatches across all simulated verified witnesses in `M_abstract`, `M_isa`, and secondary modes. |
| **Gate F — Counterexample Verification** | `PASS` | All 8 counterexamples have JSON specs, minimality notes, Stage-2 mapping validity verified, and deterministic pytest regressions. |
| **Gate G — Test Strength** | `PASS` | 24/24 (100%) mutants killed; 98.9% executable line / 100% branch-header line coverage. |
| **Gate H — Regression** | `PASS` | Stage 1 + 2 suite (148 passed, 1 optional Lite skip) intact; Stage 2→3 integration & paper running example pass. |
| **Gate I — Independent Review** | `PASS_WITH_LIMITATIONS` | Agent G reviewed all artifacts directly, identified 4 post-audit fixes (WBR cross-PE OR check, zero-length WBR `is_overlap`, `nop_preserves_or=False` simulator write phase, and metric/doc precision) — all 4 fixed and re-verified (`195 passed, 1 skipped`, `24/24` mutants killed, `1,200` secondary-mode checks passed). Scope limits (no OpenEdgeCGRA RTL, steady-state only, bounded exhaustive domains) explicitly declared. |

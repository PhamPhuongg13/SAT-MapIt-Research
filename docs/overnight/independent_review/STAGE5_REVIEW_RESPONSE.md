# Stage 5 Independent Scientific Review — Evidence-Backed Response & Remediation Report

**Target Review Commit:** `ca587135c819cc52125584df6a8901a500e2f905` (`STAGE5_INDEPENDENT_SCIENTIFIC_REVIEW_VI.md`, Provisional **67/100 — CHANGES_REQUIRED**)  
**Immutable Baseline Commits Preserved (0-diff verified):**
- Stage 4 Research implementation: `120fe154d80eab7caf987bde697bdff957aae1ff` (`git diff --exit-code 120fe154 -- src tests` = empty)
- Stage 5 empirical ledger & raw witnesses: `8a6b2ea3bb84e8cd7945b83a0b535feeadadfa83` (`git diff --exit-code 8a6b2ea3 -- src tests docs/overnight/g3 docs/overnight/results` = empty)

**Remediation Branch:** `review/stage5-scientific-remediation-20261214`

---

## 1. Executive Summary of Independent Verification

| Finding | Severity | Reviewer Claim | Independent Verdict | Core Evidence |
|---|---|---|---|---|
| **H-01** | **HIGH** | Full-RA comparison on `bit-count1` (`II=3` vs `II=4`) is not equivalent; Original exited in C3 before Z3/RA due to `beq` last-cycle (`cd == II-1`); Research placed `beq` at `cycle=1`. | **CONFIRMED** | Unmodified Original replay on `cgra` (`evidence/cgra_original_h01_m01_diag.json`): `II=3` fails `addConstraint3` on edge `4→5` with **`z3_calls=0`**, then solves at `II=4` (`z3_calls=1`). All 6 Research `bit-count1` witnesses place `node 5 (beq)` at `cycle=1 != 2`. Reclassified `bit-count1` `II=3` vs `II=4` as a **provisional cross-contract observation**, NOT a proven same-model 25% superiority claim. |
| **H-02** | **HIGH** | `docs/overnight/g3/check_ra_witness.py` accepts `"INVALID_REGISTER_TOKEN"` and does not validate physical register allocation or assembly bindings, collapsing all scopes to `VALID_PRE_RA_WITNESS`. | **CONFIRMED & REMEDIATED (Standalone)** | Reproduced counterexample (`evidence/h02_adversarial_repro.json`): legacy checker returned `VALID_PRE_RA_WITNESS`. Left `docs/overnight/g3/` untouched per immutability; implemented `remediation/strict_ra_validator.py` + 24-case adversarial test suite (`test_strict_ra_validator.py`). Rejects **24/24** negative mutations (including every loophole raised by Codex CLI) and classifies all **139/139** historical witnesses under separate scope labels (`24 VALID_ORIGINAL_PHYSICAL_RA_AND_ASM`, `18 VALID_ABSTRACT_M_ABSTRACT_RA`, `97 VALID_ABSTRACT_PRE_RA`). **Remaining scientific gap documented openly:** 12/18 Research Full-RA witnesses (`bit-count1`, `sha-transform1`) fail branch-last enforcement (`6/18` pass: `reverse-bits1`), and `M_abstract` remains weaker than single-destination physical ISA (`evidence/m_abstract_vs_physical_probe.json`). |
| **M-01** | **MEDIUM** | Upstream `Original/Mapper/mapper.py` increments `II` at L568–571 without resetting Z3 solver, leaking stale assertions across `II`. | **REFUTED** | Direct source inspection of pinned `4c2b0945/Mapper/mapper.py` shows `addConstraint3` ALREADY invokes `self.s.reset()` before returning `False` on **both** exit paths (**L355–357** forward deps and **L444–446** backdeps). Live `cgra` instrumentation across all 6 benchmarks × `R ∈ {4,10}` × 2 variants (`native_unmodified` vs `diagnostic_outer_reset`, 24 isolated subprocess runs) confirms `assertions_after_c3 == 0` on every failed C3 and **`0/12` differences** in `II` or `kernel_signature`. |
| **M-02** | **MEDIUM** | `raw_trials.csv` `stdout_path`/`stderr_path`/`witness_path` (`raw/<batch>/...`) 404/broken, while files exist under `manifest_url` parent `raw/q-<config_hash>/...`. | **CONFIRMED & INDEX REMEDIATED** | Deterministic audit (`evidence/artifact_and_ledger_audit.json`): **145/145** `stdout_path`, **145/145** `stderr_path`, and **139/139** `witness_path` in `raw_trials.csv` fail as written, while resolving **100% (145/145, 145/145, 139/139)** via `manifest_url` parent with **0 SHA-256 mismatches** and **9/9 `SHA256SUMS`** verified. Published working index `evidence/remediated_artifact_index.csv` (preserving `raw_trials.csv` immutable). |
| **M-03** | **MEDIUM** | Bottleneck causal explanations (`reverse-bits1` legacy horizon, `stringsearch1` OOM, `gsm1` clauses) rely on code inspection rather than phase profiling. | **PARTIALLY CONFIRMED & INSTRUMENTED** | Executed non-modifying phase profiler on `cgra` (`evidence/m03_stage4_phase_profile.json`): directly measured `legacy_build_fixed_ii_problem` branch entry on `bit-count1` (`1,491,973` clauses, `2.346s` encode), `reverse-bits1` (`horizon=31`, `6,909,247` clauses, `11.380s` encode vs `0.591s` SAT), `sha-transform1` (`offset_time_domains`, `3,032,290` clauses, `4.690s` encode vs `1.609s` SAT), and directly logged `stringsearch1` `R=4` entering `legacy_build_fixed_ii_problem` at `II=2` (`legacy_horizon=58`, `13,920 <= 20,000`) before safe abort prior to OOM. No V2 optimization changes were made. |

---

## 2. Detailed Point-by-Point Responses to Findings & Section 11 Follow-ups

### Finding H-01 — Full-RA Model Inequivalence on `bit-count1` (`CONFIRMED`)

1. **Exact Source & Log Verification:**
   - Pinned `SAT-MapIt Original` (`4c2b0945`) `Mapper/mapper.py` L289 (`if self.DFG.getNode(nd).name in BRs and cd != (II - 1): continue`) restricts destination `beq` node `5` strictly to kernel cycle `II - 1`.
   - Unmodified replay on VM `cgra` (`prod_ra1-bit-count1-original-R4-r01` and `R10`, `evidence/cgra_original_h01_m01_diag.json`) confirms at `II = 3`:
     * `ASAP`/`ALAP` puts `node 4` in cycle `2` and `node 5` in cycle `0` only in KMS (`[(0, 0), (0, 1), (1, 2), (1, 5)]`, `[(0, 1), (0, 2), (0, 3)]`, `[(0, 1), (0, 2), (0, 4)]`).
     * `addConstraint3` skips `5` at `cd = 0 != 2`, leaves `tmp = []` on edge `(4, 5)`, prints `"No constraint for this dep. Need to check"`, `"4 5"`, `"Can't encode all the dependency - II too small"`, calls `self.s.reset()`, and returns `False` **with `z3_check_calls_by_ii = {"4": 1}` (`0` Z3 calls at `II = 3`)**.
   - Standalone inspection (`evidence/independent_139_witness_audit.json`) across all 139 witnesses shows **24/24 Original witnesses** satisfy `branch_last_pass = True` across all 6 benchmarks, while **0/6 Research `bit-count1` Full-RA witnesses** (`cycle = 1 != 2`) and **0/6 Research `sha-transform1` Full-RA witnesses** (`node 19 beq`) satisfy branch-last (**6/18 pass overall**: `reverse-bits1` only).
   - Research JSONL records confirm `mappings_tested = 1`, `mappings_blocked = 0` on all 6 `bit-count1` Full-RA runs (`examining [3]`).
2. **Global Phase Shift Diagnostic (`t' = t + 1`):**
   - Applying `t' = t + 1` to all 6 Research `bit-count1` Full-RA witnesses shifts `node 5 (beq)` to `cycle = 2 == II - 1` and passes **6/6** standalone abstract placement + branch-last checks (`bit_count1_global_phase_shift_diagnostic` in `independent_139_witness_audit.json`).
   - As correctly noted by the reviewer, this phase shift is **diagnostic only**: `M_abstract` (`output_write_mode="always_write_or"`, `evidence/m_abstract_vs_physical_probe.json`) permits writing `ROUT` + `IR` simultaneously without live-in/live-out/constant/assembly emission constraints (`RA-CE-006` class), so an `II = 3` mapping under identical Original ISA constraints remains **unproven**.
3. **Documentation Action:**
   - All Vietnamese deliverables (`START_HERE_VI.md`, `RESEARCH_REPORT_VI.{md,docx,pdf}`, and `SAT_MapIt_Research_Workbook_VI.xlsx`) now downgrade `bit-count1` Full-RA (`II=3` vs `II=4`) from a "25% superiority win / +33.33% hardware throughput" to a **descriptive cross-contract observation**, prominently displaying all **18 production pairs** (`2` cross-contract lower II + `9` tied II + `5` Research OOM + `2` Research `NOT_RUN`).

### Finding H-02 — Witness Validator Weaknesses (`CONFIRMED & REMEDIATED IN STANDALONE VALIDATOR`)

1. **Reproduction against Legacy Code (Immutable):**
   - Executing the reviewer's exact adversarial counterexample (`INVALID_REGISTER_TOKEN` in all 4 register fields of all 6 instructions on `prod_ra1-bit-count1-original-R4-r01/placement-witness.json`) against untouched `docs/overnight/g3/check_ra_witness.py` returned `{"status": "VALID_PRE_RA_WITNESS", "ra_scope": "original_partial_ra_and_assembly", "ii": 4}` (`evidence/h02_adversarial_repro.json`). **Confirmed.**
2. **Hardened Standalone Validator (`remediation/strict_ra_validator.py`) & Adversarial Verification:**
   - Rather than mutating immutable `docs/overnight/g3/`, we built `remediation/strict_ra_validator.py` and iteratively hardened it against an independent Codex CLI adversarial audit (`CODEX_STAGE5_REMEDIATION_AUDIT.md`):
     * **Fail-closed token whitelist:** accepts only `-1`, integer `0..R-1` (outreg only), `"R<idx>"` (`0 <= idx < R`), `"ROUT"`, neighbor ports `"RCL"/"RCR"/"RCT"/"RCB"`, `"ZERO"/"CONST"`, and exact per-node declared integer constant literals; enforces `slot 3 == -1` on non-ternary opcodes (supporting ternary mux `bsfa`/`bzfa` on `gsm1`/`stringsearch1`).
     * **Full edge & neighbor binding:** requires every cross-PE edge consumer to read the exact neighbor direction pointing back to producer PE, and requires every same-PE edge consumer to read either producer's `R<idx>` (with physical live-range non-interference check) or `ROUT` (only when un-clobbered across strict intermediate cycles).
     * **Mandatory full Original assembly binding:** refuses `VALID_ORIGINAL_PHYSICAL_RA_AND_ASM` if `stdout.log` is omitted; checks exact `II`-length `Kernel`, `NOP` on all unoccupied slots, opcode match between DFG node opcode and emitted ISA mnemonic (`SADD`/`LAND`/`SRT`/`BSFA`/`BZFA`/`BEQ`/`BNE`/etc.), Init `LWD` loads, and Fini `SWD` stores.
     * **Independent `M_abstract` periodic interference K-coloring:** zero imports from `src/`; verifies non-negative folded stages (`t < horizon`) and solves exact circular-arc backtracking K-coloring on half-open intervals `[sa, ea)` modulo `II`.
   - **Test Results (`remediation/test_strict_ra_validator.py` → `evidence/strict_139_validation_report.json`):**
     * **24 / 24 adversarial negative tests REJECTED:** `INVALID_REGISTER_TOKEN`, wrong same-PE producer register, wrong neighbor direction (`RCL` vs `RCR`), overlapping same-PE physical live ranges, non-last branch cycle, missing Init `LWD`, undeclared constant (`999` and `0` on `"1"`), all-NOP assembly, duplicate nodes, omitted `stdout.log`, fabricated `GARBAGE` 1-cycle kernel + `LWD garbage`, dropped cross-PE `RCR`, dropped producer `outreg` `0 -> -1`, int `0` in non-mux slot 3, Codex 1-PE `II=6` 3-clique overlapping lifetimes at `R=1` & `R=2` (passes at `R=3`), negative folded stage, bare `BNE` asm, `BNE INVALID, INVALID, 99999` asm, omitted `Fini` section despite live-out edges, dropped `R0` read on clobbered same-PE `ROUT` (`0→4` on `bit-count1`), `SWD INVALID` in Fini, and `LAND ROUT, ROUT, ZERO` dropping same-PE `R0` in Kernel assembly.
     * **139 / 139 existing witnesses PASS under strict non-conflating native scopes:**
       - `VALID_ORIGINAL_PHYSICAL_RA_AND_ASM`: **24**
       - `VALID_ABSTRACT_M_ABSTRACT_RA`: **18** (`6` pass branch-last; `12` fail branch-last when enforced)
       - `VALID_ABSTRACT_PRE_RA`: **97**

### Finding M-01 — Upstream Solver State Leakage (`EMPIRICALLY REFUTED`)

1. **Reviewer Claim vs. Pinned Source Code:**
   - The review cited `4c2b0945/Mapper/mapper.py` L568–571 (`if not self.addConstraint3(...): II += 1; continue`) and L612–614 (`self.s.reset()` on solver non-SAT), concluding that stale constraints added before a failed dependency at L346–351 survive across `II`.
   - Direct inspection of `addConstraint3` inside the exact same file shows that **both** early-return failure paths ALREADY invoke `self.s.reset()` before returning `False`:
     * Forward dependency failure (**L355–357**): `if not all_dep_encoded: self.s.reset(); return all_dep_encoded`
     * Back-dependency failure (**L444–446**): `if not all_dep_encoded: self.s.reset(); return all_dep_encoded`
2. **Controlled Replay Verification (`cgra`):**
   - Executed unmodified `4c2b0945` vs an in-memory `diagnostic_outer_reset` wrapper across all 12 benchmark×R pairs (`6 benchmarks × {R=4, 10} × 2 variants = 24` isolated subprocess runs, `evidence/cgra_original_h01_m01_diag.json`).
   - Every failed `addConstraint3` exited with **`len(self.s.assertions()) == 0`**, and **`0 / 12` pairs** showed any difference in returned `II` or `kernel_signature`.
   - Conclusion: M-01's state-leakage diagnosis is refuted by both the pinned source code and executable replay.

### Finding M-02 — Broken CSV Artifact Paths (`CONFIRMED & INDEX REMEDIATED`)

- `remediation/verify_artifacts_and_ledger.py` audited all 215 rows in `docs/overnight/results/raw_trials.csv` and `raw_trials.jsonl`:
  * **9 / 9 `SHA256SUMS`** entries match byte-for-byte.
  * **145 / 145 `stdout_path`**, **145 / 145 `stderr_path`**, and **139 / 139 `witness_path`** strings in `raw_trials.csv` point to non-existent `raw/<batch_id>/...`.
  * Resolving relative to `manifest_url` parent (`raw/q-<config_hash>/...`) recovers **145 / 145 stdout**, **145 / 145 stderr**, **139 / 139 witnesses**, and **145 / 145 `run-manifest.json`** with **0 SHA-256 mismatches**.
  * Published repaired artifact lookup CSV at `docs/overnight/independent_review/evidence/remediated_artifact_index.csv` (SHA-256 recorded in `evidence/artifact_and_ledger_audit.json`), without modifying immutable `raw_trials.csv`.

### Finding M-03 — Bottleneck Causal Attribution (`PARTIALLY CONFIRMED & INSTRUMENTED`)

- Collected non-modifying Stage 4 runtime phase measurements on `cgra` (`evidence/m03_stage4_phase_profile.json`):
  * **`bit-count1` (`R=4`):** entered `legacy_build_fixed_ii_problem` at `II=3`, `horizon=21`, `1,491,973` clauses, pure Python `encode_build_s = 2.346s`, `sat_time_s = 0.0727s`, `total_s = 2.9693s`.
  * **`reverse-bits1` (`R=4`):** directly observed entering `legacy_build_fixed_ii_problem` (`horizon=31`), `6,909,247` clauses, `encode_build_s = 11.3803s` vs `sat_time_s = 0.5909s`, `total_s = 14.3546s`, `peak_rss = 1610.63 MiB`.
  * **`sha-transform1` (`R=4`):** directly observed entering `offset_time_domains` (`II=2`: `off_H=14`, `0.757s`, `529,410` clauses; `II=3`: `off_H=21`, `4.690s` encode vs `1.609s` SAT, `3,032,290` clauses, `total_s = 8.3016s`).
  * **`stringsearch1` (`R=4`):** directly logged entering `legacy_build_fixed_ii_problem` at `II=2` (`legacy_horizon=58`, `product=13,920 <= 20,000`) immediately before safe diagnostic abort prior to OOM.
- No V2 algorithmic edits were introduced; all `gsm1` / `sha11` optimization ideas remain separated as future V2 hypotheses.

---

## 3. Section 11 Follow-up Verification Checklist

1. **Stage 4 Baseline & Regression Suite + 42 Upstream SHA-256s:**
   - `git diff --exit-code 120fe154 -- src tests` = `0` locally and on `cgra` (`evidence/stage4_pytest_regression.txt`).
   - Full `pytest` on `cgra` pinned against `references/SAT-MapIt` (`82c30993`) and `references/SAT-MapIt-Lite` (`65f042e4`): **256 passed in 18.15s** (`PYTEST_EXIT=0`).
   - All **42 / 42** upstream role files (6 benchmarks × 7 roles) match byte-for-byte between Original `4c2b0945`, Lite `65f042e4`, and `original_ra_candidate.json`; `benchmarks/sqrt/isqrt321_edges` verified (`12` lines, duplicate pair `(2, 4)` appearing twice) (`evidence/upstream_42_provenance.json`).
2. **139-Witness Audit, M-02 Index & Strict Validator Adversarial Suite:** Completed (`evidence/independent_139_witness_audit.json`, `evidence/artifact_and_ledger_audit.json`, `evidence/remediated_artifact_index.csv`, `evidence/strict_139_validation_report.json` — `24/24` negative tests rejected, `139/139` pass native scope).
3. **Unmodified Original Replay & M-01 Diagnostic:** Completed on `cgra` (`evidence/cgra_original_h01_m01_diag.json`, `24/24` isolated subprocess runs, `0/12` diff, `0` solver assertions after failed C3).
4. **Research Branch-Last Phase Shift & Boundary Probe:** Completed (`phase_shift_pass_count = 6/6` diagnostic abstract+branch-last; `evidence/m_abstract_vs_physical_probe.json` confirms 4-node `M_abstract` vs single-destination ISA difference).
5. **Updated Vietnamese Report & Workbook:** Updated (`START_HERE_VI.md`, `RESEARCH_REPORT_VI.{md,docx,pdf}`, `SAT_MapIt_Research_Workbook_VI.xlsx`) to reclassify `bit-count1` Full-RA as cross-contract provisional observation, show all 18 production pairs prominently, state M-01 refutation & H-02 validator remediation accurately, and preserve all 19 Group B sheets verbatim.
6. **Independent Cross-Audit via Codex CLI:** Iterative adversarial verification captured in `CODEX_STAGE5_REMEDIATION_AUDIT.md`, `CODEX_STAGE5_FINAL_VERIFY.md`, `CODEX_STAGE5_FINAL_VERIFY_V2.md`, and `CODEX_STAGE5_FINAL_VERIFY_V3.md`; all identified validator loopholes closed and re-verified (`24/24` negative tests rejected).

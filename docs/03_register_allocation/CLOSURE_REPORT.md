# Stage 3 — Register Allocation Correctness Audit Closure Report

## 1. Status Recommendation

**Status:** **`READY_FOR_REVIEW_WITH_LIMITATIONS`**

Stage 3 audit work is complete, committed on branch `research/register-allocation-correctness-audit`, and submitted for **Research Supervisor** review and final sign-off. Branch `main` was not modified, Stage 1/2 code and `src/register_allocator_original.py` / `src/register_allocator.py` remain untouched, and Stage 4 was not started.

---

## 2. Provenance & Preserved Baselines

- **Research Branch:** `research/register-allocation-correctness-audit`
- **Base Commit:** `fa077f8587607218b04e26cc41c9184c56e49ce5`
- **Official SAT-MapIt Reference Commit:** `82c30993b087fb1b836f7e5d485bcc6db04b6fe7`
- **Verified RA Implementation:** `src/register_allocator_verified.py`
- **Preserved Untouched:** `src/cgra_original.py` (Researcher's uncommitted whitespace preserved), `src/cgra_verified.py`, `src/cgra_fixed_ii_verified.py`, `src/fixed_ii_reference.py`, `src/register_allocator_original.py`, `src/register_allocator.py`.

---

## 3. Summary of Key Findings

1. **Paper Model (`SAT-MapIt.pdf` Sec. 4.3, Sec. 6):** Sound and complete for steady-state kernel execution under `Model M_abstract` (`read_before_write`, `always_write_or`, `nop_preserves_or`, unit latency, $\Delta \in [1, II]$). However, sub-cycle RW ordering and simultaneous OR+IR hardware behavior (`always_write_or` vs `instruction.py`'s single-destination `outreg`) are undocumented, and Section 4.3 references SSA chordal coloring (`[16]`) whereas periodic modulo schedules produce circular-arc interference graphs.
2. **Official SAT-MapIt (`RegisterAllocator.py` + `interference.py`):** Contains severe correctness bugs causing silent data corruption (`RA-CE-001` `tmp_max` vertex drop; `RA-CE-002` unmerged intervals + `setOutputRegisters` overwrite), false negatives/crashes (`RA-CE-003` `time_s == time_d` `exit(0)`; `RA-CE-004` asymmetric wrap-around overlap; `RA-CE-005` `max_degree + 1 > rf_size` `exit(0)`), and robustness/ISA bugs (`RA-CE-006`, `RA-CE-007`).
3. **Learning Implementation (`src/register_allocator.py`):** Fixes Official's core algorithmic bugs on valid reverse-convention `M_abstract` mappings (`0` mismatches in Domain 1 & Domain 2 `always_write_or`), but omits input validation (`RA-CE-008`), fails periodic translation invariance on un-normalized inputs, and produces corrupt witnesses under `single_destination` ISA (`RA-CE-006`: `1,026 / 7,770` checks in Domain 2).
4. **Verified Implementation (`src/register_allocator_verified.py`):** Explicitly enforces all input preconditions, supports `"reverse"`, `"forward"`, and `"absolute"` conventions, proves Theorems 1–6, and agrees 100% with independent oracles and dynamic token simulation across all audited steady-state domains.

---

## 4. Independent Review (Agent G) Disposition

Agent G directly inspected the code, tests, counterexamples, and JSON evidence and identified four issues, all of which were resolved and re-verified prior to closure:
1. **`M_wbr` cross-PE OR check:** Fixed in `src/register_allocator_verified.py:validate_edges` and `tests/register_allocation/oracles.py:ra_z3_constraint_oracle`; regression test added and 1,200 secondary-mode cross-checks passed (`0` mismatches).
2. **Zero-length WBR interval overlap:** Removed incomplete `_is_overlap_closed_point` helper in `src/register_allocator_verified.py:is_overlap`; regression test added (`test_input_contract.py`).
3. **`nop_preserves_or=False` write phase in simulator:** Moved `NOP_CLOBBER` to the write phase in `tests/register_allocation/simulator.py` so `read_before_write` reads precede idle-PE clobbers; regression test added (`test_reference_oracles.py`).
4. **Metric & documentation precision:** Corrected `1,384` $\to$ `1,023`, updated line/branch coverage descriptions (`270/273` = `98.9%`, `96/96` branch-header lines), fixed docstrings, added Theorem 6 DSATUR proof, and anchored `test_mutation_targets.py` to independent `oracles.is_valid_coloring`.

---

## 5. Known Limitations & Unverified Scope

1. **No OpenEdgeCGRA RTL Simulation:** Physical hardware resolution of `always_write_or` vs `single_destination` and `RBW` vs `WBR` requires RTL inspection/simulation outside this Python repository.
2. **Steady-State Kernel Scope Only:** `Init` / `Prolog` / `Epilog` / `Fini` transitions, live-in/live-out register liveness across loop entry/exit, and `BSFA`/`BZFA` `muxflag` predicate encoding are outside the verified steady-state contract.
3. **Model Restrictions:** Unit operation latency, $\Delta_e \in [1, II]$, and direct connectivity (no multi-hop routing) inherited from Stages 1–2.
4. **Bounded Exhaustive Scope:** Exhaustive E2E verification covers bounded small domains (`1 PE, II=1..4, N<=4`; `2 PE, II=1..3, N in {2,3}`); general unbounded guarantees rely on Theorems 1–6 and 25,000+ randomized tests.

---

## 6. Reproduction Commands

```bash
# 1. Core regression & Stage 1-3 suite (195 passed, 1 optional Lite skip)
SAT_MAPIT_OFFICIAL_DIR=/tmp/sat-mapit-official .venv/bin/python -m pytest -v

# 2. Stage 3 RA core tests only (47 passed, <2s)
SAT_MAPIT_OFFICIAL_DIR=/tmp/sat-mapit-official .venv/bin/python -m pytest tests/register_allocation -v

# 3. Heavy exhaustive, differential, fuzz, and performance campaigns
SAT_MAPIT_OFFICIAL_DIR=/tmp/sat-mapit-official .venv/bin/python -m tests.register_allocation.run_campaigns

# 4. Mutation testing (24/24 killed) and coverage report
.venv/bin/python -m tests.register_allocation.run_mutations
```

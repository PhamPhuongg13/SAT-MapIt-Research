# Stage 3 — Register Allocation Correctness Audit Closure Report

## 1. Status Recommendation

**Status:** **`READY_FOR_REVIEW_WITH_LIMITATIONS`**

Stage 3 audit work is complete, committed on branch `research/register-allocation-correctness-audit`, and submitted for **Research Supervisor** review and final sign-off. Branch `main` was not modified, Stage 1/2 code and `src/register_allocator_original.py` / `src/register_allocator.py` remain untouched, and Stage 4 was not started.

---

## 2. Provenance & Preserved Baselines

- **Research Branch:** `research/register-allocation-correctness-audit`
- **Base Commit:** `fa077f8587607218b04e26cc41c9184c56e49ce5`
- **Official SAT-MapIt Reference Commit:** `82c30993b087fb1b836f7e5d485bcc6db04b6fe7`
- **Learning Implementation Snapshot (Committed Unmodified):** `src/register_allocator.py` (`SHA256: 03cfa2717f63f308a416e9caf86c7419e7fec9e5d2ac5a227e5b1b558652ee3e`)
- **Verified RA Implementation:** `src/register_allocator_verified.py`
- **External Dependencies:** `Python 3.15.2`, `pytest 9.2.0`, `z3 5.4.1`, `python-sat 1.9.dev25`, plus clean pinned upstream checkout `https://github.com/CristianTirelli/SAT-MapIt` @ `82c30993b087fb1b836f7e5d485bcc6db04b6fe7` (`SAT_MAPIT_OFFICIAL_DIR`), and `https://github.com/esl-epfl/OpenEdgeCGRA` @ `4a179fcf6faee18765f66baa0a30af91e3840728` (RTL evidence).
- **Preserved Untouched:** `src/cgra_original.py` (Researcher's uncommitted whitespace preserved, not committed), `SAT-MapIt.pdf` (not committed), `src/cgra_verified.py`, `src/cgra_fixed_ii_verified.py`, `src/fixed_ii_reference.py`, `src/register_allocator_original.py`.

---

## 3. Summary of Key Findings & Supervisor Review Remediation (Tasks 1–8)

1. **Task 1 (Clean-Checkout Reproducibility):** Committed `src/register_allocator.py` byte-for-byte unmodified (`SHA256: 03cfa2717f63f308a416e9caf86c7419e7fec9e5d2ac5a227e5b1b558652ee3e`), left Researcher's uncommitted `src/cgra_original.py` and `SAT-MapIt.pdf` untouched, documented exact runtime dependency versions, and verified the full suite (`197 passed, 1 skipped`) inside a clean `git worktree`.
2. **Task 2 (`RA-CE-009` Candidate Counterexample):** Confirmed Stage-2 validity of `II=3, R=1, {0:(0,0,0), 1:(0,1,0), 2:(0,2,0), 3:(1,1,0)}, [(0,2,0),(0,3,0)]` and its dummy-IR witness (`outregs[0]=-1`, `outregs[1]=0`) under `M_isa_general`; fixed prior pruning in `ra_bruteforce_oracle` and added `RA-CE-009.json` + regression test.
3. **Task 3 (Model & Status Semantics):** Separated `M_abstract`, `M_isa_conservative`, `M_isa_general` (exact PySAT physical solver), and `M_wbr`, with explicit non-ambiguous statuses (`PROVEN_FEASIBLE`, `PROVEN_INFEASIBLE`, `CONSERVATIVE_REJECT`, `UNSUPPORTED`, `TIMEOUT`, `UNKNOWN`, plus `ValueError` for invalid inputs). Conservative rejections have `success=None, proven_infeasible=False` (`0` false `UNSAT`s across Domain 2).
4. **Task 4 (Oracle Independence):** Expanded `ra_bruteforce_oracle` to enumerate `{-1, 0..R-1}^|V|` for all scheduled nodes, ensured `ra_z3_constraint_oracle` returns `UNKNOWN` on `z3.unknown`, and cross-checked both oracles + `VRA` + `simulate_allocation` across Domain 2 (`7,770` checks $\times 2$ physical modes, `0` disagreements).
5. **Task 5 (Mutation & Coverage Harness):** Upgraded `tests/register_allocation/run_mutations.py` to require unmodified baseline PASS in the same isolated temp sandbox, verify mutated module path resolution, separate collection/syntax/infra errors from assertion failures, capture failed test evidence, kill `26/26 (100.0%)` mutants, and measure real two-outcome bytecode branch coverage via Python 3.15 `sys.monitoring` + `dis` (`382/396 = 96.46%` lines; `352/398 = 88.44%` branch outcomes; `coverage.py` unavailable offline).
6. **Task 6 (Official Adapter & CE Fidelity):** `RA-CE-001`..`007` execute pinned Official `82c3099` in subprocess (`require=True`); `official_adapter.py` validates true 2D torus neighbor directions (`RCR/RCL/RCT/RCB`) and operand ports without fabricating OR routing; all `RA-CE-001`..`009.json` `reproduction_command` entries point to executable pytest node IDs verified individually.
7. **Task 7 (OpenEdgeCGRA RTL Inspection & Research Scope):** Static inspection of `OpenEdgeCGRA` (`4a179fc`: `cgra_rcs.sv`, `datapath.sv`, `reg_file.sv`, `cgra_bitstream_gen.py.tpl`) established `RBW`, `nop_preserves_or=True`, and `reg_we=1` writing both `RF` and `ROUT` (`M_abstract`); dynamic Verilog simulation was **not** run, and universal guarantees remain scoped to Theorems 1–6 while bounded checks cover Domain 1 & Domain 2.
8. **Task 8 (Final Regression & Independent Review):** Full Stage 1–3 suite + campaigns + mutations re-run cleanly on committed tree via clean worktree; Stage 4 untouched.

---

## 4. Known Limitations & Unverified Scope

1. **Static RTL Only:** OpenEdgeCGRA RTL (`4a179fc`) source files and bitstream template were directly inspected, but dynamic SystemVerilog simulation was **not** executed.
2. **Steady-State Kernel Scope Only:** `Init` / `Prolog` / `Epilog` / `Fini` transitions, live-in/live-out register liveness across loop entry/exit, and `BSFA`/`BZFA` `muxflag` predicate encoding remain outside the verified steady-state contract.
3. **Model Restrictions:** Unit operation latency, $\Delta_e \in [1, II]$, and direct connectivity (no multi-hop routing) inherited from Stages 1–2.
4. **Bounded Exhaustive Scope:** Exhaustive E2E verification covers bounded small domains (`1 PE, II=1..4, N<=4`; `2 PE, II=1..3, N in {2,3}`); general unbounded guarantees derive from Theorems 1–6 (for `M_abstract`/coloring) and CNF exactness (`M_isa_general`).

---

## 5. Reproduction Commands (Clean Checkout)

```bash
# 0. Clean worktree verification + pinned official repo
git clone https://github.com/CristianTirelli/SAT-MapIt /tmp/sat-mapit-official
git -C /tmp/sat-mapit-official checkout 82c30993b087fb1b836f7e5d485bcc6db04b6fe7

# 1. Core regression & Stage 1-3 suite (197 passed, 1 optional Lite skip)
PYTHONDONTWRITEBYTECODE=1 SAT_MAPIT_OFFICIAL_DIR=/tmp/sat-mapit-official .venv/bin/python -m pytest -v

# 2. Stage 3 RA core tests only (49 passed)
PYTHONDONTWRITEBYTECODE=1 SAT_MAPIT_OFFICIAL_DIR=/tmp/sat-mapit-official .venv/bin/python -m pytest tests/register_allocation -v

# 3. Exhaustive, differential, fuzz, and performance campaigns
PYTHONDONTWRITEBYTECODE=1 SAT_MAPIT_OFFICIAL_DIR=/tmp/sat-mapit-official .venv/bin/python -m tests.register_allocation.run_campaigns

# 4. Isolated mutation testing (26/26 killed) and sys.monitoring branch coverage
PYTHONDONTWRITEBYTECODE=1 SAT_MAPIT_OFFICIAL_DIR=/tmp/sat-mapit-official .venv/bin/python -m tests.register_allocation.run_mutations
```

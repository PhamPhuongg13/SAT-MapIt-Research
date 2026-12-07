# RA-14 — Regression and Integration Verification

## 1. Stage 1 & Stage 2 Regression

Executed the full repository suite (`SAT_MAPIT_OFFICIAL_DIR=/tmp/sat-mapit-official .venv/bin/python -m pytest -v`):
- **Total collected:** 195 tests (149 Stage 1/2 + 46 Stage 3 RA core tests).
- **Result:** **194 passed, 1 skipped, 0 failed** in `1.20s` (the 1 skip is Stage 2's optional `SAT_MAPIT_LITE_DIR` check, identical to baseline).
- Stage 1 and Stage 2 source files (`cgra_verified.py`, `cgra_fixed_ii_verified.py`, `fixed_ii_reference.py`) and Stage 3 baseline files (`register_allocator_original.py`, `register_allocator.py`) were not modified.

---

## 2. Stage 2 → Stage 3 End-to-End Integration (`test_integration.py`)

Verified the full pipeline:
$$\text{DFG} \longrightarrow \text{Fixed-II SAT Mapping (\texttt{solve\_fixed\_ii})} \longrightarrow \text{Verified RA (\texttt{iteration\_convention="absolute"})} \longrightarrow \text{Dynamic Simulator (\texttt{simulate\_allocation})}$$
- On the 5-node star (`nodes=["A","B","C","D","E"]`, `II=2`, `R=2`), `solve_fixed_ii` returns an absolute-time mapping `(pe, abs_time)`; `register_allocator_verified.register_allocation` consumes it cleanly without mutating the mapping, allocates valid registers, and passes `simulate_allocation`.

---

## 3. Paper Running Example Reproduction (`test_integration.py`)

Reproduced the Section 4.2 running example (`SAT-MapIt.pdf` p. 12, Figure 3(b), $II=3$, $2 \times 2$ torus, 11 nodes, 14 edges, reverse-folded labels) with `register_count = 4`:
- `register_allocator_verified`: `SAT` (valid IRs allocated on PE 1 for `10 -> 1` and on PE 2 for `6 -> 4`).
- `ra_z3_constraint_oracle`: `feasible = True`.
- `simulate_allocation`: `valid_steady_state = True` (`0` errors).

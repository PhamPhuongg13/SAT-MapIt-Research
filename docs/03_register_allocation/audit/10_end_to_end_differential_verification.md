# RA-10 — End-to-End Differential Verification

## 1. Comparison Protocol

Implementations compared:
- **Official (`82c3099`)**: `/tmp/sat-mapit-official/mapper/RegisterAllocator.py` (via isolated subprocess adapter).
- **Original Reproduction**: `src/register_allocator_original.py`.
- **Learning Implementation**: `src/register_allocator.py`.
- **Verified Implementation**: `src/register_allocator_verified.py`.
- **Independent Oracles**: `ra_z3_constraint_oracle`, `ra_bruteforce_oracle`, and `simulate_allocation`.

Feasibility (`SAT` vs `INFEASIBLE`), witness validity via `simulate_allocation`, register bounds, and failure modes (`EXIT_0`, `CRASH`) were compared without requiring identical register indices.

---

## 2. Bounded Exhaustive Campaigns (`evidence/bounded_exhaustive_e2e.json`)

### Domain 1: 1 PE, $II \in \{1..4\}$, $N \in \{1..4\}$ ops
- **Formal generator:** All $\binom{II}{N}$ occupied-cycle subsets ($N \le 3$: all $2^{N^2}$ valid edge subsets; $N=4$: all $\le 4$-edge subsets), $R \in \{0, 1, 2, 3\}$.
- **Totals:** **5,257** valid mappings, **21,028** comparisons, **0** excluded valid candidates.
- **Results (`Model M_abstract`):**
  - `Verified` vs `Z3 Oracle`: **0 mismatches** (`0` simulator failures).
  - `Learning` vs `Z3 Oracle`: **0 mismatches** on this valid-mapping domain.
  - `Original`: **5 False Positives** (all failed `simulate_allocation` with `TOKEN_MISMATCH`), **275 False Negatives** (`EXIT_0` on feasible non-same-cycle mappings), and **16,372** `EXIT_0` crashes on valid same-cycle/self-loop mappings.

### Domain 2: 2 PEs ($0 \leftrightarrow 1$), $II \in \{1..3\}$, $N \in \{2, 3\}$ ops
- **Formal generator:** All $\binom{2 \cdot II}{N}$ PE-cycle placements and all $1..3$-edge valid subsets (satisfying timing + cross-PE $\zeta_2$ preservation), $R \in \{0, 1, 2\}$.
- **Totals:** **2,590** valid mappings, **7,770** comparisons.
- **Results:**
  - Under `always_write_or`: `Verified` vs `Z3 Oracle`: **0 mismatches**, **0** simulator failures; `Learning` vs `Z3 Oracle`: **0 mismatches**.
  - Under `single_destination`: `Verified` soundness failures: **0** (`0` invalid witnesses); `Learning` False Positives (witness fails `single_destination` simulation): **1,026**; `Verified` vs non-clobbering-IR Z3 oracle difference: **534** (explained in `RA-09`).

---

## 3. Core Differential Matrix (`test_differential.py`)

Verified exact agreement across Official (via `SAT_MAPIT_OFFICIAL_DIR`), Original, Learning, Verified, Z3, Brute-Force, and Simulator on core scenarios, plus confirmed Official/Original failure on `fanout_3_same_pe_r1` (5 nodes, $R=1$, 3 IR edges from node `0`).

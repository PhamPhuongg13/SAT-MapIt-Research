# RA-10 — End-to-End Differential Verification

## 1. Comparison Protocol

Implementations compared:
- **Official (`82c3099`)**: `/tmp/sat-mapit-official/mapper/RegisterAllocator.py` (via isolated subprocess adapter).
- **Original Reproduction**: `src/register_allocator_original.py`.
- **Learning Implementation**: `src/register_allocator.py`.
- **Verified Implementation**: `src/register_allocator_verified.py`.
- **Independent Oracles**: `ra_z3_constraint_oracle`, `ra_bruteforce_oracle`, and `simulate_allocation`.

Feasibility (`PROVEN_FEASIBLE` / `PROVEN_INFEASIBLE` / `CONSERVATIVE_REJECT` vs `SAT` / `EXIT_0`), witness validity via `simulate_allocation`, register bounds, and failure modes (`EXIT_0`, `CRASH`, `UNKNOWN`) were compared without requiring identical register indices.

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
- **Totals:** **2,590** valid mappings, **7,770** comparisons across **all 3 contracts** (`M_abstract`, `M_isa_conservative`, `M_isa_general`), cross-checked against BOTH `ra_z3_constraint_oracle` and `ra_bruteforce_oracle`:
  - **`M_abstract` (`always_write_or`):** `Verified` vs `Z3`: **0 mismatches**, `Verified` vs `BF`: **0 mismatches**, `BF` vs `Z3`: **0 mismatches**, `z3_unknown`: **0**, `sim_fail_verified`: **0**, `Learning`: **0 mismatches**.
  - **`M_isa_conservative` (`single_destination`, `ir_preserves_or=False`):** `5,700` `PROVEN_FEASIBLE`, `616` `CONSERVATIVE_REJECT`, `1,454` `PROVEN_INFEASIBLE`, **0 soundness failures**, **0 `PROVEN_INFEASIBLE` when `M_isa_general` feasible** (`534` of the `616` `CONSERVATIVE_REJECT` cases are feasible in `M_isa_general`).
  - **`M_isa_general` (`single_destination`, `ir_preserves_or=True`):** `6,234` `PROVEN_FEASIBLE`, `1,536` `PROVEN_INFEASIBLE`, `Verified` vs `Z3`: **0 mismatches**, `Verified` vs `BF`: **0 mismatches**, `BF` vs `Z3`: **0 mismatches**, `z3_unknown`: **0**, `sim_fail_verified`: **0**, `Learning` false positives under `single_destination`: **1,026**.

---

## 3. Core Differential Matrix (`test_differential.py`)

Verified exact agreement across Official (via `SAT_MAPIT_OFFICIAL_DIR`), Original, Learning, Verified, Z3, Brute-Force, and Simulator on core scenarios, plus confirmed Official/Original failure on `fanout_3_same_pe_r1` (5 nodes, $R=1$, 3 IR edges from node `0`).

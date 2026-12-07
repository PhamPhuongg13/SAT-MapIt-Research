# RA-09 — Independent Register Allocation Reference Oracles

## 1. Two Independent Reference Implementations

In `tests/register_allocation/oracles.py`, we implemented two RA reference oracles that **never** invoke `need_register`, `build_live_ranges`, `is_overlap`, interference-graph builders, or graph coloring:

1. **`ra_bruteforce_oracle`**:
   - Directly enumerates **all** legal physical per-node `outreg` destinations in `{-1, 0, ..., R-1}` for every scheduled node (without restricting consumer-free or cross-PE-free nodes to `-1`, so dummy `IR[r]` writes are included) and all admissible per-edge channel choices (`OR` vs `IR`) under `HardwareModel`, executing `simulate_allocation(...)` on every candidate until a valid dynamic witness is found or all candidates are exhausted.
2. **`ra_z3_constraint_oracle`**:
   - Encodes physical cycle-level hardware semantics directly in Z3 (`outreg[u] in [-1, R-1]`, `writes_or[u]`, `use_ir[e]`):
     - Cross-PE edges cannot use IR (`not use_ir[e]` unless `allow_cross_pe_ir`).
     - Any OR edge requires `writes_or[u]` and `not writes_or[w]` for all operations $w$ executing on $p_u$ during strict intermediate cycles $(t_u, t_u + \Delta_e)$ (plus `nop_preserves_or`, and consumer-cycle checks under `write_before_read`).
     - Any IR edge requires `outreg[u] >= 0` and `outreg[w] != outreg[u]` for all $w$ executing on $p_u$ strictly between producer write and consumer read across unrolled steady-state cycles $[0, 3 \cdot II)$.
   - Distinguishes `z3.sat` (`PROVEN_FEASIBLE`), `z3.unsat` (`PROVEN_INFEASIBLE`), and `z3.unknown` (`UNKNOWN`, `feasible=None`, never reported as `UNSAT`).

---

## 2. Oracle Cross-Check & Model Separation (`RA-CE-009`)

- **Complete Brute-Force vs Z3 Agreement:** Across Domain 2 (`7,770` comparisons under `always_write_or` and `7,770` comparisons under `single_destination`), plus secondary modes (`M_wbr`, `nop_preserves_or=False`) and `RA-CE-009`, `ra_bruteforce_oracle` and `ra_z3_constraint_oracle` had **0 disagreements** (`z3_unknown = 0`), and every feasible witness passed `simulate_allocation`.
- **Resolution of Prior Domain Discrepancy (`RA-CE-009`):**
  - Previously, `ra_bruteforce_oracle` pruned `outreg[w] = -1` for nodes without same-PE consumers, missing valid `single_destination` witnesses where an intermediate node writes a dummy `IR[r]` to preserve another producer's `ROUT` (discovered on `RA-CE-009`: `II=3, R=1, 0:(0,0,0), 1:(0,1,0), 2:(0,2,0), 3:(1,1,0), edges=[(0,2,0),(0,3,0)]`).
  - Both oracles now share the full physical destination domain `{-1, 0, ..., R-1}^|V|`.
- **Three Explicitly Separated Hardware/Solver Contracts in `register_allocator_verified.py`:**
  1. `M_abstract` (`always_write_or`): **0 mismatches** vs both `Z3` and `BF` across Domain 1 (`21,028` comparisons) and Domain 2 (`7,770` comparisons).
  2. `M_isa_conservative` (`single_destination, ir_preserves_or=False`): Follow-up conservative model returning `CONSERVATIVE_REJECT` (`success=None, proven_infeasible=False`) on conflicts or coloring failures with $R \ge 1$. Across Domain 2 (`7,770` comparisons): `5,700` `PROVEN_FEASIBLE`, `616` `CONSERVATIVE_REJECT`, `1,454` `PROVEN_INFEASIBLE`, **0 soundness failures**, and **0 false `PROVEN_INFEASIBLE`** when `M_isa_general` is feasible (`534 / 616` conservative rejections are feasible under non-clobbering dummy IR writes).
  3. `M_isa_general` (`single_destination, ir_preserves_or=True`): Exact PySAT physical solver matching both `Z3` and `BF` with **0 mismatches** across Domain 2 (`6,234` feasible, `1,536` infeasible, `0` simulator failures) and `RA-CE-009`.

# RA-09 — Independent Register Allocation Reference Oracles

## 1. Two Independent Reference Implementations

In `tests/register_allocation/oracles.py`, we implemented two RA reference oracles that **never** invoke `need_register`, `build_live_ranges`, `is_overlap`, interference-graph builders, or graph coloring:

1. **`ra_bruteforce_oracle`**:
   - Directly enumerates candidate per-node `outreg` assignments in $\{-1, 0, \dots, R-1\}$ and per-edge channel choices (`OR` vs `IR`) admissible under `HardwareModel`, executing `simulate_allocation(...)` on every candidate until a valid dynamic witness is found or all candidates are exhausted.
2. **`ra_z3_constraint_oracle`**:
   - Encodes physical cycle-level hardware semantics directly in Z3 (`outreg[u] in [-1, R-1]`, `writes_or[u]`, `use_ir[e]`):
     - Cross-PE edges cannot use IR (`not use_ir[e]`).
     - Any OR edge requires `writes_or[u]` and `not writes_or[w]` for all operations $w$ executing on $p_u$ during strict intermediate cycles $(t_u, t_u + \Delta_e)$ (plus `nop_preserves_or`).
     - Any IR edge requires `outreg[u] >= 0` and `outreg[w] != outreg[u]` for all $w$ executing on $p_u$ strictly between producer write and consumer read across unrolled cycles $[0, 3 \cdot II)$.

---

## 2. Oracle Cross-Check & Model Boundary

- **Agreement in overlapping bounded domains:** `ra_bruteforce_oracle` and `ra_z3_constraint_oracle` agreed **100%** across all tested scenarios under both `always_write_or` and `single_destination` (`test_reference_oracles.py`, `test_properties.py`), and every feasible witness passed `simulate_allocation`.
- **Important finding on `single_destination` (`Model M_isa` vs `M_isa_nonclobber`):**
  - Under `single_destination` where writing `IR[r]` does *not* clobber `ROUT`, `ra_z3_constraint_oracle` can assign a dummy IR (`outreg[w] >= 0`) to an intervening consumer-free op $w$ on $p_u$ so that $u$'s `ROUT` survives past $w$ (observed in **534 / 7,770** checks in Domain 2).
  - By contrast, `register_allocator_verified.py` follows SAT-MapIt's C3/`need_register` contract (every executed op on $p_u$ is modeled as clobbering `ROUT`), so `register_allocator_verified(..., HardwareSpec(output_write_mode="single_destination"))` is **100% sound** (`0` simulator failures) and complete relative to C3's OR-clobbering rule, while slightly conservative vs a hypothetical non-clobbering `ROUT` hardware optimization.

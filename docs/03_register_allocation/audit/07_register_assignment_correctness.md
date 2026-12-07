# RA-07 — Register Assignment and ISA Correctness

## 1. ISA Operand & Destination Analysis (`instruction.py`, `ISA.py`, `RegisterAllocator.py`)

Reading `/tmp/sat-mapit-official/mapper/ISA.py`, `instruction.py`, `RegisterAllocator.py:123-360`, and `SAT-MapIt.pdf` Section 6 establishes the following physical ISA semantics:

| Field | Legal Physical Values (`instruction.py`) | Hardware Meaning |
|---|---|---|
| `outreg` | `-1` (`ROUT`) or `0..R-1` (`R<k>`) | Single write destination printed in assembly (`OP Rd, ...`, lines `38-45, 112-167`). |
| `opA`, `opB` | `RCL`, `RCR`, `RCT`, `RCB`, `ROUT`, `R0..R<R-1>`, `CONST`, `ZERO` | Independent left/right ALU operand sources; `ROp == LOp` duplicates `opA` to `opB` (`RegisterAllocator.py:296-297`). |
| `muxflag` | `RCL`, `RCR`, `RCT`, `RCB`, `ROUT` | Predicate operand for `BSFA`/`BZFA`. **IR (`>= 0`) causes `exit(0)`** (`instruction.py:93-106`, matching `mapper.py:297`). |
| `immediate` | single integer | Only one constant operand per instruction (`RegisterAllocator.py:313-316` rejects dual `CONST`, though checks `ROp`/`LOp` instead of `opB`/`opA`). |

---

## 2. Confirmed ISA & Assignment Bugs

1. **Simultaneous Cross-PE OR + Same-PE IR Conflict (`RA-CE-006`, CRITICAL):**
   - If producer $u$ on PE $p_s$ feeds both a neighbor-PE consumer $v_1$ (which can ONLY read $p_s$'s `ROUT` via `RCR/RCL/RCT/RCB`) and a same-PE IR consumer $v_2$ (which sets `u.outreg >= 0`):
     - Under OpenEdgeCGRA RTL (`4a179fc`: `cgra_rcs.sv:241-245`, `reg_file.sv:26-34`, `cgra_bitstream_gen.py.tpl:166-170,268-275`, static inspection without dynamic Verilog simulation), asserting `reg_we=1` writes BOTH `reg_file[reg_sel]` and `rcs_res_reg` (`ROUT`), corresponding to `M_abstract`.
     - However, SAT-MapIt's assembly encoder `instruction.py:38-45,112-167` prints a **single** `outreg` destination (`ROUT` or `R0..Rk`), and under a single-destination ISA where `R_k` does not write `ROUT`, `v_1` reads stale/uninitialized `ROUT` — causing **silent data corruption**. Both Official `RegisterAllocator.py` and Learning `src/register_allocator.py` return `SAT` without checking single-destination legality (`test_counterexamples.py::test_ra_ce_006_single_destination_isa_simultaneous_or_ir`).
     - `src/register_allocator_verified.py` separates all three regimes explicitly:
       - `M_abstract` (`always_write_or`): exact; `u` writes both `ROUT` and `R_k`.
       - `M_isa_conservative` (`single_destination`, `ir_preserves_or=False`): returns `CONSERVATIVE_REJECT` (`success=None, proven_infeasible=False`) on conflicts or coloring failures with $R \ge 1$ (`SIMULTANEOUS_OR_IR_CONSERVATIVE_CONFLICT`), preventing Stage 4 from misclassifying conservatively rejected schedules as `UNSAT`.
       - `M_isa_general` (`single_destination`, `ir_preserves_or=True`): exact PySAT physical solver permitting non-clobbering dummy `IR` writes by intermediate operations (`RA-CE-009`).

2. **Conservative Rejection vs Non-Clobbering Dummy IR Writes (`RA-CE-009`, HIGH):**
   - Under `M_isa_general` (`single_destination` where writing `IR[r]` preserves `ROUT`), an operation with no same-PE consumers can write a dummy `IR[r]` solely to preserve an ancestor's `ROUT` across that cycle.
   - Witness on `II=3, R=1, mapping={0:(0,0,0), 1:(0,1,0), 2:(0,2,0), 3:(1,1,0)}, edges=[(0,2,0),(0,3,0)]`: `0` writes `OR`, `1` writes dummy `R0`, `3` reads `0`'s `OR` at cycle 1, and `2` reads `0`'s preserved `OR` at cycle 2 (`simulate_allocation` verified `True`).
   - Previously, `M_isa_conservative` mislabeled this rejection as `"INFEASIBLE"`, and `ra_bruteforce_oracle` pruned `outreg[1]` to `-1` (missing `R0`!). Both are now fixed: `M_isa_conservative` returns `CONSERVATIVE_REJECT`, `M_isa_general` finds the witness directly, and both `ra_bruteforce_oracle` and `ra_z3_constraint_oracle` agree (`PROVEN_FEASIBLE`).

2. **Predicate Operand in `RegisterAllocator.py:277-279` vs `instruction.py:105`:**
   - Official `RegisterAllocator.py:279` sets `destination.muxflag = source.outreg` when `outreg != -1`, whereas `instruction.py:93-106` crashes (`exit(0)`) if `muxflag >= 0`. (SAT C3 `mapper.py:297` tries to restrict `SEL` predicates to `ROUT`, though its `if len(tmp) == 0: continue` at line `351` actually skips adding the clause in some branches — noted as an upstream C3/SEL quirk.)

3. **Unchecked `ROp`/`LOp` vs `predicate` when producer feeds multiple slots of same consumer (`RegisterAllocator.py:264-279`):**
   - `if LOp == id ... elif ROp == id ... elif predicate == id` skips `predicate` if `LOp == predicate == id`, while line `296` only repairs `ROp == LOp`.

4. **Init / Prologue / Epilogue / Fini Boundary (`RA-00` Q13):**
   - Official `generateInit`/`generateFini` (`mapper.py:905-1166`) reuse kernel `instruction` objects and allocate `live_in` loads into `ra.rf[p]` *after* RA without checking cross-boundary liveness. Thus **executable assembly correctness beyond steady-state kernel execution remains outside the verified guarantee** (`ARCHITECTURE_DEPENDENT` / out-of-scope).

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
     - In `instruction.py`, `u` prints `OP R0, ...`, NOT `ROUT`.
     - Official `RegisterAllocator.py` and Learning `src/register_allocator.py` both return `SAT`, producing a witness where $v_1$ reads stale/uninitialized `ROUT` under `Model M_isa` (`single_destination`), causing **silent data corruption** (observed in **1,026 / 7,770** checks in Domain 2!).
     - `src/register_allocator_verified.py` explicitly models `output_write_mode`:
       - Under `always_write_or` (`Model M_abstract`): valid (`u` writes both `ROUT` and `R_k`).
       - Under `single_destination` (`Model M_isa`): detects conflict and returns `INFEASIBLE` (`SIMULTANEOUS_OR_IR_UNSUPPORTED_IN_SINGLE_DEST`), while redirecting same-PE non-IR edges of `u` to read `u`'s `IR[outreg]` when no cross-PE edge exists (`test_live_ranges.py`).

2. **Predicate Operand in `RegisterAllocator.py:277-279` vs `instruction.py:105`:**
   - Official `RegisterAllocator.py:279` sets `destination.muxflag = source.outreg` when `outreg != -1`, whereas `instruction.py:93-106` crashes (`exit(0)`) if `muxflag >= 0`. (SAT C3 `mapper.py:297` tries to restrict `SEL` predicates to `ROUT`, though its `if len(tmp) == 0: continue` at line `351` actually skips adding the clause in some branches — noted as an upstream C3/SEL quirk.)

3. **Unchecked `ROp`/`LOp` vs `predicate` when producer feeds multiple slots of same consumer (`RegisterAllocator.py:264-279`):**
   - `if LOp == id ... elif ROp == id ... elif predicate == id` skips `predicate` if `LOp == predicate == id`, while line `296` only repairs `ROp == LOp`.

4. **Init / Prologue / Epilogue / Fini Boundary (`RA-00` Q13):**
   - Official `generateInit`/`generateFini` (`mapper.py:905-1166`) reuse kernel `instruction` objects and allocate `live_in` loads into `ra.rf[p]` *after* RA without checking cross-boundary liveness. Thus **executable assembly correctness beyond steady-state kernel execution remains outside the verified guarantee** (`ARCHITECTURE_DEPENDENT` / out-of-scope).

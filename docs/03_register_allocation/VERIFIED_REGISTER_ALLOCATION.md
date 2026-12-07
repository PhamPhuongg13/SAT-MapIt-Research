# Verified Register Allocation Specification (`src/register_allocator_verified.py`)

## 1. Purpose & Design

`src/register_allocator_verified.py` implements the verified steady-state Register Allocator for SAT-MapIt under an explicit input contract and parameterized `HardwareSpec`.

## 2. Explicit Scope & Guarantees

- **Supported Hardware Contracts (`HardwareSpec`):**
  1. `Model M_abstract` (default): `rw_order="read_before_write"`, `output_write_mode="always_write_or"`, `nop_preserves_or=True`.
     - **Theorem (Soundness & Completeness):** For any valid Stage-2 mapping $(N, E, \mathcal{A}, II, M)$ with $\Delta_e \in [1, II]$, `register_allocation` returns `status="SAT"` (with a dynamically verified steady-state witness) **if and only if** a valid steady-state register allocation with $\le R$ IRs per PE exists in `M_abstract` (assuming `timeout_seconds` does not expire).
  2. `Model M_isa`: `rw_order="read_before_write"`, `output_write_mode="single_destination"`, `nop_preserves_or=True`.
     - **Soundness:** Every `"SAT"` witness returned executes cleanly on `single_destination` hardware (`0 / 7,770` simulator failures in Domain 2), rejecting simultaneous cross-PE OR + same-PE IR producers (`SIMULTANEOUS_OR_IR_UNSUPPORTED_IN_SINGLE_DEST`) and redirecting same-PE non-IR edges when the producer writes an IR.
     - **Conservatism:** Matches C3's rule that every executed op clobbers `ROUT`; does not attempt dummy-IR writes on unrelated ops to spare `ROUT`.
  3. `Model M_wbr`: `rw_order="write_before_read"` sensitivity mode (forces IR for all same-PE edges and self-interference on full-period $\Delta = II$).
- **Iteration Conventions:** `"reverse"` (default, Stage 1/2), `"forward"` (Official `mapper.py`), and `"absolute"` (Stage 2 `solve_fixed_ii` output).
- **Non-Guarantees:** Prologue/epilogue/live-in/live-out (`Init`/`Fini`) assembly verification, multi-cycle operation latency $> 1$, $\Delta_e > II$, and `BSFA`/`BZFA` predicate-flag hardware encoding remain outside the verified steady-state scope.

## 3. Core Algorithms & Invariants

1. **Strict Input Validation (`normalize_mapping`, `validate_edges`):** Rejects non-positive `II`, negative `R`, boolean ints, missing/extra nodes, unknown PEs, C2 resource collisions, negative distances, out-of-range delays $\Delta_e \notin [1, II]$ on **all** edges, topology violations, and cross-PE $\zeta_2$ preservation violations with `ValueError`.
2. **Exact OR Preservation (`need_register`):** Uses $Q(c_s, \Delta) = \{(c_s + k) \bmod II : 1 \le k < \Delta\}$; safely handles $c_s = c_d$ (self-loops and $\Delta = II$).
3. **Per-Producer Live-Range Merging (`build_live_ranges`):** Merges all same-PE IR consumers of producer $u$ on PE $p_u$ into $[c_u, c_u + \max \Delta_i)$.
4. **Translation-Invariant Periodic Overlap (`is_overlap`):** Normalizes starts modulo $II$ before applying shifts $(-II, 0, +II)$ with half-open (RBW) or closed (WBR) intervals.
5. **Exact DSATUR + Canonical Symmetry-Breaking Coloring (`color_interference_graph`):** Explores up to `min(R, max_color_used + 2)` colors per vertex with postcondition `verify_coloring` and non-falsifying `TIMEOUT` status.
6. **Purity:** Does not mutate input `mapping`, `edges`, or `connections`, and maintains no shared global/class state.

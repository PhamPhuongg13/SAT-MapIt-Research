# RA-08 — Dynamic Execution Verification

## 1. Independent Token-Provenance Simulator Design

`tests/register_allocation/simulator.py` implements an independent cycle-by-cycle simulator without importing or sharing any live-range, overlap, interference-graph, or coloring code.

- **Data representation:** Each dynamic firing $(u, k)$ ($u \in N$, iteration $k \ge 0$) at absolute cycle $T(u, k) = \tilde{t}_u + k \cdot II$ produces a unique provenance token `(u, k)`.
- **Architectural state:** For each PE $p$, maintains `or_state[p]` (`ROUT`) and `ir_state[p][0..R-1]` (`IR`), initialized to `("UNINIT",)`.
- **Hardware modes:** Parameterized by `HardwareModel(rw_order, output_write_mode, nop_preserves_or, allow_cross_pe_ir)`:
  - `read_before_write`: at cycle $T$, all active PEs read operands before committing writes.
  - `write_before_read`: writes commit before reads.
  - `always_write_or` vs `single_destination`: either every op updates `ROUT` and optionally `IR[outreg]`, or updates only `ROUT` (`outreg == -1`) or `IR[outreg]` (`outreg >= 0`).
- **Detected faults:** `TOKEN_MISMATCH` (stale/overwritten data), `UNINITIALIZED_READ`, `REGISTER_OUT_OF_RANGE`, `RESOURCE_COLLISION`, `INVALID_ROUTING`, `CROSS_PE_IR_FORBIDDEN`, `NON_CAUSAL_DELAY`.

---

## 2. Periodicity & Steady-State vs Prologue Scope

**Proposition (Steady-State Periodicity):** Once $T \ge T_{\text{steady}} = \max_w \tilde{t}_w + (\max \delta + 1) \cdot II$, every node $u \in N$ has executed at least $\max \delta + 1$ times, and every dependency $(u, v, \delta)$ with $v$ firing at $T$ refers to $u$ at $k_{\text{cons}} - \delta \ge 0$ whose firing occurred at $T - \Delta_e \ge \max_w \tilde{t}_w$. Because the schedule and register file assignments are strictly $II$-periodic and $\Delta_e \le II$, the token provenance relation $(\text{actual} == \text{expected})$ is invariant modulo $II$ for all $T \ge T_{\text{steady}}$. Simulating `extra_steady_periods = 4` beyond $T_{\text{steady}}$ covers multiple full kernel periods.

- **Scope separation:** Reads where $k_{\text{cons}} - \delta < 0$ are logged separately as `PROLOGUE_LIVE_IN` events (`test_dynamic_execution.py`). Prologue/epilogue/live-in loading is out of steady-state RA scope.

---

## 3. Simulation Results Across Campaigns

| Implementation / Model | Simulated Cases | Steady-State Failures | Notes |
|---|---|---|---|
| `register_allocator_verified.py` (`M_abstract`) | Domain 1 (all SAT), Domain 2 (all SAT), Fuzz (4,083 SAT), Running Example, Stage 2→3 | **0** | Every SAT witness preserved exact producer tokens. |
| `register_allocator_verified.py` (`M_isa`) | Domain 2 (`single_destination`) | **0** | All SAT witnesses valid on single-destination ISA. |
| `register_allocator_original.py` (`M_abstract`) | Domain 1 (`5` FP), Fuzz (`3` FP), `RA-CE-001`, `RA-CE-002` | **8+ confirmed** | `TOKEN_MISMATCH` from dropped vertices (`tmp_max`) and `setOutputRegisters()` overwrite. |
| `register_allocator.py` (`M_isa`) | Domain 2 (`single_destination`) | **1,026** | Cross-PE OR + same-PE IR fails when `outreg >= 0` skips `ROUT` write (`RA-CE-006`). |

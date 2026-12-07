# RA-11 — Property-Based and Metamorphic Verification

All 12 metamorphic and algebraic properties were tested in `tests/register_allocation/test_properties.py` over 60 seeded valid multi-PE/single-PE mappings (`seed=20260311`, $II \in [1, 5]$, $R \in [0, 4]$):

| # | Property | Scope & Status | Findings |
|---|---|---|---|
| 1 | Register capacity monotonicity | `CONFIRMED` (`M_abstract` & `M_isa`) | Monotone across $R = 0..4$ in Verified & Learning. **Violated by Official (`RA-CE-002`)** where $R=2$ crashes (`EXIT_0`) and $R=3$ returns corrupt witness. |
| 2 | Node renaming invariance | `CONFIRMED` | Feasibility invariant under string/int renaming in Verified. |
| 3 | Edge ordering invariance | `CONFIRMED` in Verified/Learning; **VIOLATED in Official (`RA-CE-004`)** | Official `generateOverlaps` is edge-order dependent. |
| 4 | Mapping insertion order invariance | `CONFIRMED` in Verified | Dict reversal leaves feasibility unchanged. |
| 5 | Time-shift invariance | `CONFIRMED` | Consistent modulo + reverse-iteration shift preserves feasibility. |
| 6 | Register permutation invariance | `CONFIRMED` | Permuted register IDs pass dynamic simulator. |
| 7 | Duplicate edge invariance | `CONFIRMED` in Verified/Learning; **VIOLATED in Official** | Duplicate edges in Official create duplicate interfering intervals! |
| 8 | PE independence | `CONFIRMED` in Verified/Learning | Disjoint PEs produce identical per-PE interference graphs. |
| 9 | Removal monotonicity | `CONFIRMED` in `M_abstract` | Dropping an edge never increases register demand in `M_abstract`. *(Note: under non-clobbering `M_isa_nonclobber`, dropping an edge could require care if cross-PE vs same-PE constraints change, though in `M_abstract` it holds unconditionally.)* |
| 10 | Repeatability | `CONFIRMED` in Verified/Learning; **VIOLATED in Official (`RA-CE-007`)** | Official leaks `interference_graphs` across instances via class attribute. |
| 11 | Oracle agreement | `CONFIRMED` | Z3, Brute-Force, and Verified agree 100% on overlap domain. |
| 12 | Witness validity | `CONFIRMED` | Every Verified `SAT` witness passes `simulate_allocation`. |

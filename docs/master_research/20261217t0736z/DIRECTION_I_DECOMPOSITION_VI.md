# WP19 Direction I: structural and temporal decomposition

## Implemented

`src/cgra_direction_i_decomp.py` identifies an exact single directed cycle and sums its dependency delays. Since every edge delay is in `[1, II]`, a cycle of length `L` and total distance `D > 0` must satisfy `L <= D * II`; therefore `ceil(L / D)` is a certified lower bound. The search begins at that bound. At each candidate II, the existing phase-lifted search may construct a placement. A constructive failure or budget exhaustion is followed by exact O6 at the same II. The wrapper never converts constructive exhaustion into infeasibility. Successful constructive placements pass `validate_mapping` and, when A1 is active, `register_allocation` inside the existing B3-P search.

Weakly connected components, including isolated vertices, are reported in the runtime trace. Placement remains joint across components because PE-cycle capacity is shared; no independence assumption or component-wise packing is made. This is a safe component-aware analysis, not a new exact component-packing algorithm.

## Verification

- `python3 -m pytest -q tests/minimum_ii/test_mr_wp19_direction_i.py`: 3 passed, including 22 small A0/A1 differential cases with cycles, disconnected graphs, self-edges and the bounded oracle.
- `sparse_recurrence-24`, A1/R=4, max II 26: `dir_i` returned II 24 and the independent Stage6 validator accepted the witness (`VALID_M_ABSTRACT_RA_WITNESS`).
- Runner registration: `dir_i` is available through `src.cgra_a1_official_runner`.

## Matched O6 comparison

The machine-readable trial data is in `results_wp19_dir_i.json`. Runs used the same input, A1/R=4, max II 26, 5-second RA timeout, and 25-second runner wall cap.

| Case | Direction I | O6 | Validation |
|---|---:|---:|---|
| sparse_recurrence-24 | II 24, 0.49 s | II 24, 0.29 s | both passed |
| scale_24 | II 9, 7.07 s | II 9, 5.44 s | both passed |
| near_star-24 | outer timeout | outer timeout | no worker record |
| long_preservation-24 | II 8, 6.34 s | II 8, 3.96 s | both passed |
| sha11 | II 8, 2.21 s | II 8, 1.63 s | both passed |
| high_fanout-24 (supplemental) | outer timeout | outer timeout | no worker record |

Times include runner startup and independent validation. Direction I currently adds the constructive probe and does not improve these non-cycle baselines over O6.

## Scope limits

Six author-kernel comparisons were not possible: this checkout contains a reproducible graph input for `sha11`, but not the other six author-kernel graph inputs (BitCount, GSM, ReverseBits, SHA1 transform, StringSearch, and sqrt). The paths and status are recorded in the JSON result. `near_star-24` also failed to finish within the requested worker cap for either solver.

The recurrence-cycle result is a general lower-bound theorem plus bounded constructive search and exact O6 fallback. It is not a closed-form placement theorem for arbitrary CGRA topology; the placement remains subject to exact routing, occupancy, and register-allocation verification.

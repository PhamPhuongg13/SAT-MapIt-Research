# Direction G — Selective Symmetry-Aware Exact Mapper

## Algorithm

`solve_direction_g_min_ii` dispatches using only the normalized DFG and PE topology:

1. `tight_offset_time_domains` and O6 remain the exact per-II feasibility backend and carry the certified temporal lower bound. The fanout capacity bound is added only after the graph is verified to be a complete zero-distance pure star.
2. Full mode tries Direction B's validated pure-star construction first. Any unresolved construction falls through to exact O6+SB-Twin.
3. B2 is gated by structural fanout pressure: `max_out_degree > max_pe_degree` and either density at most 0.05 or a high hub pressure (at least twice the PE degree, with density at most 0.25). This avoids B2 on dense graphs and on moderate fanout cases where its propagation cost dominates.
4. O6 Threshold Preservation is retained. SB-Twin is used whenever structural twin groups exist. SB-Stab defaults on only when the largest twin group has at most three nodes or no twin groups exist; callers can explicitly toggle it for ablation.
5. Every II has one exact O6 backend. A failed/unresolved pure-star fast path is recorded before fallback; no timeout or UNKNOWN is treated as infeasibility.

All gates use degree sequences, edge density, verified star structure, and twin-group sizes. Node names, workload labels, fixed II values, and known witnesses do not affect routing.

## Correctness checks

- `tests/minimum_ii/test_mr_wp17_direction_g.py`: 25 generated graph cases compared with `cgra_bounded_oracle.py` in A0 and A1 (50 comparisons); passed.
- Pure-star direct construction and forced unresolved-fast-path exact fallback; passed.
- Node relabeling invariance for the structural dispatch features; passed.
- SB-Stab enabled/disabled produced identical minimum II on four workloads.
- Independent Stage6 validator accepted `near_star-24`, `high_fanout-24`, `long_preservation-24`, and `sha11`; passed.

## Matched local A1 results

The harness used the same input, model (A1), register count (4), max II (12), and per-run wall cap (12 seconds) for O6 and the three registered Direction G variants. Each successful result was independently validated. Raw per-run details and runtime feature traces are in [results_wp17_dir_g.json](results_wp17_dir_g.json).

| Workload | O6 | `dir_g_bbound_sbtwin` | `dir_g_selb_sbtwin` | `dir_g` |
|---|---:|---:|---:|---:|
| near_star-24 | timeout at 12 s | II 5, 0.557 s | II 5, 2.780 s | II 5, 2.719 s |
| high_fanout-24 | timeout at 12 s | II 6, 0.667 s | II 6, 4.745 s | II 6, 0.232 s |
| long_preservation-24 | II 8, 4.106 s | II 8, 3.036 s | II 8, 3.044 s | II 8, 3.074 s |
| scale_24 | II 9, 5.459 s | II 9, 5.702 s | II 9, 5.684 s | II 9, 5.668 s |
| sha11 | II 8, 1.706 s | II 8, 1.595 s | II 8, 1.635 s | II 8, 1.588 s |
| long_pres_16 | II 6, 0.448 s | II 6, 0.465 s | II 6, 0.459 s | II 6, 0.447 s |

The pure-star constructor is particularly effective on `high_fanout-24`. Selective B2 is exact but slower there than the construction, which supports keeping it behind a structural gate. On near-star, B2 is also slower than the bound+SB-Twin variant. Dense and moderate-pressure cases did not activate B2.

### SB-Stab ablation

| Workload | Twin group sizes | Stab off | Stab on | Observation |
|---|---|---:|---:|---|
| near_star-24 | [17] | 0.043 s | 0.048 s | 12% slower; excluded by the group-size gate |
| long_preservation-24 | [6, 12, 6] | 0.584 s | 0.602 s | 3% slower; excluded by the group-size gate |
| scale_24 | [] | 1.240 s | 1.157 s | No twins; small timing difference |
| sha11 | [2, 2] | 0.200 s | 0.192 s | Small groups; slight improvement |

These are single local timing observations, not a statistical speed claim. The results support the current conservative SB-Stab gate.

## Scope limitation

The six author-kernel inputs named by the Stage6 cohort contract (`bit-count1`, `reverse-bits1`, `gsm1`, `stringsearch1`, `sha-transform1`, `sha11`) are not present as native graph input files in this checkout. The requested six workload ablation is therefore recorded as unavailable in the result JSON; no substitute graphs were fabricated. The six explicit benchmark workloads above were completed.

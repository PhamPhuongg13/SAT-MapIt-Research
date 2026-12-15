# WP15 + WP16: Budgeted Temporal Portfolio

Pinned base: `165e9ebfb4fa68ddd67f140829e30af724b9dfe1`. Benchmark data and runner: [wp15_16_portfolio_bench.json](../tables/wp15_16_portfolio_bench.json) and [run_wp15_16_portfolio_bench.py](../tables/run_wp15_16_portfolio_bench.py).

## Method

The portfolio gives exact temporal decomposition up to four temporal assignments per II. If that phase is inconclusive, it restarts from the caller's original `min_ii` using complete O6-Prog (`conflict_budget`, O5) by default. O6 eager is also selectable. Restarting from the lower bound preserves minimum-II optimality; only a proven exact result bypasses fallback. The temporal solver returns `UNKNOWN` on budget expiry and never treats expiry as UNSAT.

Tier-0 tests force expiry before the first subproblem for both fallback engines, compare the returned minimum II with O6, validate mappings, and check the A1/R4 register allocation witness. A separate check expires the temporal solver after one assignment and confirms the result is inconclusive.

## A1/R4 benchmarks

Seconds; each successful result has the expected validator and register-allocation witness. O19 is the unbudgeted exact temporal solver. O6-Prog rows use `conflict_budget` unless noted.

| Case | Min II | O0 | O6 | O19 | O6-Prog g3 | O6-Prog cd195 | Portfolio |
|---|---:|---:|---:|---:|---:|---:|---:|
| sha11 | 8 | 0.454 | 0.254 | 0.023 | 0.191 | 0.193 | 0.023 |
| long_pres_16 | 6 | 0.052 | 0.023 | 0.006 | 0.017 | 0.019 | 0.006 |
| high_fanout (12 nodes) | 3 | 0.048 | 0.005 | 20.976 | 0.006 | 0.005 | 0.044 |
| scale_24 | 9 | 13.270 | 1.241 | timeout (60 s) | 1.173 | 2.195 | 1.583 |

All completed variants agree on minimum II for these four cases. The portfolio matches exact temporal speed on sha11 and `long_pres_16`; on `scale_24`, its bounded exact phase yields to O6-Prog and completes near the O6 baseline. CaDiCaL195 was faster on the two small structural challenges below, while Glucose3 was faster on scale_24; no single backend won every case. The producer policy variant is included in raw results.

## Deterministic challenge set

The six challenge definitions are from `challenge_set()` and use A1/R4 with `max_ii=16`. Feasible cases `hall_bottleneck` and `directed_sparse` found matching minimum II (1) with valid witnesses across all seven variants. `large_encoding` and `ra_stress` returned `SEARCH_LIMIT_REACHED` for all variants, meaning no feasible result was found in the configured range. The 40-node `high_fanout` challenge hit its per-variant wall cap (12 s for the resumed runs; the first three rows were collected under the initial 60 s cap). `hard_unsat` is outside the accepted input contract because its zero-distance self-loop violates the required DAG; the runner records it as invalid input rather than solver UNSAT.

The full row-level statuses, timings, policy traces, and errors are in the JSON table. These are single-run measurements, not a statistical comparison.

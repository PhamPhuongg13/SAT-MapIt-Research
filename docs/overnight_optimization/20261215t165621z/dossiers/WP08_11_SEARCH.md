# WP08 + WP10 + WP11 · Exact temporal decomposition

## Implementation

`solve_exact_temporal_min_ii` searches each II independently. The temporal master chooses one unfolded time per node and enforces dataflow delay windows. For each proposed vector, a fresh O6 placement solver checks every spatial placement at those times, including every original topology, timing, and preservation edge. When that spatial subproblem is UNSAT, the master receives a clause negating the complete chosen time vector. The clause is valid because every spatial realization at that vector was checked.

The temporal master removes only difference bounds proven redundant by a weighted shortest path in the remaining bound graph. Duplicate temporal clauses are emitted once. Original dataflow edges remain in the spatial O6 encoding. `ArchitectureContext` stores normalized graph and architecture inputs plus the SCC recurrence bound and certificate once for the full minimum-II run; SAT clauses and placement state are rebuilt at every II, so no II-dependent clause is reused and no monotonicity assumption is made.

The tier-0 tests compare the complete minimum-II status with O6 on small graphs, validate returned mappings, exhaustively compare original and reduced temporal inequalities on a bounded time domain, and check that a no-good blocks only its selected time vector.

## Benchmark

The runner uses the native sha11 input files with the recorded SHA-256 hashes, synthetic `long_pres_16` and `scale_24` definitions from the O4–O6 campaign, a 4×4 torus, A1/R4, Glucose3, and one fresh 60-second worker per row. Measurements are local single runs.

| Case | Search | Status | Minimum II | Seconds |
| --- | --- | --- | ---: | ---: |
| sha11 | O6 | PROVEN_FEASIBLE | 8 | 0.260 |
| sha11 | WP08+WP10+WP11 | PROVEN_FEASIBLE | 8 | 0.023 |
| long_pres_16 | O6 | PROVEN_FEASIBLE | 6 | 0.024 |
| long_pres_16 | WP08+WP10+WP11 | PROVEN_FEASIBLE | 6 | 0.006 |
| scale_24 | O6 | PROVEN_FEASIBLE | 9 | 1.221 |
| scale_24 | WP08+WP10+WP11 | WALL_TIMEOUT | — | 60.000 |

The temporal decomposition matches O6 on sha11 and long_pres_16. It does not finish scale_24 within the cap: temporal assignment enumeration can require many spatial subproblems. Treat the fast small-case results as workload-specific; this implementation is not a general runtime improvement over integrated O6.

Raw rows and input hashes are in [wp08_11_search_bench.json](../tables/wp08_11_search_bench.json). Reproduce with `python docs/overnight_optimization/20261215t165621z/tables/run_wp08_11_bench.py <sha11-role-directory>`.

# WP02 + WP03 · O6 shared source guards and shared occupancy/C2

## Encodings

`O6-B` groups source placements that share the same PE/cycle preservation slot,
sparse destination-threshold query, and consumer relation. A fresh predicate is
constrained in both directions to the OR of those source literals; the single
canonical preservation guard then uses that predicate. C1 and O6's sparse
threshold channels retain their existing meanings. Duplicate edge triples and
duplicate generated clauses are removed.

`O6-C` uses a single occupancy predicate for each preservation-relevant slot,
adds every writer-to-occupancy implication, and uses an independent sequential
AMO over the slot's writer literals for C2. The sequential AMO prefix is never
treated as exact occupancy. C2 skips only slots whose full writer cardinality
is already encoded. `O6-BC` combines these changes. All three variants preserve
the primary-placement projection.

## Tier-0 evidence

The requested suite passed 35 tests. It enumerates the O0 and O6 primary-X
projections against all three variants at II 1–4. Cases include sparse and
negative unfolded times, wraparound, self and parallel edges with differing
distances, empty domains, periodic collisions, multi-writer slots, and
auxiliary-ID uniqueness/contiguity.

## Benchmark

Each case used A1/R4, a 4×4 torus and Glucose3. The SHA2 fixture hashes are
recorded in the [machine-readable results](../tables/wp02_03_o6plus_bench.json).
All 15 runs completed and agreed on minimum II (sha11 8, long_pres_16 6,
scale_24 9). Times are seconds; each row is one run.

| Workload | Variant | II | Clauses | Literals | Encode | Solve | Total |
|---|---:|---:|---:|---:|---:|---:|---:|
| sha11 | O0 | 8 | 719,247 | 2,346,896 | 0.492 | 0.008 | 0.605 |
| sha11 | O6 | 8 | 120,165 | 347,342 | 0.101 | 0.081 | 0.285 |
| sha11 | O6-B | 8 | 137,037 | 345,503 | 0.176 | 0.702 | 0.982 |
| sha11 | O6-C | 8 | 120,165 | 347,342 | 0.206 | 1.446 | 1.755 |
| sha11 | O6-BC | 8 | 137,037 | 345,503 | 0.175 | 0.461 | 0.743 |
| long_pres_16 | O0 | 6 | 72,988 | 238,559 | 0.053 | 0.002 | 0.084 |
| long_pres_16 | O6 | 6 | 21,308 | 56,721 | 0.017 | 0.000 | 0.046 |
| long_pres_16 | O6-B | 6 | 24,444 | 59,239 | 0.029 | 0.001 | 0.058 |
| long_pres_16 | O6-C | 6 | 21,308 | 56,721 | 0.031 | 0.005 | 0.064 |
| long_pres_16 | O6-BC | 6 | 24,444 | 59,239 | 0.028 | 0.008 | 0.065 |
| scale_24 | O0 | 9 | 4,782,986 | 15,775,917 | 3.369 | 9.254 | 12.804 |
| scale_24 | O6 | 9 | 641,232 | 1,959,300 | 0.579 | 0.526 | 1.280 |
| scale_24 | O6-B | 9 | 755,382 | 1,944,389 | 1.140 | 1.482 | 2.804 |
| scale_24 | O6-C | 9 | 641,232 | 1,959,300 | 1.439 | 2.284 | 3.916 |
| scale_24 | O6-BC | 9 | 755,382 | 1,944,389 | 1.222 | 0.778 | 2.199 |

All O6+ variants reduce literals versus O0 in this cohort, while each increases
wall time over O6. O6 remains the measured default; these variants are useful
as opt-in experiments for workloads where literal count or a different solver
profile matters.

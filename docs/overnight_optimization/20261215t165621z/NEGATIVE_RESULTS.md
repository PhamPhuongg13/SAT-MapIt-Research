# Negative results and dominated candidates

| Candidate | Verdict | Evidence |
|---|---|---|
| O1 | NEGATIVE_RESULT | Higher preprocessing time and phase-local Python peak across all three workloads. scale_24 took 25.499 s versus 16.070 s for O0. [Propagation benchmark](tables/o12_prop_bench.json) |
| O2 | NEGATIVE_RESULT | Shared compatibility index increased preprocessing time and phase-local Python peak across all three workloads. scale_24 took 19.788 s versus 16.070 s. [Propagation benchmark](tables/o12_prop_bench.json) |
| O3 | NEGATIVE_RESULT | All variants increased clauses, auxiliary variables, and Python peak on both workloads. O3-A improved one traced sha11 time. [Range-support benchmark](tables/o3_range_bench.json) |
| O4 | DOMINATED | Fewer literals than O0 on completed cases, with larger clause counts and higher wall time. O6 used fewer clauses and literals and finished scale_24 within the cap. [Compact benchmark](tables/o456_compact_bench.json) |
| O5 | DOMINATED | Timing thresholds alone retained pairwise preservation and had the same adverse trade-off in this cohort. The threshold construction contributes to O6. [Compact benchmark](tables/o456_compact_bench.json) |

O12 and O13 are `DEFERRED_BY_BUDGET`. The file `o12_prop_bench.json` reports O1 and O2.

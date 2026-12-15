# WP04/WP22 Selective O6 and Configuration Racing

## Scope and method

Implemented O6-E/F/G/H as selective wrappers around the existing exact C3 topology/time encoding. The selection rules choose among exact preservation forms; they do not change the represented placement solutions. O6-H correctness is **proved by the exact clause forms and Tier-0 projection checks**. Its performance benefit is a **conjecture** because the per-edge cost estimate is a small structural proxy, not a runtime model.

The race used the pinned source checkout `bda5c61fb197e1333548b7bf5032cba473dc53a9`, A1/R4 on the ordinary fixtures, Glucose3, and a 15-second per-configuration cap. Each job ran in a fresh process. Feasible mappings were validated and included a proven-feasible register allocation. The high-fanout fixture follows the existing 10-node overnight confirmation graph. The challenge subset contains the manifest's `hard_unsat` case.

## Selective variants

| Variant | Selection rule | Correctness status |
| --- | --- | --- |
| O6-E | Use modulo phase clauses for source nodes with at least four distinct iteration offsets; use exact O6 preservation otherwise. | Proved by Tier-0 projection tests. |
| O6-F | Use exact shared no-write prefix predicates when a compatible preservation span is at least `max(3, II//2)`; use O6 preservation for shorter spans. | Proved by Tier-0 projection tests. |
| O6-G | Use producer `Required` aggregation when the source has at least three distinct outgoing edges; use O6 preservation otherwise. | Proved by Tier-0 projection tests. |
| O6-H | Per edge, compare the estimated number of phase interval clauses with the `II-1` threshold-slot estimate, selecting exact phase-pair/earliest-overwrite clauses or exact O6 preservation. | Correctness proved; speed benefit conjectured. |

## Results

All completed ordinary-fixture rows proved the same minimum II and passed mapping plus RA validation. Times are single-run wall seconds and should be read as a cohort snapshot.

| Case | O0 | O6 | O6-E | O6-F | O6-G | O6-H | Prog conflict_budget | Prog edge | O9 threshold | Proven II |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| long_pres_16 | 0.051 | 0.024 | 0.062 | 0.067 | 0.059 | 0.063 | 0.017 | 0.018 | 0.017 | 6 |
| high_fanout | 0.004 | 0.004 | 0.004 | 0.006 | 0.006 | 0.004 | 0.005 | 0.005 | 0.005 | 3 |
| scale_24 | 12.624 | 1.196 | 5.326 | 4.383 | timeout | 4.122 | 1.435 | 2.232 | 7.666 | 9 |

O6-B and O6-C also completed all three ordinary fixtures at the same II and passed validation. O6-B took 0.035/0.006/2.846 seconds and O6-C took 0.042/0.006/3.657 seconds on long_pres_16/high_fanout/scale_24. O6-G reached the 15-second cap on scale_24. No selective variant beat O6 consistently; O6-H was faster than O6-E/F on scale_24 in this single run but remained slower than O6. The complete per-row data is in `../tables/O6_VARIANT_COMPARISON.csv` and `../tables/CONFIGURATION_RACING.csv`.

## Unavailable or rejected rows

The `sha11_nodes` and companion benchmark files were not present in the supplied workspace or Desktop checkout. All 11 sha11 configurations are therefore marked `INPUT_UNAVAILABLE`; no substitute graph was used. The challenge manifest's `hard_unsat` sample contains a zero-distance self-loop, which the current solver input contract rejects before SAT because zero-distance dependencies must form a DAG. Those 11 rows are marked `INPUT_REJECTED`, so they are not UNSAT performance results.

## Verification

`/Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python -m pytest -q -p no:cacheprovider tests/minimum_ii/test_marathon_o6_selective.py` passed: **24 passed**. It covers exact primary-X projection, wraparound, II=1, sparse/multiple-offset placements, and minimum-II agreement with O6.

The race runner is `../tables/run_wp04_22_racing.py`. Benchmark output is capped at 15 seconds per row to keep this exploratory cohort bounded.

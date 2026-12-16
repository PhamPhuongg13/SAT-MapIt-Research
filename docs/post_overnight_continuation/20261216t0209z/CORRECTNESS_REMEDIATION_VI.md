# Correctness remediation and regression audit — CONT-WP06+07

Pinned source baseline: `3ed725e50ee6004586b3d5a70539e6e01a411377` on
`cont/wp06-07`. Source implementation files were not changed for this work
package. The new WP06 regression and this report are added on top of that
baseline.

## Findings carried into this audit

- **HIGH-01 — fixed:** iterative SCC/recurrence traversal avoids Python
  recursion failure on a 1,005-node DAG. Existing regression checks the full
  minimum-II path and cycle handling. Dense SCCs can still make simple-cycle
  enumeration expensive.
- **HIGH-02 — fixed:** offset time domains avoid materializing `range(H)` for
  huge recurrence distances. The existing regression covers `2^63` and `2^72`
  distances and checks that temporal constraints and witnesses remain valid.
- **CONT-WP03 — fixed:** UNKNOWN is kept distinct from UNSAT in certificate,
  temporal and spatial search. Unresolved searches do not advance II or claim a
  minimum. `test_cont_wp03_min_ii_audit.py` passed in the regression run.
- **CONT-WP04/05 — fixed and exercised:** the independent bounded oracle
  covers A0/A1, positive-distance self recurrence, fanout and register counts
  0/1/2/4. The existing oracle regressions passed. Zero-distance edge behavior
  is excluded from WP06 because the current bounded oracle restricts node times
  to one II-sized window, unlike the solvers' absolute-time witnesses.
- **CONT-WP06 — passed for available implementations:** 28 deterministic DFGs
  × 5 configurations = **140 instances**, with fixed seed `20261216`. Each
  compares O0 eager, O6, O9, O6-Prog and the implemented exact-temporal to
  O6-Prog portfolio against `src.cgra_bounded_oracle`; placement witnesses are
  checked with `validate_mapping`, including uniform time shifts and a PE-swap
  topology automorphism. A1 allocation status and feasibility evidence are
  recorded. **Zero mismatches.** O19 itself is unavailable at the pinned SHA
  (no implementation path exists in this tree), so it is explicitly marked
  unavailable rather than represented by another solver. See
  `DIFFERENTIAL_ORACLE_RESULTS.json`.

## WP07 full regression

Command, using the requested interpreter:

```sh
/Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python -m pytest -q --ignore=tests/minimum_ii/test_marathon_wp24_scaling.py
```

Result: **1,167 passed, 84 failed, 7 skipped, 0 xfailed, 98 subtests passed**
in 70.21 seconds. WP24 scaling was excluded as the explicitly identified
multi-minute suite. The 84 failures group as follows:

| Area | Failures | Observed scope |
| --- | ---: | --- |
| `docs/cgra_environment_setup/tests/test_runner.py` | 9 | Process timeout/signal behavior, missing `/proc/self/cgroup` on this host, and tests expecting `/Users/vuphuongpham/CGRA-Research` environment assets. |
| `docs/overnight/g3/` | 2 | Archived witness and legacy artifact/scope checks. |
| `tests/minimum_ii/test_overnight_o12.py` | 4 | Clause-order comparisons. |
| `tests/minimum_ii/test_overnight_o7_o11.py` | 30 | Sparse projection, occupancy, periodic capacity, and A1 cases. |
| `tests/minimum_ii/test_overnight_o8.py` | 31 | Slot support, mappings, bottlenecks, and minimum-II cases. |
| `tests/minimum_ii/test_stage6_a_wave34.py` | 1 | Honest backend reporting. |
| `tests/register_allocation/test_counterexamples.py` | 7 | Register-allocation counterexamples. |

The environment failures are consistent with running the requested Desktop
virtualenv in this macOS workspace while several tests assume the Linux
`/proc` interface and a separate `CGRA-Research` checkout. Other failures are
reported without assigning a cause; they need triage against the intended
environment before being called source regressions. The new WP06 test passed
in both the focused run and the full regression.

The run did not edit `docs/overnight_optimization/20261215t165621z/`.

# NIGHT-WP01 independent review remediation

## Scope and outcome

Remediated HIGH-01 through HIGH-06 from the BT-WP06 independent review on base
`a95cb8237710920564c1be8def0c37279bbdd298`. Changes are limited to the six
listed source files, the new regression suite, and this report.

## Findings addressed

- **HIGH-01, runner claims:** The worker now reports `verified_feasible_ii` only
  when the independent validator accepts the witness. It reports
  `independently_certified_minimum_ii` only when a validated witness also has
  an explicit `certified_lb` at least as large as its II. The outer runner now
  forwards `--wall-timeout` to the worker.
- **HIGH-02, A2 timeout semantics:** A2 reserves 20% of its wall budget for
  exact O6 fallback and applies the decomposition deadline to SAT, RA, and core
  work. O6 receives the configured RA timeout. If fallback exhausts one II but
  cannot start the next, A2 returns `UNKNOWN` with that next `unresolved_ii`.
- **HIGH-03, factorial attribution:** B is split into its certified fanout
  bound and direct star constructor. Factorial trials apply those before the
  selected exact fallback, and record `actual_execution_trace`. The B+B2 mode
  follows the same order. `o6_bound_only` applies B's bound then unpruned O6;
  it does not run B2 or the star constructor.
- **HIGH-04, B2 sentinel:** The no-overwrite sentinel has no same-PE consumer
  slots. Candidate placements also exclude the producer's own modulo slot.
  The F=5, D=2, II=2 case now prunes the impossible star.
- **HIGH-05, isolated PE:** C2 stores the first root/phase candidate as a
  witness even when its matching capacity is zero, avoiding a `None` unpack.
- **HIGH-06, benchmark reproducibility:** Per-trial inputs, witnesses,
  `trial_record.json`, and runner outputs remain in `bt_wp06_trials/`. The
  default benchmark root is repository-relative. `--timeout`, `--repetitions`,
  `--variant`/`--variants`, and seeded randomized order apply in standard and
  generalized runs.

## Verification

Command:

```text
/Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python -m pytest \
  tests/minimum_ii/test_night_wp01_remediation.py \
  tests/minimum_ii/test_bt6_*.py -q
```

Result: **132 passed**. The new suite contains the audit counterexamples,
first/middle/last unresolved-II checks, the fallback-tail deadline case,
positive B2 pruning, the factorial trace and bound-only controls, a persistent
benchmark smoke run with four matched trials, and a deterministic 100-graph
oracle comparison. No invalid witness was produced by the existing BT6 tests.

## Limits

The minimum-II certificate field is conservative: solvers that do not provide
an explicit certified lower bound retain a validated feasible II but do not
claim that it is independently certified as minimum. Benchmark input datasets
still need to be present under `benchmarks/` or supplied with
`--benchmark-root`.

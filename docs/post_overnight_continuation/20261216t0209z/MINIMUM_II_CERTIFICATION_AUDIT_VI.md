# Minimum-II Certification Audit — CONT-WP03

Pinned baseline: `26c37659e786593f01fe92df20bf7fcd0fade868` on `cont/wp03`.

## Scope and conclusion

Reviewed the minimum-II and fixed-II search paths in `cgra_min_ii_verified.py`,
`cgra_v3_research.py`, `cgra_compact_o456.py`, `cgra_o6_progressive.py`,
`cgra_progressive_cegar_o9.py`, `cgra_exact_search_marathon.py`,
`cgra_portfolio_marathon.py`, and `cgra_order_ra_cert_o17_o24_o27.py`.

Two soundness defects were found and fixed. A SAT solver result of `None` was
being treated as UNSAT in the UNSAT certificate helper. Also, temporal master
and spatial subproblem enumeration treated any falsey solver result as
exhaustion, allowing UNKNOWN to block a temporal assignment or move to a larger
II. Both now explicitly distinguish `False` (proven UNSAT) from `None`
(unresolved); UNKNOWN returns no minimum-II claim.

## Path audit

- **Lower bounds:** the verified path uses integer ResMII and recurrence
  bounds. The marathon exact path uses ResMII plus SCC recurrence bounds. V3
  and O6-Prog take the maximum of their MII and certified lower bound. Domain
  construction failures and Hall failures are used as skips only when they are
  certified infeasibility conditions.
- **II order and early stopping:** searches enumerate increasing II values.
  The verified and V3 paths continue only on explicit proven-infeasible fixed
  II results. O6-Prog returns its first halt/unresolved result immediately.
  The temporal path now does the same for solver UNKNOWN in both its master and
  spatial checks.
- **UNSAT certificates:** verified RUP proofs are independently checked.
  Solver-replay certificates bind formula and assumptions by digest and replay
  the requested solver. Solver UNKNOWN now yields no certificate.
- **Budgets, timeout, fallback, and cancellation:** search limits and timeouts
  return without a minimum. Portfolio restarts the complete configured range
  after an unresolved temporal result. Only a fallback’s own proven feasible
  result returns a minimum. Backend errors caught by these paths return
  unresolved or unsupported; uncaught worker/solver exceptions propagate and
  do not produce a minimum-II result.
- **Fixed-II RA:** feasible results require `M_abstract` and an explicit
  `proven_feasible` flag. A mapping is blocked and enumeration continues only
  after explicit, flagged proven RA infeasibility; RA UNKNOWN, timeout,
  conservative rejection, and missing cut data stop the search.

## Adversarial coverage

`tests/minimum_ii/test_cont_wp03_min_ii_audit.py` checks lower bounds, no II
advance after UNKNOWN, solver UNKNOWN in certificate and temporal enumeration,
portfolio fallback after temporal uncertainty, and bounded search exhaustion.

## Verification

Run requested focused command:

```sh
/Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python -m pytest -q -p no:cacheprovider tests/minimum_ii/test_cont_wp03_min_ii_audit.py
```


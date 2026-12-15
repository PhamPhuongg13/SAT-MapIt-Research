# CODEX P0 Independent Re-audit

## What this change does

The audited worktree is `29cc41f688ffa97b8c17d52e15fbb62abe0ddb4a`, which includes the AW-H01/H02/M01/L01 fixes and the REV-01 fix. The pinned input SHA in the packet is `a2bdf30aafe14c2f522b1c9b6b69e47d59241429`; it differs from the checked-out HEAD, so this review evaluates the explicitly requested detached worktree at `29cc41f`.

The five named fixes are present, and the requested Stage 6 test suite passes. One remaining status bug means `solve_multicycle_ops` can report a proof of infeasibility when Z3 returns `unknown`, so the audited result is not approved.

## Finding

### Should fix

1. **L05 reports Z3 `unknown` as proven infeasible** (`src/cgra_a_wave4_stage6.py:1316-1323`)
   - **What this is:** `solve_multicycle_ops` uses Z3 to decide whether its bounded schedule constraints have a solution.
   - **Problem:** The code maps every result other than `sat` to `STATUS_PROVEN_INFEASIBLE`. Z3's `unknown` result does not prove infeasibility. I forced that result for the trivial feasible case of one node, no edges, one PE, and `II=1`; the function returned `PROVEN_INFEASIBLE`.
   - **Fix:** Branch on `z3.unsat` explicitly; return `STATUS_UNKNOWN` for any other non-`sat` result.
   - **If we skip it:** An inconclusive solver run can be recorded as a false infeasibility proof.

## Checks performed

- Requested command: `.venv/bin/python -m pytest tests/minimum_ii/test_stage6_a_wave12.py tests/minimum_ii/test_stage6_a_wave34.py -q` — **82 passed**. This includes the named regressions for A06/AW-H01, H03/H07/H08/M05 and budget-exhaustion handling/AW-H02, I02/I04/AW-M01, L05/AW-L01, and `test_REV01_unknown_ra_never_claimed_optimal_or_infeasible`.
- Re-ran the A06 H=5, II=3 separator reproducer directly: the reference solver and separator solver both returned feasible, and the separator mapping validated.
- Compared separator enabled/disabled on 12 seeded small graph variants; whenever the no-separator solver found a mapping, the separator solver also found a valid mapping.
- Forced Z3 `unknown` on the trivial L05 case; confirmed the false `PROVEN_INFEASIBLE` result described above.
- Inspected the fallback backend labels and REV-01 unresolved-status propagation in source; the labels are unconditional Z3 fallback names, and unresolved RA results propagate as `STATUS_UNKNOWN`.

## Scope limits

The suite exercises representative tests across the requested A IDs, but this pass did not run independent randomized oracle comparisons for every listed ID group (`G02–G14`, `I01–I10`, `L04–L07`, and `M02–M10`). The existing regressions cover the exact supplied reproducers for AW-H02, including the long-distance horizon case; no extra randomized routing or optimization campaign was completed. The checked-out revision also differs from the packet's pinned SHA as noted above.

Verdict: fix finding 1 before approval.

```json
{"task_id":"TASK-CODEX-01","pinned_sha":"a2bdf30aafe14c2f522b1c9b6b69e47d59241429","decision":"CHANGES_REQUIRED","score":88,"critical":0,"high":0,"medium":1,"low":0,"findings":[{"id":"CODEX-P0-01","severity":"medium","location":"src/cgra_a_wave4_stage6.py:1316-1323","summary":"solve_multicycle_ops maps Z3 unknown to PROVEN_INFEASIBLE instead of STATUS_UNKNOWN; forced unknown on a trivially feasible one-node case reproduces the false proof."}]}
```

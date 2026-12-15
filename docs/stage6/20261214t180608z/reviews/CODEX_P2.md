# P2 — Stage 6 V2 mathematical audit

## What this change does

This review checks the localized register-allocation cuts, factorized occupancy encoding, streaming CNF path, and lazy preservation CEGAR loop. The first three are sound under the stated input/model contracts; the CEGAR implementation has one interruption-status bug that can turn an unresolved SAT call into a false infeasibility result and invalidate a minimum-II completeness claim.

## Proof audit

### G05 — localized RA conflict cuts

`extract_ra_conflict_clause` returns no cut unless the allocator reports both `STATUS_PROVEN_INFEASIBLE` and `proven_infeasible is True`. Timeout, unknown, unsupported, conservative rejection, and feasible results therefore cannot be cut. A non-`M_abstract` result, missing failed PE, or unusable live-range data falls back to blocking the complete selected mapping.

For an `M_abstract` failure, the failed PE's live-range producers are exactly the vertices of the failed PE's interference graph. The cut also fixes each same-PE consumer edge that makes one of those producers require an IR, plus every selected writer in the intervening cycles that determines preservation and the live-range interval. Holding those selected placements preserves those intervals and their pairwise overlaps. Thus the failed PE retains the same non-R-colorable induced graph; adding or changing other operations cannot make that graph R-colorable. Blocking those literals is sound. If the localized set is empty or covers the full mapping, the implementation uses the full mapping block, which is sound by definition.

The test suite includes multi-component parity cases. Additional high-pressure checks exercised R=0, 1, and 2; the observed cut construction only ran after proven infeasibility. This is a proof from the allocator's `M_abstract` graph construction and the current cut contents, not a proof for other hardware models.

### D14 + D21 — factorized `occ[pe, cycle]`

For each slot referenced by a preservation clause, the encoding adds `[-writer, occ]` for every candidate writer and adds `[-src, -dst, -occ]` for each protected source/destination pair. If any writer is selected, the definitions force `occ=true`; the negative preservation clause then forbids selecting both endpoints. If no writer is selected, existentially setting `occ=false` satisfies every preservation clause for that slot. This is exactly the primary-variable condition of the direct writer clauses `[-src, -dst, -writer]` for every writer. Extra truth of `occ` when the slot is empty cannot remove a primary assignment because `occ` occurs nowhere else and can be set false.

With `II=1`, all valid dependency delays are exactly one and there are no strict intermediate cycles, so disabling preservation and occupancy clauses is exact. The equivalence also holds when a slot has multiple candidate writers, including wraparound slots; C2 additionally prevents two distinct operations from occupying the same slot in a selected mapping. Random primary-projection checks covered `II=1..4`, multiple writers, and wraparound.

### K01 — streaming CNF

The materialized builder and streaming solver use the same C1, C2, and factorized C3 clause generators in the same order. The only state passed between phases is the next auxiliary-variable ID, so streaming changes clause retention, not clause meaning. Both paths allocate occupancy variables only after the C1/C2 auxiliary ranges. Random fixed-II comparisons against the materialized `build_fixed_ii_problem` agreed across 24 instances, including `II=1`.

### D17 / I08 — lazy preservation CEGAR

The base formula enforces one placement per node, slot capacity, timing, and topology. Each added preservation cut is falsified by the current selected mapping and corresponds to an actual selected writer on a protected cycle. It cannot remove a preservation-valid mapping. Every iteration either returns a valid mapping, terminates on base-plus-cuts UNSAT, or adds at least one new violated cut; because each cut excludes the current primary assignment and the primary assignment space is finite, the loop terminates absent an interrupted or failed solver call. The returned SAT mapping is also checked with `validate_mapping`.

Randomized comparisons matched the exhaustive oracle on 24 tiny cases, and cut convergence held (`iterations == cuts_added + 1`). One interruption path breaks the status proof; see finding 1.

## Findings

### High

1. **An interrupted CEGAR solve can be reported as proven UNSAT** (`src/cgra_encoding_stage6.py:438-454`; caller `docs/overnight/supervisor/stage6_v2_adapter.py:467-492`)
   - **What this is:** PySAT `Solver.solve()` may return `None` when interrupted (including SIGINT). `solve_lazy_c3_cegar` currently treats every falsey result as UNSAT.
   - **Problem:** If an II solve is interrupted and returns `None`, CEGAR returns `(False, None, stats)`. The `v2_cegar` minimum-II adapter treats that as a proof of infeasibility, increments its lower bound, and can skip a feasible lower II or report `II_LIMIT`. This breaks completeness and can invalidate optimality claims.
   - **Fix:** Handle `sat is None` separately and propagate an unresolved status through `stream_solve_fixed_ii` callers and `_solve_v2_family`; only `sat is False` may advance the lower bound.
   - **If we skip it:** An interrupted lower-II solve can be mistaken for proof, so the run may miss the true minimum II.

The issue is reproducible by making the solver return `None`: `solve_lazy_c3_cegar` returns `sat=False` after one iteration. PySAT's installed `Solver.solve` documentation specifies a boolean-or-`None` return and identifies interruption as the `None` case.

## Verification

- Requested tests: `111 passed in 5.03s`.
- Targeted checks: 36 factorized-versus-reference primary projections; 24 CEGAR-versus-exhaustive oracle cases; 24 streaming-versus-materialized SAT comparisons; 18 high-pressure RA mapping checks distributed across R=0, 1, and 2.
- Interruption probe: mocked `Solver.solve() -> None`; confirmed CEGAR reports `False` rather than unresolved.
- No tracked files other than this review were modified.

## JSON verdict

```json
{
  "decision": "REQUEST_CHANGES",
  "score": 7,
  "critical": [],
  "high": [
    {
      "id": "P2-1",
      "title": "Interrupted CEGAR solve is reported as infeasible",
      "files": [
        "src/cgra_encoding_stage6.py",
        "docs/overnight/supervisor/stage6_v2_adapter.py"
      ],
      "impact": "Can skip a feasible lower II and invalidate minimum-II completeness or optimality claims.",
      "fix": "Propagate solver None as unresolved; advance the II lower bound only on an explicit False result."
    }
  ],
  "findings": [
    {
      "id": "P2-1",
      "severity": "high",
      "category": "status/termination",
      "location": "src/cgra_encoding_stage6.py:438-454",
      "reproducer": "Solver.solve() returns None; solve_lazy_c3_cegar returns sat=False after one iteration.",
      "detail": "The adapter treats that False as proof of infeasibility and advances to the next II.",
      "recommendation": "Distinguish None from False and propagate UNKNOWN through minimum-II search."
    }
  ]
}
```

Verdict: fix P2-1 before claiming complete or optimal minimum-II results from the CEGAR path.

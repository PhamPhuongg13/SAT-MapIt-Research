1. Worker role: Correctness & Harness Remediation Specialist (NIGHT-WP01).
2. Research context: Independent Review of BT-WP06 identified HIGH-01..HIGH-06 in runner, A2, factorial dispatch, B2 sentinel, C2 isolated-PE crash, and benchmark harness.
3. Exact base commit & worktree: a95cb8237710920564c1be8def0c37279bbdd298, branch night/wp01, worktree wt-night-wp01.
4. Source files & functions:
   - src/cgra_a1_official_runner.py (_worker: independently_certified_minimum_ii vs verified_feasible_ii, --wall-timeout forwarding)
   - src/cgra_bt6_direction_a2_core.py (_search: deadline control, SEARCH_LIMIT_REACHED vs UNKNOWN, _o6_at_ii ra_timeout forwarding, fallback budget reservation)
   - src/cgra_bt6_unified.py (solve_unified_min_ii: decouple B into certified_b_bound / star_constructor / exact_fallback; record actual_execution_trace; fix factorial flags; forward ra_timeout_seconds to B2)
   - src/cgra_bt6_direction_b2_propagation.py (_supported: fix s=II sentinel so local slots are empty when no overwrite and producer own modulo slot excluded)
   - src/cgra_bt6_direction_c2_bounds.py (_local_capacity_certificates: fix TypeError when best_witness is None on isolated PE topology)
   - scripts/run_bt_wp06_benchmark.py (preserve inputs/witnesses/validator logs without TemporaryDirectory deletion; honor --timeout, --repetitions, --variants, randomized order, portable input root)
5. Problem statement & counterexamples:
   - HIGH-01: _worker sets independently_certified_minimum_ii = minimum_ii if valid else None without lower-II prefix proof; run_bt_wp06_benchmark.py deletes TemporaryDirectory witnesses.
   - HIGH-02: A2 _search returns SEARCH_LIMIT_REACHED when II=1,2 exhausted & deadline hits before II=3; must return UNKNOWN at unresolved_ii=3.
   - HIGH-03: factorial_0100 calls B_FULL_SOLVER (which runs full O6!) before second factor; o6_bound_only was B2 no-pruning instead of B bound-only.
   - HIGH-04: B2 _supported((0,0),0,domains,edges,links,2) with F=5, D=2, II=2 returns True instead of False.
   - HIGH-05: C2 _local_capacity_certificates([0,1],[(0,1,0)],{0:set(),1:set()},1,({},{(0,1):(1,1)})) raises TypeError.
   - HIGH-06: run_bt_wp06_benchmark.py ignores repetitions/variants/order and defaults to /private/tmp macOS root.
6. Existing evidence: /Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/overnight_refs/wp06_repro/wp6_check/audit_counterexamples.py.
7. Mathematical assumptions: A0/A1 M_abstract direct-connectivity modulo scheduling, read-before-write, always-write-OR.
8. Correctness invariants: 0 false pruning vs cgra_bounded_oracle; constructive/decomposition timeout NEVER returns UNSAT or skips unresolved lower II; every feasible witness independently validated.
9. Research hypotheses: Fixing B2 sentinel & factorial trace enables true causal factor attribution and positive B2 pruning on F > D*II cases.
10. Implementation scope: Allowed files ONLY (listed below).
11. Experiment design: Write failing-first reproducing tests for HIGH-01..06, fix all 6, run positive B2 pruning test + 100-graph oracle crosscheck + factorial trace test + benchmark smoke test.
12. Baselines: Prior behavior at a95cb823.
13. Acceptance criteria: All reproducing + oracle tests pass, 0 invalid witnesses, 0 false pruning.
14. Adversarial tests: All 4 counterexamples from audit_counterexamples.py + first/middle/last II deadline tests + isolated PE + F=5,D=2,II=2 positive B2 prune.
15. Deliverables: tests/minimum_ii/test_night_wp01_remediation.py, docs/autonomous_overnight/20261216t1630z/INDEPENDENT_REVIEW_REMEDIATION_VI.md, verified /tmp/night_wp01.bundle.
16. Stop conditions: Use ponytail; never modify historical dirs or start VM.

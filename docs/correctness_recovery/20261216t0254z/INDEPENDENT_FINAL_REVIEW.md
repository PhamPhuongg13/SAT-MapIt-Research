# Independent Final Scientific Review — REC-WP28

**Review target:** SAT-MapIt correctness recovery and scientific validation  
**Pinned source SHA:** `a9a9c7fbf85f221e41bc3c046528e0499076a711`  
**Overall verdict:** **APPROVED**  
**Score:** **92/100**  
**Finding counts:** Critical **0** · High **0** · Medium **0** · Low **0**

Approval is for the correctness recovery at this pinned revision and for the bounded claims as written. The reviewed artifacts keep the unresolved performance, platform, and provenance limits visible; they do not substantiate universal speedup or adaptive-optimality claims.

## Verification record

All repository checks below were performed with `HEAD` at `a9a9c7fbf85f221e41bc3c046528e0499076a711`. `git status --short` was empty before and after review. No repository files remain changed.

| Check | Result | Evidence / limits |
|---|---|---|
| Starting checkout | PASS | Clean worktree; exact pinned SHA above. |
| Recovery SHA256SUMS | PASS | All 32 entries verified before pytest and again after restoring its two generated result files. |
| Overnight optimization SHA256SUMS | PASS | All 71 entries verified before and after review. |
| Post-overnight continuation SHA256SUMS | PASS | All 18 entries verified before and after review. |
| HIGH-03 absolute-time oracle counterexample | PASS | `fixed_ii_witness((0,1), ((0,1,2),), {0:{1},1:{0}}, 1)` returned `{0:(0,0), 1:(1,-1)}`; edge delay is 1 and is legal. A budget-1 search still returns `BOUNDED_UNRESOLVED`, not UNSAT. |
| HIGH-04 three-node clique, portfolio API | PASS | Three zero-distance precedence edges; no `KeyError`; portfolio returned `PROVEN_FEASIBLE`, minimum II=2. |
| HIGH-04 independent stage6 CLI | PASS | The recovery test `test_adaptive_features_survive_infeasible_start_ii_and_find_ii2_witness` checks the same II=2 witness through the stage6 validator CLI; included in the recovery/continuation run. The test also exercises the Python API. |
| HIGH-01 / HIGH-02 | PASS | `test_review_corrections.py -k 'high_01 or high_02'`: **2 passed, 13 deselected**. Covers the 1005-node path/horizon and a distance of `2**63` with preserved absolute-time witness and RA output. |
| Recovery + continuation pytest suites | PASS | Exact requested command, `PYTHONPATH=. TMPDIR=/tmp/rec_rev_tmp .../python -m pytest -q -p no:cacheprovider tests/minimum_ii/test_recovery_*.py tests/minimum_ii/test_cont_*.py`: **66 passed in 3.48s**. No skips or failures in this selection. The separate WP24 scaling test is outside this glob and was not run. |
| Pytest output restoration | PASS | Pytest changed only `DIFFERENTIAL_ORACLE_V3_RESULTS.json` and `METAMORPHIC_VALIDATION_RESULTS.json`. Recovery manifest showed every other item unchanged; both files were restored from pinned `HEAD` content after `git checkout` could not acquire the external worktree index lock. The recovery manifest then passed in full. |
| 84-failure triage audit | PASS with recorded residuals | Triage has exactly **84 rows**: 62 correctness defects, 17 environment dependencies, 3 stale test assumptions, and 2 archived artifact mismatches. Historical final run: **1,252 passed, 2 failed, 16 skipped** out of 1,270. The 2 failures are archived g3 tests whose pinned upstream-lite checkout is absent; 9 Linux-only runner cases are skipped in that historical run. |
| Repro runner schema / timeout audit | PASS with scope limit | `src/cgra_repro_runner.py` reads schema v1 and upgrades aliases to v2, emits schema-v2 provenance, launches a new session, and terminates the process group with TERM then KILL after a bounded grace. Test `test_process_tree_timeout_kills_grandchild_and_closes_pipes` covers a TERM-resistant descendant. A worker that escapes into another session is outside the documented kill-group guarantee; Linux cgroup behavior was not rerun here. |
| Challenge Suite V3 / frozen holdout | PASS with scope limit | Manifest declares 70 cases (10 families × 7 sizes), 24 dev / 23 validation / 23 holdout, and zero split leakage / duplicate fingerprints. Freeze manifest records 23 cases. Dedup is node-order-normalized edge-multiset plus architecture, not full graph isomorphism or topology-equivalence proof; split independence is not established. |
| Controlled ablation / profile | PASS as bounded evidence | Exactly **42 rows** (7 fixtures × 6 configurations); one run per cell, 12-second wall cap. Three O0 timeouts and several UNKNOWN/WALL_TIMEOUT results are treated as censored/unresolved, not UNSAT. Sparse16 profile is one local 16-node run; `tracemalloc` is not RSS and does not support large-scale bottleneck claims. |
| Claim-evidence discipline | PASS | Matrix has 14 claims and explicitly labels speedup deferred, adaptive optimality and broad temporal advantage as hypotheses, profile scaling as hypothesis, historical oracle/regression claims as historical, and TERMINATED as an unqueried handoff state. Registry has 54 rows. Agent ledger has 9 rows and disclaims unsupported task attribution. Final checkpoint/report preserves single-run and provenance limits. |
| Ending checkout | PASS | Exact pinned SHA unchanged; `git status --short` empty; all three manifests verify. |

## Review notes

The fixed oracle now searches finite absolute-time domains derived from edge difference bounds and component shifts. Its independent register-feasibility check is separated from placement feasibility, and budget exhaustion propagates as `BOUNDED_UNRESOLVED`. The counterexample and target tests support the repaired behavior without claiming graph-size scalability.

The portfolio feature extractor handles an infeasible start-II domain without crashing; the exact search continues and produces a validator-accepted II=2 witness for the clique case. The HIGH-01/02 tests also exercise large temporal horizons and extreme iteration distances without truncating or folding away the absolute-time witness.

The scientific record is appropriately cautious. The 42-run ablation is a single-run, bounded local comparison. O6 remains a reference finalist; no general performance winner is established. The Linux VM is recorded as `TERMINATED`, but the packet states that no cloud status query was performed. Deferred O-tracks and the archived g3 failures remain outside the claims validated here.

## Scope and limitations

- This review did not rerun the full historical 1,270-test regression suite or the separate WP24 scaling test. The requested recovery and continuation suites ran cleanly.
- Linux-specific cgroup/lease checks remain unavailable on this host; the recorded Linux VM state was not independently queried.
- Ablation cells and the sparse16 profile are single-run local measurements. Timeout and UNKNOWN entries do not establish infeasibility.
- V3 deduplication detects exact normalized labeled-edge structure, not complete graph isomorphism or statistical independence.
- Historical oracle and regression evidence is tied to its embedded source revisions; the current pytest run independently validates only the requested recovery and continuation selections at the pinned SHA.

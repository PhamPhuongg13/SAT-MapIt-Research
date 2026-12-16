# EXP-WP18 — Independent Final Scientific Review (Post-Remediation)

**Subject:** SAT-MapIt official experimental campaign  
**Reviewed checkout:** `3d60d396ce6bb6e532f13f274e1c656676895200`  
**Review date:** 2026-12-16  
**Mode:** Read-only review; no cloud VM started  
**Overall verdict:** **CONDITIONAL PASS — scientifically usable within the stated scope; one documentation-level provenance gap remains.**  
**Score:** **92/100**

Saved at [exp_independent_final_review.md](/tmp/exp_independent_final_review.md).

## Findings

| Severity | Count | Finding |
|---|---:|---|
| Critical | 0 | — |
| High | 0 | — |
| Medium | 1 | The final campaign VM manifest and campaign checkpoint do not record the pinned consolidation SHA `3d60d396ce6bb6e532f13f274e1c656676895200`. They record regression and benchmark lineage, and the checkpoint describes its package SHA only as a branch reference. This leaves the final artifact-to-checkout link unauditable from those two requested records alone. |
| Low | 0 | — |

No solver-source discrepancy was found between benchmark execution and the reviewed HEAD. The one finding limits documentary traceability; it does not invalidate the raw result checks or the source equivalence check below.

## Verification checklist (17 items)

| # | Check | Result | Evidence / detail |
|---:|---|---|---|
| 1 | Checkout pin and read-only cleanliness | **PASS** | `HEAD` equals `3d60d396ce6bb6e532f13f274e1c656676895200`. `git status --short` was empty before and after review. |
| 2 | Official campaign `SHA256SUMS` | **PASS** | All 1,334 listed campaign artifacts verified with `shasum -a 256 -c`. |
| 3 | Post-overnight continuation `SHA256SUMS` | **PASS** | All 18 entries verified from the repository root, as required by the root-relative paths in that manifest. |
| 4 | Correctness recovery `SHA256SUMS` | **PASS** | All entries verified from the manifest directory. |
| 5 | Overnight optimization `SHA256SUMS` | **PASS** | All entries verified from the manifest directory. |
| 6 | Exact three-SHA lineage in the two requested records | **PARTIAL — finding M-1** | `VM_ENVIRONMENT_MANIFEST.json` records regression `a4939765f023bff1c69df8c6eeb477e229b8eec5` and benchmark execution `e270b152db74217e38e37c61386dcf8382931a7b`; `FINAL_CHECKPOINT.md` records the same. Neither records consolidation SHA `3d60d396ce6bb6e532f13f274e1c656676895200`. The checkpoint still refers to a prior implementation/package context. |
| 7 | Source diff between execution and review commits | **PASS** | `git diff --numstat e270b152db74217e38e37c61386dcf8382931a7b..3d60d396ce6bb6e532f13f274e1c656676895200 -- src/` is empty (0 changed lines). |
| 8 | VM dirty-worktree explanation | **PASS** | The manifest and checkpoint attribute `dirty_worktree=true` to in-tree campaign outputs (`LINUX_REGRESSION_RESULTS.json`, raw JSONL, and `witnesses/`) created during VM execution. |
| 9 | Raw campaign size and phase accounting | **PASS** | 187 unique trial IDs: main 126, ablation 28, scalability 12, original 6, holdout 15. Status counts: 136 `PROVEN_FEASIBLE`, 21 `UNKNOWN`, 3 `SEARCH_LIMIT_REACHED`, 25 worker wall-timeout errors, 2 lease timeouts. |
| 10 | Randomized main order | **PASS** | Protocol and runner specify seed `20261216`; runner uses `random.Random(20261216).shuffle(trials)`. The 126 main rows form 42 case/variant cells, each with repetitions 1, 2, and 3. |
| 11 | Main and campaign isolation reconciliation | **PASS** | Raw JSONL: 187/187 `cpu0_affinity="applied"` and 187/187 `cgroup_8g="applied"`. |
| 12 | Holdout isolation reconciliation | **PASS** | Raw JSONL: 15/15 holdout rows have `cgroup_8g="applied"`; all campaign rows also report CPU-0 affinity applied. |
| 13 | Memory metric separation and missing observations | **PASS** | The report keeps worker RSS, process-tree peak, cgroup peak, and Python tracemalloc separate. Raw non-null counts are 185, 185, 185, and 160 respectively; cgroup peak is non-null for 185/187. The two absent cgroup peaks are consistent with lease timeouts before worker completion. |
| 14 | Isolation fix and claim-matrix C13 | **PASS** | `official_campaign_vm_runner.py` counts `cgroup_8g` values `requested` or `applied` as requested and separately counts `applied`. Manifest reconciliation and C13 state 187/187 applied, including 15/15 holdout. |
| 15 | Requested pytest suite | **PASS** | Exact requested command completed: **76 passed in 3.38s**, using `/Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python` and `TMPDIR=/tmp/exp_rev_tmp`. |
| 16 | Replay `main__sha11__o6__r1` and `main__sha11__exact_temporal_o6__r1` | **PASS** | Replayed with `stage6_validator.py`; both returned `VALID_M_ABSTRACT_RA_WITNESS`, II=8, with 33 edge channels checked. |
| 17 | Replay `holdout__holdout__sparse_recurrence-128__o6__r1` | **PASS** | Replayed with `stage6_validator.py` from its saved problem in `/tmp`; returned `VALID_M_ABSTRACT_RA_WITNESS`, II=128, with 128 edge channels checked. No repository files were written. |

## Additional scientific and remediation audit

- **Prior High-1 (Original-versus-Research `bit-count1` II comparison): resolved by scope correction.** The campaign/review materials describe the observed II difference as cross-contract and do not present it as demonstrated same-model physical superiority. The underlying `II=3` Research result is not promoted to a physical-equivalence claim; the prior phase-shift remains diagnostic only.
- **Prior High-2 (witness-validator weaknesses): remediation evidence is present.** The standalone `strict_ra_validator.py` is fail-closed for register/port tokens, binds producer-consumer edges, checks periodic abstract register coloring, and validates Original assembly when that scope is claimed. Its committed report records 24/24 adversarial negatives rejected and 139/139 archived witnesses accepted under their native scopes. The three requested current-campaign witnesses were independently replayed above. I did not rerun `test_strict_ra_validator.py`: it is a report-generation script rather than pytest tests and writes its report into the repository, which would violate the strict no-modification instruction.
- **Shutdown evidence:** `VM_SHUTDOWN_REPORT.md` records `cgra` as `TERMINATED`, checked at `2026-12-16T06:39:04Z`, and uptime `103m 12s`. This review did not make a live cloud query and did not start a VM; the status is verified as a recorded historical artifact.
- **Holdout scope:** 15 holdout trials were run; 54 planned trials were deferred (18 remaining cases × 3 variants). No outcomes are imputed for deferred work. The campaign reports 2/15 holdout trials proven; that scope remains narrow.
- **Original provenance:** `ORIGINAL_PROVENANCE.json` records Original commit `82c30993b087fb1b836f7e5d485bcc6db04b6fe7` and `sha11_bench_exists=false`. The six `sha11` Original rows therefore support a same-payload comparison in this campaign, not a verified upstream Original SHA11 benchmark reproduction.

## Scope limits

This review verifies repository evidence, checksums, source-tree equivalence, selected raw-row aggregates, the specified pytest suite, and three named witness replays. It does not repeat the full campaign, independently re-run all 187 witnesses, recreate the VM execution environment, validate every scientific claim in every report, or establish live cloud state after the shutdown artifact timestamp. The 54 deferred holdout trials remain unknown. The final consolidation SHA omission is the only finding in this review.
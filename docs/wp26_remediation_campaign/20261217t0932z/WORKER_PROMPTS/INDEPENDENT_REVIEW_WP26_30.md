# WORKER PROMPT — INDEPENDENT REVIEW WP26–WP30

1. **Worker role:** Independent Scientific & Correctness Reviewer (`gpt-6-luna`, `reasoning_effort=high`, fresh session).
2. **Task:** Independently audit `WP26`, `WP27`, `WP28`, `WP29`, and `WP30` on branch `agy/overnight-opt-20261215` (current HEAD after WP29 commit).
3. **Files to inspect:**
   - Code: `src/cgra_a1_official_runner.py`, `src/cgra_direction_i_decomp.py`, `src/cgra_direction_h_quotient.py`, `src/cgra_direction_g_selective.py`, `src/cgra_direction_h2_anonymous.py`, `scripts/run_master_research_ablation.py`, `scripts/profile_wp16_causal.py`, `scripts/run_wp29_generalization_repair.py`.
   - Reports & Raw Data in `docs/wp26_remediation_campaign/20261217t0932z/`: `WP26_REMEDIATION_REPORT_VI.md`, `GENERALIZATION_AMENDMENT_WP26.json`, `WP27_GLITE_REPORT_VI.md`, `results_wp27_glite.json`, `WP28_ANONYMOUS_QUOTIENT_REPORT_VI.md`, `results_wp28_h2.json`, `WP29_GENERALIZATION_REPAIR_VI.md`, `results_wp29_generalization.json`, `WP30_REPRODUCIBILITY_RECOVERY_VI.md`, `WP30_LINUX_WITNESS_RECOVERY_MANIFEST.json`.
   - Tests: Run `pytest -q -p no:cacheprovider tests/minimum_ii/test_mr_*.py tests/minimum_ii/test_night_*.py tests/minimum_ii/test_exp_wp02_a1_runner.py`.
4. **Checklist:**
   - Verify all 10 `WP26` fixes in code and regression tests (especially `architecture.connections`, `canonical_topology_hash`, `famA_tiny_pure_star_6` II=3 on 2x2 / II=2 on 4x4, `R=0` handling, Direction I horizon/RA recomputation, causal profiler `RA UNKNOWN/TIMEOUT` handling, Direction H exact `encoding_cost`).
   - Audit the self-contained proof of the general certified fanout bound in `WP27_GLITE_REPORT_VI.md` (including same-PE consumers & `II=1`).
   - Audit `WP28` (`o6_h2_anon`) soundness, projection/lifting, and empirical comparison vs `SB-Twin`.
   - Audit `WP29` & `WP30` (135/135 Linux witness replay, `0` invalid witnesses, provenance, status labels).
5. **Deliverable:** Write `docs/wp26_remediation_campaign/20261217t0932z/INDEPENDENT_REVIEW_WP26_30_VI.md` (Vietnamese, concise, ponytail style) with explicit verdict (`APPROVED_FOR_NEXT_RESEARCH_STAGE` / `CHANGES_REQUIRED` / `INSUFFICIENT_EVIDENCE`).
6. **Constraints:** Only create/edit `docs/wp26_remediation_campaign/20261217t0932z/INDEPENDENT_REVIEW_WP26_30_VI.md`. Commit on `mr/review-wp26-30` and bundle to `/tmp/wp26_review.bundle`. Do NOT touch historical `docs/`, frozen V3 holdout, or start VM `cgra`. Max 20 min.

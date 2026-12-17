# WORKER PROMPT — FINAL INDEPENDENT SCIENTIFIC REVIEW

1. **Worker role:** Independent Scientific Reviewer (`gpt-6-luna`, `reasoning_effort=high`, fresh session).
2. **Task:** Independently audit the entire `20261217t0736z` Master Research Campaign on branch `agy/overnight-opt-20261215` (post-WP24+25 HEAD). Do NOT rely solely on summary reports — read source files, proofs, tests, and raw JSON data, recompute key summaries, check for counterexamples, verify fairness/witnesses/novelty/negative results.
3. **Files to inspect:**
   - Source: `src/cgra_symmetry_breaking.py`, `src/cgra_direction_g_selective.py`, `src/cgra_direction_h_quotient.py`, `src/cgra_direction_i_decomp.py`, `src/cgra_a1_official_runner.py`.
   - Proofs & Reports: `docs/master_research/20261217t0736z/MATHEMATICAL_PROOFS_VI.md`, `INDEPENDENT_REVIEW_REMEDIATION_VI.md`, `PROFILING_REPORT_VI.md`, `DIRECTION_G_ALGORITHM_VI.md`, `DIRECTION_H_ADVANCED_SYMMETRY_VI.md`, `DIRECTION_I_DECOMPOSITION_VI.md`, `ABLATION_REPORT_VI.md`, `GENERALIZATION_REPORT_VI.md`, `NEGATIVE_RESULTS_VI.md`, `NOVELTY_MATRIX_V2_VI.md`, `PAPER_READINESS_ASSESSMENT_VI.md`.
   - Raw JSONs: `wp16_causal_profiling.json`, `results_wp17_dir_g.json`, `results_wp18_dir_h.json`, `results_wp19_dir_i.json`, `results_wp22_23_ablation.json`, `results_wp22_23_generalization.json`.
   - Tests: Run `pytest -q -p no:cacheprovider tests/minimum_ii/test_mr_*.py tests/minimum_ii/test_night_*.py`.
4. **Deliverable:** Write `docs/master_research/20261217t0736z/FINAL_INDEPENDENT_REVIEW_VI.md` (Vietnamese, concise, ponytail style) covering:
   - Recomputed summary verification against raw JSONs (flag any discrepancy).
   - Code & mathematical proof audit findings (Critical / High / Medium / Low).
   - Experimental fairness, witness validity, and status-semantics check.
   - Novelty & negative-result honesty check.
   - Explicit verdict: `APPROVED_FOR_NEXT_RESEARCH_STAGE`, `CHANGES_REQUIRED`, or `INSUFFICIENT_EVIDENCE` (never conflate research-stage approval with publication-ready).
5. **Constraints:** Only edit/create `docs/master_research/20261217t0736z/FINAL_INDEPENDENT_REVIEW_VI.md`. Commit on `mr/final-review` and bundle to `/tmp/mr_review.bundle`. Do NOT touch historical `docs/`, frozen V3 holdout, or start VM `cgra`. Max 20 min.

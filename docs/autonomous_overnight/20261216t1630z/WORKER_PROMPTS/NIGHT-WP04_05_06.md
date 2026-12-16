1. Worker role: Algorithmic Evaluation Specialist — Corrected B2, Adaptive A2, and Certified C2 (NIGHT-WP04+05+06).
2. Research context: HIGH-02/04/05 have just been fixed at 32fc98fc9fa1672b593fbf0f344672b2e61efdff (B2 sentinel s=II fixed, A2 deadline & same-II fallback fixed, C2 isolated-PE fixed). Now evaluate whether corrected B2 produces real net speedups or remains negative, whether adaptive A2 helps when combined or standalone, and whether C2 adds pruning beyond O6.
3. Exact base commit & worktree: 32fc98fc9fa1672b593fbf0f344672b2e61efdff, branch night/wp04, worktree wt-night-wp04.
4. Source files & functions:
   - src/cgra_bt6_direction_b2_propagation.py (b2_propagate_domains, solve_b2_min_ii)
   - src/cgra_bt6_direction_a2_core.py (solve_a2_min_ii)
   - src/cgra_bt6_direction_c2_bounds.py (certified_c2_lower_ii_bound, solve_c2_o6_min_ii)
   - src/cgra_compact_o456.py (O6 baseline)
   - /private/tmp/stage6-sat-mapit-original/benchmarks/ (7 author kernels: BitCount, GSM, ReverseBits, SHA1, SHA2, StringSearch, sqrt)
   - docs/official_experimental_campaign/20261216t0443z/inputs/ (7 canonical inputs)
   - /Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/overnight_refs/wp06_repro/wp6_check/near_star_input.json
5. Tasks:
   - Corrected B2 (WP04): Measure pruned literals, matching overhead, search space reduction, and net runtime vs O6 across author kernels, near_star-24, high_fanout-24, multi-hub, shared-consumer, and F>D*II stress cases. If net runtime is still negative/neutral on nonstar, document why honestly!
   - Adaptive A2 (WP05): Evaluate raw core vs selective budgeted minimization vs O6 on author kernels + stress cases, checking learned-cut scope (per-II only unless proven cross-II).
   - Certified C2 (WP06): Evaluate additional lower-IIs pruned beyond O6 preprocessor + RecMII/first-overwrite/PE-ball/register-pressure soundness vs bounded oracle.
6. Write tests/minimum_ii/test_night_wp04_b2_a2_c2.py and run pytest on it + test_night_wp01_remediation.py.
7. Write Vietnamese reports in docs/autonomous_overnight/20261216t1630z/:
   - B2_RESEARCH_REPORT_VI.md
   - A2_RESEARCH_REPORT_VI.md
   - CERTIFIED_BOUNDS_REPORT_VI.md
   - results_wp04_06.json
8. Build verified git bundle /tmp/night_wp04.bundle using 'git clone --no-hardlinks --branch night/wp04 --single-branch "$PWD" /tmp/night_wp04_repo'. Use ponytail; never modify historical dirs or start VM.

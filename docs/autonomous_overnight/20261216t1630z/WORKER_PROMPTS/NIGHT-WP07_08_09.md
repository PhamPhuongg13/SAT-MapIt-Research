1. Worker role: Unified Exact Architecture, Adversarial Verification & Matched Local Campaign Lead (NIGHT-WP07+08+09).
2. Research context: Wave 0 (HIGH-01..06 fixes) and Wave 1 (B3-P phase-lifted constructive + temporal closure, corrected B2, A2, C2) are merged at 49414793b569141059ddb3f0f65f3bd932eca79c.
3. Exact base commit & worktree: 49414793b569141059ddb3f0f65f3bd932eca79c, branch night/wp07, worktree wt-night-wp07.
4. Source files & functions:
   - src/cgra_b3p_phase_lifted.py (solve_b3p_fixed_ii, solve_b3p_min_ii)
   - src/cgra_bt6_unified.py (solve_unified_min_ii)
   - src/cgra_bt6_direction_b2_propagation.py, src/cgra_bt6_direction_a2_core.py, src/cgra_bt6_direction_c2_bounds.py
   - src/cgra_a1_official_runner.py, scripts/run_bt_wp06_benchmark.py
   - src/cgra_bounded_oracle.py, docs/overnight/supervisor/stage6_validator.py, docs/overnight/independent_review/remediation/strict_ra_validator.py
5. Problem statement:
   - WP07: Create src/cgra_night_unified.py implementing unified adaptive exact pipeline: Certified lower-II bounds -> B star fast path (when pure-star certified) -> B3-P phase-lifted constructive + temporal closure (within bounded per-II constructive budget) -> selective B2 (only when max_fanout > max_pe_degree) -> exact O6 fallback at the SAME II (or A2+O6 fallback). Wire 'o6_b3p', 'o6_b3p_b2', 'o6_b3p_a2', 'night_unified' into src/cgra_a1_official_runner.py and scripts/run_bt_wp06_benchmark.py.
   - WP08: Comprehensive adversarial & oracle correctness suite in tests/minimum_ii/test_night_wp07_unified.py (multiple recurrence distances, temporal inconsistency, disconnected components, directed topology, isolated PE, nonuniform degree, shared consumers, RA coloring failure, deadline interruption, non-contiguous node IDs, bounded oracle A0/A1 crosschecks, 0 mismatches, 0 invalid witnesses).
   - WP09: Run matched local benchmark campaign (separating Fixed-II vs End-to-End Minimum-II! 5 timing repeats on key benchmarks with alternating/randomized order, retaining witnesses, NEVER opening frozen V3 holdout!) comparing: O6 frozen, O6+B, O6+B3-P, and night_unified on SHA2/sha11, near_star-24, connected near_star-24, high_fanout-24, scale_24, long_preservation-24, 6 valid author kernels (note: isqrt321 duplicate edges documented), plus Challenge V3 dev/val subset.
   - Select <= 3 finalists based on correctness, generalization, runtime, and overhead.
6. Deliverables in docs/autonomous_overnight/20261216t1630z/:
   - UNIFIED_ARCHITECTURE_VI.md
   - CORRECTNESS_AND_ADVERSARIAL_REPORT_VI.md
   - ABLATION_REPORT_VI.md
   - MATCHED_BENCHMARK_REPORT_VI.md
   - results_wp07_09.json
7. Build verified git bundle /tmp/night_wp07.bundle using 'git clone --no-hardlinks --branch night/wp07 --single-branch "$PWD" /tmp/night_wp07_repo'. Use ponytail; never modify historical dirs or start VM.

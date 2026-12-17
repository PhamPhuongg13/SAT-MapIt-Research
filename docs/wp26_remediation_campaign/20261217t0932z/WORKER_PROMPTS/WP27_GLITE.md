# WORKER PROMPT — WP27 (G-Lite Research & General Certified Fanout Bound)

1. **Worker role:** Principal CGRA Algorithm & Formal Proof Engineer (`gpt-6-luna`, `reasoning_effort=high`).
2. **Base commit & worktree:** `07bf2dd508274901253cd2b1b26c6a959b2c5998`, branch `mr/wp27-glite`, isolated clone `/tmp/wp27_glite`.
3. **Source files:** `src/cgra_direction_g_selective.py`, `src/cgra_bt_direction_b_fanout.py`, `src/cgra_symmetry_breaking.py`, `src/cgra_a1_official_runner.py`.
4. **Objective:**
   - Derive and implement a **general certified fanout lower bound** (`certified_fanout_lower_bound(nodes, edges, links, min_ii=1, max_ii=12)`) in `src/cgra_direction_g_selective.py` with a **complete self-contained proof** covering:
     - PE-cycle occupancy (`1` node per `(pe, t mod II)` slot).
     - Topology connectivity (`q in links[p]` for cross-PE consumers).
     - First-overwrite preservation (`delta <= overwrite` for cross-PE consumers, `overwrite <= delta < II` for same-PE consumers, including the `II=1` / `same-PE` case!).
   - Implement **`G-Lite`** (`dir_g_lite`) and **`bound + SB-Twin`** (`dir_g_bound_sbtwin`) in `src/cgra_direction_g_selective.py`:
     - Architecture of `G-Lite`:
       1. Certified lower-II bounds (`tight_offset_time_domains` + general fanout lower bound).
       2. Pure-star direct B construction when DFG is verified pure star and constructive preconditions hold (exact fallback if needed).
       3. `O6 + SB-Twin` exact fallback (`B2 OFF` by default, `SB-Stab OFF` by default, NO duplicate exact backend at the same II!).
   - Register `dir_g_lite` and `dir_g_bound_sbtwin` in `src/cgra_a1_official_runner.py`.
5. **Testing & Matched Ablation:**
   - Write `tests/minimum_ii/test_mr_wp27_glite.py` (differential oracle `>= 25` cases vs `cgra_bounded_oracle.py`, adversarial same-PE & non-star fanout tests, Stage6 validator checks).
   - Run matched ablation (`o6`, `o6_b`, `o6_sb_twin`, `dir_g_bound_sbtwin`, `dir_g_lite`, `dir_g`) across `near_star-24`, `high_fanout-24`, `long_preservation-24`, `scale_24`, `SHA1`, `SHA2`, and `famA_med_shared_consumer_24` (note: use `scripts/run_bt_wp06_benchmark.py:author_kernel` from `/private/tmp/stage6-sat-mapit-original/benchmarks` for `SHA1`/`SHA2`).
   - Save `docs/wp26_remediation_campaign/20261217t0932z/results_wp27_glite.json` and write `docs/wp26_remediation_campaign/20261217t0932z/WP27_GLITE_REPORT_VI.md` (with full self-contained Theorem + Proof of the general fanout bound and ablation table).
6. **Constraints:** Bundle to `/tmp/wp27_glite.bundle`. Do NOT touch historical `docs/`, frozen V3 holdout, or start VM `cgra`. Max 20 min.

# WORKER PROMPT — WP17 (Direction G: Selective Symmetry-Aware Exact Mapper)

1. **Worker role:** Principal SAT/CGRA Algorithm Engineer (`gpt-6-luna`, `reasoning_effort=high`).
2. **Research context:** We have:
   - `O6` (Threshold Preservation): fast general exact mapper.
   - `Direction B / B2` (`src/cgra_bt_direction_b_fanout.py`, `src/cgra_bt6_direction_b2_propagation.py`): pure-star direct construction + first-overwrite fanout bound (`o6_b` solves `high_fanout-24` in `0.037s`!).
   - `Direction F` (`src/cgra_symmetry_breaking.py`): `SB-Twin` (`o6_sb_twin` solves `12/12` workloads including `near_star-24` at `II=5` in `0.31s` and speeds up `long_preservation-24` by `1.35x`, while unconditional `o6_b2_sb` timed out on dense graphs!).
3. **Exact base commit & worktree:** `f4af7deac14d9b201c9588935251f7b95c61c404` (post-WP16), branch `mr/wp17-dir-g`, isolated clone `/tmp/mr_wp17`.
4. **Source files:** `src/cgra_symmetry_breaking.py`, `src/cgra_bt_direction_b_fanout.py`, `src/cgra_bt6_direction_b2_propagation.py`, `src/cgra_compact_o456.py`, `src/cgra_a1_official_runner.py`.
5. **Objective:** Design and implement **`src/cgra_direction_g_selective.py`** (`solve_direction_g_min_ii`) — a **Selective Symmetry-Aware Exact Mapper** that:
   - Uses ONLY general structural graph features (never hardcode benchmark names, node IDs, II, or witnesses!).
   - Combines:
     1. Certified lower-II bounds (`tight_offset_time_domains` + Direction B fanout bound when applicable).
     2. Pure-star direct construction from Direction B when the DFG is verified to be a pure star and constructive preconditions hold (with exact fallback if needed).
     3. Selective `B2` first-overwrite domain propagation ONLY when structural fanout exceeds PE degree (`max_out_degree > max_pe_degree`) or sparse hub pressure is detected — NEVER unconditionally on dense graphs.
     4. `O6` Threshold Preservation + `SB-Twin` canonical ordering when twin groups exist, and optional `SB-Stab` ONLY when `twin_groups` is empty or small (test whether `SB-Stab` helps or hurts in ablation).
   - Ensures each II has one primary exact backend (with logged fallback only if a constructive/fast-path backend returns UNKNOWN/None).
6. **Ablation & Testing:**
   - Register `dir_g` and ablation variants (`dir_g_bbound_sbtwin`, `dir_g_selb_sbtwin`) in `src/cgra_a1_official_runner.py`.
   - Write `tests/minimum_ii/test_mr_wp17_direction_g.py` with:
     - Differential oracle equivalence (`>= 25` cases vs `cgra_bounded_oracle.py`, A0 & A1).
     - Pure-star direct construction check + fallback check.
     - Structural-feature-only gate test (verify node relabeling / graph isomorphism gives identical routing decision!).
     - `stage6_validator.py` check on `near_star-24`, `high_fanout-24`, `long_preservation-24`, `sha11`.
   - Run matched local ablation across `near_star-24`, `high_fanout-24`, `long_preservation-24`, `scale_24`, `sha11`, `long_pres_16`, and 6 author kernels; save results to `docs/master_research/20261217t0736z/results_wp17_dir_g.json` and write `docs/master_research/20261217t0736z/DIRECTION_G_ALGORITHM_VI.md`.
7. **Constraints:** Do NOT touch historical `docs/`, frozen V3 holdout, or start VM `cgra`. Bundle to `/tmp/mr_wp17.bundle`. Max 20 min.

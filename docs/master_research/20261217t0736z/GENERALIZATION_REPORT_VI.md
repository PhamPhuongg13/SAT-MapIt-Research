# GENERALIZATION REPORT — `WP20` & `WP22`

- **Script sinh suite:** `scripts/generate_wp20_generalization_suite.py` (`seed=20261217`, 16 cases trong `wp20_suite/MANIFEST.json`)
- **Script thực nghiệm:** `scripts/run_master_research_ablation.py` (`wall_timeout=8s`, `ra_timeout=2s`, `64` lượt cô lập)
- **Dữ liệu gốc:** `docs/master_research/20261217t0736z/results_wp22_23_generalization.json`

## 1. Kết quả Tổng quan trên 16 Trường hợp `WP20` (Families A–D)
- **0 invalid witness** trên toàn bộ 64 lượt.
- **`o6_sb_twin` giải `7/16`**, dẫn đầu và là **biến thể duy nhất giải được `famA_med_shared_consumer_24` (`II=6`, `3.437s`)**; `o6`, `dir_g`, `dir_i` giải `6/16`.

| Case ID | Family | Kiến trúc | `o6` | `o6_sb_twin` | `dir_g` | `dir_i` | Ghi chú |
|---|---|---|---|---|---|---|---|
| `famA_small_multi_hub_14` | A (Fanout) | `4x4_torus` | `II=2` | `II=2` (0.296s) | `II=2` | `II=2` | Khớp II |
| `famA_med_shared_consumer_24` | A (Fanout) | `4x4_torus` | TIMEOUT (>8s) | **`II=6` (3.437s)** | TIMEOUT (>8s) | TIMEOUT (>8s) | **Chỉ `o6_sb_twin` giải được** |
| `famA_large_multi_hub_64` | A (Fanout) | `6x6_torus` | TIMEOUT (>8s) | TIMEOUT (>8s) | TIMEOUT (>8s) | TIMEOUT (>8s) | Giới hạn quy mô 64 nút / 8s |
| `famB_small_het_twins_16` | B (Symmetry) | `4x4_torus` | `II=2` | `II=2` (0.320s) | `II=2` | `II=2` | Khớp II |
| `famB_med_king_twins_28` | B (Symmetry) | `4x4_king` | `II=3` | `II=3` (0.386s) | `II=3` | `II=3` | Tổng quát hóa sang King |
| `famB_med_asym_arch_24` | B (Symmetry) | `4x4_directed_asym` | `II=4` | `II=4` (0.462s) | `II=4` | `II=4` | Tổng quát hóa sang topology có hướng |
| `famC_tiny_near_twin_diff_dist_5` | C (Adversarial) | `2x2_torus` | `II=3` | `II=3` (0.251s) | `II=3` | `II=3` | Không false prune khi khác distance |
| `famC_small_random_nontwin_16` | C (Adversarial) | `3x3_mesh` | `SEARCH_LIMIT` | `SEARCH_LIMIT` | `SEARCH_LIMIT` | `SEARCH_LIMIT` | `min_ii > 12` trên `3x3_mesh` |
| `famD_med_recurrence_20` | D (Temporal/RA) | `4x4_torus` | `II=20` | `II=20` (0.274s) | `II=20` | `II=20` | Khớp `II=20` |
| `famD_med_dense_scc_24` | D (Temporal/RA) | `4x4_torus` | `SEARCH_LIMIT` | `SEARCH_LIMIT` | `SEARCH_LIMIT` | `SEARCH_LIMIT` | `min_ii > 12` |

- **Lưu ý kỹ thuật trung thực:** 6 ca `2x2_torus` / `3x3_mesh` (`famA_tiny_pure_star_6`, `famC_tiny_relabeled_star_6`, `famB_tiny_twin_chains_6`, `famC_tiny_near_twin_diff_edge_5`, `famD_tiny_cycle_self_4`, `famD_small_reg_pressure_12`) dừng sớm (`~0.19–0.26s`) do runner chính thức mặc định đối chiếu validator/topology `4x4` hoặc exit code khác 0, nên chưa kết luận được phép đo relabeling invariance trên runner đó (đã được kiểm chứng trực tiếp qua unit test `WP17`).

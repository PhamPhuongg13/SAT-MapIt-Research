# WP32 — GENERALIZATION RECOVERY REPORT

- **Script:** `scripts/run_wp32_generalization_recovery.py`
- **Dữ liệu kết quả:** `docs/wp31_research_campaign/20261217t1025z/results_wp32_generalization.json`
- **Thư mục bằng chứng đầy đủ (input, config, stdout, stderr, trial_record, witness, hash):** `docs/wp31_research_campaign/20261217t1025z/wp32_generalization/`

## 1. Tổng quan thực thi (30 cases × 4 variants = 120 trials)
Sau khi khắc phục **HIGH-01** (`register_count >= 0`) và **HIGH-02** (`classify_trial_status`) tại WP31:
- **`0` runner errors** (giảm từ `28` xuống `0`).
- **`100 / 120` `PROVEN_FEASIBLE`**, toàn bộ `100 / 100` witness qua validator độc lập (`0` invalid witness).
- **`12` `WALL_TIMEOUT`**, **`8` `SEARCH_LIMIT_REACHED`** (được phân loại chính xác, không còn ghi nhầm thành `RUNNER_ERROR_EXIT_2`).

| Variant | Solved | Invalid | Runner Errors | Median Inner Time (s) | Status Breakdown |
|---|---:|---:|---:|---:|---|
| `o6` | `24/30` | `0` | `0` | `0.0706` | `PROVEN_FEASIBLE`: 24, `WALL_TIMEOUT`: 4, `SEARCH_LIMIT_REACHED`: 2 |
| `o6_sb_twin` | `26/30` | `0` | `0` | `0.0716` | `PROVEN_FEASIBLE`: 26, `WALL_TIMEOUT`: 2, `SEARCH_LIMIT_REACHED`: 2 |
| `dir_g_lite` | `26/30` | `0` | `0` | `0.0757` | `PROVEN_FEASIBLE`: 26, `WALL_TIMEOUT`: 2, `SEARCH_LIMIT_REACHED`: 2 |
| `o6_h2_anon` | `24/30` | `0` | `0` | `0.0689` | `PROVEN_FEASIBLE`: 24, `WALL_TIMEOUT`: 4, `SEARCH_LIMIT_REACHED`: 2 |

## 2. Các case mới và cấu hình đa thanh ghi (`R=0,1,2,4,10`)
- `famA_tiny_pure_star_6_R1` (`2x2 torus`, `A1`, `R=1`): cả 4 variant giải được `verified_feasible_ii = 3`, validator `True`.
- `wp32_directed_asym_2x2_R2` (`directed asymmetric 2x2`, `A1`, `R=2`): cả 4 variant giải được `verified_feasible_ii = 6`, validator `True`.
- `wp32_mesh_3x3_self_rec_R0` (`3x3 mesh`, self-recurrence + loop-carried, `A1`, `R=0`): cả 4 variant giải được `verified_feasible_ii = 4`, validator `True`.
- `wp32_king_3x3_loop_carried_R1` (`3x3 king`, loop-carried, `A1`, `R=1`): cả 4 variant giải được `verified_feasible_ii = 3`, validator `True`.
- `wp32_torus_4x4_shared_R10` (`4x4 torus`, shared consumer, `A1`, `R=10`): cả 4 variant giải được `verified_feasible_ii = 4`, validator `True`.
- `wp32_relabeled_star_R2` (`2x2 torus`, relabeled star, `A1`, `R=2`): cả 4 variant giải được `verified_feasible_ii = 3`, validator `True`.

## 3. Ngữ nghĩa chứng nhận Minimum-II
Toàn bộ `100` nghiệm hợp lệ được ghi nhận là **`verified_feasible_ii`** (được validator độc lập xác minh thỏa mãn placement + `M_abstract` RA ở `II` báo cáo). Trường **`independently_certified_minimum_ii`** giữ giá trị `null` khi chưa có bằng chứng độc lập loại toàn bộ các `II` thấp hơn.

# WP41 — FACTORIAL ABLATION & SELECTIVE ARCHITECTURE REPORT

- **Script:** `scripts/run_wp41_factorial_ablation.py`
- **Dữ liệu gốc:** `docs/wp38_consolidation_campaign/20261217t1135z/results_wp41_ablation.json`
- **Thiết lập có kiểm soát:** `8` workloads (`BitCount`, `GSM`, `famB_tiny_twin_chains_6`, `wp29_connected_near_star_24`, `high_fanout-24`, `famA_med_shared_consumer_24`, `long_preservation-24`, `scale_24`), `A1`, `R=4`, `max_ii=12`, `wall_timeout=8.0s`, `PAR-2=16.0s`, cùng solver `g3` và validator độc lập.

## 1. Bảng kết quả Factorial Ablation (13 variants × 8 workloads = 104 trials)

| Variant | Solved | PAR-2 (s) | Median Inner (s) | Median VmHWM (MiB) | Ghi chú |
|---|---:|---:|---:|---:|---|
| **`dir_g_lite_v2_nostab`** | **8/8** | **1.9553** | **0.3400** | 34.480 | **Finalist #1** (PAR-2 thấp nhất) |
| **`o6_sb_twin`** | **8/8** | 2.0136 | 0.8258 | 35.141 | Baseline SB-Twin |
| `o6_sb` (`SB-Twin+Stab`) | **8/8** | 2.0372 | 0.8461 | 35.098 | `SB-Stab` không giúp cải thiện thêm |
| **`dir_g_bound_sbtwin`** | **8/8** | 2.2044 | 1.1284 | 35.734 | **Finalist #3** (chỉ fanout bound + SB-Twin) |
| **`dir_g_lite_v2`** | **8/8** | 2.5077 | 0.3459 | 34.727 | **Finalist #2** (G-Lite v2 + selective SB-Stab) |
| `dir_g_lite` (v1) | **8/8** | 2.8302 | 0.8940 | 35.750 | G-Lite baseline |
| `o6_b` | 7/8 | 3.5070 | 0.2814 | 35.094 | Thiếu general SB-Twin trên 1 ca |
| `o6_aut_sb` | 6/8 | 5.9470 | 2.0055 | 38.414 | Chưa kết hợp SB-Twin trên ca 24 nút |
| `o6` | 5/8 | 7.4165 | 0.2965 | 33.422 | Baseline gốc |
| `o6_h4b` | 2/8 | 12.0695 | 0.0328 | 36.133 | Tốt hơn H3 nhưng timeout trên ca 24 nút |
| `o6_h4a` | 2/8 | 12.1150 | 0.2107 | 36.047 | Timeout trên ca 24 nút |
| `o6_h4ab` | 2/8 | 12.1194 | 0.2104 | 36.156 | Timeout trên ca 24 nút |
| `o6_h3_quotient` | 1/8 | 14.0482 | 0.1633 | 37.988 | Bùng nổ full-model lazy C3 cuts |

## 2. Kết luận chọn lọc (≤ 3 Finalists cho WP43)
- **3 Finalists:** `dir_g_lite_v2_nostab`, `dir_g_lite_v2`, `dir_g_bound_sbtwin` (cùng 2 baselines đối chứng `o6` và `o6_sb_twin`).
- **Nhận xét chính:** Loại bỏ `SB-Stab` khỏi `dir_g_lite_v2` (`dir_g_lite_v2_nostab`) cho PAR-2 tốt nhất (`1.9553s`), chứng tỏ `SB-Stab` không mang lại lợi ích ròng trên tập workload này; các hướng quotient H3/H4 đạt exactness trên ca nhỏ nhưng được ghi nhận là negative scaling result trên 24-node graphs.

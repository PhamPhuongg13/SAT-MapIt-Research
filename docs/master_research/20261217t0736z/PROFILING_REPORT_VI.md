# PROFILING REPORT — PHÂN RÃ NGUYÊN NHÂN TỪNG MỨC II (`WP16`)

**Script tái lập:** `scripts/profile_wp16_causal.py` | **Dữ liệu gốc:** `docs/master_research/20261217t0736z/wp16_causal_profiling.json`
**Cấu hình:** `per_ii_timeout=4.0s` (ngắt C++ PySAT bằng `threading.Timer` + `solve_limited`), `R=4`, `max_ii=12`.

## 1. Bảng Tổng hợp & Đính chính Tuyên bố "84–99.9%"

Tuyên bố cũ cho rằng `84–99.9%` thời gian chạy ở các workload khó dùng để chứng minh UNSAT tại các mức `II < II*` là **KHÔNG CHÍNH XÁC** trên đa số workload. Số liệu đo kiểm toán thực tế cho `O6` (và đối chứng `O6+SB-Twin`):

| Workload | $II^*$ | `O6` Tổng (s) | `O6` Lower-II UNSAT (s) | Tỷ lệ Lower-II (%) | Điểm dừng `O6` | `O6+SB-Twin` Tổng (s) | Điểm dừng `O6+SB-Twin` |
|---|---:|---:|---:|---:|---|---:|---|
| `near_star-24` | 5 | 4.220 | 0.008 | **0.20%** | `TIMEOUT@4` (`sat_s=4.156s`) | **0.180** | `SAT_RA_FEASIBLE@5` |
| `high_fanout-24` | 6 | 5.576 | 1.479 | **26.52%** | `TIMEOUT@3` (`sat_s=4.020s`) | **1.892** | `SAT_RA_FEASIBLE@6` |
| `long_preservation-24` | 8 | 4.802 | 3.914 | **81.50%** | `SAT_RA_FEASIBLE@8` | **3.055** | `SAT_RA_FEASIBLE@8` |
| `scale_24` | 9 | 5.127 | 2.859 | **55.76%** | `SAT_RA_FEASIBLE@9` | 5.118 | `SAT_RA_FEASIBLE@9` |
| `sha11` | 8 | 1.094 | 0.001 | **0.13%** | `SAT_RA_FEASIBLE@8` | **0.703** | `SAT_RA_FEASIBLE@8` |
| `SHA2` | 8 | 1.077 | 0.002 | **0.16%** | `SAT_RA_FEASIBLE@8` | **0.699** | `SAT_RA_FEASIBLE@8` |
| `sparse_recurrence-24` | >12 | 0.001 | 0.001 | **100.00%** | `LB_UNSAT@12` | 0.001 | `LB_UNSAT@12` |

## 2. Chẩn đoán Nguyên nhân Gốc theo Từng Lớp Bài toán
1. **`near_star-24` và `high_fanout-24`:** `O6` không phải chậm vì `tight_offset_lb`, mà **bùng nổ tìm kiếm SAT ngay tại `II=4` (`sat_s=4.156s`) và `II=3` (`sat_s=4.020s`)** do đối xứng $17!$ và $23!$ nút lá. `SB-Twin` giải quyết triệt để: trên `near_star-24` chứng minh `II=4` UNSAT trong `0.00053s` SAT (`0.061s` tổng) và giải `II=5` trong `0.00134s` SAT (`0.111s` tổng).
2. **`long_preservation-24`:** Đây là trường hợp thực sự bị chi phối bởi chứng minh UNSAT tại `II=2..7` (**81.50%** thời gian của `O6`, với `II=7` tốn `1.073s` SAT). `SB-Twin` cắt thời gian SAT tại `II=7` từ `1.073s` xuống `0.165s` (**6.5×**), nhưng thời gian dựng CNF + tiền xử lý vẫn chiếm `~0.5–0.8s/II`.
3. **`scale_24`:** Không có nút song sinh; `55.76%` thời gian là chứng minh `II=4..8` UNSAT (`cnf_s` tăng tới `1.06s` ở `II=9`), và `II=9` gặp `3` lần `ra_rejects` (tổng `ra_s=0.00055s`, nhưng buộc solver tìm model mới `0.43s`).
4. **`sha11` và `SHA2`:** `tight_offset_time_domains` loại `II=1..7` gần như tức thời (`0.001–0.002s`). Tại `II=8`, `SB-Twin` giảm thời gian SAT **12×–13×** (`0.395s → 0.034s` trên `sha11`; `0.406s → 0.031s` trên `SHA2`), nhưng dựng CNF `O6` (`~0.31–0.32s`) trở thành phần chiếm ưu thế.
5. **`sparse_recurrence-24`:** `tight_offset_time_domains` loại toàn bộ `II=1..12` trong `0.001s` (`LB_UNSAT`); để chứng minh `II=24` cần tăng `max_ii >= 24` hoặc dùng định lý chu trình tái phát (`Direction I1`).

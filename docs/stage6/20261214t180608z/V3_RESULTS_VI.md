# Kết quả thực nghiệm Research V3 Adaptive (`V3_RESULTS_VI`)

- **Nguồn dữ liệu:** [raw/v3-suite/v3_cgra_suite_results.json](raw/v3-suite/v3_cgra_suite_results.json) (đo trên VM `cgra`, Linux cgroup v2 `MemoryMax=8192M`, `MemorySwapMax=0`, `CPU 0`, `strict_ra_validator` / `validate_mapping`).
- **Phiên bản mã nguồn:** `src/cgra_v3_research.py` (`solve_v3_adaptive_min_ii`), đã qua kiểm toán độc lập Codex High (**PASS**, 0 finding tại SHA `56e3a7a`).
- **Các kỹ thuật thực thi thực tế trong `v3_adaptive`:**
  - `S1` (`tight_offset_time_domains`, `certified_lower_bound`, `symmetry_anchor_candidates`, `prune_placements` AC)
  - `R7` (`hall_matching_resource_check` Hopcroft–Karp)
  - `K10/R10` (`select_v3_policy`, ngưỡng đóng băng `cegar_lit_threshold=2_500_000`)
  - `S2` (`iter_factorized_c3_clauses` + streaming CNF) hoặc `D17+I08` (`solve_lazy_c3_cegar` khi vượt ngưỡng)
  - `R9/G05` (`extract_certified_ra_core_cut`, chỉ kích hoạt khi `STATUS_PROVEN_INFEASIBLE` với `proven_infeasible=True`)

## 1. Kết quả trên 18 cấu hình chuẩn (6 kernel × `A0`, `A1 R=4`, `A1 R=10`)

| Kernel | Mô hình | `R` | Trạng thái | `mII` | Certified LB | Wall (s) | Cgroup Peak (MiB) | Validator |
|---|---|---:|---|---:|---:|---:|---:|---|
| `bit-count1` | `a0` | — | `PROVEN_FEASIBLE` | 3 | 3 | 0.0053 | 10.58 | `True` |
| `bit-count1` | `a1` | 4 | `PROVEN_FEASIBLE` | 3 | 3 | 0.0055 | 10.62 | `True` |
| `bit-count1` | `a1` | 10 | `PROVEN_FEASIBLE` | 3 | 3 | 0.0054 | 10.63 | `True` |
| `reverse-bits1` | `a0` | — | `PROVEN_FEASIBLE` | 3 | 3 | 0.0162 | 11.20 | `True` |
| `reverse-bits1` | `a1` | 4 | `PROVEN_FEASIBLE` | 3 | 3 | 0.0157 | 11.14 | `True` |
| `reverse-bits1` | `a1` | 10 | `PROVEN_FEASIBLE` | 3 | 3 | 0.0162 | 11.20 | `True` |
| `gsm1` | `a0` | — | `PROVEN_FEASIBLE` | 4 | 4 | 0.1421 | 13.68 | `True` |
| `gsm1` | `a1` | 4 | `PROVEN_FEASIBLE` | 4 | 4 | 0.1417 | 13.59 | `True` |
| `gsm1` | `a1` | 10 | `PROVEN_FEASIBLE` | 4 | 4 | 0.1424 | 13.69 | `True` |
| `stringsearch1` | `a0` | — | `PROVEN_FEASIBLE` | 2 | 2 | 0.0292 | 12.01 | `True` |
| `stringsearch1` | `a1` | 4 | `PROVEN_FEASIBLE` | 2 | 2 | 0.0294 | 12.22 | `True` |
| `stringsearch1` | `a1` | 10 | `PROVEN_FEASIBLE` | 2 | 2 | 0.0295 | 12.02 | `True` |
| `sha-transform1` | `a0` | — | `PROVEN_FEASIBLE` | 3 | 3 | 0.0236 | 11.70 | `True` |
| `sha-transform1` | `a1` | 4 | `PROVEN_FEASIBLE` | 3 | 3 | 0.0236 | 11.70 | `True` |
| `sha-transform1` | `a1` | 10 | `PROVEN_FEASIBLE` | 3 | 3 | 0.0237 | 11.77 | `True` |
| `sha11` | `a0` | — | `PROVEN_FEASIBLE` | 8 | 8 | 3.3018 | 28.88 | `True` |
| `sha11` | `a1` | 4 | `PROVEN_FEASIBLE` | 8 | 8 | 3.3013 | 28.84 | `True` |
| `sha11` | `a1` | 10 | `PROVEN_FEASIBLE` | 8 | 8 | 3.2973 | 28.95 | `True` |

## 2. Nhận xét khoa học

- **Tỷ lệ giải & tính đúng đắn:** **18/18 `PROVEN_FEASIBLE`** (`100%` qua validator), bao gồm cả **`sha11 A0`** (`II=8`, `3.302s`, `28.88 MiB`).
- **Hành vi điều phối thích nghi (`K10/R10`):** Trên 5 kernel nhỏ/vừa (`bit-count1`, `reverse-bits1`, `gsm1`, `stringsearch1`, `sha-transform1`), `select_v3_policy` chọn nhánh `eager_factorized` nên đạt tốc độ cực nhanh (`0.005s–0.142s`). Trên `sha11`, ước lượng literal vượt ngưỡng `2,500,000` nên `select_v3_policy` tự động chuyển sang `lazy_cegar`, giữ đỉnh RAM cgroup v2 chỉ ở **`28.84–28.95 MiB`** (thấp hơn cả `v2_all` `56.34 MiB` và `v2_cegar` `31.25 MiB` của V2).

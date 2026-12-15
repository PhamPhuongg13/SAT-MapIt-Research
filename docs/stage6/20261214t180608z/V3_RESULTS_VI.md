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

- **Tỷ lệ giải & tính đúng đắn (18 cấu hình `v3_adaptive` ban đầu):** **18/18 `PROVEN_FEASIBLE`** (`100%` qua validator), bao gồm cả **`sha11 A0`** (`II=8`, `3.302s`, `28.88 MiB`).
- **Hành vi điều phối thích nghi (`K10/R10`):** Trên 5 kernel nhỏ/vừa (`bit-count1`, `reverse-bits1`, `gsm1`, `stringsearch1`, `sha-transform1`), `select_v3_policy` chọn nhánh `eager_factorized` nên đạt tốc độ cực nhanh (`0.005s–0.142s`). Trên `sha11`, ước lượng literal vượt ngưỡng `2,500,000` nên `select_v3_policy` tự động chuyển sang `lazy_cegar`, giữ đỉnh RAM cgroup v2 chỉ ở **`28.84–28.95 MiB`** (thấp hơn cả `v2_all` `56.34 MiB` và `v2_cegar` `31.25 MiB` của V2).

## 2.1. R9/G05 comparison — INCONCLUSIVE

- **Nguồn:** `tables/v3_targeted_studies.csv`, targeted case `5nodes_fanout_1x2_r0`.
- Cả `g05_on` và `g05_off` đều kết thúc ở `SEARCH_LIMIT_REACHED`, mỗi nhánh ghi nhận **244 RA calls / 244 cuts**. Vì cả hai lượt đều chạm giới hạn tìm kiếm, phép so sánh này **INCONCLUSIVE** và không chứng minh R9 speedup hay lợi ích runtime.
- Giữ `SAFE_FALLBACK_TO_G05`; không suy rộng lợi ích R9 từ phép đo này.

## 2.2. Adaptive RecMII — so sánh 7 lớp đồ thị

So sánh bộ liệt kê chu trình đơn (`cycles`) với relaxation (`relaxation`) trên đúng các fixture trong `tables/v3_targeted_studies.csv`. Hai biến thể trả cùng `rec_mii` trên cả 7 lớp; thời gian là benchmark nhỏ tính bằng giây.

| Lớp đồ thị | V | E | RecMII `cycles` = `relaxation` | `cycles` (s) | `relaxation` (s) | Tốc độ tương đối (`cycles` / `relaxation`) |
|---|---:|---:|---:|---:|---:|---:|
| `sparse_20` | 20 | 21 | 4 | 0.000053 | 0.000076 | 0.70× (relaxation chậm hơn) |
| `dense_8` | 8 | 56 | 1 | 0.012852 | 0.000059 | **217.8×** |
| `large_scc_12` | 12 | 14 | 12 | 0.000056 | 0.000038 | 1.47× |
| `multi_scc_15` | 15 | 17 | 4 | 0.000032 | 0.000032 | 1.00× |
| `parallel_edges_4` | 4 | 6 | 3 | 0.000014 | 0.000007 | 2.00× |
| `self_loops_4` | 4 | 5 | 4 | 0.000010 | 0.000006 | 1.67× |
| `zero_dist_cycle_guard` | 3 | 3 | 3 | 0.000007 | 0.000004 | 1.75× |

**Kết luận:** relaxation bảo toàn chính xác RecMII trên cả 7 fixture và giảm mạnh thời gian ở đồ thị dày `dense_8` (0.000059s so với 0.012852s, khoảng 218×). Sáu fixture còn lại cho thấy lợi ích nhỏ hoặc âm do kích thước rất nhỏ; đây là microbenchmark tổng hợp, không chứng minh end-to-end speedup trên kernel sản xuất. Kết quả hỗ trợ dùng relaxation làm đường tính cận RecMII, đồng thời giữ đối chứng kiểm tra chu trình trong kiểm thử.

## 3. Đối chứng có kiểm soát trên `cgra`: `v3_eager` vs `v3_interval` (R8) vs `v3_lazy` vs `v3_adaptive` (R10)

- **Nguồn dữ liệu:** [raw/v3-r8-compare/v3_r8_cgra_results.json](raw/v3-r8-compare/v3_r8_cgra_results.json) (20 lượt trên VM `cgra`, timeout 90.0s, kiểm định độc lập bằng `stage6_validator.py` qua `stage6_v3_adapter.py`).

| Benchmark | Mô hình | `v3_eager` (`D14+D21`) | `v3_interval` (`R8`) | `v3_lazy` (`CEGAR`) | `v3_adaptive` (`R10`) | Validator |
|---|---|---:|---:|---:|---:|---|
| `sha11` | `a0` | **0.936s** (`II=8`) | 1.294s (`II=8`) | 3.334s (`II=8`) | 3.731s (`II=8`) | `VALID_PRE_RA_WITNESS` (4/4) |
| `sha11` | `a1 R=4` | **0.861s** (`II=8`) | 1.285s (`II=8`) | 3.349s (`II=8`) | 3.324s (`II=8`) | `VALID_M_ABSTRACT_RA_WITNESS` (4/4) |
| `sha11` | `a1 R=10` | **0.862s** (`II=8`) | 1.292s (`II=8`) | 3.337s (`II=8`) | 3.330s (`II=8`) | `VALID_M_ABSTRACT_RA_WITNESS` (4/4) |
| `long_pres_16` | `a1 R=4` | 0.184s (`II=6`) | 0.171s (`II=6`) | **0.123s** (`II=6`) | 0.183s (`II=6`) | `VALID_M_ABSTRACT_RA_WITNESS` (4/4) |
| `scale_24` | `a1 R=4` | **16.369s** (`II=9`) | 16.663s (`II=9`) | `TIMEOUT` (90.0s) | `TIMEOUT` (90.0s) | `VALID_M_ABSTRACT_RA_WITNESS` (2/2 MAPPED) |

- **Kết luận trung thực về `R8` và `R10`:**
  1. **`v3_eager` (`D14+D21`)** đạt tốc độ nhanh nhất trên toàn bộ `sha11` (`0.861s–0.936s`) và `scale_24` (`16.369s`), giải `5/5` benchmark.
  2. **`v3_interval` (`R8`)** giải `5/5` benchmark và qua validator `100%`, nhanh hơn nhẹ `v3_eager` trên `long_pres_16` (`0.171s` vs `0.184s`), nhưng tốn thêm ~`1.38x–1.50x` thời gian trên `sha11` (`1.285s–1.294s`) do biến phụ khoảng ở `II=8`; giữ ở trạng thái tùy chọn cho DFG có khoảng giữ dài.
  3. **`v3_adaptive` (`R10`) có regret dương thực tế:** trên `sha11` và `scale_24`, chính sách chọn `lazy_pairwise_plus_cegar`, khiến `sha11` chậm gấp ~`3.9x` so với `v3_eager` và `scale_24` bị **`TIMEOUT` (90.0s)** (tương tự `v3_lazy`). Do đó **không** chọn `v3_adaptive` làm default thay cho `v2_all`/`v3_eager`.

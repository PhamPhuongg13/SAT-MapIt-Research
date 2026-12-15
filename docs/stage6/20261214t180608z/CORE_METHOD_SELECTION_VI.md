# Báo cáo lựa chọn phương pháp cốt lõi cho Research V3 (`CORE_METHOD_SELECTION_VI`)

Tài liệu này tổng hợp lý do lựa chọn cấu hình hạt nhân cho **Research V3** dựa trên dữ liệu thực nghiệm V2 trên Linux cgroup v2 (`raw/v2-confirm/`), kết quả Screen-R1 (`raw/screen-r1/`), báo cáo ablation (`ABLATION_VI.md`) và kiểm toán toán học của Codex (`CODEX_P2.md`, `CODEX_P0.md`).

## 1. Cấu hình hạt nhân được chọn (`V3-Core = v2_all` + `K10` Adaptive CEGAR Fallback)

Không bật máy móc toàn bộ 115 kỹ thuật vì nhiều kỹ thuật đối chứng (`I01–I05`, `J01–J03`, `v2_cd19`) làm chậm quá trình giải hoặc đổi hợp đồng. Cấu hình **V3-Core** giữ lại đúng tập kỹ thuật đã chứng minh vừa đúng vừa cộng hưởng tốt nhất:

1. **Tầng S1 (Thu hẹp miền & loại trừ sớm trước khi sinh CNF):**
   - `C01 + C02 + C04`: miền thời gian offset chặt hơn có xét chu trình hồi quy (`tight_offset_time_domains`) để co horizon (`sha11`: `88 -> 35`).
   - `B02 + F01`: cận dưới có chứng chỉ để bỏ qua `II` bất khả thi trước khi giải SAT.
   - `C10`: neo đối xứng dịch chuyển trên torus đồng nhất (`symmetry_anchor_candidates`).
   - `C06 + C07 + C12`: lan truyền ràng buộc chiếm dụng slot, arc consistency (`combined`) và lưu trữ thưa (`build_sparse_placements`).
2. **Tầng S2 (Mã hóa nhân tử hóa & phát trực tiếp):**
   - `D09`: Hybrid AMO (chọn ngưỡng `threshold=6` giữa pairwise cho nhóm nhỏ và sequential counter `D02` cho nhóm lớn).
   - `D10 + D13 + D14 + D21`: chỉ mục hỗ trợ tương thích và nhân tử hóa bảo toàn dữ liệu qua `occ[pe, cycle]` (`iter_factorized_c3_clauses`).
   - `K01 + K03`: phát mệnh đề trực tiếp vào solver và giải phóng ngay danh sách đặt chỗ trung gian.
3. **Tầng S3 (Tìm kiếm & phân bổ thanh ghi):**
   - Backend mặc định: **Glucose3 (`g3`)**, vượt trội rõ rệt so với CaDiCaL 1.9.5 (`v2_cd19` chậm hơn `1.111x` và tốn RAM gấp `1.196x` trên 16 khối khớp, đặc biệt trên `sha11` `1.81s / 160.3 MiB` so với `0.96s / 56.2 MiB` của `g3`).
   - `G04 + G05`: giữ nguyên solver theo từng `II` và chặn xung đột RA bằng localized conflict cut (`extract_ra_conflict_clause`).
   - `F08`: tìm kiếm lai theo cận trên/cận dưới `II`.
4. **Chế độ dự phòng siêu nhẹ RAM qua `K10` (`v2_cegar`):**
   - Khi `extract_structural_features` phát hiện ước lượng mệnh đề bảo toàn quá lớn (hoặc ngân sách RAM cực eo hẹp), `K10` bật `D17/I08` (`solve_lazy_c3_cegar`), chấp nhận tăng nhẹ thời gian solve để hạ đỉnh RAM xuống mức tối thiểu (`31.1 MiB` trên `sha11`).

## 2. Bằng chứng định lượng ủng hộ cấu hình V3-Core

| Chỉ tiêu (trên 16 khối Round 1 V2) | `v1` (Gốc Stage 4) | `c03_d12` (Screen-R1) | `s1_only` | `s2_only` | `v2_all` (V3-Core) | `v2_cegar` (Low-Mem) |
|---|---:|---:|---:|---:|---:|---:|
| Số khối giải được (`MAPPED`) | 8/16 | 14/16 | 14/16 | **16/16** | **16/16** | **16/16** |
| Số khối bị `OOM` (8192 MiB) | 8 | 2 (`sha11`) | 2 (`sha11`) | **0** | **0** | **0** |
| Median wall (s, trên lượt `MAPPED`) | 8.927 | 1.011 | 0.310 | 0.210 | **0.163** | 0.187 |
| Median Peak RAM (MiB, `MAPPED`) | 711.82 | 114.98 | 35.18 | 19.64 | 17.52 | **17.04** |
| `sha11` A1 R=4 / R=10 wall (s) | OOM (82.6s) | OOM (79.8s) | OOM (75–80s) | 3.02–3.07 | **0.960–0.967** | 3.42–3.47 |
| `sha11` A1 R=4 / R=10 Peak RAM (MiB) | OOM (8192) | OOM (8192) | OOM (8192) | 166.0–166.3 | 56.2–56.3 | **31.1–31.3** |

## 3. Các kỹ thuật bị loại khỏi cấu hình mặc định (và lý do)

- **`s1_only` đứng một mình:** vẫn OOM trên `sha11` vì danh sách mệnh đề bảo toàn không nhân tử hóa tràn bộ nhớ Python.
- **`v2_cd19` làm mặc định:** thua `Glucose3` cả về thời gian lẫn Peak RAM trên các benchmark CGRA lớn.
- **`I01–I05` (SMT/MILP/PB/CP):** các hướng đối chứng chậm hơn nhiều bậc so với SAT khi kích thước đồ thị tăng; chỉ dùng cho đối chứng hoặc mở rộng ràng buộc phần cứng phi-SAT (`L04–L07`). Backend thực tế được liệt kê riêng bên dưới.
- **Backend I02–I05:** `I02` chạy `Z3_MILP_FALLBACK` trong `cgra_a_wave4_stage6.py`, với đối chứng native riêng `scipy.optimize.milp` 1.18.1 trong `v3_targeted_studies.csv`; `I03` chạy Python `solve_cp_backtracking` và không có Z3 fallback; `I04` chạy `Z3_PB_CP_FALLBACK` trong `cgra_a_wave4_stage6.py`, với đối chứng native riêng `ortools.sat.python.cp_model` 10.0.0rc1; `I05` dùng `PYSAT_CARDENC`.
- **R9/G05 targeted comparison — INCONCLUSIVE:** trên `5nodes_fanout_1x2_r0`, cả `g05_on` lẫn `g05_off` đều `SEARCH_LIMIT_REACHED` với **244 RA calls / 244 cuts**. Kết quả này không chứng minh speedup hay lợi ích runtime cho R9; giữ `SAFE_FALLBACK_TO_G05`.
- **`J01–J03` (Heuristic thuần):** không có khả năng chứng minh tối ưu (`II_MIN`), chỉ phù hợp làm cận trên (`J12` warm bound) khi được chứng nhận là hợp lệ.

## 4. Adaptive RecMII — bằng chứng trên 7 lớp đồ thị

`tables/v3_targeted_studies.csv` so sánh bộ liệt kê chu trình (`cycles`) với relaxation (`relaxation`). RecMII trùng khớp ở cả 7 fixture; bảng nêu đầy đủ cấu trúc và thời gian để tránh suy rộng từ riêng đồ thị dày.

| Lớp đồ thị | V | E | RecMII (cả hai) | `cycles` (s) | `relaxation` (s) | `cycles` / `relaxation` |
|---|---:|---:|---:|---:|---:|---:|
| `sparse_20` | 20 | 21 | 4 | 0.000053 | 0.000076 | 0.70× |
| `dense_8` | 8 | 56 | 1 | 0.012852 | 0.000059 | **217.8×** |
| `large_scc_12` | 12 | 14 | 12 | 0.000056 | 0.000038 | 1.47× |
| `multi_scc_15` | 15 | 17 | 4 | 0.000032 | 0.000032 | 1.00× |
| `parallel_edges_4` | 4 | 6 | 3 | 0.000014 | 0.000007 | 2.00× |
| `self_loops_4` | 4 | 5 | 4 | 0.000010 | 0.000006 | 1.67× |
| `zero_dist_cycle_guard` | 3 | 3 | 3 | 0.000007 | 0.000004 | 1.75× |

**Kết luận:** RecMII tương đương trên 7 fixture mục tiêu, với lợi thế rõ nhất ở `dense_8` (0.000059s so với 0.012852s, khoảng 218×). Fixture nhỏ cho kết quả hỗn hợp và đây là microbenchmark, chưa phải bằng chứng tăng tốc end-to-end. Relaxation phù hợp làm bộ tính RecMII nhanh, còn đối chứng chu trình vẫn hữu ích để kiểm tra tính đúng.

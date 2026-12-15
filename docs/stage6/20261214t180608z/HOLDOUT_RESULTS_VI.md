# Kết quả đánh giá Holdout ngoài tập thiết kế (`HOLDOUT_RESULTS_VI`)

- **Nguồn dữ liệu:** [raw/v3-suite/v3_cgra_suite_results.json](raw/v3-suite/v3_cgra_suite_results.json) (đo trên `cgra`, cgroup v2 `MemoryMax=8192M`, `swap=0`, `CPU 0`, timeout `60s`).
- **Chính sách đóng băng (§10.3):** `cegar_lit_threshold = 2_500_000` và toàn bộ quy tắc `select_v3_policy` được đóng băng **trước khi** chạy holdout; không dùng tên benchmark làm điều kiện rẽ nhánh.
- **Tập 6 DFG Holdout chưa từng dùng để tinh chỉnh:**
  1. `holdout_sparse_14`: đồ thị thưa 14 nút, 2 chu trình hồi quy, `4x4`, `R=4`.
  2. `holdout_dense_rec_10`: đồ thị hồi quy dày 10 nút, `4x4`, `R=4`.
  3. `holdout_high_ra_8`: áp lực thanh ghi cao (`2x2`, `R=1`).
  4. `holdout_long_pres_14`: khoảng bảo toàn dài 14 nút, `4x4`, `R=4`.
  5. `holdout_disconnected_12`: 2 thành phần rời rạc, `4x4`, `R=4`.
  6. `holdout_bottleneck_unsat_6`: nút thắt hồi quy 6 nút trên `2x2` (`max_ii=4`, vượt quá `RecMII`).

## Bảng so sánh đối chứng trên `cgra` (cgroup v2)

| Bài Holdout | `v3_adaptive` (Wall / RAM / II) | `v2_all_like` (Wall / RAM / II) | `v2_cegar_like` (Wall / RAM / II) | Validator |
|---|---|---|---|---|
| `holdout_sparse_14` | `0.1081s` / `16.35 MiB` / `II=4` | `0.1063s` / `16.28 MiB` / `II=4` | `0.0443s` / `13.37 MiB` / `II=4` | `True` (3/3) |
| `holdout_dense_rec_10` | `0.0150s` / `11.12 MiB` / `II=3` | `0.0151s` / `11.20 MiB` / `II=3` | `0.0116s` / `11.12 MiB` / `II=3` | `True` (3/3) |
| `holdout_high_ra_8` (`R=1`) | `0.0028s` / `10.44 MiB` / `II=4` | `0.0028s` / `10.45 MiB` / `II=4` | `0.0031s` / `10.44 MiB` / `II=4` | `True` (3/3) |
| `holdout_long_pres_14` | `0.1016s` / `14.06 MiB` / `II=5` | `0.1012s` / `13.97 MiB` / `II=5` | `0.0785s` / `13.83 MiB` / `II=5` | `True` (3/3) |
| `holdout_disconnected_12` | `0.0273s` / `11.95 MiB` / `II=3` | `0.0269s` / `11.95 MiB` / `II=3` | `0.0155s` / `11.45 MiB` / `II=3` | `True` (3/3) |
| `holdout_bottleneck_unsat_6` | `0.0001s` / `10.27 MiB` / `SEARCH_LIMIT` | `0.0002s` / `10.27 MiB` / `SEARCH_LIMIT` | `0.0002s` / `10.20 MiB` / `SEARCH_LIMIT` | `N/A` |

## Kết luận Holdout

- `v3_adaptive` giải đúng **5/5** ca khả thi (`validator_ok=True`, đồng nhất `II` tối ưu) và trả về đúng `SEARCH_LIMIT_REACHED` ở `holdout_bottleneck_unsat_6` (không biến giới hạn II thành UNSAT giả).
- Trên các bài holdout 8–14 nút, chi phí chọn chính sách của `v3_adaptive` gần như bằng 0 (`<= 2 ms` chênh lệch so với `v2_all_like`, đỉnh RAM `10.4–16.4 MiB`).

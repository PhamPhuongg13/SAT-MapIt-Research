# Kết quả đánh giá khả năng mở rộng (`SCALABILITY_RESULTS_VI`)

- **Nguồn dữ liệu:** [raw/v3-suite/v3_cgra_suite_results.json](raw/v3-suite/v3_cgra_suite_results.json) (đo trên `cgra`, Linux cgroup v2 `MemoryMax=8192M`, `swap=0`, `CPU 0`, giới hạn `60s/lượt`).
- **Trục mở rộng:** Số nút DFG tăng từ `8 -> 12 -> 16 -> 20 -> 24` trên lưới `4x4` torus, mô hình `A1 R=4`, `max_ii=12`.

| Số nút | `v3_adaptive` | `v2_all_like` | `v2_cegar_like` | Nhận xét |
|---:|---|---|---|---|
| **8** | `PROVEN_FEASIBLE` (`II=6`, `0.034s`, `11.41 MiB`) | `PROVEN_FEASIBLE` (`II=6`, `0.034s`, `11.19 MiB`) | `PROVEN_FEASIBLE` (`II=6`, `0.054s`, `11.17 MiB`) | Cả 3 đều giải dưới 60 ms |
| **12** | `PROVEN_FEASIBLE` (`II=8`, `0.833s`, `21.86 MiB`) | `PROVEN_FEASIBLE` (`II=8`, `0.835s`, `21.98 MiB`) | `PROVEN_FEASIBLE` (`II=8`, `3.287s`, `19.72 MiB`) | `v3_adaptive` chọn eager nhanh gấp **3.9x** `v2_cegar_like` |
| **16** | `PROVEN_FEASIBLE` (`II=10`, `56.600s`, `66.27 MiB`) | `PROVEN_FEASIBLE` (`II=10`, `56.465s`, `67.98 MiB`) | **`TIMEOUT` (`60.0s`)** | `v2_cegar_like` chạm cutoff 60s ở các mức `II` bất khả thi trước `II=10` |
| **20** | `PROVEN_FEASIBLE` (`II=8`, `5.512s`, `31.33 MiB`) | `PROVEN_FEASIBLE` (`II=8`, `5.338s`, `31.52 MiB`) | `PROVEN_FEASIBLE` (`II=8`, `5.397s`, `31.14 MiB`) | Đỉnh RAM chỉ ~`31 MiB` |
| **24** | `TIMEOUT` (`60.0s`) | `TIMEOUT` (`60.0s`) | `TIMEOUT` (`60.0s`) | Cả 3 đều vượt ngưỡng `60s` trên đồ thị tổng hợp mật độ cao 24 nút |

## Kết luận Scalability

- **Lợi thế của `v3_adaptive` trước `v2_cegar_like`:** Tại mốc `16` nút (`II=10`), `v3_adaptive` giữ nhánh `eager_factorized` nên giải thành công trong `56.60s` (`66.27 MiB`), trong khi `v2_cegar_like` bị `TIMEOUT` ở `60s` do phải tinh chỉnh nhiều vòng CEGAR ở các mức `II < 10`.
- **Giới hạn trung thực:** Ở mốc `24` nút với ngưỡng `60s`, cả 3 biến thể đều `TIMEOUT` (không quy đổi `TIMEOUT` thành `UNSAT`).

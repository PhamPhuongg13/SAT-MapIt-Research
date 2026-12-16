# Pareto frontier theo workload

Không có frontier đa mục tiêu phổ quát nào được kết luận từ chiến dịch này. Một điểm chỉ được xem là nghiệm đo được khi `PROVEN_FEASIBLE` và `independent_validation=True`; runtime, II và bốn memory metrics phải được giữ như các trục riêng.

Ba đồ thị tái lập từ `MATCHED_BENCHMARK_RAW.jsonl` trong `figures/`: thời gian/peak process-tree memory, tỷ lệ completion đã validator/time median theo variant, và trạng thái theo pha. Scatter thời gian-memory dùng `process_tree_peak_mib`; không thay bằng worker RSS, cgroup peak hay tracemalloc. Điểm không proven vẫn hiển thị ở runtime chart nhưng không đại diện cho nghiệm.

Trong ablation, O6 và O6-Prog mỗi lần giải được bốn workload, cùng II với các đối chứng proven. Trên `sha11`, exact-temporal+O6 0.224s so với O6 1.051s; trên `long_pres_16`, 0.160s so với 0.252s; trên `high_fanout`, exact-temporal+O6 là UNKNOWN 0.169s trong khi O6 proven ở 0.157s; trên `scale_24`, exact-temporal+O6 UNKNOWN 0.216s, O6 proven 3.881s. Đây là một lượt/cell và frontier phụ thuộc lựa chọn workload.

Trong `main` ba lần lặp, O6/O6-Prog/adaptive lần lượt có completion 18/21, 18/21, 18/21; PAR-2 lần lượt 9.873, 9.954, 10.133 giây. Exact-temporal+O6 chỉ proven 9/21 và PAR-2 34.364 giây. Không có một cấu hình thắng đồng thời trên mọi workload/metric. Holdout chỉ có hai trial proven; không dùng nó để chọn frontier.

Nguồn: raw JSONL, `MATCHED_BENCHMARK_RESULTS.csv`, `WITNESS_VALIDATION_LEDGER.csv`, `figures/*.svg`. Mọi so sánh là mô tả thực nghiệm trên các lượt đã ghi.

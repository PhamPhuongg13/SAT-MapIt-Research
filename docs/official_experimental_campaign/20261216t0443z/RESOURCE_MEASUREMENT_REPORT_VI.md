# Báo cáo phép đo tài nguyên

Không gộp bốn metric: `worker_rss_mib`, `process_tree_peak_mib`, `cgroup_memory_peak_mib`, `python_tracemalloc_peak_mib`. Trên 187 trial raw, ba metric RSS/process/cgroup có 185 quan sát; tracemalloc có 160.

| Metric | Median MiB | Min MiB | Max MiB |
|---|---:|---:|---:|
| worker RSS | 34.3867 | 0.0000 | 275.9180 |
| process-tree peak | 43.9062 | 27.1289 | 275.9180 |
| cgroup peak | 35.3945 | 24.5312 | 274.0586 |
| Python tracemalloc peak | 4.2555 | 3.1604 | 27.4737 |

Các phân bố khác nhau do đo các phạm vi khác nhau. Không dùng tracemalloc như tổng RSS hoặc cgroup. Điểm worker RSS 0.0 được giữ nguyên vì đó là giá trị raw và không có căn cứ để sửa. Raw JSONL là nguồn từng dòng; `figures/runtime_vs_process_tree_peak.svg` chỉ vẽ metric process-tree peak trên trục Y.

Đối chiếu raw JSONL (`MATCHED_BENCHMARK_RAW.jsonl`) cho thấy **187/187 lượt** (bao gồm **15/15 lượt holdout**) đều ghi nhận `cpu0_affinity: "applied"` và `cgroup_8g: "applied"`, với 185/187 lượt có `cgroup_memory_peak_mib` khác null (2 lượt lease-timeout không hoàn tất worker). Trường `cgroup_8g_requested: 0` trong phần tóm tắt 15 lượt cuối của `VM_ENVIRONMENT_MANIFEST.json` là do bộ đếm cũ chỉ kiểm tra chuỗi `"requested"` thay vì `("requested", "applied")`; lỗi bộ đếm này đã được sửa trong `scripts/official_campaign_vm_runner.py` và đối chiếu lại trong `VM_ENVIRONMENT_MANIFEST.json`.

Nguồn: `MATCHED_BENCHMARK_RAW.jsonl`, `VM_ENVIRONMENT_MANIFEST.json`.

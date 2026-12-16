# Nghiên cứu khả năng mở rộng

Pha `scalability` có 12 trial trên hai workload 24-node: `long_preservation-24` và `high_fanout-24`, sáu variant/case. Đây không phải đường cong scaling theo nhiều kích thước. Trên long-preservation, O6/O6-Prog/adaptive/O9/O0 đều proven và validator True với II=8, lần lượt 3.630/3.647/5.979/6.088/20.283 giây. Exact-temporal+O6 trả UNKNOWN sau 2.571s. Trên high-fanout-24, exact temporal UNKNOWN sau 0.304s; O0/O6/O6-Prog/O9 đều `wall_timeout` gần 30s; adaptive ghi timeout `lease` sau 16.412s. Chỉ có một nghiệm proven trong workload đó ở các pha khác; không suy luận scalability tốt từ timeout.

Manifest ghi Linux 6.8.0-1077-gcp, x86_64, 8 CPU, policy một worker/CPU0/cgroup 8 GiB. Tuy nhiên, trong 15 holdout trials, CPU0 áp dụng 15/15 và cgroup 8 GiB được yêu cầu 0/15; từng isolation field của scalability xem trong raw JSONL. Số liệu này chỉ áp dụng workload/kích thước đã thử và bị giới hạn bởi các timeout.

Nguồn: raw JSONL, `VM_ENVIRONMENT_MANIFEST.json`, `LINUX_REGRESSION_RESULTS.json`.

# Báo cáo chứng nhận Minimum II

Trong raw trial set, 136/187 kết quả có status `PROVEN_FEASIBLE` và cờ `independent_validation=True`. Đây là bằng chứng trực tiếp cho feasibility/witness của các trial đó. Các outcome khác nhau được giữ riêng: 21 `UNKNOWN`, 3 `SEARCH_LIMIT_REACHED`, 25 wall timeout, 2 lease timeout.

Chứng nhận minimum-II chỉ áp dụng khi solver ghi `PROVEN_FEASIBLE` với II và validator độc lập chấp nhận witness. Một `UNKNOWN`, `SEARCH_LIMIT_REACHED` hoặc timeout không phải UNSAT, không chứng minh vô nghiệm, và không chứng nhận minimum. Bảng `WITNESS_VALIDATION_LEDGER.csv` có 136 hàng; từng trial giữ `witness_sha256`, validator exit/output. Raw JSONL ghi `validator_sha` trên các trial.

Không tái chạy validator trong gói phân tích này và không nâng kết quả sang claim correctness phổ quát. Pha Linux regression có SHA snapshot riêng `a4939765f023bff1c69df8c6eeb477e229b8eec5`: full regression ghi 1287 passed, 10 failed, 8 skipped, 98 subtests passed; bounded WP24 scaling timed out sau 60.063s; focused test target không tìm thấy file. Đây là regression evidence tách khỏi witness validation.

Nguồn: `WITNESS_VALIDATION_LEDGER.csv`, `MATCHED_BENCHMARK_RAW.jsonl`, `LINUX_REGRESSION_RESULTS.json`.

# So sánh baseline Original

`ORIGINAL_PROVENANCE.json` ghi Original SAT-MapIt tại commit `82c30993b087fb1b836f7e5d485bcc6db04b6fe7`; SAT-MapIt-Lite tại `65f042e4f1e8cf488b366cbc58a5daeea9a308f4`; trường `sha11_bench_exists` là false. Vì vậy cohort original có sáu trial trên `sha11`, nhưng không có benchmark sha11 thuộc upstream Original được xác nhận trong provenance. Đây là so sánh ngữ cảnh cùng input payload trong bộ campaign, không phải tái tạo benchmark chính thức upstream.

Cả sáu cấu hình original (O0, O6, O6-Prog, O9, adaptive, exact-temporal+O6) ghi `PROVEN_FEASIBLE`, II=8 và independent validation True. Wall time lần lượt là 5.187, 2.107, 2.044, 3.687, 0.482, 0.469 giây. Một trial/cấu hình không cho phép ước lượng biến thiên. Không có cấu hình skip_aware trong sáu dòng original.

VM evidence ghi execution SHA và validator SHA trên từng trial; không thay chúng bằng commit Original. Nguồn: `ORIGINAL_PROVENANCE.json`, raw JSONL và `MATCHED_BENCHMARK_RESULTS.csv`.

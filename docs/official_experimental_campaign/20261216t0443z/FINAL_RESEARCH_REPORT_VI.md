# Báo cáo nghiên cứu cuối — EXP-WP15 + EXP-WP16

## 22 điểm chính

1. **Mốc nguồn:** checkout ở nhánh `exp/wp15-16`, commit pin `bffb62952a1fd276ebdf9ac1b4eff886d7e099de`.
2. **Tập bằng chứng:** `docs/official_experimental_campaign/20261216t0443z/`, 187 trial Linux; không sửa raw evidence hay thư mục lịch sử bị khóa.
3. **Phân pha:** main 126, ablation 28, scalability 12, original 6, holdout 15.
4. **Trạng thái proven:** 136 trial `PROVEN_FEASIBLE`; tất cả 136 ghi `independent_validation=True`.
5. **UNKNOWN:** 21 trial; không được diễn giải thành infeasible.
6. **Search limit:** 3 trial `SEARCH_LIMIT_REACHED`, đều ở sparse recurrence-64 holdout; không chứng minh UNSAT.
7. **Wall timeout:** 25 trial có `timeout_reason=wall_timeout`; chúng là quan sát censored, không phải runtime hoàn tất.
8. **Lease timeout:** thêm 2 trial với `timeout_reason=lease`, tách khỏi wall timeout.
9. **PAR-2:** cutoff 30s; proven tính wall time thực tế, kết quả chưa proven chịu phạt 60s. Dùng để phản ánh không hoàn tất trong ngân sách.
10. **Main:** mỗi cấu hình chính có 21 trial; O6, O6-Prog, adaptive đạt 18/21 proven; exact-temporal+O6 đạt 9/21 và 12 UNKNOWN.
11. **Ablation:** bốn workload matched, một trial/cell. Temporal+O6 proven trên sha11 và long_pres_16, UNKNOWN trên high_fanout và scale_24.
12. **Tác dụng prepass:** nhanh hơn O6 trên hai workload proven (0.224 vs 1.051s; 0.160 vs 0.252s); không có ước lượng lặp để khái quát.
13. **Dispatch/skip-aware:** delta exact-only so với temporal+O6 gần 0–0.002s trong bốn lượt; không đủ để phân tách causal overhead đáng tin.
14. **Skip-aware/dev:** proven 4/4 ablation, cùng II với O6/adaptive; runtime đứng đầu tùy case chứ không nhất quán.
15. **Holdout:** 2/15 proven/validator; O6 và skip_aware mỗi cấu hình 1/5, exact-temporal+O6 0/5.
16. **Deferred:** 54 holdout trial chưa chạy (18 case × 3 cấu hình); không gán kết quả cho chúng.
17. **Scalability:** chỉ hai case 24-node; long-preservation hoàn tất với O6/O6-Prog/adaptive/O9/O0, high-fanout có bốn wall timeout và một lease timeout.
18. **Baseline Original:** provenance ghi commit `82c30993b087fb1b836f7e5d485bcc6db04b6fe7`; sha11 benchmark upstream không được xác nhận (`false`).
19. **Bộ nhớ:** worker RSS, process-tree peak, cgroup peak, Python tracemalloc là bốn đại lượng riêng; report n, median, min/max riêng.
20. **Regression:** snapshot SHA `a4939765f023bff1c69df8c6eeb477e229b8eec5`; full regression: 1287 passed, 10 failed, 8 skipped, 98 subtests passed; WP24 bounded test timed out sau 60.063s.
21. **Tái lập:** `scripts/generate_official_campaign_analysis.py` đọc trực tiếp raw JSONL, dựng ba SVG. Không khởi chạy VM.
22. **VM:** `VM_SHUTDOWN_REPORT.md` ghi cgra `TERMINATED`, xác minh tại `2026-12-16T06:39:04Z`.

## Kết luận

Evidence xác nhận 136 witness được validator chấp nhận trong các trial đã ghi; hiệu quả runtime của temporal prepass và portfolio phụ thuộc workload. Holdout có kết quả yếu và nhiều censoring, 54 trial hoãn; do đó không đủ cơ sở cho claim thắng phổ quát hoặc scalability tổng quát. Hồi quy Linux có 10 failure và cần được giữ rõ ràng bên cạnh benchmark/validator evidence.

## Tài liệu và nguồn

Xem `STATISTICAL_ANALYSIS_VI.md`, `PARETO_FRONTIER_VI.md`, `TEMPORAL_PREPASS_ABLATION_VI.md`, `SKIP_AWARE_PORTFOLIO_STUDY_VI.md`, `SCALABILITY_STUDY_VI.md`, `HOLDOUT_EVALUATION_VI.md`, `ORIGINAL_BASELINE_COMPARISON_VI.md`, `RESOURCE_MEASUREMENT_REPORT_VI.md`, `MINIMUM_II_CERTIFICATION_REPORT_VI.md` và `SCIENTIFIC_CLAIM_EVIDENCE_MATRIX.csv`. Mọi số liệu dẫn trực tiếp từ JSON/CSV/raw artifact cùng thư mục.

# Đánh giá holdout có giới hạn thời gian

Có 15 trial đã chạy: ba variant (O6, exact-temporal+O6, skip_aware) trên năm input, mỗi lượt giới hạn khoảng 30 giây. Kết quả: 2 `PROVEN_FEASIBLE` kèm independent validator, 3 `SEARCH_LIMIT_REACHED`, 3 `UNKNOWN`, 6 `wall_timeout`, 1 lease timeout. Cụ thể, O6 proven trên sparse recurrence-128 (II=128, 0.708s); skip_aware proven cùng II trên cùng input (0.789s). Cả ba trả SEARCH_LIMIT_REACHED ở sparse recurrence-64. Exact-temporal+O6 UNKNOWN ở sparse recurrence-128, dense dependency-64 và -96; wall timeout ở dense-128. Dense 64/96/128 có 6 wall timeouts trong O6/skip_aware/exact rows và một lease timeout skip_aware ở 128.

54 trial còn lại được hoãn: 18 case holdout chưa chạy × ba variant. Không ngoại suy kết quả sang các lượt hoãn. Holdout được đánh giá sau khóa cấu hình; báo cáo này chỉ ghi quan sát và không tuyên bố hiệu quả tổng quát.

Nguồn: `MATCHED_BENCHMARK_RAW.jsonl`, `EXPERIMENT_INPUT_MANIFEST.json`, `VM_SHUTDOWN_REPORT.md`.

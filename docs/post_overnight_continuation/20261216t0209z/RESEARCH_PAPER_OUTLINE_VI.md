# Dàn ý bài báo nghiên cứu (15 mục)

Mỗi mục gắn với claim ID trong `SCIENTIFIC_CLAIM_EVIDENCE_MATRIX.csv`; claim ID quyết định mức độ được phép kết luận.

1. **Tóm tắt** — đóng góp correctness và đánh giá oracle có giới hạn (C01–C07).
2. **Bối cảnh bài toán** — minimum-II mapping, witness A0/A1 và nguy cơ nhầm UNKNOWN với UNSAT (C03–C05).
3. **Mô hình và ký hiệu** — miền thời gian offset, horizon, mapping gấp và allocation witness (C02, C04).
4. **Nền tảng và provenance** — tách SHA checkout hiện hành khỏi SHA báo cáo continuation và overnight (C01–C07, C10–C11).
5. **Vấn đề correctness** — HIGH-01, HIGH-02 và các lỗi WP03/WP01/WP02 theo phạm vi đã ghi (C01–C05).
6. **Thiết kế thuật toán** — tìm kiếm II, xử lý UNKNOWN, metadata witness và giảm bound tuần tự (C03–C05).
7. **Oracle và phương pháp kiểm chứng** — 28 DFG × 5 cấu hình, oracle bounded, validator và giới hạn O19 (C06).
8. **Kết quả hồi quy** — số passed/failed/skipped/subtests và các nhóm lỗi; không diễn giải toàn bộ fail là bug mã (C07).
9. **Portfolio thích nghi** — feature, guard và dispatch trên bốn cấu trúc; một lượt local (C09, C12).
10. **CNF và độ phức tạp** — chia sẻ occupancy, bound bậc hai và vai trò của proxy; CNF không thay thế RAM (C15).
11. **Runtime và bộ nhớ** — bảng sha11 A1/R4 theo cohort Linux; runtime/RSS cùng validator (C10–C11).
12. **Kết quả âm và deferred** — O19 A1/R4, G05, incremental SAT, high-fanout và trường hợp thiếu dữ liệu (C10, C13–C15).
13. **Biên Pareto** — workload-specific frontier, điều kiện validator và không khái quát hóa (C10–C11).
14. **Hạn chế và khả năng tái lập** — khác SHA, một lần chạy, suite fail, validator scope, `215/215` chưa được xác minh, VM record-only (C06–C08, C12, C16).
15. **Kết luận và công việc tiếp theo** — tái lập trên môi trường Linux đã khóa, triage regression, benchmark matched lặp lại, đo RSS và mở rộng holdout (C07–C16).

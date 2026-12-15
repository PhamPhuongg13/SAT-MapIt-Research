# Đọc trước · Overnight 20261215t165621z

Chiến dịch đã sẵn sàng cho buổi review sáng. CORR-01 đã đóng, với **0/270** trial V2 bị ảnh hưởng. O6 là cải thiện đã xác minh trong tập đo. Trên Linux cgra, sha11 A0 giảm từ 0,779 xuống 0,365 s; scale_24 A1/R4 giảm từ 16,502 xuống 1,727 s (**9,55×**). Các hàng Linux A1 vẫn mang `validator_ok=false`; báo cáo ghi chẩn đoán về trường RA và yêu cầu xác thực lại. [Báo cáo 20 mục](OVERNIGHT_RESEARCH_REPORT_VI.md) · [JSON Linux](raw/overnight_cgra_confirm.json)

- [So sánh O0–O13 và biên Pareto](CANDIDATE_COMPARISON_VI.md)
- [Chứng minh, mã giả và ví dụ O4/O5/O6](COMPACT_FORMULATION_PROOF_VI.md)
- [Kết quả âm O1–O5](NEGATIVE_RESULTS_VI.md)
- [Checkpoint](CHECKPOINT.md), [chỉ mục bằng chứng](RAW_EVIDENCE_INDEX.csv) và [báo cáo trạng thái VM](VM_SHUTDOWN_REPORT.md)

Ưu tiên xác thực lại Linux A1 và lặp phép đo, sau đó đánh giá O6 cùng O11 theo thời gian và kích thước CNF. Giữ O8/O9 ở chế độ tùy chọn và đo O10 trên tải có áp lực thanh ghi trước khi chốt chính sách mặc định.

Tại thư mục chiến dịch, chạy `shasum -a 256 -c SHA256SUMS` để kiểm tra gói hồ sơ.

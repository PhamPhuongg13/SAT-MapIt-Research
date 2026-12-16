# Bắt đầu tại đây — CONT-WP18-20

## Trạng thái

Checkout hiện tại ở `e3e287991149494b3ba32c2d94dce64518eb870d`, nhánh `cont/wp18-20`. Hồ sơ continuation hiện có trong thư mục này ghi một số công việc trên SHA nguồn `3ed725e50ee6004586b3d5a70539e6e01a411377`; không gộp các SHA thành cùng một baseline. Hồ sơ overnight ghi campaign baseline `4b5c97774bc0a794ab2da6b1d12e24c8e00ca6d3`, nhánh campaign `agy/overnight-opt-20261215`.

## Đọc theo thứ tự

1. [FINAL_RESEARCH_REPORT_VI.md](FINAL_RESEARCH_REPORT_VI.md) — tổng hợp kết quả, giới hạn và việc còn lại.
2. [SCIENTIFIC_CLAIM_EVIDENCE_MATRIX.csv](SCIENTIFIC_CLAIM_EVIDENCE_MATRIX.csv) — claim, mức hỗ trợ và nguồn kiểm tra.
3. [RESEARCH_PAPER_OUTLINE_VI.md](RESEARCH_PAPER_OUTLINE_VI.md) — dàn ý bài báo 15 mục liên kết với claim ID.
4. [RESEARCH_REGISTRY.csv](RESEARCH_REGISTRY.csv) — O0–O35 và trạng thái các work package continuation.
5. [FINAL_CHECKPOINT.md](FINAL_CHECKPOINT.md) — trạng thái checkout, kiểm thử đã ghi nhận, rủi ro và VM.

## Cách đọc bằng chứng

Các con số chạy thử chỉ thuộc cohort và commit được ghi trong artifact nguồn. `PROVEN` dành cho chứng minh tương đương/đúng đắn hoặc kiểm chứng witness trong phạm vi nêu rõ; `EMPIRICALLY_SUPPORTED` chỉ nói kết quả được đo; `PARTIALLY_SUPPORTED` nêu giới hạn; `HYPOTHESIS` là suy luận cần thử nghiệm; `NEGATIVE_RESULT` giữ nguyên kết quả âm; `DEFERRED` chưa có bằng chứng triển khai/đánh giá. Một số liệu `215/215` không được tìm thấy trong hai thư mục nguồn đã cho nên không được trình bày như kết quả đã xác minh.

## Ranh giới vận hành

Thư mục `docs/overnight_optimization/20261215t165621z/` chỉ được dùng làm nguồn đọc. Không có VM nào được khởi chạy hoặc truy cập trong công việc này. Trạng thái `TERMINATED` là giá trị trong hồ sơ campaign; báo cáo tắt VM nói rõ không có xác nhận trực tiếp từ cloud trong các artifact được cung cấp.

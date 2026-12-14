# Xếp hạng Stage 6

**115/115 UNRANKED.** Chưa có lượt production đạt benchmark ghép cặp và bao phủ ma trận. Review B05 và D11/D12 xác nhận điều kiện đã nêu trong hồ sơ riêng. C03 có hai ca cục bộ có kết quả. L01–L03 có phản ví dụ đối với validator.

Quy tắc điểm cho sản xuất dùng II 20, thời gian 20, RAM 15, khả năng giải 15, correctness 15, novelty 10 và combinability 5. Điểm hiệu ứng từng trục là w·[0,5 + 0,5·clip(g/k, −1, 1)]. Với II, g là mức giảm tương đối và k = 0,25. Với thời gian và RAM, g là log₂(tỷ số V1/ứng viên) và k = 2. Dữ liệu thiếu để trống, giữ trọng số chưa quan sát. Runtime và RAM ở đây chỉ có pilot cục bộ nên chưa công bố điểm, Pareto hay phân tích nhạy cảm.

| Hướng | Bằng chứng hiện có | Câu hỏi còn mở |
|---|---|---|
| D12 | Phép chiếu độc lập và CNF nhỏ hơn trên hai ca dễ | Ảnh hưởng đến proof time và RAM trên ALL18 |
| C03 | Đối chiếu nhánh miền tại II và R cố định | Điều kiện chọn miền cho các ca khó |
| B05 | RecMII chính xác, hiệu ứng phụ thuộc mật độ | Có lợi ở phút đo đầu-cuối hay chỉ ở pha cận |
| D11 | Phép chiếu độc lập, số biến phụ thấp | Chi phí cặp cấm ở miền lớn |

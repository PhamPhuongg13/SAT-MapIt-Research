# Báo cáo nghiên cứu A2 thích nghi

## Kết quả

So sánh A2 raw với A2 budgeted (cap=3) trên 7 kernel tác giả: cả hai đều trả cùng II nghiệm và `PROVEN_FEASIBLE`. Một lần chạy mỗi cấu hình, timeout tổng 2 giây, RA timeout 1 giây. O6 thời gian tham chiếu nằm trong `results_wp04_06.json`.

| Kernel | Raw (s) | Budgeted (s) | Nhận xét |
|---|---:|---:|---|
| BitCount | 0.0067 | 0.0029 | Cả hai không phát sinh core để rút gọn |
| GSM | 0.3632 | 0.3966 | Tối thiểu core giảm spatial time, nhưng core-minimization tốn 0.2755 s; tổng chậm hơn |
| ReverseBits | 0.0080 | 0.0062 | Không có core |
| SHA1 | 0.0369 | 0.0772 | Chậm hơn; 0.0228 s nằm ở minimization |
| SHA2 | 0.3233 | 0.3133 | Gần ngang; không có core |
| StringSearch | 0.0273 | 0.0264 | Gần ngang; không có core |
| sqrt | 0.0079 | 0.0081 | Gần ngang; không có core |

Selective minimization không tạo lợi ích tổng thể ổn định. Chỉ GSM giảm spatial time đáng kể, nhưng bước minimization làm tổng runtime nhỉnh hơn raw. SHA1 cũng chậm hơn khoảng 2.1×. Không thấy lý do để bật budgeted mặc định dựa trên cohort nhỏ này.

`o6_a2_b` dùng cùng core A2 và fanout capacity pruning tích hợp. Bộ đếm `fanout_capacity_prunes` bằng 0 trên cả 7 kernel, nên composition này không đổi các kết quả trên cohort. Solver master/spatial được khởi tạo lại trong vòng lặp mỗi II; do đó các learned cuts chỉ ràng buộc II hiện tại. Histogram `raw_core_sizes`/`nogood_sizes` là histogram độ dài core, không phải chỉ số II, và không được diễn giải như cut xuyên II.

## Giới hạn

Các phép đo là một lần chạy trên author kernels; không đủ để khẳng định lợi ích nhỏ vài mili giây. Chưa có kết quả matched cho các stress graph lớn vì lượt canonical bị dừng ở `high_fanout-24`. Tests vẫn kiểm tra tương đương bounded oracle ở đồ thị nhỏ và fallback chính xác tại cùng II khi A2 hết ngân sách.

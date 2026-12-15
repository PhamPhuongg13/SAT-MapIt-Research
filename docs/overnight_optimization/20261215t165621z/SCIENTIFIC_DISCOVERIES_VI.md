# Phát hiện khoa học Wave E1

## Vì sao O6 vượt các biến thể preservation đã đo

O6 giữ ý tưởng ngưỡng thời gian nhưng nén ngưỡng theo các giá trị thực sự có trong miền. Điều này tránh cả hai cực: khai triển ràng buộc preservation trên từng cặp placement lẫn cấp phát một ngưỡng cho mọi thời điểm trong chân trời. Trên scale_24 A1/R4, xác nhận Linux cho O6 1,713 s; O14-D 7,043 s; O15 6,534 s; O9 9,166 s; O0 16,393 s. Tất cả cho II=9 và đều qua validator. Ở benchmark macOS khác, O14-D=29,409 s so với O6=6,026 s; O15=4,190 s so với O6=1,188 s; O16 riêng timeout ở 60 s. Những lượt O14-A/B/C cũng timeout trên scale_24. Đây là bằng chứng trên cohort hiện có, không phải định luật cho mọi đồ thị.

Khác biệt quan trọng là O14-D cải thiện O0 đáng kể trên scale_24 nhưng occupancy theo pha vẫn tốn hơn các ngưỡng nén miền của O6. O15 gom các khoảng ghi kế tiếp dùng chung, song các nghĩa vụ producer/consumer và prefix làm chi phí còn cao; O16 gom thêm theo producer nhưng phép đo riêng gặp timeout. O9 refinement có thể có lợi ở trường hợp nhỏ hoặc cụ thể (Linux long_pres_16: 0,026 s so với O6 0,036 s), nhưng không giữ lợi thế khi scale lên. Vì thế O6 hiện là điểm tham chiếu mạnh cho cohort tổng thể, còn O9/O14/O15 có thể phù hợp với cấu trúc đầu vào khác.

## CORR-01

Đối chiếu CORR-01 ghi nhận 0/270 trial V2 lưu trữ bị ảnh hưởng. Kết quả này đóng vấn đề về phạm vi đã kiểm tra; nó không tự thay thế kiểm chứng độc lập cho mọi mã hóa mới. Xác nhận Linux Wave E1 hiện có thêm 20/20 hàng `PROVEN_FEASIBLE` và 20/20 `validator_ok=true`, bao gồm A1/R4. Các số đo đó xác nhận các lịch khả thi và validator cho cohort, không tự chứng minh tối ưu ngoài minimum-II đã báo.

## Biên Pareto và quyết định còn mở

Chưa nên đóng băng một biến thể thắng duy nhất. Trong cohort O7/O11 cũ, mục tiêu thời gian và clause tạo frontier khác nhau theo bài: O6/O7/O11 cùng nằm trên frontier sha11; O6 và O11 trên scale_24; O11 dẫn long_pres_16 ở lượt đó. Wave E1 bổ sung thời gian Linux và các phép đo macOS có cấu hình/đầu vào khác; chỉ so sánh trực tiếp trong cùng cohort, cùng nền tảng, cùng II và cùng mục tiêu. O6 hiện dẫn wall time scale_24 trong các biến thể so sánh được, O9 dẫn long_pres_16 Linux, O17 cho cấu trúc sparse nhỏ hơn đáng kể so với unary, còn O24/O27 là khả năng lọc và kiểm toán chưa tích hợp rộng. RAM, biến động giữa lần chạy, hiệu năng trên challenge lớn và trade-off theo loại đồ thị vẫn cần số liệu riêng trước khi chốt chính sách mặc định.

Nguồn: [Linux confirmation](raw/extended_cgra_confirm.json), [O14](tables/o14_phase_bench.json), [O15/O16](tables/o15_o16_bench.json), [O17/O24/O27](tables/o17_o24_o27_bench.json), [frontier O0–O13](CANDIDATE_COMPARISON_VI.md), [CORR-01](CORRECTNESS_REGISTER.csv).

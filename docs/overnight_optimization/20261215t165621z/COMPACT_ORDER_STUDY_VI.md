# O17, O24 và O27 · Nghiên cứu mã hóa compact

## Kết quả O17

Thử nghiệm dùng miền thưa trong chân trời 128 và 512 chu kỳ, với 8 và 16 giá trị hợp lệ. O6 là mốc ngưỡng nén theo các giá trị miền. Mã hóa unary dùng một ngưỡng cho từng ranh giới nguyên trong chân trời; mã hóa binary dùng bit hạng miền cùng các ngưỡng suy ra để giữ giao diện so sánh.

| Chân trời | Giá trị miền | Mã hóa | Mệnh đề thứ tự | Biến phụ |
|---:|---:|---|---:|---:|
| 128 | 8 | O6-compressed | 62 | 7 |
| 128 | 8 | Unary | 1,142 | 127 |
| 128 | 8 | Binary | 87 | 10 |
| 512 | 16 | O6-compressed | 254 | 15 |
| 512 | 16 | Unary | 8,686 | 511 |
| 512 | 16 | Binary | 319 | 19 |

Các số đo chi tiết và thời gian dựng CNF nằm trong [JSON benchmark](tables/o17_o24_o27_bench.json). Đây là microbenchmark dựng mệnh đề, không phải phép đo tìm kiếm end-to-end. Unary tăng theo độ rộng chân trời; binary giảm biến ngưỡng nhưng thêm ràng buộc mã hạng. O6 và O17-compressed dùng cùng cấu trúc ngưỡng theo miền; chưa có cơ sở để tuyên bố O17 nhanh hơn O6.

## O24 · Áp lực thanh ghi tuần hoàn

Với R thanh ghi tường minh và một IR, tại mỗi PE/chu kỳ không thể có hơn R+1 giá trị sống đồng thời. Bộ lọc tạo mệnh đề cấm cho từng tập R+2 live range cùng phủ chu kỳ strict-interior. Tập chu kỳ được tính modulo II nên xử lý khoảng sống quấn vòng. Đây là điều kiện cần: mệnh đề có thể bỏ một lịch hợp lệ không; lịch bị cấm bởi áp lực đồng thời vượt sức chứa sẽ không thể cấp phát trong mô hình trừu tượng.

Bảng `o24_circular_pressure` trong JSON báo số mệnh đề trên các trường hợp giao nhau tổng hợp. Bảng `o24_ra0_ra1_reference` trích nguyên các lượt RA-0/RA-1 R=0/1 đã chạy trong O10, để đối chiếu số lần SAT/RA/cắt. Các lượt O10 là dữ liệu tham chiếu, không phải so sánh thời gian trực tiếp với bộ lọc O24; O24 hiện là hàm sinh mệnh đề độc lập và chưa được nối vào vòng tìm kiếm sản phẩm.

## O27 · Sổ chứng nhận UNSAT

Mỗi mục ghi SHA-256 ổn định của CNF có thứ tự và giả thiết truy vấn. Bộ kiểm tra tái dựng cùng công thức, xác minh digest, rồi phát lại giả thiết qua SAT solver; khi `python-sat` không có mặt, dùng DPLL chính xác. Ledger hiện có một truy vấn Tier-0 nhỏ để kiểm thử định dạng và phát lại. Đây là chứng nhận dựa trên solver và tái lập công thức, không phải DRAT proof độc lập.

WP17 thêm ledger riêng với trace CaDiCaL153/195 được kiểm tra độc lập bằng RUP cho hai ca CNF tài nguyên tổng hợp. Các trace đó được gắn `verified-rup`; chứng nhận từ solver không xuất trace vẫn gắn `solver-replay` và không được xem là proof.

Chạy `python3 docs/overnight_optimization/20261215t165621z/tables/run_o17_o24_o27_bench.py` để tạo lại JSON và ledger. Kiểm thử mục tiêu nằm trong `tests/minimum_ii/test_overnight_o17_o24_o27.py`.

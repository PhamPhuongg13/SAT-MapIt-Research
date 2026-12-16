# Giao thức thí nghiệm Linux (thiết kế)

Tài liệu này mô tả cách chạy trên Linux; không khởi chạy hoặc truy cập máy ảo.

## Khóa đầu vào

- Checkout đúng commit được ghi trong báo cáo và lưu `git status --short`.
- Đọc manifest V2 bất biến; kiểm tra SHA256 của input trước khi chạy.
- Ghi phiên bản Python, solver SAT, dependency, kiến trúc, II/R, seed và lệnh đầy đủ.
- Mỗi worker chỉ xử lý một trường hợp; chạy dev, val, holdout tách biệt. Ghi cấu hình timeout và số worker trước khi bắt đầu.

## Thu thập số liệu

`src/cgra_repro_runner.py` ghi commit, checksum, phiên bản, wall time, inner time do worker báo cáo, exit status, lớp timeout và RSS worker lấy mẫu. Cgroup peak để `null` khi không đọc được số liệu đáng tin cậy. Không suy diễn giá trị thiếu. Worker nên xuất JSON trên stdout với `inner_time_seconds`, `witness_artifact` và `independent_validation` khi có.

Timeout được phân loại `wall` khi runner kết thúc worker do hết hạn, còn lại `none`; exit status vẫn được lưu riêng. Lưu stdout, stderr, witness và JSON record cùng nhau. Witness cần được kiểm tra bằng validator độc lập trước khi gắn nhãn feasible.

## Quy trình báo cáo

1. Chạy từng split theo thứ tự dev, val, holdout với cùng giới hạn tài nguyên.
2. Không gộp timeout hoặc lỗi worker vào kết quả UNSAT.
3. Báo cáo số lần chạy, timeout, exit status, wall/inner time và RSS theo nhóm, cỡ đồ thị và R.
4. Ghi rõ số liệu môi trường không khả dụng là null; không dùng kết quả holdout để chọn cấu hình.
5. Lưu lệnh, record JSON, input checksum và validator cùng artifact thí nghiệm.

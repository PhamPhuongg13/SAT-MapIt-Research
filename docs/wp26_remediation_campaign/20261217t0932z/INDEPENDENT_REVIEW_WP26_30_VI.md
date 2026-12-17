# Review độc lập WP26–WP30

## Verdict: `CHANGES_REQUIRED`

### Phát hiện cần sửa

1. **WP26 — profiler WP16 không dừng ở RA chưa xác định.** Trong [profile_wp16_causal.py](/tmp/wp26_review/scripts/profile_wp16_causal.py:98), `RA_TIMEOUT` và `RA_UNKNOWN` thoát vòng SAT của II hiện tại, nhưng điều kiện sau đó chỉ dừng vòng II với `SAT_RA_FEASIBLE` hoặc `TIMEOUT` (dòng 121). Vì vậy profiler tiếp tục II cao hơn và tổng hợp `RA_TIMEOUT`/`RA_UNKNOWN` vào `o6_lower_ii_unsat_s` (dòng 148). Đây có thể ghi nhầm thời gian unresolved thành bằng chứng lower-II không khả thi, trái với mô tả WP26. Cần dừng toàn bộ phép thử ở hai trạng thái này và loại chúng khỏi thống kê UNSAT; chạy lại profiler và cập nhật báo cáo/dữ liệu phụ thuộc.

2. **WP30 — chưa đủ provenance để tái kiểm chứng 135 lượt.** Manifest có 135 tên trial, SHA256 witness, stdout validator và cờ pass, nhưng `variant` đều `null`; không có witness được đóng gói trong thư mục campaign, hash input/topology, validator/version/command hay bằng chứng replay theo từng trial. Do đó số đếm `135/135` nhất quán nội bộ, nhưng tuyên bố replay độc lập và nguồn gốc Linux chưa kiểm chứng được từ artifact được cung cấp. Bổ sung manifest tái lập được hoặc hạ nhãn kết quả xuống chưa xác minh.

### Các phần đã đối chiếu

- **WP26:** loader đọc `architecture.connections`; hash topology chuẩn hóa; kiểm tra sao II=3 trên 2×2 và II=2 trên 4×4; giữ `R=0`; Direction I tính lại horizon/folded mapping và RA trên mapping cuối; Direction H có công thức đếm encoding. Phần lớn regression tương ứng có mặt.
- **WP27:** chứng minh fanout là cận dưới an toàn: giữ ràng buộc topology, thời gian/độ trễ, preservation theo cửa sổ ghi đè chung và ghép các ô PE-cycle phân biệt; bỏ node khác chỉ nới lỏng. Consumer cùng PE được xử lý; II=1 không sinh ứng viên cùng PE vì điều kiện `delta < II`. Raw results có 37 witness hợp lệ, 5 timeout; không thấy tuyên bố timeout là nghiệm.
- **WP28:** H2 thêm đúng kênh `y ↔ OR(x)` và giữ nguyên biến/ràng buộc placement nền, nên projection SAT chính xác và witness không đổi. Đây chưa phải quotient giảm biến chính; helper lift chỉ dùng được với occupancy hợp lệ. Báo cáo thận trọng về hiệu năng và nêu đúng giới hạn phép đo so SB-Twin.
- **WP29:** 100/100 trial có status phân loại; 56 nghiệm đều được validator độc lập chấp nhận, 0 witness sai; dữ liệu giữ input hash, topology hash, witness hash và provenance. Các tỷ lệ tóm tắt khớp raw results. Timeout/runner errors được phân biệt.

### Kiểm tra

`python3 -m pytest -q -p no:cacheprovider tests/minimum_ii/test_mr_*.py tests/minimum_ii/test_night_*.py tests/minimum_ii/test_exp_wp02_a1_runner.py` — **64 passed**. Lệnh `pytest` trực tiếp không có trên PATH.

Chưa chấp thuận sang giai đoạn tiếp theo cho tới khi khắc phục lỗi phân loại profiler và hoàn thiện provenance WP30.

# EXP-WP01 — Oracle preflight độc lập cuối cùng

**Revision nền:** `e5790e904c834f1fe1aaeaf8fdba0afbcc508d85` (`exp/wp01`)  
**Phạm vi:** `src/cgra_bounded_oracle.py` và kiểm thử preflight/recovery.

## Kết quả

Đã sửa ba vấn đề của oracle: iterator bị tiêu thụ giữa các lần thử II; miền thời gian hữu hạn bỏ sót pha tuyệt đối của root; và ngân sách không tính bước tiền xử lý/không có hạn chót thời gian. Oracle trả `BOUNDED_UNRESOLVED` khi hết ngân sách phép tính hoặc thời gian, không kết luận UNSAT trong các trường hợp bị dừng.

## Chứng minh miền thời gian hữu hạn

Với cạnh `u -> v` có khoảng cách vòng lặp `d` và II là `I`, độ trễ hợp lệ thỏa:

`1 <= t_v + d I - t_u <= I`.

Do đó sai khác thời gian bị chặn:

`1 - d I <= t_v - t_u <= (1 - d) I`.

Mỗi cận trên được biểu diễn bằng cạnh của bài toán sai khác. Trong một weakly connected component, shortest path từ root tới `v` cho cận trên của `t_v - t_root`; shortest path ngược chiều cho cận dưới. Bellman–Ford tìm các cận này trong thời gian đa thức. Chu trình âm chứng minh các ràng buộc không thể đồng thời thỏa mãn.

Có thể cộng hoặc trừ bội số nguyên của `I` cho mọi thời điểm trong cùng component mà không đổi độ trễ của cạnh. Phép dịch cũng giữ nguyên pha modulo `I`. Vì vậy chọn được đại diện với root trong `[0, I-1]`. Nếu sai khác của node `v` nằm trong `[L_v, U_v]`, miền tuyệt đối đầy đủ của node đó là `[L_v, I-1+U_v]`; miền root là `[0, I-1]`. Cách này giữ lại trường hợp root pha 1, II=2, cạnh khoảng cách 0 và đích ở thời điểm 3 (độ trễ 2), vốn bị miền cũ `[1,2]` bỏ sót.

Các component được dựng riêng để tính bounds, nhưng phép tìm kiếm gán thời gian/PE chạy chung. Vì thế occupancy modulo trên cùng PE giữa các component được kiểm tra chung. Kiểm tra register cũng gom các live range theo PE trên toàn mapping và xét giao nhau tuần hoàn; dịch cả component theo bội số II giữ nguyên giao nhau và kết quả tô màu. Kiểm thử mới bao gồm component rời nhau tranh chỗ PE và hai live range ở cùng PE cần hai register.

## Phản ví dụ và sửa iterator

Với `minimum_ii_oracle(iter((0, 1, 2)), iter(()), {0: set()})`, có một PE và ba node độc lập nên II nhỏ nhất là 3. Trước sửa, lần thử II=1 tiêu thụ iterator; lần II=2 nhìn thấy danh sách node rỗng và trả nhầm 2. Hàm nay materialize nodes và edges đúng một lần trước vòng lặp. Test bao phủ tuple, list và iterator.

## Ngân sách và deadline

Một bộ đếm chung trong mỗi lần kiểm tra II tính cả các bước relaxation/kiểm tra chu trình của tiền xử lý, các candidate assignment và kiểm tra cạnh. Tiền xử lý dùng Bellman–Ford trên đồ thị sai khác thay cho liệt kê đường đi đơn có thể tăng theo hàm mũ. Hạn chót dùng đồng hồ monotonic và được chia sẻ qua toàn bộ vòng lặp II của `minimum_ii_oracle`. Khi chạm một trong hai giới hạn, kết quả là `BOUNDED_UNRESOLVED`; chỉ trả UNSAT sau khi đã hoàn tất chứng minh tìm kiếm cho II tương ứng.

## Kiểm thử

Lệnh chạy bằng Python được chỉ định:

```text
/Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python -m pytest -q tests/minimum_ii/test_exp_wp01_oracle_preflight.py tests/minimum_ii/test_recovery_wp01_oracle_absolute_time.py tests/minimum_ii/test_recovery_*.py
```

Kết quả: **31 passed**. Bộ này gồm kiểm thử preflight mới, absolute-time recovery và toàn bộ `test_recovery_*.py` hiện có tại thời điểm chạy.

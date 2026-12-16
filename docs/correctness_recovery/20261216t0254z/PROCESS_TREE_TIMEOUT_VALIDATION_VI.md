# Xác nhận timeout cứng cho process tree

Runner tạo session riêng cho worker bằng `start_new_session=True` (tương đương `setsid`). Khi hết hạn wall clock, runner gửi `SIGTERM` tới process group, chờ tối đa 150 ms rồi gửi `SIGKILL`; sau đó thu dọn process và đóng stdout/stderr. Vì vậy tiến trình con hoặc cháu giữ pipe mở cũng bị kết thúc cùng nhóm, thay vì giữ `communicate()` chờ EOF vô hạn.

Bài kiểm tra `test_process_tree_timeout_kills_grandchild_and_closes_pipes` khởi chạy worker cùng cháu tiến trình cố tình bỏ qua `SIGTERM`, giữ stdout mở và chạy lâu. Kiểm tra xác nhận timeout được phân loại là wall timeout, thời gian tổng nằm trong hạn mức cùng grace ngắn, và PID cháu không còn chạy sau khi runner trả về.

Giới hạn được ghi nhận: tiến trình tự tách session hoặc chuyển sang process group khác không thuộc nhóm runner và không thể bị dọn bằng `killpg` của nhóm ban đầu. Bài kiểm tra bao phủ tiến trình con/cháu thông thường kế thừa session.

# Trạng thái VM khi kết thúc Stage 6

**VM cgra đã tắt. Compute Engine trả TERMINATED.**

Instance ID 3830561019432142323, project project-91efc1a9-daf9-4db1-89e, zone us-central1-b.

Controller kiểm quyền get/start/stop rồi khởi động cgra lúc 01:27:39 ICT ngày 15/12 cho kiểm tra hạ tầng. Watchdog chạy tách khỏi phiên Codex, có cutoff 01:52:25 ICT. Compute Engine ghi yêu cầu stop bắt đầu lúc 01:56:16 ICT, hoàn tất lúc 01:57:07 ICT. Watchdog ghi TERMINATED lúc 01:57:16 ICT. Stop thực tế bắt đầu trễ khoảng 3 phút 51 giây so với cutoff nội bộ và hoàn tất trước deadline 08:00 ICT. Chưa xác định nguyên nhân độ trễ và chưa đánh giá watchdog cho production.

Sau deadline, đã đọc lại đúng instance và thấy TERMINATED. Không khởi động lại. [Trạng thái API](resume/raw/vm-final.json) · [Giờ xác minh UTC](resume/raw/vm-final-checked-utc.txt) · [Thao tác stop](resume/raw/vm-stop-operation.json) · [Log watchdog](resume/raw/integration-lease.log)

Dữ liệu và log Linux giữ trên đĩa persistent theo [ghi nhận batch](resume/RESULTS_VI.md). Evidence đã thu cục bộ nằm trong resume/raw và được ghim bằng [SHA256SUMS](SHA256SUMS).

## Các lần bật ngắn sau khi mở lại Stage 6

Lần thu hồi dữ liệu và replay 19cfad1 được dừng qua API. Lần replay dc61351 kết thúc bằng thử nghiệm timer one-shot gọi poweroff trong guest. Compute Engine trả TERMINATED lúc 11:41:46 ICT, trước mốc controller 11:43:12 ICT. Không có unit Stage 6 hoạt động khi dừng. [Lần dừng qua API](reopen/raw/vm-status.json) · [Lần dừng từ guest](reopen/raw/vm-guest-timer-status.json) · [Giờ xác minh UTC](reopen/raw/vm-guest-timer-status.checked-utc)

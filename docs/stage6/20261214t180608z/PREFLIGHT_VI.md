# Preflight Stage 6

Bắt đầu khoảng 01:06 ICT ngày 15/12/2026, tương ứng 18:06 UTC ngày 14/12. Deadline 08:00 ICT, tương ứng 01:00 UTC ngày 15/12. Cửa sổ dự phòng bắt đầu 07:30 ICT.

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| Git | PASS | Fetch, xác minh đủ 7 SHA, dry-run push rồi push nhánh riêng. Worktree V1 Stage 4 đã có. Diff src, tests và requirements Stage 4 với mốc tích hợp ban đầu trống. |
| Môi trường | PASS cục bộ | pip freeze, pip check, pytest 9.2.0. Bộ test lịch sử yêu cầu Original 82c30993, còn fixture assembly dùng Original 4c2b0945. Lần đầu chạy regression bằng 4c2b0945 có 13 ca fail. Sau khi dùng đúng pin lịch sử, 256 ca pass. Hai log được lưu. |
| Codex | PASS | CLI 0.172.0 trả STAGE6_EXEC_READY từ phiên ephemeral. Quota khả dụng UNKNOWN. Reviewer độc lập chạy oracle riêng cho B05 và D11/D12. |
| Work | Chưa sử dụng | Kết quả thử nghiệm và tài liệu đều tạo cục bộ, phiên này chưa thử kết nối Work. |
| SSH | FAIL | Lệnh batch từ Mac tới alias cgra timeout. Host-key policy giữ nguyên. |
| Compute Engine | PASS đọc trạng thái | API xác nhận đúng instance cgra ID 3830561019432142323 và TERMINATED. SDK di động có sẵn và thông tin xác thực hiện hành. |
| G0 chạy VM | Chưa đạt | Phiên này chưa xác minh OS/cgroup/affinity, chưa kiểm thử watchdog shutdown độc lập. Dừng VM lần trước đã có bằng chứng lịch sử. |
| G5 production | Chưa đạt | Chưa có release runner đã duyệt. Hồ sơ Stage 5 ghi dispatcher thiếu cgroup delegation. Suite supervisor tại chỗ có 45 pass và 2 fail vì macOS thiếu /proc/self/cgroup. Xem raw/supervisor-local.log. |

NEEDS_OWNER_NOW không có bước đăng nhập hoặc UI cấp quyền đang chờ. Quyền stop mới chưa được thử bằng thao tác thay đổi trạng thái. Thiếu readiness của VM và release production khiến phép đo giữ ở mức cục bộ.

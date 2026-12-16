# Kế hoạch benchmark Linux trên VM cgra · Chờ chủ sở hữu phê duyệt

## Phạm vi đề nghị

Dùng VM `cgra` để so sánh O6 và các cấu hình được chọn trong báo cáo cuối. Gói BT-WP05 là nguồn mã và dữ liệu đề nghị. Chủ sở hữu duyệt máy, khung thời gian, giới hạn chi phí và quyền dùng holdout trước khi bắt đầu. Kế hoạch này chưa được thực thi.

## Cấu hình và trình tự

1. Xác minh bundle, commit, SHA-256 các artifact và hash manifest V3. Ghi distro, kernel, loại máy, số vCPU, RAM, phiên bản Python, PySAT và backend SAT, cùng lock hoặc danh sách dependency thực tế. Cố định một luồng solver, seed và toàn bộ tham số giữa các cấu hình.
2. Chạy test BT và kiểm tra lại witness. Chạy smoke test trên bảy đầu vào chuẩn rồi dev/val V3. Đề xuất một tiến trình cho mỗi lượt, tối đa một lượt đồng thời, watchdog 60 giây và RA 10 giây. Nếu có ngân sách nội bộ cho ứng viên, ghi riêng ngân sách đó và giữ nguyên trong mọi lần lặp.
3. Chốt commit, cấu hình, thứ tự ngẫu nhiên có seed, danh sách ca và tiêu chí phân tích sau dev/val. Nếu chủ sở hữu duyệt holdout, chạy đúng cấu hình đã chốt trên phần holdout đóng băng. Lưu seed, số lần lặp và thứ tự. Đề xuất năm lượt độc lập mỗi ô, với thứ tự luân phiên trong từng ca.
4. Ưu tiên số ca có minimum II đã xác thực trong ngân sách, kiểm tra từng cặp II và sự nhất quán với trạng thái hết miền. Đo wall time toàn lượt, thời gian giải, RSS đỉnh, giai đoạn SAT/RA nếu có, witness và lý do dừng. Báo median và khoảng tứ phân vị cho cặp cùng kết luận, kèm số timeout và phân tích ghép cặp theo ca. Tách các ca chỉ một phương pháp kết luận ra khỏi tỷ lệ tăng tốc của các cặp cùng hoàn tất.
5. Dừng nếu có witness không hợp lệ hoặc hai phương pháp kết luận mâu thuẫn. Lưu stdout/stderr, cấu hình, thống kê, hash đầu vào và artifact. Chốt thời lượng theo số ô được duyệt nhân số lần lặp nhân watchdog, cộng thời gian thiết lập và xuất dữ liệu. Chủ sở hữu đặt trần tiền theo giá VM tại lúc phê duyệt và xác định người chịu trách nhiệm tắt VM.

Đề nghị phê duyệt gồm định danh VM, cửa sổ chạy, trần thời gian và chi phí, phạm vi dữ liệu, vị trí lưu kết quả và phạm vi quyền chạy holdout. Quyền phê duyệt thuộc chủ sở hữu.

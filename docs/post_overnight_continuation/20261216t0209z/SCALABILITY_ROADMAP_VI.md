# Lộ trình mở rộng Challenge Suite V2

## Mục tiêu

Suite cố định 56 trường hợp, gồm tám nhóm và bảy cỡ 16, 24, 32, 48, 64, 96, 128 nút. Mỗi bản ghi lưu seed, kiến trúc 16×16 dạng torus, số nút/cạnh, ResMII, RecMII, đáp án đã chứng minh nếu có, checksum đầu vào và split dev/val/holdout. Bộ sinh ở `src/cgra_challenge_v2.py` là tất định; manifest đã sinh là nguồn dữ liệu dùng cho thí nghiệm.

## Các chặng

1. **Tái lập:** chạy cùng commit, manifest, solver và cấu hình; ghi một JSON record cho mỗi lần chạy bằng `src/cgra_repro_runner.py`.
2. **Độ đúng:** kiểm tra placement và cấp phát thanh ghi bằng validator độc lập. Chỉ coi planted feasible là đáp án đúng sau khi validator chấp nhận witness. Chu trình hồi quy có tổng độ trễ n và tổng khoảng cách 1 cung cấp cận RecMII = n cho ứng viên UNSAT tại II=1.
3. **Đo quy mô:** báo cáo theo kích thước và nhóm; giữ riêng thời gian solver, thời gian toàn tiến trình, RSS worker lấy mẫu, và số đo cgroup chỉ khi hệ thống thật sự cung cấp.
4. **Đánh giá tổng quát:** dùng dev để phát triển, val để chọn cấu hình, holdout một lần cho báo cáo cuối. Không dùng holdout để điều chỉnh tham số.
5. **Mở rộng dữ liệu:** bổ sung seed hoặc họ đồ thị bằng phiên bản manifest mới; giữ nguyên manifest đã phát hành và checksum của từng input.

## Phạm vi kết quả

Known answer chỉ áp dụng cho phạm vi được ghi trong manifest. Ứng viên UNSAT hiện chứng minh bất khả thi tại target II=1; đây không phải tuyên bố UNSAT cho mọi II. Các họ còn lại là benchmark chưa gán nhãn nghiệm nếu chưa có chứng minh độc lập.

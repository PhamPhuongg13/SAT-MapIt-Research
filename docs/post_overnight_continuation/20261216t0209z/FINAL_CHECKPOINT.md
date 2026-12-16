# Checkpoint cuối — CONT-WP18-20

- **Baseline checkout:** `e3e287991149494b3ba32c2d94dce64518eb870d`
- **Nhánh đang checkout:** `cont/wp18-20`
- **Nhánh campaign overnight được ghi trong checkpoint nguồn:** `agy/overnight-opt-20261215` (khác nhánh checkout hiện tại)
- **Nguồn continuation:** các artifact oracle/remediation ghi SHA `3ed725e50ee6004586b3d5a70539e6e01a411377`; WP03 audit ghi `26c37659e786593f01fe92df20bf7fcd0fade868`.
- **Kiểm thử đã ghi:** WP01/WP02 cùng báo lượt regression bốn file 22 passed; WP06 140 instances, 0 mismatch; full regression 1.167 passed, 84 failed, 7 skipped, 0 xfailed, 98 subtests; WP24 marathon bị loại. `215/215` không được tìm thấy trong hai thư mục nguồn.
- **Lệnh suite:** `/Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python -m pytest -q --ignore=tests/minimum_ii/test_marathon_wp24_scaling.py`
- **VM:** campaign ghi `TERMINATED`; shutdown time và xác nhận trực tiếp từ cloud không có trong artifact. Không khởi chạy/truy cập VM.
- **Rủi ro mở:** 84 lỗi suite cần triage; oracle bounded chưa bao gồm zero-distance; O19 unavailable ở SHA của artifact; benchmark WP09 đơn lượt; các kết quả từ SHA khác không được coi là tái lập trên baseline hiện hành.
- **Phạm vi chỉnh sửa:** chỉ tài liệu mới trong thư mục continuation; thư mục `docs/overnight_optimization/20261215t165621z/` không được sửa.

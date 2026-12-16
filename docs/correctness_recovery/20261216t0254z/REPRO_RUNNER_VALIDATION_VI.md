# Xác nhận Repro Runner Schema V2

`src/cgra_repro_runner.py` phát hành bản ghi schema 2. Các trường `initiation_interval`, `minimum_ii`, `register_count`, `max_ii`, `architecture`, `solver_config`, `search_status` và `timeout_reason` được ghi riêng; trường `R` sai lệch đã bị loại khỏi bản ghi mới. Hàm `read_record` vẫn đọc bản ghi schema 1, giữ nguyên các khóa cũ và bổ sung cách diễn giải schema 2.

Trước khi chạy worker, runner băm tệp đầu vào SHA-256. Bản ghi chứa nguyên lệnh thực thi, SHA commit, trạng thái worktree, phiên bản dependency, thông tin host, seed và cờ `solver_seed_applied`. Cờ chỉ thành `true` khi worker báo rõ đã áp dụng seed.

Bộ nhớ gồm RSS cao nhất quan sát được khi lấy mẫu worker, đỉnh `VmHWM` của worker nếu hệ điều hành cung cấp, đỉnh tổng RSS của process group nếu `ps` hỗ trợ, `cgroup_peak_bytes` là `null` khi không lấy được và `python_alloc_peak_bytes` do worker cung cấp hoặc `null`. Khoảng lấy mẫu RSS được ghi trong `rss_sampling_interval_seconds` (50 ms). Hai phép đo lấy mẫu có thể bỏ qua đỉnh ngắn hơn khoảng lấy mẫu; `VmHWM` là số liệu đỉnh kernel của worker khi có `/proc`.

`tests/minimum_ii/test_recovery_wp16_19_runner.py` kiểm tra tương thích đọc v1, tính nhất quán metadata v2, hash đầu vào/witness, số đo thời gian thật, chạy O6 từ tệp DFG đã khai báo, xuất witness đầy đủ và xác thực độc lập bằng `stage6_validator.py`. Mã thoát và đầu ra validator được giữ trong bản ghi.

Lệnh kiểm chứng:

```sh
/Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python -m pytest -q -p no:cacheprovider tests/minimum_ii/test_recovery_wp16_19_runner.py
```

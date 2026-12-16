# Checkpoint · BT-WP05

- Nhánh `bt/wp05`, commit gốc `2c397e5b6b62269e80ba8de8e68f8291687df8db`. Bundle dự kiến mang commit con trên cùng nhánh tại `/tmp/bt_wp05.bundle`.
- Mã bàn giao nằm trong `src/cgra_bt_unified.py` và kiểm thử trong `tests/minimum_ii/test_bt_direction_d_combined.py`. Bảy tổ hợp dùng cùng giao diện và trạng thái tìm II.
- Hồi quy cục bộ dùng Python 3.15.2 theo venv được chỉ định. Lệnh từ gốc repo là `PYTHONDONTWRITEBYTECODE=1 /Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python -m pytest -q -p no:cacheprovider tests/minimum_ii/test_bt*.py`. Kết quả 351 passed.
- Finalist đề nghị là O6+B, với O6 làm đối chứng. Phép đo địa phương dùng bảy ca chuẩn và bốn ca V3 dev/val. [Dữ liệu và witness](results_direction_d.json)
- Registry giữ 115 mục S/A, O0–O35, hồ sơ continuation và BT-A/B/C/D. [Registry](RESEARCH_REGISTRY_BREAKTHROUGH.csv)
- Kiểm tra hash từ thư mục này bằng `shasum -a 256 -c SHA256SUMS`. Xác minh bundle bằng `git bundle verify /tmp/bt_wp05.bundle` và xem ref bằng `git bundle list-heads /tmp/bt_wp05.bundle`. [Hash artifact](SHA256SUMS)
- Kế hoạch benchmark Linux ở trạng thái chờ chủ sở hữu phê duyệt. VM `cgra` chưa được khởi động trong gói này. [Kế hoạch Linux](LINUX_VM_BENCHMARK_PLAN_FOR_APPROVAL_VI.md)

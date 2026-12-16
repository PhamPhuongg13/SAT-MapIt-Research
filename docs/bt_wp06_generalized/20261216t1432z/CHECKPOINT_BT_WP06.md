# Checkpoint BT-WP06/WP05-07

Ngày 2026-12-16 · checkout nền: `cb5eba4ad4296e10733f5f4db91796dc2010b627` · nhánh `bt6/wp05-07`

## Trạng thái

- Đã đọc amendment, ba direction note và ba raw result Wave 1; không sửa các artifact lịch sử.
- Đã thêm dispatcher `src/cgra_bt6_unified.py`, đăng ký các mode trong runner, mở rộng harness generalized/factorial và thêm `tests/minimum_ii/test_bt6_wp05_unified.py`.
- `results_wp06_generalized.json`: 258 trial, 210 witness được xác thực Stage6/strict RA, 48 timeout, 0 witness không hợp lệ. Timeout vẫn là trạng thái chưa kết luận.
- Lệnh pytest đã chạy: `/Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python -m pytest -q tests/minimum_ii/test_bt6_*.py`; kết quả ghi nhận `118 passed`.
- Registry mới giữ lại 115 dòng stage6 S/A, O0–O35, mọi dòng work-package lịch sử và thêm BT-WP01–BT-WP06.
- Kế hoạch Linux đã soạn nhưng đang chờ chủ sở hữu phê duyệt. Không có cloud VM nào được khởi chạy.

## Tái lập cục bộ

```bash
/Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python scripts/run_bt_wp06_benchmark.py \
  --generalized --timeout 5 --ra-timeout 2 --max-ii 12 \
  --output-prefix docs/bt_wp06_generalized/20261216t1432z/results_wp06_generalized
/Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python -m pytest -q tests/minimum_ii/test_bt6_*.py
```

## Đóng gói

`SHA256SUMS` bao phủ các file trong thư mục checkpoint này, ngoại trừ chính nó và `__pycache__`. Gói git mục tiêu là `/tmp/bt6_wp05_07.bundle`, tạo từ nhánh `bt6/wp05-07` bằng clone không hardlink rồi commit riêng các file được cho phép. Trạng thái checksum và bundle cần được xác nhận ở bước đóng gói cuối.

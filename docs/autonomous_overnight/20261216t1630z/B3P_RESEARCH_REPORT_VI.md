# Báo cáo nghiên cứu B3-P

## Tóm tắt triển khai

`src/cgra_b3p_phase_lifted.py` bổ sung tìm kiếm phase-lift constructive, potential DSU rollback, bao đóng Floyd–Warshall, kiểm tra residue/chu trình, tránh slot trùng, kiểm tra kết nối và first-overwrite, cùng RA A1. Khi bộ tìm kiếm chưa tạo được witness, wrapper thử O6 ở đúng II nếu còn ngân sách. Kết quả constructive âm luôn là `UNKNOWN`.

## Kiểm chứng đã chạy

Lệnh yêu cầu chạy thành công:

```text
/Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python -m pytest -q tests/minimum_ii/test_night_b3p_phase_lifted.py
4 passed
```

Bộ test đã kiểm tra 120 trường hợp fixed-II với bounded oracle và 64 trường hợp A0/A1 minimum-II. Witness được so với oracle và kiểm tra bằng validator mapping của dự án. Bao gồm II khác nhau, recurrence, hướng cạnh, topology một chiều/không kết nối, PE cô lập, node ID không liên tục và deadline ngắn.

## Thí nghiệm chưa tái lập

Các dữ liệu `/scratch/overnight_refs/b3_repro/b3_experiment/{results.json,sha2_repeated.json,diagnostics.json,generalization.json}` không có trong môi trường này; không tìm thấy `b3_probe.py`, input SHA2/near_star-24 hay thư mục đích thực nghiệm. Vì vậy không thể trung thực báo cáo phép đo closure ON/OFF 5 lần, 7 kernel tác giả, scale_24, long_preservation-24, register_pressure hoặc các họ hub/SCC và hoán vị. `results_b3p.json` đánh dấu từng nhóm `NOT_RUN_INPUTS_UNAVAILABLE`.

Không có kết luận hiệu năng hoặc khẳng định tái lập SHA2 II=8 / near_star-24 II=5 trong báo cáo này. Baseline O6 đã được gọi trong test qua wrapper cho các đối chiếu nhỏ, nhưng chưa có O6 frozen hay O6+B benchmark độc lập.

## Giới hạn vận hành

Giao diện O6 hiện tại không nhận deadline solver tổng quát cho A0. Vì vậy budget được kiểm tra trước khi gọi fallback và được truyền cho RA timeout, nhưng một lần gọi SAT O6 có thể vượt phần thời gian còn lại. Cần bổ sung API timeout ở solver nền hoặc chạy trong tiến trình có thể hủy trước khi tuyên bố hard wall-clock bound.

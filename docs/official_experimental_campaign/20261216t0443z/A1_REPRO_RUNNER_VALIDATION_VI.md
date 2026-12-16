# Xác nhận runner tái lập A1 và portfolio bỏ qua temporal

## Phạm vi

`src.cgra_a1_official_runner` nhận một tệp JSON chứa `nodes`, `edges` và mô tả kiến trúc (hoặc `arch`). Có thể khai báo `dimensions` cùng `adjacency`/`connections`; nếu bỏ qua topology thì runner dùng torus 4×4. Stage6 validator hiện chỉ xác nhận kiến trúc abstract 4×4 đã được duyệt. Mỗi edge có dạng `[source, destination, iteration_distance]`. Node có thể là ID trực tiếp hoặc object có trường `id`.

Runner thực hiện tìm minimum-II theo biến thể chỉ định. A1 dùng số thanh ghi đã chọn; A0 không chạy cấp phát thanh ghi. Khi có witness khả thi, runner ghi `witness.json`, tạo bản sao đầu vào native trong thư mục output và gọi độc lập `docs/overnight/supervisor/stage6_validator.py`. Chỉ exit code 0 cùng trạng thái `VALID_M_ABSTRACT_RA_WITNESS` (A1) mới đặt `independent_validation=true`; trạng thái solver không được dùng thay kết quả validator. A0 yêu cầu `VALID_PRE_RA_WITNESS`.

Witness giữ schema Stage6 (`ii`, `register_count`, `horizon`, `placements`, `folded_mapping`, `allocation`) và bổ sung `absolute_time_mapping`, `original_horizon`, `register_allocation` cùng metadata. Phần `register_allocation` gồm bằng chứng cấp phát, đồ thị xung đột, live range, màu thanh ghi, outreg và channel assignment.

## Chạy runner

```sh
/Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python -m src.cgra_a1_official_runner \
  --input-json /path/to/input.json --variant skip_aware --model A1 \
  --register-count 4 --max-ii 30 --wall-timeout 30 --ra-timeout 5 \
  --temporal-budget-assignments 4 --temporal-budget-seconds 2.0 \
  --seed 42 --output-dir /path/to/run
```

Các biến thể được hỗ trợ: `o0`, `o6`, `o6_prog`, `o9`, `exact_temporal_o6`, `adaptive`, `exact_temporal_only`, `exact_temporal_o6_prog` và `skip_aware`. `exact_temporal_o6_prog` chạy temporal trước rồi dùng O6 progressive làm phương án tiếp tục; `adaptive` giữ chính sách chọn portfolio hiện tại.

`skip_aware` tính trước các đặc trưng giải thích được: số node, fanout lớn nhất, mật độ phụ thuộc cạnh, mật độ recurrence và temporal slack. Nó bỏ qua temporal prepass nếu có ít nhất một ngưỡng sau: 24 node, fanout 6, mật độ cạnh 0,25, recurrence density 0,20 hoặc slack 500. Khi bỏ qua, solver fallback vẫn kiểm tra từ `min_ii` đến `max_ii` theo đầy đủ hợp đồng khả thi. Kết quả UNKNOWN/timeout không chuyển thành UNSAT.

## Hồ sơ và bộ nhớ

`trial_record.json` ghi SHA-256 đầu vào và witness, `execution_sha` trên cấu hình/lệnh/đầu vào, `validator_sha` trên tệp validator, cùng exit code/stdout/stderr validator. Bộ nhớ được ghi tách biệt theo MiB:

- `worker_rss_mib`: RSS cuối cùng được lấy mẫu của tiến trình worker.
- `worker_peak_rss_mib`: VmHWM do hệ điều hành báo cáo.
- `process_tree_peak_mib`: đỉnh tổng RSS được lấy mẫu của process group.
- `cgroup_memory_peak_mib`: `null` khi host không cung cấp số đo cgroup riêng cho lần chạy.
- `python_tracemalloc_peak_mib`: đỉnh cấp phát Python được tracemalloc ghi nhận.

Timeout tường bao do `src.cgra_repro_runner` quản lý; worker và validator chạy cùng process group, nhóm này được dừng khi hết hạn. Số liệu RSS và process tree là số đo lấy mẫu, nên có thể bỏ lỡ đỉnh rất ngắn.

## Xác minh

Các bài kiểm tra tích hợp gọi CLI thật cho O6, exact temporal O6, adaptive và skip-aware, sau đó yêu cầu Stage6 validator trả `VALID_M_ABSTRACT_RA_WITNESS`. Bộ kiểm tra phục hồi WP03 xác nhận adaptive; WP16–19 bao gồm schema runner và dọn process tree khi timeout.

# Phân tích thống kê chiến dịch Linux

## Phạm vi và quy tắc

Nguồn thô là `MATCHED_BENCHMARK_RAW.jsonl` (187 dòng trial). Phân bố pha: main 126, ablation 28, scalability 12, original 6, holdout 15. Kết quả tổng thể: 136 `PROVEN_FEASIBLE`, 21 `UNKNOWN`, 3 `SEARCH_LIMIT_REACHED`, 25 `worker_error` có `timeout_reason=wall_timeout`, và 2 `timeout` có `timeout_reason=lease`. Cả 136 trial proven đều ghi `independent_validation=True`; các trial còn lại không được tính là witness đã xác minh.

`wall_time_seconds` là thời gian quan sát. Median/min/max và độ lệch chuẩn dân số dưới đây mô tả các lần chạy được ghi, bao gồm thời gian dừng/censored; chúng không phải ước lượng runtime hoàn tất cho mọi cấu hình. PAR-2 dùng cutoff 30 giây quan sát trong các `wall_timeout`: mỗi `PROVEN_FEASIBLE` tính thời gian thực tế, mọi kết quả khác tính 60 giây. Cột `censor` là số trial dừng bởi `wall_timeout`; lease timeout vẫn là một lớp riêng nhưng nhận phạt 60 giây trong PAR-2. Tỷ lệ completion = proven/total; tỷ lệ validator = `independent_validation=True`/total.

## Thống kê theo cấu hình, gộp các pha

| Variant | n | proven | UNKNOWN | SEARCH_LIMIT | wall_timeout | lease | median giây | min | max | SD giây | PAR-2 giây | completion / validator |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| adaptive | 28 | 24 | 0 | 0 | 3 | 1 | 0.2624 | 0.1634 | 30.0414 | 9.218 | 10.144 | 85.7% / 85.7% |
| exact_temporal_o6 | 33 | 12 | 19 | 1 | 1 | 0 | 0.2240 | 0.1552 | 30.0587 | 5.910 | 38.257 | 36.4% / 36.4% |
| exact_temporal_o6_prog | 4 | 4 | 0 | 0 | 0 | 0 | 0.2357 | 0.1651 | 4.6483 | 1.921 | 1.321 | 100% / 100% |
| exact_temporal_only | 4 | 2 | 2 | 0 | 0 | 0 | 0.1934 | 0.1597 | 0.2263 | 0.029 | 30.097 | 50% / 50% |
| o0 | 24 | 20 | 0 | 0 | 4 | 0 | 3.8825 | 0.1472 | 30.0414 | 12.683 | 17.466 | 83.3% / 83.3% |
| o6 | 33 | 25 | 0 | 1 | 7 | 0 | 1.0506 | 0.1517 | 30.0747 | 11.749 | 15.731 | 75.8% / 75.8% |
| o6_prog | 28 | 24 | 0 | 0 | 4 | 0 | 0.9947 | 0.1473 | 30.0414 | 10.053 | 10.020 | 85.7% / 85.7% |
| o9 | 24 | 20 | 0 | 0 | 4 | 0 | 2.7642 | 0.1524 | 30.0426 | 11.178 | 13.861 | 83.3% / 83.3% |
| skip_aware | 9 | 5 | 0 | 1 | 2 | 1 | 1.0706 | 0.1664 | 30.0720 | 13.283 | 27.357 | 55.6% / 55.6% |

SD là độ lệch chuẩn dân số tính trên thời gian wall của mọi trial trong nhóm. Các cỡ mẫu khác nhau vì mỗi pha có thiết kế khác nhau. Không diễn giải thứ hạng gộp pha như so sánh trên cùng một tập workload.

## Phân tầng trạng thái và cohort

| Pha | n | Proven / validator | UNKNOWN | SEARCH_LIMIT | wall_timeout | lease timeout |
|---|---:|---:|---:|---:|---:|---:|
| main | 126 | 99 | 12 | 0 | 15 | 0 |
| ablation | 28 | 24 | 4 | 0 | 0 | 0 |
| scalability | 12 | 5 | 2 | 0 | 4 | 1 |
| original | 6 | 6 | 0 | 0 | 0 | 0 |
| holdout | 15 | 2 | 3 | 3 | 6 | 1 |

Ở holdout, 2/15 trial có validator độc lập thành công; 13/15 chưa có witness được validator xác nhận. Tất cả status `UNKNOWN` và `SEARCH_LIMIT_REACHED` được giữ nguyên, không gộp vào wall timeout. Ba trial `SEARCH_LIMIT_REACHED` đều thuộc `sparse_recurrence-64`, mỗi variant O6, exact-temporal+O6 và skip_aware một lần.

## Mẫu số liệu thời gian theo pha/cấu hình

Các cohort matched chính có ba lần lặp trên mỗi cặp case/cấu hình. Trong `main` (21 trial mỗi cấu hình): O6 có median 1.0333s, min 0.1517s, max 30.0445s, SD 10.092s, PAR-2 9.8731s, 18/21 proven; O6-Prog 0.9944s / 0.1473 / 30.0410 / 10.084 / 9.9538s, 18/21; adaptive 0.2616s / 0.1634 / 30.0414 / 10.111 / 10.1326s, 18/21; exact-temporal+O6 0.2174s / 0.1552 / 2.3721 / 0.759 / 34.3638s, 9/21. PAR-2 tăng mạnh ở exact-temporal vì 12/21 trả `UNKNOWN` dù các lần đo đó ngắn; PAR-2 coi mọi trạng thái chưa proven là không hoàn tất.

Trong ablation (4 case × 7 variant, một trial/cell), các thời gian và status nằm trong raw JSONL; 24/28 proven. Kết quả exact-temporal+O6 là proven ở 2/4, UNKNOWN ở 2/4; adaptive và skip_aware đều proven 4/4. Trong scalability, chỉ hai case được ghi (12 trial): `long_preservation-24` và `high_fanout-24`; do đó mỗi cấu hình có n=2 và nhiều kết quả censored. Original là một case `sha11`, sáu cấu hình, một lần/cell nên không có độ phân tán lặp có ý nghĩa.

## Tài nguyên: bốn phép đo riêng biệt

| Trường raw JSONL | n có dữ liệu | median MiB | min MiB | max MiB | Ý nghĩa trong báo cáo |
|---|---:|---:|---:|---:|---|
| `worker_rss_mib` | 185 | 34.3867 | 0.0000 | 275.9180 | RSS worker |
| `process_tree_peak_mib` | 185 | 43.9062 | 27.1289 | 275.9180 | peak tiến trình con/cây tiến trình |
| `cgroup_memory_peak_mib` | 185 | 35.3945 | 24.5312 | 274.0586 | peak cgroup |
| `python_tracemalloc_peak_mib` | 160 | 4.2555 | 3.1604 | 27.4737 | cấp phát Python được tracemalloc theo dõi |

Các đại lượng không được thay thế cho nhau. Giá trị worker RSS 0.0 được giữ như dữ liệu raw; không hiệu chỉnh hoặc loại bỏ. Hai dòng trial không có ba metric đầu và 27 dòng không có tracemalloc.

## Tái lập

Chạy `/Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python scripts/generate_official_campaign_analysis.py` từ repository để dựng lại SVG từ raw JSONL. Script kiểm tra số dòng và số trial mỗi pha. Bảng kết quả gốc chi tiết hơn ở `MATCHED_BENCHMARK_RESULTS.csv`; raw records giữ metadata, input SHA, execution SHA và validator SHA.

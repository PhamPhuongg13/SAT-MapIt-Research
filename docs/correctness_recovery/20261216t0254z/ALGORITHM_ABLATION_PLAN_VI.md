# Ablation thuật toán và kết quả đo — REC-WP23/24/25

## Cấu hình

Mỗi case chạy một lượt cho mỗi cấu hình: O0 (V3 eager), O6 compact eager, O6-Prog, O9 progressive CEGAR, exact-temporal+O6, và portfolio adaptive. Cùng register count 4, `max_ii=30`, hard timeout tiến trình 12 giây, RA timeout 5 giây; temporal prepass giới hạn bốn assignment hoặc 2 giây. Chi tiết fixture và input hash ở `ABLATION_INPUTS.json`; mọi trace ở `CONTROLLED_ABLATION_RAW.jsonl`.

Bảy input: ba fixture `dev` từ challenge V3; `sha11` local; `long_pres_16`, `high_fanout`, `scale_24` matched local 4×4 torus A1/R4. Mã fixture matched được đọc từ `run_o456_bench.py` hiện có; không ghi/sửa file nguồn đó. Kết quả `TIMEOUT`, `UNKNOWN`, `WALL_TIMEOUT` và `SEARCH_LIMIT_REACHED` được ghi nguyên trạng. `WT` là hard timeout 12 giây.

## Bảng đo đủ 42 lượt

Thời gian là wall seconds trong worker. Dấu `—` nghĩa là chưa có minimum-II được chứng nhận.

| Input | O0 | O6 | O6-Prog | O9 | Exact-temporal+O6 | Adaptive |
|---|---:|---:|---:|---:|---:|---:|
| dev `long_preservation-24` | >12 WT | 1.943846, II 8 | 1.982267, II 8 | 3.201982, II 8 | 2.272768, UNKNOWN | 4.240217, II 8 |
| dev `high_fanout-24` | >12 WT | >12 WT | >12 WT | >12 WT | 0.083441, UNKNOWN | >12 WT |
| dev `sparse_recurrence-24` | 0.004708, II 24 | 0.005698, II 24 | 0.004817, II 24 | 0.005112, II 24 | 0.009041, II 24 | 0.009472, II 24 |
| `sha11` | 0.466650, II 8 | 0.258107, II 8 | 0.189844, II 8 | 0.511327, II 8 | 0.025683, II 8 | 0.026345, II 8 |
| `long_pres_16` | 0.052751, II 6 | 0.024705, II 6 | 0.018045, II 6 | 0.019041, II 6 | 0.007807, II 6 | 0.007826, II 6 |
| `high_fanout` (12 nodes) | 0.047883, II 3 | 0.006184, II 3 | 0.006808, II 3 | 0.007550, II 3 | 0.039839, UNKNOWN | 0.050252, II 3 |
| `scale_24` | >12 WT | 1.190681, II 9 | 1.434417, II 9 | 7.568855, II 9 | 0.044282, UNKNOWN | 1.232710, II 9 |

Nguồn: `CONTROLLED_ABLATION_RESULTS.csv` (SHA-256 `66e994af99f9e6cb5e0c44b56f73027ea5d2343764134993aab9576441ed1e0e`); raw trace `CONTROLLED_ABLATION_RAW.jsonl` (SHA-256 `93633e2f58f1ec159e9c87108177440c2c11df988c8f405acfbd56fbc5a39f28`); input provenance `ABLATION_INPUTS.json` (SHA-256 `9888f039fa9d8610fa1c4e15db41f2f49abbab456f9c5b34b99bd2f9798d211f`); code SHA `0c3c1ae0b7a2cadbc5d76f201948a4e859ac197f`.

## Diễn giải

- O6 là finalist tham chiếu. Nó trả II=8 trên SHA11, II=6 trên `long_pres_16`, II=3 trên `high_fanout`, II=9 trên `scale_24`, và II=24 trên sparse recurrence-24.
- Trên SHA11 và `long_pres_16`, temporal+O6 trả nghiệm nhanh trong lượt đơn; chênh adaptive so với temporal+O6 là 0.000662 s và 0.000019 s. Trên sparse recurrence-24, chênh là 0.000431 s. Các delta đơn lượt không định lượng overhead ổn định.
- Trên high_fanout, direct O6 kết thúc ở 0.006184 s; exact temporal dừng UNKNOWN sau bốn assignment, adaptive hoàn thành II=3 trong 0.050252 s qua fallback trace. Đây là evidence rằng prepass có thể thêm công việc ở fixture này.
- Trên scale_24, exact temporal trả UNKNOWN sau budget, adaptive fallback trả II=9 trong 1.232710 s. O9 trả cùng II=9 nhưng lâu hơn trong lượt này (7.568855 s).
- Ba trong bảy O0 rows bị wall timeout; bốn rows trả II. Dữ liệu không hỗ trợ claim O6 nhanh hơn O0 một cách phổ quát. High-fanout-24 tiếp tục là ca khó cho eager/fallback.

## Giới hạn khoa học

Một lượt mỗi cặp, local host, không có warm-up/randomized order/repeat statistics. Adaptive và exact temporal dùng temporal budgets đã nêu. Các case dev không đại diện holdout. Kết quả measured cho thấy đánh đổi theo workload; chưa xác lập adaptive là tối ưu. Giữ O6 làm finalist chuẩn cho đo lặp tiếp theo.

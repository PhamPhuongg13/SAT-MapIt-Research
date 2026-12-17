# WP34 — Tối ưu G-Lite v2

## Thay đổi

- Giữ `solve_direction_g_lite_min_ii` làm baseline v1 và bổ sung `solve_direction_g_lite_v2_min_ii`.
- Dựng trực tiếp pure-star trước khi chạy matching tổng quát.
- Dùng sức chứa tối đa `II × (bậc PE + 1) − 1` slot để loại ngay II không đủ chỗ. Với fanout thấp hơn hoặc bằng `bậc PE lớn nhất + 1`, bỏ matching; chỉ fanout lớn mới đi vào matching chính xác.
- Chỉ lưu kết quả matching trong một producer khi đồ thị hai phía cảm sinh giống hệt nhau. Khóa chứa toàn bộ tập slot của từng consumer; không giả định đối xứng hay đẳng cấu của topology bất đối xứng.
- Matching có ngân sách thao tác. Khi hết ngân sách, chạy matching chính xác cũ; không dùng kết quả chưa hoàn tất để loại II.

## Kiểm chứng

Lệnh pytest được yêu cầu chạy thành công: **9 passed**. Kiểm thử mới so sánh cận với oracle trên topology đối xứng và bất đối xứng, xác nhận cache chỉ tái dùng view giống hệt, kiểm tra fallback chính xác khi hết ngân sách, xác nhận matching chỉ chạy cho bottleneck lớn, và bảo đảm workload fanout thấp bỏ qua matching. WP27 differential tests cũng tiếp tục đạt.

## Benchmark

Kết quả đầy đủ ở [`results_wp34_glite.json`](results_wp34_glite.json): 9 workload × 5 biến thể, A0, `max_ii=12`, timeout 35 giây mỗi lần chạy. Đây là thời gian lõi solver, gồm khởi động Python nhưng không gồm xác nhận độc lập của runner.

| Workload | II v1 / v2 | Thời gian v1 / v2 (giây) |
|---|---:|---:|
| BitCount | 3 / 3 | 0,063 / 0,070 |
| GSM | 4 / 4 | 0,103 / 0,103 |
| ReverseBits | 3 / 3 | 0,068 / 0,074 |
| Pure star 6 | 3 / 3 | 0,061 / 0,062 |
| Near star 24 | 5 / 5 | 0,131 / 0,113 |
| Shared consumer 24 | 6 / 6 | 2,692 / 2,673 |
| High fanout 24 | 6 / 6 | 0,324 / 0,056 |
| Scale 24 | 9 / 9 | 1,293 / 0,921 |
| SHA11 | 8 / 8 | 0,266 / 0,250 |

Thời gian BitCount, GSM, ReverseBits và pure star gần như ngang nhau; chênh lệch nhỏ có thể do nhiễu khởi động Python. Cả hai G-Lite cho cùng II trên toàn bộ workload. O6 hết timeout 35 giây ở Near star 24, High fanout 24 và Shared consumer 24; O6+B cũng hết timeout ở Shared consumer 24. Các biến thể còn lại hoàn tất.

## Giới hạn

Benchmark A0 đo thời gian tìm II, không đo phân bổ thanh ghi A1. Không bật kiểm định độc lập trong benchmark; kết luận về tính đúng dựa trên oracle và bộ kiểm thử đã nêu.

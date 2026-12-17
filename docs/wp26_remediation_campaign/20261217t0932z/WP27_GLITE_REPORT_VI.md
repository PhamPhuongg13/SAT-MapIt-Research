# WP27 — G-Lite và cận fanout có chứng nhận

## Kết quả

WP27 bổ sung `certified_fanout_lower_bound(nodes, edges, links, min_ii=1, max_ii=12)` và hai biến thể runner `dir_g_lite`, `dir_g_bound_sbtwin`.

- Cận xét từng II bằng `tight_offset_time_domains` và một bài toán ghép consumer vào các ô `(PE, t mod II)` khả dụng cho từng producer. Bài toán ghép là phép nới lỏng: bỏ qua các nút không phải producer và consumer, vì vậy kết quả ghép thiếu chỗ là chứng cứ vô nghiệm; ghép đủ chỗ không được xem là chứng cứ khả thi.
- `dir_g_lite`: dùng cận đã chứng nhận; nếu DFG là pure star trọng số 0 và có đủ điều kiện dựng trực tiếp thì dùng phép dựng B; nếu không thì dùng O6 + SB-Twin. SB-Stab và B2 tắt. Khi cấp phát thanh ghi của phép dựng trực tiếp chưa được quyết định, trả trạng thái chưa quyết định thay vì chạy lại backend chính xác tại cùng II.
- `dir_g_bound_sbtwin`: dùng cùng cận rồi chạy O6 + SB-Twin; SB-Stab và B2 tắt.
- Hai biến thể có mặt trong `cgra_a1_official_runner.py`.

## Định lý cận fanout

**Định lý.** Cho đồ thị phụ thuộc hữu hạn `G=(V,E)`, topology PE có hướng `links`, và II dương `I`. Với mỗi producer `u`, gọi `C(u)` là tập các consumer phân biệt `v != u` có cạnh `u -> v`. Xét miền thời gian an toàn `D_v` do `tight_offset_time_domains(V,E,I)` trả về. Với một producer, một thời điểm `t_u in D_u`, một PE nguồn `p`, và một thời điểm ghi đè đầu tiên `w in {1,...,I}`, lập danh sách ô ứng viên cho mỗi consumer `v` gồm các ô `(q, t_v mod I)` với `t_v in D_v`, nếu đồng thời:

1. mọi cạnh `(u,v,d)` có độ trễ `delta = t_v + dI - t_u` trong `[1,I]`;
2. nếu `q != p`, thì `q in links[p]` và `delta <= w` cho mọi cạnh đó;
3. nếu `q == p`, thì `w <= delta < I` cho mọi cạnh đó;
4. ô consumer khác ô producer `(p,t_u mod I)`.

Nếu với mọi bộ `(p,t_u,w)`, phép ghép hai phía consumer–ô có kích thước nhỏ hơn `|C(u)|` cho ít nhất một producer `u`, thì không tồn tại lịch hợp lệ tại II `I`. Do đó, nếu quét II tăng dần và loại mọi II như vậy (cùng mọi II mà hệ ràng buộc thời gian chứng minh vô nghiệm), II đầu tiên chưa bị loại là một cận dưới được chứng nhận cho khoảng đã quét. Nếu mọi II từ `min_ii` đến `max_ii` bị loại, hàm trả `max_ii+1`.

### Chứng minh

Giả sử ngược lại có lịch hợp lệ tại II `I`. Chọn producer `u` được phép thử và lấy PE `p` cùng thời điểm tuyệt đối `t_u` của nó. Có thể chuẩn hóa dịch chuyển thời gian của thành phần liên thông yếu chứa `u` theo quy ước của `tight_offset_time_domains`; dịch chuyển đồng loạt không đổi độ trễ, va chạm modulo II hay topology. Vì vậy `t_u` và mọi thời điểm của consumer trong thành phần nằm trong các miền `D` được dùng để dựng danh sách.

Với mỗi consumer `v` phân biệt, chọn PE `q` và thời điểm `t_v` trong lịch. Quy tắc phụ thuộc cho từng cạnh cho `1 <= delta <= I`. Nếu `q != p`, luật topology buộc `q in links[p]`; bảo toàn giá trị đầu ra đến lần ghi đè đầu tiên buộc `delta <= w`. Nếu `q == p`, điều kiện cùng PE của mô hình buộc `w <= delta < I`. Như vậy ô thực tế của `v` nằm trong danh sách ứng viên của chính nó.

Mỗi consumer là một nút khác nhau. Quy tắc chiếm dụng PE-cycle cho phép nhiều nhất một nút ở mỗi ô `(PE, t mod I)`, nên các consumer trong lịch chiếm những ô phân biệt; không consumer nào chiếm ô của `u`. Do đó các ô thực tế tạo thành phép ghép có kích thước `|C(u)|` cho bộ `(p,t_u,w)` đang xét. Điều này mâu thuẫn với giả thiết rằng mọi phép ghép có kích thước nhỏ hơn fanout. Vậy lịch không tồn tại.

Lập luận bao gồm cả consumer cùng PE. Khi `I=1`, điều kiện `w <= delta < I` không có nghiệm vì `w>=1`, `delta>=1` nhưng `delta<1`; do đó phép ghép không thể vô tình cho phép trường hợp cùng PE ở II=1. Consumer khác PE vẫn phải thỏa topology và `delta <= w`. Cận bỏ qua các nút ngoài fanout, nên nó chỉ có thể thêm lựa chọn ô và làm phép ghép lớn hơn; điều đó bảo toàn tính an toàn của chứng minh. ∎

## Ablation đối sánh

Mô hình A1, 4 thanh ghi, `max_ii=12`, giới hạn worker 14 giây và RA 3 giây. SHA1/SHA2 được dựng bằng `scripts/run_bt_wp06_benchmark.py:author_kernel` từ `/private/tmp/stage6-sat-mapit-original/benchmarks`. Mỗi ô ghi `minimum II / giây`; `timeout` là hết giới hạn worker. Mọi nghiệm được trả về đều qua xác nhận độc lập Stage6.

| Workload | o6 | o6_b | o6_sb_twin | dir_g_bound_sbtwin | dir_g_lite | dir_g |
|---|---:|---:|---:|---:|---:|---:|
| near_star-24 | timeout / 14.01s | timeout / 14.01s | 5 / 0.47s | 5 / 0.63s | 5 / 0.56s | 5 / 1.71s |
| high_fanout-24 | timeout / 14.01s | 6 / 0.14s | 6 / 1.46s | 6 / 1.84s | 6 / 1.39s | 6 / 1.38s |
| long_preservation-24 | 8 / 4.32s | 8 / 3.90s | 8 / 2.92s | 8 / 2.95s | 8 / 2.91s | 8 / 2.91s |
| scale_24 | 9 / 5.16s | 9 / 5.24s | 9 / 5.39s | 9 / 5.45s | 9 / 5.25s | 9 / 5.39s |
| famA_med_shared_consumer_24 | timeout / 14.01s | timeout / 14.01s | 6 / 3.39s | 6 / 3.41s | 6 / 3.39s | 6 / 13.64s |
| SHA1 | 3 / 0.22s | 3 / 0.22s | 3 / 0.21s | 3 / 0.22s | 3 / 0.21s | 3 / 0.39s |
| SHA2 | 8 / 1.52s | 8 / 1.53s | 8 / 1.48s | 8 / 1.51s | 8 / 1.52s | 8 / 1.45s |

Tổng cộng 42 lượt: 37 nghiệm được xác nhận độc lập và 5 timeout (hai lượt `near_star-24`, một lượt `high_fanout-24`, hai lượt `famA_med_shared_consumer_24`, đều thuộc `o6`/`o6_b`). Tất cả phương pháp hoàn tất trên cùng workload đều trả cùng minimum II.

## Kiểm tra

- `python3 -m pytest -q tests/minimum_ii/test_mr_wp27_glite.py tests/minimum_ii/test_mr_wp17_direction_g.py` — 8 passed.
- Bộ mới có 25+ đồ thị so oracle A0, kiểm tra adversarial cùng PE tại II=1 và fanout trên đồ thị không phải star, và chạy Stage6 validator cho cả hai biến thể mới trên `near_star-24`.
- Chi tiết cấu hình, từng trial, thời gian, trạng thái xác nhận và hash nằm trong [results_wp27_glite.json](results_wp27_glite.json).

# WP40 — Direction H4: bảo toàn ngưỡng trên thương ẩn danh

## Kết quả và phạm vi

H4 hiện thực hai hướng trên biến chiếm chỗ ẩn danh `z[G,p,t]` và biến singleton. H4-A thêm trực tiếp xung đột thời gian/kết nối cho mọi cạnh, cùng mệnh đề bảo toàn đầu ra cho cạnh có hai đầu singleton. H4-B học xung đột cục bộ từ phản ví dụ của validator; chỉ dùng mệnh đề nhị phân khi vi phạm thời gian/kết nối và mệnh đề ba biến khi đầu cạnh là singleton. Các trường hợp không chứng minh được điều kiện này dùng blocking clause đầy đủ. Cả ba solver cuối cùng đều gọi `validate_mapping` và RA chính xác; do đó H4-A/AB cũng giữ đường lui chính xác ở các tình huống chưa chiếu được.

## Mệnh đề và chứng minh

**Bất biến nhóm twin.** Mỗi nhóm do `detect_structural_twin_groups` trả về có cùng đa tập cạnh vào/ra theo khoảng cách và không có cạnh giữa hai thành viên. Hoán vị thành viên trong nhóm là tự đẳng cấu của DFG. Với hai nhóm có cạnh nối, quan hệ đó đầy đủ hai phía: chữ ký cạnh của mỗi thành viên phải chứa cùng tất cả các đỉnh của nhóm kia, với cùng khoảng cách và bội số.

**Định lý chiếu thời gian/kết nối.** Với một cạnh `u→v,d` và tọa tọa độ `a=(p,t)`, `b=(q,s)`, cặp bị cấm chính xác khi `delay=s+d·II−t` không thuộc `[1,II]`, hoặc `p≠q` mà `q∉links[p]`. Mệnh đề `¬z_a∨¬z_b` (hoặc singleton tương ứng) đúng với mọi nhãn nâng của hai ô: điều kiện chỉ phụ thuộc tọa độ. Với tự hồi quy `u=v`, điều kiện được đánh giá trên cùng một tọa độ và sinh mệnh đề đơn nếu sai; không ghép hai bản sao giả của cùng một toán tử.

**Định lý bảo toàn có điều kiện.** Nếu hai đầu cạnh là singleton, một ô trên PE nguồn ở các slot tuần hoàn `t+1,…,t+delay−1` là một toán tử ghi đè khác hai đầu cạnh. Vì vậy `¬x_u∨¬x_v∨¬z_w` loại đúng trường hợp mất đầu ra cần giữ qua cạnh liên PE. Nếu `delay≤1` không có slot bảo vệ. Cùng PE tuân theo ngữ nghĩa validator: dùng thanh ghi nội bộ, không có điều kiện bảo toàn đầu ra liên PE.

**Định lý nâng và bảo toàn minimum-II.** Chiếu một witness gốc bằng cách thay từng nhóm bằng tập tọa độ của nó. Từ bất biến nhóm twin, mọi hoán vị nhãn của nhóm cho cùng tính hợp lệ C1–C3; vì thế có thể nâng tập tọa độ bằng thứ tự chuẩn mà không đổi tính hợp lệ. Với A1, đồ thị xung đột RA cũng được biến đổi đẳng cấu dưới cùng hoán vị và do đó giữ tính tô màu. Ngược lại, nghiệm quotient được nâng chuẩn rồi xác nhận bởi validator độc lập; ứng viên không hợp lệ bị cắt chính xác. Do đó các vòng lặp II nhỏ hơn đều được chứng minh UNSAT trước khi trả về II đầu tiên có witness, nên minimum-II được bảo toàn. Cắt RA luôn loại đúng tập tọa độ quotient đang được nâng; không giả định cắt RA cục bộ.

**Tính đúng của học cục bộ H4-B.** Mỗi cắt nhị phân được học từ một cạnh cụ thể, hai tọa độ cụ thể và vi phạm thời gian/kết nối; điều kiện vi phạm bất biến theo nhãn twin nên không thể loại nghiệm hợp lệ. Mỗi cắt ba biến chỉ áp dụng khi hai đầu cạnh là singleton; biến thứ ba là đúng ô chiếm slot bảo vệ, và singleton hai đầu không thể trùng nhãn với blocker. Nếu không có cắt cục bộ được chứng minh, solver dùng cắt toàn bộ lựa chọn hiện tại. RA cũng chỉ dùng cắt toàn bộ.

## Phản ví dụ và giới hạn chiếu

Không được biến bảo toàn thành một cắt ba biến tùy ý khi đầu cạnh nằm trong nhóm twin. Nếu ô blocker trùng đúng biến chiếm chỗ của đầu nguồn trong cùng nhóm, mệnh đề ba biến có thể rút thành `¬z_source∨¬z_destination` và cấm cả cạnh hợp lệ dù toán tử nguồn không ghi đè chính nó. Nếu chỉ kiểm tra một phép nâng nhãn, một thành viên khác trong nhóm có thể là blocker hoặc không, tùy vị trí của nó. H4 hiện tránh kết luận nhãn nhạy này: A giữ validator/full cut; B chỉ học cục bộ bảo toàn với hai đầu singleton. Nhóm có miền tọa độ khác nhau không được đưa vào quotient.

## Kiểm tra

`test_mr_wp40_h4_quotient.py` so sánh H4-A/B/AB với `minimum_ii_oracle` trên A0 và A1 (`R=0,1,2,4,10`), các mẫu twin star/chain, shared consumer, recurrence, và topology mesh, king, bất đối xứng có hướng. Witness A1 được kiểm tra bởi `strict_ra_validator` và `stage6_validator.check_allocation`.

Lệnh yêu cầu:

```text
/Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python -m pytest -q -p no:cacheprovider tests/minimum_ii/test_mr_wp40_h4_quotient.py tests/minimum_ii/test_mr_wp33_h3_quotient.py
```

Kết quả: **9 passed**.

## Benchmark A1, R=4

Bảng dưới được sinh từ `results_wp40_h4.json`; topology là torus theo kích thước trong input (mặc định 4×4). Các solver cũ không nhận timeout trong API Python, vì vậy runner giám sát tiến trình và dừng ở 8.25 giây (8 giây cộng 0.25 giây grace); H3/H4 nhận giới hạn 8 giây trực tiếp. `TIMEOUT` không đồng nghĩa với bất khả thi.

| Ca | O6 | O6+SB twin | H3 | H4-A | H4-B | H4-AB |
|---|---:|---:|---:|---:|---:|---:|
| BitCount | II=3 (0.00s) | II=3 (0.00s) | II=3 (1.58s) | II=3 (0.01s) | II=3 (0.00s) | II=3 (0.01s) |
| famB_tiny_twin_chains_6 | II=1 (0.00s) | II=1 (0.00s) | II=1 (0.06s) | II=1 (0.00s) | II=1 (0.00s) | II=1 (0.00s) |
| wp29_connected_near_star_24 | timeout (8.26s) | II=5 (0.06s) | timeout (8.00s) | timeout (8.08s) | timeout (8.00s) | timeout (8.12s) |
| high_fanout-24 | timeout (8.26s) | II=6 (0.03s) | timeout (8.00s) | timeout (8.00s) | timeout (8.00s) | timeout (8.00s) |
| famA_med_shared_consumer_24 | timeout (8.26s) | II=6 (2.80s) | timeout (8.00s) | timeout (8.01s) | timeout (8.00s) | timeout (8.01s) |
| long_preservation-24 | II=8 (2.41s) | II=8 (0.43s) | timeout (8.00s) | timeout (8.02s) | timeout (8.00s) | timeout (8.01s) |
| famC_small_random_nontwin_16 | limit (0.00s) | limit (0.00s) | limit (0.00s) | limit (0.00s) | limit (0.00s) | limit (0.00s) |

Trên hai ca nhỏ, các biến thể tìm cùng II; H4 giảm rõ thời gian so với H3 ở `BitCount`. Trên bốn đầu vào 24 nút, H4-A/B/AB đều chạm giới hạn 8 giây, nên phép chiếu hiện tại **chưa xử lý được điểm nghẽn quy mô**. O6+SB twin hoàn tất cả bốn ca lớn (H4 chưa hoàn tất ca nào trong ngân sách). `famC_small_random_nontwin_16` dừng ngay tại giới hạn tìm kiếm II của input, giống nhau ở cả sáu biến thể. Kết quả này là đánh giá âm có ích: chứng minh tính đúng, nhưng H4 hiện chưa phải phương án tăng tốc tổng quát cho các ca 24 nút.

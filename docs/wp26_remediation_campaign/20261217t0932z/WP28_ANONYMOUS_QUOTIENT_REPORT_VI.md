# WP28 — Báo cáo H2 Anonymous Twin Occupancy

## Kết luận

Đã triển khai `o6_h2_anon` như một **phép chiếu occupancy chính xác** cho nhóm structural twins. Mỗi tọa độ chung có biến `y[G,c]`, được định nghĩa tương đương với OR của các literal đặt từng thành viên tại tọa độ đó. Bộ giải vẫn giữ literal đặt có nhãn và toàn bộ C1/C2/O6 C3 hiện hành.

Đây là thí nghiệm H2 có thể kiểm chứng, nhưng chưa phải bộ giải quotient giảm primary variables: `primary_vars` giữ nguyên. Phép chiếu occupancy không thay các biến đặt có nhãn trong SAT. Kết quả bên dưới cho thấy overhead phụ thuộc workload; không có cơ sở để tuyên bố H2 nhanh hơn.

## Mệnh đề đúng đắn

Cho nhóm `G` có `k` nút structural twins, cùng candidate coordinates `C`, và cùng cạnh vào/ra với cùng khoảng cách. Với mô hình placement hiện hành:

1. **Projection/lifting:** mỗi nghiệm có nhãn xác định duy nhất `y[G,c] = OR(v∈G, x[v,c])`. Ngược lại, nghiệm SAT của H2 giữ nguyên `x`; bỏ các `y` thu lại đúng nghiệm nền. Helper `canonical_reconstruct_group` cũng gán `k` tọa độ occupancy phân biệt cho các node theo thứ tự ổn định, khi cần lift một occupancy set độc lập.
2. **C2:** C2 giới hạn tối đa một node trên mỗi `(PE, cycle)`. Vì vậy, không thể có hai thành viên nhóm chiếm cùng tọa độ `(PE, cycle, iteration)`, `y` là occupancy 0/1, và tổng `y` của nhóm bằng `k` nhờ C1.
3. **Dependencies và OR-preservation:** H2 giữ nguyên toàn bộ C3 O6 theo từng node/cạnh. Do đó các ràng buộc topology, timing, preservation, và OR trong C3 không bị xấp xỉ hoặc gộp mất.
4. **A1:** tập placement có nhãn không đổi. Register allocation nhận đúng mapping như mô hình nền; do đó tính khả thi và witness RA không đổi. Nếu chỉ giữ occupancy, canonical lift vẫn hợp lệ khi nhóm là automorphism chính xác và cùng miền placement; hoán vị nhãn là đẳng cấu đồ thị và bảo toàn tập interference/register coloring.

Điều kiện quan trọng cho lift từ occupancy thuần là nhóm phải thật sự hoán vị được: không có cạnh nội bộ giữa thành viên, mọi thành viên có cùng cạnh vào/ra, khoảng cách giống nhau, miền placement giống nhau; mọi ràng buộc ngoài C3 phải bất biến theo hoán vị đó. Nếu RA thêm quy tắc phụ thuộc ID node, hoặc nhóm có miền/kiểu RA khác nhau, cần giữ nhãn hoặc chứng minh bất biến riêng. Bản cài đặt hiện giữ nhãn nên không dựa vào giả định mở rộng này.

## Kiểm tra và so sánh CNF

Differential suite: 20 trường hợp A0/A1 đối chiếu `cgra_bounded_oracle.py`, cùng kiểm tra các fixture witness `near_star-24` và `high_fanout-24` có kết quả Stage6 độc lập thành công. Ba test của WP28 đều pass.

Bảng đo bên dưới là **đếm/lập CNF** tại II nhỏ nhất có miền thời gian nhất quán (không phải II khả thi tối thiểu). `formula_build_seconds` và `python_peak_bytes` đo bước sinh công thức trong tiến trình Python. Không có phép đo solve runtime/RSS đáng tin cậy cho cả hai encoder trên 5 case; runner H2 hết wall timeout ở lượt near-star. Vì thế hai cột runtime solver và peak RSS để null, không suy diễn từ số liệu build.

| Case | II đếm | Encoder | Primary | Auxiliary | Clauses | Literals | Sinh CNF (s) | Python peak (MiB) | Solver runtime / RSS |
|---|---:|---|---:|---:|---:|---:|---:|---:|---|
| near_star-24 | 1 | SB-Twin | 384 | 1112 | 3289 | 8320 | 0.0154 | 0.63 | chưa đo |
| near_star-24 | 1 | H2 | 384 | 1128 | 3576 | 9152 | 0.0141 | 0.56 | chưa đo |
| high_fanout-24 | 1 | SB-Twin | 864 | 2840 | 9218 | 21506 | 0.0474 | 1.40 | chưa đo |
| high_fanout-24 | 1 | H2 | 864 | 2568 | 8388 | 21144 | 0.0371 | 1.33 | chưa đo |
| long_preservation-24 | 1 | SB-Twin | 1536 | 5693 | 19106 | 48724 | 0.1244 | 2.68 | chưa đo |
| long_preservation-24 | 1 | H2 | 1536 | 4712 | 15992 | 44032 | 0.0979 | 2.65 | chưa đo |
| sha11 | 8 | SB-Twin | 10608 | 23203 | 197410 | 586827 | 1.0164 | 30.22 | chưa đo |
| sha11 | 8 | H2 | 10608 | 23205 | 196442 | 585871 | 0.9553 | 30.27 | chưa đo |
| famA_med_shared_consumer_24 | 1 | SB-Twin | 384 | 1286 | 4160 | 10252 | 0.0227 | 0.57 | chưa đo |
| famA_med_shared_consumer_24 | 1 | H2 | 384 | 1160 | 3752 | 9856 | 0.0195 | 0.57 | chưa đo |

Fixture tham chiếu Stage6 (`o6_sb_twin`, r3): `near_star-24` II=5, validator exit 0; `high_fanout-24` II=6, validator exit 0. Đây kiểm tra witness của encoding nền; H2 chưa sinh witness mới cho hai input lớn.

## Tệp kết quả

`results_wp28_h2.json` lưu counts thô, thời gian tạo CNF, Python allocation peak, twin-group sizes và giới hạn phạm vi đo.

# BT-WP03 · Direction B · Tối ưu fanout cao

## 1. Kết luận và phạm vi

`high_fanout-24` có II tối thiểu **6** trong cả A0 và A1 với R=4. II từ 1 đến 5 bất khả thi theo cận dung lượng có tính đến ghi đè OR. Mỗi II từ 6 đến 30 có lịch đã qua kiểm tra độc lập ở cả hai mô hình. Lịch tại II=6 chỉ dùng OR, nên chứng cứ khả thi cũng áp dụng cho A1 với R=0 theo mô hình trừu tượng của kho mã. Mốc Git là `8c0a7d9d5413c94923a905285be4183356a4a37e`, nhánh `bt/wp03`. [Dữ liệu và witness](results_direction_b.json)

## 2. Chẩn đoán dữ liệu lưu trữ

DFG có 24 nút và 23 cạnh khoảng cách 0, tất cả từ nút 0 tới các lá 1–23. Đồ thị không có chu trình. Kiến trúc là lưới 6×6 không nối vòng, gồm 36 PE, bậc ra tối đa 4. ResMII bằng 1. Cận lân cận đóng của hệ thống yêu cầu 24 vị trí trong tối đa 5 PE, loại II=1–4 và bắt đầu O6 tại II=5. Ở II=5, 4 PE lân cận chỉ có 20 vị trí nhận. Đặt lá tại PE nguồn vẫn không đủ vì lần ghi đầu tiên ở PE đó rút ngắn cửa sổ đọc trên cả bốn PE lân cận. [Input lưu trữ](../../official_experimental_campaign/20261216t0443z/inputs/high_fanout-24.json)

Tổng cộng 0/24 trial có chứng cứ khả thi. Có 19 `worker_error` mang lý do `wall_timeout`, một timeout theo lease và bốn `UNKNOWN` từ `exact_temporal_o6`. Chạy lại cấu hình temporal tại SHA ghim trả `TEMPORAL_BUDGET` sau 4 phép thử tại II=2. O6 cục bộ dựng CNF tại II=5 rồi hết 15 giây trong lời gọi SAT đầu tiên, trước RA. Chứng cứ này tái hiện hai đường dẫn khác nhau dẫn đến thiếu kết luận. Các log lưu trữ không định vị được lời gọi cuối của từng worker. [Log gốc](../../official_experimental_campaign/20261216t0443z/MATCHED_BENCHMARK_RAW.jsonl) · [Ledger lỗi](../../official_experimental_campaign/20261216t0443z/EXPERIMENT_FAILURE_LEDGER.csv)

## 3. Tổng quan tài liệu và giả thuyết

SAT-MapIt dùng Kernel Mobility Schedule để tạo miền lịch và mã hóa ràng buộc modulo bằng SAT. Hướng này giữ ngữ nghĩa thời gian, kề PE và bảo toàn dữ liệu của O6. Giả thuyết được kiểm tra là một lần ghi tại PE nguồn đồng thời giới hạn số chỗ nhận của mọi cạnh ra khỏi hub, nên có thể suy ra cận trước khi tạo CNF. [Tirelli và cộng sự, 2024](https://arxiv.org/abs/2402.12834)

Lan truyền `AllDifferent` tận dụng tính đơn ánh giữa phép toán và vị trí tài nguyên. O8 lọc các vị trí có hỗ trợ qua ghép cặp Hall. Với sao 24 nút, dung lượng riêng của các vị trí C2 không phản ánh sự phụ thuộc giữa một writer tại PE nguồn và thời điểm đọc của các lá ở PE khác. O16 gom các guard bảo toàn theo producer và prefix. Công việc này dùng điều kiện ghi đè để suy ra bất đẳng thức dung lượng và dựng lịch cho sao thuần trước khi cấp biến SAT. [López-Ortiz và cộng sự, 2003](https://ijcai.org/proceedings/2003/36) · [O8](../../../src/cgra_hall_filter_o8.py) · [O16](../../../src/cgra_nextwrite_producer_o15_o16.py)

Puget chứng minh rằng thứ tự trên các biến đối xứng có thể chọn đại diện trong các bài toán đơn ánh. Ở đây hoán vị lá được phép khi toàn bộ tập cạnh là một sao khoảng cách 0. Cạnh bổ sung hoặc khoảng cách khác làm mất điều kiện để áp dụng phép dựng đó. [Puget, 2007](https://www.i3s.unice.fr/~regin/Cpl/Papers/v3/inject.pdf)

## 4. Cận kết hợp thời gian và không gian

Đặt `I = II`, `f(u)` là số consumer phân biệt khác chính `u`, và `d(p)` là số PE đích trực tiếp khác `p` của PE nguồn `p`. C3 yêu cầu độ trễ hiệu dụng `Δ = t_v + distance × I − t_u` nằm trong `[1,I]`. Do C2, mỗi PE có tối đa một consumer tại mỗi pha modulo.

- Nếu không có phép toán khác ghi tại `p` trong các pha sau producer, tất cả consumer phải ở ngoài `p`. Có tối đa `d(p) × I` chỗ.
- Nếu lần ghi đầu tiên cách producer `s` pha, với `1 ≤ s ≤ I−1`, mọi cạnh liên PE phải có `Δ ≤ s`. C3 cho phép đọc tại chính pha `s` vì chỉ cấm ghi ở giữa hai đầu cạnh. Có tối đa `d(p) × s` chỗ liên PE và `I−s` chỗ cùng PE. Pha của producer đã có người dùng nên consumer cùng PE không thể có `Δ=I`.
- Khi `d(p) ≥ 1`, tổng `d(p) × s + I−s ≤ d(p) × I`. Khi `d(p)=0`, giới hạn là `I−1`.

Chứng minh dùng pha modulo, nên giữ nguyên với cạnh có khoảng cách lặp khác 0. Đối với cạnh song song, đếm consumer một lần. Mỗi consumer chọn một cạnh làm chứng cứ cho giới hạn của nó. Với `D = max_p d(p) > 0` và `F = max_u f(u)`, mọi nghiệm đòi hỏi `I ≥ ceil(F/D)`. Khi `D=0`, cận là `F+1`. Đây là cận cần cho cả A0 lẫn A1. Chẳng hạn ở II=5, ngay cả khi cùng PE có consumer, tổng nhiều nhất là `4×4 + 1 = 17`. Không đặt consumer cùng PE thì giới hạn là 20. Cả hai đều thấp hơn 23.

## 5. Phép dựng và bảo toàn II tối thiểu

Với sao thuần khoảng cách 0 và `D>0`, chọn một PE bậc ra `D` cho hub tại thời điểm 0. Chọn `F` vị trí đầu theo thứ tự (độ trễ, PE) từ tích `[1,I] × N⁺(p)`, rồi gán theo thứ tự lá đầu vào. Mỗi vị trí có cặp (PE, pha) riêng. Mọi cạnh có độ trễ hợp lệ và đúng hướng trên kiến trúc. PE hub chỉ có chính hub, nên mỗi khoảng bảo toàn mở trước lúc đọc đều trống. Không có cạnh cùng PE cần IR. Tại II=6, hub ở PE 7 và các lá trải trên PE 1, 6, 8, 13. Tổng số vị trí nhận là 24, trong đó lịch dùng 23.

Trong CNF O6, vị trí hợp lệ mở đúng kênh PE và các cực của ngưỡng thời gian, đồng thời thỏa mọi mệnh đề bảo toàn vì không có writer được chọn trong khoảng bảo toàn. Sắp thứ tự lá là hợp lệ vì các phép hoán vị lá bảo toàn mọi cạnh, vị trí đã chiếm, writer tại mỗi pha và nhu cầu RA. Phép dựng cho một witness ngay tại cận dưới hoặc tại `min_ii` nếu người gọi yêu cầu cao hơn. Với đồ thị còn lại, bộ giải chỉ tăng điểm bắt đầu theo cận đã chứng minh rồi chuyển toàn bộ đồ thị sang O6, giữ encoder ngưỡng và RA của O6. Vì mọi II bị bỏ qua đều bất khả thi, điểm khả thi đầu tiên vẫn là II tối thiểu. [Mã triển khai](../../../src/cgra_bt_direction_b_fanout.py)

## 6. Kiểm thử và xác thực độc lập

Oracle vét cạn cho kết quả trùng khớp trên 32 sao nhỏ với liên kết có hướng ở A0, A1/R0 và A1/R1, tổng 96 so sánh. Có thêm năm cấu hình bất đối xứng với cạnh giữa các lá, cạnh khoảng cách khác nhau, cạnh tự lặp hoặc producer thứ hai. Chúng đi qua O6 và tiếp tục khớp oracle. Ca một PE kiểm tra R=0 thất bại và R=1 cấp IR thật. Bộ kiểm thử mới có 39 ca đạt. Chạy chung với các bộ regression O6 RA, O8 và O15/O16 có 104 ca đạt.

`strict_ra_validator.validate_abstract_placement` kiểm tra C2, hướng cạnh, độ trễ và ghi đè. `stage6_validator.check_allocation` tái tính live range, đồ thị giao thoa và kênh OR/IR từ witness A1. Cả hai được gọi trên mọi witness A1 thành công trong benchmark. Kiểm tra A0 dùng trình xác thực placement. [Kiểm thử](../../../tests/minimum_ii/test_bt_direction_b_fanout.py)

## 7. Benchmark cục bộ và profile O6

Một lượt cho mỗi cặp trên macOS arm64 với Python 3.15, A1/R4 và `max_ii` theo input. Mỗi bộ giải chạy trong tiến trình riêng, cùng timeout RA 5 giây và giới hạn wall 15 giây. Thời gian dưới đây đo quanh lời gọi solver với `tracemalloc`. Xác thực diễn ra sau phép đo. JSON lưu đỉnh bộ nhớ Python, RSS của tiến trình hoàn tất, số liệu SAT, chứng cứ và SHA-256 input.

| Input | II Direction B | Giây Direction B | II O6 | Giây O6 |
|---|---:|---:|---:|---:|
| high_fanout-24 | 6 | 0,00124 | — | hết 15 giây |
| high_fanout | 3 | 0,00043 | 3 | 0,03466 |
| sha11 | 8 | 1,609 | 8 | 1,607 |
| long_pres_16 | 6 | 0,195 | 6 | 0,197 |
| scale_24 | 9 | 5,880 | 9 | 5,800 |
| long_preservation-24 | 8 | 4,380 | 8 | 4,238 |
| sparse_recurrence-24 | 24 | 0,0291 | 24 | 0,0299 |

Profile encoder O6 sau lan truyền miền trên `high_fanout-24`. Tổng biến là số literal placement còn lại cộng các biến phụ. ID tối đa xấp xỉ quy mô nhưng có thể có lỗ do loại literal.

| II | Placement | C1 clauses | C2 clauses | C3 clauses | Biến phụ C1/C2/C3 | ID tối đa |
|---:|---:|---:|---:|---:|---:|---:|
| 5 | 4.176 | 12.456 | 11.808 | 19.185 | 4.152 / 3.996 / 1.100 | 13.424 |
| 6 | 5.004 | 14.940 | 14.148 | 23.348 | 4.980 / 4.788 / 1.159 | 15.931 |
| 10 | 8.316 | 24.876 | 23.508 | 40.000 | 8.292 / 7.956 / 1.395 | 25.959 |
| 20 | 16.596 | 49.716 | 46.908 | 81.630 | 16.572 / 15.876 / 1.985 | 51.029 |
| 30 | 24.876 | 74.556 | 70.308 | 123.260 | 24.852 / 23.796 / 2.575 | 76.099 |

Chạy O6 cố định tại II=6 thu được witness hợp lệ sau 7,206 giây, trong đó SAT mất 6,864 giây và RA khoảng 0,000224 giây. Phép đo này cấp sẵn II=6 cho O6. Dòng O6 trong bảng bắt đầu từ cận gốc và bị kẹt tại II=5.

Từ II=5 đến 30, số clause tăng từ 43.449 lên 268.124. C3 có nhiều clause nhất tại mỗi II được đo, còn phần lớn biến phụ đến từ hai mã hóa at-most-one C1/C2. Các ngưỡng O6 nén hỗ trợ thời gian, nhưng việc chứng minh bất khả thi vẫn phải kết hợp sức chứa C2 với bảo toàn C3 trên nhiều lá hoán đổi được. Lần chạy tối thiểu O6 dừng tại SAT trước khi có mẫu để chuyển sang RA. Witness tại II=6 có 23 cạnh OR và 0 producer IR. Với đồ thị này, mọi lifetime IR có thể có đều thuộc hub duy nhất, nên R=4 đủ cho bất kỳ placement A0 hợp lệ trong mô hình A1 trừu tượng. [Số liệu chi tiết](results_direction_b.json)

## 8. Tái lập và giới hạn kết luận

Từ checkout tại SHA ghim, chép bốn tệp của gói vào cây làm việc. Lệnh regression dùng môi trường Python chỉ định:

```sh
/Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python -B -m pytest -p no:cacheprovider -q \
  tests/minimum_ii/test_bt_direction_b_fanout.py \
  tests/minimum_ii/test_marathon_o6_ra.py \
  tests/minimum_ii/test_overnight_o8.py \
  tests/minimum_ii/test_overnight_o15_o16.py
```

Để tái chạy benchmark, nạp input bằng `src.cgra_a1_official_runner._load_input`, gọi `solve_fanout_aware_min_ii` và `solve_compact_min_ii` với cùng `register_count`, `max_ii` và `ra_timeout_seconds=5`. Để lặp sweep, đặt `min_ii=max_ii` lần lượt từ 1 tới 30 với `register_count=None` và 4. Để đếm CNF, dựng miền bằng `tight_offset_time_domains` và `build_sparse_placements`, áp dụng `symmetry_anchor_candidates` rồi `prune_placements(..., "combined")` rồi đếm đầu ra của `_iter_c1_stream`, `_iter_c2_stream` và `iter_compact_c3_clauses` với chế độ O6. Chuyển `next_var` giữa các encoder, dùng AMO `hybrid` với ngưỡng 6, và chuyển vị trí cùng chứng cứ cấp phát vào hai trình xác thực ở mục 6.

Kết quả hiệu năng là một lượt trên máy cục bộ. Các chênh lệch nhỏ ở những ca đi qua O6 chưa đủ để suy ra hồi quy hoặc tăng tốc. Phép dựng trực tiếp áp dụng cho sao thuần khoảng cách 0 trên mô hình A0/A1 trừu tượng với truyền trực tiếp qua liên kết có hướng. Kiến trúc có routing nhiều hop, giới hạn broadcast hoặc quy tắc writer khác cần chứng minh và xác thực riêng. [Kết quả JSON](results_direction_b.json)

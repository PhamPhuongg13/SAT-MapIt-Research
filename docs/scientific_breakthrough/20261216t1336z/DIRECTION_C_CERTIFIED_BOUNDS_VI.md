# BT-WP04 — Direction C · Cắt tỉa II thấp bằng chứng chỉ

## 1. Mục tiêu và phạm vi

Trên commit `8c0a7d9d5413c94923a905285be4183356a4a37e`, nhánh `bt/wp04`, Direction C chứng minh một đoạn II bất khả thi bắt đầu từ 1, rồi giao phần còn lại cho O6. Mục tiêu thực nghiệm là đo phần chi phí chứng minh UNSAT mà lớp chứng chỉ này có thể loại bỏ so với O6 mặc định. O6 mặc định đã có tiền xử lý chứng nhận và kiểm tra Hall, nên số II được chứng nhận bởi Direction C và số lượt O6 thực sự tiết kiệm là hai đại lượng khác nhau.

A0 dùng phép đặt có độ trễ đơn vị, kết nối PE có hướng và quy tắc bảo toàn đầu ra khi truyền khác PE. A1 thêm cấp phát thanh ghi `M_abstract` vào cùng tập điều kiện A0. Với cạnh `(u,v,d)`, lịch hợp lệ thỏa `1 ≤ t(v) − t(u) + d·II ≤ II`. Hai phép toán khác nhau phải chiếm hai ô `(PE, t mod II)` khác nhau. Cạnh DFG nối hai nút đặt trên cùng PE hoặc trên hai PE có liên kết trực tiếp đúng hướng.

## 2. Tổng quan tài liệu

- Rau (1994) xây dựng ResMII từ nhu cầu tài nguyên theo chu kỳ và RecMII từ tỷ số tổng độ trễ trên tổng khoảng cách lặp. Ở đây mỗi phép toán chiếm đúng một ô PE và mỗi cạnh có cận dưới độ trễ bằng 1, nên công thức chuyên biệt tính được bằng số nguyên. [Iterative Modulo Scheduling](https://courses.grainger.illinois.edu/ece511/Fa2004/papers/Rau.1994.MICRO.pdf)
- Park, Fan, Kudlur và Mahlke (2006) đặt bài toán ánh xạ vòng lặp vào không gian–thời gian modulo của CGRA và xét chi phí định tuyến. Direction C suy ra cận sức chứa từ ánh xạ đồ thị theo đúng quy tắc một liên kết trực tiếp của O6. [Modulo Graph Embedding](https://web.eecs.umich.edu/~mahlke/courses/583w24/lectures/Apr3/group21_paper.pdf)
- Tirelli và cộng sự (2024) dùng Kernel Mobility Schedule cùng DFG và mô tả CGRA để lập công thức SAT. Direction C kiểm tra các điều kiện cần trước khi xây công thức O6, giữ bộ giải và bước kiểm tra nghiệm hiện có. [SAT-Based Exact Modulo Scheduling Mapping for Resource-Constrained CGRAs](https://arxiv.org/abs/2402.12834)
- Johnson (1977) dùng thế đỉnh để đổi trọng số cung sang không âm, bảo toàn thứ tự độ dài của các đường có cùng đầu mút. Direction C dùng kỹ thuật này để tính cửa sổ thời gian tương đối. [Efficient Algorithms for Shortest Paths in Sparse Networks](https://bohr.wlu.ca/hfan/cp412/references/p1-johnson.pdf)

## 3. Chứng minh cận tài nguyên, chu trình và thời gian

- **ResMII.** Có đúng `|PE|·II` ô tài nguyên. Tính đơn ánh của phép đặt cho `|V| ≤ |PE|·II`, suy ra `II ≥ ceil(|V|/|PE|)`. Chứng chỉ lưu số nút và số PE.
- **RecMII chính xác.** Cộng cận dưới thời gian quanh chu trình có hướng `C` triệt tiêu tất cả thời điểm, cho `II·Σ_C d ≥ |C|`. Các cạnh khoảng cách 0 tạo DAG theo hợp đồng đầu vào của O6, nên mọi chu trình có `Σ_C d > 0`. Ngược lại, nếu mọi chu trình thỏa bất đẳng thức thì đồ thị cận dưới với trọng số `1 − d·II` không có chu trình dương. Bellman–Ford tìm được thế nguyên thỏa các cận dưới. Vì vậy ngưỡng nguyên của hệ cận dưới là `max_C ceil(|C|/Σ_C d)`, bằng 0 nếu DFG không có chu trình. Mã tái sử dụng tìm kiếm nhị phân trong từng SCC với phép thử chu trình dương. Chu trình đơn dài tối đa bằng kích thước SCC, nên kích thước SCC đủ làm cận trên cho phép tìm kiếm. Chứng chỉ chứa các cạnh gốc có thứ tự, tổng độ trễ và tổng khoảng cách.
- **Ràng buộc sai phân hai phía.** Với mỗi cạnh, thêm cung `u→v` trọng số `(1−d)·II` và cung `v→u` trọng số `d·II−1`. Mỗi cung `a→b` trọng số `w` biểu diễn `t(b)−t(a) ≤ w`. Tổng trọng số âm trên một chu trình dẫn tới `0 < 0` dưới dạng `0 ≤ Σw < 0`. Nếu Bellman–Ford hội tụ, các thế nguyên của nó thỏa cả hai phía. Chứng chỉ âm chứa danh sách cung và tổng trọng số tại II đang xét. Kiểm tra này có thể loại DAG: một đường dài ba cạnh song song với một cạnh tắt cùng đầu mút buộc `II ≥ 3`.

## 4. Chứng minh cận theo PE và phạm vi thanh ghi

- **Quả cầu PE có hướng.** Từ nút gốc `u`, mỗi đường DFG dài tối đa `k` ánh xạ thành một bước đi PE có tối đa `k` lần đổi PE, vì cạnh trên cùng PE chỉ giữ nguyên vị trí. Mỗi PE trong quả cầu bán kính `k` cho tối đa `II` pha. Mọi nút trong quả cầu DFG, kể cả gốc, cần một ô riêng. Nếu số nút lớn hơn `II·max_p |B_PE(p,k)|`, mọi cách chọn PE cho gốc đều bất khả thi. Đi ngược cả hai đồ thị cho cận tương ứng theo in-degree. Chứng chỉ ghi gốc, hướng, bán kính, tập nút, kích thước quả cầu theo từng PE và sức chứa. Cận này dùng toàn bộ độ rộng thời gian modulo `II`; phép kiểm tra kế tiếp thu hẹp các pha đối với láng giềng trực tiếp.
- **Sức chứa cục bộ cho fanout và in-degree.** Gọi `D(a,b)` là độ dài đường ngắn nhất trong đồ thị sai phân. Cộng bất đẳng thức dọc đường cho `−D(v,u) ≤ t(v)−t(u) ≤ D(u,v)`. Sau khi chiếu từng cửa sổ nguyên xuống modulo `II`, lấy hợp pha `S` của các láng giềng khác gốc. Với gốc ở PE `p`, số ô ứng viên tối đa là `(1+deg_dir(p))·|S| − [0∈S]`. Số hạng cuối bỏ ô của gốc. Nếu số láng giềng phân biệt vượt sức chứa tối đa theo mọi PE, II bất khả thi. Ví dụ, ba nút bị các chu trình hai cạnh ép vào cùng một pha tương đối ở II=2 cần ba PE cho pha đó, dù quả cầu hai PE có bốn ô qua cả hai pha. Chứng chỉ lưu cửa sổ theo nút, hợp pha và sức chứa theo PE. Có thể tái tính cửa sổ trực tiếp từ đầu vào bằng đường đi ngắn nhất. Cạnh lặp không nhân số láng giềng và cạnh tự nối vẫn tham gia kiểm tra thời gian.
- **A1.** Mọi ánh xạ A1 hợp lệ cũng thỏa các điều kiện A0 trên. Trong `M_abstract`, một giá trị truyền cùng PE chỉ cần thanh ghi nội bộ khi có ghi đè ở bước trung gian, và nhiều cạnh có thể dùng chung giá trị của một producer. Số cạnh hoặc fanout riêng lẻ vì vậy không chứng minh số thanh ghi cần. Gói này bỏ qua cận riêng về áp lực thanh ghi.

## 5. Tích hợp và xác minh

`certified_lower_ii_bound` trả về cận dưới nguyên. `certified_bounds_report` trả về cận cùng các chứng chỉ. Chứng chỉ ResMII và RecMII bao phủ toàn bộ tiền tố tới `ii` của chúng. Các chứng chỉ khác áp dụng cho từng II, nên mã kiểm tra liên tiếp từ `max(1, ResMII, RecMII)` đến khi gặp II đầu tiên chưa bác bỏ được hoặc hết miền. Khi người gọi không đặt trần cho báo cáo, phép kiểm tra dừng muộn nhất ở `|V|` (ít nhất là 1). Một lần vượt qua kiểm tra là điều kiện cần của nghiệm. Khi đã loại toàn bộ miền yêu cầu, wrapper trả `SEARCH_LIMIT_REACHED`. Nếu còn ứng viên, wrapper gọi O6 hiện có từ cận đã chứng minh và giữ trạng thái của O6.

Bộ kiểm thử chuyên biệt có 132 ca đạt. Oracle độc lập xác định tối ưu trên 120 đồ thị nhỏ cho mỗi mô hình A0 và A1, tổng cộng 240 phép so sánh và 0 lần cắt sai. Các đồ thị có liên kết bất đối xứng, cạnh tự nối, chu trình, fanout và lịch A1 cài trước tại II bằng số nút để bài toán có nghiệm trong miền oracle. Ca riêng kiểm tra cạnh song song mâu thuẫn, đồ thị rỗng, hướng vào/ra, chu trình âm, chứng chỉ hai bước, xung đột một pha và kết quả wrapper với `R ∈ {0,1,4}`.

## 6. Thiết kế thực nghiệm và cách đọc số liệu

Nguồn đầu vào là bảy tệp trong manifest campaign chính thức `20261216t0443z` đã đối chiếu SHA-256, cùng toàn bộ 24 ca `dev` trong manifest Challenge Suite V3 `20261216t0254z`. Hai cohort có thể chứa cùng đồ thị. Thống kê theo hàng, giữ nguồn và checksum riêng của từng hàng. Các liên kết mesh và torus dùng bốn hướng, king thêm bốn đường chéo, và torus cuộn qua biên. Mỗi cặp chạy đúng một lần, tuần tự, trong hai tiến trình riêng trên máy cục bộ, A1/R4, Glucose 3, giới hạn RA 5 giây và giới hạn tường 8 giây mỗi tiến trình. Cả hai bắt đầu từ `min_ii=1` với `max_ii=max(30,target_ii,lower_bound+2,max_ii đầu vào)` trên các trường có mặt. Phiên bản Python, PySAT, hệ điều hành và chi tiết từng lượt có trong JSON.

Để lập lại phép đo, gọi `solve_compact_min_ii` rồi `solve_certified_bounds_o6_min_ii` trên cùng bộ đầu vào. Dùng `perf_counter` quanh toàn bộ lời gọi, bao quanh `cgra_v3_research.certified_lower_bound` để đo tiền xử lý, và ghi thời điểm bắt đầu mỗi lần `cgra_v3_research.tight_offset_time_domains` của vòng O6 bên ngoài. Hiệu giữa hai mốc II liên tiếp gồm dựng miền, lan truyền, mã hóa SAT, giải và RA nếu có. Khi đã chuyển sang II tiếp theo, II trước đó đã bị bác bỏ. Nếu hết thời gian, các II trước đó vẫn có bằng chứng hoàn thành, còn II đang xử lý giữ trạng thái timeout. Thời gian chứng minh UNSAT bằng các lượt II bên ngoài nằm trong `proved_lower_ii_attempt_wall_s`; thời gian tiền xử lý có cả công việc trên II sống sót, nên báo riêng ở `prepass_s`. II dưới cận đầu vào của O6 không có lượt giải riêng. Giảm thời gian được tính bằng `1 − T_DirectionC/T_O6` cho các cặp có cùng tối ưu đã chứng minh. Nghiệm được đối chiếu với validator ánh xạ và cờ chứng minh của bộ cấp phát O6.

## 7. Kết quả đo

| Đầu vào chuẩn | II tối ưu | Cận Direction C | Tiền xử lý O6 (s) | II thấp UNSAT (s và % của O6) | O6 (s) | Direction C + O6 (s) |
|---|---:|---:|---:|---:|---:|---:|
| `sha11` | 8 | 8 | 0,046 | 0,000 (0,0%) | 0,273 | 0,266 |
| `long_pres_16` | 6 | 6 | 0,006 | 0,000 (0,0%) | 0,026 | 0,026 |
| `high_fanout` | 3 | 3 | 0,002 | 0,000 (0,0%) | 0,006 | 0,006 |
| `scale_24` | 9 | 4 | 0,007 | 0,608 (49,4%) | 1,231 | 1,269 |
| `long_preservation-24` | 8 | 2 | 0,011 | 1,859 (93,9%) | 1,980 | 1,987 |
| `high_fanout-24` | Timeout | 5 | 0,008 | 0,000 (đã hoàn tất) | 8,000 | 8,000 |
| `sparse_recurrence-24` | 24 | 24 | 0,002 | 0,000 (0,0%) | 0,006 | 0,007 |

Trong sáu ca chuẩn có tối ưu khớp, O6 dành 2,467 s, tức 70,1%, cho các lượt II thấp UNSAT sau tiền xử lý. Chi phí tập trung ở `scale_24` và `long_preservation-24`. Tổng thời gian lần lượt là 3,522 s cho O6 và 3,562 s cho wrapper.

Trong 24 ca dev, cả hai biến thể tìm cùng tối ưu ở 9 ca, chứng minh hết miền giới hạn ở 3 ca và chạm trần thời gian ở 12 ca. Tổng thời gian O6 đã dùng để bác bỏ các II hoàn tất trên các ca dev chạm trần là 11,601 s. Xem các mốc II và trạng thái từng ca trong [results_direction_c.json](results_direction_c.json).

Direction C chứng nhận 480 cặp đầu vào–II trước khi giao cho O6 hoặc trả hết miền. Số lượt II bên ngoài mà O6 mặc định đã thử và wrapper bỏ được là **0**. Trên 15 cặp có cùng tối ưu, tổng thời gian tăng 0,9% với wrapper. Phép đo này chưa cho thấy lợi ích về thời gian trên các ca có tối ưu đã chứng minh.

## 8. Kết luận và giới hạn

Lớp chứng chỉ là một tiền xử lý an toàn cho mô hình O6 đã kiểm toán. O6 mặc định vốn áp dụng cận thành phần PE, lân cận một bước, ràng buộc thời gian và lan truyền. Truyền `min_ii` cao hơn có thể bỏ các lượt giải bên ngoài, nhưng tiền xử lý của O6 vẫn chạy từ cận gốc khi wrapper giao việc cho O6. Vì vậy phần thời gian UNSAT đo được ở các II khó có thể nằm ngoài sức chứng minh của các cận Direction C. Mỗi trường hợp timeout chỉ cung cấp số đo tới thời điểm dừng. Một lượt trên mỗi biến thể đủ để quan sát số II đã thử, còn sai khác thời gian nhỏ có thể đến từ nhiễu đo. Phạm vi chứng minh gắn với độ trễ đơn vị, truyền trực tiếp và ánh xạ ô modulo của O6.

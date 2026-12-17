# WP48 — Đánh giá độc lập chứng minh WP47 G-Lite v2

**Cơ sở kiểm tra:** `6bf3ffa1e502de16b8f096087a986f30c27d8710` (`mr/wp48-proof`).
**Phạm vi:** bản nháp `WP47_GLITE_V2_ADMISSIBILITY_DRAFT_VI.md` và sáu triển khai được chỉ định. Các kết luận toán học dưới đây chỉ áp dụng cho mô hình mã định nghĩa: độ trễ toán tử 1, một nút trên mỗi `(PE, phase)`, liên kết có hướng, `read_before_write`, C3 loại đúng các lần ghi ở chu kỳ trung gian nghiêm ngặt, và `M_abstract` của `register_allocator_verified.py`. Đây không phải chứng nhận ISA vật lý hay tính đầy đủ khi hết thời gian/ngân sách.

## Kết luận theo từng thành phần

| # | Thành phần | Phân loại | Kết luận |
|---|---|---|---|
| 1 | Miền thời gian chặt và chuẩn hóa (`tight_offset_time_domains`) | `PROVED` | Bao phủ mọi witness sau chuẩn hóa theo thành phần; negative cycle là chứng chỉ UNSAT. |
| 2 | Bổ đề first-overwrite | `PROVED` | Ràng buộc khoảng cách đúng với C3 và thứ tự đọc-trước-ghi. |
| 3 | Topology có hướng, bất đối xứng | `PROVED` | Dùng đúng cung `source_PE → target_PE`; không dùng đối xứng hay tính chuyển vị. |
| 4 | Cạnh song song với khoảng cách phụ thuộc khác nhau | `PROVED` | Tất cả delta cho cùng consumer phải hợp lệ tại cùng một thời điểm đích. |
| 5 | Recurrence tự thân | `PROVED` | Không tính là consumer khác; vẫn được giữ trong hệ ràng buộc thời gian đầy đủ. |
| 6 | Nới lỏng matching consumer→slot | `PROVED` | Witness tạo matching; matching đủ không bị diễn giải thành witness toàn cục. |
| 7 | Cận rẻ về sức chứa fanout | `PROVED` | Cận trên số slot reachable; vượt cận thì refute hợp lệ. |
| 8 | Bỏ qua matching với fanout nhỏ | `PROVED` | Chỉ bỏ một phép loại; không loại trường hợp khả thi. |
| 9 | Tương đương cache matching | `PROVED` | Khóa chứa toàn bộ đồ thị hai phía có nhãn consumer và tập slot kề. |
| 10 | Hết ngân sách và fallback chính xác | `PROVED` | `None` kích hoạt matching chính xác; không dùng kết quả dở dang để refute. |
| 11 | Cấu tạo pure-star tối thiểu II | `PROVED` | Đúng cho complete star khoảng cách 0 trong miền II được yêu cầu; giới hạn phạm vi nêu dưới đây. |
| 12 | Cấp phát thanh ghi trong `M_abstract` | `PROVED` | Coloring đồ thị giao thoa là quyết định chính xác cho mô hình trừu tượng được mã hóa. |
| 13 | `SB-Twin`: soundness và bảo toàn quỹ đạo | `PROVED` | Hoán vị twin là tự đẳng cấu; ladder chỉ chọn một thứ tự đại diện. |
| 14 | Soundness `SB-Stab` | `PROVED` | Chỉ loại các PE cùng quỹ đạo dưới tự đẳng cấu topology cố định anchor; abort thì không cắt miền. |

## Đối chiếu chứng minh và mã

### 1. Miền thời gian chặt và chuẩn hóa

Với mỗi cạnh `(u,v,d)`, bất đẳng thức `1 ≤ t_v + dI − t_u ≤ I` tương đương hai cung chênh lệch có trọng số `(1−d)I` và `dI−1` trong `src/cgra_domain_stage6.py`. Tổng trọng số chu trình âm làm hệ bất khả thi; Bellman–Ford trả chu trình âm. Các thành phần yếu độc lập trong hệ này. Với một thành phần, nếu nút `a` được chọn làm nút có thời gian 0, đường đi ngắn nhất cho cận trên của `t_v−t_a`, đường ngắn nhất ngược cho cận dưới. Mã lấy bao lồi nguyên của các miền theo mọi anchor khả dĩ; phép nới rộng này không bỏ nghiệm. Nút có cạnh vào khoảng cách 0 không thể có thời gian nhỏ nhất bằng 0 vì latency là 1, nên loại nó khỏi tập anchor là đúng.

Tịnh tiến chung giữ nguyên pha; chọn thời điểm nhỏ nhất của thành phần lớn nhất làm 0. Mỗi thành phần còn lại có thể được tịnh tiến theo bội của `I` để thời điểm nhỏ nhất nằm trong `[0,I−1]`, đúng với `phase_slack`. Thành phần bị cô lập cũng được xử lý bởi cùng quy tắc. Việc domains độc lập có thể chứa tổ hợp không đồng thời khả thi chỉ làm search rộng hơn, không làm cận fanout mạnh sai.

### 2–5. Overwrite, hướng, cạnh song song và recurrence

Gọi `s` là bước đầu tiên sau producer có một lệnh khác trên cùng PE, hoặc `I` nếu không có lệnh như vậy. Consumer cùng PE phải nằm sau slot producer và trước cuối vòng: `s ≤ delta < I`. Consumer ở PE khác phải là hàng xóm có hướng. Nếu `delta > s`, lệnh tại `s` đã ghi đè ROUT trước khi consumer đọc; do đó `1 ≤ delta ≤ s`. Trường hợp `delta=s` được phép bởi kiểm tra strict-intermediate của C3 và semantics read-before-write. Đây chính là hai nhánh trong `_producer_capacity_v2`.

Các consumer phân biệt chiếm slot `(PE, phase)` khác nhau; slot producer bị loại rõ ràng. Với parallel edges đến cùng consumer, vị trí consumer là một, nhưng từng `d` tạo một `delta` riêng; mã gom toàn bộ khoảng cách và đòi từng delta thỏa điều kiện. Self-edge không sinh consumer mới và không tăng fanout. Nó vẫn có mặt trong `tight_offset_time_domains`, C3 và RA; self-recurrence không hợp lệ làm hệ thời gian báo UNSAT, còn việc bỏ nó khỏi matching chỉ là nới lỏng an toàn.

### 6–10. Matching và tối ưu cận

Tại mỗi `(source_time, source_PE, overwrite)`, tập cạnh consumer→slot của mã là hợp các vị trí đích qua mọi `target_time` trong domain mà thỏa **tất cả** parallel deltas. Một witness chọn đúng một cạnh cho mỗi consumer, và uniqueness tài nguyên bảo đảm các slot khác nhau; vậy witness tạo matching đầy đủ. Mã tính maximum matching trên đồ thị nới lỏng này. Nếu maximum nhỏ hơn số consumer ở mọi view thì witness không thể tồn tại. Matching đầy đủ chỉ là điều kiện cần, không được dùng làm kết luận khả thi.

Cận rẻ `(deg⁺(p)+1)I−1` đếm tối đa `I` slot trên mỗi PE kề và `I` slot trên source PE rồi trừ slot producer; lấy max trên source PE vẫn là cận trên với topology bất đối xứng. `max_pe_degree+1` chỉ quyết định bỏ matching khi fanout nhỏ; phép bỏ này có thể yếu hơn nhưng không phát biểu UNSAT. Do đó không có giả định monotonic theo II.

Cache dùng tuple đầy đủ `(consumer, sorted(neighbor_slots))`; hai view có khóa giống nhau có cùng đồ thị hai phía và cùng matching number. Không có giả định hoán vị PE. `_matching_size_budgeted` trả `None` khi vượt 256 bước; `_producer_capacity_v2` sau đó gọi `_matching_size` không giới hạn để lấy giá trị chính xác. Đây là fallback sound nhưng có thể tốn thời gian; ngân sách không phải bảo đảm thời gian tối đa.

### 11. Pure-star construction

Với pure star có `F=n−1` lá, degree topology cực đại `D>0`, lập luận first-overwrite cho witness bất kỳ cho `F ≤ D·s + (I−s) ≤ D·I`; do `D≥1`, cận `ceil(F/D)` là cần. Constructor chọn PE có `D` hàng xóm ra, đặt hub ở thời điểm 0, rồi gán các lá vào slot `neighbor × delay`, `delay=1..I`. Không lá nào trên PE hub, mọi cạnh có delta trong `[1,I]`, và không có cạnh lá đi ra; `validate_mapping` kiểm tra witness trước khi trả. Vì mọi cạnh star đều cross-PE, `M_abstract` không tạo live range IR, nên R hữu hạn kể cả 0 không cản witness này. Khi `D=0`, constructor không áp dụng cấu tạo mà dùng fallback. Chỉ complete star khoảng cách 0 được nhận; star có cạnh phụ hoặc recurrence không thuộc chứng minh này.

### 12. `M_abstract`

`validate_edges` tính `delta`, kiểm tra connectivity có hướng và C3. Trong `M_abstract`, same-PE producer cần IR đúng khi có một lệnh ghi trong strict intermediate cycles; live range là cung tròn từ chu kỳ producer đến `start+delta`, nhiều consumer của cùng producer gộp bằng endpoint lớn nhất. `is_overlap` xét giao chu kỳ theo các bản dịch `−I,0,I`, với endpoint mở cho read-before-write. Do đó `build_interference_graphs` là đồ thị xung đột chính xác; `color_interference_graph` dùng tìm kiếm coloring đầy đủ, xác minh hậu điều kiện, và phân biệt timeout khỏi UNSAT. Kết luận chỉ nói về `M_abstract` này, không nâng lên mô hình single-destination/ISA.

### 13. `SB-Twin`

`detect_structural_twin_groups` so sánh đa tập cạnh vào/ra có giữ distance; nút tự thân được đánh dấu riêng. Nó chỉ ghép nút không có cạnh trực tiếp giữa chúng. Vì vậy đổi chỗ hai thành viên giữ nguyên toàn bộ cạnh (kể cả parallel edge và recurrence), tức là tự đẳng cấu DFG. Encoder chỉ áp thứ tự khi coordinate sets của mọi thành viên trùng khớp; nếu không, bỏ SB. Với one-hot placement, mọi hoán vị của các tọa độ giữa twin là nghiệm tương đương; tồn tại đại diện có thứ tự tăng. Ladder mã hóa đúng điều kiện chỉ số tăng nghiêm ngặt và các cận prefix/suffix. Trường hợp `m<k` sinh mệnh đề rỗng đúng vì không thể đặt k nút vào dưới k tọa độ.

### 14. `SB-Stab`

Bộ lọc chỉ chạy khi đúng một nút bị ghim vào một PE và mọi nút còn lại có cùng tập tọa độ `(cycle, iteration)` trên từng PE. Nó chọn một nút kề anchor; tập PE hợp lệ là anchor PE cộng các hàng xóm ra/vào tương ứng, bất biến dưới mọi tự đẳng cấu topology cố định anchor. `compute_stabilizer_neighbor_orbits` nhóm theo khoảng cách ra/vào và bậc, sau đó backtrack kiểm tra đầy đủ tính kề có hướng giữa các đỉnh đã gán; hoàn tất mỗi song ánh cho một tự đẳng cấu. Mọi cung giữa hai đỉnh phân biệt đã được kiểm tra; self-loop cũng được bảo toàn vì bậc vào/ra giữ nguyên. Hợp các ảnh thu được chính là quỹ đạo candidate. Chọn một đại diện quỹ đạo bảo toàn ít nhất một nghiệm: áp dụng cùng tự đẳng cấu lên mọi PE của mapping giữ domains (do kiểm tra uniform), occupancy, liên kết có hướng, thời gian, quan hệ same-PE và coloring RA. Nếu vượt `max_visits` hoặc topology quá lớn, hàm trả toàn bộ candidates, không prune. Do đó cap chỉ giảm hiệu năng.

## Counterexample search và xác minh

Đã thêm `tests/minimum_ii/test_mr_wp48_proof_adversarial.py`, dùng `minimum_ii_oracle`, `fixed_ii_witness`, `strict_ra_validator` và `stage6_validator`. Bộ fixture bao gồm topology bậc ra 0; đồ thị rời; topology có hướng không phải torus; fanout cao; cạnh song song với `d=1,2`; DAG dày với cả `d=0,1,2`; ID không liên tục `[10,25,42,99]`; và một pure star khả thi để kiểm tra witness/RA. Oracle A1 được so cho `R=0,1,2,4`; kiểm tra relabeling cả oracle, cận và đường solver có SB-Stab bật. Cận được đối chiếu với fixed-II witness A0 tại 12 tổ hợp fixture/II, và không refute witness nào.

Lệnh bắt buộc chạy trên base pinned:

```text
/Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python -m pytest -q -p no:cacheprovider tests/minimum_ii/test_mr_wp48_proof_adversarial.py tests/minimum_ii/test_mr_wp47_glite_bound.py
```

Kết quả: `7 passed in 0.11s` (5 test mới, 2 test WP47). Test WP47 hiện có bổ sung 240 fixed-II generated A0 checks và 16 pure-star A1 oracle checks. Không tìm thấy counterexample trong phạm vi đã chạy; không phát hiện lỗi nguồn nên không sửa source. Đây là tìm kiếm hữu hạn hỗ trợ kiểm tra tương ứng mã, không thay thế các chứng minh ở trên và không mở rộng phạm vi topology/II tùy ý.

## Phạm vi và giả định loại trừ

Các kết luận không áp dụng cho physical ISA, `write_before_read`, latency không đồng nhất, routing nhiều hop, register allocator khác `M_abstract`, hoặc khẳng định solver luôn kết thúc trong thời gian hữu hạn. `max_ii+1` của bound chỉ nói mọi II trong khoảng yêu cầu đã bị cận fanout refute; nó không chứng minh vô nghiệm ở mọi II. Pure-star constructor chỉ trả nghiệm sau validator/RA xác nhận; nhánh exact solver có thể còn giới hạn bởi timeout/ngân sách.

# BT-WP06/WP04 — Direction C2: cận dưới II có chứng nhận

## Phạm vi

Mã mới tổng quát hóa phép loại II cho DFG có nhiều hub, vùng consumer chồng lấp và consumer dùng chung. Cận C2 dùng ba điều kiện cần: sức chứa PE×chu kỳ, tính nhất quán của các bất đẳng thức thời gian, và matching giữa consumer cùng các ô PE×pha có thể chứa chúng. Mọi certificate loại II đều có `bound = ii + 1`.

Không dùng cận thanh ghi để loại II. Với mô hình A1 hiện tại, việc thêm một phép thử RA cục bộ mà vẫn là điều kiện cần cho toàn bộ tiền tố chưa được chứng minh; RA vẫn do O6 kiểm tra chính xác.

## Lập luận đúng đắn

Với cạnh `(u,v,d)`, lịch hợp lệ phải có `1 ≤ t[v] + d·II − t[u] ≤ II`. Hai bất đẳng thức tương đương được đưa vào đồ thị sai phân. Chu trình âm chứng minh II đó không thể có lịch. Nếu không có chu trình âm, Floyd–Warshall lấy các cận dưới/trên chặt nhất cho hiệu thời gian giữa từng cặp node.

Với mỗi node nguồn `u`, thuật toán xét mọi PE nguồn và mọi pha nguồn. Mỗi consumer khác nhau của `u` chỉ được nối tới các PE `p` thỏa `p = PE(u)` hoặc `(PE(u),p)` có liên kết có hướng. Các pha ứng viên là giao giữa cận sai phân và cửa sổ trễ của cạnh trực tiếp. Ô chứa chính `u` bị loại vì không thể chứa thêm consumer cùng lúc. Matching gán consumer sang ô PE×pha phân biệt. Nếu matching lớn nhất không đủ cho mọi PE/pha nguồn, bất kỳ lịch hợp lệ nào cũng sẽ tạo một matching lớn hơn, mâu thuẫn; do đó II được loại. Consumer dùng chung được tính một lần cho mỗi hub; các hub được xét độc lập nên không giả định neighborhood rời nhau.

Phép tính là một nới lỏng an toàn: nó không áp đặt các xung đột giữa các khoảng giữ dữ liệu của nhiều consumer trên cùng PE nguồn, và cũng không dùng RA. Vì thế nó có thể bỏ sót trường hợp loại được, nhưng không thể loại lịch chỉ vì một matching cục bộ thuận tiện bị thiếu.

## Tái sử dụng và tích hợp O6

Certificate C2 được cache theo DFG, topology và II để tránh tính lặp trong các lần gọi C2 giống nhau. Wrapper bắt đầu O6 tại `max(min_ii, c2_bound)`.

Ở SHA `c99427910eee14599a2017d4b3b3fd64274856b9`, `solve_compact_min_ii` không nhận tham số cho bound/domain tiền tính; `solve_v3_adaptive_min_ii` tính lại `certified_lower_bound` và gọi `tight_offset_time_domains` nội bộ. Danh sách file cho phép của WP04 không gồm hai file giao diện đó. Vì vậy thay đổi này không truyền domains vào O6 và chưa loại được preprocessing trùng trong O6. Đây là giới hạn tích hợp đã đo được, không phải tuyên bố đã hoàn tất reuse qua ranh giới O6.

## Kiểm tra vi sai

`tests/minimum_ii/test_bt6_direction_c2.py` chạy 160 DFG nhỏ ngẫu nhiên/đối kháng trên cả A0 và A1, tổng cộng 320 so sánh với `src/cgra_bounded_oracle.py`. Trường hợp oracle trả optimum nguyên phải thỏa `c2_lower_bound ≤ optimum`. Kết quả: 320/320 đạt, 0 false pruning; các oracle không giải hết làm bài kiểm tra thất bại thay vì được tính là đạt.

Lệnh chạy:

```text
/Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python -m pytest -q tests/minimum_ii/test_bt6_direction_c2.py
```

Kết quả: `4 passed`.

## Đo cận bổ sung

`results_c2.json` so sánh cận C2 với `certified_lower_bound` mà O6 đang dùng. Cohort gồm 8 kernel tác giả, near-star, hai hub có consumer dùng chung, SCC fanout lớn và 3 mẫu `dev` của Challenge V3. Các kernel tác giả chạy trên torus 4×4; Challenge V3 dùng topology trong manifest. Trên 14 input, cận O6 hiện tại bằng hoặc cao hơn cận C2; C2 loại thêm 0 II. Đây là phép đo số II được bỏ qua, không phải so sánh thời gian giải đầy đủ.

## Giới hạn

- DFG đầu vào tuân theo kiểm tra hiện có: node duy nhất, dependency không âm và cạnh khoảng cách 0 tạo DAG.
- Capacity matching là điều kiện cần cục bộ, không phải thuật toán giải lịch và không bảo đảm tăng cận trên mọi workload.
- Cận C2 chưa đưa RA vào chứng minh và hiện không giảm số II so với O6 preprocessing trên cohort đã đo.
- O6 chưa có giao diện nhận lại bound/domain tiền tính trong phạm vi file được phép sửa.

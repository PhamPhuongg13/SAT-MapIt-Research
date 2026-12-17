# WP33 H3: thương vị trí ẩn danh cho nhóm twin

## Mô hình

Với nhóm twin cấu trúc (G), đặt (z_{G,p,t}\in\{0,1\}) cho mỗi tọa độ PE và thời điểm tuyệt đối hợp lệ. Thay vì biến (x_{u,p,t}) cho từng (u\in G), H3 dùng:

\[
\sum_{p,t} z_{G,p,t}=|G|,\qquad
\sum_{(G,p,t)\in S}z_{G,p,t}+\sum_{u\notin G:(p,t)\in D_u}x_{u,p,t}\le1
\]

với (S) là mọi biến chiếm cùng khe ((p,t\bmod II)). Các node ngoài nhóm vẫn có ràng buộc đúng một vị trí. Như vậy C1 là lực lượng chính xác và C2 là độc quyền tài nguyên trên toàn DFG.

## Lập luận hai chiều và C3/RA

**Chiếu:** từ nghiệm có nhãn, đặt (z_{G,p,t}=1) khi một thành viên của (G) dùng tọa độ đó. C2 bảo đảm không thành viên nào dùng chung khe; do đó tổng occupancy bằng (|G|).

**Nâng:** C1 chọn đúng (|G|) tọa độ, C2 làm chúng đôi một khác khe. Ghép các tọa độ theo thứ tự cố định với nhãn đã sắp xếp để tái tạo `mapping`, `folded_mapping` và sau đó chạy allocator. Phép đổi nhãn là tự đẳng cấu DFG vì detector chỉ nhóm các node có cùng đa tập cạnh vào/ra theo khoảng cách, không có cạnh trực tiếp giữa thành viên. Vì vậy mọi song ánh giữa nhãn và tọa độ giữ nguyên các ràng buộc cạnh.

H3 kiểm tra C3 sau khi nâng bằng `validate_mapping`: thời gian phụ thuộc, kết nối và bảo toàn OR qua các khe trung gian. Nếu C3 sai, solver thêm clause chặn chính nghiệm occupancy đó và tiếp tục. Với A1, `register_allocation` giải chính xác (M_{abstract}) trên `folded_mapping`; nghiệm RA bất khả thi cũng bị chặn, timeout trả về timeout/unknown thay vì kết luận bất khả thi. Đổi nhãn twin chỉ đổi tên đỉnh trong đồ thị live-range/interference; màu hóa (M_{abstract}) giữ nguyên tính khả thi.

Hai twin có thể cùng PE nhưng có thời điểm và lifetime khác nhau: các lifetime chỉ được hoán vị cùng nhãn, và RA chạy sau phép nâng trên đúng các lifetime đó. Cùng fanout/fanin theo từng khoảng cách là tiền điều kiện thiết yếu. Chỉ giống bậc hoặc chỉ giống fanout là không đủ; ví dụ `(0→2, 1→3)` không cho phép hoán vị 0 và 1, nên detector không quotient cặp này. Kiểm thử dựng hai lift có cùng occupancy: source 0 ở (t=0), source 1 ở (t=1), consumer ở (t=1,2) là hợp lệ; hoán đổi hai source tạo delay 0 cho cạnh `0→2` và sai C3. Tự recurrence cũng được giữ trong signature cạnh và kiểm tra sau nâng.

## Kiểm chứng

Kiểm thử so sánh oracle trên A0/A1, R=0,1,2,4,10, star, chain, consumer dùng chung, recurrence và đối chứng không twin. Witness được kiểm tra bởi `strict_ra_validator`, `stage6_validator.check_allocation`, cùng bộ cấp phát nội bộ. Kết quả benchmark CNF cố định-II được lưu tại [`results_wp33_h3.json`](results_wp33_h3.json). H3 báo số clause C1/C2 ban đầu; C3/RA được xử lý lazy để giữ chính xác.

| Mã hóa | Biến chính | Biến phụ | Clause | Literal | Sinh CNF (s) | SAT (s) | RAM đỉnh (byte) |
|---|---:|---:|---:|---:|---:|---:|---:|
| O6 + SB twin ladder | 20 | 26 | 193 | 434 | 0.000888 | 0.001132 | 27,976 |
| Pairwise | 20 | 18 | 207 | 462 | 0.000720 | 0.000098 | 23,360 |
| O6 H2 occupancy | 20 | 24 | 183 | 432 | 0.000575 | 0.000121 | 21,064 |
| O6 H3 quotient | 8 | 18 | 40 | 92 | 0.000302 | 0.000087 | 5,027 |

Đo trên cùng miền placement thưa, star 4 node, 2 PE nối hai chiều, (II=3). Thời gian SAT và RAM là cho CNF tương ứng; H3 CNF khởi đầu chỉ gồm C1/C2, sau đó chạy xác minh C3/RA chính xác theo lazy cuts. Vì thế số clause/literal H3 là số ban đầu, không bao gồm các clause chặn phát sinh trong tìm kiếm. Phép đo dùng một workload nhỏ để so sánh chi phí cấu trúc, không khẳng định hiệu năng trên workload lớn.

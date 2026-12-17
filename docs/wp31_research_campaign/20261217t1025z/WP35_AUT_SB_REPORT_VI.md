# WP35 — Phá đối xứng bằng tự đẳng cấu DFG

## Cách làm

`cgra_direction_aut_sb.py` tìm phép tự đẳng cấu trên DFG có hướng và nhãn khoảng cách. Tinh chỉnh màu/1-WL chỉ dùng để loại ứng viên; mỗi phép tìm được phải là song ánh và được kiểm tra lại trên đa tập cạnh `(u, v, d)` cùng màu nút. Khi quá 24 nút, vượt 20.000 lượt thử hoặc quá 0,15 giây, bộ giải mở về `o6_sb_twin`. Với mỗi phép tìm được, mã thêm ràng buộc lex-leader trên toàn ánh xạ nút. Chỉ dùng phép giữ nguyên mọi nút đang bị ghim vào PE 0, nên không xung đột với neo của `symmetry_anchor_candidates`. Tự đẳng cấu giữ nguyên cạnh có hướng và khoảng cách, vì vậy bảo toàn tính khả thi của `M_abstract`.

## Kết quả

Đối chiếu oracle qua 5 bài kiểm tra đạt; gồm A0/A1 và số thanh ghi A1 bằng `0, 1, 2, 4, 10`. Các trường hợp đều giữ nguyên II tối ưu. Gói thử nghiệm đầy đủ, gồm thời gian và trạng thái từng bộ giải, nằm trong [`results_wp35_aut.json`](results_wp35_aut.json).

| DFG | O6 | O6 + twin | O6 + aut |
|---|---:|---:|---:|
| Hai chuỗi đối xứng (6 nút) | II 2 / 1,4 ms | II 2 / 1,2 ms | II 2 / 1,6 ms |
| Ba nhánh chuỗi (10 nút) | II 2 / 8,2 ms | II 2 / 14,3 ms | II 2 / 9,1 ms |
| Hai tiểu đồ thị chuỗi đẳng cấu | II 1 / 3,9 ms | II 1 / 7,3 ms | II 1 / 3,4 ms |
| BitCount | II 3 / 3,2 ms | II 3 / 9,2 ms | II 3 / 9,6 ms* |
| GSM | II 4 / 43,8 ms | II 4 / 46,7 ms | II 4 / 85,0 ms |
| DFG ngẫu nhiên không đối xứng (16 nút) | bất khả thi / 0,9 ms | bất khả thi / 1,0 ms | bất khả thi / 1,1 ms* |

`*` Mở về O6 + twin. Hai kiểm soát gần đối xứng vẫn tìm được phép tự đẳng cấu hợp lệ trên các nút còn đối xứng; phép tìm không đổi nhãn/đường đi khác biệt thành đối xứng. Chi phí dò tìm làm một số trường hợp chậm hơn, đặc biệt GSM; kết quả hiện tại chứng minh tính đúng, chưa cho thấy lợi ích tốc độ ổn định.

## Giới hạn

`wall_timeout` giới hạn thời gian dò tự đẳng cấu, cùng giới hạn nút/lượt thử; backend O6 hiện không có deadline tổng thể từ API này. Khi không tìm được phép đối xứng hoặc hết ngân sách, bộ giải dùng O6 + twin. Thử nghiệm nhỏ chưa đo được lợi ích cho DFG lớn.

# Direction B2: truyền miền có xét lần ghi đè đầu tiên

## Mục tiêu

B2 là bộ lọc cần thiết cho một DFG bất kỳ. Nó xử lý nhiều producer, consumer dùng chung, nhiều hub, thành phần liên thông, cạnh vòng và cạnh loop-carried. B2 không thay thế O6: mọi miền sau lọc vẫn được giải bằng O6, giữ nguyên các ràng buộc bảo toàn dữ liệu chung và bộ cấp phát thanh ghi A1.

## Định nghĩa

Xét II cố định và một ứng viên của producer `u`, `(p,t)`. Với mỗi `s ∈ {1,…,II}`, giả sử `s` là offset của lần ghi đầu tiên khác lên PE `p`; `s=II` bao gồm sentinel “không có writer khác”. Với mỗi consumer phân biệt `v` của `u`, miền ứng viên hiện tại cho `v` tạo cạnh đến slot `(q, time mod II)` nếu tất cả các độ trễ cạnh `u→v`, `δ = time + d·II − t`, thỏa điều kiện sau:

* `q ≠ p`: PE `q` nối từ `p` và `1 ≤ δ ≤ s`.
* `q = p`, `s < II`: `s ≤ δ ≤ II−1`.
* `q = p`, `s = II`: `1 ≤ δ ≤ II`.

Các consumer khác nhau phải ghép vào các slot khác nhau. Bộ lọc trước tiên kiểm tra nhanh mỗi consumer có ít nhất một slot và số slot phân biệt đủ lớn; sau đó augmenting-path matching kiểm tra Hall chính xác. Ứng viên producer còn hỗ trợ nếu ít nhất một `s` có matching phủ toàn bộ consumer. Nếu không có `s` nào, ứng viên bị loại. Các vòng quét lặp đến điểm cố định hoặc giới hạn lượt.

## Chứng minh soundness

Giả sử có ánh xạ khả thi A0 hoặc A1 chứa `(u,p,t)`. Trong ánh xạ đó tồn tại offset đầu tiên `s` của writer khác trên `p`, hoặc không tồn tại và ta lấy sentinel `s=II`. Do quy tắc read-before-write và always-write-OR, mỗi consumer ở PE khác phải đọc trước hoặc tại `s`, với độ trễ hợp lệ `1..s`. Consumer cùng PE chỉ có thể dùng các offset sau lần ghi đầu và trước cuối chu kỳ; với sentinel, các offset `1..II` được phép. Đây chính là các điều kiện B2.

Ánh xạ khả thi đặt mỗi node vào một slot `(PE, cycle)` duy nhất. Vì vậy nó tạo ra một matching injective từ các consumer phân biệt của `u` vào các slot được B2 chấp nhận. Matching exact sẽ tìm thấy ít nhất matching này. Khi miền bị thu hẹp ở một lượt, mọi node của ánh xạ khả thi vẫn còn; quy nạp theo lượt cho thấy điều này đúng đến điểm cố định. Giới hạn lượt chỉ dừng truyền miền sớm, không biến trạng thái chưa giải quyết thành phép loại. Do đó miền rỗng do B2 chứng nhận là bằng chứng II bất khả thi; O6 trên miền đã lọc vẫn giữ mọi nghiệm A0/A1.

## Tính đầy đủ và phạm vi

Đây là tính đầy đủ theo nghĩa bảo toàn nghiệm: mọi nghiệm A0/A1 của O6 có mặt trước B2 vẫn thuộc miền sau B2. B2 không khẳng định mọi ứng viên còn lại mở rộng được thành nghiệm. Tính đầy đủ của phép tìm kiếm cuối cùng do O6 cung cấp. A1 dùng cùng lập luận cho phần placement; các điều kiện cấp phát thanh ghi vẫn được xử lý nguyên vẹn bởi O6.

Không gian B2 là một relaxation: nó xem từng producer độc lập, cho phép mọi offset `s`, và không yêu cầu miền ứng viên của các producer khác phải chứng minh offset đó thực sự xảy ra. Các lựa chọn rộng hơn chỉ làm giảm pruning; chúng không thể xóa một nghiệm hợp lệ. Đồ thị chu trình zero-distance bị O6 đầu vào loại theo hợp đồng hiện hành; riêng chu trình như vậy bất khả thi vì mỗi cạnh cần độ trễ dương.

## Kiểm chứng

`tests/minimum_ii/test_bt6_direction_b2.py` so sánh A0/A1 với bounded oracle trên 100 graph sinh xác định và các cấu trúc multi-hub, shared-consumer, SCC, cạnh loop-carried; witness đạt được được kiểm tra độc lập bằng strict RA validator và stage6 validator. Bộ test cũng giữ nguyên witness O6 khả thi qua phép lọc. Kết quả benchmark factorial được lưu trong `results_b2.json`: 75 lượt A0/A1, trong đó 65 lượt chứng minh được nghiệm trong giới hạn II đã đặt; 10 lượt của `sha11` và `sqrt` chạm `SEARCH_LIMIT_REACHED` ở II tối đa 4. B2 không loại literal nào trong các benchmark này, nên không tuyên bố tăng tốc từ bộ dữ liệu này.

# BT-WP05 · Kiến trúc hợp nhất và tổ hợp Direction D

## Hợp đồng tìm kiếm

Điểm xuất phát là nhánh `bt/wp05` tại `2c397e5b6b62269e80ba8de8e68f8291687df8db`. Đầu vào dùng độ trễ đơn vị, cạnh có khoảng cách vòng lặp, liên kết PE có hướng và truyền trực tiếp. A0 kiểm tra ánh xạ modulo. A1 cộng thêm cấp phát thanh ghi tuần hoàn của `M_abstract`. Hàm `solve_unified_min_ii` trả II nhỏ nhất trong miền đóng mà người gọi yêu cầu, trạng thái đã loại cả miền, hoặc trạng thái chưa giải quyết. Khi phép tìm kiếm hết ngân sách tại một II, không được bỏ qua II đó để tuyên bố tối ưu cao hơn.

A dùng master thời gian và bộ giải O6 gia tăng dưới các giả định. Mỗi lõi UNSAT loại các hoàn chỉnh chứa lõi ấy. Mệnh đề RA chỉ được thêm khi có chứng cứ loại ánh xạ hoặc xung đột có cùng các điều kiện gây lỗi. Lõi và mệnh đề thuộc công thức của đúng II đang xét. [Direction A](DIRECTION_A_BENDERS_VI.md)

B đếm các đích phân biệt của một hub, kể cả khi có cạnh lặp hoặc khoảng cách khác nhau. Với bậc ra `d > 0`, mỗi PE kề nhận tối đa II đích. Nếu có writer đầu tiên ở PE nguồn tại pha tương đối `s ∈ [1, II−1]`, mỗi PE kề nhận tối đa `s` đích và PE nguồn nhận tối đa `II−s` đích. Tổng tối đa là `d·s + II−s ≤ d·II`. Khi kiến trúc không có liên kết khác PE, sức chứa là `II−1`. Sao thuần khoảng cách 0 có thể lấp các ô PE kề ở độ trễ từ 1 tới II, giữ PE nguồn riêng cho hub. Phép dựng đạt cận và các lượt đọc đều qua OR. Kiểm tra ánh xạ và allocator vẫn chạy. Sao một PE và đồ thị có cạnh bổ sung đi qua bộ giải tổng quát. [Direction B](DIRECTION_B_HIGH_FANOUT_VI.md)

C trả một tiền tố bị bác bỏ bằng sức chứa tài nguyên, chu trình, ràng buộc sai phân, quả cầu PE có hướng và cửa sổ pha. Mọi chứng chỉ là điều kiện cần của A0 và vì thế cũng cần cho A1. C dừng tại II đầu tiên chưa bác bỏ. Các cận tiền tố hợp nhất bằng phép lấy max, vì hợp của hai tiền tố vẫn là một tiền tố. [Direction C](DIRECTION_C_CERTIFIED_BOUNDS_VI.md)

## Cổng đúng đắn của bảy tổ hợp

| Tổ hợp | Đường thực thi và điều kiện đúng |
| --- | --- |
| O6 + A | Tương thích. A dùng lại C1–C3 của O6 dưới giả định thời gian. Chỉ UNSAT của bài toán con, kể cả các lát cắt RA có chứng cứ, mới cho phép loại giả định. |
| O6 + B | Tương thích. Cận ghi đè có thể tăng II khởi đầu. Sao đủ điều kiện trả witness ngay tại cận hoặc tại `min_ii` cao hơn. Trường hợp còn lại giao cho O6. |
| O6 + C | Tương thích. C chỉ loại tiền tố có chứng chỉ trước khi gọi O6. Phần trùng tiền xử lý O6 có thể dư thừa về chi phí. |
| O6 + A + B | Tương thích. Nhánh sao kết thúc bằng phép dựng của B. Ngoài nhánh sao, cận B có hiệu lực trước khi tạo master và A kiểm tra mọi II còn lại. |
| O6 + A + C | Tương thích. C cấp cận khởi đầu cho A. Chứng chỉ đầu bài không phụ thuộc giả định thời gian và không cần đưa vào SAT dưới dạng mệnh đề mới. |
| O6 + B + C | Tương thích. Hai tiền tố hợp nhất bằng max. B có thể bác bỏ II mà cận lân cận đóng của C còn chấp nhận, vì B dùng ngữ nghĩa ghi đè. C có thể chứng nhận các trường hợp phi sao, song có chi phí lặp với O6. |
| O6 + A + B + C | Tương thích. Áp dụng cả hai cận, dựng trực tiếp nếu là sao đủ điều kiện, rồi dùng A trên đồ thị còn lại. Trên nhánh sao, A dư thừa. |

Loại khỏi kiến trúc các biến thể dùng phép dựng sao cho đồ thị tổng quát, dùng timeout làm lát cắt, chuyển lõi giữa các II, hoặc bỏ bước xác thực cấp phát A1. D hiện dùng lại các bộ giải Wave 1. Ở các cấu hình AB và ABC, D tính lại công thức cận B để truyền vào A, vì giao diện B hiện có gắn nhánh fallback với O6. B và BC gọi giao diện B trực tiếp. [Mã nguồn](../../../src/cgra_bt_unified.py)

## Kiểm thử và phép đo

Bộ test D đối chiếu tám cấu hình kể cả O6 với oracle trên bốn đồ thị, mỗi đồ thị chạy A0, A1/R0 và A1/R1. Có 96 lượt đối chiếu. Test riêng kiểm tra trần II dưới cận, `min_ii` cao hơn cận, và đường trả `UNKNOWN`. Test bổ sung xác nhận danh sách kề giao thoa được sắp theo ID số khi xuất witness, theo schema Stage 6. Mọi witness được kiểm tra bằng `validate_abstract_placement` và ở A1 bằng `check_allocation`. Chạy chung các test BT cho 351 ca đạt. [Test Direction D](../../../tests/minimum_ii/test_bt_direction_d_combined.py)

Phép đo địa phương dùng bảy JSON chuẩn và bốn ca V3 đã chọn theo tên. Dev gồm `resource_saturation-24` và `tight_lb_unsat_candidate-16`. Val gồm `high_fanout-16` và `topology_constrained_placement-16`. Ca tight-lb chỉ kiểm tra II=1 theo target. Các ca còn lại có trần II=30. Mỗi ca chạy tám cấu hình ở A0 và A1, mỗi ô một lượt trong tiến trình mới, tuần tự, với `PYTHONHASHSEED=0`. A1 dùng R=4. Watchdog 5 giây tính cả nhập mô-đun, giải và xác thực. Lời gọi RA có trần 3 giây, A có ngân sách nội bộ 4 giây. `WALL_TIMEOUT` ghi watchdog, còn `UNKNOWN` ghi trạng thái bộ giải trả về.

Để lặp phép đo, nạp bảy tệp chuẩn bằng `_load_input` của official runner. Dựng liên kết V3 từ topology với helper `_problem` trong test Challenge V3. Gọi `solve_unified_min_ii` với `directions` lần lượt là chuỗi rỗng, A, B, C, AB, AC, BC và ABC. Đo `perf_counter` quanh lời gọi, rồi đưa witness qua helper `independent_witness`. Tiến trình cha giữ ngưỡng 5 giây và thời gian toàn lượt. Witness benchmark chuẩn hóa thứ tự danh sách kề giao thoa từ exporter trước khi Stage 6 so sánh. Phép chuẩn hóa giữ nguyên các cạnh và màu cấp phát. Hash ca chuẩn tính trên byte của tệp gốc. Hash riêng từng ca V3 tính trên UTF-8 của `json.dumps(case, sort_keys=True)`, cùng hash byte của manifest. JSON lưu cấu hình, trạng thái, thời gian và witness xác thực để đối chiếu. [Kết quả Direction D](results_direction_d.json)

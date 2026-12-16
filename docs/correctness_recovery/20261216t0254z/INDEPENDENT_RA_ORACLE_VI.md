# Kiểm toán độc lập RA của oracle `M_abstract`

## Phân lớp kết quả

Oracle cung cấp ba tầng có thể kiểm tra riêng:

- `placement_witness(...)`: chỉ placement/timing/kết nối/tài nguyên/bảo toàn output (`A0`).
- `register_feasible(edges, II, mapping, R)`: chỉ kiểm tra cấp phát thanh ghi của mapping đầy đủ.
- `fixed_ii_witness(..., model="A1", registers=R)`: tìm mapping thỏa cả placement lẫn RA.

`None` nghĩa là tìm hết miền bounded mà không có witness; `BOUNDED_UNRESOLVED` nghĩa là vượt ngân sách. Không được diễn giải trạng thái sau thành UNSAT.

## Quy tắc RA được kiểm tra

Với mỗi cạnh, delay tuyệt đối được tính là `t_d + d*II - t_s`. Cạnh same-PE chỉ cần IR nếu delay lớn hơn một và có operation khác chiếm ít nhất một chu kỳ trung gian trên PE nguồn. Đây là quy tắc read-before-write của `M_abstract`; direct forwarding ở delay một không dùng IR. Mỗi producer gộp các consumer cần IR thành một live range nửa mở từ phase của producer tới endpoint xa nhất. Nhiều consumer cùng producer vì vậy chỉ tạo một range.

Hai range cùng PE giao thoa khi bản sao tuần hoàn của chúng giao nhau. Oracle dựng đồ thị xung đột bằng các dịch `-II, 0, +II`; với các range dài tối đa II và phase chuẩn hóa trong một chu kỳ, các dịch này bao phủ mọi trường hợp giao nhau, kể cả wraparound. Tô màu exact bằng backtracking xác định feasibility cho R=0, 1, 2, 4; R=0 chấp nhận graph rỗng và từ chối bất kỳ producer nào có range thật.

## Đối chiếu và coverage

`tests/minimum_ii/test_recovery_wp01_oracle_absolute_time.py` bao gồm counterexample thời gian tuyệt đối, dịch chuyển toàn cục và từng component, ngân sách unresolved, self-recurrence hợp lệ/không hợp lệ, direct forwarding, fanout và range gộp, nhiều live range với interference qua biên chu kỳ, các số thanh ghi 0/1/2/4, graph rời và trường hợp placement khả thi nhưng RA không khả thi. Các mapping được đưa qua validator độc lập; các tình huống RA biên được đối chiếu với `register_allocation(..., iteration_convention="absolute")`.

## Giới hạn

Đây là oracle độc lập về thuật toán nhưng cùng contract semantics `M_abstract` với allocator tham chiếu. Nó không chứng minh hardware semantics ngoài contract, và không mô phỏng spill, phân tách live range, live-in/live-out, giới hạn bank/port hoặc chế độ ISA khác. Vì mục tiêu là audit bounded exhaustive, backtracking tô màu và liệt kê placement có thể tốn kém; hết ngân sách được báo unresolved.

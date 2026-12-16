# Chứng minh miền thời gian hữu hạn của oracle độc lập

## Phạm vi

`src/cgra_bounded_oracle.py` là oracle tham chiếu độc lập cho placement `A0` và placement kèm cấp phát thanh ghi `A1` trong mô hình `M_abstract`. Module không import mapper, PySAT hoặc register allocator. Với một II cố định, oracle xét PE, occupancy theo modulo II, kết nối, bảo toàn đầu ra nguồn qua các chu kỳ trung gian và (ở A1) khả năng tô màu live range.

## Ràng buộc thời gian và miền hữu hạn

Với cạnh `u -> v` có khoảng cách vòng lặp `d`, delay là

`Delta = t_v + d*II - t_u`, với `1 <= Delta <= II`.

Do đó:

`1 - d*II <= t_v - t_u <= (1-d)*II`.

Mỗi cạnh của đồ thị vô hướng hóa mang hai cận có hướng: chiều thuận dùng cận trên; chiều ngược dùng cận đối dấu. Chọn một gốc cho mỗi weakly connected component. Mọi đỉnh trong component có đường đơn từ gốc dài không quá `|C|-1`; cộng các cận trên từng đường đơn tạo cận dưới và trên hữu hạn cho độ lệch `t_v-t_root`. Oracle duyệt các đường đơn để bao phủ mọi cận có thể; miền có thể rộng hơn miền khả thi thật do các chu trình và ràng buộc tài nguyên được kiểm tra riêng.

Ta có thể chuẩn hóa `t_root` vào `[0, II-1]`: dịch mọi thời điểm trong component cùng một bội của II không đổi delay trên cạnh, residue modulo II, occupancy, các chu kỳ bảo toàn OR, cũng như live-range interference tuần hoàn. Dịch độc lập từng component cũng giữ nguyên tương tác giữa các component vì mọi phép kiểm tra dùng PE/residue hoặc khoảng tuần hoàn theo II. Vì vậy mọi lịch khả thi có đại diện trong tích hữu hạn các miền được duyệt.

Counterexample đã tái hiện: với nodes `(0,1)`, cạnh `(0,1,2)`, II=1 và kết nối hai chiều giữa PE 0/1, witness `{0:(0,1), 1:(1,0)}` có delay `0 + 2 - 1 = 1`; validator độc lập chấp nhận. Miền cũ `range(II)` không chứa `t_0=1`. Miền mới giữ witness bằng chuẩn hóa gốc và cận đường đơn.

## Tính đầy đủ và ngân sách

Nếu tìm hết tích miền và không có assignment hợp lệ, kết quả `None` là UNSAT trong miền đầu vào cố định. Nếu số trạng thái tìm kiếm vượt `search_budget`, kết quả là sentinel `BOUNDED_UNRESOLVED`; hàm minimum-II truyền trạng thái này lên ngay và không kết luận UNSAT. Mặc định là 1.000.000 trạng thái. Giới hạn này là giới hạn tính toán, không phải giới hạn của chứng minh miền.

Các witness được kiểm tra theo thời gian tuyệt đối và các phép thử dịch chuyển nguyên bội II trên A0/A1 xác nhận bất biến dịch toàn cục; thử nghiệm component rời xác nhận dịch độc lập giữ nguyên feasibility chung, bao gồm RA.

## Giới hạn

Oracle giải bài toán hữu hạn có giới hạn kích thước và ngân sách, không khẳng định khả năng mở rộng cho graph lớn. Mô hình RA là `M_abstract` được mô tả trong mã; nó không bao gồm spill, live-in/live-out, giới hạn cổng, hay các semantics ISA khác.

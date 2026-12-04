# Stage 3 — Original Register Allocation

## Mục đích

File này tái hiện pha Register Allocation của SAT-MapIt để đọc và nghiên cứu thuật toán gốc. Core giữ cách tạo live range, overlap, interference graph, coloring và gán register theo official implementation tại commit `82c30993b087fb1b836f7e5d485bcc6db04b6fe7`. Đây không phải bản verified.

## Cấu trúc code

- `interval`, `overlap`, `interference`: cấu trúc dữ liệu tương ứng với các node, edge và graph trong `mapper/interference.py`.
- `need_register`: quyết định dependency có cần internal register qua các chu kỳ PE hay không.
- `add_nodes`: tạo một interval cho mỗi dependency cần register; dependency không cần register được gán ROUT.
- `RegisterAllocator.generate_interference_graphs`: tạo graph riêng cho từng PE và nạp các interval.
- `RegisterAllocator.generate_overlaps`: nối hai interval theo đúng các nhánh overlap thường và wrap-around của official code.
- `RegisterAllocator.allocate_registers`: xử lý graph theo thứ tự và tô màu interval; sau đó chuyển màu thành output register.
- `RegisterAllocator.assign_registers`: gán output register hoặc route operand (RCL, RCR, RCT, RCB, ROUT) cho từng dependency và xử lý constant.
- `adapt_mapping`: adapter từ mapping tuple của repo hiện tại sang cấu trúc object mà core RA nhận.

## Đối chiếu official source

| Hàm / cấu trúc mới | Official source |
|---|---|
| `interval`, `overlap`, `interference` | `mapper/interference.py`: các class cùng tên |
| `need_register` | `mapper/interference.py: needRegister` |
| `add_nodes` | `mapper/RegisterAllocator.py: addNodes` |
| `generate_interference_graphs` | `RegisterAllocator.generateInterferenceGraphs` |
| `generate_overlaps` | `RegisterAllocator.generateOverlaps` |
| `allocate_registers` | `RegisterAllocator.allocateRegisters` |
| `get_instruction` | `RegisterAllocator.getInstruction` |
| `assign_registers` | `RegisterAllocator.assignRegisters` |
| `get_available_register` | `RegisterAllocator.getAvailableRegister` |
| `adapt_mapping` | Không có; adapter riêng cho repo SAT-MapIt-Research |

Các method được đổi sang snake_case để hợp với `src/cgra_original.py`; thứ tự vòng lặp, nhánh điều kiện và phép tính của core được giữ theo official code. Các hằng ISA dùng cho register/route được chép từ `mapper/ISA.py`. Core không phụ thuộc import vào package official.

## Luồng dữ liệu

1. Mapping hiện tại có dạng `node -> (PE, cycle, iteration)`; DFG edges có dạng `(source, destination, distance)`.
2. Gọi `adapt_mapping(...)` để tạo `kernel`, `instructions` và DFG object nhỏ tương thích với interface RA. Adapter giữ cycle/PE cho kernel; iteration và distance không được đọc bởi official RA.
3. Gọi `ra.generate_interference_graphs(...)`, sau đó `ra.add_interference_graphs(...)`.
4. Gọi `ra.allocate_registers()` để tô màu; output register được ghi vào `instruction.outreg`.
5. Gọi `ra.assign_registers(grid_cols, grid_rows)` để ghi lựa chọn register/route vào `instruction.opA`, `opB`, `muxflag`.

Để operand assignment hoạt động, truyền `operand_inputs` cho adapter dưới dạng `node -> (left_operand, right_operand, predicate)`; dùng `-1` cho operand không có. Constants có thể truyền dưới dạng các tuple `(id, destination, value)`. Adapter không suy luận operand position từ edges.

## Khác biệt paper / official implementation

Section 4.3 mô tả tô màu bằng (n) màu và nói coloring failure dẫn đến tăng II. Official code tại commit ghim khởi tạo `tmp_max = -1`, tăng `weigth` của neighbor nhưng không cập nhật `tmp_max`; vì vậy thứ tự chọn interval thực tế theo thứ tự duyệt các phần tử thỏa `weigth >= tmp_max`, tối đa 1000 vòng, kiểm tra `max degree + 1` với `rf_size`, rồi thử màu theo `range(rf_size, -1, -1)` (bao gồm cả `rf_size`). Nếu số màu cần thiết vượt giới hạn, code gọi `exit(0)`; nó không trả trạng thái thất bại để tự tăng II. Các hành vi này được giữ nguyên, không điều chỉnh để khớp mô tả paper.

Official source cũng có lời gọi `removeOverlappingIntervals` bị comment trong quá trình tạo graph; bản này không gộp/xóa live range. Các giới hạn và hành vi bất thường khác của graph coloring được giữ theo implementation gốc.

## Giới hạn tương ứng

Core RA giữ logic từ năm file official đã nêu, nhưng không port toàn bộ DFG parser, mapper hay lớp instruction/ISA của upstream. `adapt_mapping` là chuyển đổi giao diện riêng; nó bỏ qua iteration/distance và cần metadata operand tách riêng để gán toán hạng. Vì vậy chưa tuyên bố tương thích 100% end-to-end với toolchain official. Chưa thực hiện correctness audit hay differential testing.

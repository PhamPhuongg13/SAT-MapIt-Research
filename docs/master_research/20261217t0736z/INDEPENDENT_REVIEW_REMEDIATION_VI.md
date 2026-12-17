# WP16: Khắc phục và kiểm toán độc lập

Ngày 17-12-2026 · nhánh `mr/wp16-remediation` · base `12f877d09390dde583e3ca059df3a0e49124dd0f`

## Kết quả

- Kiểm tra đối xứng không tìm thấy counterexample làm loại bỏ nghiệm hợp lệ.
- Sửa runner để tách II solver báo cáo, II có witness được validator xác nhận, và II tối ưu được chứng nhận độc lập.
- Bổ sung kiểm thử vét cạn 512 đồ thị có hướng trên ba PE, bao gồm self-loop, so sánh orbit stabilizer với phép liệt kê automorphism độc lập.

## Kiểm toán SB-Twin và SB-Stab

**SB-Twin.** Nhóm chỉ chứa các node có cùng multiset cạnh vào/ra kèm khoảng cách nhãn; self-edge được giữ riêng, cạnh song song giữ bội số. Cặp có cạnh trực tiếp bị loại khỏi nhóm độc lập. Trước khi thêm ladder SAT, encoder đối chiếu chính xác tập tọa độ `(PE, cycle, iteration)` của từng node. Với một nhóm có cùng chữ ký và domain này, mọi hoán vị node trong nhóm là automorphism của DFG và placement formula; thứ tự tọa độ cố định chỉ chọn một đại diện trong mỗi quỹ đạo. Ladder mã hóa thứ tự nghiêm ngặt và trường hợp ít tọa độ hơn node tạo mệnh đề rỗng hợp lệ.

**SB-Stab.** Bộ lọc chỉ chạy khi đúng một node bị ghim PE, và mọi node còn lại có cùng domain tọa độ trên mọi PE. Nó chọn một láng giềng của anchor, giữ các PE kề anchor theo đúng hướng cạnh, rồi chỉ hợp nhất các ứng viên qua automorphism của đồ thị kiến trúc có cố định PE anchor. Kiểm tra automorphism bao gồm hướng cạnh, và signature ban đầu gồm khoảng cách có hướng vào/ra cùng bậc. Nếu vượt `max_visits` hoặc giới hạn kích cỡ, hàm trả lại toàn bộ ứng viên: timeout không được hiểu là bằng chứng đồng quỹ đạo.

Anchor và hai bộ lọc trực giao: anchor làm mất tính đồng nhất domain trong nhóm chứa anchor nên SB-Twin bỏ qua nhóm không còn domain giống nhau; SB-Stab không tác động lên node trong nhóm twin. Ghim anchor không phá đối xứng không gian còn lại vì kiến trúc được kiểm tra vertex-transitive và domain được xác nhận đồng nhất theo PE. Thời gian/iteration không bị đổi khi ánh xạ PE.

Kiểm thử mới vét cạn mọi đồ thị có hướng đơn trên `{0,1,2}` (512 trường hợp, gồm self-loop) và đối chiếu đại diện orbit với tất cả hoán vị cố định anchor. Kiểm thử riêng xác nhận budget zero fail-open và kiểm tra multiset/self-edge của SB-Twin. Bộ kiểm thử WP15 trước đó vẫn giữ differential oracle A0/A1, gồm ràng buộc folded time, C1–C4 và RA A1. Kết quả chạy: `12 passed`.

## Ngữ nghĩa chứng nhận minimum-II

`solver_reported_minimum_ii` giữ nguyên lời solver. `verified_feasible_ii` chỉ được đặt khi validator độc lập chấp nhận witness **và** trả cùng II với solver; trạng thái hợp lệ ở II khác không đủ. `independently_certified_minimum_ii` không còn lấy `certified_lb` của solver làm chứng cứ. Hiện chỉ trả `1` khi witness ở II=1 qua validator, vì II dương là miền định nghĩa; với II lớn hơn, runner không có chứng nhận độc lập cho mọi II thấp hơn nên trường này là `null`.

Trạng thái unresolved không được đổi thành infeasible. Runner vẫn giữ search status và `unresolved_ii` đầu vào. Không có kết luận tối ưu độc lập khi chỉ có feasibility witness.

## Các phát hiện lịch sử đã rà soát

- **B3-P:** tìm kiếm kiến tạo bị giới hạn; thất bại chỉ là UNKNOWN. `night_unified` gọi B3-P với fallback tắt rồi thử fallback exact theo II. Không thấy đường đi nào dùng miss của B3-P làm UNSAT. Phân bổ thời gian O6/B3-P nằm ngoài phạm vi tệp được phép sửa trong WP16; không đưa ra tuyên bố hard wall-clock budget được kiểm toán ở đây.
- **B2 budget forwarding:** `matching_budget` vẫn là tham số tương thích không được dùng; matching hiện chạy xác định, không truncate, và `pass_cap` giới hạn vòng truyền miền. Đây là giới hạn/API knob không hoạt động, không phải đường false-prune đã quan sát. Không sửa vì thay đổi hành vi budget sẽ vượt phạm vi bản vá cần thiết.
- **A2 raw UNSAT core:** core assumption thô được chuyển thành clause phủ định của đúng các selector master. `get_core() is None` mang nghĩa UNSAT vô điều kiện trong backend hiện dùng, vì thế mệnh đề rỗng là đúng. Chế độ `raw` không cần tối thiểu hóa; budgeted/MUS chỉ thay kích thước nogood. Không tìm thấy việc biến UNKNOWN thành UNSAT trong luồng này.
- **Fallback lặp:** `night_unified` không gọi fallback O6 bên trong B3-P, sau đó gọi thêm lần nữa; nó truyền `fallback=False`. Khi chọn A2, danh sách fallback không thêm O6. Với B2, chuỗi B2 rồi O6 là hai chiến lược có chủ đích, và chỉ kết quả exact mới cho phép tăng II.
- **Cạnh trùng `sqrt` / `isqrt321`:** bộ xử lý đồ thị giữ các cạnh trùng và chữ ký twin cũng giữ multiplicity. Benchmark lịch sử này vẫn nằm ngoài hợp đồng strict validator đã ghi nhận do duplicate ordered edge; WP16 không thay đổi validator, dữ liệu hay hợp đồng benchmark.

## Tệp thay đổi và kiểm tra

- `src/cgra_a1_official_runner.py`: đối chiếu II validator và tách ba claim.
- `tests/minimum_ii/test_mr_wp16_remediation.py`: các regression mới.
- `src/cgra_symmetry_breaking.py`: không sửa vì cuộc săn counterexample và test hiện có không tìm thấy lỗi soundness.

Lệnh yêu cầu đã chạy qua `python3 -m pytest` (shell không có executable `pytest` trực tiếp):

```text
python3 -m pytest -q -p no:cacheprovider \
  tests/minimum_ii/test_mr_wp16_remediation.py \
  tests/minimum_ii/test_night_wp15_symmetry_breaking.py \
  tests/minimum_ii/test_exp_wp02_a1_runner.py
12 passed in 5.19s
```

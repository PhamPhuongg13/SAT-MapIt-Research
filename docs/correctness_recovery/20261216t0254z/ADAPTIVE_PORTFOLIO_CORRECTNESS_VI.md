# Báo cáo sửa tính đúng đắn portfolio thích nghi — REC-WP03

**Mốc mã nguồn:** `c78eaf3789b1d79477367fc39b5cc01fedc229c6`, nhánh `rec/wp03-05`  
**Phạm vi:** `src/cgra_portfolio_marathon.py`, kiểm thử phục hồi WP03/WP04/WP05.

## HIGH-04 — lỗi khi miền thời gian ở II bắt đầu rỗng

`extract_structural_features()` tính II bắt đầu từ cận tài nguyên và cận recurrence, sau đó gọi `tight_offset_time_domains()`. Với DFG có ba cạnh `(0,1,0)`, `(1,2,0)`, `(0,2,0)` trên ba PE kết nối đầy đủ, ResLB = 1 và RecLB = 0. Ở II=1, miền thời gian rỗng (`domains is None`). Đường tính độ lớn CNF trước đây tạo `widths = {}` rồi truy cập `widths[node]`, gây `KeyError` trước khi bộ tìm kiếm có thể thử II cao hơn.

Sửa tối thiểu: khi miền ở II bắt đầu được chứng minh rỗng, dùng độ rộng 0 cho từng node trong **ước lượng cấu trúc**. Đây chỉ là ước lượng dispatch; nó không đánh dấu II là kết quả UNSAT và không dừng tìm kiếm. Bộ tìm kiếm thời gian chính tiếp tục các II tiếp theo như trước.

## Kết quả tái hiện và chứng cứ

Kiểm thử mới `test_adaptive_features_survive_infeasible_start_ii_and_find_ii2_witness` xác nhận:

- `tight_offset_time_domains(..., II=1)` trả `None`;
- portfolio thích nghi không crash và trả `PROVEN_FEASIBLE`, `minimum_ii = 2`;
- stage6 validator độc lập chấp nhận witness (`VALID_PRE_RA_WITNESS`);
- II=1 bị loại bằng kiểm tra miền thời gian trước khi witness II=2 được chấp nhận.

Kiểm thử bổ sung bao phủ graph rỗng, khoảng tìm kiếm chỉ có II bất khả thi, recurrence distance lớn, topology PE không đồng nhất, và chuyển tiếp O9 sang O6-Prog. Với graph bất khả thi trong khoảng đã yêu cầu, kết quả là `SEARCH_LIMIT_REACHED` cùng `minimum_ii = None`; trạng thái không bị đổi thành `UNSAT`.

## Ý nghĩa trace portfolio

Trace mới ghi `requested_algorithm`, `selected_algorithm`, `winning_algorithm`, `fallback_path`, `solver_status`, `unresolved_ii`, `temporal_unresolved_ii`, và `stop_reason`. Các trường tương thích cũ (`phase`, `selected`, `fallback`, `exact_status`, `temporal_checks`) vẫn được giữ.

`o19_o6prog` là tên lựa chọn/dispatch lịch sử. Nó chạy bộ giải **O9 progressive CEGAR** (`o9_progressive_cegar`); nếu kết quả O9 là `TIMEOUT`, `UNKNOWN` hoặc `UNSUPPORTED`, đường đi tiếp tục sang **O6-Prog** (`o6_progressive`). Hai thuật toán được ghi thành các bước riêng trong `fallback_path`. `o6_prog` gọi trực tiếp O6-Prog. `o6` gọi O6 eager/compact. Nhánh `exact_temporal` là master thời gian chính xác với bài toán con không gian O6; nó không đồng nghĩa với O6 eager độc lập.

`unresolved_ii` ghi II chưa giải quyết của kết quả cuối hoặc, nếu kết quả cuối không cung cấp, II unresolved của lượt temporal; `temporal_unresolved_ii` luôn giữ riêng giá trị từ lượt temporal. `solver_status` và `stop_reason` lấy từ kết quả của bộ giải đang kiểm soát kết quả trả về. Kết quả `UNKNOWN`/`TIMEOUT` tiếp tục giữ `minimum_ii = None`; chỉ witness khả thi đã xác minh mới cho minimum-II.

## Kiểm chứng

Đã chạy lệnh pytest được yêu cầu cho WP03 và các kiểm thử temporal/provenance: **25 passed**. Bộ HIGH-01/HIGH-02 hiện có (`test_review_corrections.py -k 'high_01 or high_02'`) cũng chạy riêng: **2 passed, 13 deselected**.

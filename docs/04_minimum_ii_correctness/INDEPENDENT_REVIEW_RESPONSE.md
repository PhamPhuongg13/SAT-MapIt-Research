# Phản hồi independent review Stage 4

Reviewed commit `2eff2099f89ff820483553010ee02ff33a886c10`, quyết định `CHANGES_REQUIRED`, Research Report 82/100. Các file `SAT_MapIt_Stage4_Independent_Review.md` và `SAT_MapIt_Stage4_Adversarial.py` không tìm thấy trong workspace hoặc attachments. Phản hồi dựa vào findings trong brief và fixtures dựng lại từ mô tả. Topology và budget bổ sung có trong từng fixture.

## HIGH-01 — FIXED

- **Severity** HIGH.
- **Root cause** `src/cgra_verified.py:227–241` tại reviewed commit duyệt DFS đệ quy qua đường dẫn không thể hình thành cycle. Cạnh thứ 1.004 của DAG được dựng lại chưa kịp kiểm tra vì Python ném `RecursionError`.
- **Changed files** `src/minimum_ii_domain.py`, `src/cgra_min_ii_verified.py`, `tests/minimum_ii/test_review_corrections.py`.
- **Correction và proof** Dùng hai DFS có stack tường minh để phân SCC rồi liệt kê đường đơn trong mỗi SCC. Mỗi cycle có một root nhỏ nhất và toàn bộ prefix còn được duyệt. Ceiling và distance gốc giữ nguyên. Trial II=1 kiểm tra witness qua validator và Stage 3 RA. Trial thất bại tiếp tục CNF đầy đủ.
- **Regression và actual evidence** `test_high_01_long_path_end_to_end` quan sát minimum 1, 1.005 placements và 1.004 OR reads. Test SCC thêm một cycle 1.005 node, self-loop và parallel edges. [Fixture](counterexamples/HIGH-01.json) · [Exception trước sửa](evidence/re_review/reviewed-exceptions.log) · [Full regression](evidence/re_review/full-regression.log).
- **Remaining limitations** Dense SCC có thể có nhiều simple cycles. Với topology khác, trial witness có thể thất bại và complete CNF có thể vượt tài nguyên máy.

## HIGH-02 — FIXED

- **Severity** HIGH.
- **Root cause** `src/cgra_fixed_ii_verified.py:77–80` tại reviewed commit materialize `list(range(H))`. Cạnh distance 2⁶³ cho H=2⁶⁴−1, vượt độ dài list biểu diễn bằng `Py_ssize_t`.
- **Changed files** `src/minimum_ii_domain.py`, `src/cgra_min_ii_verified.py`, `tests/minimum_ii/test_review_corrections.py`.
- **Correction và proof** Offset tree là bội II và hấp thụ phần distance của affine timing constraint. Sau khi chuẩn hóa và dịch toàn weak component, absolute representatives không âm. Capacity, dependencies, OR và periodic interference giữ nguyên. Original edges và original distances được mã hóa đầy đủ kể cả ngoài tree. [Định lý 4](VERIFIED_MINIMUM_II.md).
- **Regression và actual evidence** `test_high_02_huge_distance_end_to_end` chạy CNF offset và quan sát minimum 1, H=2⁶³, t=(2⁶³−1,0), Δ=1, một lần đọc OR. Test D=2⁷² kiểm tra chiều tree ngược, disconnected node và ràng buộc ngoài tree. 480 fixed-II và 240 minimum-II comparisons ép offset CNF cho zero mismatch. [Fixture](counterexamples/HIGH-02.json) · [Exception trước sửa](evidence/re_review/reviewed-exceptions.log) · [Full regression](evidence/re_review/full-regression.log).
- **Remaining limitations** Miền giảm số candidates chứ không giới hạn số bit của toạ độ. Việc tạo SAT variables, SAT và RA vẫn phụ thuộc tài nguyên thực tế. Native backend exceptions được nhận diện và resource exceptions đã bắt trả unresolved. Process termination từ hệ điều hành có thể không trả result.

## CE-004 — Additional parser evidence — FIXED

- **Severity** Bổ sung bằng chứng được yêu cầu, ngoài hai HIGH.
- **Root cause của official finding** Routine lấy path latency làm RecII mà thiếu tổng distance ở mẫu số.
- **Changed files** `tests/minimum_ii/test_review_corrections.py`, fixtures A và B, `RESEARCH_REPORT.md`, hình CE-004.
- **Correction / explanation** Pinned parser tái dựng đúng (0,0,2) và (0,1,1), sau đó `getStartingII()` trả 3 cho cả hai. Cycle bound là 2, Stage 4 và oracle trả minimum 2, với witness qua R=0.
- **Regression và actual evidence** `test_official_parser_recurrence_variants` chạy riêng từng node/edge file bằng parser thật. [Fixture B](counterexamples/MII-CE-004-B.json) · [Full regression](evidence/re_review/full-regression.log).
- **Remaining limitations** Phép tái lập dừng tại recurrence routine. Full compiler CLI và assembly là phạm vi riêng.

## Research Report và diagram — APPROVED ở independent re-review

- **Severity** Báo cáo trước đạt 82/100 và cần re-review.
- **Root cause** Ba counterexamples phụ thiếu trace hoàn chỉnh và hình đủ dữ liệu. Flowchart cũ chưa hiện đủ proof conditions.
- **Changed files** `RESEARCH_REPORT.md`, `figures/`, walkthrough, đặc tả và audit evidence.
- **Correction** CE-002/003/004 có tám bước triển khai đầy đủ, tables, DFG, topology hay mapping phù hợp và checks trên cùng input. Hình 10 hiện riêng SAT, UNSAT, UNKNOWN, hai trạng thái RA có provenance, unresolved, khi block, khi tăng II, cap và chứng nhận minimum.
- **Actual evidence** Mười hình được kiểm tra offline và geometry, xuất SVG/PNG và xem ở độ rộng báo cáo. PNG renderer hoàn tất trên macOS arm64 với Playwright Chromium. SIGTRAP của reviewer chưa tái lập được trên host này. [Diagram log](evidence/re_review/figures.log) · [Research Report](RESEARCH_REPORT.md).
- **Remaining limitations** Independent Re-review chấm 92/100. Reviewer gặp Chromium SIGTRAP trên môi trường riêng. Reviewer đã xem 10 PNG committed và tái xuất SVG khớp từng byte cho cả 10 hình. [Bản ghi quyết định](SUPERVISOR_APPROVAL.md).

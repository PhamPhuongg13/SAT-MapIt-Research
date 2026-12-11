# Nghiệm thu Stage 4

**Trạng thái `APPROVED`**. Independent Re-review chấm Research Report **92/100**. Research Supervisor chấp thuận implementation tại [`004336d2bdc4ef18011577fa86837024e236ab54`](https://github.com/PhamPhuongg13/SAT-MapIt-Research/commit/004336d2bdc4ef18011577fa86837024e236ab54). [Bản ghi quyết định](SUPERVISOR_APPROVAL.md).

Commit closure chỉ cập nhật tài liệu và bằng chứng thực thi. Toàn bộ cây `src/` khớp checkpoint đã review. Hai bản sửa đã nghiệm thu xử lý DFS đệ quy và overflow khi tạo domain. [Phản hồi từng finding](INDEPENDENT_REVIEW_RESPONSE.md) · [Đặc tả và chứng minh](VERIFIED_MINIMUM_II.md).

## Phát hiện bổ sung CE-004-B

Pinned official parser và `getStartingII()` trả **3** khi nạp node theo thứ tự `0,1,2` và **1** khi nạp theo thứ tự `2,0,1`. Cùng cạnh, distance và tên operation. Stage 4 trả minimum **2** ở cả hai lần. Hai thứ tự nạp do closure dựng từ mô tả của reviewer. Source trace và dữ liệu thực thi nằm trong CE-004 của báo cáo. [Research Report](RESEARCH_REPORT.md) · [Executable evidence](evidence/closure/reproduce_official_node_order.py) · [Actual output](evidence/closure/official-node-order.log).

## Kiểm tra cuối

- Full regression **256 passed**, 0 skipped, exit 0, với cả hai upstream checkouts đã pin. [Log](evidence/closure/final-regression.log) · [Lệnh tái lập](FINAL_AUDIT_REPORT.md).
- Relative links và figure embeds đã được kiểm tra. [Log](evidence/closure/link-check.log).
- Reviewer gặp Chromium SIGTRAP khi tái xuất PNG, đã kiểm tra trực quan 10 PNG committed và tái xuất 10 SVG khớp từng byte. [Bản ghi quyết định](SUPERVISOR_APPROVAL.md).

## Phạm vi nghiệm thu

Correctness áp dụng cho **`M_abstract`, steady-state kernel**. Một kết quả minimum đòi hỏi witness và chứng minh loại mọi II nhỏ hơn. Search cap chỉ giới hạn phạm vi kết luận. Full assembly, global termination và hard timeout toàn pipeline nằm ngoài bảo đảm. Branch closure dành để Product Owner quyết định merge. [Code walkthrough](CODE_WALKTHROUGH.md).

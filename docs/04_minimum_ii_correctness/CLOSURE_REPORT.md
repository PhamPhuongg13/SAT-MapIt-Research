# Bàn giao Stage 4

**Trạng thái: `READY_FOR_INDEPENDENT_REVIEW`**

Branch `research/minimum-ii-correctness-audit` được tạo trên checkpoint `cc016549128d23517f533ad74268f087105d1b3b`. Commit bàn giao là commit Stage 4 trên branch đó. [Branch nghiên cứu](https://github.com/PhamPhuongg13/SAT-MapIt-Research/tree/research/minimum-ii-correctness-audit).

Solver tìm exact fixed-II witness có RA trước khi chứng nhận minimum. Bốn phản ví dụ xác nhận tác động của first-mapping failure, KMS giới hạn, heuristic coloring và recurrence bound. Sáu định lý nêu điều kiện lower bound, projected blocking, soundness, completeness, fixed-II termination và optimality. [Báo cáo nghiên cứu](RESEARCH_REPORT.md) · [Đặc tả](VERIFIED_MINIMUM_II.md) · [Code walkthrough](CODE_WALKTHROUGH.md).

Hồi quy tại checkpoint 198 pass. Hồi quy Stage 1–4 241 pass. Oracle 0 mismatch trên 3.000 fixed-II và 1.450 minimum-II comparisons. Mutation 13/13. Line coverage 98,67%, branch coverage 96,55% cho module Stage 4. Bảy hình có HTML, SVG và PNG, đã qua offline/geometry checks và review trực quan. [Số liệu và commands](FINAL_AUDIT_REPORT.md).

Guarantee áp dụng khi phép giải hoàn tất trong `M_abstract`. Search cap trả kết luận trong phạm vi hữu hạn. RA timeout dừng search tại II đang xét. Chưa có hard timeout toàn pipeline hay bằng chứng về runtime thực tế cho input lớn. Stage 4 chờ review độc lập về proof bảo toàn RA, source findings và rubric của report.

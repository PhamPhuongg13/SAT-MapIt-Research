# Phản hồi independent review Stage 5A

**PENDING_INDEPENDENT_REVIEW** · Commit được review: ef36f5605952b4fa1797d045bb6203cde8e46090 · Quyết định của reviewer cho commit đó: **CHANGES_REQUIRED**, 87/100.

| Finding | Thay đổi đã nộp | Phần còn chờ xác minh |
| --- | --- | --- |
| HIGH-01 · Provenance extraction | Bổ sung shared RAMP DFG của JETC §§5/5.1/7.1, đủ 11 fingerprint, crosswalk Table 3.2 và chi tiết cạnh sha ở Fig. 3.9. Gói TeX JETC lưu lại 132/132 trường số của bảng DATE. Đã kiểm CCF hai thế hệ, fork, kho CCF-20.04, pass/metadata/compiler, workbook, graph lịch sử, input smoke và các archive công bố. Từng kernel có bước phục hồi riêng. | Xác minh được lineage của **kết quả được báo cáo**. Chưa xác minh đồng nhất input byte/semantics và run/trial giữa hai bài. 44 cấu hình giữ BLOCKED. CF 2023 FULL_TEXT_UNAVAILABLE. [Bằng chứng](ADDITIONAL_SOURCE_EVIDENCE.md) · [Matrix](BENCHMARK_PROVENANCE_MATRIX.md) · [Recovery và dự thảo gửi tác giả](BENCHMARK_RECOVERY_STRATEGY.md) |
| MEDIUM-01 · RA | Ghi đúng ba cấu hình backprop và quy tắc tăng II khi coloring fail của JETC. Đối chiếu DATE, luận án retry cùng II có trần, hai pin Original và contract Stage 4. | Thiếu per-attempt trace, phiên bản allocator, cách xử lý split và thời gian RA của DATE. [Protocol](PAPER_EXPERIMENTAL_PROTOCOL.md) · [Compatibility](STAGE4_PAPER_COMPATIBILITY.md) |
| MEDIUM-02 · Protocol | Hai nhóm chạy mới dùng cùng VM đã duyệt. Quy định clock, ranh giới parse→output, witness, pin CPU/memory, trial, seed, timeout, censored outcomes và phân tích kết quả. Published DATE, author VM và Research VM có định danh riêng. | Chờ phê duyệt phạm vi chạy, graph/config hợp lệ cho từng phép so. Historical timing chỉ là tham chiếu. [Kế hoạch](STAGE5_REPRODUCTION_PLAN.md) · [Manifest](benchmark_manifest.json) |
| Setup 527fcae | Cập nhật khả năng chạy Original legacy/HEAD, Lite, RAMP v1/v2 và Research dựa trên log/setup manifest của VM. HEAD lỗi với schema legacy. | PathSeeker thiếu revision và entry point được tác giả xác nhận. Các smoke không tính vào kết quả so sánh. [Baseline audit](BASELINE_REPRODUCTION_AUDIT.md) |

## Điểm cần reviewer quyết định

Đề nghị reviewer kiểm lại sự khác biệt giữa reuse của dữ liệu bảng, shared DFG trong một phép so JETC và danh tính run giữa hai bài; kiểm các quyết định giữ BLOCKED, phạm vi của ba mô tả RA và protocol VM. Hai cột runtime DATE cùng Δ trong [CSV](PAPER_REFERENCE_RESULTS.csv) giữ nguyên theo paper. Các cột jetc_t4_* giúp đối chiếu văn bản arXiv v2 theo từng hàng.

Bản nộp chỉ thay đổi 10 tài liệu Stage 5A. Chưa có thí nghiệm so sánh mới hoặc quyết định approval. Điểm và quyết định đóng từng finding thuộc kỳ re-review độc lập.

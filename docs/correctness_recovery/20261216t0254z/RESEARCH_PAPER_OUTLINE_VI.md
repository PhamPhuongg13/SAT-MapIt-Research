# Dàn ý bài báo nghiên cứu (tiếng Việt)

## Tiêu đề dự kiến

**Tìm kiếm ánh xạ CGRA theo II tối thiểu: kiểm chứng bằng oracle, ablation có giới hạn và giới hạn của dispatch thích nghi**

## Luận điểm trung tâm

O6 là phương án tham chiếu có bằng chứng thực nghiệm cục bộ tốt hơn trong một số case; bằng chứng hiện tại chưa cho phép tuyên bố O6 hoặc portfolio thích nghi thắng trên mọi lớp graph. Temporal prepass cho thấy tiềm năng trên SHA11 trong một lượt, đồng thời có thể hết ngân sách ở long-preservation. Cần tách đúng trạng thái `UNKNOWN`, `TIMEOUT`, `WALL_TIMEOUT` và UNSAT.

## Cấu trúc

1. **Tóm tắt:** nêu bài toán, O0/O6/O6-Prog/O9/exact-temporal/adaptive, kết quả chính và scope một lượt.
2. **Bối cảnh:** minimum-II modulo scheduling, giới hạn tài nguyên/recurrence, preservation và register allocation.
3. **Định nghĩa bài toán:** DFG, độ trễ/cạnh, PE topology, II, miền thời gian và điều kiện RA.
4. **Các bộ giải:** baseline O0; eager O6; progressive O6-Prog; O9 progressive CEGAR; temporal master + O6 spatial; structural adaptive portfolio.
5. **Đúngness:** invariants, oracle độc lập và phân biệt SAT/UNSAT/UNKNOWN; dẫn artifact kèm SHA gốc, không gán lại kết quả lịch sử cho commit mới.
6. **Thiết kế thí nghiệm:** fixed SHA `0c3c1ae0b7a2cadbc5d76f201948a4e859ac197f`; 5 case local/dev; 4/5s sub-budgets, 12s process cap; một lượt/cấu hình.
7. **Kết quả ablation:** full table 30 cells, confidence scope, timeout treatment.
8. **Phân rã chi phí:** sparse recurrence 16, phase-level instrumentation; cảnh báo không ngoại suy profile nhỏ.
9. **Threats to validity:** one-shot timing, one architecture per fixture, synthetic scale case, local host, no randomized repeats, hard timeouts, no new correctness tests.
10. **Thảo luận:** O6 reference finalist; temporal prepass needs matched repeated trials; adaptive heuristic is not proven optimal.
11. **Kế hoạch tiếp theo:** randomized paired runs, repeats/median and dispersion, more dev cases before locked holdout, include witness validation and exact RA, run no cloud VM unless separately authorized.
12. **Tái lập:** hashes in `ABLATION_INPUTS.json`, result/raw files, scripts, full directory `SHA256SUMS`.

## Bảng và phụ lục

- Table 1: benchmark provenance and split.
- Table 2: five-way runtime/status matrix for six solver modes.
- Table 3: 16-node profile components and instrument definitions.
- Appendix A: exact statuses, timeouts, run commands, file SHA-256.
- Appendix B: historical registry O0–O35 and recovery WP ledger, keeping code SHA distinct from artifact SHA.

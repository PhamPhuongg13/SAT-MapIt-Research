# SAT-MapIt Stage 6 — Tổng quan điều hành và điểm bắt đầu (`START_HERE_VI.md`)

Cập nhật lúc: 2026-12-15T06:55Z (13:55 ICT) | Nhánh: `agy/stage6-20261215`

## 1. Đọc gì trước tiên

1. Trạng thái bàn giao và lệnh tiếp tục: [HANDOFF.md](HANDOFF.md)
2. Danh mục đầy đủ 115 mã S/A: [EXPERIMENT_REGISTRY.csv](EXPERIMENT_REGISTRY.csv)
3. Các báo cáo review độc lập mới nhất:
   - Duyệt hạ tầng & pilot P2 (95/100): [reviews/AGY_P2_RELEASE_REVIEW.md](reviews/AGY_P2_RELEASE_REVIEW.md)
   - Kiểm định S1–S4 và A-Wave: [reviews/AGY_S1_S4_A_APPROVAL_REVIEW.md](reviews/AGY_S1_S4_A_APPROVAL_REVIEW.md)
   - Duyệt release V2 270 lượt (96/100): [reviews/AGY_V2_RELEASE_REVIEW.md](reviews/AGY_V2_RELEASE_REVIEW.md)
4. Dữ liệu production đã thu hoạch (60/60 lượt Screen-R1): [raw/screen-r1/checkpoint.json](raw/screen-r1/checkpoint.json)
5. Báo cáo bật/tắt VM `cgra`: [VM_SHUTDOWN_REPORT.md](VM_SHUTDOWN_REPORT.md)

## 2. Kết quả chính đạt được đến hiện tại

- **Hạ tầng production Linux đã thông suốt:** Toàn bộ 6 fixture cgroup v2 (`8 GiB`, `swap=0`, `64 pids`, `CPU 0`) và guest self-shutdown timer khi đang có workload giữ `flock` đều chạy sạch.
- **Triển khai đủ 115 mã S/A với 257 test pass (`38 subtests pass`):**
  - Nhóm S1 (`C01/C02/C04/C10/C12/B02/F01`): thu hẹp miền thời gian bằng Bellman-Ford + Johnson APSP, phá đối xứng torus và chặt cận dưới.
  - Nhóm S2 (`D01/D02/D09/D10/D14/D17/D21/I08/K01–K03/K10`): nhân tử hóa biến lưu trữ chung `occ[pe, cycle]` (`<= |PE| * II` biến phụ) kết hợp streaming CNF trực tiếp vào solver, đưa `gsm1 (II=3)` từ timeout >10s trên V1 xuống 1.37s UNSAT trong thử nghiệm cục bộ.
  - Nhóm S3 (`E01/E02/E13/F08/F09/G04/G05/J12`): cắt xung đột RA cục bộ theo từng PE (`G05`) và 9 backend PySAT.
  - Nhóm S4 (`L01–L03`): bộ kiểm tra vật lý `PHYSICAL_PARTIAL` chặn đủ 7/7 đột biến ISA/Init/Branch/RF (đã vá lỗ hổng `H01` ghi đè `R0/R1` khi `max_delay=0`).
  - Nhóm A1–A4 (75 mã A): triển khai đủ 75 mã, đã vá 4 điểm `AW-H01, AW-H02, AW-M01, AW-L01`.
- **Thực nghiệm production Screen-R1 trên VM `cgra` (60/60 lượt):** Tổ hợp `C03+D12` giải thành công `gsm1` A1 (`R=4, 10`) trong ~14.3s (~1.1 GiB) trong khi `v1` và `d12` bị OOM (8192 MiB) còn `c03` bị timeout (>120s). `sha11` vẫn OOM 10/10 ở Screen-R1, nên hàng đợi V2 (270 lượt, gồm `s2_only` và `v2_all` dùng `D14+D21+K01` streaming) đang chạy tự động trên `cgra` để kiểm chứng khả năng giải `sha11` và lặp lại 3 vòng xác nhận.

## 3. Việc còn lại

1. Thu hoạch kết quả 270 lượt V2 từ `cgra` và xác nhận VM `TERMINATED`.
2. Tái kiểm định A-Wave 1/3/4, chạy cohort đặc thù (`R`, `H`, `P_PARTIAL`, `M*`).
3. Sinh đầy đủ 115 báo cáo cá nhân, bảng xếp hạng §8.1, `MASTER_REPORT_VI.md/.docx/.pdf`, `EXPERIMENT_WORKBOOK.xlsx` và kiểm định tổng thể (`>= 90/100`).

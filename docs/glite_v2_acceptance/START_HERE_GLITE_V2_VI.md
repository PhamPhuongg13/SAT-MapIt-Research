# Hướng dẫn đọc và nghiệm thu bản G-Lite v2 (`v0.6-glite-v2-rc1`)

Trang này tóm tắt nhanh các tài liệu cần xem và kết quả chính của bản tối ưu G-Lite v2 trước khi bạn duyệt merge về `main`.

## Các tài liệu trong gói nghiệm thu

| Tài liệu | Nội dung |
|---|---|
| [GLITE_V2_ACCEPTANCE_REPORT_VI.html](./GLITE_V2_ACCEPTANCE_REPORT_VI.html) | Bản web 1 file gồm toàn bộ báo cáo, 6 biểu đồ SVG và bảng lọc tương tác 23 holdout cases. |
| [GLITE_V2_ACCEPTANCE_DOSSIER_VI.md](./GLITE_V2_ACCEPTANCE_DOSSIER_VI.md) | Hồ sơ nghiên cứu đầy đủ 8 chương dạng Markdown. |
| [ACCEPTANCE_CHECKLIST_VI.md](./ACCEPTANCE_CHECKLIST_VI.md) | Checklist 12 tiêu chí kỹ thuật và phần xác nhận nghiệm thu. |
| [DATA_SNAPSHOT.json](./DATA_SNAPSHOT.json) và [SHA256SUMS](./SHA256SUMS) | Snapshot số liệu trích từ 8 file JSON gốc và checksum kiểm tra toàn vẹn. |

## Tóm tắt bài toán và kết quả chính

Khi compile một vòng lặp xuống chip CGRA (mảng gồm nhiều PE nối lưới với nhau, mỗi PE có `R` local registers), compiler cần map từng operation vào đúng PE và đúng clock cycle sao cho các iteration kế tiếp chạy gối đầu với khoảng cách ngắn nhất. Khoảng cách tính bằng số cycle giữa hai iteration liên tiếp gọi là `II` (Initiation Interval). `II` càng nhỏ thì throughput càng cao.

Ở bản Stage 4 trước đây, bộ mã hóa SAT thuần đúng về mặt toán học nhưng sinh ra hàng triệu mệnh đề cho ràng buộc data preservation nên thường bị tràn 8 GiB RAM (OOM) trên các DFG vừa và lớn. Bản **G-Lite v2** (cấu hình chuẩn đề xuất: `dir_g_lite_v2_nostab`) xử lý vấn đề này bằng bốn thay đổi:

1. Nén ràng buộc preservation theo ngưỡng thời gian (`O6` threshold preservation), giảm mạnh kích thước CNF mà vẫn giữ tương đương logic, xóa sạch OOM (peak RAM cao nhất trên 520 holdout trials là `414.22 MiB` so với limit `8,192 MiB`).
2. Thêm nhánh construct trực tiếp cho đồ thị hình sao thuần (`pure-star`), giải `high_fanout-64` và `high_fanout-96` trong khoảng `0.038s` thay vì timeout 30s.
3. Tính fanout lower bound (`certified_fanout_lower_bound_v2`) bằng bipartite matching để skip sớm các mức `II` không đủ slot kề trước khi gọi SAT.
4. Áp symmetry breaking cho các nhóm nút có tập cạnh vào/ra giống hệt nhau (`SB-Twin`), đồng thời tắt `SB-Stab` vì cả ba đợt đo đều cho thấy `SB-Stab` không giải thêm được case nào.

| Giai đoạn | Thiết lập | `o6` | `o6_sb_twin` | `dir_g_lite_v2` | `dir_g_lite_v2_nostab` (chuẩn) |
|---|---|---:|---:|---:|---:|
| Proof audit (WP47-48) | Audit độc lập trong `M_abstract` | - | - | 14/14 PROVED | 14/14 PROVED |
| Linux dev set (WP43) | 300 trials, VM `cgra`, cgroup v2, timeout 12s | 40/60 (`8.80s`) | 55/60 (`3.16s`) | 55/60 (`3.07s`) | 55/60 (`3.07s`) |
| Frozen Holdout V3 (WP52, N=23) | 460 trials, VM `cgra`, timeout 30s, `R=4` | 45/115 (`37.54s`) | 50/115 (`34.53s`) | 50/115 (`34.28s`) | 50/115 (`34.27s`) |
| 18 fresh holdout cases | 360 trials chưa từng chạy trước WP52 | 40/90 (`34.62s`) | 45/90 (`30.76s`) | 45/90 (`30.40s`) | 45/90 (`30.39s`) |
| Witness validation (WP52 + WP55) | Re-validate độc lập không gọi solver | 0 invalid | 0 invalid | 0 invalid | 205/205 valid (0 invalid) |

Số trong ngoặc là `Mean PAR-2` (thời gian thật nếu solved, phạt 2x timeout nếu không giải được; càng thấp càng tốt). Preflight cgroup v2 trên CPU `0` với `MemoryMax = 8 GiB` đã xác minh peak giảm từ `66.82 MiB` xuống `3.85 MiB` giữa hai scope riêng.

## Ba giới hạn cần giữ rõ khi nghiệm thu

1. Mọi chứng minh và benchmark đều thuộc model trừu tượng `M_abstract` (`A1`: unit latency, direct links, `R` local registers mỗi PE). Các ràng buộc của physical ISA như opcode, ép branch `beq` ở cycle cuối `II - 1`, sinh assembly hay multi-hop routing nằm ngoài scope này. Vì vậy `SAT-MapIt Original` được gắn nhãn `NOT_COMPARABLE`.
2. Ngoại trừ `resource_saturation-16` (`II = 1`), 10 solved cases còn lại (`II >= 2`) được ghi nhận là `verified_feasible_ii` (witness hợp lệ qua dual validator), còn `independently_certified_minimum_ii` giữ `null` vì chưa có UNSAT certificate độc lập cho mọi `II` nhỏ hơn.
3. Trên `register_pressure_stress-64` (16 twin groups cỡ 4, `R = 4`), cả ba variant bật `SB-Twin` đều timeout 30s trong khi `o6` giải được trong 14.7s. Ở `II = 128`, vòng lặp `fanout_lb_v2` cộng thêm khoảng `0.90s` Python overhead. Ngoài ra, tập Holdout V3 đã tiêu thụ trong WP52 nên mọi tối ưu v3 về sau bắt buộc phải đánh giá trên một tập Holdout V4 mới.

## Trạng thái Git hiện tại

- Branch đóng gói: `release/glite-v2-acceptance`, tag `v0.6-glite-v2-rc1`.
- Mã nguồn `src/`: 0 dòng thay đổi kể từ commit `6bf3ffa1e`.
- Audit độc lập WP55: `APPROVED_POST_HOLDOUT_EVIDENCE` và `READY_FOR_PAPER_DRAFTING_M_ABSTRACT_SCOPE`.
- Nhánh `main`: chưa merge, chờ bạn xác nhận tại [ACCEPTANCE_CHECKLIST_VI.md](./ACCEPTANCE_CHECKLIST_VI.md).

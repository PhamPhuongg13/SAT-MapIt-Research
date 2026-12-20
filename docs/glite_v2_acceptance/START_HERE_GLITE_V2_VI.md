# Hướng dẫn đọc và nghiệm thu bản G-Lite v2 (`v0.6-glite-v2-rc1`)

Trang này tổng hợp nhanh các tài liệu cần mở và kết quả chính của bản tối ưu G-Lite v2 trước khi bạn quyết định duyệt merge về `main`.

## Các tài liệu trong gói nghiệm thu

| Tài liệu | Nội dung |
|---|---|
| [GLITE_V2_ACCEPTANCE_REPORT_VI.html](./GLITE_V2_ACCEPTANCE_REPORT_VI.html) | Bản web 1 tệp chứa toàn bộ báo cáo, 6 biểu đồ vector và bảng lọc tương tác 23 ca holdout. |
| [GLITE_V2_ACCEPTANCE_DOSSIER_VI.md](./GLITE_V2_ACCEPTANCE_DOSSIER_VI.md) | Hồ sơ nghiên cứu đầy đủ 8 chương dạng Markdown. |
| [ACCEPTANCE_CHECKLIST_VI.md](./ACCEPTANCE_CHECKLIST_VI.md) | Bảng kiểm 12 tiêu chí kỹ thuật và phần xác nhận nghiệm thu. |
| [DATA_SNAPSHOT.json](./DATA_SNAPSHOT.json) và [SHA256SUMS](./SHA256SUMS) | Bản chụp số liệu máy đọc từ 8 tệp JSON gốc và mã kiểm tra toàn vẹn. |

## Tóm tắt vấn đề và kết quả chính

Khi biên dịch một vòng lặp phần mềm lên kiến trúc CGRA (mảng gồm nhiều phần tử xử lý nhỏ nối lưới với nhau, mỗi phần tử có `R` thanh ghi cục bộ), trình biên dịch cần xếp từng phép toán vào đúng vị trí phần tử xử lý và đúng chu kỳ đồng hồ sao cho các vòng lặp kế tiếp chạy gối đầu với khoảng cách ngắn nhất. Khoảng cách tính bằng số chu kỳ giữa hai lượt lặp liên tiếp gọi là khoảng khởi tạo (`II`). Giá trị `II` càng nhỏ thì mạch xử lý càng nhanh.

Ở phiên bản Stage 4 trước đây, bộ mã hóa SAT thuần đúng về mặt toán học nhưng sinh ra hàng triệu mệnh đề bảo toàn dữ liệu nên thường chạm trần 8 GiB RAM (OOM) trên các đồ thị vừa và lớn. Bản **G-Lite v2** (cấu hình chuẩn đề xuất: `dir_g_lite_v2_nostab`) giải quyết nút thắt này bằng bốn thay đổi chính:

1. Nén ràng buộc bảo toàn theo ngưỡng thời gian (`O6`), giảm mạnh số mệnh đề mà giữ nguyên tương đương logic, xóa sạch lỗi tràn RAM (đỉnh cao nhất trên 520 lượt chạy holdout là `414.22 MiB` trên trần `8,192 MiB`).
2. Thêm nhánh xếp lịch trực tiếp cho cấu trúc hình sao thuần (`pure-star`), giúp giải `high_fanout-64` và `high_fanout-96` trong khoảng `0.038s` thay vì hết giờ 30 giây.
3. Tính cận dưới sức chứa theo số nhánh ra (`certified_fanout_lower_bound_v2`) bằng ghép cặp hai phía để loại sớm các mức `II` không đủ khe trống trước khi gọi SAT.
4. Phá đối xứng cho các nhóm nút có cấu trúc vào/ra giống hệt nhau (`SB-Twin`), đồng thời tắt cơ chế phụ `SB-Stab` vì thực nghiệm qua ba chiến dịch đều cho thấy `SB-Stab` không giải thêm được bài nào.

| Giai đoạn kiểm chứng | Thiết lập | `o6` | `o6_sb_twin` | `dir_g_lite_v2` | `dir_g_lite_v2_nostab` (chuẩn) |
|---|---|---:|---:|---:|---:|
| Chứng minh lý thuyết (WP47-48) | Kiểm toán độc lập trong `M_abstract` | - | - | 14/14 PROVED | 14/14 PROVED |
| Tập phát triển Linux (WP43) | 300 trials, VM `cgra`, cgroup v2, giới hạn 12s | 40/60 (`8.80s`) | 55/60 (`3.16s`) | 55/60 (`3.07s`) | 55/60 (`3.07s`) |
| Holdout V3 đóng băng (WP52, N=23) | 460 trials, VM `cgra`, giới hạn 30s, `R=4` | 45/115 (`37.54s`) | 50/115 (`34.53s`) | 50/115 (`34.28s`) | 50/115 (`34.27s`) |
| Phân tầng 18 ca Holdout mới | 360 trials chưa từng chạy trước WP52 | 40/90 (`34.62s`) | 45/90 (`30.76s`) | 45/90 (`30.40s`) | 45/90 (`30.39s`) |
| Kiểm định nghiệm (WP52 + WP55) | Chạy lại validator độc lập không gọi solver | 0 sai | 0 sai | 0 sai | 205/205 hợp lệ (0 sai) |

Số trong ngoặc là điểm `Mean PAR-2` (thời gian chạy thật nếu giải xong, phạt gấp đôi giới hạn thời gian nếu hết giờ; càng thấp càng tốt). Cơ chế cô lập RAM cgroup v2 đã được kiểm tra trước khi chạy trên CPU `0` với trần `8 GiB` (đỉnh bộ nhớ giảm từ `66.82 MiB` xuống `3.85 MiB` giữa hai scope riêng).

## Ba giới hạn cần giữ rõ khi nghiệm thu

1. Mọi chứng minh và kết quả đo thuộc mô hình trừu tượng `M_abstract` (`A1`, độ trễ 1 chu kỳ, kết nối trực tiếp, `R` thanh ghi cục bộ). Các yếu tố của trình biên dịch vật lý đầy đủ như mã lệnh cụ thể, ép lệnh rẽ nhánh `beq` ở chu kỳ cuối `II - 1`, sinh hợp ngữ hoặc định tuyến nhiều chặng nằm ngoài phạm vi này. Vì vậy `SAT-MapIt Original` được đánh dấu là `NOT_COMPARABLE`.
2. Ngoại trừ `resource_saturation-16` (`II = 1`), 10 ca giải được còn lại (`II >= 2`) được ghi nhận là `verified_feasible_ii` (nghiệm hợp lệ đã qua kiểm định kép), còn trường `independently_certified_minimum_ii` giữ giá trị `null` vì chưa có chứng chỉ UNSAT độc lập cho mọi `II` nhỏ hơn.
3. Trên `register_pressure_stress-64` (16 nhóm twin cỡ 4, `R = 4`), cả ba biến thể bật `SB-Twin` đều hết giờ 30s trong khi `o6` giải được trong 14.7s. Ở `II = 128`, vòng lặp `fanout_lb_v2` cộng khoảng `0.90s` chi phí Python. Ngoài ra, tập Holdout V3 đã được mở một lần trong WP52 nên bất kỳ cải tiến thuật toán v3 nào về sau phải đánh giá trên một tập Holdout V4 mới.

## Trạng thái Git hiện tại

- Nhánh đóng gói: `release/glite-v2-acceptance`, tag ứng viên `v0.6-glite-v2-rc1`.
- Mã nguồn `src/`: 0 dòng thay đổi kể từ commit `6bf3ffa1e`.
- Kiểm toán độc lập WP55: `APPROVED_POST_HOLDOUT_EVIDENCE` và `READY_FOR_PAPER_DRAFTING_M_ABSTRACT_SCOPE`.
- Nhánh `main`: chưa merge, chờ bạn xác nhận tại [ACCEPTANCE_CHECKLIST_VI.md](./ACCEPTANCE_CHECKLIST_VI.md).

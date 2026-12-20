# BẮT ĐẦU TẠI ĐÂY — HƯỚNG DẪN ĐỌC & NGHIỆM THU G-LITE v2 (`v0.6-glite-v2-rc1`)

**Một điểm mở duy nhất dành cho Chủ nhiệm Nghiên cứu — đọc mượt trong 15–20 phút, giải thích mọi khái niệm bằng ví dụ đời thường trước khi vào số liệu.**

---

## 1. Mở nhanh tài liệu phù hợp với bạn

| Mục tiêu của bạn | Tài liệu nên mở | Ghi chú |
|---|---|---|
| **Đọc đẹp nhất trên trình duyệt / điện thoại** | [GLITE_V2_ACCEPTANCE_REPORT_VI.html](./GLITE_V2_ACCEPTANCE_REPORT_VI.html) | 1 tệp HTML độc lập, nhúng sẵn 6 biểu đồ vector, có bộ lọc tương tác cho bảng 23 ca holdout. |
| **Đọc báo cáo đầy đủ dạng Markdown** | [GLITE_V2_ACCEPTANCE_DOSSIER_VI.md](./GLITE_V2_ACCEPTANCE_DOSSIER_VI.md) | 8 chương mạch lạc: giải thích dễ hiểu → thuật toán & chứng minh → kết quả WP41/WP43/WP50/WP52 → kết quả âm → đính chính WP55 → khung bài báo. |
| **Ký duyệt nghiệm thu bản `gv2`** | [ACCEPTANCE_CHECKLIST_VI.md](./ACCEPTANCE_CHECKLIST_VI.md) | Bảng kiểm 12 tiêu chí đã tích sẵn bằng chứng + phần ô quyết định của bạn cho bước merge `main`. |
| **Xem số liệu máy đọc & khóa kiểm định** | [DATA_SNAPSHOT.json](./DATA_SNAPSHOT.json) · [SHA256SUMS](./SHA256SUMS) | 100% số liệu rút tự động từ 8 tệp JSON bất biến, 0% chép tay. |

---

## 2. Tóm tắt 60 giây: Chúng ta đã làm được gì ở bản G-Lite v2 này?

Hãy hình dung bài toán của chúng ta giống như **sắp xếp lịch cho một dây chuyền lắp ráp trên bàn cờ điện tử (CGRA)**: mỗi ô trên bàn cờ là một bộ xử lý nhỏ (**PE**), có vài ngăn tủ tạm (**thanh ghi cục bộ `R`**), và mục tiêu là tìm **nhịp khởi động `II` nhỏ nhất** (cứ mỗi `II` nhịp đồng hồ lại đưa được một vòng lặp mới vào dây chuyền mà không ai đụng chỗ hay ghi đè dữ liệu của ai).

- **Vấn đề ở Stage 4 cũ:** Dùng SAT thuần đúng về mặt toán học nhưng sinh hàng triệu ràng buộc, dẫn đến **tràn RAM 8 GiB (OOM)** trên nhiều bài toán thực tế.
- **Giải pháp G-Lite v2 (cấu hình chuẩn khuyến nghị: `dir_g_lite_v2_nostab`):**
  1. **Nén ràng buộc `O6`:** Thay vì kiểm tra từng cặp vị trí, đặt "chuông báo ghi đè theo ngưỡng thời gian" → **xóa sạch lỗi tràn RAM** (đỉnh RAM cao nhất trên 520 lượt thi holdout chỉ **414.22 MiB / 8,192 MiB**, `0` OOM).
  2. **Nhánh nhanh `Pure-Star`:** Gặp phép toán tỏa nhánh hình sao thuần thì xếp thẳng bằng công thức toán học đã chứng minh tối ưu trong **< 0.04 giây** (nhanh hơn **22.5× – 175.2×** so với SAT).
  3. **Cận dưới `Fanout Bound v2`:** Đếm chỗ trống xung quanh PE nguồn trước khi dựng bài toán SAT để bỏ qua sớm các giá trị `II` chắc chắn thiếu chỗ.
  4. **Phá đối xứng `SB-Twin` (và bỏ `SB-Stab`):** Gắn thứ tự cho các cặp phép toán giống hệt nhau để tránh máy giải thử đi thử lại các cách xếp trùng nhau; tắt `SB-Stab` vì thực nghiệm nhất quán cho thấy nó không có lợi ích ròng.

### Bảng KPI cốt lõi (100% trích trực tiếp từ JSON bất biến)

| Chặng kiểm chứng | Phạm vi & Môi trường | `o6` (nền tảng) | `o6_sb_twin` | `dir_g_lite_v2` | **`dir_g_lite_v2_nostab` (Chuẩn)** |
|---|---|---:|---:|---:|---:|
| **Chứng minh lý thuyết (WP47–48)** | Kiểm toán độc lập trong `M_abstract` | — | — | **14/14 PROVED** | **14/14 PROVED** |
| **Tập phát triển Linux (WP43)** | 300 trials, VM `cgra`, cgroup v2, trần 12s | 40/60 (`8.80s`) | 55/60 (`3.16s`) | 55/60 (`3.07s`) | **55/60 (`3.07s`)** |
| **Đề thi thật Holdout V3 (WP52, N=23)** | 460 trials, VM `cgra`, trần 30s, `R=4` | 45/115 (`37.54s`) | 50/115 (`34.53s`) | 50/115 (`34.28s`) | **50/115 (`34.27s`)** |
| **Phân tầng 18 ca Holdout mới hoàn toàn** | 360 trials, chưa từng chạy trước WP52 | 40/90 (`34.62s`) | 45/90 (`30.76s`) | 45/90 (`30.40s`) | **45/90 (`30.39s`)** |
| **Độ tin cậy nghiệm (WP52 + WP55)** | Tái kiểm định kép không gọi solver | 0 sai | 0 sai | 0 sai | **205/205 hợp lệ (`0` sai)** |

*(Giá trị trong ngoặc là điểm `Mean PAR-2` — càng thấp càng tốt; cô lập RAM cgroup v2 đã chứng minh giảm từ `66.82 MiB` xuống `3.85 MiB` dưới trần `8 GiB` trên đơn nhân CPU `0`.)*

---

## 3. Ba giới hạn khoa học giữ nguyên trung thực (không phóng đại)

1. **Phạm vi mô hình `M_abstract` (`A1`):** Mọi chứng minh và kết quả đo áp dụng cho mô hình toán học trừu tượng (`R` thanh ghi cục bộ, độ trễ 1 chu kỳ, kết nối trực tiếp) — **không** tuyên bố thay thế trình biên dịch vật lý đầy đủ có lệnh rẽ nhánh `beq` cố định chu kỳ cuối, sinh hợp ngữ hay định tuyến nhiều chặng (`SAT-MapIt Original` được gắn nhãn rõ là `NOT_COMPARABLE`).
2. **Nghiệm khả thi đã kiểm định (`verified_feasible_ii`) vs Tối ưu toàn cục:** Chỉ `resource_saturation-16` (`II=1`) có chứng chỉ tối ưu độc lập; `10` ca giải được còn lại (`II >= 2`) báo cáo trung thực là `verified_feasible_ii` (`independently_certified_minimum_ii = null`).
3. **Điểm yếu được công khai thẳng thắn:** Trên `register_pressure_stress-64` (16 nhóm sinh đôi, `R=4`), `SB-Twin` bị hồi quy (hết giờ 30s trong khi `o6` giải được trong 14.7s); trên `II=128`, vòng lặp `fanout_lb_v2` cộng ~`0.90s` chi phí Python; và tập **Holdout V3 đã tiêu thụ xong** nên mọi cải tiến thế hệ v3 về sau bắt buộc phải đánh giá trên một tập **Holdout V4 mới hoàn toàn**.

---

## 4. Trạng thái đóng gói hiện tại

- **Nhánh release:** `release/glite-v2-acceptance` · **Tag ứng viên:** `v0.6-glite-v2-rc1`
- **Đóng băng mã nguồn `src/`:** `0` dòng thay đổi kể từ `6bf3ffa1e`
- **Phán quyết kiểm toán độc lập WP55:** **`APPROVED_POST_HOLDOUT_EVIDENCE`** / **`READY_FOR_PAPER_DRAFTING_M_ABSTRACT_SCOPE`**
- **Nhánh `main`:** Chưa merge — chờ bạn đọc xong và ký xác nhận tại [ACCEPTANCE_CHECKLIST_VI.md](./ACCEPTANCE_CHECKLIST_VI.md).

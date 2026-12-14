# BẮT ĐẦU TẠI ĐÂY — HƯỚNG DẪN ĐỌC NGHIÊN CỨU SAT-MAPIT

**Điểm khởi đầu duy nhất dành cho Chủ nhiệm Nghiên cứu, Giảng viên và Người đánh giá**

---

## 1. Nghiên cứu này đang giải quyết bài toán gì?

Khi chạy các chương trình nhúng trên kiến trúc phần cứng tiết kiệm năng lượng **CGRA** (lưới gồm nhiều bộ xử lý nhỏ nối với nhau, ở đây là lưới **4×4 = 16 phần tử xử lý**, mỗi phần tử có **4 hoặc 10 thanh ghi** cục bộ), trình biên dịch cần quyết định phép toán nào chạy ở đâu, vào chu kỳ đồng hồ nào và cất dữ liệu vào thanh ghi nào.

Thước đo hiệu năng quan trọng nhất là **Khoảng khởi tạo `II` (Initiation Interval)**: cứ sau mỗi `II` chu kỳ đồng hồ thì một lần lặp mới lại bắt đầu chạy gối đầu vào phần cứng. **`II` càng nhỏ, mạch chạy càng nhanh** nếu cả hai chạy cùng một mô hình phần cứng và cùng hợp đồng lập lịch. Chúng ta đang đánh giá công trình **SAT-MapIt-Research (phiên bản Stage 4)** so với hai công cụ chính chủ của tác giả gốc (**SAT-MapIt Original** có xét thanh ghi + rẽ nhánh cuối kernel + hợp ngữ và **SAT-MapIt-Lite** bỏ qua thanh ghi) trên cùng một máy chủ Google Cloud, cùng bộ 6 đồ thị chuẩn công khai và kiểm chứng độc lập chặt chẽ.

---

## 2. Kết quả quan trọng nhất (Tóm tắt 60 giây — đã hiệu chỉnh theo Kiểm toán Khoa học Độc lập)

Trong tổng số **18 nhóm cấu hình sản xuất** (145 lượt chạy đo thực tế: **139 nghiệm đạt kiểm chứng đặt-định tuyến độc lập, 6 ca chạm trần RAM 8 GiB** gồm 5 ca sản xuất + 1 ca Pilot Stage 2, và 70 lượt chưa chạy):

- **Kết quả ở bài toán bỏ qua thanh ghi (`Pre-RA` so với `SAT-MapIt-Lite`):** Hai phương pháp **hòa `II` trên toàn bộ 5/5 bài giải được** (`bit-count1` `II=3`, `reverse-bits1` `II=3`, `stringsearch1` `II=2`, `sha-transform1` `II=3`, `gsm1` `II=4`), còn `sha11` bị OOM 8 GiB ở Research trong khi `Lite` giải được ở `II = 8`.
- **Quan sát khác hợp đồng ở bài toán có thanh ghi (`Full-RA` so với `SAT-MapIt Original`):**
  - **2 nhóm (`bit-count1 R=4, 10`) có `II` khác nhau (`Research II = 3` vs `Original II = 4`):** Tuy nhiên, **kiểm toán khoa học độc lập và đối chứng mã nguồn trên VM `cgra` đã xác định chưa đủ bằng chứng kết luận thắng lợi cùng mô hình vật lý (`H-01`)**. Lý do: `Original` khóa lệnh rẽ nhánh `beq` (nút 5) ở chu kỳ cuối cùng `II - 1` nên đã loại `II = 3` ngay bước lập mô hình cạnh `4→5` *trước khi gọi bộ giải Z3 hay RA* (`z3_calls = 0`). Trong khi đó, cả 6 nghiệm `bit-count1` của Research đạt `II = 3` ngay từ ứng viên đầu tiên (`mappings_blocked = 0`) dưới mô hình trừu tượng `M_abstract` và đặt lệnh `beq` ở `cycle = 1 ≠ 2`, không kiểm tra ISA đích đơn vật lý hay hợp ngữ cuối. Vì vậy, kết quả này được báo cáo trung thực là **quan sát tạm thời dưới hai hợp đồng khác nhau**.
  - **4 nhóm hòa `II = 3`** (`reverse-bits1 R=4, 10` thỏa nhánh-ở-cuối 6/6; `sha-transform1 R=4, 10` đặt nhánh không ở chu kỳ cuối).
  - **4 nhóm Research hết RAM 8 GiB (`OOM`)** (`stringsearch1 R=4, 10` ~71s; `sha11 R=4, 10` ~76,5s) và **2 nhóm Chưa chạy** (`gsm1 R=4, 10`), trong khi `Original` giải thành công **12/12 nhóm Full-RA** (đạt cả kiểm chứng hợp ngữ vật lý độc lập mới **24/24**).
- **Chẩn đoán và khắc phục hậu kiểm toán:** Đã xác minh trực tiếp qua profiler pha (`M-03`) việc `reverse-bits1` dựng `6,91M` mệnh đề nhánh legacy trong `11,38s` và `stringsearch1 R=4` đi vào nhánh cũ `horizon = 58`; đã lập lại chỉ mục tệp sạch cho lỗi đường dẫn CSV (`M-02`); đã bác bỏ nghi vấn rò rỉ trạng thái solver ở Original (`M-01`); và đã siết chặt trình kiểm chứng chứng chỉ `strict_ra_validator.py` (chặn **24/24** mẫu thử đối kháng, khắc phục `H-02`). Không tính tỷ số tăng tốc (`speedup`) vì khác họ bộ giải.

---

## 3. Lộ trình đọc tài liệu nhanh (20–30 phút)

| Thứ tự | Nên mở tài liệu / trang tính nào? | Nội dung & Mục tiêu | Liên kết mở trực tiếp |
|---:|---|---|---|
| **1** | **Tài liệu này (`START_HERE_VI.md`)** | Hiểu bức tranh trung thực gồm cả các giới hạn khoa học đã kiểm toán. | Đang xem trực tiếp |
| **2** | **Workbook — Tab `A1_Huong_Dan_Doc` & `A2_Tong_Quan_Dashboard`** | Đọc ngay bức tranh đầy đủ **18 nhóm sản xuất**, biểu đồ tổng quan và phạm vi hợp đồng. | [Mở Workbook Excel](./docs/research_presentation/SAT_MapIt_Research_Workbook_VI.xlsx) |
| **3** | **Workbook — Tab `A3_So_Sanh_Original` & `A4_So_Sanh_Lite`** | Xem bảng so sánh song song hai tầng: `Full-RA` vs `Original` và `Pre-RA` vs `Lite`. | [Mở Workbook Excel](./docs/research_presentation/SAT_MapIt_Research_Workbook_VI.xlsx) |
| **4** | **Báo cáo nghiên cứu đầy đủ (`PDF` hoặc `DOCX`)** | Đọc 8 chương giải thích từ cơ bản đến phân tích kiểm chứng `H-01`/`H-02`/`M-01`/`M-02`/`M-03`. | [Báo cáo PDF](./docs/research_presentation/RESEARCH_REPORT_VI.pdf) · [DOCX](./docs/research_presentation/RESEARCH_REPORT_VI.docx) · [Markdown](./docs/research_presentation/RESEARCH_REPORT_VI.md) |
| **5** | **Hồ sơ phản hồi kiểm toán khoa học (`STAGE5_REVIEW_RESPONSE.md`)** | Xem chi tiết từng bằng chứng đối kháng, SHA-256 và đối chứng nguồn-chạy thực tế. | [Hồ sơ phản hồi](./docs/overnight/independent_review/STAGE5_REVIEW_RESPONSE.md) |

*(Ghi chú: Nhóm B gồm 19 trang tính màu xám ở cuối file Excel lưu giữ nguyên vẹn dữ liệu kỹ thuật thô, 44 cấu hình lịch sử DATE 2023 cho mục đích đối soát bất biến.)*

---

## 4. Từ điển 6 thuật ngữ cốt lõi (Giải thích không cần kiến thức nền)

- **DFG (Đồ thị luồng dữ liệu):** Sơ đồ nối các phép toán trong một vòng lặp (nút = phép toán, mũi tên = đường truyền dữ liệu).
- **II (Khoảng khởi tạo):** Số nhịp đồng hồ giữa hai vòng lặp liên tiếp. Chỉ so sánh công bằng trực tiếp khi hai bên tuân thủ cùng một mô hình phần cứng.
- **Ràng buộc nhánh ở chu kỳ cuối (`beq` tại `II - 1`):** Yêu cầu phần cứng của `Original` buộc lệnh rẽ nhánh kết thúc vòng lặp phải nằm đúng ở nhịp cuối cùng của kernel.
- **Full-RA (`Original` vs `M_abstract`):** `Original` cấp phát thanh ghi đích đơn vật lý và sinh hợp ngữ (`LWD`/`Kernel`/`SWD`); `Research Stage 4` chứng minh khả thi trừu tượng cho phép cập nhật đồng thời `ROUT` và thanh ghi nội bộ (`M_abstract`).
- **OOM & Chưa chạy (`NOT_RUN`):** Trần 8 GiB khiến tiến trình bị ngắt (`OOM`) hoặc dừng hàng đợi (`NOT_RUN`), luôn được giữ nguyên, không quy về 0.
- **Kiểm chứng độc lập siết chặt (`strict_ra_validator.py`):** Tách rạch ròi ba phạm vi chứng nhận (**24/24** hợp ngữ vật lý Original, **18/18** `M_abstract`, **97/97** Pre-RA), không còn gộp chung dưới một nhãn.

---

## 5. Những gì đã hoàn thành vs. Điều kiện tiên quyết cho bước tiếp theo

**Đã hoàn thành và xác minh độc lập:**
- Tái lập đối chứng đầy đủ trên VM `cgra`, chạy lại trọn bộ **256/256** kiểm thử đơn vị Stage 4, xác thực SHA-256 toàn bộ **42/42** tệp chuẩn gốc, kiểm toán độc lập toàn bộ **139/139** chứng chỉ nghiệm, khắc phục đường dẫn CSV và kiểm chứng bộ thử đối kháng **24/24** cho trình kiểm định mới.
- Trình bày trung thực bức tranh **18 nhóm sản xuất**, hạ cấp kết quả `bit-count1` về quan sát khác hợp đồng mô hình.

**Chưa hoàn thành / Phải làm trước khi tối ưu thuật toán `v2`:**
- **Chưa chứng minh tương đương trên cùng mô hình vật lý (`H-01`):** Cần thử nghiệm Research với ràng buộc `beq` ở chu kỳ `II - 1` và cấp phát thanh ghi đích đơn vật lý trước khi kết luận liệu Research có đạt `II = 3` trên cùng phần cứng với `Original` hay không.
- Bài toán `gsm1` Full-RA (`NOT_RUN`), 44 cấu hình DATE 2023 & `PathSeeker` (`BLOCKED`), và mọi tối ưu thuật toán `v2` (`LEGACY_DOMAIN_PLACEMENTS = 0`, Tseitin `C3`) giữ tách riêng để đảm bảo kỷ luật khoa học.

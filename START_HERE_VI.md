# BẮT ĐẦU TẠI ĐÂY — HƯỚNG DẪN ĐỌC NGHIÊN CỨU SAT-MAPIT

**Điểm khởi đầu duy nhất dành cho Chủ nhiệm Nghiên cứu, Giảng viên và Người đánh giá**

---

## 1. Nghiên cứu này đang giải quyết bài toán gì?

Khi chạy các chương trình nhúng trên kiến trúc phần cứng tiết kiệm năng lượng **CGRA** (lưới gồm nhiều bộ xử lý nhỏ nối với nhau, ở đây là lưới **4×4 = 16 phần tử xử lý**, mỗi phần tử có **4 hoặc 10 thanh ghi** cục bộ), trình biên dịch cần quyết định phép toán nào chạy ở đâu, vào chu kỳ đồng hồ nào và cất dữ liệu vào thanh ghi nào.

Thước đo hiệu năng quan trọng nhất là **Khoảng khởi tạo `II` (Initiation Interval)**: cứ sau mỗi `II` chu kỳ đồng hồ thì một lần lặp mới lại bắt đầu chạy gối đầu vào phần cứng. **`II` càng nhỏ, mạch chạy càng nhanh**. Chúng ta đang đánh giá công trình **SAT-MapIt-Research (phiên bản Stage 4)** so với hai công cụ chính chủ của tác giả gốc (**SAT-MapIt Original** có xét thanh ghi và **SAT-MapIt-Lite** bỏ qua thanh ghi) trên cùng một máy chủ Google Cloud, cùng bộ 6 đồ thị chuẩn công khai và cùng quy trình kiểm chứng nghiệm độc lập.

---

## 2. Kết quả quan trọng nhất (Tóm tắt 60 giây)

Tổng cộng có **145 lượt chạy thực tế** (139 nghiệm đạt kiểm chứng độc lập, 6 ca chạm trần RAM 8 GiB):

- **Thắng về chất lượng lịch trình ở bài toán có thanh ghi (`bit-count1`, cả 4 và 10 thanh ghi):** Thuật toán tác giả (`Original`) chỉ đạt `II = 4 chu kỳ`, còn phương pháp của chúng ta đạt **`II = 3 chu kỳ`** — tức **giảm 25% độ trễ khởi tạo** và **tăng 33,33% thông lượng lý thuyết** ở trạng thái ổn định. Lưu ý trung thực về phạm vi mô hình: chiến thắng này so sánh hai mô hình cấp phát thanh ghi tương thích có kiểm soát (`M_abstract` chứng minh khả thi trừu tượng của Research so với kiểm tra thanh ghi vật lý kèm hợp ngữ ở mức bán phần của Original), và thời gian tìm nghiệm của chúng ta mất 3,07 giây so với 0,76 giây của tác giả.
- **Tương đương trên các bài toán giải được còn lại:** Hòa ở `reverse-bits1` (`II = 3`), `sha-transform1` (`II = 3`, Research chứng minh toán học `II = 2` vô nghiệm) và cả 5/5 bài toán giải được ở chế độ không thanh ghi so với `Lite`. Tổng hợp 11 nhóm so sánh chính thức: **2 thắng · 9 hòa · 0 thua**.
- **Hạn chế trung thực cần giải quyết ở bước tiếp theo:** Tác giả giải trọn vẹn 6/6 bài toán rất nhanh (0,3–9,6 giây, ≤ 142 MiB RAM). Phương pháp của chúng ta gặp trần **8 GiB RAM (OOM)** ở **5 cấu hình sản xuất** (`sha11` Pre-RA/Full-RA R=4,10 ~76,5–76,9s và `stringsearch1` Full-RA R=4,10 ~71s — suy luận do ngưỡng rẽ nhánh `20.000` rơi về bộ mã hóa cũ), cộng thêm 1 ca Pilot Stage 2, đồng thời mất trung vị **896,54 giây (~14,9 phút)** cho `gsm1` không thanh ghi (6,02 triệu mệnh đề logic).
- **Minh bạch khoa học:** Không tính tỷ số tăng tốc thời gian (`speedup`) vì hai họ bộ giải (`Z3` đơn nghiệm vs `PySAT` tìm tối ưu + chứng minh vô nghiệm) không tương đương mục tiêu tìm kiếm.

---

## 3. Lộ trình đọc tài liệu nhanh (20–30 phút)

| Thứ tự | Nên mở tài liệu / trang tính nào? | Nội dung & Mục tiêu | Liên kết mở trực tiếp |
|---:|---|---|---|
| **1** | **Tài liệu này (`START_HERE_VI.md`)** | Hiểu bức tranh lớn và lộ trình đọc trong 3 phút. | Đang xem trực tiếp |
| **2** | **Workbook — Tab `A1_Huong_Dan_Doc` & `A2_Tong_Quan_Dashboard`** | Đọc ngay ma trận 6 benchmark, biểu đồ tổng quan và ý nghĩa màu sắc trong 3 phút. | [Mở Workbook Excel](./docs/research_presentation/SAT_MapIt_Research_Workbook_VI.xlsx) |
| **3** | **Workbook — Tab `A3_So_Sanh_Original` & `A4_So_Sanh_Lite`** | Xem bảng so sánh song song hai tầng: tác giả vs chúng ta (từ `II`, thời gian đến RAM). | [Mở Workbook Excel](./docs/research_presentation/SAT_MapIt_Research_Workbook_VI.xlsx) |
| **4** | **Báo cáo nghiên cứu đầy đủ (`PDF` hoặc `DOCX`)** | Đọc 8 chương giải thích từ cơ bản (CGRA, DFG, II là gì?) đến phân tích sâu từng biểu đồ và nguyên nhân OOM. | [Báo cáo PDF](./docs/research_presentation/RESEARCH_REPORT_VI.pdf) · [DOCX](./docs/research_presentation/RESEARCH_REPORT_VI.docx) · [Markdown](./docs/research_presentation/RESEARCH_REPORT_VI.md) |
| **5** | **Workbook — Tab `A5` đến `A9`** | Xem chi tiết chất lượng `II`, RAM đỉnh 8 GiB, phân tích từng benchmark và lộ trình cải tiến tiếp theo. | [Mở Workbook Excel](./docs/research_presentation/SAT_MapIt_Research_Workbook_VI.xlsx) |

*(Ghi chú: Nhóm B gồm 19 trang tính màu xám ở cuối file Excel lưu giữ nguyên vẹn dữ liệu kỹ thuật thô, siêu liên kết bằng chứng và 44 cấu hình lịch sử DATE 2023 cho mục đích đối soát chuyên sâu; người đọc thông thường không cần mở nhóm này.)*

---

## 4. Từ điển 6 thuật ngữ cốt lõi (Giải thích không cần kiến thức nền)

- **DFG (Đồ thị luồng dữ liệu):** Sơ đồ nối các phép toán trong một vòng lặp phần mềm (nút = phép toán, mũi tên = đường truyền dữ liệu).
- **II (Khoảng khởi tạo):** Số nhịp đồng hồ phải chờ giữa hai vòng lặp liên tiếp. Nhỏ hơn = phần cứng xử lý được nhiều vòng lặp hơn mỗi giây.
- **Full-RA vs. Pre-RA:** *Full-RA* có kiểm tra giới hạn số lượng thanh ghi trên từng PE (`R = 4` hoặc `R = 10`); *Pre-RA* giả sử thanh ghi luôn đủ dùng.
- **OOM (Hết RAM 8 GiB):** Hệ điều hành tự động dừng tiến trình khi bộ nhớ vượt quá trần 8 GiB, được giữ nguyên làm kết quả thất bại bộ nhớ thay vì ép thành số 0.
- **Chưa chạy (`NOT_RUN`):** Lượt chưa được thực thi do hết thời gian phiên đo hoặc hàng đợi dừng sau ca OOM.
- **Kiểm chứng độc lập (Witness Validation):** Bước kiểm tra chéo ngoài thuật toán xác nhận tọa độ đặt, trễ phụ thuộc cạnh và định tuyến 4×4 Torus đều hợp lệ, đồng thời kiểm tra tính khả thi thanh ghi dưới `M_abstract` (với Research Full-RA) hoặc kiểm tra bán phần gồm độ phủ kernel, chỉ số thanh ghi `< R` và việc sinh hợp ngữ (với Original Full-RA — không kiểm tra toàn phần tính tương đương hợp ngữ cuối).

---

## 5. Những gì đã hoàn thành vs. Chưa hoàn thành

**Đã hoàn thành đầy đủ và có thể đánh giá độc lập ngay:**
- Thiết lập hoàn chỉnh môi trường đo có kiểm soát (khóa 1 lõi CPU, giới hạn 8 GiB RAM chính xác bằng cgroup v2) trên máy chủ Google Cloud.
- So sánh song song hai chiều với cả `SAT-MapIt Original` (Full-RA `R = 4, 10`) và `SAT-MapIt-Lite` (Pre-RA) trên 6 đồ thị chuẩn công khai chính chủ.
- Phân tích chi tiết bằng telemetry thực nghiệm kết hợp đối soát mã nguồn đối với nút thắt OOM (`sha11` tại `off_H=88`, `stringsearch1` Full-RA tại ngưỡng `20.000`) và nút thắt tốc độ `gsm1`.
- Đóng gói đầy đủ Báo cáo tiếng Việt (`MD`, `DOCX`, `PDF`), Bộ sổ Excel thiết kế lại (28 trang) và Bộ tài liệu kỹ thuật gốc bất biến.

**Chưa hoàn thành / Giữ trạng thái khóa minh bạch:**
- Bài toán `gsm1` ở chế độ Full-RA (của nhóm nghiên cứu) chưa chạy trong cửa sổ thời gian phiên đo (tác giả đã chạy xong ở `II = 4`, 4,22 giây).
- Bộ 44 cấu hình trích từ bài báo lịch sử DATE 2023 và đối thủ `PathSeeker` giữ trạng thái chưa thể tái lập nguyên bản do thiếu hồ sơ mã nguồn gốc xác thực từ tác giả.
- Các đề xuất tối ưu mã hóa CNF (để sửa OOM `sha11`, `stringsearch1` Full-RA và rút ngắn thời gian `gsm1`) được ghi nhận thành giả thuyết cho phiên bản tiếp theo, chưa sửa đổi mã nguồn trong đợt đánh giá này.

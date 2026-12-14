## V3 — APPROVED · 91/100

**CRITICAL 0 · HIGH 0 · MEDIUM 2 · LOW 4.** Bản V3 đạt ngưỡng phê duyệt của chủ nhiệm nghiên cứu. Ba phát hiện V2 đã được xử lý đầy đủ, hai phát hiện được xử lý một phần, và lỗi thống kê RAM còn sót ở một mục khác của báo cáo. Phát hiện HIGH về `bit-count1` đã được khép lại.

| Tiêu chí | Điểm | Căn cứ |
|---|---:|---|
| Khả năng đọc và hiểu của người chưa biết dự án | **24/25** | Hai hướng dẫn giải thích thuật ngữ và có lộ trình đọc. Cả 12 liên kết tương đối đều trỏ đến tệp tồn tại. |
| Chất lượng giải thích kiến thức và kết quả | **22/25** | Tóm tắt phân biệt kết quả cùng `II` với bằng chứng `UNSAT`. Một số ô workbook vẫn diễn đạt suy luận nhân quả như kết quả đã xác nhận. |
| Workbook UI/UX và mức độ bám sát thiết kế mẫu | **22/25** | A1–A9 dùng Times New Roman và ba màu xanh chính của mẫu. Biểu đồ A6 bị chia qua hai trang in, và bộ ảnh QA còn một trang dư từ lần xuất trước. |
| Tính chính xác khoa học và bảo toàn số liệu | **23/25** | Nhóm B và 215 dòng sổ cái khớp nguồn. Cách gọi thống kê RAM và mức độ chắc chắn của vài kết luận vẫn thiếu nhất quán. |
| **Tổng** | **91/100** | |

### Đối chiếu sáu phát hiện V2

| # | Kết quả V3 |
|---|---|
| **1 · HIGH** | **Đã xử lý phát hiện HIGH.** Cả sáu lượt Research Full-RA trên `bit-count1` có `mappings_tested=1`, `mappings_blocked=0`. `A2!C12` và báo cáo ghi đủ hai giá trị. A5 mô tả đúng ứng viên đầu tiên hợp lệ theo `M_abstract`, còn `A8!M5` ghi `mappings_blocked=0`. Các vị trí này đã bỏ quy kết chênh lệch `II` cho blocking clause. A5 và A8 vẫn thiếu cặp trường telemetry đầy đủ theo yêu cầu kiểm tra. **LOW.** |
| **2 · MEDIUM** | **Executive Summary đã sửa.** Markdown, DOCX và PDF ghi 2 thắng, 9 hòa theo `II` đạt được. Trên `sha-transform1`, Research ghi nhận `II=2` vô nghiệm trước khi đạt `II=3`, còn Original/Lite trả về `II=3` mà thiếu metadata chứng minh `II=2` vô nghiệm. Riêng `A9!B7` vẫn gọi đây là “cùng độ tối ưu II”, vượt quá phạm vi bằng chứng của các kết quả hòa. **MEDIUM.** |
| **3 · MEDIUM** | **Sửa một phần.** A2 và A8 đã đánh dấu suy luận rẽ nhánh. Sổ cái ghi `horizon=31` ở `reverse-bits1` Full-RA, và phép trừ thời gian SAT khỏi thời gian tường cho khoảng 13,9 giây ngoài solver. A6 ghi rõ phép suy luận nhưng vẫn gán toàn bộ phần dư cho tiền xử lý và dựng mệnh đề Python. `A3!P8:P9` và `A7!A2` vẫn quy mức RAM tăng cho nhánh legacy hoặc ngưỡng `20.000` bằng ngôn ngữ nhân quả. Dữ liệu đo xác nhận thời gian, RAM và `horizon` đã ghi. Việc quy nguyên nhân dựa trên mã nguồn và phép tính. **MEDIUM.** |
| **4 · MEDIUM** | **Đã sửa.** §6.2 phân biệt Stage 4 production hoàn thành hợp lệ với trung vị **1,213 s** và pilot Stage 2 bị ngắt OOM sau **78,757 s**. Bảng đã bỏ kết luận “nhanh hơn” so với lượt pilot bị ngắt. |
| **5 · LOW** | **§7.2 đã sửa** trong Markdown, DOCX và PDF. Sáu lượt `gsm1` Pre-RA cho trung vị RAM đỉnh **1.500,52 MiB** và cực đại **1.500,94 MiB**. §6.5 vẫn viết `gsm1` “đạt đỉnh 1.500,52 MiB” trong cả ba bản, nên lỗi thống kê còn ở phần tổng hợp. **LOW.** |
| **6 · LOW** | **Đã sửa.** PDF trang 11–12 và hai PNG tương ứng không còn backtick hoặc dấu sao thừa. Các dấu sao còn lại đánh dấu thời gian đến OOM. `3.032.290` và `6.016.634` đều nằm trọn trên một dòng. |

Hai phát hiện **LOW** còn lại thuộc bản in và bộ ảnh QA. Biểu đồ thời gian A6 bị chia giữa `wb_p13.png` và `wb_p14.png`, và PDF kiểm tra workbook xác nhận cùng cách ngắt trang. Thư mục ảnh báo cáo vẫn chứa `rep_p20.png` từ lần xuất trước, trong khi PDF hiện hành có **19 trang**.

### Kiểm tra bảo toàn và phạm vi

- **Git:** Nhánh `docs/research-presentation-redesign` có `HEAD` đúng `8a6b2ea3bb84e8cd7945b83a0b535feeadadfa83`. Lệnh `git diff` được yêu cầu cho `src/`, `tests/` và `docs/overnight/` trả mã 0, với diff rỗng.
- **Nhóm B:** Khớp **19 sheet** theo đúng thứ tự, **19.112 ô** theo tọa độ, giá trị và kiểu dữ liệu, **18 AutoFilter** và **276 hyperlink**. `11_Raw_Trials` giữ đúng **215 dòng**, khớp JSONL theo thứ tự run ID, trạng thái, `II`, thời gian ở độ chính xác lưu, RAM đỉnh, trạng thái kiểm chứng và cờ đủ điều kiện so sánh.
- **Phạm vi trực quan:** Đã kiểm tra cấu trúc workbook, PDF xuất và PNG QA, gồm đối chiếu chi tiết trang 11–12. Điểm áp dụng cho các tệp dựng lại trong working tree. Phiên kiểm tra ở chế độ chỉ đọc, không có xác minh hiển thị trong Excel gốc hoặc rà từng trang in của Nhóm B.
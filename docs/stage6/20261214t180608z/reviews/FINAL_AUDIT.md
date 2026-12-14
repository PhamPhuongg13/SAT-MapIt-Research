# Kiểm tra độc lập đợt lưu Stage 6

Reviewer đối chiếu với tiêu đề handoff và xác nhận 115 ID duy nhất, 40 S và 75 A. Cả 115 đường dẫn hồ sơ mở được. S gồm 30 NOT_STARTED, 7 PARTIAL và 3 ALREADY_IMPLEMENTED. A gồm 75 NOT_STARTED.

Cả 15 dòng fixed-II khớp manifest và stdout. A0 có 6 witness SAT hợp lệ, 2 kết quả solver UNSAT và 1 timeout. A1 có 6 trạng thái PROVEN_FEASIBLE từ mapper. Reviewer tính lại toàn bộ 18 trung vị và IQR RecMII từ 162 phép đo chia 81 cặp.

Workbook mở lại với openpyxl 3.1.5 và có 21 tab. Registry, liên kết hồ sơ, 12 dòng Original lịch sử, 8 dòng Lite lịch sử, 15 lượt fixed-II và 162 phép đo RecMII khớp nguồn. Kiểm tra ZIP DOCX/XLSX thành công. Biểu đồ Excel và phép đo runtime mới chưa thuộc phạm vi review độc lập.

Reviewer yêu cầu đọc lại trạng thái VM khi chốt, ghi giới hạn 25 giây của ca gsm1 và niêm phong toàn bộ artifact bằng chỉ mục và hash. Bản chốt bổ sung các mục đó. Manifest chẩn đoán chưa mang đầy đủ trường lineage của production. Không chấm điểm nghiệm thu toàn bộ.

Reviewer kiểm trực quan cả bốn trang PDF và chạy lại oracle A0 trên 12 placement SAT đã lưu. Cả 12 placement đạt kiểm tra A0. Các stdout của probe domain chưa lưu chứng chỉ cấp phát, nên sáu trạng thái A1 là kết quả của mapper V1. Reviewer chưa kiểm độc lập allocation A1.

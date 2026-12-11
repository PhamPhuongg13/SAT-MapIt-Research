# Kế hoạch audit Stage 4

1. Khóa checkpoint, đối chiếu workspace, chạy hồi quy Stage 1–3 với official source đã pin.
2. Đọc paper §3.3, §4.1–4.3 và so sánh với pinned source. Kiểm nghiệm ResII, RecII, KMS, vòng tìm mapping và các nhánh RA.
3. Hợp thành Stage 2 complete CNF và Stage 3 exact RA bằng projected blocking. Trả ba loại kết quả có thể hành động tại một II là có witness, cạn miền, hoặc unresolved.
4. Kiểm thử input, counterexample, ordered SAT assumptions, oracle độc lập, random seed cố định, và từng mutation có timeout subprocess.
5. Soát sáu định lý, báo cáo nghiên cứu, code walkthrough và hình xuất offline. Lưu log, môi trường, code revision và reproduction commands.
6. Tích hợp docs index, commit trên branch riêng và chuyển cho người phản biện. Chỉ người phản biện mới quyết định nghiệm thu.

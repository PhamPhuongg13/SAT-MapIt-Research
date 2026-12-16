# Báo cáo nghiên cứu B2 đã sửa

## Kết quả

Đánh giá matched trên 7 kernel tác giả (4×4 torus, A1, 4 thanh ghi, một lần chạy) cho thấy B2 chưa tạo speedup thực. Cả 7 kernel có **0 literal bị loại** ở miền II nghiệm; miền SAT sau lọc giữ nguyên 100% placement literals. B2 vẫn chạy matching trên các miền đó rồi gọi O6. So với O6 trực tiếp, tổng thời gian B2/O6 là:

| Kernel | O6 (s) | B2+O6 (s) | Literals bị loại | Thời gian propagation tại II nghiệm (s) |
|---|---:|---:|---:|---:|
| BitCount | 0.0044 | 0.0071 | 0/208 | 0.0049 |
| GSM | 0.0526 | 0.4582 | 0/2,032 | 0.2003 |
| ReverseBits | 0.0102 | 0.0325 | 0/576 | 0.0188 |
| SHA1 | 0.0149 | 0.0445 | 0/992 | 0.0299 |
| SHA2 | 0.3207 | 2.8079 | 0/10,608 | 2.3428 |
| StringSearch | 0.0236 | 0.1019 | 0/1,408 | 0.0820 |
| sqrt | 0.0118 | 0.0315 | 0/592 | 0.0237 |

Các II thấp hơn II nghiệm bị bỏ qua do miền thời gian bất khả thi trước matching; đó không phải pruning do B2. Trên các miền II nghiệm, số placement giảm 0/16,416, nên không có tiết kiệm không gian tìm kiếm để bù chi phí. Thời gian propagation riêng đã gần bằng hoặc vượt phần lớn thời gian O6; SHA2 và GSM cho thấy chi phí rõ nhất. Kết luận: B2 đúng sau sửa sentinel nhưng vẫn âm trên nonstar ở cohort này. Sửa lỗi khôi phục tính đúng, không làm thành tối ưu hiệu năng.

## Stress graph

Canonical `high_fanout-24` (F>D×II, 24 nodes) là ngoại lệ đáng kể: B2+O6 chứng minh II=6 trong 1.369 s, loại 200 placement literals tích lũy ở các II infeasible. O6 trực tiếp chưa hoàn tất sau hơn 30 s và bị ngắt, nên có bằng chứng mạnh về pruning hữu ích ở graph này, nhưng chưa có phép đo matched hoàn tất để tính speedup chính xác. Một pass tại II=2 loại 36/1,692 literal; miền rỗng.

Một-pass diagnostic tại II=2 cho thấy near-star reference loại 16/992 và cho miền rỗng; F>D×II synthetic loại 16/784 và cho miền rỗng; multi-hub giữ 576/576; shared-consumer giữ 384/384. Đây là phép đo fixed-II propagation, không phải số liệu end-to-end hay kết luận optimum. Chi tiết ở JSON.

Lượt matched canonical lớn dừng ở O6 của `high_fanout-24` sau hơn 30 s. Vì vậy không suy rộng benchmark B2+O6 sang các canonical khác, near-star, multi-hub hay shared-consumer. Các kết quả một-pass ở trên chỉ nói B2 có khả năng prune ở các miền cụ thể.

## Phương pháp

Mỗi kernel được giải bằng O6 và B2+O6 trên cùng đầu vào, 4×4 torus, `register_count=4`; giờ đơn lẻ nên xem như mô tả chứ không phải benchmark thống kê. Literal count lấy từ `b2_removed_literals`; matching time đo riêng bằng `b2_propagate_domains` trên miền placement tại II nghiệm. Chi tiết thô ở [results_wp04_06.json](results_wp04_06.json).

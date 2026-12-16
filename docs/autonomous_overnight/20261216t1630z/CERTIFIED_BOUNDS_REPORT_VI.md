# Báo cáo C2 certified bounds

## Độ đúng và phần pruning thêm

Kiểm tra bất biến dựa trên 160 đồ thị adversarial hiện có (A0 và A1, tổng 320 cặp), cùng 24 đồ thị bounded-oracle trong test mới. Mỗi lower bound C2 không vượt optimum đã giải được; oracle unresolved được tính là lỗi ở các mẫu kiểm tra này. Test regression còn xác nhận negative-cycle temporal certificate và xử lý PE cô lập.

C2 gồm giới hạn PE slots, difference constraints thời gian, và matching capacity theo first-overwrite. Nó cố ý không suy luận register-pressure từ lifetime constraints; register allocation vẫn thuộc O6. Trên 7 author kernels, C2 mất 0.0001–0.0020 s. Lower bound bằng II nghiệm ở 6/7 kernel; GSM có bound 3 trong khi nghiệm là 4. **Không có skip thêm ngoài RecMII/ResMII cộng preprocessor difference-constraint của O6**: các II bị bỏ qua trùng với O6 temporal preprocessing, và SHA1 bị loại tại II=2 bởi chính difference constraints mà O6 dùng.

Có một stress nhỏ cô lập được lợi ích incremental: với 5 nút và 4 PE, RecMII/ResMII bắt đầu tại II=2; local first-overwrite capacity certificate của C2 loại II=2, bounded oracle cho optimum II=3. O6 trực tiếp và C2+O6 đều tìm II=3. Trong lần chạy này tổng thời gian lần lượt 1.24 ms và 1.13 ms; chênh lệch nhỏ, không đủ xem là speedup bền vững.

## Diễn giải

C2 có thể bỏ qua một II mà O6 nếu không có chứng chỉ này phải đưa vào encoding chính xác. Lợi ích bổ sung xuất hiện ở local capacity case, nhưng trên author kernels không có pruning thêm ngoài tiền xử lý O6. Do đó C2 có bằng chứng soundness tốt trong các oracle hữu hạn đã chạy, song lợi ích hiệu năng đo được hiện còn hẹp. Không dùng kết quả này để khẳng định register-pressure pruning: C2 không làm việc đó.

## Phạm vi

Tính C2 bound (không gọi O6) trên 7 canonical inputs: high_fanout-24 tăng từ RecMII/ResMII 1 lên 5; high_fanout tăng 1→3; long_preservation-24 tăng 1→2. Các chứng chỉ local first-overwrite capacity loại lần lượt 4, 2, 1 II trước khi O6 chạy. Bốn input còn lại không tăng bound trên điểm bắt đầu RecMII/ResMII. Đây là số II được chứng nhận, chưa phải runtime reduction đo matched; O6 chưa hoàn tất trên high_fanout-24 trong lượt này.

Chi tiết và phạm vi oracle nằm trong [results_wp04_06.json](results_wp04_06.json).

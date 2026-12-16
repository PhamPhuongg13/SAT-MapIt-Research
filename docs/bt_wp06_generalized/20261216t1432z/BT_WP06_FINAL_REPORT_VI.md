# Báo cáo cuối — BT-WP06/WP05-07

Ngày 2026-12-16 · SHA nền `cb5eba4ad4296e10733f5f4db91796dc2010b627` · nhánh `bt6/wp05-07`

## 1. Tóm tắt quyết định

Đã tích hợp bảy chế độ WP06, giữ O6 và O6+B làm đối chứng, chạy cohort cục bộ hữu hạn và xác thực độc lập mọi witness hoàn tất. Kết quả hiện có không chứng minh phương pháp nào thắng tổng quát. Giữ tối đa ba ứng viên: O6 làm chuẩn chung; O6+B cho trường hợp sao fanout; O6+A2 làm ứng viên nghiên cứu bounded, chưa phải lựa chọn mặc định.

## 2. Mục tiêu và phạm vi

WP06 kiểm tra khả năng ghép A2 (conflict decomposition), B (fanout bound/direct star construction), B2 (domain propagation), C2 (certified lower bound), các topology tổng quát và áp lực thanh ghi. Không sửa thư mục lịch sử, không dùng frozen holdout để tuning và không khởi chạy cloud VM.

## 3. Đường cơ sở và artifact Wave 1

Wave 1 đã được đọc từ `REMEDIATION_AMENDMENT_VI.md`, `DIRECTION_A2_CONFLICT_DECOMPOSITION_VI.md`, `DIRECTION_B2_DOMAIN_PROPAGATION_VI.md`, `DIRECTION_C2_CERTIFIED_BOUNDS_VI.md`, `results_a2.json`, `results_b2.json`, `results_c2.json`. SHA trong A2/C2 là `c99427910eee14599a2017d4b3b3fd64274856b9`, không phải SHA của WP06. `results_b2.json` ghi 75 lượt, 65 khả thi, 10 `SEARCH_LIMIT_REACHED`, 0 literal loại; `results_c2.json` ghi 14 input và 0 II loại thêm. Chúng được trích dẫn như bằng chứng Wave 1, không gán thành phép đo mới.

## 4. Thay đổi kỹ thuật

`src/cgra_bt6_unified.py` điều phối bảy mode. Runner đăng ký mode tên rõ ràng và 16 ô factorial. Script benchmark tạo cohort kernel tác giả, stress graph và ba topology. O6 và O6+B vẫn theo entrypoint cũ. `o6_bound_only` là đối chứng B2 không truyền miền; các mode khác không sửa ngữ nghĩa O6.

## 5. Phương pháp đo

Mỗi trial chạy subprocess riêng, A1 với 4 thanh ghi, `max_ii=12`, giới hạn solver 5 giây và RA 2 giây. Có 18 input: 7 kernel tác giả, 8 stress graph và 3 topology; 6 input nhận thêm đủ 16 factorial combinations. Artifact lưu SHA đầu vào/witness, raw command/config, topology hash, trạng thái và validator. Solver seed được ghi bởi runner nhưng không được solver backend áp dụng.

## 6. Kết quả

`results_wp06_generalized.json` có 258 trial. 210 nghiệm được xác thực độc lập; 48 trial timeout; 0 witness không hợp lệ và không có ứng viên witness chưa xác thực. II được chứng nhận trong các lượt thành công: `bit_count1=3`, `gsm1=4`, `ReverseBits1=3`, `sha_transform1=3`, `sha11=8`, `stringsearch1=2`, `sqrt=5`; sao thuần 12 node=3, sao thuần 24 node=6, nhiều hub=2, consumer dùng chung=1, high-fanout SCC=3, loop-carried=6, register-pressure=4, mesh=3, king=2, torus=3. Near-star 24 node timeout trong cả 9 mode comparison; SHA2 có 12 nghiệm II=8 và 13 timeout.

## 7. Tính đúng và kiểm thử

`/Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python -m pytest -q tests/minimum_ii/test_bt6_*.py` trả `118 passed`. Kiểm thử mới so sánh A2/B2/C2/B2+C2 với bounded oracle trên 16 graph có seed cố định; các oracle khả thi phải khớp II và mọi lower bound C2 phải không vượt optimum. Các witness A1 của bảy mode mới được kiểm tra bằng `strict_ra_validator` và `stage6_validator`. Kết quả benchmark cũng có 210/210 witness do Stage6/strict RA chấp nhận.

## 8. Ablation và diễn giải

Factorial gồm 96 lượt trên `BitCount`, `SHA2`, sao 24 node, SCC fanout, register-pressure và mesh. 74 lượt được chứng minh khả thi, 22 timeout. Các cấu hình đã giải giữ nguyên II trong từng input. B có kết quả rõ nhất ở sao thuần 24 node: các ô có B được chứng minh ở II=6, trong khi ô không B timeout trong ngân sách này. Đây là hiệu ứng workload-specific, một lần chạy mỗi cấu hình. B2/C2 chưa có bằng chứng cải thiện tổng quát: Wave 1 ghi 0 literal B2 bị loại và 0 II C2 loại thêm.

## 9. Tính mới và giới hạn

SAT-MapIt, LBBD, domain propagation, matching và cận tài nguyên đều có tiền lệ; luận án Tirelli 2026 và MonoMap đã xem xét phân tách thời gian/không gian. Ma trận novelty không claim các nguyên lý tổng quát này là mới. Ứng viên mới nhất là điều kiện hỗ trợ B2 theo first-overwrite, nhưng cần khảo sát prior art chuyên sâu hơn. Cohort dùng một lượt, kiến trúc A1 4×4, `max_ii` hữu hạn và có 48 timeout; không suy rộng sang mọi đồ thị/topology hoặc hiệu năng Linux.

## 10. Việc tiếp theo và gói bàn giao

Chạy benchmark Linux chỉ sau khi chủ sở hữu phê duyệt kế hoạch chi phí/lease tại `LINUX_VM_BENCHMARK_PLAN_EXECUTABLE_VI.md`. Artifact checksum nằm ở `SHA256SUMS`; trạng thái và cách tái lập ở `CHECKPOINT_BT_WP06.md`. Tối đa ba finalists ở giai đoạn này: (1) O6, baseline chung; (2) O6+B, chỉ cho pure-star; (3) O6+A2, giữ làm candidate để đo thêm. Không có claim Pareto winner hay claim mới toàn ngành.

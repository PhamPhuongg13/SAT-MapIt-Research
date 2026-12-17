# Đánh giá khoa học độc lập cuối — 20261217t0736z

**Phạm vi:** HEAD c72641369 trên mr/final-review, trùng HEAD agy/overnight-opt-20261215 sau WP24+25. Đã đọc năm tệp nguồn được yêu cầu, các proof/report, toàn bộ sáu JSON gốc và chạy bộ test chỉ định.

## Kiểm tra lại số liệu gốc

- **WP16 profiling:** bảy tổng thời gian, phần trăm lower-II và điểm dừng khớp JSON sau khi làm tròn. Ví dụ near_star-24: 4.2201 s, 0.20%, SB-Twin 0.1803 s; long_preservation-24: 81.50%; scale_24: 55.76%.
- **WP17–19:** II, trạng thái, thời gian và số witness được validator chấp nhận trong các bảng khớp trial JSON (chênh lệch chỉ do làm tròn). Sáu input native của cohort WP17 không có trong checkout; ở WP19 chỉ có sha11, năm input tác giả còn lại thiếu. Không có kết quả thay thế bị dựng lên.
- **WP22–23 ablation:** JSON có 165 lượt (39 mỗi biến thể chính, 9 cho dir_i). Tính lại từ bảng tổng hợp: o6_sb_twin 39/39, PAR-2 trung bình 1.2845 s; dir_g 39/39, 1.3977 s; O6 33/39, 4.2821 s; o6_b 36/39, 2.7748 s. H1 là probe CNF/SAT riêng, không phải thời gian đầu-cuối: near_star-24, II=5, O6 1000.030 s/11,469,110 conflicts so với ladder 0.00104 s/4 conflicts; tại long_preservation-24, ladder chậm hơn baseline SAT (0.04111 s so với 0.00720 s). Báo cáo giữ giới hạn này.
- **WP20 generalization:** tính lại được 7/16 witness đã xác thực cho o6_sb_twin, 6/16 cho mỗi biến thể còn lại; không thấy witness sai. Sáu ca topology 2x2/3x3 không có kết quả dùng được. Tuy nhiên JSON gắn OUTER_TIMEOUT cho các lượt này dù outer_wall_s chỉ khoảng 0.18–0.26 s, exit_code=2, thấp xa giới hạn 8 s. Đây là lỗi/setup/runner exit, không phải timeout tìm kiếm; không nên đưa chúng vào thống kê timeout. Báo cáo đã loại chúng khỏi kết luận khả năng giải.

## Phát hiện theo mức độ

- **Critical:** Không phát hiện.
- **High:** Không tìm thấy counterexample cho SB-Twin, SB-Stab, ladder, dispatch G hay cận chu trình I trong phạm vi đã kiểm tra. Các phép giảm đối xứng có điều kiện được nêu rõ: domain phải trùng; SB-Stab chỉ dùng automorphism của connectivity có neo và domain PE đồng nhất. Phép thử ứng viên same-PE cho star bị validator độc lập bác do vi phạm preservation; O6 cũng trả II=3.
- **Medium — Chứng minh cận fanout của G chưa khép kín:** Định lý 3 trong MATHEMATICAL_PROOFS_VI.md gọi fanout bound là “certified” nhưng không tự chứng minh công thức của solve_fanout_aware_min_ii. Vì Direction G bắt đầu tìm từ cận này, bản thảo cần suy ra rõ giới hạn số consumer từ occupancy, kết nối và first-overwrite/preservation, gồm trường hợp consumer cùng PE. Đây là thiếu sót tài liệu chứng minh; kiểm tra hiện tại không tìm thấy sai witness hoặc sai II.
- **Medium — Nhãn trạng thái generalization:** Các lượt WP20 sớm thoát được lưu thành OUTER_TIMEOUT dù thời lượng ngắn và exit code 2. Ghi rõ chúng là lỗi chạy/setup trong dữ liệu tái lập; không diễn giải thành timeout solver hay bằng chứng bất khả thi.
- **Low — Test fixture lệch hợp đồng validator:** Lệnh yêu cầu cho 49 test: **48 passed, 1 failed**. Lỗi test_worker_separates_verified_feasible_ii_from_minimum_claim mock phản hồi VALID_PRE_RA_WITNESS nhưng thiếu trường ii; runner từ chối gán verified_feasible_ii khi validator không trả II để đối chiếu. Hành vi runner phù hợp với hợp đồng hiện tại; fixture cần bổ sung II để kiểm thử đúng đường thành công.

## Công bằng, witness và trạng thái

So sánh ablation dùng cùng model A1, R=4, cùng input, giới hạn II và timeout; thứ tự lượt ghép cặp được xáo trộn theo seed ghi trong báo cáo. H1 tách rõ phép đo SAT khỏi thời gian tổng. Witness thành công trong raw JSON được xác thực độc lập; không có II khả thi nào bị nâng thành tối ưu được chứng nhận độc lập ngoài trường hợp II=1. SEARCH_LIMIT_REACHED/UNKNOWN được giữ là chưa phân giải. Kết quả WP20 cho thấy coverage sơ bộ, không phải tổng quát hóa rộng.

## Tính mới và kết quả âm

Ma trận mới lạ giới hạn tuyên bố đúng mức: đóng góp tiềm năng là ứng dụng/đặc tả SB-Twin cho mapper CGRA exact và RA A1; generic SAT symmetry breaking, modulo scheduling, graph automorphism và decomposition không được nhận là mới. Không có so sánh trực tiếp với SAT-MapIt, MonoMap, MapZero hay HiMap. Kết quả âm về pairwise, quotient H2–H4, B2 vô điều kiện, đồ thị dày không có twins, và giới hạn benchmark được báo cáo tương đối trung thực; bằng chứng H1 về tốc độ chỉ là probe chọn lọc, một môi trường và một số ít workload.

## Kết luận

**APPROVED_FOR_NEXT_RESEARCH_STAGE** — tiếp tục nghiên cứu SB-Twin có cơ sở và các giới hạn chính đã được ghi nhận. Trước khi đưa ra tuyên bố cận Direction G trong bản thảo, hãy bổ sung chứng minh bound; sửa nhãn sáu lượt WP20 lỗi chạy và fixture test nêu trên. Đây **không** phải xác nhận sẵn sàng xuất bản: paper-readiness report cũng yêu cầu tái lập Linux, benchmark công khai/held-out, ablation SB-Stab sâu hơn và gói tái lập đầy đủ.

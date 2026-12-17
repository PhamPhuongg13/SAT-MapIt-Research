# Rà soát khoa học độc lập WP31–WP37

## Verdict: `APPROVED_FOR_NEXT_RESEARCH_STAGE`

**Commit được ghim:** `b96da07de8638d319f1a2ad4070af012debcb656` (`mr/wp37-review`). Đây là đánh giá mã nguồn, chứng minh, kiểm thử và artifacts trên đúng commit này; WP36 ghi rõ commit chạy benchmark là `c37996b2acbe12597950bb865110f2b0f48ba85e`.

**Kiểm thử hồi quy theo lệnh được yêu cầu:** `84 passed in 16.72s`.

Kết quả xác nhận tính đúng kỹ thuật và khả năng tái lập đủ để đi tiếp sang giai đoạn nghiên cứu. Phê duyệt này không xác nhận tuyên bố “đầu tiên” hay tính mới trên toàn bộ tài liệu; phần đó còn phải được định vị qua rà soát tài liệu có hệ thống trước khi công bố kết quả như đóng góp mới.

## Phân loại theo 10 phạm vi

1. **Hồi quy WP26–WP30 — `VERIFIED`.** Chạy nguyên lệnh pytest yêu cầu: **84 passed, 0 failed**. Bộ test bao gồm `test_mr_*`, `test_night_*` và `test_exp_wp02_a1_runner.py`; các regression bảo vệ remediation WP26–WP30 vẫn đạt.

2. **WP31: R không âm và trạng thái timeout — `VERIFIED`.** `src/cgra_a1_official_runner.py` chặn A1 khi `register_count` thiếu hoặc nhỏ hơn 0; `docs/overnight/supervisor/stage6_inputs.py` đòi `registers` là số nguyên không âm cho A1. `classify_trial_status` ưu tiên `timeout_reason` rồi `search_status` trước mã thoát wrapper. `WP29_AMENDMENT_WP31.json` phân loại lại 28 lỗi R không hỗ trợ thành `UNSUPPORTED_REGISTER_ERROR`; 8 timeout và 8 giới hạn tìm kiếm vẫn tách biệt. WP32 sau sửa có 0 runner error trong 120 trial.

3. **WP33 H3 quotient — `VERIFIED`.** C1 áp dụng đúng lực lượng |G|; C2 ngăn hai thao tác cùng chiếm `(PE, t mod II)`. Nhóm chỉ được quotient khi các thành viên có cùng miền tọa độ; nếu không, chúng trở lại biến riêng. `canonical_reconstruct_group` ghép tọa độ phân biệt theo thứ tự cố định. C3 được kiểm tra sau lift bằng `validate_mapping`; nghiệm occupancy lỗi bị chặn và thử lại. RA `M_abstract` chạy trên mapping đã lift; chỉ bất khả thi đã chứng minh bị chặn, còn timeout/unknown không biến thành UNSAT. Kiểm thử WP33 bao gồm lift làm sai C3, recurrence, R=0 và đối chứng không twin.

   **Chi phí cần báo trung thực:** bảng CNF H3 chỉ đo công thức C1/C2 ban đầu và một lần SAT. Các lazy cut C3/RA phát sinh sau đó không được tính trong số clause/literal hoặc thời gian benchmark bảng. Báo cáo nói rõ giới hạn này; hiện chưa có đo overhead lazy đầy đủ trên workload lớn.

4. **WP35 automorphism SB — `VERIFIED`.** Mỗi ánh xạ phát hiện được phải là song ánh, giữ màu nút và đa tập cạnh có hướng `(u,v,d)`; tinh chỉnh màu chỉ dùng để loại ứng viên. Lex leader chỉ thêm khi miền tọa độ của các node tương ứng khớp; các node chỉ có PE 0 được giữ cố định để tương thích anchor. Phép đổi nhãn bảo toàn đồ thị lifetime/interference của RA. Discovery có ngưỡng 24 node, 20.000 lượt và 0,15 giây; hết ngân sách hoặc không có generator thì mở về O6 + twin. Kiểm thử đối chiếu oracle đạt. Kết quả âm phải giữ nguyên: trên WP36, `o6_aut_sb` chỉ giải **35/50**, timeout 15/50, chậm nhẹ hơn O6 theo PAR-2 (9,79873s so với 9,77076s); ba workload 24 node là điểm yếu được nêu trong báo cáo.

5. **WP34 G-Lite v2 — `VERIFIED`.** Cận fanout loại II chỉ khi số consumer phân biệt vượt sức chứa tối đa được nới lỏng `(bậc PE + 1) × II − 1`, nên đây là cận trên sức chứa và phép loại là an toàn. Pure-star path kiểm tra đúng cấu trúc zero-distance trước khi dựng nghiệm. Bottleneck filter bỏ matching cho fanout nhỏ; matching cache dùng toàn bộ các tập slot consumer nên chỉ tái sử dụng view giống hệt. Khi hết ngân sách matching, code chạy matching chính xác cũ, không dùng kết quả dở dang để loại II. Tests kiểm tra oracle, topology bất đối xứng, cache và fallback. Kết quả WP36 cho thấy v2 50/50, nhưng tốc độ nhìn chung gần baseline: PAR-2 1,00369s so với 1,07697s của v1.

6. **Báo cáo kết quả âm WP32–WP36 — `VERIFIED`.** Bảng gốc WP36 giữ đủ 5 biến thể và 250 trial: `o6_aut_sb` **35/50**, `o6` **35/50**, còn `o6_sb_twin`, `dir_g_lite` và `dir_g_lite_v2` đều 50/50. WP32 giữ đủ 120 trial, trong đó 100 feasible, 12 wall timeout và 8 search limit. Báo cáo H3 không gộp số clause C1/C2 thành chi phí đầy đủ vì lazy C3/RA còn phát sinh; giới hạn và overhead chưa đo được được nêu rõ.

7. **Replay và provenance WP32/WP36 — `VERIFIED`.** Đối chiếu toàn bộ 120 trial WP32 với input JSON, `trial_record.json` và witness trên đĩa: input/witness SHA khớp, không có lỗi hash. Với cả 250 trial WP36, input SHA khớp 10 input đã lưu; witness SHA và các trường hash trong result JSON khớp trial records khi witness tồn tại. Có 220 witness feasible và cả 220 đều được validator độc lập chấp nhận; 30 timeout không có witness. Hash input/topology cũng khớp cho mọi trial. Tái tính summary cho từng variant cho đúng số solved và PAR-2 đã báo.

8. **Độ trung thực topology — `VERIFIED`.** `canonical_topology_hash` chuẩn hóa `rows`, `cols` và toàn bộ danh sách kết nối có hướng; danh sách được sắp xếp nhưng không biến cạnh một chiều thành hai chiều. Tái tính từ input và architecture artifacts cho các trường hợp WP32 directed asymmetric 2×2, mesh 3×3, king 3×3, torus 4×4, relabeled star và các input WP36 cho **0 hash mismatch**. `stage6_input/architecture.json` phản ánh các connections đã nạp. Input SHA đi kèm bảo vệ cả nội dung input ngoài topology hash.

9. **Ngữ nghĩa minimum-II — `VERIFIED`.** `verified_feasible_ii` chỉ được điền khi witness qua validator độc lập. `independently_certified_minimum_ii` giữ `null` trong tất cả 100 nghiệm WP32 và 220 nghiệm WP36; không thấy gán nhầm nghiệm khả thi thành chứng minh tối ưu. Runner chỉ tự chứng nhận trường hợp II=1 khi có cận miền dương độc lập, phù hợp với logic trong `_minimum_ii_claims`.

10. **Tính mới và công bằng benchmark — `PROVISIONAL` về công bằng; `UNRESOLVED` về tính mới.** WP36 dùng cùng 10 workload, 5 biến thể, 5 lần lặp, 15 giây/trial, PAR-2 penalty 30 giây và CPU pinning cho 250 lượt; 0/250 lượt có `solver_seed_applied=true`. Vì seed không được SAT solver áp dụng, 5 lần lặp là phép đo lặp có cùng solver deterministic, không phải 5 seed độc lập của solver. Điều này được khai báo trong dữ liệu; nên gọi là lặp đo lường, không dùng để tuyên bố ổn định theo seed. WP34 là benchmark A0, và ghi rõ không gồm validator độc lập; không nên gộp kết quả đó với validation A1.

   Đối chiếu tài liệu sơ bộ xác nhận SAT-MapIt và các công trình trước đã dùng SAT cho modulo scheduling CGRA; lex-leader/automorphism symmetry breaking cũng là kỹ thuật SAT đã có. Xem [SAT-based Exact Modulo Scheduling Mapping for Resource-Constrained CGRAs](https://arxiv.org/abs/2402.12834), [SAT-MapIt](https://arxiv.org/abs/2512.02875), [Satsuma: Structure-Based Symmetry Breaking in SAT](https://drops.dagstuhl.de/storage/00lipics/lipics-vol305-sat2024/LIPIcs.SAT.2024/LIPIcs.SAT.2024.pdf#page=34) và [The Complexity of Symmetry Breaking Beyond Lex-Leader](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.CP.2024.3). Các nguồn này không chứng minh H3/G-Lite/aut-SB cụ thể đã được công bố trước, nhưng chiến dịch cũng chưa cung cấp khảo sát đủ rộng để xác nhận tính mới. Giới hạn tuyên bố ở “thiết kế và đánh giá triển khai này”; chưa đưa ra tuyên bố ưu tiên/đầu tiên.

## Kết luận

Mười phạm vi đã được rà soát trên commit ghim. Không phát hiện lỗi soundness cụ thể trong H3, aut-SB hay cận G-Lite; regressions và provenance đạt. Có thể chuyển sang giai đoạn nghiên cứu kế tiếp với kết quả hiệu năng và kết quả âm được giữ nguyên. Tính mới vẫn là `UNRESOLVED`, vì vậy cần hoàn tất khảo sát liên quan và định nghĩa rõ đóng góp so với SAT-MapIt cùng kỹ thuật symmetry breaking hiện có trước khi đưa ra tuyên bố mới lạ trong công bố.

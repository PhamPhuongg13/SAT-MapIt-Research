# Báo cáo nghiên cứu buổi sáng — Work Package CLOSURE

**Campaign:** `20261215t165621z` · **nhánh tích hợp:** `agy/overnight-opt-20261215` · **baseline thực nghiệm closure:** `4b5c97774bc0a794ab2da6b1d12e24c8e00ca6d3`

## 1. Tóm tắt điều hành

Kết quả có bằng chứng mạnh nhất là O6: công thức gọn hơn O0 trong ba workload WP02–03, giữ projection placement theo kiểm tra Tier-0, và thắng O0 về runtime trên các cohort được đối chiếu. O6-Prog và portfolio exact-temporal→O6-Prog cải thiện một số workload nhưng không thống trị tất cả. Các biến thể B/C/E/F/G/H không đánh bại O6 trong các hàng racing tương ứng. WP24 chưa chứng minh khả năng scale tới 64 nút: không có witness validator-approved. Có một witness Linux cô lập không hợp lệ cho hàng portfolio A1/R4; báo cáo giữ lỗi đó như negative result.

## 2. Điểm xuất phát đã xác minh

Báo cáo closure được tích hợp trên nhánh `agy/overnight-opt-20261215` từ baseline thực nghiệm `4b5c97774bc0a794ab2da6b1d12e24c8e00ca6d3`. Trước đó `CAMPAIGN_STATE.json` ở `WP01` ghi nhận nhánh `ovn/wp01`, parent checkpoint `90045c9b5270158c9afa891e82bba0974b3e9d61`, trạng thái `MARATHON_IN_PROGRESS`, budget 8 giờ và deadline `2026-12-15T23:00:00Z`; tại bản closure này `CAMPAIGN_STATE.json` cập nhật sang `agy/overnight-opt-20261215`, `MARATHON_CLOSURE_READY` và VM `TERMINATED`. Các dossier WP02–WP24 ghi những SHA/nhánh benchmark trước đó; số liệu giữ nguyên provenance thay vì được gán nhầm thành phép đo tại SHA closure.

## 3. Phương pháp và ranh giới suy luận

Kết hợp hồ sơ công thức, CSV/JSON benchmark, kiểm chứng projection, independent placement/RA validator, kiểm tra RUP độc lập và artifact fuzzing. Runtime là số đo một lần chạy theo từng dossier; một số cohort khác nhau về máy, solver, model RA và timeout. Vì vậy không gộp chúng thành thống kê chung. `WALL_TIMEOUT`, `SEARCH_LIMIT_REACHED`, `INPUT_REJECTED`, `WORKER_ERROR` và `UNSAT` là các trạng thái khác nhau, không xem là tương đương.

## 4. Trạng thái các ứng viên O0–O35

Registry ghi O0 là frozen reference; O6 là verified improvement. O1, O2, O3 và O16 có verdict negative; O4 và O5 bị O6 dominate; O14/O15 bị ghi `DOMINATED_BY_O6_BEATS_O0`. O7/O10/O11 là promising; O8/O9 là optional mode; O17 là verified improvement; O24 promising; O27 optional mode; O28 là verified oracle; O29 là verified challenge set. O12/O13 và O18–O23, O25–O26, O30–O35 được deferred by budget. Trạng thái/vị trí implementation O19–O26 trong registry không đồng nghĩa hoàn tất: riêng O19, O23, O26 không có implementation path ở registry. O6-Prog, WP08–11 temporal decomposition và WP15–16 portfolio được mô tả trong dossier riêng, không được đồng nhất với việc registry đánh dấu O19 hoàn tất.

## 5. Định dạng bài toán

Các kết quả trung tâm là ánh xạ modulo của DFG lên CGRA với II tối thiểu, topology, timing, bảo toàn giá trị và tùy chọn ràng buộc register allocation. A0 xác nhận placement trước RA; A1 xác nhận thêm `M_abstract` RA theo cấu hình ghi trong từng thí nghiệm. Claims về A1 không bao trùm mọi RF semantics.

## 6. O6: công thức cốt lõi

O6 dùng kênh PE gọn và ngưỡng thời gian có thứ tự cho topology, timing, preservation. Khi một source value phải được giữ đến consumer, các ngưỡng biểu diễn mốc thời gian và ràng buộc overwrite cần thiết; cách này tránh một phần khai triển cặp placement/time trong encoding eager. O6-B gom guard tương đương theo slot; O6-C tách occupancy predicate khỏi sequential AMO; O6-E/F/G/H chọn giữa các dạng preservation chính xác theo cấu trúc. O6-Prog bắt đầu bằng nền O4/O5 rồi promote dần sang preservation O6. Các biến thể được kiểm tra projection trên miền fixture đã công bố, không phải mọi đồ thị.

## 7. O6 so với O0: bằng chứng công thức và runtime

Trong WP02–03, O0→O6 giảm `sha11` từ 719,247 xuống 120,165 clauses và 2,346,896 xuống 347,342 literals; `long_pres_16` từ 72,988/238,559 xuống 21,308/56,721; `scale_24` từ 4,782,986/15,775,917 xuống 641,232/1,959,300. Tổng giây tương ứng lần lượt 0.605→0.285, 0.084→0.046 và 12.804→1.280. Đây là cohort A1/R4, 4×4 torus, Glucose3.

## 8. WP02–03: O6-B và O6-C

Projection tests Tier-0 ghi nhận parity với O0/O6 ở II 1–4 trên nhiều trường hợp cạnh/chu kỳ/miền rỗng. Nhưng cả B, C và BC đều chậm hơn O6 ở 15 benchmark rows; ví dụ `scale_24`: O6 1.280 giây, B 2.804, C 3.916, BC 2.199. Đúng công thức không đảm bảo hiệu năng tốt hơn.

## 9. WP04/WP22: O6-E/F/G/H và racing

Các chọn lựa E/F/G/H giữ exact preservation theo projection tests. Racing 55 dòng cho thấy O6 thắng các selective variants trên `scale_24` (O6 1.191 giây; E 5.072, F 4.245, H 4.073; G wall timeout 15 giây). Trên `long_pres_16`, O6 0.022843 giây, E/F/G/H khoảng 0.059–0.063 giây. H nhanh hơn E/F/H tại scale_24 trong lần chạy đó nhưng vẫn kém O6; dossier gọi lợi ích tốc độ của H là conjecture. `sha11` race thiếu input nên 11 hàng được đánh dấu `INPUT_UNAVAILABLE`; hard_unsat bị từ chối do self-loop khoảng cách 0 vi phạm input contract, không phải SAT UNSAT.

## 10. O6-Prog: refinement thích nghi

O6-Prog dùng base O4 hoặc O5, promotion theo edge/producer/producer-PE, và escalation theo conflict/refinement budget. Timeout, UNKNOWN hoặc hết budget không được chuyển thành UNSAT hay tăng II. Trong WP12, `sha11`: O6 0.249 giây, O6-Prog edge 0.142; `long_pres_16`: 0.024 so với 0.017; `scale_24`: O6 1.216, O6-Prog O4/conflict-budget 1.157 và O5/conflict-budget 1.398. Kết quả phụ thuộc workload và base.

## 11. O9 và hành vi CEGAR

O9 là progressive hybrid CEGAR tùy chọn. WP12 ghi O9 threshold 0.213 giây trên sha11, 0.017 trên `long_pres_16`, 9.632 trên `scale_24`; ở scale_24 O6 là 1.216 và O6-Prog O4 1.157. Dossier báo 1,311 vòng cho O9 trên scale_24 so với O6-Prog conflict-budget escalation. O9 có workload nhỏ cạnh tranh, nhưng không là mặc định phổ quát.

## 12. RA cuts, static-R0 và O24

`INTEGRATED_RA_RESULTS.csv` ghi 20 trường hợp, tất cả `PROVEN_FEASIBLE` ở II mong đợi. Trên `dual_fanout_r0`, O6+static-R0 giảm gọi allocator xuống 1 (971 static R0 clauses, 0 cuts) so với O6 RA-2 có 37 lần gọi và 36 cuts; thời gian tổng 0.004168 so với 0.003857 giây. Trên `cyclic_pressure_r2`, O6+O24 dùng 26,706 pressure clauses và 1 allocator call; O6 RA-2 dùng 8 calls, 7 cuts; thời gian 0.015864 so với 0.003582 giây. Trên `long_live_fanout_r2`, O24 dùng 89,472 pressure clauses, 5 calls, 4 cuts và 0.059651 giây; O6 RA-2 dùng 11 calls, 10 cuts, 0.008159 giây. Giảm số lần gọi RA không đồng nghĩa giảm runtime; các cut chỉ có cơ sở khi infeasibility được chứng minh.

## 13. WP08–11: phân rã thời gian chính xác

Temporal master đề xuất một vector thời gian cho các nút; spatial O6 kiểm tra đầy đủ placement tại vector đó. Chỉ khi spatial UNSAT mới thêm no-good phủ định đúng vector đã kiểm tra. Ràng buộc difference chỉ bỏ nếu chứng minh dư thừa bằng weighted shortest path. Kết quả benchmark: sha11 O6 0.260 giây và decomposition 0.023; `long_pres_16` 0.024 và 0.006; `scale_24` O6 1.221 nhưng decomposition wall timeout 60 giây. Không có giả định monotonicity qua II và state placement được dựng lại ở mỗi II.

## 14. WP15–16: portfolio temporal có ngân sách

Portfolio thử exact decomposition tới tối đa bốn temporal assignments mỗi II. Nếu chưa kết luận, khởi động lại từ `min_ii` đầu vào bằng O6-Prog đầy đủ; expiry trả UNKNOWN. Trên sha11, `long_pres_16`, `high_fanout`, `scale_24`, runtime portfolio lần lượt 0.023, 0.006, 0.044, 1.583 giây. O6 lần lượt 0.254, 0.023, 0.005, 1.241 giây. Portfolio thắng trên hai workload nhỏ, O6 thắng hai workload còn lại.

## 15. Chứng nhận UNSAT bằng RUP

`CERTIFICATE_LEDGER.csv` có hai truy vấn pigeonhole về resource slot: II=1 với 2 operation/1 slot, và II=2 với 3 operation/2 slot. Cả hai ghi `UNSAT`, `verified-rup`, independently verified true; dùng solver CaDiCaL153 và CaDiCaL195, và ghi SHA-256 formula tương ứng. Đây là chứng minh cho đúng các CNF nhỏ đó, không phải certificate cho mọi benchmark UNSAT.

## 16. Differential fuzzing: 405 lần chạy

Artifact ghi seed 1818662, 27 graph cases, 135 input cases và 405 solver runs trên O0/O6/O9; tất cả solver đồng thuận. Có 294 witness SAT được kiểm tra placement, time-translation và torus-automorphism; 234 A1 register witnesses được validate. Kiểm tra bao gồm sparse relabeling, parallel edges, self edges, zero-distance/recurrence, miền cấu hình A0/A1 và các metamorphic transforms. Một số input trả `SEARCH_LIMIT_REACHED`; con số 405 không có nghĩa tất cả đều tìm ra lời giải.

## 17. Tổng quát hóa kiến trúc

Năm fixture tổng hợp kiểm tra `mesh_non_torus`, `king_8_neighbor`, `irregular_directed`, `heterogeneous_pe`, `asymmetric_shared_rf`. O0/O6/O6-Prog có projection tương đương ở từng fixture; số model chiếu lần lượt là 15, 9, 3, 4, 15. Đây là fixture bounded `M_abstract`. RF capacity được validator riêng kiểm tra bằng peak-live-value abstraction; chưa được mã hóa trong SAT hay uniform-local-RF allocator, nên không có tuyên bố tối ưu II end-to-end cho RF dị thể/chia sẻ.

## 18. Quy mô 16–64 nút

WP24 chạy 20 trials fresh process với cap 15 giây, lưới 4×4/6×6/8×8. Dossier báo 0 witness validator-approved, 16 wall timeouts; các hàng còn lại kết thúc `SEARCH_LIMIT_REACHED`. Tất cả hàng thiếu minimum II đã chứng minh. RSS cao nhất trong bảng là O6-Prog 64 nút, 971.031 MiB; O0 48 nút, 791.984 MiB; O6 64 nút, 512.766 MiB; O9 64 nút, 392.766 MiB. Đây là các quan sát peak RSS, không phải cận yêu cầu bộ nhớ.

## 19. Xác nhận Linux CGRA cô lập

`raw/cgra_isolated_confirm.json` có 10 hàng sha11 A0/A1: 9 `PROVEN_FEASIBLE`, 1 `WORKER_ERROR`. O0/O6/O6-Prog/O9 đạt II=8 và validator tương ứng. O6 `A1/R4` tốn 0.644873 giây, peak RSS 49.285 MiB và `VALID_M_ABSTRACT_RA_WITNESS`; O0 là 1.762245 giây/73.535 MiB. Candidate `o19_o6prog` A0 có witness pre-RA hợp lệ, nhưng A1 worker lỗi vì independent Stage 6 validator phát hiện lifetime/interference evidence không khớp. Artifact không có lifecycle event VM; trạng thái `TERMINATED` chỉ được campaign record và shutdown report ghi nhận, không có timestamp hay xác nhận cloud độc lập.

## 20. Pareto, negative results và đóng góp khoa học

Pareto theo runtime/RAM/witness cho sha11 A1/R4 được tổng hợp ở `PARETO_FRONTIER_VI.md`: O6 là cân bằng mạnh; O6-Prog nhỉnh runtime nhưng dùng RSS cao hơn; O9 tiết kiệm RSS rất nhẹ nhưng chậm hơn; candidate portfolio không có witness RA hợp lệ. Các negative results gồm O6+ B/C/E/F/G/H không thắng O6, O9 không ổn định ở scale, WP08–11 timeout trên scale_24, WP24 không có witness ở 16–64 nút, và lỗi validator A1 của portfolio artifact.

Đóng góp có thể viết trong paper: (a) encoding O6 threshold preservation với projection checks; (b) cơ chế O6-Prog promotion/escalation có bảo toàn trạng thái UNKNOWN/TIMEOUT; (c) exact temporal/spatial decomposition với no-good chỉ sau spatial UNSAT và portfolio có fallback; (d) pipeline RA cuts có điều kiện chứng minh; (e) differential oracle, RUP records và fixtures kiến trúc. Ranh giới: workload synthetic/nhỏ và cohort đơn lần chạy; không có reproduction DATE/JETC ở đây; không claim ưu tiên lịch sử cho lazy refinement hay exact SAT mapping; không claim RF dị thể end-to-end; không suy rộng hiệu năng tới đồ thị chưa đo.

### Khuyến nghị tiếp theo

1. Giữ O6 làm default theo evidence hiện tại; tiếp tục giữ O6-Prog/portfolio như lựa chọn theo workload.
2. Sửa và tái chạy artifact portfolio A1/R4 cho đến khi witness qua Stage 6 independent validator; giữ nguyên hàng lỗi hiện tại như lịch sử.
3. Tăng cường benchmark lặp lại có cùng máy, phiên bản solver, input hash và memory measurement trước khi tuyên bố ưu thế thống kê.
4. Mở rộng bộ workload scale và giới hạn memory/time có kiểm soát; hiện WP24 chưa xác nhận nghiệm hợp lệ.
5. Tách rõ kết quả encoding placement, RA uniform và RF heterogeneous trong mọi bảng/paper claim.

### Tài liệu liên quan

`O6_COMPLEXITY_ANALYSIS_VI.md`, `PARETO_FRONTIER_VI.md`, `AGENT_UTILIZATION_REPORT.md`, các dossier WP02–03, WP04–22, WP08–11, WP12, WP15–16, WP24 và các bảng được dẫn trong các phần trên.

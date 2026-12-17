# Đánh giá khoa học độc lập WP45 — chiến dịch hợp nhất WP38–WP44

## Phán quyết

**CHANGES_REQUIRED**

Đánh giá này ghim đúng SHA `6fcf31c37e628a5526deabd2822d6cac202fa919` trên nhánh `mr/wp45-review`. Một số kết quả thực nghiệm và kiểm tra độc lập ủng hộ triển khai, nhưng hồ sơ chưa đủ để duyệt nguyên trạng: chứng minh cgroup được dẫn không cùng revision với SHA ghim và chỉ là phép thử hai tiến trình; WP44 nói H3/H4 đã có chứng minh projection/lifting trong khi WP42 nêu chính các chứng minh đó còn thiếu. Kết quả chỉ hỗ trợ nghiên cứu trên `M_abstract`, chưa chứng minh tính đúng đắn trên ISA vật lý hay tổng quát hóa ngoài tập phát triển.

## Đánh giá mức sẵn sàng cho bài báo

**Đã sẵn sàng làm bằng chứng nghiên cứu nội bộ:** mã nguồn và dữ liệu WP41/WP43, 260 witness WP43 được xác nhận độc lập, phân biệt `verified_feasible_ii` với `independently_certified_minimum_ii`, phân biệt `M_abstract` với ISA vật lý, kết quả âm của H3/H4 và Aut-SB, cùng kết quả pytest và đối chiếu oracle ở báo cáo này.

**Còn thiếu trước khi nộp bài:** (1) V3 frozen holdout chưa được mở; (2) WP43 dùng Glucose3 và `solver_seed_applied=false` trên 300/300 trial, nên năm seed đầu vào không phải năm seed solver ngẫu nhiên; (3) chưa có refinement/kiểm chứng qua ISA, assembler, simulator hay phần cứng; (4) cần chứng minh hình thức projection/lifting, tương đương C3 và RA của H3/H4 cũng như điều kiện admissibility của G-Lite v2; (5) cần làm rõ revision nào đã sinh WP41/WP43 và bổ sung provenance revision vào dữ liệu chạy; (6) cần đánh giá matched baseline với các hệ thống trước đây nếu muốn đưa ra kết luận so sánh tổng quát.

## Phân loại 11 chiều bắt buộc

| # | Khu vực | Phân loại | Kết quả kiểm tra độc lập |
|---:|---|---|---|
| 1 | Sửa đo bộ nhớ WP38 | **PROVISIONAL** | Runner tạo scope systemd riêng, xác nhận membership và ngăn ghi `memory.peak` khi không cô lập; test hồi quy kiểm tra high-then-low. 300 raw trial WP43 đều có scope/membership riêng và peak; 157/299 peak kề nhau giảm theo timestamp. Tuy vậy `wp43_linux_cgroup_proof.json` ghi commit `8bb2ed2982473e49f6676580f3932145e7546edf`, khác SHA ghim, và chỉ chứa phép thử hai tiến trình 64 MiB/1 MiB. Raw WP43 không ghi commit SHA. WP36 amendment đúng khi đánh dấu peak cgroup dùng chung là không hợp lệ. |
| 2 | Projection/lifting H3/H4 | **PROVISIONAL** | Exact-k occupancy và lift chuẩn tắc được triển khai; các phép đối chiếu oracle H3/H4 hiện có và adversarial check mới không tìm thấy sai khác. Chưa có chứng minh orbit-equivalence đầy đủ cho placement, C3, RA và mọi nhãn/thuộc tính; WP42 cũng liệt kê thiếu proof hai chiều và completeness là hạn chế. Không khẳng định minimum-II toàn cục ngoài miền đã tìm hết. |
| 3 | Soundness local nogoods H4-B | **PROVISIONAL** | Binary cut chỉ khóa cặp tọa độ được checker xác định gây timing/connectivity; với twin group, incident edge multiset là đồng dạng nên khóa tọa độ vẫn áp dụng cho mọi lift. Ternary cut chỉ dùng khi hai đầu cạnh là singleton; slot của overwriter cấm occupancy ở bất kỳ nút nào, kể cả tọa độ twin. RA thất bại dùng full-model cut. Lập luận phù hợp với code và thử nghiệm nhỏ, nhưng chưa được đóng thành proof độc lập bao phủ toàn bộ điều kiện. |
| 4 | Exactness quotient C3 H4-A | **PROVISIONAL** | Timing/connectivity được chiếu trực tiếp theo tọa độ; preservation trực tiếp chỉ thêm khi cả hai đầu là singleton. Trường hợp nhạy nhãn được kiểm bằng `validate_mapping`, và thất bại thì full cut. Đây là fallback hợp lý trong `M_abstract`, nhưng chưa có proof tổng quát projection/equisatisfiability; WP44 diễn đạt mức chắc chắn cao hơn bằng chứng. |
| 5 | Timeout/UNKNOWN | **PROVISIONAL** | H3 trả timeout/UNKNOWN/search-limit riêng; H4 không tạo witness khi SAT trả `None`, RA timeout hoặc UNKNOWN. Không thấy chuyển các trạng thái này thành UNSAT hay witness khả thi. H4 có thể làm mất nhãn `RA_TIMEOUT`: break khỏi vòng rồi trả `SEARCH_LIMIT_REACHED` nếu chưa hết wall deadline. Cần giữ nguyên nguyên nhân để báo cáo trạng thái chính xác hơn. |
| 6 | Cấp phát thanh ghi `M_abstract` | **VERIFIED** | Bộ test được yêu cầu bao gồm kiểm tra runner ở `R=0,1,2,4,10` và các validator độc lập strict RA/Stage6; 90 test đều qua. Adversarial check mới so oracle ở A1 với `R=0,1,2`. Đây là xác nhận cho mô hình trừu tượng, không phải physical ISA. |
| 7 | Topology và provenance | **PROVISIONAL** | 300/300 trial có 300 scope ID khác nhau, membership đúng, topology hash tái tính khớp, input hash khớp; 260 witness khả thi có hash khớp file witness. `results_wp43_linux.json` có 300 record nhất quán về input, topology, witness, peak và scope; timeout record có thể không có `search_status` nhưng được ghi `WALL_TIMEOUT` ở aggregate. Thiếu commit SHA trong raw/aggregate trial, nên chưa xác nhận được dữ liệu là do chính revision ghim tạo ra. |
| 8 | Công bằng ablation WP41 | **VERIFIED** | Script chạy 13 biến thể trên cùng 8 input: A1, `R=4`, `max_ii=12`, solver mặc định `g3`, wall timeout 8 s, RA timeout 2 s, seed đối số chung. JSON có đủ 104 kết quả, 13×8. Trial JSON tổng hợp không lặp các thiết lập nên việc xác nhận dựa trên script chạy và báo cáo WP41. |
| 9 | Kết quả âm | **VERIFIED** | `results_wp41_ablation.json`: H3 1/8, mỗi H4-A/B/AB 2/8, `o6_aut_sb` 6/8; trạng thái timeout được tính là chưa giải. `o6_sb` kém nhẹ `o6_sb_twin` ở WP41; ở WP43 `dir_g_lite_v2` và `dir_g_lite_v2_nostab` gần như ngang nhau. Mô tả “SB-Stab không có lợi ích ròng trong cohort này” phù hợp; không nên diễn giải thành kết luận phổ quát. |
| 10 | Novelty WP42/WP44 | **PROVISIONAL** | WP42 không tuyên bố “first-ever”, nêu SAT-MapIt là prior art và phân biệt novelty tiềm năng với điều chưa được xác minh. Cả hai hồ sơ tách `M_abstract` khỏi ISA vật lý và `verified_feasible_ii` khỏi minimum-II được chứng nhận độc lập. Nhưng WP44 nói đã chứng minh hai chiều projection/lifting H3/H4; điều này mâu thuẫn với WP42, vốn nói H2/H4 chưa hoàn thiện/thiếu proof và liệt kê proof H3 còn thiếu. Cần sửa claim này trước khi dùng package cho bài báo. |
| 11 | Kiểm tra adversarial độc lập | **VERIFIED** | Script độc lập chạy trực tiếp trong Python venv, không ghi file repo, so H4-A/H4-B/G-Lite v2 với `minimum_ii_oracle`: 5 đồ thị × A1 `R=0,1,2` × 3 solver = **45/45 khớp**. Có directed asymmetric, self recurrence, `R=0` internal chain, topology directed không phải torus, và parallel edges có distance khác nhau. Pytest được yêu cầu: **90 passed in 19.29s**. Chi tiết bên dưới. |

## Bằng chứng và nhận xét theo khu vực

### 1. Đo bộ nhớ WP38/WP43

`src/cgra_repro_runner.py` tạo tên scope duy nhất cho mỗi lần chạy, đọc cgroup của worker và chỉ phát `cgroup_peak_bytes` khi xác nhận scope riêng và membership worker. `tests/minimum_ii/test_mr_wp38_memory_isolation.py` có kiểm tra high-then-low cho RSS, tracemalloc và cgroup; khi không thể tạo scope, peak dùng chung phải bị bỏ qua. `WP36_MEMORY_AMENDMENT_WP38.json` ghi đúng giới hạn của WP36: 250 phép đo dùng chung, 249 bước cgroup peak không giảm, không thể coi đó là peak riêng từng trial.

Đối chiếu 300 raw `trial_record.json` trong `wp43_linux_campaign/trials`: 300/300 `cgroup_isolated=true`, 300/300 membership đã xác nhận, 300 scope identity duy nhất, 300 peak khác null; sau khi sắp theo timestamp cgroup, có 157 lần giảm và 142 lần không giảm. Đây là bằng chứng thực nghiệm phù hợp với cgroup riêng, không phải yêu cầu mỗi peak phải giảm đơn điệu. `results_wp43_linux.json` tổng hợp cũng ghi 300/300 isolated và có peak cho mỗi trial. Tuy nhiên `wp43_linux_cgroup_proof.json` không phải chứng minh nguồn cho campaign 300 trial: nó ghi revision `8bb2ed…` và chỉ gồm hai tiến trình cấp phát bộ nhớ. Cần đồng bộ provenance trước khi dùng làm bằng chứng gắn với SHA ghim.

### 2–4. Quotient và các cut H3/H4

H3/H4 tạo biến primary theo tọa độ vô danh cho group twin có miền tọa độ trùng, chọn chính xác số tọa độ bằng kích thước nhóm, rồi gán nhãn theo thứ tự chuẩn. H3 kiểm C3 và RA hậu kiểm; H4-A thêm trực tiếp cấm timing/connectivity và preservation khi endpoints không thuộc twin; H4-B học binary/ternary cuts từ nguyên nhân validator, nếu không áp dụng được thì cấm toàn bộ model đã chọn. Cả hai chỉ trả witness khi validator mapping chấp nhận và RA báo `PROVEN_FEASIBLE` (trừ trường hợp không yêu cầu RA).

Lập luận cut của H4-B là sound dưới giả thiết group thực sự là structural twins trong edge-only `M_abstract`: cặp tọa độ gây lỗi timing/connectivity không thể trở thành hợp lệ chỉ bằng hoán vị nhãn trong group; với preservation, hai endpoints là singleton, còn bất kỳ occupant nào tại slot đó đều là overwriter. Nhưng hồ sơ chưa có proof formal về action của twin trên allocator và mọi biến/thuộc tính tương lai. H4-A có fallback checker chính xác cho các tình huống preservation nhạy nhãn, nhưng direct clauses vẫn cần chứng minh chung rằng không cắt mất lift khả thi. Kết luận hiện tại là hỗ trợ mạnh trên domain đã kiểm tra, chưa phải bảo đảm hình thức phổ quát.

### 5–6. Trạng thái tìm kiếm và RA

Trong H3/H4, timeout hoặc `UNKNOWN` không trả `minimum_ii`/mapping khả thi; RA không khả thi đã chứng minh mới tạo cut. H4 khi RA timeout có thể được tổng hợp thành `SEARCH_LIMIT_REACHED`, nhưng không thành UNSAT. Hãy bảo tồn trạng thái phụ như `RA_TIMEOUT`/nguyên nhân khi xuất record để người đọc phân biệt hết giới hạn II với allocator chưa phân xử.

`R=0,1,2,4,10` được chạy qua bộ test WP31; test kiểm tra status, cấu hình `register_count`, witness và `independent_validation`. `M_abstract` xác nhận feasibility theo allocator trừu tượng đang dùng; không suy rộng sang RF port, opcode, routing assembly hay các ràng buộc silicon chưa mô hình hóa.

### 7–9. Provenance, fairness và kết quả âm

WP43 script dùng 12 workload, 5 biến thể, 5 lần lặp: 300 trial; cấu hình A1, `max_ii=12`, `R` theo case, wall timeout 12 s, RA timeout 2 s, affinity CPU 0 nếu `taskset` có mặt. Năm giá trị seed được truyền cho runner, nhưng 300/300 cho biết solver seed không được áp dụng; không mô tả thành thử nghiệm đa seed ngẫu nhiên của solver. Hash input/topology/witness trong các aggregate khớp raw per-trial và input artifacts; 260 trial có witness qua kiểm tra độc lập, còn 40 không phải witness khả thi. Cả 300 có scope ID riêng.

WP41 ablation dùng cùng 8 workloads và cấu hình cho đủ 13 biến thể như mô tả ở script; aggregate ghi 104 trials. Kết quả âm được giữ đúng: H3 1/8; H4-A/B/AB 2/8 mỗi biến thể; `o6_aut_sb` 6/8. `independently_certified_minimum_ii` là null cho toàn bộ 104 kết quả WP41, nên số II khả thi phải được gọi là `verified_feasible_ii`, không phải minimum đã được oracle độc lập chứng nhận.

### 10. Novelty và phạm vi tuyên bố

WP42 có cách diễn đạt thận trọng: không nhận novelty cho SAT mapping, quotient/cardinality hoặc symmetry breaking nói chung; chỉ nêu formulation deltas có điều kiện và evidence còn thiếu. WP44 phân biệt đúng `M_abstract`/ISA và hai trường minimum-II. Tuy nhiên câu “Đã chứng minh projection/lifting hai chiều” cho H3/H4/Aut-SB không được hỗ trợ bởi WP42 hoặc bằng chứng kiểm tra ở đây. Hãy thay bằng “đã triển khai và kiểm thử vi phân trên các ca nêu rõ; chứng minh tổng quát còn thiếu” cho đến khi proof được xuất bản và review.

## Kết quả chạy kiểm tra

**Pytest — lệnh chính xác được yêu cầu:**

```text
/Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python -m pytest -q -p no:cacheprovider tests/minimum_ii/test_mr_*.py tests/minimum_ii/test_night_*.py tests/minimum_ii/test_exp_wp02_a1_runner.py
90 passed in 19.29s
```

**Adversarial oracle check độc lập:** chạy bằng `/Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python` với code inline, import `minimum_ii_oracle`, H4-A, H4-B và G-Lite v2. Năm ca: `directed_asym`, `self_recurrence`, `R0_internal`, `nontorus_cross`, `parallel_distance`; mỗi ca dùng A1 `R=0,1,2`, `max_ii=4`. Mỗi kết quả H4-A, H4-B và G-Lite v2 so với oracle, tổng 45 phép so sánh: **ADVERSARIAL_RESULT: PASS 45 solver-instance comparisons**. Kết quả parallel-distance là `None` qua II=4 ở oracle và cả ba solver đều trả `SEARCH_LIMIT_REACHED`, không trả witness hay UNSAT.

Không có file thử nghiệm nào được thêm vào repo. Review dựa trên source, test, hồ sơ và 300 raw trial artifacts tại SHA đã ghim; không khởi động VM và không sửa tài liệu lịch sử.

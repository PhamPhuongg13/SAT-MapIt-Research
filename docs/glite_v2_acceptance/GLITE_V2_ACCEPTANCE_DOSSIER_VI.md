# Hồ sơ nghiệm thu thuật toán ánh xạ CGRA G-Lite v2 (`v0.6-glite-v2-rc1`)

Cấu hình chuẩn đề xuất: `dir_g_lite_v2_nostab` (trình bày song song cùng `dir_g_lite_v2`, `o6_sb_twin` và `o6`).  
Nhánh đóng gói: `release/glite-v2-acceptance`, tag ứng viên `v0.6-glite-v2-rc1`, mã nguồn `src/` giữ nguyên từ commit `6bf3ffa1e`.  
Phán quyết kiểm toán độc lập WP55: `APPROVED_POST_HOLDOUT_EVIDENCE` và `READY_FOR_PAPER_DRAFTING_M_ABSTRACT_SCOPE`.

## Các khái niệm chính cần nắm trước khi đọc số liệu

Để chạy các vòng lặp tính toán trên chip tiết kiệm năng lượng dạng mảng tái cấu hình hạt thô (CGRA, gồm nhiều phần tử xử lý nhỏ gọi là PE nối thành lưới Mesh, Torus hoặc King, mỗi PE có `R` thanh ghi cục bộ), trình biên dịch biểu diễn thân vòng lặp thành một đồ thị luồng dữ liệu (DFG). Mỗi nút trong DFG là một phép toán, còn mỗi cạnh có hướng thể hiện sự phụ thuộc dữ liệu kèm khoảng cách lặp `d` (`d = 0` nếu dùng ngay trong cùng lượt lặp, `d >= 1` nếu dùng cho lượt lặp sau).

Mục tiêu của bài toán ánh xạ tuần hoàn (modulo scheduling) là chọn PE và chu kỳ thực thi cho từng nút sao cho các lượt lặp liên tiếp chạy gối đầu mà không xung đột tài nguyên hay ghi đè dữ liệu. Khoảng cách tính bằng số chu kỳ đồng hồ giữa hai lượt lặp liên tiếp gọi là khoảng khởi tạo (`II`, Initiation Interval). Giá trị `II` càng nhỏ thì thông lượng tính toán càng cao.

Để tìm lịch chính xác thay vì chỉ dùng heuristic, họ phương pháp SAT-MapIt dịch toàn bộ điều kiện xếp lịch thành một công thức logic dạng chuẩn hội (CNF) rồi dùng bộ giải SAT (`Glucose3` qua PySAT) để tìm nghiệm. Trong quá trình đánh giá thực nghiệm, báo cáo dùng thêm bốn khái niệm đo lường:

- Tập phát triển (`Dev`, WP41 và WP43) là các bài toán dùng trong quá trình thiết kế và sàng lọc thuật toán. Tập holdout đóng băng (`Frozen Holdout V3`, WP52) là 23 bài toán tách riêng và chỉ mở chạy một lần sau khi khóa toàn bộ mã nguồn `src/`, nhằm kiểm tra khả năng tổng quát ngoài mẫu.
- `PAR-2` (Penalized Average Runtime-2) tính bằng thời gian chạy thật nếu thuật toán giải hợp lệ trong hạn, và bằng 2 lần giới hạn thời gian nếu hết giờ hoặc không giải được (ví dụ giới hạn 30s thì phạt 60s). Chỉ số `PAR-2` càng thấp càng tốt.
- `cgroup v2` là cơ chế của nhân Linux cho phép chạy từng lượt thử trong một nhóm tiến trình cô lập riêng với giới hạn bộ nhớ cứng (`MemoryMax = 8 GiB`), đảm bảo đỉnh RAM đo được của lượt này không bị cộng dồn từ lượt trước.
- `verified_feasible_ii` là giá trị `II` đã tìm được lịch hợp lệ và vượt qua hai trình kiểm định độc lập. `independently_certified_minimum_ii` chỉ có giá trị khi có thêm bằng chứng độc lập loại trừ toàn bộ các `II` nhỏ hơn (hiện chỉ tự động đạt tại `II = 1`, còn với `II >= 2` giữ giá trị `null`).

## Chương 1. Tiến trình nghiên cứu từ Stage 1 đến Stage 6

Công trình bắt đầu từ việc tái lập bài báo SAT-MapIt (Tirelli et al., DATE 2023 và JETC 2024) và đi qua 6 chặng kiểm định độc lập:

| Chặng | Nội dung thực hiện | Kết quả và bằng chứng chính | Trạng thái |
|---|---|---|---|
| Stage 1 (`v0.1`) | Kiểm định 18 phương trình trong bài báo | Xác nhận 8 phương trình đúng, đính chính 10 phương trình; tìm thấy lỗi bảo toàn back-edge trong mã Official (`82c3099`). 114/114 tests PASS. | APPROVED |
| Stage 2 (`v0.2`) | Đúng đắn ánh xạ tại `II` cố định | Chứng minh cửa sổ KMS theo đường găng không đầy đủ toàn cục; chứng minh đường chân trời hữu hạn đủ $H^*$. 149/149 tests PASS. | APPROVED |
| Stage 3 | Đúng đắn cấp phát thanh ghi (RA) | Tách 4 mô hình (`M_abstract` và các mô hình vật lý), dựng 9 phản ví dụ (`RA-CE-001..009`), đối chiếu tĩnh RTL `OpenEdgeCGRA`. 197 tests PASS, 26/26 mutants killed. | APPROVED |
| Stage 4 | Tìm `II` nhỏ nhất có xét thanh ghi | Xây thuật toán tìm exact minimum-II trong `M_abstract`; phát hiện lỗi phụ thuộc thứ tự nút ở `getStartingII()` của Official. 256/256 tests PASS. | APPROVED (92/100) |
| Stage 5 | Đối chứng thực nghiệm với Official và Lite | Chạy 145 lượt trên VM `cgra`; làm rõ khác biệt hợp đồng vật lý `H-01` (`beq` ở `II-1`) và xác định nút thắt tràn 8 GiB RAM (OOM) của Stage 4. | APPROVED (94/100) |
| Stage 6 (WP01-WP55) | Tối ưu O6 và G-Lite v2, chứng minh và chạy Holdout V3 | Gỡ sạch OOM bằng nén `O6`, xây G-Lite v2, chứng minh 14/14 `PROVED` (WP48), chạy 520/520 trials Holdout V3 (WP52), kiểm toán độc lập WP55 (0 lỗi chặn). | APPROVED_POST_HOLDOUT_EVIDENCE |

## Chương 2. Mô hình toán học `M_abstract` và ranh giới so sánh

Toàn bộ chứng minh lý thuyết và kết quả đo trong gói này áp dụng cho mô hình trừu tượng `M_abstract` (hợp đồng `A1`): mỗi phép toán có độ trễ 1 chu kỳ, mỗi khe `(PE, chu kỳ mod II)` chỉ chứa tối đa 1 phép toán (ràng buộc C1 và C2), dữ liệu đi trực tiếp qua cạnh có hướng của topology hoặc lưu lại trên cùng PE trong `R` thanh ghi cục bộ với quy tắc đọc trước ghi (`read_before_write`) và không bị ghi đè trong các chu kỳ trung gian nghiêm ngặt (C3). Khả năng cấp phát thanh ghi được quyết định bằng tô màu đồ thị giao thoa (`register_allocator_verified.py`) và kiểm tra lại bằng hai trình chấm độc lập không gọi solver (`strict_ra_validator` và `stage6_validator`).

Mô hình này không bao gồm mã lệnh cụ thể (`opcode`), hằng số, chuyển tiếp đầu/cuối vòng lặp (`Init`, `Prolog`, `Epilog`, `Fini`), ràng buộc ép lệnh rẽ nhánh `beq` ở đúng chu kỳ `II - 1`, sinh hợp ngữ vật lý đích đơn hoặc định tuyến nhiều chặng. Vì khác hợp đồng phần cứng, mọi lượt chạy của `SAT-MapIt Original` ở WP50 đều được đánh dấu `NOT_COMPARABLE` và không gộp chung vào tỷ lệ thắng thua với `M_abstract`.

## Chương 3. Cơ chế của G-Lite v2 và kết quả chứng minh WP47-WP48

![Hình 1. Luồng xử lý của G-Lite v2 và lớp kiểm định độc lập](./figures/fig1_pipeline_and_architecture.svg)

Phiên bản Stage 4 gặp hai vấn đề thực tế: kích thước công thức CNF phình to gây tràn 8 GiB RAM, và bộ giải SAT mất nhiều thời gian thử các hoán đổi vị trí tương đương nhau. G-Lite v2 giải quyết hai vấn đề này qua bốn thành phần:

1. Nén ràng buộc bảo toàn `O6` (`src/cgra_compact_o456.py`): thay vì sinh mệnh đề kiểm tra theo từng cặp vị trí cho mỗi cạnh phụ thuộc, `O6` biểu diễn điều kiện không bị ghi đè theo ngưỡng thời gian ghi đè sớm nhất trên cùng PE. Cách mã hóa này giữ tương đương logic với C3 gốc nhưng giảm mạnh số mệnh đề, đưa đỉnh bộ nhớ tối đa trên toàn bộ 520 lượt holdout xuống còn `414.22 MiB`.
2. Nhánh xếp lịch trực tiếp `pure-star` (`src/cgra_direction_g_selective.py`): khi đồ thị là hình sao thuần (một nút trung tâm phát trực tiếp tới $F$ nút lá độc lập, khoảng cách `d = 0`), với topology có bậc ra cực đại $D$, cận dưới cần là $\lceil F/D \rceil$. Thuật toán xếp thẳng nút trung tâm ở chu kỳ 0 và phân bổ các nút lá vào các PE hàng xóm theo độ trễ `1..II` mà không cần gọi SAT và không dùng thanh ghi cục bộ nào. Trên `high_fanout-64` và `high_fanout-96`, nhánh này chạy hết khoảng `0.038s`, nhanh hơn `o6_sb_twin` từ 22.5 lần đến 175.2 lần.
3. Cận dưới sức chứa `certified_fanout_lower_bound_v2`: với đồ thị tổng quát, trước khi dựng CNF tại một mức `II`, thuật toán dựng đồ thị hai phía nối các nút đích với các khe `(PE, chu kỳ)` reachable có xét đến lệnh ghi đè sớm nhất và cạnh song song. Nếu ghép cặp cực đại nhỏ hơn số nút đích thì mức `II` đó vô nghiệm và được bỏ qua. Khi vượt ngân sách 256 bước trong bộ ghép có giới hạn, hàm tự chuyển sang bộ ghép chính xác không giới hạn để tránh loại nhầm `II` khả thi.
4. Phá đối xứng `SB-Twin` (`src/cgra_symmetry_breaking.py`) và quyết định tắt `SB-Stab`: các nút có cùng tập cạnh vào/ra kèm khoảng cách (nhóm structural twins) và cùng miền đặt hợp lệ sẽ được áp thứ tự tăng dần dạng bậc thang (ladder) để bộ giải chỉ xét một đại diện hoán vị. Riêng cơ chế phụ `SB-Stab` (cắt theo quỹ đạo hàng xóm của nút neo) đã được đo qua cả WP41, WP43 và WP52 và không giải thêm được ca nào, trong khi làm tăng nhẹ độ trễ. Vì vậy `dir_g_lite_v2_nostab` được chọn làm cấu hình chuẩn.

Báo cáo kiểm toán lý thuyết độc lập WP48 (`WP48_INDEPENDENT_PROOF_REVIEW_VI.md`) đã đối chiếu trực tiếp chứng minh với mã nguồn đóng băng và xác nhận toàn bộ 14/14 thành phần của G-Lite v2 đạt mức `PROVED` trong `M_abstract`, đi kèm bộ kiểm thử đối kháng với oracle (240 kiểm tra fixed-II A0 và 16 kiểm tra pure-star A1) không tìm thấy phản ví dụ nào.

## Chương 4. Kết quả trên tập phát triển (WP41, WP43) và đối chiếu prior art (WP49, WP50)

![Hình 2. So sánh trên tập phát triển WP41 và WP43](./figures/fig2_wp41_wp43_dev_comparison.svg)

### Sàng lọc 13 biến thể ở WP41 (104 trials, 8 bài tập, giới hạn 8s)

| Biến thể | Giải được | Mean PAR-2 | Trung vị thời gian lõi |
|---|---:|---:|---:|
| `dir_g_lite_v2_nostab` (chuẩn) | 8/8 | `1.9553s` | `0.3400s` |
| `o6_sb_twin` | 8/8 | `2.0136s` | `0.8258s` |
| `o6_sb` | 8/8 | `2.0372s` | `0.8461s` |
| `dir_g_bound_sbtwin` | 8/8 | `2.2044s` | `1.1283s` |
| `dir_g_lite_v2` | 8/8 | `2.5077s` | `0.3459s` |
| `dir_g_lite` | 8/8 | `2.8302s` | `0.8940s` |
| `o6_b` | 7/8 | `3.5070s` | `0.2814s` |
| `o6_aut_sb` | 6/8 | `5.9470s` | `2.0055s` |
| `o6` | 5/8 | `7.4165s` | `0.2965s` |
| `o6_h4b` (kết quả âm) | 2/8 | `12.0695s` | `0.0328s` |
| `o6_h4a` (kết quả âm) | 2/8 | `12.1150s` | `0.2107s` |
| `o6_h4ab` (kết quả âm) | 2/8 | `12.1194s` | `0.2104s` |
| `o6_h3_quotient` (kết quả âm) | 1/8 | `14.0482s` | `0.1633s` |

Kết quả WP41 loại bỏ rõ ràng nhóm mã hóa thương số vô danh (`o6_h3_quotient`, `o6_h4a/b/ab`): trên đồ thị 24 nút chúng sinh từ `24,124` đến `75,682` cắt lười (lazy C3 cuts) và chỉ giải được 1 đến 2 trên 8 bài. Biến thể tự đẳng cấu tổng quát `o6_aut_sb` cũng chỉ giải 6/8. Trong nhóm giải đủ 8/8, `dir_g_lite_v2_nostab` đạt PAR-2 thấp nhất (`1.9553s`), so với `7.4165s` của `o6` (5/8).

### Kiểm chứng trên Linux cgroup v2 ở WP43 (300 trials, giới hạn 12s)

| Biến thể | Giải được (60 trials) | Mean PAR-2 | Trung vị thời gian lõi | Trung vị RAM cgroup |
|---|---:|---:|---:|---:|
| `dir_g_lite_v2_nostab` | 55/60 | `3.07214s` | `0.06446s` | `21.02 MiB` |
| `dir_g_lite_v2` | 55/60 | `3.06842s` | `0.06420s` | `20.81 MiB` |
| `o6_sb_twin` | 55/60 | `3.15626s` | `0.16241s` | `26.71 MiB` |
| `dir_g_bound_sbtwin` | 55/60 | `3.16899s` | `0.17130s` | `26.24 MiB` |
| `o6` | 40/60 | `8.80314s` | `0.05566s` | `20.58 MiB` |

Tất cả 300 lượt chạy trên VM `cgra` đều gắn CPU 0 (`taskset -c 0`) và nằm trong 300 scope cgroup v2 riêng biệt (157/299 lần chuyển giảm đỉnh RAM). Toàn bộ 260/260 nghiệm tìm được đều qua kiểm định độc lập (0 nghiệm sai). G-Lite v2 giải `high_fanout-24` trong `0.043s` so với `1.189s` của `o6_sb_twin` (nhanh hơn 27.7 lần) và giảm PAR-2 chung từ `8.80s` xuống `3.07s`.

### Kiểm tra tính ngẫu nhiên của bộ giải (WP49) và pilot 7 DFG tác giả (WP50)

Ở WP49, phép thử trực tiếp trên `8/8` backend PySAT `1.9.dev25` (`g3`, `g4`, `g42`, `cd153`, `cd195`, `m22`, `mc`, `lgl`) cho thấy `0/8` thay đổi quỹ đạo tìm kiếm khi truyền seed qua `Solver.configure` (`oracle_sanity_ii = 1`). Vì vậy, 5 lần lặp mặc định của `g3` trong WP43 và WP52 được ghi nhận đúng bản chất là lặp đo phương sai hệ thống xác định (`solver_seed_applied = false`). Để tạo đa dạng quỹ đạo thực sự, ta phải dùng `Solver.set_phases` ở nhánh thí nghiệm tách riêng.

Ở WP50 (35 trials: 28 lượt `M_abstract` và 7 lượt `NOT_COMPARABLE`), bốn biến thể trong repo đạt `28/28` nghiệm hợp lệ trên 7 DFG của tác giả gốc (lưới 4x4 Torus, `R = 10`):

| DFG tác giả | `o6` | `o6_sb_twin` | `dir_g_lite_v2` | `dir_g_lite_v2_nostab` | `SAT-MapIt Original` |
|---|---:|---:|---:|---:|---:|
| `BitCount` | 3 | 3 | 3 | 3 | 4 (NOT_COMPARABLE) |
| `GSM` | 4 | 4 | 4 | 4 | 4 (NOT_COMPARABLE) |
| `ReverseBits` | 3 | 3 | 3 | 3 | 3 (NOT_COMPARABLE) |
| `SHA1` | 3 | 3 | 3 | 3 | 3 (NOT_COMPARABLE) |
| `SHA2` | 8 | 8 | 8 | 8 | 8 (NOT_COMPARABLE) |
| `StringSearch` | 2 | 2 | 2 | 2 | 2 (NOT_COMPARABLE) |
| `sha11` | 8 | 8 | 8 | 8 | 8 (NOT_COMPARABLE) |

Chênh lệch trên `BitCount` (`II = 3` so với `4`) xuất phát từ sự khác nhau về mô hình (bản Original khóa lệnh rẽ nhánh `beq` ở chu kỳ cuối và sinh hợp ngữ vật lý), nên không được tính là kết quả thắng trên cùng mô hình. `MonoMap` (DATE 2025) và `SAT-MapIt-Lite` được đối chiếu qua ma trận 12 trục từ bài báo và mã nguồn công khai, chưa chạy lại ngang hàng trong pilot này.

## Chương 5. Kết quả đánh giá trên tập Holdout V3 đóng băng (WP52)

Tập Holdout V3 gồm 23 đồ thị kích thước từ 16 đến 128 nút (`HOLDOUT_FREEZE_MANIFEST.json`, `holdout_sha256: ff8346e8b7edd6be...`). Toàn bộ mã nguồn `src/` giữ nguyên tại `6bf3ffa1e` và giao thức chạy được khóa trước trong WP51 (đã kiểm toán ở WP53). Chiến dịch chạy trên GCP VM `cgra` (`c4-highcpu-8`, Linux `6.8.0-1077-gcp`, `taskset -c 0`, `systemd-run --user --scope`, `MemoryMax = 8 GiB`, `R = 4`, `wall_timeout = 30.0s`, `ra_timeout = 2.0s`, phạt `PAR-2 = 60.0s`).

Chiến dịch hoàn tất đủ 520/520 trials (460 nhánh chính và 60 nhánh phụ `set_phases`) trong 119 phút 14 giây. Sau khi tải dữ liệu về máy cục bộ, `scripts/verify_wp52_evidence.py` đã tái kiểm định toàn bộ 205/205 nghiệm tìm được (0 nghiệm sai), và VM `cgra` đã tắt về trạng thái `TERMINATED` với tổng thời gian bật 2 giờ 39 phút 58 giây (dưới giới hạn 5.5 giờ).

![Hình 3. Kết quả đánh giá trên tập Holdout V3 đóng băng](./figures/fig3_wp52_holdout_overall_and_stratified.svg)

### Nhánh chính: tổng hợp `N = 23` (460 trials) và phân tầng 18 ca mới so với 5 ca lịch sử

| Nhóm đánh giá | Biến thể | Giải được | Ca duy nhất | Mean PAR-2 | Trung vị nội (`inner`) | RAM cgroup (trung vị / đỉnh) |
|---|---|---:|---:|---:|---:|---:|
| Toàn bộ Holdout (N=23) | `o6` | 45/115 | 9/23 | `37.5441s` | `0.2390s` | `85.3` / `412.9 MiB` |
| Toàn bộ Holdout (N=23) | `o6_sb_twin` | 50/115 | 10/23 | `34.5273s` | `0.6245s` | `32.3` / `414.2 MiB` |
| Toàn bộ Holdout (N=23) | `dir_g_lite_v2` | 50/115 | 10/23 | `34.2805s` | `0.3871s` | `28.5` / `411.0 MiB` |
| Toàn bộ Holdout (N=23) | `dir_g_lite_v2_nostab` | 50/115 | 10/23 | `34.2733s` | `0.3598s` | `28.5` / `411.8 MiB` |
| 18 ca mới hoàn toàn | `o6` | 40/90 | 8/18 | `34.6180s` | `0.4444s` | `62.7` / `219.2 MiB` |
| 18 ca mới hoàn toàn | `dir_g_lite_v2_nostab` | 45/90 | 9/18 | `30.3907s` | `0.1252s` | `25.9` / `217.4 MiB` |
| 5 ca lịch sử 16/12 | `o6` so với `dir_g_lite_v2_nostab` | 5/25 so với 5/25 | 1/5 so với 1/5 | `48.0783s` so với `48.2505s` | `0.2390s` so với `1.0970s` | 208 / 412 MiB |

Trong 460 lượt chạy nhánh chính có `195` lượt `PROVEN_FEASIBLE` (42.39%), `185` lượt `WALL_TIMEOUT` (40.22%), `80` lượt `SEARCH_LIMIT_REACHED` (17.39%), và 0 lượt `OOM`, `RA_TIMEOUT` hoặc nghiệm sai. Hợp kết quả của `o6` và `dir_g_lite_v2_nostab` giải được `11/23` ca duy nhất (`10/18` ca mới).

### Phân rã theo 10 họ cấu trúc và bảng 23 ca Holdout

![Hình 4. Kết quả theo 10 họ cấu trúc Holdout V3](./figures/fig4_wp52_family_heatmap.svg)

| Họ cấu trúc | `o6` | `o6_sb_twin` | `dir_g_lite_v2` | `dir_g_lite_v2_nostab` |
|---|---|---|---|---|
| `high_fanout` (2 ca, pure-star) | 0/10 | 10/10 (`3.858s`) | 10/10 (`0.038s`) | 10/10 (`0.039s`) |
| `dependent_planted_feasible` (3 ca) | 15/15 (`0.063s`) | 15/15 (`0.064s`) | 15/15 (`0.107s`) | 15/15 (`0.103s`) |
| `topology_constrained_placement` (1 ca) | 5/5 (`2.377s`) | 5/5 (`2.428s`) | 5/5 (`2.604s`) | 5/5 (`2.492s`) |
| `resource_saturation` (2 ca) | 5/10 (`0.120s`) | 5/10 (`0.122s`) | 5/10 (`0.187s`) | 5/10 (`0.125s`) |
| `register_pressure_stress` (4 ca) | 10/20 (`7.438s`) | 5/20 (`0.593s`) | 5/20 (`0.596s`) | 5/20 (`0.595s`) |
| `long_preservation` (3 ca) | 5/15 (`3.725s`) | 5/15 (`0.651s`) | 5/15 (`0.654s`) | 5/15 (`0.656s`) |
| `sparse_recurrence` (2 ca) | 5/10 (`0.239s`) | 5/10 (`0.244s`) | 5/10 (`1.106s`) | 5/10 (`1.097s`) |
| `dense_dependency` (3 ca) | 0/15 | 0/15 | 0/15 | 0/15 |
| `mixed_architecture` (2 ca, UNSAT cấu trúc*) | 0/10 | 0/10 | 0/10 | 0/10 |
| `tight_lb_unsat_candidate` (1 ca, UNSAT*) | 0/5 | 0/5 | 0/5 | 0/5 |

<details>
<summary>Bảng chi tiết 23 ca Holdout V3 (chỉ resource_saturation-16 đạt chứng chỉ tối ưu độc lập tại II = 1)</summary>

| Ca Holdout | Nút/Cạnh | Kiến trúc | Phân tầng | `o6` | `o6_sb_twin` | `dir_g_lite_v2` | `dir_g_lite_v2_nostab` |
|---|---|---|---|---|---|---|---|
| `dense_dependency-128` | 128/502 | 4x4 king | Lịch sử 16/12 | TIMEOUT | TIMEOUT | TIMEOUT | TIMEOUT |
| `dense_dependency-64` | 64/246 | 2x2 mesh | Lịch sử 16/12 | TIMEOUT | TIMEOUT | TIMEOUT | TIMEOUT |
| `dense_dependency-96` | 96/374 | 3x3 torus | Lịch sử 16/12 | TIMEOUT | TIMEOUT | TIMEOUT | TIMEOUT |
| `dependent_planted_feasible-128` | 128/128 | 6x6 mesh | Mới | II=128 (`0.712s`) | II=128 (`0.730s`) | II=128 (`1.610s`) | II=128 (`1.606s`) |
| `dependent_planted_feasible-16` | 16/16 | 4x4 king | Mới | II=16 (`0.058s`) | II=16 (`0.056s`) | II=16 (`0.060s`) | II=16 (`0.061s`) |
| `dependent_planted_feasible-48` | 48/48 | 2x2 mesh | Mới | II=48 (`0.063s`) | II=48 (`0.064s`) | II=48 (`0.107s`) | II=48 (`0.103s`) |
| `high_fanout-64` | 64/63 | 3x3 torus | Mới | TIMEOUT | II=16 (`0.848s`) | II=16 (`0.038s`) | II=16 (`0.038s`) |
| `high_fanout-96` | 96/95 | 4x4 king | Mới | TIMEOUT | II=12 (`6.926s`) | II=12 (`0.040s`) | II=12 (`0.040s`) |
| `long_preservation-16` | 16/16 | 6x6 mesh | Mới | II=4 (`3.725s`) | II=4 (`0.651s`) | II=4 (`0.654s`) | II=4 (`0.656s`) |
| `long_preservation-32` | 32/32 | 2x2 mesh | Mới | TIMEOUT | TIMEOUT | TIMEOUT | TIMEOUT |
| `long_preservation-64` | 64/64 | 4x4 king | Mới | TIMEOUT | TIMEOUT | TIMEOUT | TIMEOUT |
| `mixed_architecture-16` | 16/26 | 8x8 torus | Mới | LIMIT/UNSAT | LIMIT/UNSAT | LIMIT/UNSAT | LIMIT/UNSAT |
| `mixed_architecture-96` | 96/186 | 8x8 torus | Mới | LIMIT/UNSAT | LIMIT/UNSAT | LIMIT/UNSAT | LIMIT/UNSAT |
| `register_pressure_stress-128` | 128/256 | 3x3 torus | Mới | TIMEOUT | TIMEOUT | TIMEOUT | TIMEOUT |
| `register_pressure_stress-32` | 32/64 | 4x4 king | Mới | II=2 (`0.183s`) | II=2 (`0.593s`) | II=2 (`0.596s`) | II=2 (`0.595s`) |
| `register_pressure_stress-48` | 48/96 | 6x6 mesh | Mới | TIMEOUT | TIMEOUT | TIMEOUT | TIMEOUT |
| `register_pressure_stress-64` | 64/128 | 8x8 torus | Mới | II=4 (`14.724s`) | TIMEOUT | TIMEOUT | TIMEOUT |
| `resource_saturation-16` | 16/15 | 8x8 torus | Mới | II=1 (certified) (`0.120s`) | II=1 (certified) (`0.122s`) | II=1 (certified) (`0.187s`) | II=1 (certified) (`0.125s`) |
| `resource_saturation-64` | 64/63 | 6x6 mesh | Mới | TIMEOUT | TIMEOUT | TIMEOUT | TIMEOUT |
| `sparse_recurrence-128` | 128/128 | 3x3 torus | Lịch sử 16/12 | II=128 (`0.239s`) | II=128 (`0.244s`) | II=128 (`1.106s`) | II=128 (`1.097s`) |
| `sparse_recurrence-64` | 64/64 | 8x8 torus | Lịch sử 16/12 | LIMIT/UNSAT | LIMIT/UNSAT | LIMIT/UNSAT | LIMIT/UNSAT |
| `tight_lb_unsat_candidate-128` | 128/129 | 8x8 torus | Mới | LIMIT/UNSAT | LIMIT/UNSAT | LIMIT/UNSAT | LIMIT/UNSAT |
| `topology_constrained_placement-48` | 48/70 | 8x8 torus | Mới | II=3 (`2.377s`) | II=3 (`2.428s`) | II=3 (`2.604s`) | II=3 (`2.492s`) |

</details>

### Nhánh phụ tách riêng: độ nhạy pha khởi tạo `set_phases` (60 trials)

![Hình 6. Độ nhạy pha khởi tạo set_phases trên topology_constrained_placement-48](./figures/fig6_wp52_set_phases_sensitivity.svg)

Nhánh phụ chạy trên 6 ca khó đã khóa trước với 2 biến thể (`dir_g_lite_v2`, `dir_g_lite_v2_nostab`) và 5 seed (`101..505`), tách hoàn toàn khỏi PAR-2 nhánh chính (`solver_seed_applied = true` trên 60/60 trials). Trong 60 lượt chạy có 10 lượt giải được trên `topology_constrained_placement-48`, 40 lượt `WALL_TIMEOUT` trên 4 ca lớn (`dense_dependency-64`, `long_preservation-64`, `register_pressure_stress-64`, `resource_saturation-64`), và 10 lượt `SEARCH_LIMIT_REACHED` trên `mixed_architecture-96` do UNSAT cấu trúc:

| Biến thể | Seed | `verified_feasible_ii` | Thời gian tường (`wall`) | Số xung đột | Số quyết định | Prefix model SHA-256 |
|---|---:|---|---:|---:|---:|---|
| `dir_g_lite_v2` | `101` | `II=3` | `2.6976s` | `171` | `6,980` | `51a71e83a6cf` |
| `dir_g_lite_v2` | `202` | `II=3` | `3.1089s` | `2,203` | `22,932` | `a17aeec29614` |
| `dir_g_lite_v2` | `303` | `II=3` | `2.8819s` | `1,150` | `9,617` | `fc0245660abf` |
| `dir_g_lite_v2` | `404` | `II=3` | `2.7130s` | `545` | `14,083` | `258b5de84dc9` |
| `dir_g_lite_v2` | `505` | `II=3` | `2.6989s` | `603` | `11,435` | `4f061ed86685` |
| `dir_g_lite_v2_nostab` | `101` | `II=3` | `2.5483s` | `171` | `6,980` | `51a71e83a6cf` |
| `dir_g_lite_v2_nostab` | `202` | `II=3` | `2.9756s` | `2,203` | `22,932` | `a17aeec29614` |
| `dir_g_lite_v2_nostab` | `303` | `II=3` | `2.7633s` | `1,150` | `9,617` | `fc0245660abf` |
| `dir_g_lite_v2_nostab` | `404` | `II=3` | `2.5804s` | `545` | `14,083` | `258b5de84dc9` |
| `dir_g_lite_v2_nostab` | `505` | `II=3` | `2.5783s` | `603` | `11,435` | `4f061ed86685` |

### Đánh giá ba giả thuyết đăng ký trước (WP51)

- `H_primary_1` (`dir_g_lite_v2*` so với `o6`): kết quả mang tính đánh đổi (MIXED / TRADE-OFF). `dir_g_lite_v2_nostab` giải nhiều hơn `+5` trials (`+1` ca duy nhất) và giảm PAR-2 `-3.2708s` với 0 nghiệm sai. Ngược lại, trên 40 cặp cùng giải được, trung vị tỷ số tốc độ nội chỉ đạt `0.778x` do overhead của `fanout_lb_v2` ở `II = 128` và hồi quy `SB-Twin` trên `register_pressure_stress-32`.
- `H_primary_2` (hiệu ứng của `SB-Stab`): xác nhận không có lợi ích ròng ngoài mẫu. `dir_g_lite_v2_nostab` giải bằng số ca (`50/115`) và có PAR-2 tốt hơn nhẹ (`-0.0072s`) so với `dir_g_lite_v2`.
- `H_secondary_set_phases`: xác nhận trên 1/6 ca giải được (`topology_constrained_placement-48`), tạo ra 5/5 thống kê xung đột và 5/5 nghiệm khác nhau, tất cả đều hợp lệ ở `II = 3`.

## Chương 6. Lỗ hổng thực nghiệm và các hướng tối ưu cho thế hệ v3 (WP51 và WP54)

![Hình 5. Đỉnh RAM cgroup v2 WP52 và tỷ trọng thời gian theo pha WP51](./figures/fig5_memory_and_profiling.svg)

### Phân rã thời gian chạy theo pha (WP51 profiling)

| Bài toán | Nhánh `pure_star` | `II` | Tỷ trọng `fanout_lb` | Tỷ trọng `o6_sb` | Tổng thời gian |
|---|---|---|---:|---:|---:|
| `BitCount` | Không | `II=3` | `2.05%` | `97.42%` | `0.0072s` |
| `GSM` | Không | `II=4` | `0.68%` | `99.19%` | `0.0420s` |
| `wp29_connected_near_star_24` | Không | `II=5` | `37.37%` | `62.46%` | `0.0522s` |
| `high_fanout-24` | Có (`pure_star`) | `II=6` | `0.00%` | `0.00%` | `0.21 ms` |
| `famA_med_shared_consumer_24` | Không | `II=6` | `0.05%` | `99.95%` | `2.6596s` |
| `long_preservation-24` | Không | `II=8` | `0.25%` | `99.73%` | `0.5601s` |
| `scale_24` | Không | `II=9` | `0.08%` | `99.92%` | `1.1983s` |

### Năm vấn đề nổi bật từ WP52/WP54 và hướng xử lý ở vòng v3

| Thứ tự | Vấn đề quan sát được | Đề xuất tối ưu v3 (chỉ chạy trên Holdout V4 mới) | Tác động dự kiến | Rủi ro chứng minh |
|---:|---|---|---|---|
| 1 | Hồi quy `SB-Twin` khi có 8 đến 16 nhóm twin cỡ 4 kèm `R = 4` (`o6` giải `register_pressure_stress-64` trong 14.7s, còn ba biến thể `SB-Twin` hết giờ 30s). | Chỉ bật `SB-Twin` khi số nhóm twin dưới ngưỡng (ví dụ dưới 6 nhóm khi `R <= 4`), hoặc dùng portfolio `{o6, dir_g_lite_v2_nostab}`. | Cao (+1 ca và nhanh khoảng 3.2 lần ở `-32`, giữ nguyên kết quả `high_fanout`). | Thấp (giảm symmetry breaking vẫn bảo toàn soundness). |
| 2 | `certified_fanout_lower_bound_v2` lặp `Bellman-Ford` + `APSP` từ `II = 1` tới `128`, gây chậm hơn `o6` khoảng `0.87s` đến `0.90s` trên `dependent_planted_feasible-128` và `sparse_recurrence-128`. | Bắt đầu vòng lặp từ `max(min_ii, ResMII, RecMII)` và bỏ qua sớm khi `max_out_degree <= max_pe_degree + 1`. | Trung bình đến cao (cắt khoảng `0.90s` chi phí cố định ở `II` lớn). | Thấp. |
| 3 | `SB-Stab` không giải thêm ca nào ở cả WP41, WP43, WP52 và cộng đều ~`0.14s` trên `topology_constrained_placement-48`. | Tắt mặc định `SB-Stab` (`enable_stab_sb = False`). | Giảm độ trễ nhỏ và đơn giản hóa mã cần chứng minh. | Rất thấp. |
| 4 | 8 ca hết giờ 30s trên cả 4 biến thể (`dense_dependency-64/96/128`, `long_preservation-32/64`, `register_pressure_stress-48/128`, `resource_saturation-64`) và thiếu chứng chỉ UNSAT cho `II >= 2`. | Bắt sớm `difference_negative_cycle`, nén thêm C3 hoặc tái sử dụng mệnh đề học được giữa các mức `II` liên tiếp (incremental SAT), và xuất chứng chỉ DRAT cho các mức `II` vô nghiệm. | Rất cao (tác động trực tiếp vào phần chiếm 97.4% đến 99.95% thời gian chạy). | Cao (cần chứng minh lại và bổ sung trình kiểm định DRAT). |
| 5 | 3 ca trong manifest V3 (`sparse_recurrence-64` có `RecMII = 64 > 30`; `mixed_architecture-16/96` chứa chu trình âm `difference_negative_cycle` vô nghiệm tại mọi `II >= 1`) bị gán nhầm `target_ii = 1/2`. | Kiểm tra tĩnh `RecMII`, `ResMII` và `difference_negative_cycle` ngay khi sinh bộ Holdout V4 mới. | Loại bỏ nhiễu nhãn khi đánh giá các phiên bản sau. | Thấp. |

Tập Holdout V3 đã dùng trong WP52 nên toàn bộ mã `src/` giữ nguyên đóng băng. Nếu sau này triển khai các đề xuất v3 ở trên, chúng phải nằm trên nhánh mới và đánh giá trên một tập Holdout V4 đóng băng hoàn toàn mới.

## Chương 7. Bốn điểm đính chính nhỏ từ kiểm toán độc lập WP55

Kiểm toán viên độc lập WP55 xác nhận 0 lỗi chặn và 0/92 sai lệch ô số liệu trên bảng WP52, đồng thời ghi nhận 4 điểm chi tiết nhỏ về diễn đạt và làm tròn. Các tệp WP52 và WP54 gốc vẫn giữ nguyên để không phá vỡ 1,462 mã kiểm tra `SHA256SUMS`; bốn điểm đính chính được tổng hợp tại đây:

| # | Vị trí gốc | Nội dung đính chính |
|---:|---|---|
| 1 | `WP54 §2 mục 2 (dòng 55)` | Con số 9 ca `II >= 2` có `independently_certified_minimum_ii = null` đúng cho từng biến thể đơn lẻ (`10 = 1 + 9`). Tính trên hợp cả 4 biến thể (`11/23` ca duy nhất), có 10 ca `II >= 2` như vậy (thêm `register_pressure_stress-64` do riêng `o6` giải tại `II = 4`). |
| 2 | `WP52 §2.4 (dòng 141)` | Chú thích `~0.88s` trên `dependent_planted_feasible-128` tương ứng chênh lệch inner với `o6_sb_twin` (`+0.880s`). Chênh lệch inner chính xác của `dir_g_lite_v2` so với `o6` là `+0.898291s` (~`0.90s`, khớp WP54 dòng 44), còn chênh lệch wall là `+0.886384s`. Toàn bộ ô bảng đều chính xác tới 6 chữ số thập phân. |
| 3 | `WP52 §3.2 (dòng 184-185)` | Danh sách `conflicts`/`decisions` ở Bảng 3.2 giữ thứ tự chạy trộn từ JSON; Bảng 3.3 và Hình 6 đã sắp lại theo đúng thứ tự hạt giống `101..505`. |
| 4 | `WP54 §1.2 mục 3 (dòng 28)` | Cạnh `(10, 15, d = 1)` là cạnh liên-vòng lặp hướng tiến theo chỉ số (không phải cạnh ngược chỉ số). Chứng minh chu trình âm 6 cạnh (`0 <= -5`, UNSAT tại mọi `II >= 1`) hoàn toàn chính xác, và `mixed_architecture-96` chứa 91 chu trình dạng này. |

## Chương 8. Khung bài báo đề xuất cho Chặng 6 (phạm vi `M_abstract`)

Nếu bạn chốt bản `gv2` này để chuyển sang viết bài báo trong phạm vi `M_abstract`, bố cục gồm 6 phần chính: (1) bài toán modulo scheduling trên CGRA và các vấn đề đúng đắn/OOM phát hiện khi tái lập SAT-MapIt (Stage 1-5); (2) định nghĩa mô hình `M_abstract` (`A1`), đường chân trời đủ $H^*$ và ranh giới với Physical ISA; (3) công thức nén `O6`, kiến trúc chọn lọc G-Lite v2 (`No-Stab`) và 14 định lý `PROVED` (WP48); (4) giao thức tiền đăng ký WP51, cô lập cgroup v2 `MemoryMax = 8 GiB`, kiểm tra ngẫu nhiên solver WP49 và ranh giới `NOT_COMPARABLE` WP50; (5) kết quả trên tập phát triển (WP41, WP43), tập Holdout V3 (WP52), kết quả âm (`H3`, `H4`, `Aut-SB`, `SB-Stab`, hồi quy `SB-Twin` ở `R = 4`) và độ nhạy `set_phases`; (6) giới hạn phạm vi và hướng phát triển v3 trên Holdout V4.

| Tuyên bố dự kiến | Mức độ cho phép | Bằng chứng khóa gốc |
|---|---|---|
| Nén `O6` loại bỏ lỗi OOM 8 GiB trong `M_abstract` | Được phép | WP43 (0/300 OOM) và WP52 (0/520 OOM, đỉnh `414.22 MiB` / `8,192 MiB`). |
| G-Lite v2 (`No-Stab`) sound và đã kiểm định đầy đủ trong `M_abstract` | Được phép | WP48 (14/14 `PROVED`), WP46 (333/333 witnesses), WP52 (205/205 witnesses, 0 sai), 79/79 pytest PASS. |
| G-Lite v2 (`No-Stab`) giảm PAR-2 và giải nhiều ca hơn `o6` trên cả Dev và Holdout V3 | Được phép (kèm trade-off) | WP43 (`55/60`, `3.07s` so với `40/60`, `8.80s`); WP52 (`50/115`, `34.27s` so với `45/115`, `37.54s`), nêu rõ trade-off trên `register_pressure_stress-64` và `II = 128`. |
| `H3`, `H4`, `Aut-SB` và `SB-Stab` không hiệu quả trên quy mô lớn | Được phép (kết quả âm) | WP39, WP40, WP41 (`1-2/8` cho H3/H4, `6/8` cho Aut-SB), WP43 và WP52 (`nostab >= v2`). |
| Vượt trội `SAT-MapIt Original` / `MonoMap` trên phần cứng vật lý hoặc chứng nhận minimum-II toàn cục | Không được tuyên bố | Ngoài phạm vi `M_abstract` (`NOT_COMPARABLE`) và `independently_certified_minimum_ii = null` cho `II >= 2`. |

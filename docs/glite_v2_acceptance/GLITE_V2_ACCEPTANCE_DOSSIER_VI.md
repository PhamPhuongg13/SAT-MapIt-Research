# Hồ sơ nghiệm thu thuật toán mapping CGRA G-Lite v2 (`v0.6-glite-v2-rc1`)

Canonical variant đề xuất: `dir_g_lite_v2_nostab` (so sánh song song cùng `dir_g_lite_v2`, `o6_sb_twin` và `o6`).  
Release branch: `release/glite-v2-acceptance`, tag `v0.6-glite-v2-rc1`, `src/` đóng băng tại commit `6bf3ffa1e`.  
Audit độc lập WP55: `APPROVED_POST_HOLDOUT_EVIDENCE` và `READY_FOR_PAPER_DRAFTING_M_ABSTRACT_SCOPE`.

## Các khái niệm nền trước khi đọc số liệu

Khi compile các vòng lặp tính toán xuống kiến trúc CGRA (mảng gồm nhiều PE nối theo topology Mesh, Torus hoặc King, mỗi PE có `R` local registers), thân vòng lặp được biểu diễn thành một DFG (Data Flow Graph). Mỗi node là một operation, còn mỗi directed edge biểu diễn phụ thuộc dữ liệu kèm iteration distance `d` (`d = 0` dùng trong cùng iteration, `d >= 1` dùng cho iteration sau).

Mục tiêu của modulo scheduling là gán PE và clock cycle cho từng node để các iteration liên tiếp chạy gối đầu mà không xung đột tài nguyên hay ghi đè dữ liệu. Khoảng cách tính bằng số cycle giữa hai iteration liên tiếp gọi là `II` (Initiation Interval). `II` càng nhỏ thì throughput càng cao.

Để tìm lịch chính xác thay vì chỉ dùng heuristic, họ phương pháp SAT-MapIt chuyển toàn bộ ràng buộc placement, routing trực tiếp và data preservation sang công thức CNF rồi gọi SAT solver (`Glucose3` qua PySAT). Phần đánh giá thực nghiệm dùng thêm bốn khái niệm đo lường:

- Dev set (WP41 và WP43) là tập bài toán dùng để thiết kế và chọn lọc thuật toán. Frozen Holdout V3 (WP52) là 23 cases tách riêng, chỉ chạy một lần sau khi freeze toàn bộ `src/` để kiểm tra khả năng tổng quát ngoài mẫu.
- `PAR-2` (Penalized Average Runtime-2) lấy wall time thật nếu solver tìm được nghiệm hợp lệ trong hạn, và phạt 2 lần timeout nếu không giải được (timeout 30s thì phạt 60s). `PAR-2` càng thấp càng tốt.
- `cgroup v2` là cơ chế của Linux kernel giúp chạy mỗi trial trong một scope cô lập riêng với giới hạn bộ nhớ cứng (`MemoryMax = 8 GiB`), tránh việc peak RAM của trial trước bị tính sang trial sau.
- `verified_feasible_ii` là mức `II` đã có witness hợp lệ qua hai validator độc lập. `independently_certified_minimum_ii` chỉ khác `null` khi có thêm chứng chỉ độc lập loại trừ mọi `II` nhỏ hơn (hiện chỉ tự động đạt ở `II = 1`, còn với `II >= 2` giữ `null`).

## Chương 1. Tiến trình nghiên cứu từ Stage 1 đến Stage 6

Công trình bắt đầu từ việc reproduce bài báo SAT-MapIt (Tirelli et al., DATE 2023 và JETC 2024) qua 6 chặng kiểm định độc lập:

| Chặng | Nội dung thực hiện | Kết quả và bằng chứng chính | Trạng thái |
|---|---|---|---|
| Stage 1 (`v0.1`) | Audit 18 phương trình trong paper | Xác nhận 8 phương trình đúng, đính chính 10 phương trình; phát hiện bug back-edge preservation trong mã Official (`82c3099`). 114/114 tests PASS. | APPROVED |
| Stage 2 (`v0.2`) | Audit fixed-II mapping | Chứng minh critical-path KMS không complete toàn cục; chứng minh sufficient finite horizon $H^*$. 149/149 tests PASS. | APPROVED |
| Stage 3 | Audit register allocation (RA) | Tách 4 model (`M_abstract` và các physical model), dựng 9 counterexamples (`RA-CE-001..009`), đối chiếu tĩnh RTL `OpenEdgeCGRA`. 197 tests PASS, 26/26 mutants killed. | APPROVED |
| Stage 4 | Exact minimum-II search | Xây thuật toán tìm exact minimum-II trong `M_abstract`; phát hiện bug phụ thuộc thứ tự node trong `getStartingII()` của Official. 256/256 tests PASS. | APPROVED (92/100) |
| Stage 5 | Benchmark đối chứng Official và Lite | Chạy 145 trials trên VM `cgra`; làm rõ khác biệt physical contract `H-01` (`beq` ở `II-1`) và xác định bottleneck OOM 8 GiB của Stage 4. | APPROVED (94/100) |
| Stage 6 (WP01-WP55) | Tối ưu O6 và G-Lite v2, proof audit và Holdout V3 | Gỡ sạch OOM bằng nén `O6`, xây G-Lite v2, chứng minh 14/14 `PROVED` (WP48), chạy 520/520 Holdout V3 trials (WP52), audit độc lập WP55 (0 blocking defects). | APPROVED_POST_HOLDOUT_EVIDENCE |

## Chương 2. Model toán học `M_abstract` và ranh giới so sánh

Toàn bộ chứng minh lý thuyết và benchmark trong gói này áp dụng cho model trừu tượng `M_abstract` (contract `A1`): mỗi operation có unit latency (1 cycle), mỗi slot `(PE, cycle mod II)` chứa tối đa 1 operation (C1 và C2), dữ liệu truyền trực tiếp qua directed link của topology hoặc lưu lại trên cùng PE bằng `R` local registers với quy tắc `read-before-write` và không bị overwrite ở các cycle trung gian nghiêm ngặt (C3). Register allocation được kiểm tra chính xác bằng interference graph coloring (`register_allocator_verified.py`) và re-validate bởi hai validator độc lập không gọi solver (`strict_ra_validator` và `stage6_validator`).

Model này không bao gồm opcode, constants, `Init`/`Prolog`/`Epilog`/`Fini`, ràng buộc ép branch `beq` ở cycle cuối `II - 1`, sinh assembly vật lý hay multi-hop routing. Vì khác hardware contract, toàn bộ lượt chạy `SAT-MapIt Original` ở WP50 được đánh dấu `NOT_COMPARABLE` và tách khỏi bảng so sánh `M_abstract`.

## Chương 3. Cơ chế của G-Lite v2 và kết quả proof audit WP47-WP48

![Hình 1. Pipeline của G-Lite v2 và lớp validation độc lập](./figures/fig1_pipeline_and_architecture.svg)

Bản Stage 4 có hai điểm nghẽn chính: công thức CNF phình to gây OOM 8 GiB, và SAT solver tốn nhiều thời gian duyệt các hoán vị placement tương đương nhau. G-Lite v2 giải quyết hai điểm này bằng bốn thành phần:

1. O6 threshold preservation (`src/cgra_compact_o456.py`): thay vì sinh mệnh đề kiểm tra theo từng cặp placement cho mỗi edge, `O6` biểu diễn điều kiện không bị overwrite theo ngưỡng thời gian ghi đè sớm nhất trên cùng PE. Cách mã hóa này giữ tương đương logic với C3 gốc nhưng giảm mạnh kích thước CNF, đưa peak RAM tối đa trên cả 520 holdout trials xuống `414.22 MiB`.
2. Direct pure-star construction (`src/cgra_direction_g_selective.py`): khi DFG là hình sao thuần (1 hub phát trực tiếp tới $F$ nút lá độc lập với `d = 0`), với topology có max out-degree $D$, cận dưới cần là $\lceil F/D \rceil$. Thuật toán đặt hub ở cycle 0 và gán trực tiếp các nút lá lên neighbor PEs theo delay `1..II`, không cần gọi SAT và không tốn local register. Trên `high_fanout-64` và `high_fanout-96`, nhánh này chạy khoảng `0.038s`, nhanh hơn `o6_sb_twin` từ 22.5x đến 175.2x.
3. Fanout lower bound (`certified_fanout_lower_bound_v2`): với DFG tổng quát, trước khi dựng CNF ở một mức `II`, thuật toán dựng đồ thị hai phía nối các consumer với các slot `(PE, cycle)` reachable có tính đến first-overwrite và parallel edges. Nếu maximum matching nhỏ hơn số consumer thì mức `II` đó vô nghiệm và được skip. Nếu vượt budget 256 bước, hàm fallback sang exact matching không giới hạn để đảm bảo không bao giờ skip nhầm `II` khả thi.
4. `SB-Twin` symmetry breaking (`src/cgra_symmetry_breaking.py`) và quyết định tắt `SB-Stab`: các node có cùng tập cạnh vào/ra kèm distance (nhóm structural twins) và cùng domain hợp lệ được áp ladder ordering để solver chỉ xét một đại diện. Cơ chế phụ `SB-Stab` (pruning theo stabilizer orbits của anchor PE) đã được đo qua cả WP41, WP43 và WP52 nhưng không giải thêm case nào mà chỉ cộng thêm overhead. Do đó `dir_g_lite_v2_nostab` được chọn làm canonical variant.

Báo cáo proof audit độc lập WP48 (`WP48_INDEPENDENT_PROOF_REVIEW_VI.md`) đã đối chiếu chứng minh với source code đóng băng và xếp 14/14 thành phần của G-Lite v2 đạt `PROVED` trong `M_abstract`, đi kèm adversarial oracle tests (240 kiểm tra fixed-II A0 và 16 kiểm tra pure-star A1) không tìm thấy counterexample.

## Chương 4. Kết quả trên dev set (WP41, WP43) và đối chiếu prior art (WP49, WP50)

![Hình 2. So sánh trên dev set WP41 và WP43](./figures/fig2_wp41_wp43_dev_comparison.svg)

### Ablation 13 variants ở WP41 (104 trials, 8 dev cases, timeout 8s)

| Variant | Solved | Mean PAR-2 | Median inner time |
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
| `o6_h4b` (negative) | 2/8 | `12.0695s` | `0.0328s` |
| `o6_h4a` (negative) | 2/8 | `12.1150s` | `0.2107s` |
| `o6_h4ab` (negative) | 2/8 | `12.1194s` | `0.2104s` |
| `o6_h3_quotient` (negative) | 1/8 | `14.0482s` | `0.1633s` |

Kết quả WP41 cho thấy nhóm quotient encoding (`o6_h3_quotient`, `o6_h4a/b/ab`) không scale tốt trên đồ thị 24 nút: chúng sinh từ `24,124` đến `75,682` lazy C3 cuts và chỉ giải được 1 đến 2 trên 8 cases. Variant `o6_aut_sb` (general automorphism symmetry breaking) cũng chỉ giải 6/8. Trong nhóm giải đủ 8/8, `dir_g_lite_v2_nostab` có PAR-2 thấp nhất (`1.9553s`), so với `7.4165s` của `o6` (5/8).

### Linux dev campaign ở WP43 (300 trials, timeout 12s)

| Variant | Solved (60 trials) | Mean PAR-2 | Median inner time | Median cgroup RAM |
|---|---:|---:|---:|---:|
| `dir_g_lite_v2_nostab` | 55/60 | `3.07214s` | `0.06446s` | `21.02 MiB` |
| `dir_g_lite_v2` | 55/60 | `3.06842s` | `0.06420s` | `20.81 MiB` |
| `o6_sb_twin` | 55/60 | `3.15626s` | `0.16241s` | `26.71 MiB` |
| `dir_g_bound_sbtwin` | 55/60 | `3.16899s` | `0.17130s` | `26.24 MiB` |
| `o6` | 40/60 | `8.80314s` | `0.05566s` | `20.58 MiB` |

Toàn bộ 300 trials trên VM `cgra` chạy với `taskset -c 0` trong 300 isolated cgroup v2 scopes riêng biệt (157/299 bước chuyển giảm peak RAM). Tất cả 260/260 witnesses đều qua independent validation (0 invalid). G-Lite v2 giải `high_fanout-24` trong `0.043s` so với `1.189s` của `o6_sb_twin` (nhanh hơn 27.7x) và giảm PAR-2 chung từ `8.80s` xuống `3.07s`.

### Kiểm tra solver randomization (WP49) và pilot 7 author DFGs (WP50)

Ở WP49, phép thử trên `8/8` backend PySAT `1.9.dev25` (`g3`, `g4`, `g42`, `cd153`, `cd195`, `m22`, `mc`, `lgl`) cho thấy `0/8` thay đổi search trajectory khi truyền seed qua `Solver.configure` (`oracle_sanity_ii = 1`). Vì vậy 5 lần chạy lặp của default `g3` ở WP43 và WP52 được gọi đúng bản chất là repeated deterministic runs để đo system variance (`solver_seed_applied = false`). Thí nghiệm thay đổi search trajectory thực sự bằng `Solver.set_phases` được tách riêng.

Ở WP50 (35 trials: 28 lượt `M_abstract` và 7 lượt `NOT_COMPARABLE`), bốn variant trong repo đạt `28/28` valid witnesses trên 7 DFG của tác giả gốc (4x4 Torus, `R = 10`):

| Author DFG | `o6` | `o6_sb_twin` | `dir_g_lite_v2` | `dir_g_lite_v2_nostab` | `SAT-MapIt Original` |
|---|---:|---:|---:|---:|---:|
| `BitCount` | 3 | 3 | 3 | 3 | 4 (NOT_COMPARABLE) |
| `GSM` | 4 | 4 | 4 | 4 | 4 (NOT_COMPARABLE) |
| `ReverseBits` | 3 | 3 | 3 | 3 | 3 (NOT_COMPARABLE) |
| `SHA1` | 3 | 3 | 3 | 3 | 3 (NOT_COMPARABLE) |
| `SHA2` | 8 | 8 | 8 | 8 | 8 (NOT_COMPARABLE) |
| `StringSearch` | 2 | 2 | 2 | 2 | 2 (NOT_COMPARABLE) |
| `sha11` | 8 | 8 | 8 | 8 | 8 (NOT_COMPARABLE) |

Chênh lệch trên `BitCount` (`II = 3` so với `4`) đến từ khác biệt hardware contract (Original ép `beq` ở cycle cuối và sinh assembly), nên không tính là kết quả thắng trên cùng model. `MonoMap` (DATE 2025) và `SAT-MapIt-Lite` được đối chiếu qua ma trận 12 trục từ paper và source code công khai, chưa benchmark lại trên cùng `M_abstract` trong pilot này.

## Chương 5. Kết quả trên Frozen Holdout V3 (WP52)

Tập Holdout V3 gồm 23 đồ thị từ 16 đến 128 nút (`HOLDOUT_FREEZE_MANIFEST.json`, `holdout_sha256: ff8346e8b7edd6be...`). Toàn bộ `src/` giữ đóng băng tại `6bf3ffa1e` và protocol được preregister trước trong WP51 (audit ở WP53). Campaign chạy trên GCP VM `cgra` (`c4-highcpu-8`, Linux `6.8.0-1077-gcp`, `taskset -c 0`, `systemd-run --user --scope`, `MemoryMax = 8 GiB`, `R = 4`, `wall_timeout = 30.0s`, `ra_timeout = 2.0s`, `PAR-2 penalty = 60.0s`).

Campaign hoàn tất 520/520 trials (460 primary track và 60 secondary `set_phases` track) trong 119 phút 14 giây. Sau khi harvest về local, `scripts/verify_wp52_evidence.py` đã re-validate toàn bộ 205/205 witnesses (0 invalid), và VM `cgra` đã tắt về trạng thái `TERMINATED` với tổng uptime 2 giờ 39 phút 58 giây (dưới cap 5.5 giờ).

![Hình 3. Kết quả trên Frozen Holdout V3](./figures/fig3_wp52_holdout_overall_and_stratified.svg)

### Primary track: tổng hợp `N = 23` (460 trials) và phân tầng 18 fresh cases so với 5 historical cases

| Phân tầng | Variant | Solved | Unique cases | Mean PAR-2 | Median inner time | cgroup RAM (median / max) |
|---|---|---:|---:|---:|---:|---:|
| Toàn bộ Holdout (N=23) | `o6` | 45/115 | 9/23 | `37.5441s` | `0.2390s` | `85.3` / `412.9 MiB` |
| Toàn bộ Holdout (N=23) | `o6_sb_twin` | 50/115 | 10/23 | `34.5273s` | `0.6245s` | `32.3` / `414.2 MiB` |
| Toàn bộ Holdout (N=23) | `dir_g_lite_v2` | 50/115 | 10/23 | `34.2805s` | `0.3871s` | `28.5` / `411.0 MiB` |
| Toàn bộ Holdout (N=23) | `dir_g_lite_v2_nostab` | 50/115 | 10/23 | `34.2733s` | `0.3598s` | `28.5` / `411.8 MiB` |
| 18 fresh cases | `o6` | 40/90 | 8/18 | `34.6180s` | `0.4444s` | `62.7` / `219.2 MiB` |
| 18 fresh cases | `dir_g_lite_v2_nostab` | 45/90 | 9/18 | `30.3907s` | `0.1252s` | `25.9` / `217.4 MiB` |
| 5 ca lịch sử 16/12 | `o6` so với `dir_g_lite_v2_nostab` | 5/25 so với 5/25 | 1/5 so với 1/5 | `48.0783s` so với `48.2505s` | `0.2390s` so với `1.0970s` | 208 / 412 MiB |

Trong 460 primary trials có `195` `PROVEN_FEASIBLE` (42.39%), `185` `WALL_TIMEOUT` (40.22%), `80` `SEARCH_LIMIT_REACHED` (17.39%), và 0 `OOM`, `RA_TIMEOUT` hoặc invalid witness. Portfolio union của `o6` và `dir_g_lite_v2_nostab` giải được `11/23` unique cases (`10/18` fresh).

### Phân rã theo 10 family và bảng 23 Holdout cases

![Hình 4. Kết quả theo 10 family Holdout V3](./figures/fig4_wp52_family_heatmap.svg)

| Family | `o6` | `o6_sb_twin` | `dir_g_lite_v2` | `dir_g_lite_v2_nostab` |
|---|---|---|---|---|
| `high_fanout` (2 cases, pure-star) | 0/10 | 10/10 (`3.858s`) | 10/10 (`0.038s`) | 10/10 (`0.039s`) |
| `dependent_planted_feasible` (3 cases) | 15/15 (`0.063s`) | 15/15 (`0.064s`) | 15/15 (`0.107s`) | 15/15 (`0.103s`) |
| `topology_constrained_placement` (1 case) | 5/5 (`2.377s`) | 5/5 (`2.428s`) | 5/5 (`2.604s`) | 5/5 (`2.492s`) |
| `resource_saturation` (2 cases) | 5/10 (`0.120s`) | 5/10 (`0.122s`) | 5/10 (`0.187s`) | 5/10 (`0.125s`) |
| `register_pressure_stress` (4 cases) | 10/20 (`7.438s`) | 5/20 (`0.593s`) | 5/20 (`0.596s`) | 5/20 (`0.595s`) |
| `long_preservation` (3 cases) | 5/15 (`3.725s`) | 5/15 (`0.651s`) | 5/15 (`0.654s`) | 5/15 (`0.656s`) |
| `sparse_recurrence` (2 cases) | 5/10 (`0.239s`) | 5/10 (`0.244s`) | 5/10 (`1.106s`) | 5/10 (`1.097s`) |
| `dense_dependency` (3 cases) | 0/15 | 0/15 | 0/15 | 0/15 |
| `mixed_architecture` (2 cases, structural UNSAT*) | 0/10 | 0/10 | 0/10 | 0/10 |
| `tight_lb_unsat_candidate` (1 case, UNSAT*) | 0/5 | 0/5 | 0/5 | 0/5 |

<details>
<summary>Bảng chi tiết 23 Holdout V3 cases (chỉ resource_saturation-16 có certified minimum II tại II = 1)</summary>

| Case ID | Nodes/Edges | Topology | Split | `o6` | `o6_sb_twin` | `dir_g_lite_v2` | `dir_g_lite_v2_nostab` |
|---|---|---|---|---|---|---|---|
| `dense_dependency-128` | 128/502 | 4x4 king | Lịch sử 16/12 | TIMEOUT | TIMEOUT | TIMEOUT | TIMEOUT |
| `dense_dependency-64` | 64/246 | 2x2 mesh | Lịch sử 16/12 | TIMEOUT | TIMEOUT | TIMEOUT | TIMEOUT |
| `dense_dependency-96` | 96/374 | 3x3 torus | Lịch sử 16/12 | TIMEOUT | TIMEOUT | TIMEOUT | TIMEOUT |
| `dependent_planted_feasible-128` | 128/128 | 6x6 mesh | Fresh | II=128 (`0.712s`) | II=128 (`0.730s`) | II=128 (`1.610s`) | II=128 (`1.606s`) |
| `dependent_planted_feasible-16` | 16/16 | 4x4 king | Fresh | II=16 (`0.058s`) | II=16 (`0.056s`) | II=16 (`0.060s`) | II=16 (`0.061s`) |
| `dependent_planted_feasible-48` | 48/48 | 2x2 mesh | Fresh | II=48 (`0.063s`) | II=48 (`0.064s`) | II=48 (`0.107s`) | II=48 (`0.103s`) |
| `high_fanout-64` | 64/63 | 3x3 torus | Fresh | TIMEOUT | II=16 (`0.848s`) | II=16 (`0.038s`) | II=16 (`0.038s`) |
| `high_fanout-96` | 96/95 | 4x4 king | Fresh | TIMEOUT | II=12 (`6.926s`) | II=12 (`0.040s`) | II=12 (`0.040s`) |
| `long_preservation-16` | 16/16 | 6x6 mesh | Fresh | II=4 (`3.725s`) | II=4 (`0.651s`) | II=4 (`0.654s`) | II=4 (`0.656s`) |
| `long_preservation-32` | 32/32 | 2x2 mesh | Fresh | TIMEOUT | TIMEOUT | TIMEOUT | TIMEOUT |
| `long_preservation-64` | 64/64 | 4x4 king | Fresh | TIMEOUT | TIMEOUT | TIMEOUT | TIMEOUT |
| `mixed_architecture-16` | 16/26 | 8x8 torus | Fresh | LIMIT/UNSAT | LIMIT/UNSAT | LIMIT/UNSAT | LIMIT/UNSAT |
| `mixed_architecture-96` | 96/186 | 8x8 torus | Fresh | LIMIT/UNSAT | LIMIT/UNSAT | LIMIT/UNSAT | LIMIT/UNSAT |
| `register_pressure_stress-128` | 128/256 | 3x3 torus | Fresh | TIMEOUT | TIMEOUT | TIMEOUT | TIMEOUT |
| `register_pressure_stress-32` | 32/64 | 4x4 king | Fresh | II=2 (`0.183s`) | II=2 (`0.593s`) | II=2 (`0.596s`) | II=2 (`0.595s`) |
| `register_pressure_stress-48` | 48/96 | 6x6 mesh | Fresh | TIMEOUT | TIMEOUT | TIMEOUT | TIMEOUT |
| `register_pressure_stress-64` | 64/128 | 8x8 torus | Fresh | II=4 (`14.724s`) | TIMEOUT | TIMEOUT | TIMEOUT |
| `resource_saturation-16` | 16/15 | 8x8 torus | Fresh | II=1 (certified) (`0.120s`) | II=1 (certified) (`0.122s`) | II=1 (certified) (`0.187s`) | II=1 (certified) (`0.125s`) |
| `resource_saturation-64` | 64/63 | 6x6 mesh | Fresh | TIMEOUT | TIMEOUT | TIMEOUT | TIMEOUT |
| `sparse_recurrence-128` | 128/128 | 3x3 torus | Lịch sử 16/12 | II=128 (`0.239s`) | II=128 (`0.244s`) | II=128 (`1.106s`) | II=128 (`1.097s`) |
| `sparse_recurrence-64` | 64/64 | 8x8 torus | Lịch sử 16/12 | LIMIT/UNSAT | LIMIT/UNSAT | LIMIT/UNSAT | LIMIT/UNSAT |
| `tight_lb_unsat_candidate-128` | 128/129 | 8x8 torus | Fresh | LIMIT/UNSAT | LIMIT/UNSAT | LIMIT/UNSAT | LIMIT/UNSAT |
| `topology_constrained_placement-48` | 48/70 | 8x8 torus | Fresh | II=3 (`2.377s`) | II=3 (`2.428s`) | II=3 (`2.604s`) | II=3 (`2.492s`) |

</details>

### Secondary track tách riêng: `set_phases` sensitivity (60 trials)

![Hình 6. Phase-seeding sensitivity set_phases trên topology_constrained_placement-48](./figures/fig6_wp52_set_phases_sensitivity.svg)

Nhánh phụ chạy trên 6 hard cases đã khóa trước với 2 variants (`dir_g_lite_v2`, `dir_g_lite_v2_nostab`) và 5 seeds (`101..505`), tách hoàn toàn khỏi PAR-2 nhánh chính (`solver_seed_applied = true` trên 60/60 trials). Có 10 trials solved trên `topology_constrained_placement-48`, 40 `WALL_TIMEOUT` trên 4 cases lớn (`dense_dependency-64`, `long_preservation-64`, `register_pressure_stress-64`, `resource_saturation-64`), và 10 `SEARCH_LIMIT_REACHED` trên `mixed_architecture-96` do structural UNSAT:

| Variant | Seed | `verified_feasible_ii` | Wall time | Conflicts | Decisions | Model SHA-256 prefix |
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

### Đánh giá 3 giả thuyết đăng ký trước (WP51)

- `H_primary_1` (`dir_g_lite_v2*` so với `o6`): kết quả có trade-off (MIXED / TRADE-OFF). `dir_g_lite_v2_nostab` giải nhiều hơn `+5` trials (`+1` unique case) và giảm PAR-2 `-3.2708s` với 0 invalid witness. Ngược lại, trên 40 cặp cùng solved, median paired inner speedup chỉ đạt `0.778x` do overhead của `fanout_lb_v2` ở `II = 128` và hồi quy `SB-Twin` trên `register_pressure_stress-32`.
- `H_primary_2` (hiệu ứng của `SB-Stab`): xác nhận không có net gain ngoài mẫu. `dir_g_lite_v2_nostab` giải bằng số trials (`50/115`) và có PAR-2 tốt hơn nhẹ (`-0.0072s`) so với `dir_g_lite_v2`.
- `H_secondary_set_phases`: xác nhận trên 1/6 solved case (`topology_constrained_placement-48`), sinh ra 5/5 conflict stats và 5/5 models khác nhau, tất cả đều valid ở `II = 3`.

## Chương 6. Lỗ hổng thực nghiệm và các hướng tối ưu cho vòng v3 (WP51 và WP54)

![Hình 5. Peak RAM cgroup v2 WP52 và Phase Profiling WP51](./figures/fig5_memory_and_profiling.svg)

### Phase profiling (WP51)

| Benchmark | Nhánh `pure_star` | `II` | `fanout_lb` (%) | `o6_sb` (%) | Total time |
|---|---|---|---:|---:|---:|
| `BitCount` | Không | `II=3` | `2.05%` | `97.42%` | `0.0072s` |
| `GSM` | Không | `II=4` | `0.68%` | `99.19%` | `0.0420s` |
| `wp29_connected_near_star_24` | Không | `II=5` | `37.37%` | `62.46%` | `0.0522s` |
| `high_fanout-24` | Có (`pure_star`) | `II=6` | `0.00%` | `0.00%` | `0.21 ms` |
| `famA_med_shared_consumer_24` | Không | `II=6` | `0.05%` | `99.95%` | `2.6596s` |
| `long_preservation-24` | Không | `II=8` | `0.25%` | `99.73%` | `0.5601s` |
| `scale_24` | Không | `II=9` | `0.08%` | `99.92%` | `1.1983s` |

### Năm vấn đề chính từ WP52/WP54 và đề xuất cho v3

| Thứ tự | Vấn đề quan sát được | Đề xuất tối ưu v3 (chỉ chạy trên Holdout V4 mới) | Tác động dự kiến | Rủi ro proof |
|---:|---|---|---|---|
| 1 | Hồi quy `SB-Twin` khi có 8 đến 16 twin groups cỡ 4 kèm `R = 4` (`o6` giải `register_pressure_stress-64` trong 14.7s, còn ba variant `SB-Twin` timeout 30s). | Chỉ bật `SB-Twin` khi số twin groups dưới ngưỡng (ví dụ dưới 6 nhóm khi `R <= 4`), hoặc chạy portfolio `{o6, dir_g_lite_v2_nostab}`. | Cao (+1 case và nhanh khoảng 3.2x ở `-32`, giữ nguyên kết quả `high_fanout`). | Thấp (giảm symmetry breaking vẫn giữ soundness). |
| 2 | `certified_fanout_lower_bound_v2` lặp `Bellman-Ford` + `APSP` từ `II = 1` tới `128`, gây chậm hơn `o6` khoảng `0.87s` đến `0.90s` trên `dependent_planted_feasible-128` và `sparse_recurrence-128`. | Khởi đầu vòng lặp từ `max(min_ii, ResMII, RecMII)` và skip sớm khi `max_out_degree <= max_pe_degree + 1`. | Trung bình đến cao (cắt khoảng `0.90s` fixed overhead ở `II` lớn). | Thấp. |
| 3 | `SB-Stab` không giải thêm case nào qua WP41, WP43, WP52 và cộng đều ~`0.14s` trên `topology_constrained_placement-48`. | Tắt mặc định `SB-Stab` (`enable_stab_sb = False`). | Giảm overhead nhỏ và đơn giản hóa code cần chứng minh. | Rất thấp. |
| 4 | 8 cases timeout 30s trên cả 4 variants (`dense_dependency-64/96/128`, `long_preservation-32/64`, `register_pressure_stress-48/128`, `resource_saturation-64`) và thiếu UNSAT certificate cho `II >= 2`. | Detect sớm `difference_negative_cycle`, nén thêm C3 hoặc dùng incremental SAT qua các mức `II`, và xuất DRAT certificate cho các mức `II` vô nghiệm. | Rất cao (đánh trực tiếp vào phase chiếm 97.4% đến 99.95% runtime). | Cao (cần proof audit lại và bổ sung DRAT verifier). |
| 5 | 3 cases trong manifest V3 (`sparse_recurrence-64` có `RecMII = 64 > 30`; `mixed_architecture-16/96` chứa `difference_negative_cycle` vô nghiệm ở mọi `II >= 1`) bị gán `target_ii = 1/2`. | Chạy static check `RecMII`, `ResMII` và `difference_negative_cycle` khi tạo bộ Holdout V4 mới. | Loại bỏ nhiễu nhãn manifest khi benchmark v3. | Thấp. |

Holdout V3 đã tiêu thụ trong WP52 nên toàn bộ `src/` giữ đóng băng. Mọi cải tiến v3 nếu triển khai về sau bắt buộc phải làm trên nhánh mới và đánh giá trên một tập Holdout V4 mới hoàn toàn.

## Chương 7. Bốn điểm đính chính nhỏ từ audit độc lập WP55

Audit độc lập WP55 xác nhận 0 blocking defects và 0/92 sai lệch ô số liệu trong bảng WP52, đồng thời ghi nhận 4 điểm nhỏ về diễn đạt và làm tròn. Các file WP52 và WP54 gốc vẫn giữ nguyên để không làm lệch 1,462 `SHA256SUMS`; bốn điểm đính chính được tổng hợp tại đây:

| # | Vị trí gốc | Nội dung đính chính |
|---:|---|---|
| 1 | `WP54 §2 mục 2 (dòng 55)` | Con số 9 cases `II >= 2` có `independently_certified_minimum_ii = null` đúng cho từng variant đơn lẻ (`10 = 1 + 9`). Tính trên union cả 4 variants (`11/23` unique cases), có 10 cases `II >= 2` như vậy (thêm `register_pressure_stress-64` do riêng `o6` giải tại `II = 4`). |
| 2 | `WP52 §2.4 (dòng 141)` | Ghi chú `~0.88s` trên `dependent_planted_feasible-128` là chênh lệch inner time so với `o6_sb_twin` (`+0.880s`). Chênh lệch inner time chính xác của `dir_g_lite_v2` so với `o6` là `+0.898291s` (~`0.90s`, khớp WP54 dòng 44), còn chênh lệch wall time là `+0.886384s`. Mọi ô bảng đều chính xác tới 6 chữ số thập phân. |
| 3 | `WP52 §3.2 (dòng 184-185)` | Danh sách `conflicts`/`decisions` ở Bảng 3.2 giữ thứ tự chạy shuffle từ JSON; Bảng 3.3 và Hình 6 đã sort lại theo thứ tự seed `101..505`. |
| 4 | `WP54 §1.2 mục 3 (dòng 28)` | Edge `(10, 15, d = 1)` là inter-iteration edge hướng tiến theo index (không phải back-edge theo index). Chứng minh negative cycle 6 cạnh (`0 <= -5`, UNSAT với mọi `II >= 1`) vẫn hoàn toàn chính xác, và `mixed_architecture-96` có 91 cycle dạng này. |

## Chương 8. Paper blueprint cho Chặng 6 (scope `M_abstract`)

Nếu chốt bản `gv2` để viết paper trong scope `M_abstract`, dàn ý gồm 6 phần: (1) bài toán CGRA modulo scheduling và các lỗi đúng đắn/OOM phát hiện khi reproduce SAT-MapIt (Stage 1-5); (2) model `M_abstract` (`A1`), sufficient finite horizon $H^*$ và ranh giới với physical ISA; (3) O6 threshold preservation, G-Lite v2 (`No-Stab`) và 14 định lý `PROVED` (WP48); (4) preregistered protocol WP51, cgroup v2 `MemoryMax = 8 GiB`, solver randomization audit WP49 và ranh giới `NOT_COMPARABLE` WP50; (5) kết quả trên dev set (WP41, WP43), Holdout V3 (WP52), negative results (`H3`, `H4`, `Aut-SB`, `SB-Stab`, hồi quy `SB-Twin` ở `R = 4`) và `set_phases` sensitivity; (6) threats to validity và hướng v3 trên Holdout V4.

| Claim dự kiến | Mức độ cho phép | Bằng chứng khóa gốc |
|---|---|---|
| Nén `O6` loại bỏ OOM 8 GiB trong `M_abstract` | Được phép | WP43 (0/300 OOM) và WP52 (0/520 OOM, peak `414.22 MiB` / `8,192 MiB`). |
| G-Lite v2 (`No-Stab`) sound và đã validate đầy đủ trong `M_abstract` | Được phép | WP48 (14/14 `PROVED`), WP46 (333/333 witnesses), WP52 (205/205 witnesses, 0 invalid), 79/79 pytest PASS. |
| G-Lite v2 (`No-Stab`) giảm PAR-2 và solved nhiều hơn `o6` trên cả Dev và Holdout V3 | Được phép (kèm trade-off) | WP43 (`55/60`, `3.07s` so với `40/60`, `8.80s`); WP52 (`50/115`, `34.27s` so với `45/115`, `37.54s`), nêu rõ trade-off trên `register_pressure_stress-64` và `II = 128`. |
| `H3`, `H4`, `Aut-SB` và `SB-Stab` không hiệu quả ở quy mô lớn | Được phép (negative results) | WP39, WP40, WP41 (`1-2/8` cho H3/H4, `6/8` cho Aut-SB), WP43 và WP52 (`nostab >= v2`). |
| Vượt `SAT-MapIt Original` / `MonoMap` trên physical ISA hoặc certified global minimum-II | Không được claim | Ngoài scope `M_abstract` (`NOT_COMPARABLE`) và `independently_certified_minimum_ii = null` cho `II >= 2`. |

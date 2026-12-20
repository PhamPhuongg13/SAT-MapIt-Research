# WP54 — Phân tích Khoảng trống Hậu-Holdout và Định hướng Tối ưu hóa v3 (`WP54_POST_HOLDOUT_GAP_AND_OPTIMIZATION_ANALYSIS_VI`)

- **Phạm vi tách biệt tuyệt đối:** Tài liệu này là phân tích kỹ thuật hậu-WP52; **tách riêng hoàn toàn** khỏi các bảng đánh giá chính thức bất biến trong `WP52_HOLDOUT_EVALUATION_REPORT_VI.md`.
- **Trạng thái mã nguồn solver (`src/`):** giữ nguyên **đóng băng 100%** tại `6bf3ffa1e` (`git diff 6bf3ffa1e..HEAD -- src/` rỗng); **không có bất kỳ chỉnh sửa nào trong `src/`** ở giai đoạn WP54.
- **Quy tắc chống rò rỉ dữ liệu (Anti-Leakage Mandate):** V3 Holdout đã bị tiêu thụ một lần duy nhất trong WP52 (`results_wp52_primary.json`, `results_wp52_set_phases.json`). Mọi tối ưu hóa v3 đề xuất dưới đây **bắt buộc phải được đánh giá trên một tập Holdout V4 đóng băng hoàn toàn mới** — tuyệt đối không tinh chỉnh lại trên tập V3.

---

## 1. Phân loại Chế độ Lỗi Thực nghiệm trên V3 Holdout (`460` Nhánh Chính + `60` `set_phases`)

### 1.1. Chế độ `WALL_TIMEOUT` (`185/460` Nhánh Chính, `40/60` `set_phases`)
Trong `460` trial Nhánh Chính, có **`11` ca** từng ít nhất một lần chạm `WALL_TIMEOUT = 30.0s`, chia thành hai nhóm rõ rệt:

1. **`8` ca thất bại trên cả `4` biến thể (`160` trial — nút thắt công thức C1/C2/C3 & tìm kiếm CDCL):**
   - `dense_dependency-64` (`N=64, E=246`, `2x2 mesh`), `dense_dependency-96` (`N=96, E=374`, `3x3 torus`), `dense_dependency-128` (`N=128, E=502`, `4x4 king`): mật độ cạnh `d=0` rất cao (~`3.84–3.92` cạnh/nút) làm phình miền mệnh đề thời gian/kết nối C3 và vùng nhớ tới `414.2227 MiB` trong `30s` mà không hoàn tất ở bất kỳ biến thể nào.
   - `long_preservation-32` (`N=32, E=32`, `2x2 mesh`) và `long_preservation-64` (`N=64, E=64`, `4x4 king`): chuỗi bảo toàn dài vượt ngưỡng tìm kiếm `30s` khi phải đồng thời thỏa C3 và `R=4`.
   - `register_pressure_stress-48` (`N=48, E=96`, `6x6 mesh`, `12` nhóm twin cỡ `4`) và `register_pressure_stress-128` (`N=128, E=256`, `3x3 torus`, `32` nhóm twin cỡ `4`).
   - `resource_saturation-64` (`N=64, E=63`, `6x6 mesh`).
2. **`3` ca `WALL_TIMEOUT` phụ thuộc biến thể (`25` trial — bằng chứng bổ trợ giữa `o6` và G-Lite v2):**
   - `high_fanout-64` (`N=64, E=63`, `3x3 torus`) và `high_fanout-96` (`N=96, E=95`, `4x4 king`): `o6` chạm `WALL_TIMEOUT` (`10/10`) do bùng nổ đẳng cấu sao khi chưa có `SB-Twin` hoặc cấu tạo trực tiếp, trong khi `o6_sb_twin` (`0.847643s` / `6.926446s` inner) và `dir_g_lite_v2*` (`0.037699s–0.039682s` inner) giải `100%`.
   - `register_pressure_stress-64` (`N=64, E=128`, `8x8 torus`, `16` nhóm twin cỡ `4`, `R=4`): **`o6` giải `5/5` ở `II = 4`** (`14.723638s` median inner, `14.879994s` median wall), trong khi `o6_sb_twin`, `dir_g_lite_v2` và `dir_g_lite_v2_nostab` đều hết giờ (`30.06s`).

### 1.2. Chế độ `SEARCH_LIMIT_REACHED` (`80/460` Nhánh Chính, `10/60` `set_phases`)
Cả `4` ca `SEARCH_LIMIT_REACHED` (`4 × 4 × 5 = 80` trial) đều kết thúc rất nhanh (`0.041836s`–`0.346829s` inner) do không có `II <= max_ii` khả thi trong `M_abstract`, nhưng xuất phát từ **`3` nguyên nhân khác nhau**:

1. **`tight_lb_unsat_candidate-128` (`N=128, E=129`, `8x8 torus`, `max_ii=30`):** đúng như dự đoán của `HOLDOUT_FREEZE_MANIFEST.json` (`TRIVIAL_BOUND_UNSAT`, `ResMII = 2`, `RecMII = 128 > max_ii = 30`).
2. **`sparse_recurrence-64` (`N=64, E=64`, `8x8 torus`, `max_ii=30`):** ca lịch sử ngày 16-12; thực tế có chu trình hồi quy `64` nút với `d=1` (`RecMII = 64 > max_ii = 30`), nên mọi `II <= 30` đều bất khả thi, mặc dù `CHALLENGE_SET_MANIFEST_V3.json` gắn `target_ii = 1` và `unsat_evidence = null`.
3. **`mixed_architecture-16` (`N=16, E=26`, `8x8 torus`, `max_ii=30`) & `mixed_architecture-96` (`N=96, E=186`, `8x8 torus`, `max_ii=30`):** kiểm tra trực tiếp đầu vào `inputs/*.json` và `src/cgra_domain_stage6.py` (dòng `96–99`) cho thấy cả hai đồ thị đều chứa đường đi `10 → 11 → 12 → 13 → 14 → 15` toàn cạnh `d=0` (buộc `t_15 >= t_10 + 5`) cùng cạnh ngược `(10, 15, d=1)` (buộc `t_15 + II·1 - t_10 <= II`, tức `t_15 <= t_10`). Hệ bất đẳng thức chênh lệch suy ra `0 <= -5`, tạo ra **`difference_negative_cycle` gồm `6` cạnh cho MỌI `II >= 1`**. Hệ quả là hai ca này **UNSAT về mặt cấu trúc trong `M_abstract` tại mọi `II`** (`sat_calls = 0` trong nhánh `set_phases`), dù manifest ghi `target_ii = 1` / `2` và `unsat_evidence = null`.

### 1.3. `RA_TIMEOUT` (`0/520`) và `OOM` (`0/520`)
- **`RA_TIMEOUT` = `0/520`:** với cấu hình `R = 4` và `ra_timeout = 2.0s`, `register_allocator_verified.py` chưa bao giờ là nút thắt gây timeout trên tập V3; nút thắt nằm ở pha tìm kiếm mapping SAT trước hoặc cùng RA.
- **`OOM` = `0/520`:** đỉnh bộ nhớ cgroup v2 cao nhất đo được trên toàn chiến dịch là **`414.2227 MiB`** (`dense_dependency-128` trên `o6_sb_twin`), chỉ bằng `~5.06%` giới hạn `8,192 MiB` (`MemoryMax=8G`); trung vị toàn Nhánh Chính chỉ `30.3633 MiB`.

### 1.4. Phân rã thành phần G-Lite v2 (`pure_star`, `SB-Twin`, `SB-Stab`, `fanout_lb_v2`)
1. **Nhánh nhanh `pure_star_construct` (`src/cgra_direction_g_selective.py` dòng `332–344`):**
   - Chiến thắng rõ rệt nhất của G-Lite v2: trên `high_fanout-64` (`II=16`) và `high_fanout-96` (`II=12`), `dir_g_lite_v2` giải trong `0.037699s` và `0.039528s` inner, nhanh hơn **`22.5×`** và **`175.2×`** so với `o6_sb_twin` (`0.847643s` và `6.926446s`), đồng thời loại bỏ hoàn toàn `WALL_TIMEOUT` của `o6`.
2. **Hồi quy `SB-Twin` khi có nhiều nhóm twin dưới áp lực thanh ghi (`R = 4`):**
   - Trên đồ thị có ít nhóm twin kích thước lớn như `long_preservation-16` (`twin_group_sizes = [4, 8, 4]`), `SB-Twin` giúp `o6_sb_twin` (`0.650567s`) nhanh hơn `o6` (`3.725441s`) khoảng `5.7×`.
   - Ngược lại, khi xuất hiện **nhiều nhóm twin độc lập cỡ `4` đồng thời** dưới áp lực thanh ghi `R = 4` (`register_pressure_stress-32`: `8` nhóm cỡ `4`; `register_pressure_stress-64`: `16` nhóm cỡ `4`), ràng buộc thứ tự bậc thang (ladder) đồng loạt trên cả `8`–`16` nhóm làm thu hẹp bậc tự do chọn hoán vị đặt/thời gian phù hợp với `C3` + `RA`: `o6` mất `0.183132s` ở `-32` (so với `0.592718s–0.595740s` của `SB-Twin`) và giải được `-64` trong `14.723638s`, trong khi `3` biến thể bật `SB-Twin` đều hết giờ `30s`.
3. **Chi phí ròng của `SB-Stab` (`dir_g_lite_v2` vs `dir_g_lite_v2_nostab`):**
   - `SB-Stab` không giải thêm được bất kỳ ca nào (`50/115` vs `50/115`, `10/23` vs `10/23`), làm tăng nhẹ PAR-2 (`34.280492s` vs `34.273305s`, `+0.007187s`) và tăng độ trễ trên các ca đã kích hoạt kiểm tra/cắt quỹ đạo như `resource_saturation-16` (`0.186853s` vs `0.125154s`) và `topology_constrained_placement-48` (`2.604235s` vs `2.492314s`).
4. **Chi phí vòng lặp Python của `certified_fanout_lower_bound_v2` tại `II` lớn:**
   - Hàm `certified_fanout_lower_bound_v2` (`src/cgra_direction_g_selective.py` dòng `185–210`) lặp tuần tự từng `II = min_ii..max_ii` và gọi `tight_offset_time_domains` (`Bellman-Ford` + `Johnson APSP` bằng Python thuần) ở mỗi bước `II`. Khi `II` tối thiểu thực tế lớn (`128`), chi phí tiền xử lý này bộc lộ rõ:
     - `dependent_planted_feasible-128` (`II=128`): `dir_g_lite_v2` mất `1.610069s` inner so với `o6` `0.711778s` (`+0.898291s`, gấp `2.26×`).
     - `sparse_recurrence-128` (`II=128`): `dir_g_lite_v2` mất `1.106035s` inner so với `o6` `0.238951s` (`+0.867084s`, gấp `4.63×`).
     - `tight_lb_unsat_candidate-128` (`max_ii=30`): `dir_g_lite_v2` mất `0.258068s` inner so với `o6` `0.066357s` (`+0.191711s`, gấp `3.89×`).

---

## 2. Khoảng trống Lý thuyết, Mô hình hóa và Mức độ Sẵn sàng Công bố

1. **Ranh giới `M_abstract` vs Physical ISA (`H-01`):**
   - Toàn bộ chứng minh `14/14 PROVED` (WP48) và `205/205` witness kiểm định của WP52 chỉ áp dụng cho mô hình trừu tượng `M_abstract` (`A1`: độ trễ `1`, không gắn opcode/constants/live-in/out, không ghim lệnh nhánh `beq` ở `II - 1`, không sinh hợp ngữ đích đơn/prologue/epilogue và không định tuyến multi-hop). Do đó, bài báo hoặc giữ nguyên tuyên bố trong phạm vi `M_abstract`, hoặc phải bổ sung tầng refinement/kiểm chứng Physical ISA riêng.
2. **Khoảng trống giữa `verified_feasible_ii` và Chứng chỉ Tối ưu Toàn cục (`independently_certified_minimum_ii`):**
   - Ngoại trừ `resource_saturation-16` (`II = 1`, `independently_certified_minimum_ii = 1`), toàn bộ `9` ca giải được còn lại (`II >= 2`) đều có `independently_certified_minimum_ii = null` vì solver chưa xuất chứng chỉ UNSAT/DRAT độc lập cho mọi `II < verified_feasible_ii`.
3. **Khoảng trống đối chiếu với `MonoMap` và `SAT-MapIt-Lite` (`WP50`):**
   - Như đã chốt tại `WP50_MATCHED_BASELINES_AND_PRIOR_ART_VI.md`, `SAT-MapIt Original` là `NOT_COMPARABLE` (do khác hợp đồng ISA/PC/RA), còn `MonoMap` (DATE 2025, mô hình MRRG cho phép đọc thanh ghi lân cận) và `SAT-MapIt-Lite` (không làm RA/codegen) chưa được chạy quy chuẩn trên cùng hợp đồng `M_abstract`.
4. **Lỗi siêu dữ liệu nhãn khả thi trong `CHALLENGE_SET_MANIFEST_V3.json`:**
   - Phát hiện `3` ca bất khả thi ở `max_ii = 30` nhưng thiếu nhãn `unsat_evidence` trong manifest V3: `sparse_recurrence-64` (`target_ii=1 < RecMII=64`) và hai ca `mixed_architecture-16/96` (`target_ii=1/2`, mang chu trình âm `difference_negative_cycle` khiến hệ bất khả thi ở mọi `II >= 1` trong `M_abstract`). Khi thiết kế bộ V4, cần kiểm tra `RecMII` và `tight_offset_time_domains` trước khi đóng băng manifest để phân loại rõ tập khả thi vs tập UNSAT.

---

## 3. Lộ trình Tối ưu hóa v3 Ưu tiên (Xếp hạng Impact / Risk)

Toàn bộ hướng tối ưu hóa dưới đây **chỉ được phép phát triển trên nhánh hậu-WP55** (sau khi khóa `SHA256SUMS` cho WP52–WP55) và **bắt buộc đánh giá trên một tập Holdout V4 đóng băng hoàn toàn mới**:

| Thứ tự | Hạng mục tối ưu hóa v3 | Cơ chế kỹ thuật | Impact kỳ vọng | Risk chứng minh / đúng đắn |
|---:|---|---|---|---|
| **1** | **Điều phối `SB-Twin` có ngưỡng / Portfolio thời gian-cắt `{o6, dir_g_lite_v2}`** | Tắt hoặc giới hạn `SB-Twin` khi số nhóm twin lớn (`len(twin_groups) >= 6`) kết hợp mật độ cạnh/áp lực thanh ghi `R <= 4`, hoặc phân bổ ngân sách `o6` song song/luân phiên với `dir_g_lite_v2`. | **Cao:** khôi phục giải `register_pressure_stress-64` (`+1` ca trên V3) và tăng tốc `~3.2×` trên `-32` mà vẫn giữ `100%` thắng lợi trên `high_fanout`. | **Thấp–Trung bình:** bỏ bớt symmetry breaking luôn giữ nguyên tính đúng đắn (`soundness`) của `M_abstract`. |
| **2** | **Khởi đầu `certified_fanout_lower_bound_v2` từ `max(min_ii, ResMII, RecMII)` & bỏ qua sớm khi `max_out_degree <= max_pe_degree + 1`** | Dùng ngưỡng `RecMII` / `ResMII` và kiểm tra bậc ra cực đại toàn cục trước vòng lặp `II`, tránh gọi `tight_offset_time_domains` (`Bellman-Ford` + `APSP`) hàng trăm lần ở `II` nhỏ hơn `RecMII`. | **Trung bình–Cao:** giảm `~0.87s–0.90s` chi phí cố định ở các ca `II = 128` (`dependent_planted_feasible-128`, `sparse_recurrence-128`), cải thiện `paired_inner_speedup_median` vs `o6`. | **Thấp:** nếu `ResMII` và `RecMII` được chứng minh là cận dưới hợp lệ trong `M_abstract`, bỏ qua `II < max(ResMII, RecMII)` giữ nguyên tính đúng đắn. |
| **3** | **Loại bỏ mặc định `SB-Stab` (`enable_stab_sb=False`)** | Chuyển cấu hình mặc định G-Lite sang `nostab` theo bằng chứng nhất quán trên WP41, WP43 và WP52. | **Trung bình (chi phí/độ sạch):** giảm PAR-2 nhẹ và loại bỏ hoàn toàn mã/chi phí tìm tự đẳng cấu định tâm (stabilizer orbits). | **Thấp:** không ảnh hưởng completeness; đơn giản hóa cơ sở mã cần chứng minh. |
| **4** | **Kiểm tra sớm `difference_negative_cycle` + SAT gia tăng (Incremental CNF) & Xuất chứng chỉ DRAT/UNSAT** | Phát hiện chu trình âm ở `II` tổng quát trước vòng tìm kiếm; tái sử dụng mệnh đề giữa các `II` liên tiếp (hoặc nén C3 cho `dense_dependency` / `long_preservation`) và xuất chứng chỉ DRAT/UNSAT cho các `II < verified_feasible_ii`. | **Cao (dài hạn):** giải quyết nhóm `WALL_TIMEOUT` (`dense_dependency`, `long_preservation`) và nâng `independently_certified_minimum_ii` từ `null` lên có chứng chỉ. | **Cao:** đòi hỏi kiểm chứng lại hoàn toàn bởi proof auditor + kiểm định DRAT độc lập trước khi đóng băng V4. |
| **5** | **Làm sạch & Phân tầng Bộ Benchmark V4 (V4 Manifest Hygiene)** | Chạy bộ kiểm định cấu trúc tĩnh (`RecMII`, `ResMII`, `difference_negative_cycle`) khi sinh V4 để không gán nhầm `target_ii` khả thi cho các ca UNSAT cấu trúc; tách rõ đường đánh giá cho ca khả thi vs ca kiểm tra cận UNSAT. | **Trung bình (chất lượng khoa học):** loại bỏ nhiễu `SEARCH_LIMIT_REACHED` do lỗi nhãn manifest khi đánh giá trên V4. | **Thấp:** thuần túy ở khâu sinh bộ benchmark V4 mới, không đụng vào V3 hay `src/`. |

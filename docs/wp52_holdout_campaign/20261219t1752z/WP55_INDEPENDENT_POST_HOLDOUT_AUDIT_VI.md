# WP55 — Kiểm toán Độc lập Hậu-Holdout (`WP55_INDEPENDENT_POST_HOLDOUT_AUDIT_VI`)

- **Nhánh được kiểm toán:** `agy/wp52-54-holdout-20261220` (`HEAD` thực thi: `e3e519c14b6e56de2054c8f6f5a6c4ed07a6d8ac`, tách từ mốc khóa tiền-holdout `702c07e796fdcd8289ad5a576fb761c2416b5eb3`)
- **Commit đóng băng mã nguồn `src/` cơ sở:** `6bf3ffa1e` (`6bf3ffa1e502de16b8f096087a986f30c27d8710`)
- **Thư mục chiến dịch:** `docs/wp52_holdout_campaign/20261219t1752z/`
- **Vai trò thực hiện:** Kiểm toán viên độc lập chỉ đọc (Independent Read-Only Auditor, subagent `da646e44-b2f6-4d81-b3ab-a1b1444d6701`), đối chiếu trực tiếp trạng thái Git, tệp JSON/JSONL thô, đầu vào manifest, trình kiểm định độc lập và mã nguồn `src/` đóng băng.
- **Ngày kiểm toán:** `2026-12-20`
- **Phán quyết tổng thể:** **`APPROVED_POST_HOLDOUT_EVIDENCE` / `READY_FOR_PAPER_DRAFTING_M_ABSTRACT_SCOPE`**

---

## 1. Bảng tổng hợp 10 tiêu chí kiểm toán hậu-Holdout (Scorecard)

| # | Tiêu chí kiểm toán | Kết quả | Bằng chứng xác minh độc lập |
|---:|---|---|---|
| 1 | Đóng băng mã nguồn `src/` & vệ sinh nhánh Git | **PASS** | `git diff 6bf3ffa1e..HEAD -- src/` trả về `0` dòng; `agy/wp48-53-consolidation-20261217` giữ nguyên tại `702c07e79` (`118/118` `SHA256SUMS` WP48–WP53 vẫn OK); `main` tại `/Users/vuphuongpham/Desktop/SAT-MapIt-Research` (`9deabd3a4`) bất biến; không `git push`. |
| 2 | Tuân thủ giao thức WP51 & khóa manifest V3 | **PASS** | `manifest_sha256` (`132ccb5e...`), `holdout_sha256` (`ff8346e8...`), `23/23` `input_sha256` khớp 100%; đủ `460` trial Nhánh Chính (`23 × 4 × 5`, `R=4`, `30s`/`2s`, PAR-2 `60s`) và `60` trial Nhánh `set_phases` (`6 × 2 × 5`, seed `101..505`), khớp hoàn toàn với `520` dòng `raw_trials.jsonl`. |
| 3 | Cô lập Linux cgroup v2 & vòng đời VM `cgra` | **PASS** | `wp52_linux_cgroup_proof.json` đạt `preflight_passed = true` (`64 MiB → 1 MiB`: `70,066,176 → 4,034,560` bytes, `memory_max_bytes = 8589934592`, `cpus_allowed_list = "0"`); `520/520` trial có scope riêng, `cgroup_isolated = true`, `cgroup_worker_membership_verified = true`, `MemoryMax = 8 GiB`; `VM_SHUTDOWN_REPORT_WP52.md` xác nhận `gcloud` **`TERMINATED`** (uptime `2h 39m 58s < 5.5h`). |
| 4 | Đối khớp số liệu WP52 (Báo cáo vs JSON thô) | **PASS** *(1 ghi chú làm tròn nhỏ)* | Đối soát từng ô bằng script trên toàn bộ Bảng `2.1`, `2.2`, `2.3` (`40` hàng), `2.4` (`92` ô), `2.5`, `3.1`, `3.2`, `3.3` và Mục `4` giả thuyết: **`0` sai lệch ô số liệu** so với `results_wp52_primary.json` và `results_wp52_set_phases.json`. |
| 5 | Kỷ luật witness & chứng chỉ tối ưu II | **PASS** | `independently_certified_minimum_ii` khác `null` ở đúng `20/520` trial (`resource_saturation-16`, `II = 1`) và `null` trên toàn bộ `500/520` trial còn lại; `solver_seed_applied = false` trên `460/460` Nhánh Chính và `true` trên `60/60` `set_phases`; `205/205` witness tái kiểm định hợp lệ (`0` invalid). |
| 6 | Độ chính xác số liệu & tính khoa học của WP54 | **PASS** *(1 ghi chú đếm + 1 thuật ngữ)* | Toàn bộ số lỗi (`185` `WALL_TIMEOUT`, `80` `SEARCH_LIMIT_REACHED`, `0` `OOM`, `0` `RA_TIMEOUT`, đỉnh `414.2227 MiB`), mật độ cạnh `dense_dependency`, nhóm twin `register_pressure_stress`, tốc độ `high_fanout` (`22.5×`/`175.2×`), overhead `fanout_lb_v2` tại `II=128`, chứng minh `difference_negative_cycle` cho `mixed_architecture-16/96` và nguyên tắc chống rò rỉ V4 đều được xác minh trực tiếp. |
| 7 | Chống cherry-picking & trung thực kết quả âm | **PASS** | Giữ nguyên toàn bộ `460` trial trong mẫu số; tách tuyệt đối `60` trial `set_phases` khỏi bảng PAR-2 chính; tuân thủ ranh giới `M_abstract` vs Physical ISA; công khai đầy đủ hồi quy `SB-Twin` trên `register_pressure_stress-64`, `SB-Stab` không có lợi ích ròng, overhead `fanout_lb_v2` tại `II=128` và `8` ca timeout đồng loạt. |
| 8 | Độ tin cậy mã kiểm định `verify_wp52_evidence.py` | **PASS** | `0` import `src.*`; không tin đường dẫn thô từ VM; tự băm `witness.json`, dựng `ProblemSpec` từ `inputs/*.json` và gọi trực tiếp `strict_ra_validator` + `stage6_validator`; tự tính lại toàn bộ bảng tổng hợp từ dữ liệu thô. |
| 9 | Bộ kiểm thử hồi quy cục bộ (`pytest`) | **PASS** | Toàn bộ bộ hồi quy `tests/minimum_ii/test_mr_*.py` (`18` mô-đun gồm WP16–WP48 + WP52 runner & verifier) đạt **`74 passed in 126.82s`**, `0` failed, `0` skipped. |
| 10 | Khóa toàn vẹn & Trạng thái sẵn sàng công bố | **PASS** | **`APPROVED_POST_HOLDOUT_EVIDENCE`** / **`READY_FOR_PAPER_DRAFTING_M_ABSTRACT_SCOPE`** (giữ rõ phạm vi `M_abstract`, `verified_feasible_ii` và quy tắc V4). |

---

## 2. Chi tiết bằng chứng xác minh theo từng tiêu chí

### Tiêu chí 1 — Đóng băng mã nguồn `src/` & vệ sinh nhánh Git (`PASS`)
- `git diff 6bf3ffa1e..HEAD -- src/` trả về đầu ra rỗng (`0` dòng thay đổi).
- `git merge-base agy/wp52-54-holdout-20261220 agy/wp48-53-consolidation-20261217` bằng `702c07e796fdcd8289ad5a576fb761c2416b5eb3`; nhánh `agy/wp48-53-consolidation-20261217` vẫn dừng ở `702c07e79`.
- Bộ `SHA256SUMS` tiền-holdout tại `docs/wp48_scientific_campaign/20261217t1415z/SHA256SUMS` tiếp tục kiểm chứng **`118/118 OK`**.
- Kho gốc `/Users/vuphuongpham/Desktop/SAT-MapIt-Research` giữ nguyên nhánh `main` tại `9deabd3a4` (các tệp bẩn lịch sử `M src/cgra_original.py`, `?? SAT-MapIt.pdf`, `?? docs/05_paper_reproduction/` có dấu thời gian 01–11/12/2026, hoàn toàn trước WP52–WP54); không chạy `git merge` hay `git push`.

### Tiêu chí 2 — Tuân thủ giao thức WP51 & khóa manifest V3 (`PASS`)
- `HOLDOUT_FREEZE_MANIFEST.json`: SHA-256 `132ccb5edcd9356d8a2a7c8a44414c79eca0add8944962c76f4e5beb90af3d7d`, `holdout_sha256`: `ff8346e8b7edd6be483d6cb0ace5362d619fa5f8a22e51a97bde856ff12d0592` — khớp 100% trong `campaign_meta.json`, `results_wp52_primary.json`, `results_wp52_set_phases.json`.
- Khớp `23/23` `input_sha256`, `canonical_fingerprint`, đồ thị, kiến trúc và `max_ii = max(30, target_ii)`.
- Nhánh Chính (`track = "primary"`, `smoke_dev = false`): `23 × 4 × 5 = 460` trial (`o6`, `o6_sb_twin`, `dir_g_lite_v2`, `dir_g_lite_v2_nostab`), `R = 4`, `wall_timeout_s = 30.0`, `ra_timeout_s = 2.0`, `par2_penalty_s = 60.0`.
- Nhánh Phụ (`track = "set_phases"`, `smoke_dev = false`, `par2_penalty_s = null`): đúng `6` ca khó khóa tiền nghiệm (`dense_dependency-64`, `long_preservation-64`, `mixed_architecture-96`, `register_pressure_stress-64`, `resource_saturation-64`, `topology_constrained_placement-48`) × `2` biến thể (`dir_g_lite_v2`, `dir_g_lite_v2_nostab`) × `5` seed (`101, 202, 303, 404, 505`) = `60` trial.
- `raw_trials.jsonl` có đúng `520` bản ghi duy nhất (`460 + 60`), đồng nhất 100% với hai tệp kết quả JSON.

### Tiêu chí 3 — Cô lập Linux cgroup v2 & vòng đời VM `cgra` (`PASS`)
- `wp52_linux_cgroup_proof.json` (`2026-12-19T17:54:25.478086+00:00`): `preflight_passed = true`, `outer_scope_check.cpus_allowed_list = "0"`, `memory_max_bytes = 8589934592`; phép thử High (`64 MiB`) → Low (`1 MiB`) ghi nhận hai scope phân biệt (`satmapit-trial-1632-38009e50ee.scope` vs `satmapit-trial-1632-8a74a01d2c.scope`) và đỉnh bộ nhớ giảm từ `70,066,176` bytes (`66.8203 MiB`) xuống `4,034,560` bytes (`3.8477 MiB`).
- Toàn bộ `520/520` trial ghi nhận `520` scope duy nhất, `cgroup_isolated = true`, `cgroup_worker_membership_verified = true`, `cgroup_memory_max_bytes = 8589934592` và `outer_memory_max_bytes = 8589934592`.
- Dấu thời gian chạy thực tế trong `raw_trials.jsonl`: từ `2026-12-19T17:54:26.114045+00:00` tới `2026-12-19T19:53:40.618078+00:00` (`7,154s` ≈ `119m 14s`).
- `VM_SHUTDOWN_REPORT_WP52.md` lưu nguyên văn đầu ra `gcloud compute instances describe cgra` xác nhận `id: '3830561019432142323'`, `machineType: c4-highcpu-8`, **`status: TERMINATED`**, tổng uptime `9,597.663s` = **`2h 39m 58s`** (dưới trần `5.5h` / `19,800s`).

### Tiêu chí 4 — Đối khớp số liệu WP52 (Báo cáo vs JSON thô) (`PASS`)
- Đối soát tự động toàn bộ các bảng trong `WP52_HOLDOUT_EVALUATION_REPORT_VI.md` (`220` dòng):
  - Bảng `2.1` (`N = 23`, `4` biến thể): khớp 100% (`o6` `45/115` / `37.544136s`, `o6_sb_twin` `50/115` / `34.527330s`, `dir_g_lite_v2` `50/115` / `34.280492s`, `dir_g_lite_v2_nostab` `50/115` / `34.273305s`; cgroup toàn cục trung vị `30.3633 MiB`, cực đại `414.2227 MiB`; hợp portfolio `{o6, dir_g_lite_v2}` = `11/23`).
  - Bảng `2.2` (`18` mới vs `5` lịch sử 16-12): khớp 100% (`8/8` hàng).
  - Bảng `2.3` (`10` họ cấu trúc × `4` biến thể = `40` hàng): khớp 100%.
  - Bảng `2.4` (`23` ca × `4` biến thể = `92` ô): **`0/92` sai lệch ô số liệu**.
  - Bảng `2.5` (phân loại trạng thái `460` trial): khớp 100% (`195` `PROVEN_FEASIBLE`, `185` `WALL_TIMEOUT`, `80` `SEARCH_LIMIT_REACHED`, `0` ở mọi loại lỗi khác).
  - Bảng `3.1`, `3.2`, `3.3` (`60` trial `set_phases`) và Mục `4` (`H_primary_1`, `H_primary_2`, `H_secondary_set_phases`): khớp 100% với `results_wp52_set_phases.json` và `hypotheses_metrics`.

### Tiêu chí 5 — Kỷ luật witness & chứng chỉ tối ưu II (`PASS`)
- `independently_certified_minimum_ii` chỉ khác `null` ở đúng **`20/520`** trial (`resource_saturation-16`, `II = 1`, kèm chuỗi chứng minh `validated feasible II=1 and positive-II domain lower bound`); toàn bộ **`500/520`** trial còn lại (bao gồm tất cả `185` trial khả thi có `II >= 2` và `315` trial chưa giải) đều giữ `independently_certified_minimum_ii = null`.
- `solver_seed_applied = false` (`phase_seeding_mode = null`) trên `460/460` trial Nhánh Chính; `solver_seed_applied = true` (`phase_seeding_mode = "pysat_set_phases"`) trên `60/60` trial Nhánh Phụ.
- Chạy độc lập `scripts/verify_wp52_evidence.py --campaign-dir docs/wp52_holdout_campaign/20261219t1752z`:
  `[WP52-VERIFY] PASS | primary=460 set_phases=60 revalidated_witnesses=205/205 invalid_witnesses=0 errors=0`.

### Tiêu chí 6 & 7 — Độ chính xác WP54, chống cherry-picking & trung thực kết quả âm (`PASS`)
- Toàn bộ thống kê lỗi, mật độ cạnh `d=0` của `dense_dependency` (`3.84–3.92` cạnh/nút), kích thước nhóm twin (`[4, 8, 4]` ở `long_preservation-16`; `8/12/16/32` nhóm cỡ `4` ở `register_pressure_stress`), tốc độ nhánh `pure_star_construct` (`22.5×` ở `-64`, `175.2×` ở `-96`), dòng mã nguồn tham chiếu (`src/cgra_direction_g_selective.py` dòng `185–210` & `332–344`; `src/cgra_domain_stage6.py` dòng `96–99`), overhead `certified_fanout_lower_bound_v2` tại `II = 128` (`+0.898291s` / `2.26×`, `+0.867084s` / `4.63×`), và bằng chứng `difference_negative_cycle` 6 cạnh cho `mixed_architecture-16/96` (`UNSAT` tại mọi `II >= 1` trong `M_abstract`, `sat_calls = 0`) đều đã được kiểm chứng trực tiếp từ đầu vào và hàm nguồn đóng băng.
- Không có dấu hiệu loại bỏ timeout, gộp kênh `set_phases`, hay thổi phồng vượt khỏi `M_abstract`. Mọi kết quả âm đều được công khai trung thực và quy tắc bắt buộc dùng tập **Holdout V4 mới** cho mọi tối ưu hóa v3 được ghi rõ.

### Tiêu chí 8 & 9 — Độ tin cậy `verify_wp52_evidence.py` & kiểm thử hồi quy (`PASS`)
- Kiểm tra toàn bộ `1,139` dòng của `scripts/verify_wp52_evidence.py`: `0` lệnh import từ `src.*`; chỉ dùng thư viện chuẩn và hai trình kiểm định độc lập (`strict_ra_validator.py`, `stage6_validator.py`); tự giải đường dẫn tương đối theo `--campaign-dir`, băm lại `witness.json`, kiểm định từng witness độc lập và tính lại toàn bộ cấu trúc tổng hợp.
- Chạy đầy đủ bộ kiểm thử hồi quy (không sửa test):
  ```bash
  /Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python -m pytest -q -p no:cacheprovider tests/minimum_ii/test_mr_*.py
  # Result: 74 passed in 126.82s (0 failed, 0 skipped)
  ```

---

## 3. Các ghi nhận nhỏ phi chặn (Non-Blocking Observations)

Các điểm nhỏ dưới đây được ghi nhận trung thực để hoàn thiện văn phong khi biên tập bài báo, **không** làm ảnh hưởng đến tính đúng đắn của dữ liệu WP52 hay phán quyết kiểm toán (và không chỉnh sửa lại báo cáo WP52/WP54 đã đóng băng):

1. **WP54 §2 mục 2 (dòng 55) — `9` vs `10` ca giải được có `II >= 2`:** Con số `9` đúng trên từng biến thể đơn lẻ (`dir_g_lite_v2`, `dir_g_lite_v2_nostab`, `o6_sb_twin` giải `10` ca = `1` ca `II=1` + `9` ca `II>=2`), còn xét trên hợp cả `4` biến thể (`11/23` ca duy nhất) thì có **`10`** ca giải được có `II >= 2` và `independently_certified_minimum_ii = null` (ca thứ `10` là `register_pressure_stress-64` do riêng `o6` giải ở `II = 4`).
2. **WP52 §2.4 (dòng 141) — làm tròn nhỏ trong chú thích (`~0.88s` so với `o6`):** Trên `dependent_planted_feasible-128`, chênh lệch inner chính xác `dir_g_lite_v2 - o6` là `+0.898291s` (~`0.90s`, đã ghi chính xác tại WP54 dòng 44), chênh lệch wall so với `o6` là `+0.886384s` (~`0.89s`), còn `+0.880357s` (~`0.88s`) là chênh lệch inner so với `o6_sb_twin`. Toàn bộ ô số trong bảng đều chính xác tới `6` chữ số thập phân.
3. **WP52 §3.2 (dòng 184–185) — thứ tự danh sách `conflicts`/`decisions`:** Bảng `3.2` giữ nguyên thứ tự thực thi từ `results_wp52_set_phases.json` thay vì sắp theo seed `101..505` (Bảng `3.3` ngay bên dưới đã liệt kê cùng dữ liệu theo thứ tự seed `101..505`).
4. **WP54 §1.2 mục 3 (dòng 28) — sắc thái thuật ngữ:** Gọi `(10, 15, d=1)` là "cạnh ngược" mang tính mô tả lỏng theo chỉ số (thực chất là cạnh liên-vòng lặp hướng tiến theo chỉ số `10 -> 15` với `d = 1`, sinh ràng buộc cận trên độ trễ `t_15 + II·1 - t_10 <= II` tạo chu trình trọng số âm trong đồ thị chênh lệch). Chứng minh toán học (`0 <= -5`, chu trình âm `6` cạnh `difference_negative_cycle`, UNSAT với mọi `II >= 1` trong `M_abstract`) hoàn toàn chính xác; đồng thời `mixed_architecture-96` chứa `91` chu trình loại này (`0..5` tới `90..95`, Bellman-Ford trả về `90..95` trên `-96` và `10..15` trên `-16`).

---

## 4. Phán quyết cuối cùng & Giới hạn phạm vi bắt buộc khi viết bài báo

- **Phán quyết kiểm toán WP55:** **`APPROVED_POST_HOLDOUT_EVIDENCE`** và **`READY_FOR_PAPER_DRAFTING_M_ABSTRACT_SCOPE`**.
- **Số lỗi chặn (Blocking Defects):** **`0`**.
- **Ba giới hạn phạm vi bắt buộc phải giữ trung thực trong bản thảo bài báo:**
  1. **Phạm vi mô hình (`M_abstract` / `A1`):** Toàn bộ chứng minh (`14/14 PROVED` ở WP48) và `205/205` witness kiểm định của WP52 áp dụng nghiêm ngặt cho `M_abstract` (`A1`, `R = 4`), không tuyên bố chứng nhận Physical ISA, sinh hợp ngữ, ghim `beq` ở `II - 1` hay định tuyến multi-hop (`H-01`).
  2. **Khả thi vs Tối ưu toàn cục:** Chỉ duy nhất `resource_saturation-16` (`II = 1`) có `independently_certified_minimum_ii = 1`; toàn bộ `10` ca giải được còn lại (`II >= 2`) báo cáo theo **`verified_feasible_ii`** (`independently_certified_minimum_ii = null`) do chưa có chứng chỉ UNSAT/DRAT độc lập cho các `II` nhỏ hơn.
  3. **Prior art & Vệ sinh Holdout V4:** Đối chiếu ngang hàng trên cùng `M_abstract` với `MonoMap` và `SAT-MapIt-Lite` là hướng mở rộng tương lai (`SAT-MapIt Original` giữ nhãn `NOT_COMPARABLE`); tập **Holdout V3 đã tiêu thụ hoàn toàn** — mọi tối ưu hóa v3 đề xuất tại WP54 nếu triển khai về sau bắt buộc phải đánh giá trên một tập **Holdout V4 đóng băng hoàn toàn mới**.

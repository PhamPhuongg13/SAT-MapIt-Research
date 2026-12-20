# WP52 — Báo cáo Đánh giá Chính thức Tập Holdout V3 Đóng băng (`WP52_HOLDOUT_EVALUATION_REPORT_VI`)

- **Gói công việc:** `WP52` (bằng chứng bất biến chính thức theo giao thức đăng ký trước WP51)
- **Giao thức khóa trước:** `docs/wp48_scientific_campaign/20261217t1415z/WP51_PREREGISTERED_EVALUATION_PROTOCOL_VI.md`
- **Tài liệu nguồn bất biến:** `results_wp52_primary.json`, `results_wp52_set_phases.json`, `raw_trials.jsonl`, `wp52_linux_cgroup_proof.json`, `campaign_meta.json`, `VM_SHUTDOWN_REPORT_WP52.md`
- **Thư mục chiến dịch:** `docs/wp52_holdout_campaign/20261219t1752z/`

---

## 1. Nguồn gốc mã nguồn, Toàn vẹn Manifest & Bằng chứng Cô lập Linux cgroup v2

### 1.1. Neo mã nguồn và tính toàn vẹn đầu vào
- **Nhánh & Commit thực thi (`git_head`):** `agy/wp52-54-holdout-20261220` tại `e3e519c14b6e56de2054c8f6f5a6c4ed07a6d8ac` (tách từ cam kết khóa trước holdout `702c07e796fdcd8289ad5a576fb761c2416b5eb3`).
- **Đóng băng tuyệt đối `src/`:** toàn bộ mã nguồn solver `src/` được giữ bất biến hoàn toàn tại `6bf3ffa1e` (`git diff 6bf3ffa1e..HEAD -- src/` trả về rỗng, `0` dòng thay đổi).
- **Manifest Holdout V3:**
  - `HOLDOUT_FREEZE_MANIFEST.json` (`manifest_sha256`): `132ccb5edcd9356d8a2a7c8a44414c79eca0add8944962c76f4e5beb90af3d7d`.
  - `holdout_sha256`: `ff8346e8b7edd6be483d6cb0ace5362d619fa5f8a22e51a97bde856ff12d0592`.
  - Số ca holdout xác minh `input_sha256` khớp `100%`: **`23/23`** (`10` họ cấu trúc trong `CHALLENGE_SET_MANIFEST_V3.json`).

### 1.2. Môi trường thực thi GCP VM `cgra`, Cô lập cgroup v2 và Kiểm định độc lập
- **Phần cứng & phần mềm thực thi:** GCP VM `cgra` (Instance ID: `3830561019432142323`, project `project-91efc1a9-daf9-4db1-89e`, zone `us-central1-b`, machine `c4-highcpu-8`, `8` vCPU `x86_64`), Linux `6.8.0-1077-gcp`, Python `3.10.12`, `python-sat==1.9.dev27`. Mọi trial đều được gắn đơn nhân `taskset -c 0` và bọc bởi `systemd-run --user --scope` với `MemoryMax=8G` (`8589934592` bytes).
- **Preflight cgroup v2 (`wp52_linux_cgroup_proof.json`, `2026-12-19T17:54:25.478086+00:00`):**
  - `preflight_passed = true`, `outer_scope_check.cpus_allowed_list = "0"`, `memory_max_bytes = 8589934592`.
  - Kiểm chứng 2 tiến trình High (`64 MiB`) → Low (`1 MiB`) qua `cgra_repro_runner`: `high_trial.cgroup_peak_bytes = 70066176` (`66.82 MiB`), `low_trial.cgroup_peak_bytes = 4034560` (`3.85 MiB`), `high_trial.cgroup_identity != low_trial.cgroup_identity`, cả hai đạt `cgroup_isolated = true` và `cgroup_worker_membership_verified = true`.
- **Toàn vẹn chiến dịch & tắt máy VM:**
  - Chiến dịch chạy từ `2026-12-19T17:54:26Z` tới `2026-12-19T19:53:40Z` (`CAMPAIGN_EXIT_CODE = 0`, `520/520` trial trong `raw_trials.jsonl`).
  - Toàn bộ **`520/520`** trial (`460` Nhánh Chính + `60` Nhánh `set_phases`) xác nhận `cgroup_isolated = true`, `cgroup_worker_membership_verified = true`, và `cgroup_memory_max_bytes = 8589934592`.
  - Kiểm định lại độc lập cục bộ (`scripts/verify_wp52_evidence.py`, không gọi solver): **`205/205`** witness `PROVEN_FEASIBLE` (`195` Nhánh Chính + `10` `set_phases`) đạt kiểm định kép `strict_ra_validator` + `stage6_validator`, **`0`** witness không hợp lệ (`invalid_witness_count = 0`).
  - VM `cgra` đã dừng hoàn toàn và xác nhận **`status: TERMINATED`** (tổng thời gian bật `2h 39m 58s`, không chạm ngưỡng `5.5h` / `19,800s`; xem `VM_SHUTDOWN_REPORT_WP52.md`).

### 1.3. Quy tắc bất biến và chống chọn lọc (Anti-Cherry-Picking)
1. Giữ nguyên toàn bộ `460` trial Nhánh Chính (`23` ca × `4` biến thể × `5` lặp) trong mẫu số; không loại bỏ bất kỳ trial `WALL_TIMEOUT` hay `SEARCH_LIMIT_REACHED` nào.
2. Tách biệt tuyệt đối `60` trial Nhánh phụ `set_phases` khỏi mọi bảng PAR-2 và tỷ lệ giải được của Nhánh Chính `g3`.
3. Tuân thủ nghiêm ranh giới mô hình `M_abstract` (`A1`): **`verified_feasible_ii`** là II khả thi có witness hợp lệ, còn **`independently_certified_minimum_ii`** giữ giá trị **`null`** khi `II > 1` vì chưa có chứng chỉ UNSAT độc lập cho mọi `II` nhỏ hơn (`resource_saturation-16` có `II = 1` nên `independently_certified_minimum_ii = 1`).

---

## 2. Nhánh Chính (`Primary Track` — Deterministic `g3`, `N = 23`, `460` trial)

Tham số khóa trước: mô hình `A1` (`M_abstract` + allocator hữu hạn `R = 4`), `max_ii = max(30, target_ii)`, `wall_timeout = 30.0s`, `ra_timeout = 2.0s`, điểm phạt PAR-2 = `60.0s`, `5` lần lặp xác định với hạt giống trộn danh sách job `20261217..20261221`. Toàn bộ **`460/460`** trial đều ghi nhận `solver_seed_applied = false` (`phase_seeding_mode = null`) — đo phương sai hệ thống xác định trên đơn nhân.

### 2.1. Bảng tổng hợp toàn bộ `N = 23` ca (`460` trial, `115` trial/biến thể)

| Biến thể | `Solved count` | `Unique cases solved` | `Mean PAR-2` (s) | `inner_time_seconds` trung vị (IQR) | `wall_time_seconds` trung vị (IQR) | `cgroup_memory_peak_mib` trung vị / cực đại | Phân bố trạng thái (`460` trial) | `invalid_witness_count` | `solver_seed_applied = false` |
|---|---:|---:|---:|---:|---:|---:|---|---:|---:|
| `o6` | `45/115` (`39.13%`) | `9/23` | `37.544136` | `0.238951s` (`2.274757s`) | `0.393969s` (`2.276857s`) | `85.3398` / `412.9062 MiB` | `PROVEN_FEASIBLE: 45`, `WALL_TIMEOUT: 50`, `SEARCH_LIMIT_REACHED: 20` | `0` | `115/115` |
| `o6_sb_twin` | `50/115` (`43.48%`) | `10/23` | `34.527330` | `0.624526s` (`0.727063s`) | `0.772820s` (`0.728835s`) | `32.2656` / `414.2227 MiB` | `PROVEN_FEASIBLE: 50`, `WALL_TIMEOUT: 45`, `SEARCH_LIMIT_REACHED: 20` | `0` | `115/115` |
| `dir_g_lite_v2` | `50/115` (`43.48%`) | `10/23` | `34.280492` | `0.387056s` (`1.046775s`) | `0.533920s` (`1.059203s`) | `28.4844` / `410.9883 MiB` | `PROVEN_FEASIBLE: 50`, `WALL_TIMEOUT: 45`, `SEARCH_LIMIT_REACHED: 20` | `0` | `115/115` |
| `dir_g_lite_v2_nostab` | `50/115` (`43.48%`) | `10/23` | `34.273305` | `0.359831s` (`1.039910s`) | `0.508213s` (`1.047859s`) | `28.4766` / `411.8047 MiB` | `PROVEN_FEASIBLE: 50`, `WALL_TIMEOUT: 45`, `SEARCH_LIMIT_REACHED: 20` | `0` | `115/115` |

- **Tổng cộng toàn Nhánh Chính (`460` trial):** `195/460` `PROVEN_FEASIBLE`, `185/460` `WALL_TIMEOUT`, `80/460` `SEARCH_LIMIT_REACHED`; `0` `OOM`, `0` `RA_TIMEOUT`, `0` `OUTER_TIMEOUT`, `0` `INVALID_WITNESS`, `0` `UNKNOWN`. Đỉnh bộ nhớ cgroup toàn cục: trung vị `30.3633 MiB`, cực đại `414.2227 MiB` (rất thấp so với trần `8,192 MiB`).
- **Tính bổ trợ theo cặp (Portfolio Union):** Hợp nghiệm của `{o6, dir_g_lite_v2}` (cũng bằng hợp của cả `4` biến thể) giải được **`11/23`** ca duy nhất: `dir_g_lite_v2` / `dir_g_lite_v2_nostab` / `o6_sb_twin` giải được `high_fanout-64` và `high_fanout-96` nơi `o6` hết giờ, trong khi `o6` giải được `register_pressure_stress-64` nơi `3` biến thể còn lại hết giờ.

### 2.2. Phân tầng minh bạch: `18` ca chưa từng chạm tới vs `5` ca lịch sử ngày 16-12-2026

Theo cam kết minh bạch tại WP51 §2.3, `5` ca từng xuất hiện trong lần chạy ngày 16-12-2026 (`sparse_recurrence-64`, `sparse_recurrence-128`, `dense_dependency-64`, `dense_dependency-96`, `dense_dependency-128`) được tách riêng khỏi `18` ca hoàn toàn mới chưa từng thực thi:

| Phân tầng | Biến thể | `Solved count` | `Unique cases` | `Mean PAR-2` (s) | `inner_time_seconds` trung vị (IQR) | `wall_time_seconds` trung vị (IQR) | `cgroup` trung vị / cực đại (MiB) | Trạng thái chi tiết |
|---|---|---:|---:|---:|---:|---:|---:|---|
| **18 ca mới hoàn toàn** (`90` trial/biến thể) | `o6` | `40/90` | `8/18` | `34.617977` | `0.444432s` (`3.258992s`) | `0.594073s` (`3.260778s`) | `62.7012` / `219.1719` | `PROVEN_FEASIBLE: 40`, `WALL_TIMEOUT: 35`, `SEARCH_LIMIT_REACHED: 15` |
| **18 ca mới hoàn toàn** (`90` trial/biến thể) | `o6_sb_twin` | `45/90` | `9/18` | `30.763040` | `0.650567s` (`0.731223s`) | `0.798264s` (`0.736658s`) | `30.3457` / `217.4609` | `PROVEN_FEASIBLE: 45`, `WALL_TIMEOUT: 30`, `SEARCH_LIMIT_REACHED: 15` |
| **18 ca mới hoàn toàn** (`90` trial/biến thể) | `dir_g_lite_v2` | `45/90` | `9/18` | `30.400011` | `0.186853s` (`0.601252s`) | `0.331030s` (`0.610531s`) | `25.9062` / `218.0039` | `PROVEN_FEASIBLE: 45`, `WALL_TIMEOUT: 30`, `SEARCH_LIMIT_REACHED: 15` |
| **18 ca mới hoàn toàn** (`90` trial/biến thể) | `dir_g_lite_v2_nostab` | `45/90` | `9/18` | `30.390741` | `0.125154s` (`0.608177s`) | `0.270932s` (`0.615490s`) | `25.9434` / `217.4414` | `PROVEN_FEASIBLE: 45`, `WALL_TIMEOUT: 30`, `SEARCH_LIMIT_REACHED: 15` |
| **5 ca lịch sử 16-12** (`25` trial/biến thể) | `o6` | `5/25` | `1/5` | `48.078308` | `0.238951s` (`0.003347s`) | `0.393969s` (`0.008677s`) | `207.6914` / `412.9062` | `PROVEN_FEASIBLE: 5`, `WALL_TIMEOUT: 15`, `SEARCH_LIMIT_REACHED: 5` |
| **5 ca lịch sử 16-12** (`25` trial/biến thể) | `o6_sb_twin` | `5/25` | `1/5` | `48.078776` | `0.244394s` (`0.004889s`) | `0.392696s` (`0.012105s`) | `207.5156` / `414.2227` | `PROVEN_FEASIBLE: 5`, `WALL_TIMEOUT: 15`, `SEARCH_LIMIT_REACHED: 5` |
| **5 ca lịch sử 16-12** (`25` trial/biến thể) | `dir_g_lite_v2` | `5/25` | `1/5` | `48.250224` | `1.106035s` (`0.032677s`) | `1.258566s` (`0.038169s`) | `208.0703` / `410.9883` | `PROVEN_FEASIBLE: 5`, `WALL_TIMEOUT: 15`, `SEARCH_LIMIT_REACHED: 5` |
| **5 ca lịch sử 16-12** (`25` trial/biến thể) | `dir_g_lite_v2_nostab` | `5/25` | `1/5` | `48.250537` | `1.097012s` (`0.026418s`) | `1.244420s` (`0.026499s`) | `210.6680` / `411.8047` | `PROVEN_FEASIBLE: 5`, `WALL_TIMEOUT: 15`, `SEARCH_LIMIT_REACHED: 5` |

- Trên `18` ca mới hoàn toàn, hợp portfolio `{o6, dir_g_lite_v2}` giải **`10/18`** ca; trên `5` ca lịch sử, cả `4` biến thể đều giải đúng **`1/5`** ca (`sparse_recurrence-128`).

### 2.3. Phân rã đầy đủ theo `10` họ cấu trúc V3 (`summary_by_family`)

| Họ cấu trúc (`total_cases`) | Biến thể | `Solved` (`uniq`) | `Mean PAR-2` (s) | `inner` trung vị (IQR) | `wall` trung vị (IQR) | `cgroup` trung vị / cực đại (MiB) | Trạng thái |
|---|---|---:|---:|---:|---:|---:|---|
| `dense_dependency` (`3` ca, `15` tr/bt) | `o6` | `0/15` (`0/3`) | `60.000000` | — | — | `273.3086` / `412.9062` | `WALL_TIMEOUT: 15` |
| `dense_dependency` | `o6_sb_twin` | `0/15` (`0/3`) | `60.000000` | — | — | `273.1562` / `414.2227` | `WALL_TIMEOUT: 15` |
| `dense_dependency` | `dir_g_lite_v2` | `0/15` (`0/3`) | `60.000000` | — | — | `273.0508` / `410.9883` | `WALL_TIMEOUT: 15` |
| `dense_dependency` | `dir_g_lite_v2_nostab` | `0/15` (`0/3`) | `60.000000` | — | — | `273.1328` / `411.8047` | `WALL_TIMEOUT: 15` |
| `dependent_planted_feasible` (`3` ca, `15` tr/bt) | `o6` | `15/15` (`3/3`) | `0.423465` | `0.062574s` (`0.652558s`) | `0.209678s` (`0.663282s`) | `22.7070` / `35.9961` | `PROVEN_FEASIBLE: 15` |
| `dependent_planted_feasible` | `o6_sb_twin` | `15/15` (`3/3`) | `0.428145` | `0.063681s` (`0.672337s`) | `0.206262s` (`0.681789s`) | `22.4609` / `34.9375` | `PROVEN_FEASIBLE: 15` |
| `dependent_planted_feasible` | `dir_g_lite_v2` | `15/15` (`3/3`) | `0.733036` | `0.107246s` (`1.514605s`) | `0.255892s` (`1.526209s`) | `16.4961` / `36.9102` | `PROVEN_FEASIBLE: 15` |
| `dependent_planted_feasible` | `dir_g_lite_v2_nostab` | `15/15` (`3/3`) | `0.734830` | `0.103404s` (`1.526372s`) | `0.249966s` (`1.526126s`) | `17.7852` / `36.6172` | `PROVEN_FEASIBLE: 15` |
| `high_fanout` (`2` ca, `10` tr/bt) | `o6` | `0/10` (`0/2`) | `60.000000` | — | — | `125.2520` / `139.2344` | `WALL_TIMEOUT: 10` |
| `high_fanout` | `o6_sb_twin` | `10/10` (`2/2`) | `4.030807` | `3.858035s` (`6.082483s`) | `4.010003s` (`6.087337s`) | `53.7891` / `73.5586` | `PROVEN_FEASIBLE: 10` |
| `high_fanout` | `dir_g_lite_v2` | `10/10` (`2/2`) | `0.185140` | `0.038354s` (`0.001922s`) | `0.183741s` (`0.005388s`) | `17.9883` / `18.4023` | `PROVEN_FEASIBLE: 10` |
| `high_fanout` | `dir_g_lite_v2_nostab` | `10/10` (`2/2`) | `0.184135` | `0.038749s` (`0.001688s`) | `0.184306s` (`0.004184s`) | `18.0664` / `19.0117` | `PROVEN_FEASIBLE: 10` |
| `long_preservation` (`3` ca, `15` tr/bt) | `o6` | `5/15` (`1/3`) | `41.285643` | `3.725441s` (`0.072293s`) | `3.873458s` (`0.076731s`) | `113.9766` / `125.3555` | `PROVEN_FEASIBLE: 5`, `WALL_TIMEOUT: 10` |
| `long_preservation` | `o6_sb_twin` | `5/15` (`1/3`) | `40.266290` | `0.650567s` (`0.005541s`) | `0.798264s` (`0.005007s`) | `29.8086` / `88.6680` | `PROVEN_FEASIBLE: 5`, `WALL_TIMEOUT: 10` |
| `long_preservation` | `dir_g_lite_v2` | `5/15` (`1/3`) | `40.266353` | `0.653894s` (`0.016421s`) | `0.801829s` (`0.018389s`) | `29.9805` / `87.8281` | `PROVEN_FEASIBLE: 5`, `WALL_TIMEOUT: 10` |
| `long_preservation` | `dir_g_lite_v2_nostab` | `5/15` (`1/3`) | `40.268510` | `0.655723s` (`0.015281s`) | `0.801408s` (`0.012384s`) | `28.4766` / `87.9453` | `PROVEN_FEASIBLE: 5`, `WALL_TIMEOUT: 10` |
| `mixed_architecture` (`2` ca, `10` tr/bt) | `o6` | `0/10` (`0/2`) | `60.000000` | — | — | `15.9570` / `16.1914` | `SEARCH_LIMIT_REACHED: 10` |
| `mixed_architecture` | `o6_sb_twin` | `0/10` (`0/2`) | `60.000000` | — | — | `15.9648` / `16.2383` | `SEARCH_LIMIT_REACHED: 10` |
| `mixed_architecture` | `dir_g_lite_v2` | `0/10` (`0/2`) | `60.000000` | — | — | `15.7109` / `15.8281` | `SEARCH_LIMIT_REACHED: 10` |
| `mixed_architecture` | `dir_g_lite_v2_nostab` | `0/10` (`0/2`) | `60.000000` | — | — | `15.6406` / `15.8281` | `SEARCH_LIMIT_REACHED: 10` |
| `register_pressure_stress` (`4` ca, `20` tr/bt) | `o6` | `10/20` (`2/4`) | `33.802945` | `7.438347s` (`14.547700s`) | `7.588843s` (`14.556133s`) | `138.4727` / `196.0469` | `PROVEN_FEASIBLE: 10`, `WALL_TIMEOUT: 10` |
| `register_pressure_stress` | `o6_sb_twin` | `5/20` (`1/4`) | `45.185490` | `0.592718s` (`0.007128s`) | `0.741140s` (`0.007091s`) | `161.6777` / `204.0234` | `PROVEN_FEASIBLE: 5`, `WALL_TIMEOUT: 15` |
| `register_pressure_stress` | `dir_g_lite_v2` | `5/20` (`1/4`) | `45.186884` | `0.595740s` (`0.015317s`) | `0.749170s` (`0.020275s`) | `158.9414` / `204.1211` | `PROVEN_FEASIBLE: 5`, `WALL_TIMEOUT: 15` |
| `register_pressure_stress` | `dir_g_lite_v2_nostab` | `5/20` (`1/4`) | `45.186277` | `0.595001s` (`0.006916s`) | `0.745208s` (`0.006685s`) | `161.1895` / `204.0938` | `PROVEN_FEASIBLE: 5`, `WALL_TIMEOUT: 15` |
| `resource_saturation` (`2` ca, `10` tr/bt) | `o6` | `5/10` (`1/2`) | `30.132649` | `0.120112s` (`0.003134s`) | `0.265942s` (`0.006850s`) | `119.4629` / `219.1719` | `PROVEN_FEASIBLE: 5`, `WALL_TIMEOUT: 5` |
| `resource_saturation` | `o6_sb_twin` | `5/10` (`1/2`) | `30.133561` | `0.121748s` (`0.002437s`) | `0.266953s` (`0.008950s`) | `119.3379` / `217.4609` | `PROVEN_FEASIBLE: 5`, `WALL_TIMEOUT: 5` |
| `resource_saturation` | `dir_g_lite_v2` | `5/10` (`1/2`) | `30.165092` | `0.186853s` (`0.004020s`) | `0.331030s` (`0.011574s`) | `119.7305` / `218.0039` | `PROVEN_FEASIBLE: 5`, `WALL_TIMEOUT: 5` |
| `resource_saturation` | `dir_g_lite_v2_nostab` | `5/10` (`1/2`) | `30.135171` | `0.125154s` (`0.004508s`) | `0.270932s` (`0.006788s`) | `119.7305` / `217.4414` | `PROVEN_FEASIBLE: 5`, `WALL_TIMEOUT: 5` |
| `sparse_recurrence` (`2` ca, `10` tr/bt) | `o6` | `5/10` (`1/2`) | `30.195771` | `0.238951s` (`0.003347s`) | `0.393969s` (`0.008677s`) | `20.7852` / `25.8789` | `PROVEN_FEASIBLE: 5`, `SEARCH_LIMIT_REACHED: 5` |
| `sparse_recurrence` | `o6_sb_twin` | `5/10` (`1/2`) | `30.196940` | `0.244394s` (`0.004889s`) | `0.392696s` (`0.012105s`) | `20.2207` / `25.9102` | `PROVEN_FEASIBLE: 5`, `SEARCH_LIMIT_REACHED: 5` |
| `sparse_recurrence` | `dir_g_lite_v2` | `5/10` (`1/2`) | `30.625559` | `1.106035s` (`0.032677s`) | `1.258566s` (`0.038169s`) | `17.9355` / `24.8984` | `PROVEN_FEASIBLE: 5`, `SEARCH_LIMIT_REACHED: 5` |
| `sparse_recurrence` | `dir_g_lite_v2_nostab` | `5/10` (`1/2`) | `30.626342` | `1.097012s` (`0.026418s`) | `1.244420s` (`0.026499s`) | `17.9219` / `26.0273` | `PROVEN_FEASIBLE: 5`, `SEARCH_LIMIT_REACHED: 5` |
| `tight_lb_unsat_candidate` (`1` ca, `5` tr/bt) | `o6` | `0/5` (`0/1`) | `60.000000` | — | — | `15.8711` / `15.8828` | `SEARCH_LIMIT_REACHED: 5` |
| `tight_lb_unsat_candidate` | `o6_sb_twin` | `0/5` (`0/1`) | `60.000000` | — | — | `15.8281` / `15.8711` | `SEARCH_LIMIT_REACHED: 5` |
| `tight_lb_unsat_candidate` | `dir_g_lite_v2` | `0/5` (`0/1`) | `60.000000` | — | — | `15.8516` / `15.8555` | `SEARCH_LIMIT_REACHED: 5` |
| `tight_lb_unsat_candidate` | `dir_g_lite_v2_nostab` | `0/5` (`0/1`) | `60.000000` | — | — | `15.8477` / `15.8516` | `SEARCH_LIMIT_REACHED: 5` |
| `topology_constrained_placement` (`1` ca, `5` tr/bt) | `o6` | `5/5` (`1/1`) | `2.519176` | `2.377442s` (`0.043867s`) | `2.526610s` (`0.042503s`) | `85.3398` / `85.3711` | `PROVEN_FEASIBLE: 5` |
| `topology_constrained_placement` | `o6_sb_twin` | `5/5` (`1/1`) | `2.580712` | `2.428064s` (`0.012593s`) | `2.584604s` (`0.014813s`) | `86.1875` / `86.2188` | `PROVEN_FEASIBLE: 5` |
| `topology_constrained_placement` | `dir_g_lite_v2` | `5/5` (`1/1`) | `2.754028` | `2.604235s` (`0.088671s`) | `2.750478s` (`0.093993s`) | `86.4062` / `86.4219` | `PROVEN_FEASIBLE: 5` |
| `topology_constrained_placement` | `dir_g_lite_v2_nostab` | `5/5` (`1/1`) | `2.639598` | `2.492314s` (`0.041422s`) | `2.642658s` (`0.043466s`) | `85.3086` / `85.3242` | `PROVEN_FEASIBLE: 5` |

### 2.4. Bảng chi tiết đầy đủ `23/23` ca Holdout V3 (tách bạch `verified_feasible_ii` và `independently_certified_minimum_ii`)

Quy ước: `Dec16` = từng nằm trong `15` trial cũ ngày 16-12-2026 (`o6`, `exact_temporal_o6`, `skip_aware`); `cert_min_ii` = `independently_certified_minimum_ii` (`null` khi `II > 1` hoặc chưa giải).

| # | `case_id` (`N` / `E`, Topo, `target_ii` / `max_ii`, `Dec16`) | `o6` (`solved`, `II`, `cert_min_ii`, `med_in` / `med_w`) | `o6_sb_twin` (`solved`, `II`, `cert_min_ii`, `med_in` / `med_w`) | `dir_g_lite_v2` (`solved`, `II`, `cert_min_ii`, `med_in` / `med_w`) | `dir_g_lite_v2_nostab` (`solved`, `II`, `cert_min_ii`, `med_in` / `med_w`) | Ghi chú trạng thái / kỹ thuật |
|---:|---|---|---|---|---|---|
| 1 | `sparse_recurrence-64` (`64`/`64`, `8x8 torus`, `1`/`30`, `Dec16`) | `0/5`, `—`, `null`, `0.043598s`/`0.153206s` | `0/5`, `—`, `null`, `0.043664s`/`0.150113s` | `0/5`, `—`, `null`, `0.084440s`/`0.191005s` | `0/5`, `—`, `null`, `0.085500s`/`0.187725s` | `SEARCH_LIMIT_REACHED`: `RecMII = 64 > max_ii = 30` (`target_ii = 1` trong manifest) |
| 2 | `sparse_recurrence-128` (`128`/`128`, `3x3 torus`, `128`/`128`, `Dec16`) | `5/5`, `128`, `null`, `0.238951s`/`0.393969s` | `5/5`, `128`, `null`, `0.244394s`/`0.392696s` | `5/5`, `128`, `null`, `1.106035s`/`1.258566s` | `5/5`, `128`, `null`, `1.097012s`/`1.244420s` | `PROVEN_FEASIBLE` (`II = 128`, `fanout_lb = 128`) |
| 3 | `dense_dependency-64` (`64`/`246`, `2x2 mesh`, `1`/`30`, `Dec16`) | `0/5`, `—`, `null`, `—`/`30.070194s` | `0/5`, `—`, `null`, `—`/`30.069321s` | `0/5`, `—`, `null`, `—`/`30.069360s` | `0/5`, `—`, `null`, `—`/`30.067312s` | `WALL_TIMEOUT` (`20/20`) |
| 4 | `dense_dependency-96` (`96`/`374`, `3x3 torus`, `11`/`30`, `Dec16`) | `0/5`, `—`, `null`, `—`/`30.072762s` | `0/5`, `—`, `null`, `—`/`30.071085s` | `0/5`, `—`, `null`, `—`/`30.068869s` | `0/5`, `—`, `null`, `—`/`30.070703s` | `WALL_TIMEOUT` (`20/20`) |
| 5 | `dense_dependency-128` (`128`/`502`, `4x4 king`, `9`/`30`, `Dec16`) | `0/5`, `—`, `null`, `—`/`30.083562s` | `0/5`, `—`, `null`, `—`/`30.086981s` | `0/5`, `—`, `null`, `—`/`30.083494s` | `0/5`, `—`, `null`, `—`/`30.087309s` | `WALL_TIMEOUT` (`20/20`), peak cgroup tới `414.2227 MiB` |
| 6 | `high_fanout-64` (`64`/`63`, `3x3 torus`, `8`/`30`, Mới) | `0/5`, `—`, `null`, `—`/`30.062611s` | `5/5`, `16`, `null`, `0.847643s`/`0.994699s` | `5/5`, `16`, `null`, `0.037699s`/`0.181655s` | `5/5`, `16`, `null`, `0.038480s`/`0.184374s` | `o6` `WALL_TIMEOUT`; G-Lite v2 dùng `pure_star_construct` (`22.5×` nhanh hơn `o6_sb_twin`) |
| 7 | `high_fanout-96` (`96`/`95`, `4x4 king`, `7`/`30`, Mới) | `0/5`, `—`, `null`, `—`/`30.062583s` | `5/5`, `12`, `null`, `6.926446s`/`7.077506s` | `5/5`, `12`, `null`, `0.039528s`/`0.184489s` | `5/5`, `12`, `null`, `0.039682s`/`0.184239s` | `o6` `WALL_TIMEOUT`; G-Lite v2 dùng `pure_star_construct` (`175.2×` nhanh hơn `o6_sb_twin`) |
| 8 | `long_preservation-16` (`16`/`16`, `6x6 mesh`, `2`/`30`, Mới) | `5/5`, `4`, `null`, `3.725441s`/`3.873458s` | `5/5`, `4`, `null`, `0.650567s`/`0.798264s` | `5/5`, `4`, `null`, `0.653894s`/`0.801829s` | `5/5`, `4`, `null`, `0.655723s`/`0.801408s` | `PROVEN_FEASIBLE` (`twin_group_sizes = [4, 8, 4]`, `SB-Twin` tăng tốc ~`5.7×` so với `o6`) |
| 9 | `long_preservation-32` (`32`/`32`, `2x2 mesh`, `1`/`30`, Mới) | `0/5`, `—`, `null`, `—`/`30.063008s` | `0/5`, `—`, `null`, `—`/`30.055078s` | `0/5`, `—`, `null`, `—`/`30.060574s` | `0/5`, `—`, `null`, `—`/`30.058783s` | `WALL_TIMEOUT` (`20/20`) |
| 10 | `long_preservation-64` (`64`/`64`, `4x4 king`, `5`/`30`, Mới) | `0/5`, `—`, `null`, `—`/`30.062566s` | `0/5`, `—`, `null`, `—`/`30.059859s` | `0/5`, `—`, `null`, `—`/`30.062835s` | `0/5`, `—`, `null`, `—`/`30.062965s` | `WALL_TIMEOUT` (`20/20`) |
| 11 | `resource_saturation-16` (`16`/`15`, `8x8 torus`, `1`/`30`, Mới) | `5/5`, `1`, `1`, `0.120112s`/`0.265942s` | `5/5`, `1`, `1`, `0.121748s`/`0.266953s` | `5/5`, `1`, `1`, `0.186853s`/`0.331030s` | `5/5`, `1`, `1`, `0.125154s`/`0.270932s` | Ca duy nhất có `II = 1` (`cert_min_ii = 1`); `SB-Stab` chậm hơn `+0.0617s` |
| 12 | `resource_saturation-64` (`64`/`63`, `6x6 mesh`, `2`/`30`, Mới) | `0/5`, `—`, `null`, `—`/`30.068228s` | `0/5`, `—`, `null`, `—`/`30.070517s` | `0/5`, `—`, `null`, `—`/`30.070920s` | `0/5`, `—`, `null`, `—`/`30.067069s` | `WALL_TIMEOUT` (`20/20`) |
| 13 | `register_pressure_stress-32` (`32`/`64`, `4x4 king`, `3`/`30`, Mới) | `5/5`, `2`, `null`, `0.183132s`/`0.330617s` | `5/5`, `2`, `null`, `0.592718s`/`0.741140s` | `5/5`, `2`, `null`, `0.595740s`/`0.749170s` | `5/5`, `2`, `null`, `0.595001s`/`0.745208s` | `o6` nhanh hơn ~`3.2×`; `8` nhóm twin cỡ `4` trên `SB-Twin` |
| 14 | `register_pressure_stress-48` (`48`/`96`, `6x6 mesh`, `2`/`30`, Mới) | `0/5`, `—`, `null`, `—`/`30.065227s` | `0/5`, `—`, `null`, `—`/`30.058980s` | `0/5`, `—`, `null`, `—`/`30.059968s` | `0/5`, `—`, `null`, `—`/`30.062737s` | `WALL_TIMEOUT` (`20/20`, `12` nhóm twin cỡ `4`) |
| 15 | `register_pressure_stress-64` (`64`/`128`, `8x8 torus`, `1`/`30`, Mới) | `5/5`, `4`, `null`, `14.723638s`/`14.879994s` | `0/5`, `—`, `null`, `—`/`30.061671s` | `0/5`, `—`, `null`, `—`/`30.063821s` | `0/5`, `—`, `null`, `—`/`30.062932s` | **`o6` thắng duy nhất (`II = 4`)**; `SB-Twin` quá hạn (`16` nhóm twin cỡ `4`) |
| 16 | `register_pressure_stress-128` (`128`/`256`, `3x3 torus`, `16`/`30`, Mới) | `0/5`, `—`, `null`, `—`/`30.068089s` | `0/5`, `—`, `null`, `—`/`30.071590s` | `0/5`, `—`, `null`, `—`/`30.071985s` | `0/5`, `—`, `null`, `—`/`30.071188s` | `WALL_TIMEOUT` (`20/20`, `32` nhóm twin cỡ `4`) |
| 17 | `topology_constrained_placement-48` (`48`/`70`, `8x8 torus`, `1`/`30`, Mới) | `5/5`, `3`, `null`, `2.377442s`/`2.526610s` | `5/5`, `3`, `null`, `2.428064s`/`2.584604s` | `5/5`, `3`, `null`, `2.604235s`/`2.750478s` | `5/5`, `3`, `null`, `2.492314s`/`2.642658s` | `PROVEN_FEASIBLE` (`II = 3`) |
| 18 | `dependent_planted_feasible-16` (`16`/`16`, `4x4 king`, `32`/`32`, Mới) | `5/5`, `16`, `null`, `0.057836s`/`0.197261s` | `5/5`, `16`, `null`, `0.056122s`/`0.194461s` | `5/5`, `16`, `null`, `0.060371s`/`0.200386s` | `5/5`, `16`, `null`, `0.060549s`/`0.202515s` | `PROVEN_FEASIBLE` (`II = 16`) |
| 19 | `dependent_planted_feasible-48` (`48`/`48`, `2x2 mesh`, `96`/`96`, Mới) | `5/5`, `48`, `null`, `0.062574s`/`0.209307s` | `5/5`, `48`, `null`, `0.063681s`/`0.206262s` | `5/5`, `48`, `null`, `0.107246s`/`0.255892s` | `5/5`, `48`, `null`, `0.103404s`/`0.249966s` | `PROVEN_FEASIBLE` (`II = 48`) |
| 20 | `dependent_planted_feasible-128` (`128`/`128`, `6x6 mesh`, `256`/`256`, Mới) | `5/5`, `128`, `null`, `0.711778s`/`0.864240s` | `5/5`, `128`, `null`, `0.729712s`/`0.880026s` | `5/5`, `128`, `null`, `1.610069s`/`1.750624s` | `5/5`, `128`, `null`, `1.606360s`/`1.758116s` | `PROVEN_FEASIBLE` (`II = 128`, `fanout_lb_v2` cộng ~`0.88s` so với `o6`) |
| 21 | `tight_lb_unsat_candidate-128` (`128`/`129`, `8x8 torus`, `1`/`30`, Mới) | `0/5`, `—`, `null`, `0.066357s`/`0.174259s` | `0/5`, `—`, `null`, `0.066767s`/`0.170811s` | `0/5`, `—`, `null`, `0.258068s`/`0.360866s` | `0/5`, `—`, `null`, `0.255140s`/`0.360378s` | `SEARCH_LIMIT_REACHED`: manifest `TRIVIAL_BOUND_UNSAT` (`ResMII = 2`, `RecMII = 128 > max_ii = 30`) |
| 22 | `mixed_architecture-16` (`16`/`26`, `8x8 torus`, `1`/`30`, Mới) | `0/5`, `—`, `null`, `0.047738s`/`0.152136s` | `0/5`, `—`, `null`, `0.050455s`/`0.155508s` | `0/5`, `—`, `null`, `0.041836s`/`0.151118s` | `0/5`, `—`, `null`, `0.042337s`/`0.150597s` | `SEARCH_LIMIT_REACHED`: `difference_negative_cycle` (`0 <= -5`, UNSAT mọi `II >= 1` trong `M_abstract`) |
| 23 | `mixed_architecture-96` (`96`/`186`, `8x8 torus`, `2`/`30`, Mới) | `0/5`, `—`, `null`, `0.341165s`/`0.448965s` | `0/5`, `—`, `null`, `0.346829s`/`0.454940s` | `0/5`, `—`, `null`, `0.316714s`/`0.425482s` | `0/5`, `—`, `null`, `0.320948s`/`0.429656s` | `SEARCH_LIMIT_REACHED`: `difference_negative_cycle` (`0 <= -5`, UNSAT mọi `II >= 1` trong `M_abstract`) |

### 2.5. Bảng phân loại lỗi chuẩn hóa (`460` trial Nhánh Chính)

| Trạng thái chuẩn hóa | Số lượng / `460` | Tỷ lệ | Phân bổ và nguyên nhân kỹ thuật |
|---|---:|---:|---|
| `PROVEN_FEASIBLE` | `195` | `42.39%` | `45` (`o6`) + `50` (`o6_sb_twin`) + `50` (`dir_g_lite_v2`) + `50` (`dir_g_lite_v2_nostab`); `195/195` kiểm định kép hợp lệ. |
| `WALL_TIMEOUT` | `185` | `40.22%` | `8` ca thất bại trên cả `4` biến thể (`160` trial) + `2` ca `high_fanout` trên `o6` (`10` trial) + `register_pressure_stress-64` trên `3` biến thể SB (`15` trial). |
| `SEARCH_LIMIT_REACHED` | `80` | `17.39%` | `4` ca × `4` biến thể × `5` lặp: `tight_lb_unsat_candidate-128` (`TRIVIAL_BOUND_UNSAT`, `RecMII=128 > 30`), `sparse_recurrence-64` (`RecMII=64 > 30`), `mixed_architecture-16` & `mixed_architecture-96` (`difference_negative_cycle` tại mọi `II >= 1`). |
| `OOM` | `0` | `0.00%` | Đỉnh bộ nhớ cao nhất là `414.2227 MiB` so với trần cgroup `8,192 MiB`. |
| `RA_TIMEOUT` | `0` | `0.00%` | Không có lượt nào chạm giới hạn `ra_timeout = 2.0s` ở `R = 4`. |
| `OUTER_TIMEOUT` | `0` | `0.00%` | Không có tiến trình nào vượt `wall_timeout + 15.0s` (`45.0s`). |
| `INVALID_WITNESS` | `0` | `0.00%` | `0/195` witness sai. |
| `UNKNOWN` | `0` | `0.00%` | Không phát sinh trạng thái lỗi không xác định. |

---

## 3. Nhánh Độ Nhạy Phụ Tách Rời (`set_phases` Track — `60` trial)

Nhánh `set_phases` kiểm thử độ nhạy quỹ đạo trên `g3` qua `Solver.set_phases(seeded_phases)` với `5` hạt giống (`101, 202, 303, 404, 505`), `2` biến thể (`dir_g_lite_v2`, `dir_g_lite_v2_nostab`), trên `6` ca khó khóa tiền nghiệm (`6 × 2 × 5 = 60` trial). Toàn bộ **`60/60`** trial xác nhận `solver_seed_applied = true`, `phase_seeding_mode = "pysat_set_phases"`, `cgroup_isolated = true`, `cgroup_worker_membership_verified = true`, và `cgroup_memory_max_bytes = 8589934592`.

### 3.1. Tổng hợp theo biến thể (`set_phases`, `30` trial/biến thể)

| Biến thể | `Solved` | Trạng thái (`30` trial) | `wall_time_seconds` trung vị (IQR) | `cgroup` trung vị / cực đại (MiB) | `invalid_witness_count` | `solver_seed_applied = true` |
|---|---:|---|---:|---:|---:|---:|
| `dir_g_lite_v2` | `5/30` | `PROVEN_FEASIBLE: 5`, `WALL_TIMEOUT: 20`, `SEARCH_LIMIT_REACHED: 5` | `30.063207s` (`27.361241s`) | `128.3496` / `276.7148` | `0` | `30/30` |
| `dir_g_lite_v2_nostab` | `5/30` | `PROVEN_FEASIBLE: 5`, `WALL_TIMEOUT: 20`, `SEARCH_LIMIT_REACHED: 5` | `30.066760s` (`27.491222s`) | `126.6680` / `273.6875` | `0` | `30/30` |

### 3.2. Kết quả theo từng ca trong bộ `6` ca khóa tiền nghiệm (`12` ô)

| `case_id` | Biến thể | `Solved` | Trạng thái | `distinct_stats` | `distinct_models` | `wall_time_seconds` (`min` / `median` / `max`) | `conflicts` (5 seeds) | `decisions` (5 seeds) | `sat_calls` |
|---|---|---:|---|---:|---:|---|---|---|---|
| `dense_dependency-64` | `dir_g_lite_v2` | `0/5` | `WALL_TIMEOUT: 5` | `0` | `0` | `30.067410s` / `30.074527s` / `30.083208s` | `[null×5]` | `[null×5]` | `[null×5]` |
| `dense_dependency-64` | `dir_g_lite_v2_nostab` | `0/5` | `WALL_TIMEOUT: 5` | `0` | `0` | `30.067422s` / `30.071295s` / `30.089434s` | `[null×5]` | `[null×5]` | `[null×5]` |
| `long_preservation-64` | `dir_g_lite_v2` | `0/5` | `WALL_TIMEOUT: 5` | `0` | `0` | `30.058562s` / `30.063104s` / `30.067036s` | `[null×5]` | `[null×5]` | `[null×5]` |
| `long_preservation-64` | `dir_g_lite_v2_nostab` | `0/5` | `WALL_TIMEOUT: 5` | `0` | `0` | `30.058343s` / `30.060674s` / `30.071985s` | `[null×5]` | `[null×5]` | `[null×5]` |
| `register_pressure_stress-64` | `dir_g_lite_v2` | `0/5` | `WALL_TIMEOUT: 5` | `0` | `0` | `30.058798s` / `30.066973s` / `30.074779s` | `[null×5]` | `[null×5]` | `[null×5]` |
| `register_pressure_stress-64` | `dir_g_lite_v2_nostab` | `0/5` | `WALL_TIMEOUT: 5` | `0` | `0` | `30.063296s` / `30.072966s` / `30.073154s` | `[null×5]` | `[null×5]` | `[null×5]` |
| `resource_saturation-64` | `dir_g_lite_v2` | `0/5` | `WALL_TIMEOUT: 5` | `0` | `0` | `30.067137s` / `30.068828s` / `30.071923s` | `[null×5]` | `[null×5]` | `[null×5]` |
| `resource_saturation-64` | `dir_g_lite_v2_nostab` | `0/5` | `WALL_TIMEOUT: 5` | `0` | `0` | `30.068148s` / `30.069578s` / `30.071058s` | `[null×5]` | `[null×5]` | `[null×5]` |
| `topology_constrained_placement-48` | `dir_g_lite_v2` | `5/5` | `PROVEN_FEASIBLE: 5` | **`5`** | **`5`** | `2.697560s` / `2.713030s` / `3.108858s` | `[603, 545, 171, 1150, 2203]` | `[11435, 14083, 6980, 9617, 22932]` | `[2, 2, 2, 2, 2]` |
| `topology_constrained_placement-48` | `dir_g_lite_v2_nostab` | `5/5` | `PROVEN_FEASIBLE: 5` | **`5`** | **`5`** | `2.548296s` / `2.580442s` / `2.975550s` | `[545, 603, 2203, 1150, 171]` | `[14083, 11435, 22932, 9617, 6980]` | `[2, 2, 2, 2, 2]` |
| `mixed_architecture-96` | `dir_g_lite_v2` | `0/5` | `SEARCH_LIMIT_REACHED: 5` | `1` | `0` | `0.387453s` / `0.388206s` / `0.391064s` | `[0, 0, 0, 0, 0]` | `[0, 0, 0, 0, 0]` | `[0, 0, 0, 0, 0]` |
| `mixed_architecture-96` | `dir_g_lite_v2_nostab` | `0/5` | `SEARCH_LIMIT_REACHED: 5` | `1` | `0` | `0.387489s` / `0.392975s` / `0.412683s` | `[0, 0, 0, 0, 0]` | `[0, 0, 0, 0, 0]` | `[0, 0, 0, 0, 0]` |

### 3.3. Chi tiết từng hạt giống trên `topology_constrained_placement-48` (`II = 3`, `independently_certified_minimum_ii = null`)

| Biến thể | `seed` | `inner_time_seconds` | `wall_time_seconds` | `sat_calls` | `set_phases_invocations` | `total_conflicts` | `total_decisions` | `model_canonical_sha256` (12 ký tự đầu) |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `dir_g_lite_v2` | `101` | `2.526273s` | `2.697560s` | `2` | `2` | `171` | `6980` | `51a71e83a6cf` |
| `dir_g_lite_v2` | `202` | `2.937545s` | `3.108858s` | `2` | `2` | `2203` | `22932` | `a17aeec29614` |
| `dir_g_lite_v2` | `303` | `2.714512s` | `2.881926s` | `2` | `2` | `1150` | `9617` | `fc0245660abf` |
| `dir_g_lite_v2` | `404` | `2.547374s` | `2.713030s` | `2` | `2` | `545` | `14083` | `258b5de84dc9` |
| `dir_g_lite_v2` | `505` | `2.538907s` | `2.698905s` | `2` | `2` | `603` | `11435` | `4f061ed86685` |
| `dir_g_lite_v2_nostab` | `101` | `2.384901s` | `2.548296s` | `2` | `2` | `171` | `6980` | `51a71e83a6cf` |
| `dir_g_lite_v2_nostab` | `202` | `2.805753s` | `2.975550s` | `2` | `2` | `2203` | `22932` | `a17aeec29614` |
| `dir_g_lite_v2_nostab` | `303` | `2.592371s` | `2.763292s` | `2` | `2` | `1150` | `9617` | `fc0245660abf` |
| `dir_g_lite_v2_nostab` | `404` | `2.410813s` | `2.580442s` | `2` | `2` | `545` | `14083` | `258b5de84dc9` |
| `dir_g_lite_v2_nostab` | `505` | `2.416730s` | `2.578253s` | `2` | `2` | `603` | `11435` | `4f061ed86685` |

Cả `10/10` nghiệm hợp lệ (`invalid_witness_count = 0`), cùng `II = 3`, với `5` quỹ đạo thống kê (`conflicts`, `decisions`) và `5` mô hình chuẩn hóa `model_canonical_sha256` phân biệt trên cả hai biến thể (`distinct_stats = 5/5`, `distinct_models = 5/5`). Trên `mixed_architecture-96`, `sat_calls = 0` vì kiểm tra chu trình âm `tight_offset_time_domains` loại toàn bộ `II = 1..30` trước khi gọi SAT solver.

---

## 4. Đánh giá Trung thực các Giả thuyết Đăng ký Trước (`WP51` §5.1)

1. **`H_primary_1` (`dir_g_lite_v2` / `dir_g_lite_v2_nostab` vs `o6`):** **ĐƯỢC ỦNG HỘ VỀ ĐỘ PHỦ VÀ PAR-2, NHƯNG KHÔNG ĐỒNG NHẤT THEO CẶP (`MIXED / TRADE-OFF`)**.
   - Trên chỉ tiêu chính toàn bộ `N = 23`: `dir_g_lite_v2` (`50/115`, `10/23` ca, PAR-2 `34.280492s`, `0` witness sai) và `dir_g_lite_v2_nostab` (`50/115`, `10/23` ca, PAR-2 `34.273305s`, `0` witness sai) đều vượt `o6` (`45/115`, `9/23` ca, PAR-2 `37.544136s`): chênh lệch **`+5` trial** (`+1` ca duy nhất) và giảm **`3.263644s`** / **`3.270831s`** PAR-2 trung bình. Trên phân tầng `18` ca mới hoàn toàn, mức cải thiện PAR-2 còn rõ hơn (`30.400011s` / `30.390741s` vs `34.617977s`).
   - Tuy nhiên, kết quả không đồng nhất theo một chiều: trên **`40`** cặp trial cùng giải được bởi cả hai, hệ số tăng tốc `inner_time_seconds` trung vị của `dir_g_lite_v2` so với `o6` chỉ là **`0.619889×`** (`0.777914×` cho `dir_g_lite_v2_nostab`) — tức `o6` nhanh hơn ở phần giao do `certified_fanout_lower_bound_v2` và `SB-Twin` tạo thêm chi phí ở các ca không phải star. Quan trọng nhất, `o6` giải được `register_pressure_stress-64` (`5/5` ở `II = 4`) trong khi cả `o6_sb_twin`, `dir_g_lite_v2` và `dir_g_lite_v2_nostab` đều hết giờ (`WALL_TIMEOUT`), tạo ra hiện tượng bổ trợ rõ rệt (hợp `{o6, dir_g_lite_v2}` giải `11/23`).

2. **`H_primary_2` (`dir_g_lite_v2` vs `dir_g_lite_v2_nostab` vs `o6_sb_twin` — hiệu ứng `SB-Stab`):** **ĐƯỢC XÁC NHẬN TRUNG TÍNH / KHÔNG TẠO LỢI ÍCH RÒNG NGOÀI MẪU**.
   - Cả ba biến thể đều giải đúng **`50/115`** trial (`10/23` ca duy nhất).
   - `dir_g_lite_v2` (có `SB-Stab` có điều kiện) có PAR-2 `34.280492s` so với `34.273305s` của `dir_g_lite_v2_nostab` (chênh **`+0.007187s`**, tức `SB-Stab` không tăng số ca giải được và hơi chậm hơn nhẹ do chi phí tính/lọc quỹ đạo đẳng cấu như trên `resource_saturation-16`: `0.186853s` vs `0.125154s`). So với `o6_sb_twin` (`34.527330s`), `dir_g_lite_v2` giảm PAR-2 **`0.246838s`** chủ yếu nhờ nhánh `pure_star_construct` trên `high_fanout-64` và `high_fanout-96`. Kết luận trung tính của WP43 giữ nguyên ngoài mẫu trên tập V3 holdout.

3. **`H_secondary_set_phases` (Độ nhạy quỹ đạo `set_phases`):** **ĐƯỢC XÁC NHẬN TRÊN CA GIẢI ĐƯỢC, NHƯNG CHỈ GIẢI `1/6` CA TRONG GIỚI HẠN `30s`**.
   - Trên `topology_constrained_placement-48`, `set_phases` với `5` seed `101..505` tạo ra **`distinct_stats = 5/5`** và **`distinct_models = 5/5`** cho cả hai biến thể (`conflicts` biến thiên `171..2,203`, `decisions` biến thiên `6,980..22,932`, `wall_time_seconds` `2.548296s..3.108858s`) với **`100%`** witness hợp lệ (`0` witness sai).
   - Trên `4` ca còn lại có SAT search (`dense_dependency-64`, `long_preservation-64`, `register_pressure_stress-64`, `resource_saturation-64`), `set_phases` không chuyển được trial nào từ `WALL_TIMEOUT` sang giải được trong ngân sách `30s`; riêng `mixed_architecture-96` dừng trước SAT (`sat_calls = 0`) do `difference_negative_cycle`.

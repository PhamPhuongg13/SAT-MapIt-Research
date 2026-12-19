# WP53 — Kiểm toán độc lập mức độ sẵn sàng công bố trước cổng Holdout (Pre-Holdout Paper-Readiness Audit)

- **Commit được kiểm toán (`HEAD`):** `3b1198a4365ade3489015b28c4beb04123ceda9c`
- **Commit đóng băng mã nguồn `src/` cơ sở:** `6bf3ffa1e` (`6bf3ffa1e502de16b8f096087a986f30c27d8710`, kế thừa qua `f9e4bc75d` và WP49 `37681a657`)
- **Nhánh:** `agy/wp48-53-consolidation-20261217`
- **Worktree kiểm toán (chỉ đọc):** `/Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/overnight-opt`
- **Vai trò thực hiện:** Kiểm toán viên độc lập chỉ đọc (Independent Read-Only Auditor)
- **Ngày kiểm toán:** `2026-12-19`
- **Ranh giới an toàn đã tuân thủ:** Không sửa bất kỳ tệp nào trong `src/`, `scripts/`, `tests/`, `docs/` hoặc trạng thái git (kể cả repo gốc `main`); không mở/đọc đồ thị đầu vào DFG của tập V3 holdout đóng băng; không chạy WP52 và không khởi động GCP VM `cgra`.

---

## 1. Bảng tổng hợp 12 tiêu chí sẵn sàng công bố (Scorecard)

| # | Tiêu chí kiểm toán | Kết quả | Bằng chứng xác minh cốt lõi |
|---:|---|---|---|
| 1 | Tính bất biến mã nguồn solver (`src/`) | **PASS** | `git diff 6bf3ffa1e..HEAD -- src/` trả về rỗng (`0` dòng thay đổi); `git status -s` sạch; repo gốc `main` không bị chạm tới. |
| 2 | Cổng tái lập WP46 (`audit_wp46_evidence.py`) | **PASS** | `2,741/2,741` SHA-256 khớp; `73/73` witness WP41 (`104` trial) và `260/260` witness WP43 (`300` trial) tái kiểm định hợp lệ; `300/300` scope cô lập duy nhất. |
| 3 | Chứng minh lý thuyết WP47–WP48 | **PASS** | `WP48_INDEPENDENT_PROOF_REVIEW_VI.md` xác nhận `14/14 PROVED` trong `M_abstract`; kiểm thử boundary & adversarial (`test_mr_wp47_glite_bound.py`, `test_mr_wp48_proof_adversarial.py`) đạt PASS. |
| 4 | Tính trung thực ngẫu nhiên hóa solver WP49 | **PASS** | `solver_seed_applied = false` nhất quán trên `10/10` trial WP49 & `0/300` (`300/300` `false`) WP43; `oracle_sanity_ii = 1` đã đính chính; toàn bộ số liệu `BitCount`/`GSM` khớp `results_wp49_randomization.json` và `110` tệp trong `wp49_runs/`. |
| 5 | Ranh giới đối chiếu prior art WP50 | **PASS** | `SAT-MapIt Original` (`7/7` lượt chạy) được gắn nhãn tường minh `NOT_COMPARABLE`; `src/cgra_original.py` tách bạch không tương đương upstream; số liệu paper (`47.72%`, speedup MonoMap) tách khỏi `results_wp50_matched_pilot.json` (`paper_reported_numbers: []`). |
| 6 | Tính đầy đủ & khóa cứng preregistration WP51 | **PASS** | SHA-256 manifest (`132ccb5e...`) và `holdout_sha256` (`ff8346e8...`) khớp 100% cho `23` ca holdout; công khai đủ `5` ca (`15` trial) ngày 16-12; khóa cứng kênh chính `g3` (`23 × 4 × 5 = 460` trial), kênh phụ `set_phases` (`5` seed trên `6` ca khó khóa trước), giả thuyết, tiêu chí dừng & chống cherry-picking. |
| 7 | Tuân thủ cổng WP52 | **PASS** | Frozen V3 holdout chưa bị G-Lite v2 (`dir_g_lite_v2`, `dir_g_lite_v2_nostab`, `o6_sb_twin`) mở/chạy; GCP VM `cgra` chưa được khởi động; không có artifact kết quả WP52 trong `docs/`. |
| 8 | Bảo vệ chống ghi đè WP46-03 trên các script | **PASS** *(kèm ghi chú WP50)* | WP41, WP43, WP49, WP51 đều bắt buộc `--output-dir`, từ chối thư mục đã tồn tại bằng `FileExistsError` (exit `1`, `0` tệp tạo mới) và ghi `git_head`. Ghi nhận trung thực `scripts/run_wp50_matched_baselines.py` vẫn dùng `--output` (có mặc định) và `--work-dir` với `exist_ok=True`. |
| 9 | Kết quả kiểm thử hồi quy (`pytest`) | **PASS** | `tests/minimum_ii/test_mr_*.py` (bao gồm WP46, WP47, WP48) đạt `63 passed in 12.95s` (`63 passed in 13.13s` ở nhật ký pre-WP53), `0` failed, `0` skipped, không có lỗi sandbox `ps` trong phiên chạy này, không chỉnh sửa test. |
| 10 | Tách bạch mô hình `M_abstract` vs Physical ISA & optimality | **PASS** | Toàn bộ WP48–WP51 phân biệt rõ `M_abstract` (`A1`) với Physical ISA; tách rạch ròi `verified_feasible_ii` khỏi `independently_certified_minimum_ii` (`null` khi chưa có chứng chỉ UNSAT bao phủ mọi `II` nhỏ hơn). |
| 11 | Trung thực với kết quả âm & nút thắt profiling | **PASS** | Ghi nhận đầy đủ kết quả âm của H3 (`1/8`), H4 (`2/8`), `Aut-SB` (`6/8`), `SB-Stab` (không lợi ích ròng) và profiling WP51 (`o6_sb` chiếm `97.42%`–`99.95%` trên `5/6` ca không phải star; `fanout_lb` chiếm `37.37%` trên `wp29_connected_near_star_24`). |
| 12 | Trạng thái sẵn sàng công bố tổng thể | **GATE PASS / HOLD** | **`READY_FOR_WP52_HOLDOUT_GATE`** và **`NOT_YET_SUBMISSION_READY`** (đang chờ chạy cổng WP52 holdout cùng các đầu việc hoàn tất trước nộp bài liệt kê ở Mục 3). |

---

## 2. Chi tiết kiểm toán từng tiêu chí và bằng chứng xác minh

### Tiêu chí 1: Tính bất biến mã nguồn solver (`src/`) — **PASS**
- **Lệnh kiểm chứng:**
  - `git -C "$WT" rev-parse HEAD` → `3b1198a4365ade3489015b28c4beb04123ceda9c`
  - `git -C "$WT" branch --show-current` → `agy/wp48-53-consolidation-20261217`
  - `git -C "$WT" diff 6bf3ffa1e..HEAD -- src/` → **đầu ra rỗng** (`exit 0`, `0` dòng thay đổi).
  - `git -C "$WT" log -n 8 --oneline` cho thấy chuỗi commit sạch xếp trên `f9e4bc75d`: `37681a657` (WP49) → `3b1198a43` (WP51), trong đó WP49 chỉ chạm `scripts/run_wp49_solver_randomization.py`, `WP49_SOLVER_RANDOMIZATION_REPORT_VI.md`, `results_wp49_randomization.json`, `wp49_runs/`, và WP51 chỉ chạm `scripts/profile_wp51_glite_bottlenecks.py`, `WP51_PREREGISTERED_EVALUATION_PROTOCOL_VI.md`, `results_wp51_profiling.json`.
  - `git -C "$WT" status -s` rỗng (worktree sạch hoàn toàn).
  - Repo gốc `/Users/vuphuongpham/Desktop/SAT-MapIt-Research` trên nhánh `main` giữ nguyên trạng thái ban đầu (`M src/cgra_original.py`, `?? SAT-MapIt.pdf`, `?? docs/05_paper_reproduction/`), không bị chỉnh sửa hay merge.

### Tiêu chí 2: Cổng tái lập WP46 (`audit_wp46_evidence.py`) — **PASS**
- **Lệnh kiểm chứng:**
  `/Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python scripts/audit_wp46_evidence.py`
- **Kết quả đo trực tiếp (`exit 0`):**
  - `manifest_entries: 2741` (`2,741/2,741` tệp trong `docs/wp38_consolidation_campaign/20261217t1135z/SHA256SUMS` khớp SHA-256).
  - `wp41`: `trials: 104`, `witnesses_revalidated: 73` (`73/73` witness khả thi được tái kiểm định độc lập bằng `strict_ra_validator.validate_abstract_placement` + `stage6_validator.check_allocation`).
  - `wp43`: `trials: 300`, `witnesses_revalidated: 260`, `unique_isolated_scopes: 300`, `peak_decreases: 157`, `solver_seed_applied: 0`.

### Tiêu chí 3: Chứng minh lý thuyết WP47–WP48 — **PASS**
- **Đối chiếu tài liệu:** `docs/wp48_scientific_campaign/20261217t1415z/WP48_INDEPENDENT_PROOF_REVIEW_VI.md` (`SHA-256: ef9522c5f499031b10a9d1e8d1b95802e6982315c9f795c7880113ea250511b1`, khớp neo lịch sử) đánh giá độc lập toàn bộ `14` thành phần của WP47 (`tight_offset_time_domains`, bổ đề first-overwrite, topology có hướng bất đối xứng, cạnh song song đa khoảng cách, tự hồi quy, nới lỏng matching, cận rẻ fanout, bỏ qua matching fanout nhỏ, tương đương cache, fallback hết ngân sách, cấu tạo pure-star tối thiểu II, cấp phát thanh ghi `M_abstract`, `SB-Twin`, `SB-Stab`) với phân loại **`14/14 PROVED`** trong phạm vi mô hình toán học đã định nghĩa.
- **Đối chiếu kiểm thử:** Bộ test tương ứng `tests/minimum_ii/test_mr_wp47_glite_bound.py` (`240` kiểm tra fixed-II A0 + `16` kiểm tra pure-star A1) và `tests/minimum_ii/test_mr_wp48_proof_adversarial.py` (đối chiếu oracle A1 với `R=0,1,2,4`, relabeling, `SB-Stab`, topology bậc ra 0, đồ thị rời, cạnh song song, ID không liên tục) đều chạy qua hoàn toàn trong lần chạy pytest ở Tiêu chí 9.

### Tiêu chí 4: Tính trung thực ngẫu nhiên hóa solver WP49 — **PASS**
- **Toàn vẹn dữ liệu đóng băng ngày 17-12-2026:**
  - `results_wp49_randomization.json`: `SHA-256 = b1767783c03c374d3ccd7672e2f6f908f3a0559ae1df4e94e4f78cd52f57c54f` (khớp nguyên bản).
  - `wp49_runs/`: đúng `110` tệp qua `10` thư mục trial (`BitCount__r1..r5`, `GSM__r1..r5`); toàn bộ `20` tệp neo `trial_record.json` và `witness.json` khớp SHA-256 từng byte.
- **Đối soát nội dung WP49 giữa báo cáo, JSON tổng hợp và raw `trial_record.json`:**
  - `oracle_sanity_ii = 1` khớp chính xác giữa `results_wp49_randomization.json` và `WP49_SOLVER_RANDOMIZATION_REPORT_VI.md` (lỗi đánh máy `2` ở bản nháp cũ đã được đính chính).
  - Thăm dò `Solver.configure` trên `8/8` backend PySAT (`g3`, `g4`, `g42`, `cd153`, `cd195`, `m22`, `mc`, `lgl`): `0/8` thay đổi thống kê tìm kiếm (`native_configure_randomization_effective = false`).
  - Thử nghiệm `set_phases` trên `g3` (5 seed `101..505` + kiểm tra lặp `101`): `same_seed_reproducible = true` ở `3/3` workload; `BitCount` (`1/5` stats, `5/5` models), `GSM` (`1/5` stats, `2/5` models), `long_preservation-24` (`3/5` stats, `4/5` models).
  - `official_runner_trials` (`10/10` trial):
    - **`BitCount`** (`5/5` `PROVEN_FEASIBLE`, `independent_validation=True`, `verified_feasible_ii=3`, `independently_certified_minimum_ii=null`, `solver_seed_applied=false`, `cgroup_isolated=false`): `end_to_end_wall_s` trung vị `0.33743s` (`0.33001s`–`0.42257s`); `wall_time_seconds` tiến trình con (`trial_record.json`) `0.15448s`–`0.21283s`; `solver_inner_s` trung vị `0.04297s` (`0.04178s`–`0.07573s`); `python_tracemalloc_peak_mib` trung vị `0.6071 MiB` (`0.6070`–`0.6071 MiB`).
    - **`GSM`** (`5/5` `PROVEN_FEASIBLE`, `independent_validation=True`, `verified_feasible_ii=4`, `independently_certified_minimum_ii=null`, `solver_seed_applied=false`, `cgroup_isolated=false`): `end_to_end_wall_s` trung vị `0.56995s` (`0.56668s`–`0.57330s`); `wall_time_seconds` tiến trình con `0.39105s`–`0.39844s`; `solver_inner_s` trung vị `0.28085s` (`0.27825s`–`0.28511s`); `python_tracemalloc_peak_mib` trung vị `1.4883 MiB` (`1.4881`–`1.4883 MiB`).
  - Tuyên bố trung thực nhất quán giữa WP49 (`10/10` `false`) và WP43 (`0/300` `true`, tức `300/300` `false`): `g3` bỏ qua `Solver.configure`, nên `5` lần lặp chính thức chỉ đo phương sai hệ thống xác định, không phải ngẫu nhiên hóa hạt giống solver.

### Tiêu chí 5: Ranh giới đối chiếu prior art WP50 — **PASS**
- **Toàn vẹn dữ liệu:** `WP50_MATCHED_BASELINES_AND_PRIOR_ART_VI.md` (`SHA-256: ce436db28e272cac38a83a39a9f524d184bdaaf1a32bfc29833e045cd477c4b9`) và `results_wp50_matched_pilot.json` (`SHA-256: 31ec3e9e2b42c7189404b9bb435c237fae435178a35d1f7561ab8130a854a127`) giữ nguyên trạng.
- **Đối soát JSON & báo cáo:**
  - `results_wp50_matched_pilot.json` chứa đúng `35` trial (`comparable_trials: 28`, `not_comparable_trials: 7`), trong đó `28/28` trial của `4` biến thể repo (`o6`, `o6_sb_twin`, `dir_g_lite_v2`, `dir_g_lite_v2_nostab`) trên `7` DFG author (`BitCount`, `GSM`, `ReverseBits`, `SHA1`, `SHA2`, `StringSearch`, `sha11`) đều có `independent_validation = true`, `comparability = COMPARABLE_M_ABSTRACT_A1`.
  - Cả `7/7` lượt chạy `SAT-MapIt Original` được đánh dấu tường minh `NOT_COMPARABLE_PHYSICAL_ISA_PC_INSTRUCTIONS` (`NOT_COMPARABLE`) vì dùng ngữ nghĩa physical ISA/assembly/PC/RA khác `M_abstract`; không tính thắng/thua gộp hai nhóm.
  - `src/cgra_original.py` được xác nhận rõ trong cả JSON (`NOT_EQUIVALENT`) và báo cáo là không tương đương với upstream Original.
  - `paper_reported_numbers` trong JSON là mảng rỗng `[]`; các số liệu tự báo cáo từ bài báo (`47.72%` của SAT-MapIt DATE 2023, speedup `30.85×`–`10,288.89×` của MonoMap DATE 2025, trạng thái `BLOCKED` cho số liệu riêng Lite và license) được tách riêng hoàn toàn trong mục “Số paper báo cáo”.

### Tiêu chí 6: Tính đầy đủ & khóa cứng preregistration WP51 — **PASS**
- **Khóa manifest & checksum:**
  - Tệp `docs/correctness_recovery/20261216t0254z/HOLDOUT_FREEZE_MANIFEST.json` có `SHA-256 = 132ccb5edcd9356d8a2a7c8a44414c79eca0add8944962c76f4e5beb90af3d7d`, `holdout_sha256 = ff8346e8b7edd6be483d6cb0ace5362d619fa5f8a22e51a97bde856ff12d0592`, `pinned_base_sha = f4bf7152a76d8b443bbeff2317b5ced824acd751`, `holdout_case_count = 23`.
  - Đối chiếu bằng script chỉ đọc xác nhận toàn bộ `23` `case_id`, `canonical_fingerprint` và `input_sha256` trong `WP51_PREREGISTERED_EVALUATION_PROTOCOL_VI.md` khớp 100% với `HOLDOUT_FREEZE_MANIFEST.json`.
- **Minh bạch lịch sử ngày 16-12-2026:** Đối chiếu `docs/official_experimental_campaign/20261216t0443z/MATCHED_BENCHMARK_RAW.jsonl` và `HOLDOUT_EVALUATION_VI.md` xác nhận đúng `15` trial cũ trên `5` ca (`sparse_recurrence-64`, `sparse_recurrence-128`, `dense_dependency-64`, `dense_dependency-96`, `dense_dependency-128`) dưới `3` biến thể cũ (`o6`, `exact_temporal_o6`, `skip_aware`), còn `18` ca khác chưa từng chạy và mọi biến thể G-Lite v2 (`dir_g_lite_v2`, `dir_g_lite_v2_nostab`, `o6_sb_twin`) chưa từng chạy trên bất kỳ ca nào.
- **Đầy đủ đặc tả giao thức:**
  - **Kênh chính (Primary Track):** `g3` xác định, `4` biến thể (`o6`, `o6_sb_twin`, `dir_g_lite_v2`, `dir_g_lite_v2_nostab`), mô hình `A1`, `R` theo manifest (mặc định `4`), `max_ii = max(30, target_ii)`, `wall_timeout = 30.0s`, `ra_timeout = 2.0s`, PAR-2 penalty `60.0s`, `5` lần lặp (`23 × 4 × 5 = 460` trial) trộn với hạt giống `20261217..20261221`, ghi nhãn `solver_seed_applied = false`, chạy trên GCP VM `cgra` với `taskset -c 0` và `systemd-run --user --scope` (`MemoryMax=8G`, yêu cầu `cgroup_isolated = true` & `cgroup_worker_membership_verified = true`).
  - **Kênh phụ tách rời (`set_phases`):** `5` hạt giống `101, 202, 303, 404, 505` trên `6` ca khó khóa tiền nghiệm (`dense_dependency-64`, `long_preservation-64`, `register_pressure_stress-64`, `resource_saturation-64`, `topology_constrained_placement-48`, `mixed_architecture-96`), tách biệt hoàn toàn khỏi bảng PAR-2/solved của kênh chính.
  - **Giả thuyết, tiêu chí dừng & chống cherry-picking:** Khóa cứng `H_primary_1`, `H_primary_2`, `H_secondary_set_phases`, giữ nguyên toàn bộ timeout/OOM/`SEARCH_LIMIT_REACHED`/kết quả âm trong mẫu số `N=23` (`460` trial), cấm sửa thuật toán/tham số sau khi mở holdout, bắt buộc kiểm định kép `strict_ra_validator` + `stage6_validator` và đủ `4` điều kiện danh sách kiểm tra cổng WP52.

### Tiêu chí 7: Tuân thủ cổng WP52 — **PASS**
- Tìm kiếm toàn bộ tên tệp chứa `wp52` hoặc `holdout` dưới `docs/` xác nhận **không có bất kỳ kết quả thực thi WP52 nào** và các thư mục witness holdout duy nhất hiện có chỉ là `15` lượt chạy cũ ngày 16-12-2026 (`o6`, `exact_temporal_o6`, `skip_aware`) trong `docs/official_experimental_campaign/20261216t0443z/witnesses/`.
- Tập frozen V3 holdout chưa từng bị G-Lite v2 thực thi và không bị mở đọc DFG đầu vào trong quá trình WP49/WP51/WP53; GCP VM `cgra` chưa được khởi động.

### Tiêu chí 8: Bảo vệ chống ghi đè WP46-03 trên các script — **PASS** *(kèm ghi chú WP50)*
- Kiểm tra trực tiếp mã nguồn và chạy thử nghiệm đối với thư mục đã tồn tại (`mktemp -d`, kiểm tra exit code và số lượng tệp tạo ra rồi dọn sạch thư mục tạm):
  - `scripts/run_wp41_factorial_ablation.py`: có `--output-dir` bắt buộc (`required=True`), `out_root.mkdir(parents=True, exist_ok=False)` trước khi chạy, ghi `git_head`. Chạy với thư mục đã tồn tại → `FileExistsError`, `exit = 1`, `0` mục tạo mới.
  - `scripts/run_wp43_linux_campaign.py`: có `--output-dir` bắt buộc, `out_root.mkdir(parents=True, exist_ok=False)` trước khi chạy, ghi `git_head`. Chạy với thư mục đã tồn tại → `FileExistsError`, `exit = 1`, `0` mục tạo mới.
  - `scripts/run_wp49_solver_randomization.py`: đã loại bỏ đường dẫn cứng vào `docs/wp48_scientific_campaign/20261217t1415z/`, có `--output-dir` bắt buộc, `out_root.mkdir(parents=True, exist_ok=False)`, ghi `git_head` vào `results_wp49_randomization.json`. Chạy với thư mục đã tồn tại → `FileExistsError`, `exit = 1`, `0` mục tạo mới.
  - `scripts/profile_wp51_glite_bottlenecks.py`: đã loại bỏ đường dẫn cứng, có `--output-dir` bắt buộc, `out_root.mkdir(parents=True, exist_ok=False)`, ghi `git_head` vào `results_wp51_profiling.json`. Chạy với thư mục đã tồn tại → `FileExistsError`, `exit = 1`, `0` mục tạo mới.
- **Ghi nhận trung thực về script WP50 (`scripts/run_wp50_matched_baselines.py`):** Tệp WP50 tại `HEAD` (`80d50b952`, không nằm trong phạm vi sửa đổi của WP49/WP51) sử dụng `--output` (mặc định trỏ vào `docs/wp48_scientific_campaign/20261217t1415z/results_wp50_matched_pilot.json` với `write_text` không kiểm tra tồn tại) và `--work-dir` (mặc định `/tmp/wp50_matched_trials` với `mkdir(parents=True, exist_ok=True)`), thay vì chuẩn `--output-dir` + `exist_ok=False` của WP46-03. Tuy nhiên script này có ghi `git_head_at_run` và `pinned_base_commit`, và dữ liệu WP50 ngày 17-12 (`31ec3e9e...`) vẫn nguyên vẹn. Cần cảnh báo rõ không chạy lại `run_wp50_matched_baselines.py` với `--output` mặc định để tránh ghi đè file lịch sử.

### Tiêu chí 9: Kết quả kiểm thử hồi quy (`pytest`) — **PASS**
- **Lệnh chạy trực tiếp (không sửa test, dùng `-p no:cacheprovider`):**
  ```bash
  /Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python -m pytest -q -p no:cacheprovider \
    tests/minimum_ii/test_mr_wp46_reproducibility.py \
    tests/minimum_ii/test_mr_wp47_glite_bound.py \
    tests/minimum_ii/test_mr_wp48_proof_adversarial.py \
    tests/minimum_ii/test_mr_*.py
  ```
- **Kết quả:** **`63 passed in 12.95s`** (`exit 0`, khớp với `63 passed in 13.13s` ghi nhận trong `pre_wp53_verification.md`, toàn bộ `16` mô-đun `tests/minimum_ii/test_mr_*.py` gồm WP16, WP17, WP18, WP19, WP26, WP27, WP28, WP31, WP33, WP34, WP35, WP38, WP40, WP46, WP47, WP48 đều PASS). Không xảy ra lỗi `ps: operation not permitted` trên `test_mr_wp38_memory_isolation.py` trong phiên môi trường này.

### Tiêu chí 10: Tách bạch mô hình `M_abstract` vs Physical ISA và `verified_feasible_ii` vs `independently_certified_minimum_ii` — **PASS**
- `WP48`, `WP49`, `WP50`, `WP51` và các JSON tương ứng (`results_wp49_randomization.json`, `results_wp50_matched_pilot.json`, `wp49_runs/*/trial_record.json`) đều tuân thủ nhất quán ranh giới:
  - Mọi chứng minh và thực nghiệm của repo áp dụng cho **`M_abstract`** (`A1`, latency `1`, không multi-hop routing/opcode/assembly/prologue/epilogue), không tự động suy rộng thành chứng nhận **Physical ISA**.
  - Mọi nghiệm đạt chuẩn kiểm định được ghi là **`verified_feasible_ii`**, còn **`independently_certified_minimum_ii`** giữ giá trị **`null`** khi chưa có chứng chỉ UNSAT độc lập loại trừ mọi `II` nhỏ hơn.

### Tiêu chí 11: Trung thực với kết quả âm & nút thắt profiling — **PASS**
- Hồ sơ chiến dịch giữ nguyên và diễn giải trung thực toàn bộ các kết quả âm:
  - **H3 (`o6_h3_quotient`) & H4 (`o6_h4a/b/ab`):** Chỉ giải `1/8` (H3) và `2/8` (H4-A/B/AB) trong WP41 ablation (`results_wp41_ablation.json`), bùng nổ `24,124`–`75,682` lazy C3 cuts trên đồ thị 24 nút (`WP39_H3_DIAGNOSIS_VI.md`, `WP40_H4_QUOTIENT_REPORT_VI.md`).
  - **Aut-SB (`o6_aut_sb`):** Giải `6/8` trong WP41 (`PAR-2 = 5.9470s`), kém hơn `o6_sb_twin` (`8/8`, `2.0136s`) trên các ca 24 nút.
  - **SB-Stab:** Không mang lại lợi ích ròng trong cohort phát triển (`dir_g_lite_v2_nostab` vượt `dir_g_lite_v2` ở WP41: PAR-2 `1.9553s` vs `2.5077s`; tương đương ở WP43: `55/60`, PAR-2 `3.07214s` vs `3.06842s`).
  - **Profiling WP51 (`results_wp51_profiling.json`):** Khớp 100% từng số giữa JSON và `WP51_PREREGISTERED_EVALUATION_PROTOCOL_VI.md`: `o6_sb` chiếm **`97.42%`–`99.95%`** trên `5/6` ca không phải star (`BitCount` `97.42%`, `GSM` `99.19%`, `long_preservation-24` `99.73%`, `scale_24` `99.92%`, `famA_med_shared_consumer_24` `99.95%`), còn `fanout_lb` chiếm **`37.37%`** trên `wp29_connected_near_star_24` (bên cạnh `62.46%` ở `o6_sb`); `high_fanout-24` chạy nhánh nhanh `pure_star` hết `0.00021s` (`0.21 ms`).

### Tiêu chí 12: Trạng thái sẵn sàng công bố tổng thể — **`READY_FOR_WP52_HOLDOUT_GATE` / `NOT_YET_SUBMISSION_READY`**
- **Phán quyết 1 (Mở cổng thí nghiệm): `READY_FOR_WP52_HOLDOUT_GATE`**
  - Toàn bộ nền tảng mã nguồn đóng băng (`src/` bất biến từ `6bf3ffa1e`), bằng chứng tái lập (`2,741/2,741`), lý thuyết (`14/14 PROVED`), trung thực phép đo (`solver_seed_applied = false`), ranh giới prior art (`NOT_COMPARABLE`), và giao thức preregistration WP51 đã đầy đủ và nhất quán để trình Chủ nhiệm đề tài phê duyệt mở cổng WP52 (sau khi hoàn tất commit WP53 + `SHA256SUMS`).
- **Phán quyết 2 (Nộp bài báo): `NOT_YET_SUBMISSION_READY`**
  - Chưa đủ điều kiện nộp bài báo khoa học do tập đánh giá độc lập ngoài mẫu (WP52 holdout) chưa được thực thi và một số giới hạn phạm vi chưa đóng.
- **Danh sách chính xác các đầu việc còn lại trước khi nộp bài:**
  1. **Thực thi cổng WP52 trên GCP VM `cgra`:** Chạy đủ `460` trial kênh chính (`23` ca holdout × `4` biến thể × `5` lặp) trên Linux `cgra` với `taskset -c 0` và `systemd-run --user --scope` (`MemoryMax=8G`), xác minh `100%` `cgroup_isolated = true` và `cgroup_worker_membership_verified = true`, kiểm định kép mọi witness bằng `strict_ra_validator` + `stage6_validator`, công khai minh bạch `5` ca từng chạy ngày 16-12 bên cạnh kết quả `N=23` và phân tầng `18` ca hoàn toàn mới.
  2. **Thực thi kênh phụ tách rời `set_phases`:** Chạy `5` hạt giống `101, 202, 303, 404, 505` trên `6` ca khó đã khóa trước (`dense_dependency-64`, `long_preservation-64`, `register_pressure_stress-64`, `resource_saturation-64`, `topology_constrained_placement-48`, `mixed_architecture-96`) qua script/cờ riêng của WP52 (không sửa `src/cgra_a1_official_runner.py` đã đóng băng và không gộp chung vào bảng PAR-2 kênh chính).
  3. **Xử lý ranh giới Physical ISA / Refinement (hoặc phạm vi hóa bài báo):** Xây dựng refinement proof / kiểm chứng trên assembler–simulator–ISA vật lý đầy đủ, **hoặc** đóng khung rõ ràng toàn bộ tuyên bố của bài báo trong mô hình `M_abstract` + phân tách minh bạch `NOT_COMPARABLE` với `SAT-MapIt Original` / `MonoMap`.
  4. **Chứng chỉ tối ưu (Optimality Certificate) hoặc giữ nguyên phạm vi `verified_feasible_ii`:** Bổ sung bộ kiểm tra/chứng chỉ UNSAT độc lập cho mọi `II` nhỏ hơn nếu muốn tuyên bố minimum-II toàn cục được chứng nhận, **hoặc** giữ nguyên trung thực chỉ tiêu **`verified_feasible_ii`** (`independently_certified_minimum_ii = null`) trong toàn bộ bảng biểu bài báo.

---

## 3. Các ghi nhận phi chặn (Non-Blocking Observations) khi kiểm tra độc lập

1. **Runner WP52 cần tuân thủ cgroup `MemoryMax=8G` và tham số WP51 thay vì gọi trực tiếp script holdout ngày 16-12:** Kiểm tra `scripts/official_campaign_vm_runner.py` cho thấy script cũ ngày 16-12-2026 gán cứng các biến thể cũ (`o0..adaptive`), `ra-timeout = 5`, dùng `mkdir(..., exist_ok=True)`, và có logic `record.setdefault("independently_certified_minimum_ii", record.get("minimum_ii") if record.get("independent_validation") is True else None)` (dòng 246–247), đồng thời `systemd-run --user --scope --property=MemoryMax=8G` trên VM cần phiên systemd user không yêu cầu `Interactive authentication required` và hỗ trợ memory controller cgroup v2. Khi mở cổng WP52, cần triển khai runner WP52 chuyên biệt với `--output-dir` bắt buộc (`exist_ok=False`), `ra_timeout=2.0`, giữ `independently_certified_minimum_ii = null` nếu không có UNSAT certificate, và kiểm tra xác nhận `cgroup_isolated=true` & `cgroup_worker_membership_verified=true` với `MemoryMax=8G` trước khi chạy `460` trial.
2. **Trạng thái script WP50 (`scripts/run_wp50_matched_baselines.py`):** Như đã nêu ở Tiêu chí 8, script WP50 chưa có cờ `--output-dir` bắt buộc (`exist_ok=False`). Không nên chạy lại script này với `--output` mặc định để tránh ghi đè `results_wp50_matched_pilot.json`.
3. **Trường `git_head` trong JSON lịch sử ngày 17-12:** Hai tệp đóng băng `results_wp49_randomization.json` và `results_wp51_profiling.json` được tạo trước khi bổ sung `git_head` vào script ở WP49/WP51 nên không chứa khóa `git_head` trong bản thân JSON ngày 17-12 (báo cáo WP49 và WP51 đã ghi rõ commit cơ sở `f9e4bc75d`/`6bf3ffa1e`); mọi lần chạy mới qua hai script đã cập nhật sẽ tự động ghi `git_head`.

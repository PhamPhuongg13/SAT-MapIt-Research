# WP51 — Phân tích nút thắt cổ chai và Giao thức đánh giá Holdout đăng ký trước (WP52)

- **Script profiling:** `scripts/profile_wp51_glite_bottlenecks.py`
- **Dữ liệu profiling (đóng băng ngày 17-12-2026):** `docs/wp48_scientific_campaign/20261217t1415z/results_wp51_profiling.json` (`SHA-256: e9b69c7fffac965aa7f323448ceb0fa6c0669e68b4b20c3014ad4ff6306b60a6`)
- **Trạng thái nguồn:** `src/` đóng băng hoàn toàn tại `6bf3ffa1e` (kế thừa qua `f9e4bc75d` và commit WP49 `37681a657`)
- **Môi trường profiling:** `macOS-14.8.1-arm64`, Python `3.15.2`, PySAT `1.9.dev25`
- **Tài liệu liên quan:** `WP48_INDEPENDENT_PROOF_REVIEW_VI.md` (`14/14 PROVED`), `WP49_SOLVER_RANDOMIZATION_REPORT_VI.md`, `WP50_MATCHED_BASELINES_AND_PRIOR_ART_VI.md`

---

## 1. Phân tích nút thắt cổ chai WP51 và quyết định đóng băng `src/`

### 1.1. Bảng đo chi tiết theo pha trên `7` benchmark tiêu biểu (`R = 4`, `max_ii = 12`, `ra_timeout = 2.0s`)

Số liệu trích xuất nguyên trạng từ `docs/wp48_scientific_campaign/20261217t1415z/results_wp51_profiling.json`:

| Case | `pure_star` | `fanout_lb` | `II` | `features_s` | `pure_star_s` | `fanout_lb_s` (`%`) | `twins_s` | `o6_sb_s` (`%`) | `total_s` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `BitCount` | `false` | `3` | `3` | `0.00002s` | — | `0.00015s` (`2.05%`) | `0.00002s` | `0.00704s` (`97.42%`) | `0.00722s` |
| `GSM` | `false` | `3` | `4` | `0.00002s` | — | `0.00028s` (`0.68%`) | `0.00004s` | `0.04166s` (`99.19%`) | `0.04200s` |
| `wp29_connected_near_star_24` | `false` | `5` | `5` | `0.00004s` | — | `0.01949s` (`37.37%`) | `0.00005s` | `0.03257s` (`62.46%`) | `0.05215s` |
| `high_fanout-24` | `true` | — | `6` | `0.00003s` | `0.00018s` | `0.00000s` | `0.00000s` | `0.00000s` | `0.00021s` (`0.21 ms`) |
| `famA_med_shared_consumer_24` | `false` | `3` | `6` | `0.00002s` | — | `0.00135s` (`0.05%`) | `0.00006s` | `2.65820s` (`99.95%`) | `2.65962s` |
| `long_preservation-24` | `false` | `2` | `8` | `0.00003s` | — | `0.00142s` (`0.25%`) | `0.00006s` | `0.55860s` (`99.73%`) | `0.56011s` |
| `scale_24` | `false` | `4` | `9` | `0.00002s` | — | `0.00091s` (`0.08%`) | `0.00005s` | `1.19733s` (`99.92%`) | `1.19831s` |

### 1.2. Phân tích định lượng và chính sách đóng băng `src/`

- **Nhánh nhanh `pure-star`:** `high_fanout-24` kết thúc trong `0.00021s` (`0.21 ms`) nhờ trình tạo trực tiếp `solve_fanout_aware_min_ii`, không cần gọi `o6_sb`.
- **Thống trị của `o6_sb` trên đồ thị không phải star:** Trong `5/6` ca `pure_star = false` (`BitCount`, `GSM`, `famA_med_shared_consumer_24`, `long_preservation-24`, `scale_24`), pha tìm kiếm exact `o6_sb` chiếm **`97.42%`–`99.95%`** tổng thời gian; đặc biệt trên các đồ thị 24 nút chi phí nằm gần như hoàn toàn ở SAT solving/encoding của `o6_sb` (`0.55860s`–`2.65820s`).
- **Trường hợp ngoại lệ `fanout_lb`:** Trên `wp29_connected_near_star_24` (đồ thị gần-star có liên thông), `certified_fanout_lower_bound_v2` chiếm `37.37%` (`0.01949s`), phần còn lại `62.46%` (`0.03257s`) vẫn nằm ở `o6_sb`.
- **Quyết định đóng băng `src/`:** Giữ nguyên **`src/` đóng băng tuyệt đối** ở `6bf3ffa1e` (đồng bộ với `f9e4bc75d` và `37681a657`) trước khi qua cổng WP52 để bảo toàn tính hợp lệ của toàn bộ bằng chứng tái lập WP46 (`2,741/2,741` checksum) và `14/14 PROVED` của WP47–WP48. Mọi tối ưu hóa `o6_sb` hay `fanout_lb` (ví dụ tinh gọn mệnh đề C3 hoặc cắt tỉa miền bổ sung) đều được **hoãn sang giai đoạn sau WP52**; nếu triển khai về sau thì phải kiểm chứng chứng minh lại và công bố như một biến thể/commit hậu-WP52 riêng biệt.

### 1.3. Lệnh tái chạy an toàn (WP46-03)

`scripts/profile_wp51_glite_bottlenecks.py` bắt buộc tham số `--output-dir` trỏ tới thư mục mới chưa tồn tại (`mkdir(parents=True, exist_ok=False)` trước khi profiling) để không ghi đè dữ liệu lịch sử ngày 17-12-2026:

```bash
/Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python   scripts/profile_wp51_glite_bottlenecks.py   --output-dir /tmp/wp51-profiling-rerun-check
```

---

## 2. Khóa tập Holdout V3 đóng băng và công khai lịch sử chạy ngày 16-12-2026

### 2.1. Neo toàn vẹn manifest đóng băng

- **Tệp manifest holdout:** `docs/correctness_recovery/20261216t0254z/HOLDOUT_FREEZE_MANIFEST.json`
  - **SHA-256 tệp manifest:** `132ccb5edcd9356d8a2a7c8a44414c79eca0add8944962c76f4e5beb90af3d7d`
  - **`holdout_sha256`:** `ff8346e8b7edd6be483d6cb0ace5362d619fa5f8a22e51a97bde856ff12d0592`
  - **`pinned_base_sha`:** `f4bf7152a76d8b443bbeff2317b5ced824acd751`
  - **`source_manifest`:** `CHALLENGE_SET_MANIFEST_V3.json` (tổng `70` ca thuộc `10` họ cấu trúc: `24 dev`, `23 val`, `23 holdout`)
- **Lưu ý tham số chạy:** `HOLDOUT_FREEZE_MANIFEST.json` chỉ khóa định danh/checksum đầu vào (không lưu `R` hay `max_ii` từng ca); runner chiến dịch `scripts/official_campaign_vm_runner.py` mặc định `R = 4` (nếu ca không chỉ định khác trong manifest) và `max_ii = max(30, target_ii)`.

### 2.2. Danh sách đầy đủ `23` ca Holdout V3 đã khóa

| # | `case_id` | Họ (`family`) | `canonical_fingerprint` | `input_sha256` |
|---:|---|---|---|---|
| 1 | `sparse_recurrence-64` | `sparse_recurrence` | `3a0b91f7a5743310b953cc54a9e751b65cf837fc5447aa909da300a55ef9c260` | `f92075ac9a10de07dbf21eb82f2a1b52fd6fa4d0a80b27e7e6a5f4a12ce84475` |
| 2 | `sparse_recurrence-128` | `sparse_recurrence` | `791a6b48196b4a7fbdbd83ea3483824468689a2ee54f80238fc9d3bc82768b48` | `faa319ab7dae2d05fd1cb76f7a860f239b0c0ac1234b3513d7afe06d08029d31` |
| 3 | `dense_dependency-64` | `dense_dependency` | `040f4de3d5553f740133043e34f816946e517cf54e6745b59581be9b2ebba7ab` | `67eeca6bae9115bace67782067452a3b4505a746ddc8b156ebecca00e6665712` |
| 4 | `dense_dependency-96` | `dense_dependency` | `abfa6a54c660807d898732628de59335eb43a197c3eae0a80bcba373c637b2bb` | `95047f83b38fc11cf90a24a8376ccf8da1c8e151723459e4c5fec402e131bbcc` |
| 5 | `dense_dependency-128` | `dense_dependency` | `43a0098df059987f12768302d91c3bbd1c4fa4c9d7ce455739e564ab70526878` | `2b2f0e6083cb1ea321790bee339d37a742da4c780a9e3f5aa6a6ccbee1ba3730` |
| 6 | `high_fanout-64` | `high_fanout` | `d8d23ca74c36f3c84e8ca3a49257eea423a0ba57e004acfbf0ebf1c3b9ae568c` | `4ae2aa3f98dd60d7e540fcdeda161eb908939b2f85c3e201373bc8127208b60a` |
| 7 | `high_fanout-96` | `high_fanout` | `330cef9654f9ce367bd355bcdb658a233f70f4044894a92d10bad0d617a1f80d` | `dd06562d4f4a95f27da7a07ff787d9f32b4bc4717e60d757d1d81a8f091711d5` |
| 8 | `long_preservation-16` | `long_preservation` | `b2ed4bfd67982a05dfb54363d2f3e19c6da7a74cf0a4dbb265c511a6aded8856` | `081a1f005bd1a2363f88774486d3e8d23bdefd0867e5a8af1e30ecf08c4bce84` |
| 9 | `long_preservation-32` | `long_preservation` | `1eba84267c54fa01a4adf81944d803f4e35969dc2ce3a290d94c59cba150012c` | `76ef8d8cc871a2512f03b9e69436b7422eb967fceb36ddfdb083dae2fcaaa8a7` |
| 10 | `long_preservation-64` | `long_preservation` | `9c2d9080ae8eec8fbae703d8e9e9389a2ba24263634f88522a949f099c106cc0` | `8fbebf986bb32c02532c4e96e11e71fe5fc9dbed9074808f76e9e1b1972151e3` |
| 11 | `resource_saturation-16` | `resource_saturation` | `da29292f13d4fd25308efb425ec7e93003d0ed2523cc290074a1e85a3fc2d22e` | `68846c9dfe646692acc70f33359551ab4653ba33126129a07eb50a1a2d28b3da` |
| 12 | `resource_saturation-64` | `resource_saturation` | `cff4701eb52a973194ea14a8fde3516c3458ef8a24fa4d44d6aa8c9a76780f47` | `78ed369a5e91b3f7b7dcfc331c22b56f8a91a265868b207a24bd2885e46ccb4e` |
| 13 | `register_pressure_stress-32` | `register_pressure_stress` | `1dbea8621d80a20c8bceb4ac5072b47d8d1e34ae8bd5a1d1c362bb500d4c02c9` | `15e55ca60ed631d6249caac38bd3b8fd023dc46ba868d3eebbc935b00662a828` |
| 14 | `register_pressure_stress-48` | `register_pressure_stress` | `ff616aae20266ed90091b62af9f4bc3c10ba15530320eae5d322e4c88bb7b4f9` | `c369fc75bc64d13981165619415018799283b4a08ffabfed24c5424bf52c7c5d` |
| 15 | `register_pressure_stress-64` | `register_pressure_stress` | `7d863af97406283e9d38fcaaa2646f9c0bbe3a2d4dc7c7c537519605f968e716` | `a4ee04114234a4cb7ea9b3df7eb829df1e7b76a9f0414c32d14996c636e0e821` |
| 16 | `register_pressure_stress-128` | `register_pressure_stress` | `04c7c0245afeb1de881ab060d037e8dba6c1672ea4411a182eca490a3ecedac5` | `e6a94d8976da3db2af4a31f94b7e01ff5b2536942fbc54c1aa351c7b158c3a31` |
| 17 | `topology_constrained_placement-48` | `topology_constrained_placement` | `50cd56759f21bc4df6736b66fd90760e5326091ca31e03bfc5e0e74cc6c0a410` | `482d191b348df8fdb08c6bb2ad86792fa2cfb2d130a76b1c0fe57d483524282d` |
| 18 | `dependent_planted_feasible-16` | `dependent_planted_feasible` | `838b8d866f2731e4b67dec351fc20da0771da258e6c201de2e0a6658bdb0f18f` | `fa2107fab55d311a38301e992bf41b1c685607c51c5d46cdcdc5e5658cab49df` |
| 19 | `dependent_planted_feasible-48` | `dependent_planted_feasible` | `d0dc34d14eca449831550e4c992095fa88395ae07296b9db35ffd44e73f20b67` | `61007c8ebcc15a69c714bf9c00f4a8ce31ea61e224650387eb0fd514791ac7f3` |
| 20 | `dependent_planted_feasible-128` | `dependent_planted_feasible` | `dea581ec93d64b2bbb967f790581c65622175e5fa4fc00c78e5f8564b4496b38` | `7f1ce5f1b6bffc935ee99009c2d2187ff312b8fafc7143cebc5f07360dbf4b58` |
| 21 | `tight_lb_unsat_candidate-128` | `tight_lb_unsat_candidate` | `34e34d004c1f9fbefb0ba3a1ed918128c3aa0f9c3b574ad59060fda8486c2f3d` | `d416837c53b23b8a59b7e0273fd6b700426e99a87ff401c11d2182d69e47854d` |
| 22 | `mixed_architecture-16` | `mixed_architecture` | `e42ec25038dccc289e46601169d9a82d85729e67764798ab6b4b485dd2cdfc15` | `5ac74910f412a5d2e165c01ea506e4bc278efd568b78e090d620b9c793ca4206` |
| 23 | `mixed_architecture-96` | `mixed_architecture` | `caf81b9ec42e7e0130abeabd21cd9bf81ddc8a36411e9d8abbee723ecc766dd6` | `87eaf3158022c06c80d22a6a6b2d31af8fa41468d21bc2c52872acfc1c80ca41` |

### 2.3. Công khai minh bạch lịch sử chạy ngày 16-12-2026

Theo hồ sơ `docs/official_experimental_campaign/20261216t0443z/MATCHED_BENCHMARK_RAW.jsonl` và `docs/official_experimental_campaign/20261216t0443z/HOLDOUT_EVALUATION_VI.md`:
- Đã từng có **`15` trial cũ** trên **`5` ca** holdout (`sparse_recurrence-64`, `sparse_recurrence-128`, `dense_dependency-64`, `dense_dependency-96`, `dense_dependency-128`) dưới `3` biến thể cũ (`o6`, `exact_temporal_o6`, `skip_aware`):
  - `sparse_recurrence-128`: `PROVEN_FEASIBLE` tại `II = 128` trên `o6` (`0.708s`) và `skip_aware` (`0.789s`), `UNKNOWN` trên `exact_temporal_o6`.
  - `sparse_recurrence-64`: `SEARCH_LIMIT_REACHED` × `3` biến thể.
  - `dense_dependency-64`, `dense_dependency-96`, `dense_dependency-128`: `UNKNOWN`, `worker_error` / `lease timeout`, và `wall_timeout`.
- **`18` ca holdout còn lại chưa bao giờ được thực thi.**
- **Toàn bộ các biến thể G-Lite v2 (`dir_g_lite_v2`, `dir_g_lite_v2_nostab`, `o6_sb_twin`) chưa từng chạm tới bất kỳ ca nào trong `23` ca holdout.** Khi báo cáo WP52 sau này, `5` ca từng xuất hiện trong lần chạy ngày 16-12-2026 phải được tách chú thích minh bạch (bên cạnh kết quả gộp toàn bộ `N = 23` và phân tầng `18` ca chưa từng chạm tới).

---

## 3. Đặc tả Nhánh Chính (Primary Track — Deterministic `g3`)

- **Biến thể (`4` cấu hình `M_abstract` lõi):** `o6`, `o6_sb_twin`, `dir_g_lite_v2`, `dir_g_lite_v2_nostab`.
- **Mô hình & tham số khóa trước:**
  - Hợp đồng mô hình: `A1` (`M_abstract` + allocator đăng ký hữu hạn trong `src/cgra_a1_official_runner.py`).
  - `R`: theo từng ca trong manifest V3 (mặc định `R = 4` nếu manifest không chỉ định).
  - `max_ii`: khóa trước thành `max(30, target_ii)` từ `CHALLENGE_SET_MANIFEST_V3.json` trước khi chạy.
  - Giới hạn thời gian: `wall_timeout = 30.0s`, `ra_timeout = 2.0s`.
  - Điểm phạt PAR-2: `60.0s` (`2 × wall_timeout`) cho mọi trial không đạt `PROVEN_FEASIBLE` + kiểm định hợp lệ độc lập.
- **Số lần lặp & trộn thứ tự thực thi:**
  - `5` lần lặp xác định trên toàn bộ lưới (`23 ca × 4 biến thể × 5 lần = 460` trial).
  - Danh sách job của từng lần lặp được trộn bằng các hạt giống cố định `20261217, 20261218, 20261219, 20261220, 20261221`.
  - Ghi nhãn tường minh **`solver_seed_applied = false`** (theo kết luận WP49, `5` lần lặp chỉ đo **phương sai hệ thống xác định**, không phải ngẫu nhiên hóa solver).
- **Phần cứng & cô lập tiến trình:**
  - Chạy trên Linux GCP VM `cgra`, gắn đơn nhân `taskset -c 0`.
  - Mỗi trial chạy trong scope cgroup v2 riêng qua `systemd-run --user --scope` với `MemoryMax=8G`, bắt buộc xác minh qua bản ghi runner/scope ngoài rằng `cgroup_isolated = true` và `cgroup_worker_membership_verified = true`.

---

## 4. Đặc tả Nhánh Độ Nhạy Phụ Tách Rời (`set_phases`)

- **Nguyên tắc tách rời tuyệt đối:** Nhánh `set_phases` là thí nghiệm phụ đo độ nhạy quỹ đạo tìm kiếm; **tuyệt đối không gộp chung** vào bảng PAR-2 hay tỷ lệ solved của Nhánh Chính `g3`.
- **Cơ chế thực thi:**
  - Sử dụng `Solver.set_phases(seeded_phases)` trên `g3` với `5` hạt giống `101, 202, 303, 404, 505`.
  - Thực hiện thông qua cờ/script riêng của giai đoạn WP52 (vì `src/cgra_a1_official_runner.py` đã đóng băng và luôn đặt `solver_seed_applied = False`).
- **Tập con cứng `6` ca được khóa tiền nghiệm (A Priori Locked 6-Case Hard Subset):**
  Lựa chọn thuần túy từ siêu dữ liệu họ cấu trúc và kích thước trong `HOLDOUT_FREEZE_MANIFEST.json`, **không** mở đọc nội dung đồ thị holdout hay chọn lọc hậu nghiệm:

| # | `case_id` | Họ cấu trúc | Lý do khóa tiền nghiệm |
|---:|---|---|---|
| 1 | `dense_dependency-64` | `dense_dependency` | Họ phụ thuộc dày đặc ở quy mô 64 nút không tầm thường. |
| 2 | `long_preservation-64` | `long_preservation` | Ca preservation dài nhất trong holdout (trên dev `long_preservation-24` từng ghi nhận `distinct_stats = 3/5` trong WP49). |
| 3 | `register_pressure_stress-64` | `register_pressure_stress` | Ca áp lực thanh ghi quy mô trung-lớn (64 nút). |
| 4 | `resource_saturation-64` | `resource_saturation` | Ca bão hòa tài nguyên lớn nhất trong holdout. |
| 5 | `topology_constrained_placement-48` | `topology_constrained_placement` | Ca duy nhất đại diện họ ràng buộc topology trong holdout. |
| 6 | `mixed_architecture-96` | `mixed_architecture` | Ca kiến trúc hỗn hợp quy mô lớn (96 nút). |

- **Lý giải bao phủ:** Bộ `6` ca bao phủ `6` họ thử thách cấu trúc tách biệt, tránh các ca nhỏ tầm thường (`16` nút), tránh nhánh nhanh pure-star (`high_fanout`) vốn giải quyết trực tiếp không qua SAT search, và tránh ca bất khả thi cận dưới tầm thường (`tight_lb_unsat_candidate-128`).

---

## 5. Giả thuyết, Chỉ tiêu đánh giá và Quy tắc chống chọn lọc (Anti-Cherry-Picking)

### 5.1. Giả thuyết đăng ký trước

- **`H_primary_1`:** Trên tập holdout `23` ca dưới cùng hợp đồng `A1` và `wall_timeout = 30.0s`, `dir_g_lite_v2` và `dir_g_lite_v2_nostab` đạt số ca giải được (`solved count`) cao hơn và giá trị `mean PAR-2` thấp hơn `o6`, với **`0` witness không hợp lệ**.
- **`H_primary_2`:** So sánh trung lập giữa `dir_g_lite_v2`, `dir_g_lite_v2_nostab` và `o6_sb_twin` để kiểm định ngoài mẫu (out-of-sample) xem hiệu ứng tương đương/trung tính của `SB-Stab` ghi nhận ở WP43 có tiếp tục giữ nguyên hay không.
- **`H_secondary_set_phases`:** Trên tập con cứng `6` ca đã khóa, `set_phases` với `5` seed `101..505` tạo ra đa dạng quỹ đạo tìm kiếm đo được (`conflicts`, `decisions`, hoặc phương sai thời gian wall) trong khi bảo toàn **`100%` tính đúng đắn qua validator**.

### 5.2. Chỉ tiêu chính và phụ (Endpoints)

- **Chỉ tiêu chính (Primary Endpoints):**
  1. **Số ca giải được hợp lệ (`Solved count`):** Số ca có trạng thái `PROVEN_FEASIBLE` **VÀ** `independent_validation == true`, yêu cầu bắt buộc **`0` witness sai**.
  2. **`Mean PAR-2`:** Trung bình điểm PAR-2 (`wall_time_seconds` nếu giải hợp lệ trong hạn, ngược lại phạt `60.0s`), kèm trung vị và khoảng tứ phân vị (IQR) của `inner_time_seconds` và `wall_time_seconds` phân tầng theo từng họ cấu trúc.
- **Chỉ tiêu phụ (Secondary Endpoints):**
  - Đỉnh bộ nhớ cgroup v2 `cgroup_memory_peak_mib` (trung vị và cực đại).
  - Tách biệt rạch ròi giữa **`verified_feasible_ii`** (II khả thi có witness được validator chấp nhận) và **`independently_certified_minimum_ii`** (mặc định **`null`** trừ khi tồn tại chứng chỉ UNSAT độc lập bao phủ toàn bộ các `II` nhỏ hơn).
  - Bảng phân loại lỗi đầy đủ: `WALL_TIMEOUT`, `SEARCH_LIMIT_REACHED`, `RA_TIMEOUT`, `UNKNOWN`, `OUTER_TIMEOUT`; lưu ý ca `tight_lb_unsat_candidate-128` được dự báo rơi vào `TRIVIAL_BOUND_UNSAT` / bất khả thi dưới `RecMII`.

### 5.3. Quy tắc chống chọn lọc (Anti-Cherry-Picking Rules)

1. Giữ nguyên toàn bộ trial `WALL_TIMEOUT`, `OOM`, `SEARCH_LIMIT_REACHED`, kết quả âm tính hoặc hòa trong mẫu số đầy đủ **`N = 23` (`460` trial nhánh chính)**.
2. Cấm tuyệt đối tinh chỉnh tham số, sửa thuật toán hoặc thay đổi biến thể sau khi đã mở khóa chạy tập holdout.
3. Mọi lần chạy bắt buộc chỉ định `--output-dir` mới hoàn toàn (tuân thủ WP46-03).
4. Mọi witness thành công bắt buộc qua kiểm định kép độc lập **`strict_ra_validator`** và **`stage6_validator`**.

---

## 6. Danh sách kiểm tra cổng WP52 (WP52 Gate Checklist)

Không được phép mở/chạy tập holdout V3 hay khởi động GCP VM `cgra` cho tới khi thỏa mãn đồng thời cả `4` điều kiện sau:

1. [ ] Ba commit sạch tuần tự (`WP49` → `WP51` → `WP53`) hoàn tất trên nhánh `agy/wp48-53-consolidation-20261217` với `git diff 6bf3ffa1e..HEAD -- src/` rỗng.
2. [ ] Khóa toàn vẹn `docs/wp48_scientific_campaign/20261217t1415z/SHA256SUMS` đạt `118/118 OK` (`0` sai lệch).
3. [ ] Có văn bản phê duyệt rõ ràng từ Chủ nhiệm đề tài (Principal Investigator) cho phép mở cổng WP52.
4. [ ] GCP VM `cgra` được khởi động và kiểm tra xác nhận cô lập cgroup v2 (`systemd-run --user --scope`, `MemoryMax=8G`, `taskset -c 0`) trước khi phát chạy thử nghiệm chính thức.

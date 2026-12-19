# WP49 — Báo cáo điều tra ngẫu nhiên hóa solver và tính toàn vẹn phép đo

- **Script:** `scripts/run_wp49_solver_randomization.py`
- **Dữ liệu gốc (đóng băng ngày 17-12-2026):** `docs/wp48_scientific_campaign/20261217t1415z/results_wp49_randomization.json` và thư mục `docs/wp48_scientific_campaign/20261217t1415z/wp49_runs/` (`10` trial, `110` tệp)
- **Commit cơ sở & đóng băng `src/`:** base commit `f9e4bc75d` (`src/` đóng băng tại `6bf3ffa1e`)
- **Môi trường chạy:** `macOS-14.8.1-arm64`, Python `3.15.2`, PySAT `1.9.dev25` (giữ nguyên mặc định `g3` cho các chiến dịch đối chiếu chính thức).

## 1. Vì sao WP43 và WP49 đều có `solver_seed_applied = false`?

1. Trong `src/cgra_a1_official_runner.py`, cờ `solver_seed_applied` được ghi tường minh là `false` (`False`) vì cấu hình mặc định `g3` không truyền `--seed` vào C++ solver nội bộ (`solver_seed_applied = false` trên `0/300` — tức `300/300` trial có giá trị `false` — trong WP43 và `10/10` trial trong `official_runner_trials` của WP49).
2. Khi thăm dò trực tiếp toàn bộ `8` backend PySAT (`g3`, `g4`, `g42`, `cd153`, `cd195`, `m22`, `mc`, `lgl`) qua `Solver.configure({'rnd_seed': s, 'rnd_freq': 0.1})` và `Solver.configure({'seed': s})` trên bài 3-SAT ngẫu nhiên nhiều nghiệm:
   - **`0/8` backend thay đổi quỹ đạo tìm kiếm** (`distinct_stats_across_5_seeds = 1/5`, `distinct_models_across_5_seeds = 1/5`, `native_configure_randomization_effective = false` trên cả `8` backend).
   - `g3` bỏ qua `Solver.configure` đối với seed ngẫu nhiên; việc truyền `--seed` trong WP36/WP43 chỉ tác động đến thứ tự trộn danh sách job (`random.Random(seed).shuffle(jobs)`).
   - **Tuyên bố trung thực về phép đo:** Do `solver_seed_applied = false` trên `10/10` `official_runner_trials` của WP49 (cũng như `300/300` trial `solver_seed_applied = false` trong WP43) và `g3` bỏ qua `Solver.configure`, các lần chạy lặp lại trong các chiến dịch dùng `g3` mặc định chỉ là **phép đo lặp xác định để lượng hóa phương sai hệ thống (deterministic system variance)**, **không phải** phép đo phương sai theo hạt giống ngẫu nhiên độc lập của SAT solver.

## 2. Cơ chế ngẫu nhiên pha khởi tạo (`set_phases`)

Trước khi đo `set_phases`, script thực hiện kiểm tra tính hợp lệ tối thiểu trên ca oracle nhỏ (`minimum_ii_oracle([0, 1, 2], [(0, 1, 0), (0, 2, 0)], {0: {1, 2}, 1: {0, 2}, 2: {0, 1}}, model="A1", registers=4, max_ii=4)`), ghi nhận **`oracle_sanity_ii = 1`** trong `results_wp49_randomization.json` (đính chính lỗi đánh máy `2` ở bản nháp trước).

Khi thử nghiệm `Solver.set_phases(seeded_phases)` trên `g3` với `5` seed (`101, 202, 303, 404, 505`, kèm kiểm tra lặp lại `seed = 101` để xác minh tính tái lập):
- **`BitCount` (`II=3`, `vars=199`, `clauses=3997`):** `same_seed_reproducible = true`, `distinct_models_across_5_seeds = 5/5`, `distinct_stats_across_5_seeds = 1/5` (cùng `12` conflicts / `135` decisions nhưng tìm ra `5` model khác nhau).
- **`GSM` (`II=4`, `vars=2032`, `clauses=82262`):** `same_seed_reproducible = true`, `distinct_models_across_5_seeds = 2/5`, `distinct_stats_across_5_seeds = 1/5` (`219` conflicts / `1673` decisions).
- **`long_preservation-24` (`II=8`, `vars=12232`, `clauses=1680756`):** `same_seed_reproducible = true`, **`distinct_stats_across_5_seeds = 3/5`** (`105` conflicts; `decisions` biến thiên trong `{10028, 10030, 10031}`), **`distinct_models_across_5_seeds = 4/5`**.

## 3. Đối soát `official_runner_trials` (`wp49_runs/` và `results_wp49_randomization.json`)

Cấu hình runner chính thức: `src.cgra_a1_official_runner`, biến thể `dir_g_lite_v2`, mô hình `A1`, `R = 4` (`--register-count 4`), `max_ii = 12`, `wall_timeout = 10s`, `ra_timeout = 2s`, `5` lần lặp với `--seed` nhận các giá trị `101, 202, 303, 404, 505` cho hai DFG `BitCount` và `GSM` (`10` trial trong `docs/wp48_scientific_campaign/20261217t1415z/wp49_runs/`).

### 3.1. Bảng tổng hợp theo DFG

| Case | Số trial | Trạng thái & kiểm định | `verified_feasible_ii` | `independently_certified_minimum_ii` | `solver_seed_applied` | `cgroup_isolated` | `end_to_end_wall_s` trung vị (biên độ) | `wall_time_seconds` tiến trình con (`trial_record.json`) | `solver_inner_s` trung vị (biên độ) | `python_tracemalloc_peak_mib` trung vị (biên độ) |
|---|---:|---|---:|---:|---|---|---|---|---|---|
| `BitCount` | `5/5` | `PROVEN_FEASIBLE` (`independent_validation=True` ở `5/5` `trial_record.json`) | `3` | `null` | `false` (`5/5`) | `false` (`5/5`) | `0.33743s` (`0.33001s`–`0.42257s`) | `0.15448s`–`0.21283s` | `0.04297s` (`0.04178s`–`0.07573s`) | `0.6071 MiB` (`0.6070`–`0.6071 MiB`) |
| `GSM` | `5/5` | `PROVEN_FEASIBLE` (`independent_validation=True` ở `5/5` `trial_record.json`) | `4` | `null` | `false` (`5/5`) | `false` (`5/5`) | `0.56995s` (`0.56668s`–`0.57330s`) | `0.39105s`–`0.39844s` | `0.28085s` (`0.27825s`–`0.28511s`) | `1.4883 MiB` (`1.4881`–`1.4883 MiB`) |

*Ghi chú tách biệt chứng chỉ:* Cả `10/10` trial đều đạt `PROVEN_FEASIBLE` với `independent_validation = true` trên witness đầu ra, nhưng `independently_certified_minimum_ii = null` (chưa kèm chứng chỉ UNSAT độc lập cho mọi `II` nhỏ hơn); `worker_vmhwm_mib = null` và `cgroup_memory_peak_mib = null` do chạy cục bộ trên macOS không có Linux cgroup v2.

### 3.2. Chi tiết từng trial (`10/10` đối soát 1-1 giữa JSON tổng hợp và `wp49_runs/`)

| Thư mục (`wp49_runs/`) | `seed` | `status` (`independent_validation`) | `verified_feasible_ii` | `solver_seed_applied` | `end_to_end_wall_s` | `wall_time_seconds` (gốc) | `solver_inner_s` | `python_tracemalloc_peak_mib` | `exit_code` |
|---|---:|---|---:|---|---:|---:|---:|---:|---:|
| `BitCount__r1` | `101` | `PROVEN_FEASIBLE` (`True`) | `3` | `false` | `0.37171s` | `0.15832s` | `0.04297s` | `0.6070 MiB` | `0` |
| `BitCount__r2` | `202` | `PROVEN_FEASIBLE` (`True`) | `3` | `false` | `0.33001s` | `0.15448s` | `0.04212s` | `0.6071 MiB` | `0` |
| `BitCount__r3` | `303` | `PROVEN_FEASIBLE` (`True`) | `3` | `false` | `0.33743s` | `0.15925s` | `0.04178s` | `0.6071 MiB` | `0` |
| `BitCount__r4` | `404` | `PROVEN_FEASIBLE` (`True`) | `3` | `false` | `0.42257s` | `0.21283s` | `0.07573s` | `0.6071 MiB` | `0` |
| `BitCount__r5` | `505` | `PROVEN_FEASIBLE` (`True`) | `3` | `false` | `0.33502s` | `0.15863s` | `0.04377s` | `0.6070 MiB` | `0` |
| `GSM__r1` | `101` | `PROVEN_FEASIBLE` (`True`) | `4` | `false` | `0.57079s` | `0.39600s` | `0.28262s` | `1.4881 MiB` | `0` |
| `GSM__r2` | `202` | `PROVEN_FEASIBLE` (`True`) | `4` | `false` | `0.57330s` | `0.39844s` | `0.28511s` | `1.4881 MiB` | `0` |
| `GSM__r3` | `303` | `PROVEN_FEASIBLE` (`True`) | `4` | `false` | `0.56939s` | `0.39603s` | `0.28085s` | `1.4883 MiB` | `0` |
| `GSM__r4` | `404` | `PROVEN_FEASIBLE` (`True`) | `4` | `false` | `0.56668s` | `0.39105s` | `0.27825s` | `1.4883 MiB` | `0` |
| `GSM__r5` | `505` | `PROVEN_FEASIBLE` (`True`) | `4` | `false` | `0.56995s` | `0.39332s` | `0.27908s` | `1.4883 MiB` | `0` |

## 4. Kết luận chính sách cho WP51 và hướng dẫn tái chạy an toàn (WP46-03)

- **Chính sách WP51/WP52:** Giữ nguyên backend `g3` xác định cho luồng đối chiếu chính (không sửa `src/` hay backend mặc định), ghi nhãn trung thực `solver_seed_applied = false` và gọi `5` lần lặp chính thức là **lặp đo phương sai hệ thống**; nếu đánh giá độ nhạy theo hạt giống bằng `set_phases`, tách thành nhánh phụ riêng biệt và tuyệt đối không gộp chung vào bảng PAR-2/solved của nhánh chính.
- **Bảo vệ chống ghi đè (WP46-03):** `scripts/run_wp49_solver_randomization.py` bắt buộc truyền `--output-dir` trỏ tới một thư mục **chưa tồn tại** (`mkdir(parents=True, exist_ok=False)` trước mọi phép đo); nếu thư mục đã tồn tại, script thoát với `FileExistsError` và mã lỗi khác `0`. Tuyệt đối không trỏ lại vào `docs/wp48_scientific_campaign/20261217t1415z/`.

```bash
/Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python   scripts/run_wp49_solver_randomization.py   --output-dir /tmp/wp49-rerun-check
```

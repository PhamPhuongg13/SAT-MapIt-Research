# WP43 — LINUX DEVELOPMENT CAMPAIGN REPORT (`cgra`)

- **Môi trường:** GCP VM `cgra` (`c4-highcpu-8`, Linux x86_64, Python 3.10.12), ghim CPU (`taskset -c 0`), cách ly cgroup v2 từng trial (`systemd-run --user --scope`).
- **Commit thực thi:** `8bb2ed2982473e49f6676580f3932145e7546edf` (cả `wp43_linux_cgroup_proof.json` lẫn `300` trial WP43 đều được chạy trực tiếp trên VM `cgra` tại commit này trước khi thu hoạch và commit kết quả tại `6fcf31c37e628a5526deabd2822d6cac202fa919`).
- **Cấu hình:** `12` workloads × `5` variants × `5` lần lặp = **`300` trials**, `wall_timeout = 12.0s`, `PAR-2 penalty = 24.0s`.
- **Bằng chứng cách ly cgroup:** [wp43_linux_cgroup_proof.json](file:///Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/overnight-opt/docs/wp38_consolidation_campaign/20261217t1135z/wp43_linux_cgroup_proof.json) (`64 MiB` → `71,221,248 bytes`; `1 MiB` → `4,792,320 bytes`). Trong `300/300` trial WP43 (`isolated_cgroup_count = 60/60` mỗi variant), `157/299` bước chuyển giảm `cgroup_memory_peak_mib` (biên độ `11.65 MiB` – `82.53 MiB`).
- **Trạng thái VM sau thu hoạch:** **`TERMINATED`**.

## 1. Bảng tổng hợp theo Variant (60 trials / variant)

| Variant | Solved | PAR-2 (s) | Median Inner (s) | IQR Inner (s) | Median VmHWM (MiB) | Median Isolated Cgroup (MiB) | Paired Speedup vs `o6` |
|---|---:|---:|---:|---:|---:|---:|---:|
| **`dir_g_lite_v2`** | **55/60** | **3.06842** | **0.06420** | 1.93686 | 28.559 | **20.812** | 0.9839x |
| **`dir_g_lite_v2_nostab`** | **55/60** | 3.07214 | 0.06446 | 1.94733 | 28.496 | 21.023 | 0.9962x |
| `o6_sb_twin` | **55/60** | 3.15626 | 0.16241 | **1.90900** | 29.297 | 26.711 | **1.0208x** |
| `dir_g_bound_sbtwin` | **55/60** | 3.16899 | 0.17130 | 1.96799 | 29.332 | 26.242 | 0.9913x |
| `o6` | 40/60 | 8.80314 | 0.05566 | 2.65923 | **28.227** | 20.584 | 1.0000x |

- **`260/260`** nghiệm `PROVEN_FEASIBLE` đạt `independent_validation = True` (`0` invalid witness); `famC_small_random_nontwin_16` đạt `SEARCH_LIMIT_REACHED` trên cả 5 variant (`25` trials); `o6` thêm `15` `WALL_TIMEOUT` trên `wp29_connected_near_star_24`, `high_fanout-24`, `famA_med_shared_consumer_24`.
- **`solver_seed_applied`:** `0/300` (`False` toàn bộ — 5 lần lặp là lặp đo lường deterministic).

## 2. Kết quả theo từng Workload (Median Inner Time, 5 reps)

| Workload | `o6` | `o6_sb_twin` | `dir_g_lite_v2_nostab` | `dir_g_lite_v2` | `dir_g_bound_sbtwin` |
|---|---:|---:|---:|---:|---:|
| `BitCount` (`R=4`) | 0.0201s | **0.0182s** | 0.0193s | 0.0306s | 0.0195s |
| `GSM` (`R=4`) | 0.1736s | **0.1624s** | 0.1696s | 0.1750s | 0.1713s |
| `famB_tiny_twin_chains_6` (`R=4`) | 0.0462s | **0.0458s** | 0.0466s | 0.0465s | 0.0469s |
| `wp32_mesh_3x3_self_rec_R0` (`R=0`) | 0.0480s | **0.0472s** | 0.0490s | 0.0483s | 0.0482s |
| `wp32_king_3x3_loop_carried_R1` (`R=1`) | 0.0631s | **0.0628s** | 0.0645s | 0.0642s | 0.0653s |
| `wp32_directed_asym_2x2_R2` (`R=2`) | 0.0450s | **0.0440s** | 0.0446s | 0.0448s | 0.0456s |
| `wp29_connected_near_star_24` (`R=4`) | TIMEOUT | 0.2705s | **0.2646s** | 0.2657s | 0.3245s |
| `high_fanout-24` (`R=4`) | TIMEOUT | 1.1891s | 0.0429s | **0.0426s** | 1.1440s |
| `famA_med_shared_consumer_24` (`R=4`) | TIMEOUT | **3.6275s** | 3.6409s | 3.6407s | 3.6614s |
| `long_preservation-24` (`R=4`) | 3.5741s | **1.9572s** | 1.9937s | 2.0019s | 2.0158s |
| `scale_24` (`R=4`) | **3.8464s** | 3.9183s | 4.0084s | 3.9639s | 3.9725s |
| `famC_small_random_nontwin_16` (`R=4`) | LIMIT | LIMIT | LIMIT | LIMIT | LIMIT |

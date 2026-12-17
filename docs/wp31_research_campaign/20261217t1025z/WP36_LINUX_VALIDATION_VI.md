# WP36 — LINUX VM VALIDATION REPORT (`cgra`)

- **Môi trường:** GCP VM `cgra` (`c4-highcpu-8`, Linux x86_64, Python 3.10.12), ghim CPU (`taskset -c 0`), process độc lập mỗi lượt, cgroup memory isolation.
- **Commit thực thi:** `c37996b2acbe12597950bb865110f2b0f48ba85e`
- **Cấu hình:** `10` workload × `5` variant × `5` lần lặp độc lập (seeds `20261217..20261221`) = **`250` trials**, `wall_timeout = 15.0s`, `PAR-2 penalty = 30.0s`.
- **Dữ liệu gốc:** `docs/wp31_research_campaign/20261217t1025z/results_wp36_linux.json` và `docs/wp31_research_campaign/20261217t1025z/wp36_linux_validation/`
- **Trạng thái VM sau khi thu hoạch:** **`TERMINATED`** (đã kiểm tra qua `gcloud compute instances describe`).

## 1. Bảng tổng hợp theo Variant (50 trials / variant)

| Variant | Solved | PAR-2 (s) | Median Inner (s) | IQR Inner (s) | Median Outer (s) | Median Cgroup Peak (MiB) | Median RSS (MiB) | Paired Speedup vs `o6` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `dir_g_lite_v2` | **50/50** | **1.00369** | **0.16509** | 1.49402 | **0.34281** | 191.793 | 31.242 | 1.0006x |
| `dir_g_lite` | **50/50** | 1.07697 | 0.43162 | 1.49940 | 0.59667 | 191.793 | 31.172 | 1.0096x |
| `o6_sb_twin` | **50/50** | 1.08515 | 0.43162 | **1.46354** | 0.60229 | 191.793 | 37.912 | **1.0511x** |
| `o6` | 35/50 | 9.77076 | 0.13284 | 2.66846 | 0.32493 | 198.102 | **29.395** | 1.0000x |
| `o6_aut_sb` | 35/50 | 9.79873 | 0.26296 | 2.75473 | 0.45570 | 191.793 | 32.848 | 0.9692x |

- **`solver_seed_applied`:** `0/250` (`False` trên toàn bộ lượt vì solver SAT nền Glucose3 không áp dụng seed ngẫu nhiên ngoài thứ tự biến/clause xác định).
- **Validator độc lập:** `220/220` nghiệm `PROVEN_FEASIBLE` đều đạt `independent_validation = True` (`0` invalid witness). Toàn bộ nghiệm được ghi nhận là `verified_feasible_ii`; `independently_certified_minimum_ii` giữ `null`.

## 2. Điểm nổi bật theo từng workload (Median Inner Time, 5 reps)

| Workload | `o6` | `o6_sb_twin` | `dir_g_lite` | `dir_g_lite_v2` | `o6_aut_sb` |
|---|---:|---:|---:|---:|---:|
| `BitCount` | 0.0189s (5/5) | 0.0171s (5/5) | 0.0184s (5/5) | 0.0273s (5/5) | 0.0268s (5/5) |
| `GSM` | 0.1328s (5/5) | 0.1237s (5/5) | 0.1315s (5/5) | 0.1323s (5/5) | 0.2630s (5/5) |
| `famB_tiny_twin_chains_6` | 0.0372s (5/5) | 0.0361s (5/5) | 0.0374s (5/5) | 0.0373s (5/5) | 0.0372s (5/5) |
| `wp32_mesh_3x3_self_rec_R0` | 0.0382s (5/5) | 0.0379s (5/5) | 0.0391s (5/5) | 0.0385s (5/5) | 0.0375s (5/5) |
| `sha11` | 0.6954s (5/5) | 0.6686s (5/5) | 0.6879s (5/5) | **0.6376s** (5/5) | 0.6407s (5/5) |
| `long_preservation-24` | 2.7068s (5/5) | **1.4987s** (5/5) | 1.5354s (5/5) | 1.5307s (5/5) | 2.8340s (5/5) |
| `scale_24` | **2.9026s** (5/5) | 2.9551s (5/5) | 2.9848s (5/5) | 2.9918s (5/5) | 2.9913s (5/5) |
| `wp29_connected_near_star_24` | TIMEOUT (0/5) | 0.2044s (5/5) | 0.2425s (5/5) | **0.2014s** (5/5) | TIMEOUT (0/5) |
| `famA_med_shared_consumer_24` | TIMEOUT (0/5) | **2.7481s** (5/5) | 2.7794s (5/5) | 2.7500s (5/5) | TIMEOUT (0/5) |
| `high_fanout-24` | TIMEOUT (0/5) | 0.9109s (5/5) | 0.6258s (5/5) | **0.0343s** (5/5) | TIMEOUT (0/5) |

- **Kết luận thực nghiệm:** `dir_g_lite_v2` đạt `50/50` và PAR-2 thấp nhất (`1.00369s`), đặc biệt rút ngắn `high_fanout-24` xuống **`0.0343s`** (nhanh hơn `18.2x` so với `dir_g_lite` v1 và `26.5x` so với `o6_sb_twin`). `o6_aut_sb` đạt `35/50` (negative result trên 3 workload 24-node không có structural twin SB bổ sung).

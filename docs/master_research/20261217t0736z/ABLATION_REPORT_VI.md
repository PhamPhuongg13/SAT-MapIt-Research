# ABLATION REPORT — `WP23` (165 Lượt Đối chứng + H1 CNF Probe)

**Dữ liệu gốc:** `docs/master_research/20261217t0736z/results_wp22_23_ablation.json`
**Cấu hình:** `model=A1`, `R=4`, `wall_timeout=10s`, `ra_timeout=2s`, `3 repetitions`, thứ tự ghép cặp ngẫu nhiên (`Random(20261217)`), tiến trình cô lập.

## 1. Tổng hợp Chỉ số theo Biến thể (13 Workloads = 39 Lượt / Biến thể)

| Variant | Solved | Invalid | Mean PAR-2 (s) | GM Speedup vs `O6` (trên 11 ca matched) | Ghi chú |
|---|---:|---:|---:|---:|---|
| **`o6_sb_twin`** | **39/39 (100%)** | **0** | **1.2845** | **1.0444×** | Thắng toàn diện về độ phủ & PAR-2 |
| **`dir_g`** | **39/39 (100%)** | **0** | 1.3977 | 0.8821× | Nhanh nhất trên `high_fanout-24` (`0.0319s`) và `SHA2` (`1.3932s`) |
| `o6_b` | 36/39 (92.3%) | 0 | 2.7748 | 0.9771× | Timeout trên `near_star-24` |
| `o6` (baseline) | 33/39 (84.6%) | 0 | 4.2821 | 1.0000× | Timeout trên `near_star-24` & `high_fanout-24` |
| `dir_i` (3 ca trọng tâm) | 6/9 (66.7%) | 0 | 9.2311 | 0.5834× (n=2) | Giải `sparse_recurrence-24` (`II=24`, `0.1422s`); timeout `near_star-24` |

## 2. Kết quả Chi tiết theo Workload (Median Inner Wall Time & Peak RSS)

| Workload | II | `o6` (s / MiB) | `o6_b` (s / MiB) | `o6_sb_twin` (s / MiB) | `dir_g` (s / MiB) |
|---|---:|---:|---:|---:|---:|
| `BitCount` | 3 | 0.0289 / 28.81 | 0.0310 / 28.56 | **0.0276** / 28.53 | 0.0418 / 29.02 |
| `GSM` | 4 | 0.2771 / 31.59 | 0.2818 / 31.86 | **0.2703** / 31.56 | 0.2786 / 31.17 |
| `ReverseBits` | 3 | **0.0661** / 29.34 | 0.0690 / 29.67 | 0.0663 / 29.41 | 0.0781 / 29.42 |
| `SHA1` | 3 | 0.1046 / 30.00 | 0.1051 / 30.56 | **0.1011** / 30.08 | 0.2990 / 30.62 |
| `SHA2` | 8 | 1.5074 / 54.67 | 1.5135 / 54.89 | 1.4617 / 48.27 | **1.3932** / 47.86 |
| `StringSearch` | 2 | **0.1499** / 30.42 | 0.1618 / 30.70 | 0.1517 / 30.66 | 0.1652 / 30.06 |
| `long_pres_16` | 6 | 0.2191 / 32.62 | 0.2219 / 32.53 | **0.2174** / 32.61 | 0.2348 / 32.12 |
| `high_fanout-24` | 6 | TIMEOUT / 75.56 | 0.0350 / 29.84 | 1.2430 / 50.81 | **0.0319** / 29.42 |
| `near_star-24` | 5 | TIMEOUT / 103.55 | TIMEOUT / 75.02 | **0.3156** / 34.16 | 2.7352 / 34.88 |
| `long_preservation-24` | 8 | 3.9213 / 83.41 | 3.9393 / 84.33 | **2.9720** / 62.05 | 2.9790 / 62.83 |
| `scale_24` | 9 | **5.4406** / 82.28 | 5.5752 / 80.91 | 5.4787 / 83.55 | 5.6508 / 78.72 |
| `sha11` | 8 | 1.5509 / 57.50 | 1.5548 / 57.22 | 1.5008 / 49.86 | **1.4406** / 50.12 |
| `sparse_recurrence-24` | 24 | 0.0634 / 30.78 | 0.0631 / 31.19 | **0.0605** / 30.53 | 0.0641 / 30.56 |

## 3. H1 CNF Probe (`SB-Twin` Ladder vs `Direction H` Pairwise vs `O6`)

| Workload (II) | Encoding | Vars | Clauses | Literals | Solve (s) | Conflicts | Propagations |
|---|---|---:|---:|---:|---:|---:|---:|
| `near_star-24` (5) | `o6_baseline` | 3,229 | 240,512 | 493,216 | 1000.030 | 11,469,110 | 553,315,089 |
| `near_star-24` (5) | **`sb_twin_ladder`** | 3,357 | **241,264** | **494,448** | **0.00104** | **4** | **3,365** |
| `near_star-24` (5) | `dir_h_pairwise` | 3,229 | 245,584 | 503,088 | 0.00155 | 68 | 9,696 |
| `long_preservation-24` (8) | `o6_baseline` | 13,355 | 1,680,756 | 3,390,264 | 0.00720 | 105 | 25,019 |
| `long_preservation-24` (8) | **`sb_twin_ladder`** | 19,041 | **1,703,630** | **3,435,850** | 0.04111 | 118 | 37,980 |
| `long_preservation-24` (8) | `dir_h_pairwise` | 13,355 | 3,129,626 | 6,287,842 | 0.24318 | 1,680 | 223,472 |
| `sha11` (8) | `o6_baseline` | 11,627 | 1,372,312 | 2,851,636 | 0.38485 | 1,855 | 371,751 |
| `sha11` (8) | **`sb_twin_ladder`** | 12,076 | **1,374,108** | **2,855,224** | **0.02933** | **334** | **36,928** |
| `sha11` (8) | `dir_h_pairwise` | 11,627 | 1,427,052 | 2,961,112 | 0.18874 | 1,017 | 266,053 |

**Kết luận H1:** `sb_twin_ladder` giảm **11,469,110 → 4 conflicts** (**961,567×** thời gian giải SAT trên `near_star-24` `II=5`) chỉ với `+0.3%` số mệnh đề, và áp đảo hoàn toàn `dir_h_pairwise` (tránh bùng nổ $1.86\times$ số mệnh đề trên `long_preservation-24`).

# LINUX EXPERIMENT REPORT — VM `cgra` (144 Lượt Cô lập)

## 1. Thông số VM & An toàn Vận hành
- **Instance:** `cgra` (`project-91efc1a9-daf9-4db1-89e`, `zone=us-central1-b`, IP `34.135.28.77`)
- **Commit kiểm thử:** `571ffe51dca458701f5d3f8bc5f55a15c011478a` (`agy/overnight-opt-20261215`)
- **Thời điểm bật (`lastStartTimestamp`):** `2026-12-17T01:02:57.054-08:00` (`2026-12-17T09:02:57.054Z`)
- **Thời điểm tắt (`lastStopTimestamp`):** `2026-12-17T01:08:59.218-08:00` (`2026-12-17T09:08:59.218Z`)
- **Tổng thời gian bật VM:** **6 phút 2 giây** (giới hạn phê duyệt: 60 phút).
- **Xác minh trạng thái trực tiếp từ Google Cloud control plane:**
```yaml
lastStartTimestamp: '2026-12-17T01:02:57.054-08:00'
lastStopTimestamp: '2026-12-17T01:08:59.218-08:00'
name: cgra
status: TERMINATED
```

## 2. Kết quả Linux Focused Pytest Gate
- Log: `docs/master_research/20261217t0736z/linux_vm_pilots/linux_pytest.txt`
- Kết quả: **`53 passed in 10.39s`** (`0 failed`) trên `tests/minimum_ii/test_mr_*.py`, `tests/minimum_ii/test_night_*.py`, `tests/minimum_ii/test_exp_wp02_a1_runner.py`.

## 3. Kết quả Tổng hợp 144 Lượt Cô lập trên Linux (`taskset -c 0`, `MemoryMax=8G`)
- **Cấu hình:** `12` workloads × `4` variants (`o6`, `o6_b`, `o6_sb_twin`, `dir_g`) × `3` repetitions, thứ tự ngẫu nhiên (`Random(20261217)`), `model=A1`, `R=4`, `max_ii=12`, `wall_timeout=10s`, `ra_timeout=2s`.
- **Tổng hợp theo biến thể (36 lượt / biến thể, `0` invalid witness trên toàn bộ 144 lượt):**

| Variant | Solved | Invalid | Mean PAR-2 (s) | GM Speedup vs `O6` (n=10 matched) | Ghi chú |
|---|---:|---:|---:|---:|---|
| **`o6_sb_twin`** | **36/36 (100%)** | **0** | **1.0056** | **1.1079×** | Thắng toàn diện về PAR-2, độ phủ và tốc độ trung bình |
| **`dir_g`** | **36/36 (100%)** | **0** | 1.0826 | 0.8964× | Nhanh nhất trên `high_fanout-24` (`0.0427s`), `SHA2` (`0.8207s`), `sha11` (`0.8479s`) |
| `o6_b` | 33/36 (91.7%) | 0 | 2.6964 | 0.9779× | Timeout `>10s` trên `near_star-24` |
| `o6` (baseline) | 30/36 (83.3%) | 0 | 4.3291 | 1.0000× | Timeout `>10s` trên `near_star-24` & `high_fanout-24` |

## 4. Bảng Chi tiết theo Workload (Median Inner / Outer / Cgroup Peak MiB)

| Workload | II | `o6` (s / MiB) | `o6_b` (s / MiB) | `o6_sb_twin` (s / MiB) | `dir_g` (s / MiB) |
|---|---:|---:|---:|---:|---:|
| `BitCount` | 3 | 0.0247 / 31.05 | 0.0229 / 30.96 | **0.0221** / 30.96 | 0.0349 / 30.21 |
| `GSM` | 4 | 0.1726 / 29.54 | 0.1800 / 29.32 | **0.1624** / 30.65 | 0.1711 / 29.13 |
| `ReverseBits` | 3 | 0.0457 / 29.16 | 0.0470 / 28.91 | **0.0405** / 29.13 | 0.0548 / 26.82 |
| `SHA1` | 3 | 0.0691 / 25.29 | 0.0724 / 32.18 | **0.0660** / 25.29 | 0.2071 / 32.92 |
| `SHA2` | 8 | 0.9060 / 45.00 | 0.9260 / 44.11 | 0.8359 / 44.95 | **0.8207** / 40.16 |
| `StringSearch` | 2 | **0.0892** / 32.22 | 0.0961 / 31.58 | 0.0929 / 32.20 | 0.1047 / 30.50 |
| `long_pres_16` | 6 | **0.1532** / 35.08 | 0.1573 / 35.05 | 0.1549 / 35.04 | 0.1666 / 33.30 |
| `high_fanout-24` | 6 | TIMEOUT / 51.56 | 0.0442 / 31.55 | 1.1806 / 42.05 | **0.0427** / 31.30 |
| `near_star-24` | 5 | TIMEOUT / 65.52 | TIMEOUT / 48.52 | **0.2018** / 35.81 | 2.0355 / 30.64 |
| `long_preservation-24` | 8 | 3.5677 / 58.00 | 3.5942 / 57.41 | **1.9620** / 53.20 | 1.9663 / 54.51 |
| `scale_24` | 9 | **3.8234** / 62.18 | 3.8932 / 63.07 | 3.8607 / 61.31 | 3.9209 / 64.20 |
| `sha11` | 8 | 0.9340 / 46.41 | 0.9665 / 46.78 | 0.8722 / 45.51 | **0.8479** / 45.48 |

## 5. Xác nhận Local vs Linux
Kết quả Linux xác nhận đầy đủ xu hướng trên macOS, thậm chí mức tăng tốc của `o6_sb_twin` trên Linux còn rõ hơn:
- `o6_sb_twin` giải `near_star-24` (`II=5`) trong **`0.2018s` inner** (`0.4294s` outer, `35.81 MiB` cgroup) nơi `o6` & `o6_b` timeout `>10s`.
- `o6_sb_twin` tăng tốc **`1.82×`** trên `long_preservation-24` (`1.9620s` vs `3.5677s`), đạt `1.1079×` GM speedup trên 10 workload matched và `1.0056s` PAR-2 (giảm `4.30×` PAR-2 so với `o6`).

- Raw data: `docs/master_research/20261217t0736z/linux_vm_pilots/linux_pilot_results.json`

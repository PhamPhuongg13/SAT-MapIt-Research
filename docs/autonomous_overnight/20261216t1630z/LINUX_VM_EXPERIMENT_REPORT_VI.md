# Báo cáo Thực nghiệm Linux VM `cgra` — Wave 4 (`NIGHT-WP11`)

## 1. Thông số VM & Tuân thủ An toàn (VM Safety)
- **Instance:** `cgra` (`project-91efc1a9-daf9-4db1-89e`, `zone=us-central1-b`, `136.114.231.206`)
- **Commit kiểm thử:** `dbf8ed659418e733dfca6edc7ef82ae265dfb668` (branch `agy/overnight-opt-20261215`)
- **Thời điểm khởi động (`lastStartTimestamp`):** `2026-12-16T09:25:07.547-08:00` (`2026-12-16T17:25:07.547Z`)
- **Thời điểm dừng (`lastStopTimestamp`):** `2026-12-16T09:34:05.326-08:00` (`2026-12-16T17:34:05.326Z`)
- **Tổng thời gian bật VM:** **8 phút 58 giây** (giới hạn cho phép: <= 90 phút; đã tắt ngay sau khi thu hoạch dữ liệu).
- **Xác minh trạng thái trực tiếp từ Google Cloud control plane:**
```yaml
lastStartTimestamp: '2026-12-16T09:25:07.547-08:00'
lastStopTimestamp: '2026-12-16T09:34:05.326-08:00'
name: cgra
status: TERMINATED
```

## 2. Kết quả Linux Focused Pytest Gate
- File log: `docs/autonomous_overnight/20261216t1630z/linux_vm_pilots/linux_pytest.txt`
- Kết quả: **161 passed, 1 failed in 4.89s**.
- Nguyên nhân 1 test fail (`tests/minimum_ii/test_night_wp01_remediation.py::test_benchmark_smoke_keeps_trials_and_honors_variants_repetitions_timeout`): dòng 213 hardcode đường dẫn Python macOS (`/Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python`) thay vì `sys.executable`. Đã sửa thành `sys.executable` ngay sau khi thu hoạch. Toàn bộ 161 tests thuật toán, oracle, validator và runner trên Linux đều **PASS**.

## 3. Kết quả 84 Lượt Pilot Cô lập trên Linux (`taskset -c 0`, `MemoryMax=8G`)
- **Cấu hình:** 7 workloads × 4 variants (`o6`, `o6_b`, `o6_b3p`, `night_unified`) × 3 repetitions, thứ tự thực thi ngẫu nhiên (`Random(20261217)`), tiến trình mới cho mỗi lượt, cô lập `systemd-run --user --scope -p MemoryMax=8G`, khóa 1 CPU (`taskset -c 0`), `model=A1`, `R=4`, `max_ii=12`, `wall_timeout=15s`, `ra_timeout=3s`.
- **Tổng quan:** 84/84 lượt hoàn thành trong ngân sách thời gian; **51/51** lượt `PROVEN_FEASIBLE` đều vượt qua `independent_validation` (**0 invalid witness**).
- **Dữ liệu tổng hợp (median của 3 repetitions):**

| Workload | Variant | Trạng thái | Minimum II | Validated | Outer Wall (s) | Inner Time (s) | Cgroup Peak (MiB) | Worker Peak RSS (MiB) |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `sha11` | `o6` | `PROVEN_FEASIBLE` | 8 | 3/3 | 1.1453 | 0.9399 | 46.41 | 49.29 |
| `sha11` | `o6_b` | `PROVEN_FEASIBLE` | 8 | 3/3 | 1.1689 | 0.9680 | 46.52 | 49.45 |
| `sha11` | `o6_b3p` | `PROVEN_FEASIBLE` | 8 | 3/3 | 1.6597 | 1.4536 | 46.68 | 49.46 |
| `sha11` | `night_unified` | `PROVEN_FEASIBLE` | 8 | 3/3 | 1.6646 | 1.4597 | 46.68 | 49.46 |
| `long_pres_16` | `o6` | `PROVEN_FEASIBLE` | 6 | 3/3 | 0.3600 | 0.1528 | 35.29 | 32.02 |
| `long_pres_16` | `o6_b` | `PROVEN_FEASIBLE` | 6 | 3/3 | 0.3638 | 0.1602 | 34.73 | 32.14 |
| `long_pres_16` | `o6_b3p` | `PROVEN_FEASIBLE` | 6 | 3/3 | 0.8623 | 0.6570 | 29.86 | 31.74 |
| `long_pres_16` | `night_unified` | `PROVEN_FEASIBLE` | 6 | 3/3 | 0.8584 | 0.6568 | 29.86 | 31.75 |
| `high_fanout-24` | `o6` | `TIMEOUT (>15s)` | — | 0/3 | 15.1169 | — | 61.38 | 63.55 |
| `high_fanout-24` | `o6_b` | `PROVEN_FEASIBLE` | 6 | 3/3 | **0.2384** | **0.0449** | **31.30** | 27.65 |
| `high_fanout-24` | `o6_b3p` | `PROVEN_FEASIBLE` | 6 | 3/3 | 0.4665 | 0.2681 | 32.75 | 29.10 |
| `high_fanout-24` | `night_unified` | `PROVEN_FEASIBLE` | 6 | 3/3 | 0.4647 | 0.2680 | 32.28 | 29.09 |
| `scale_24` | `o6` | `PROVEN_FEASIBLE` | 9 | 3/3 | **4.0009** | **3.7844** | 61.98 | 64.35 |
| `scale_24` | `o6_b` | `PROVEN_FEASIBLE` | 9 | 3/3 | 4.1257 | 3.9038 | 62.12 | 64.45 |
| `scale_24` | `o6_b3p` | `PROVEN_FEASIBLE` | 9 | 3/3 | 7.2477 | 7.0405 | 61.51 | 63.77 |
| `scale_24` | `night_unified` | `PROVEN_FEASIBLE` | 9 | 3/3 | 7.2468 | 7.0428 | 61.52 | 63.82 |
| `long_preservation-24` | `o6` | `PROVEN_FEASIBLE` | 8 | 3/3 | **3.7798** | **3.5708** | 57.79 | 60.27 |
| `long_preservation-24` | `o6_b` | `PROVEN_FEASIBLE` | 8 | 3/3 | 3.8412 | 3.6405 | 58.70 | 60.86 |
| `long_preservation-24` | `o6_b3p` | `PROVEN_FEASIBLE` | 8 | 3/3 | 7.5974 | 7.3986 | 58.24 | 60.46 |
| `long_preservation-24` | `night_unified` | `TIMEOUT (>15s)` | — | 0/3 | 15.1133 | — | 35.79 | 37.77 |
| `near_star-24` | `o6` / `o6_b` / `o6_b3p` / `night_unified` | `TIMEOUT (>15s)` | — | 0/3 | 15.13 | — | 50.38–61.42 | 52.57–63.52 |
| `sparse_recurrence-24` | `o6` / `o6_b` / `o6_b3p` / `night_unified` | `SEARCH_LIMIT_REACHED` | — | 0/3 | 0.20 | 0.044–0.046 | 22.84–23.09 | 21.99–24.70 |

## 4. Phát hiện Khoa học Trực tiếp từ Linux Pilots
1. **`o6_b` (B2 có chọn lọc) thắng rõ rệt trên `high_fanout-24`:** `o6` timeout >15s ở cả 3/3 lượt, trong khi `o6_b` giải trong **0.0449s inner** (`0.2384s` outer, cgroup **31.30 MiB**), xác nhận chứng minh trên Linux thực tế.
2. **Chi phí overhead của `b3p` và `night_unified` trên đồ thị không phù hợp:** Trên `scale_24` và `long_preservation-24`, `o6_b3p` chậm hơn `o6` gần **1.8×–2.0×**, và `night_unified` timeout trên `long_preservation-24` do chạy lần lượt các tầng trước khi fallback về `o6`.
3. **Điểm nghẽn chưa giải quyết (`near_star-24`):** Cả 4 variants đều timeout >15s trên `near_star-24` — đây là đầu vào trực tiếp cho **Chu kỳ Khám phá Tự động (`NIGHT-WP14`)**.

- Raw data: `docs/autonomous_overnight/20261216t1630z/linux_vm_pilots/linux_pilot_results.json`

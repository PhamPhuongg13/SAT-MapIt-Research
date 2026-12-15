# Hồ sơ phân tích nút thắt SHA11 (R5 — `SHA11_PROFILE_VI`)

- **Nguồn dữ liệu V2:** `raw/v2-confirm/` (`release_sha256: 68f335d244e792ca2e88f51d92f87f8be24821ab6fa7ebe2b0b8f68387876d7d`), đối chiếu cùng `raw/screen-r1/` dưới cgroup v2 (`8192 MiB`, `swap=0`, `CPU 0`).
- **Trạng thái phạm vi:** `sha11` với mô hình `A1` (`R=4` và `R=10`) đã chạy đủ cả 7 variant trong Round 1; riêng `sha11` mô hình `A0` chỉ mới chạy `v1` (`WATCHDOG_LOST` lúc VM nhận tín hiệu dừng `07:13:30Z`), 6 variant còn lại của `a0-sha11` đang ở trạng thái `NOT_RUN` chờ batch nối tiếp.

## 1. Bảng đo thực nghiệm SHA11 trên A1 (R=4 và R=10)

| Mô hình / R | Variant | Kết quả | II | Thời gian wall (s) | Peak RAM (MiB) | Horizon (H) | Biến chính | Biến solver | Số mệnh đề | Số literal | Biến `occ` | Thời gian encode (s) | Thời gian solve (s) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `a1` R=4 | `v1` | `OOM` | - | 82.627 | 8192.00 | - | - | - | - | - | - | - | - |
| `a1` R=4 | `c03_d12` | `OOM` | - | 79.776 | 8192.00 | - | - | - | - | - | - | - | - |
| `a1` R=4 | `s1_only` | `OOM` | - | 75.113 | 8192.00 | - | - | - | - | - | - | - | - |
| `a1` R=4 | `s2_only` | `MAPPED` | 8 | 3.016 | 166.25 | 88 | 18096 | 54263 | 2550165 | 8356888 | 128 | 2.465 | 0.408 |
| `a1` R=4 | `v2_all` | `MAPPED` | 8 | 0.960 | 56.34 | 35 | 6895 | 24373 | 719247 | 2346896 | 128 | 0.753 | 0.011 |
| `a1` R=4 | `v2_cd19` | `MAPPED` | 8 | 1.812 | 160.32 | 35 | 6895 | 24373 | 719247 | 2346896 | 128 | 0.848 | 0.732 |
| `a1` R=4 | `v2_cegar` | `MAPPED` | 8 | 3.470 | 31.25 | 35 | 6895 | 24245 | 56298 | 364944 | - | 0.151 | 2.526 |
| `a1` R=10 | `v1` | `OOM` | - | 82.564 | 8192.00 | - | - | - | - | - | - | - | - |
| `a1` R=10 | `c03_d12` | `OOM` | - | 79.847 | 8192.00 | - | - | - | - | - | - | - | - |
| `a1` R=10 | `s1_only` | `OOM` | - | 80.497 | 8192.00 | - | - | - | - | - | - | - | - |
| `a1` R=10 | `s2_only` | `MAPPED` | 8 | 3.067 | 166.03 | 88 | 18096 | 54263 | 2550165 | 8356888 | 128 | 2.491 | 0.408 |
| `a1` R=10 | `v2_all` | `MAPPED` | 8 | 0.967 | 56.15 | 35 | 6895 | 24373 | 719247 | 2346896 | 128 | 0.754 | 0.011 |
| `a1` R=10 | `v2_cd19` | `MAPPED` | 8 | 1.815 | 160.39 | 35 | 6895 | 24373 | 719247 | 2346896 | 128 | 0.855 | 0.735 |
| `a1` R=10 | `v2_cegar` | `MAPPED` | 8 | 3.418 | 31.08 | 35 | 6895 | 24245 | 56298 | 364944 | - | 0.152 | 2.515 |

## 2. Đối chiếu Screen-R1 (cutoff 120s)

Trong Screen-R1, toàn bộ **10/10 lượt `sha11`** (`v1`, `c03`, `d12`, `combined=C03+D12` trên cả `A0` và `A1`) đều **OOM ở mức 8192 MiB**. Bốn lượt có `c03` và `d12` riêng lẻ vẫn bị Python tạo danh sách mệnh đề bảo toàn dữ liệu 4-literal tường minh (`[-src, -dst, -blocker]`) làm tràn RAM.

| Lượt Screen-R1 | Trạng thái | Thời gian wall (s) | Peak RAM (MiB) |
|---|---|---:|---:|
| `s6-a0-sha11-r0-d12-01` | `OOM` | 77.07 | 8192.0 |
| `s6-a0-sha11-r0-v1-01` | `OOM` | 84.19 | 8192.0 |
| `s6-a1-sha11-r10-c03-01` | `OOM` | 79.97 | 8192.0 |
| `s6-a1-sha11-r10-combined-01` | `OOM` | 76.77 | 8192.0 |
| `s6-a1-sha11-r10-d12-01` | `OOM` | 77.07 | 8192.0 |
| `s6-a1-sha11-r10-v1-01` | `OOM` | 79.53 | 8192.0 |
| `s6-a1-sha11-r4-c03-01` | `OOM` | 79.63 | 8192.0 |
| `s6-a1-sha11-r4-combined-01` | `OOM` | 76.72 | 8192.0 |
| `s6-a1-sha11-r4-d12-01` | `OOM` | 76.97 | 8192.0 |
| `s6-a1-sha11-r4-v1-01` | `OOM` | 79.54 | 8192.0 |

## 3. Phân tích nguyên nhân gốc rễ và tác động từng thành phần

1. **Tại sao `s1_only` vẫn OOM ở 8192 MiB dù đã thu hẹp horizon?** `S1` cắt horizon từ `88` xuống `35` và giảm biến chính từ `18,096` xuống `6,895` (`-61.9%`), nhưng `s1_only` vẫn dùng `encode_C3` bản gốc tạo các mệnh đề bảo toàn dữ liệu dạng cặp-khoảng tường minh trong list Python. Trên đồ thị lớn như `sha11`, tích Descartes giữa `(src, dst)` và toàn bộ các `writer` trung gian vượt quá 8 GiB trước khi vào SAT solver.
2. **Bước ngoặt từ `s2_only` (`D14 + D21` nhân tử hóa `occ[pe, cycle]` + `K01` streaming CNF):** Ngay cả khi giữ nguyên miền `H = 88` và `18,096` biến chính (không có `S1`), `s2_only` chỉ dùng `128` biến phụ `occ[pe, cycle]`, sinh `2,550,165` mệnh đề phát trực tiếp vào Glucose3 không giữ list trong Python, giải được `sha11` tại `II = 8` trong **`3.02s–3.07s`** và **`166.0–166.3 MiB`** RAM (giảm hơn **49 lần** so với ngưỡng OOM 8192 MiB).
3. **Hiệu ứng cộng hưởng `S1 + S2 + S3` (`v2_all`):** Kết hợp cắt miền/AC/đối xứng `S1` (`H = 35`) với `D14 + D21 + K01` của `S2` và cắt RA cục bộ `G05` giúp số mệnh đề giảm thêm **`-71.8%`** (`2,550,165 -> 719,247`), thời gian SAT giải giảm **`37 lần`** (`0.408s -> 0.011s`), đưa tổng thời gian `sha11` (`A1`, cả `R=4` và `R=10`) xuống **`0.960s–0.967s`** với peak RAM **`56.2–56.3 MiB`** (`VALID_M_ABSTRACT_RA_WITNESS`).
4. **Đánh đổi bộ nhớ - thời gian của `v2_cegar` (`D17 + I08`):** Bỏ mệnh đề bảo toàn khỏi công thức gốc và chỉ thêm cut khi kiểm tra mô hình chỉ còn **`56,298` mệnh đề** (`-92.2%` so với `v2_all`, `-97.8%` so với `s2_only`), đẩy peak RAM xuống mức thấp nhất **`31.1–31.3 MiB`** (`-44.7%` so với `v2_all`), đổi lại thời gian solve tăng từ `0.011s` lên `2.52s` (tổng wall `3.42s–3.47s`).
5. **Đánh đổi solver `v2_cd19` (`CaDiCaL 1.9.5` vs `Glucose3`):** Trên cùng bộ mã hóa `719,247` mệnh đề, `CaDiCaL` chậm hơn (`1.81s` tổng wall, `0.73s` solve) và tiêu tốn RAM gấp gần 3 lần (`160.3 MiB` so với `56.2 MiB`).
6. **Khoảng trống còn lại:** Cần chạy hoàn tất 6 variant còn lại của `a0-sha11` và các vòng lặp lặp lại (Round 2, 3) trên `cgra` để chốt trung vị 3 vòng.

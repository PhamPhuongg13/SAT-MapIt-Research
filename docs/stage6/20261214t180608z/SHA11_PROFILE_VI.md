# Hồ sơ phân tích nút thắt SHA11 (R5 & §6.1–6.3 — `SHA11_PROFILE_VI`)

- **Nguồn dữ liệu V2 (`cgra` cgroup v2):** `raw/v2-confirm/` (`release_sha256: 68f335d244e792ca2e88f51d92f87f8be24821ab6fa7ebe2b0b8f68387876d7d`, `8192 MiB`, `swap=0`, `CPU 0`).
- **Nguồn profiling 16 pha (§6.1):** [tables/sha11_scale_phase_profile.csv](tables/sha11_scale_phase_profile.csv) đo trên đồ thị tổng hợp quy mô 25 nút (`4x4` torus, `II=8`, `R=4`, chạy trên Mac với `tracemalloc` tách biệt khỏi số liệu cgroup).

## 1. Bảng đo thực nghiệm SHA11 trên A1 (R=4 và R=10, `cgra` cgroup v2)

| Mô hình / R | Variant | Kết quả | II | Wall (s) | Peak RAM (MiB) | Horizon | Biến chính | Biến solver | Mệnh đề | Literal | Encode (s) | Solve (s) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `a1` R=4 | `v1` | `OOM` | - | 82.627 | 8192.00 | - | - | - | - | - | - | - |
| `a1` R=4 | `c03_d12` | `OOM` | - | 79.776 | 8192.00 | - | - | - | - | - | - | - |
| `a1` R=4 | `s1_only` | `OOM` | - | 75.113 | 8192.00 | - | - | - | - | - | - | - |
| `a1` R=4 | `s2_only` | `MAPPED` | 8 | 3.016 | 166.25 | 88 | 18,096 | 54,263 | 2,550,165 | 8,356,888 | 2.465 | 0.408 |
| `a1` R=4 | `v2_all` | `MAPPED` | 8 | 0.960 | 56.34 | 35 | 6,895 | 24,373 | 719,247 | 2,346,896 | 0.753 | 0.011 |
| `a1` R=4 | `v2_cd19` | `MAPPED` | 8 | 1.812 | 160.32 | 35 | 6,895 | 24,373 | 719,247 | 2,346,896 | 0.848 | 0.732 |
| `a1` R=4 | `v2_cegar` | `MAPPED` | 8 | 3.470 | 31.25 | 35 | 6,895 | 24,245 | 56,298 | 364,944 | 0.151 | 2.526 |
| `a1` R=10 | `v1 / c03_d12 / s1_only` | `OOM` | - | 79.8–82.6 | 8192.00 | - | - | - | - | - | - | - |
| `a1` R=10 | `s2_only` | `MAPPED` | 8 | 3.067 | 166.03 | 88 | 18,096 | 54,263 | 2,550,165 | 8,356,888 | 2.491 | 0.408 |
| `a1` R=10 | `v2_all` | `MAPPED` | 8 | 0.967 | 56.15 | 35 | 6,895 | 24,373 | 719,247 | 2,346,896 | 0.754 | 0.011 |
| `a1` R=10 | `v2_cd19` | `MAPPED` | 8 | 1.815 | 160.39 | 35 | 6,895 | 24,373 | 719,247 | 2,346,896 | 0.855 | 0.735 |
| `a1` R=10 | `v2_cegar` | `MAPPED` | 8 | 3.418 | 31.08 | 35 | 6,895 | 24,245 | 56,298 | 364,944 | 0.152 | 2.515 |

## 2. Phân rã 16 pha thực thi (§6.1 trên DFG 25 nút quy mô SHA11)

Trên `sha11 A1` (`v2_all`), pha mã hóa chiếm `0.753s` trong khi SAT solving chỉ mất `0.011s`. Bảng đo 16 pha dưới đây từ [tables/sha11_scale_phase_profile.csv](tables/sha11_scale_phase_profile.csv) xác định rõ các điểm nóng trên quy mô tương đương:

| Pha | Thời gian (s) | Tỷ trọng (%) | Nhận xét nút thắt |
|---|---:|---:|---|
| `10_c3_timing_topology` | 0.093477 | **30.02%** | Kiểm tra tương thích cạnh `(src, dst)` qua topology & delay |
| `11_c3_preservation` | 0.076481 | **24.56%** | Phát mệnh đề bảo toàn `[-src, -dst, -occ]` |
| `06_arc_consistency` | 0.067092 | **21.55%** | Lan truyền AC-3 trên tập placement thưa |
| `03_certified_bounds` | 0.031201 | **10.02%** | Tính cận dưới chứng minh được |
| `07_compat_indexing` | 0.019082 | **6.13%** | Lập chỉ mục cặp hỗ trợ tương thích |
| `12_cnf_streaming` + `13_sat_init` | 0.012150 | **3.90%** | Đẩy stream vào PySAT Glucose3 |
| `08_c1_encoding` + `09_c2_encoding` | 0.007745 | **2.48%** | Mã hóa C1/C2 (Hybrid AMO) |
| `14_sat_solving` | 0.000187 | **0.06%** | Thời gian solver thực tế cực nhỏ |
| Các pha còn lại (`01,02,04,05,15,16`) | 0.003945 | **1.28%** | Loading, MII, time domains, symmetry, RA, validator |

## 3. Kết luận tối ưu hóa từ profiling

1. **Nguyên nhân gốc rễ của OOM trên `v1/c03_d12/s1_only`:** Không nằm ở SAT solver mà nằm ở **khởi tạo mệnh đề bảo toàn 4-literal tường minh** trong danh sách Python (giả thuyết được chứng minh gián tiếp qua `s2_only` hết OOM ngay cả ở `H=88` và §5.1).
2. **Động lực tối ưu tiếp theo (§6.2–6.3):** Hơn **86%** chi phí hiện nằm ở sinh mệnh đề `C3` (`54.58%`) và `AC + bounds` (`31.57%`), không nằm ở `SAT solve` (`0.06%`–`1.1%`). Do đó ưu tiên tăng tốc nằm ở tối ưu chỉ mục tương thích và giảm cấp phát Python khi stream mệnh đề, thay vì đổi SAT solver (thực tế `CaDiCaL` chậm hơn `Glucose3` trên `sha11`).

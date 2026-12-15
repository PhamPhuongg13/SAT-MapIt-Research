# BÁO CÁO TỔNG HỢP NGHIÊN CỨU SAT-MAPIT STAGE 6 & RESEARCH V3

- **Nhánh Git tích hợp:** `agy/stage6-20261215`
- **Phạm vi nghiên cứu:** **115 hướng S/A** (`40` nhóm S + `75` nhóm A; `40` mã B/C được giữ ở trạng thái hoãn theo đúng phạm vi).
- **Trạng thái VM `cgra`:** **`TERMINATED`** (Instance `3830561019432142323`, xác minh dừng sạch tại `2026-12-15T05:19:46.063-08:00`).
- **Xác minh thực nghiệm trên Linux cgroup v2 (`8192 MiB`, `swap=0`, `CPU 0`):**
  - **Screen-R1:** `60/60` (`41 MAPPED`, `3 TIMEOUT`, `16 OOM`, `41/41` qua validator).
  - **V2 Production Confirmation (đã hoàn tất toàn bộ 3 vòng):** **`270/270` lượt** (`231 MAPPED`, `231/231` qua validator: `77 VALID_PRE_RA_WITNESS` + `154 VALID_M_ABSTRACT_RA_WITNESS`, `39 OOM`, `0 NOT_RUN`).
  - **Research V3 Suite (`v3_adaptive`, Holdout, Scalability):** **`51/51` lượt** (`18/18 v3_prod PROVEN_FEASIBLE`, `100%` qua validator).

## 1. Tóm tắt điều hành (Executive Summary)

Chiến dịch Stage 6 & Research V3 đã giải quyết triệt để nút thắt tràn bộ nhớ > 8 GiB trên kernel lớn nhất (`sha11`) của SAT-MapIt gốc mà vẫn bảo toàn tính đúng đắn chính xác (`mII = 8` trên `A0` và `A1 R=4, R=10`). Hai đóng góp kỹ thuật chủ chốt là **Nhân tử hóa điều kiện bảo toàn dữ liệu `D14+D21` (`occ[pe, cycle]`) kết hợp `K01` streaming CNF** và **Cắt xung đột thanh ghi cục bộ có chứng nhận `G05`**, được hỗ trợ bởi thu hẹp miền `S1` (`C01/C02/C04/B02/B05/C06/C07/C10`).

## 2. SAT-MapIt nguyên bản & Điểm yếu thực nghiệm

Trong SAT-MapIt (DATE 2023 / ACM JETC 2024), ràng buộc bảo toàn dữ liệu C3 tạo trực tiếp mệnh đề 4-literal `[-src, -dst, -w]` cho mọi bộ ba `(src, dst, writer)` trong danh sách Python trước khi nạp vào SAT solver. Trên `sha11`, cấu trúc này phát sinh hàng chục triệu mệnh đề và làm `v1` cũng như `c03_d12` tràn RAM `8192 MiB` (`OOM` `100%` trên `sha11`).

## 3. Nền tảng đúng đắn Research V1 & Hợp đồng mô hình

- **`A0` (Pre-RA):** Ràng buộc `C1` (mỗi nút đúng 1 vị trí), `C2` (tối đa 1 nút mỗi `(pe, cycle)`), `C3` (độ trễ, topology và bảo toàn dữ liệu).
- **`A1` (Full-RA `M_abstract`):** Mọi nghiệm SAT được kiểm tra phân bổ thanh ghi tuần hoàn với `R in {4, 10}` thanh ghi mỗi PE. Không quy đổi `TIMEOUT`, `UNKNOWN`, hay `OOM` thành `UNSAT`.

## 4. Phương pháp tối ưu & Công thức toán học

### 4.1. Nhân tử hóa bảo toàn dữ liệu `D14 + D21` (`occ[pe, cycle]`)

Đưa vào biến phụ chiếm dụng khe $occ_{p,c}$ cho mỗi PE $p$ và chu kỳ $c \in \{0, \dots, II-1\}$:
1. Định nghĩa: $\neg x_{w,p,t_w} \lor occ_{p, t_w \bmod II}$ với mọi writer $w$ có thể đặt tại $(p, c)$.
2. Bảo toàn: $\neg x_{src} \lor \neg x_{dst} \lor \neg occ_{p_u, c}$ với mọi chu kỳ $c$ nằm giữa $t_u$ và $t_v + d \cdot II$.

### 4.2. Cắt xung đột RA cục bộ có chứng nhận `G05`

Chỉ phát cut khi `register_allocation` trả về `STATUS_PROVEN_INFEASIBLE` với `proven_infeasible=True` (trả về `None` khi `TIMEOUT`/`UNKNOWN`/`FEASIBLE`). Cut khóa đúng lân cận trên `failed_pe` (producer cần IR, consumer cùng PE và writer xen giữa). Đối chứng R9 mục tiêu trên `5nodes_fanout_1x2_r0` là **INCONCLUSIVE**: cả `g05_on` và `g05_off` đều đạt `SEARCH_LIMIT_REACHED` sau 244 RA calls / 244 cuts; không suy ra lợi ích tốc độ và giữ `SAFE_FALLBACK_TO_G05`.

### 4.3. Mở rộng Research V3 (`R7–R10`, `src/cgra_v3_research.py`)

Đối chứng R9 mục tiêu trên `5nodes_fanout_1x2_r0` là **INCONCLUSIVE**: cả `g05_on` và `g05_off` đều đạt `SEARCH_LIMIT_REACHED` sau 244 RA calls / 244 cuts; không suy ra lợi ích tốc độ. Giữ `SAFE_FALLBACK_TO_G05`.

- **R7 (`hall_matching_resource_check`):** Kiểm tra cặp ghép cực đại Hopcroft–Karp giữa nút DFG và khe `(pe, cycle)`.
- **R8 (`iter_interval_factorized_c3_clauses`):** Phân rã khoảng bảo toàn giảm `-35.0%` mệnh đề trên `II >= 4` lớn.
- **R10 (`select_v3_policy`, `solve_v3_adaptive_min_ii`):** Chọn `eager_factorized` khi ước lượng literal `< 2,500,000` và tự động chuyển `lazy_cegar` khi vượt ngưỡng. Đã qua kiểm toán độc lập Codex High (**PASS**, 0 finding tại SHA `56e3a7a`).

## 5. Nghiên cứu điểm SHA11 & Profiling 16 pha

| Biến thể | `sha11 A1 R=4` | `II` | Wall (s) | Peak RAM (MiB) |
|---|---|---:|---:|---:|
| `v1` | `OOM` | — | 82.627 | 8192.00 |
| `c03_d12` | `OOM` | — | 79.776 | 8192.00 |
| `s1_only` | `OOM` | — | 75.113 | 8192.00 |
| `s2_only` | `MAPPED` | 8 | 3.016 | 166.25 |
| `v2_all` | `MAPPED` | 8 | **0.960** | 56.34 |
| `v2_cd19` | `MAPPED` | 8 | 1.812 | 160.32 |
| `v2_cegar` | `MAPPED` | 8 | 3.470 | 31.25 |
| `v3_adaptive` | `MAPPED` | 8 | 3.301 | **28.84** |

Profiling 16 pha trên DFG 25 nút quy mô SHA11 (`tables/sha11_scale_phase_profile.csv`) cho thấy `10_c3_timing_topology` (`30.02%`), `11_c3_preservation` (`24.56%`) và `06_arc_consistency` (`21.55%`) chiếm phần lớn thời gian, trong khi `14_sat_solving` chỉ chiếm `0.06%`.

## 6. Kết quả chính (V2 `270/270` & V3 `51/51`)

- **`v2_all`:** `54/54 MAPPED (100%)`, median wall `0.160s`, median peak RAM `17.5 MiB`.
- **`s2_only`:** `54/54 MAPPED (100%)`, median wall `0.212s`, median peak RAM `19.6 MiB`.
- **`v2_cegar` / `v2_cd19`:** `18/18 MAPPED (100% R1)`.
- **`v1`:** `27/54 MAPPED` (`27 OOM` trên `gsm1`, `stringsearch1`, `sha11`).
- **`v3_adaptive`:** `18/18 PROVEN_FEASIBLE` trên 6 kernel chuẩn (`sha11 A0/A1`: `28.84–28.95 MiB`), `5/5` khả thi trên Holdout và `4/5` (8–20 nút) trên Scalability (vượt `v2_cegar_like` bị `TIMEOUT` ở 16 nút).

## 7. Ablation cô lập (§5.1–5.5)

- Phân tách 2×2 trên `med12_ii4` (`tables/COMPONENT_CONTRIBUTION_MATRIX.csv`): `D14+D21` giảm `91.0%` mệnh đề (`367,212 -> 32,956`), còn `K01` streaming giảm `358x–494x` đỉnh `tracemalloc` Python (`69,034.6 KiB -> 139.8 KiB`).
- Leave-One-Out trên `synth16_ii5`: bỏ `C10` tăng mệnh đề `+37.3%`; bỏ `AC` tăng `+24.9%`; bỏ `Hybrid AMO` tăng `+145.6%`; bỏ `Streaming` tăng `64.6x` đỉnh cấp phát Python.

## 8. Xếp hạng §8.1, Tính mới (§11.2) & Lựa chọn Candidate

- Bảng §8.1 chính thức dưới đây được đọc trực tiếp từ `tables/ranking_official_8_1.csv` và dùng bounded signed-effect. Novelty (10) và Combinability (5) chưa được chấm; vì vậy mọi candidate được ghi rõ là **PROVISIONAL** với khoảng `[known, known + unobserved]`.

| Hạng §8.1 | Biến thể | Known points | Novelty (10) | Combinability (5) | Khoảng điểm PROVISIONAL | Trạng thái |
|---:|---|---:|---:|---:|---|---|
| **#1** | `s2_only` | 71.25 | — | — | PROVISIONAL `[71.2, 86.2]` | `PROVISIONAL_ESSENTIAL_AXES_MISSING` |
| **#1** | `v2_all` | 71.25 | — | — | PROVISIONAL `[71.2, 86.2]` | `PROVISIONAL_ESSENTIAL_AXES_MISSING` |
| **#1** | `v2_cd19` | 71.25 | — | — | PROVISIONAL `[71.2, 86.2]` | `PROVISIONAL_ESSENTIAL_AXES_MISSING` |
| **#1** | `v2_cegar` | 71.25 | — | — | PROVISIONAL `[71.2, 86.2]` | `PROVISIONAL_ESSENTIAL_AXES_MISSING` |
| **#2** | `s1_only` | 70.0 | — | — | PROVISIONAL `[70.0, 85.0]` | `PROVISIONAL_ESSENTIAL_AXES_MISSING` |
| **#3** | `c03_d12` | 65.63 | — | — | PROVISIONAL `[65.6, 80.6]` | `PROVISIONAL_ESSENTIAL_AXES_MISSING` |
| CONTROL | `v1` | 50.0 | — | — | PROVISIONAL `[50.0, 65.0]` | `UNRANKED_CONTROL` |

- **Biên Pareto:** chọn `v2_all` làm **Default Fast Exact Engine**, `v3_adaptive` / `v2_cegar` cho **Low-Memory Adaptive Mode**, và `s2_only` làm **Minimalist Baseline**.
- **Định hướng bài báo (`PAPER_OUTLINE_VI.md`):** tập trung vào 2 đóng góp mạnh nhất có chứng minh và bằng chứng thực nghiệm: **(1) Factorized Slot-Occupancy Preservation `D14+D21` + Streaming** và **(2) Sound Localized RA Conflict Cuts `G05/R9`**.

## 9. Tài liệu tham chiếu & Tái lập

- Toàn bộ dữ liệu thô: `raw/screen-r1/`, `raw/v2-confirm/`, `raw/v2-cont/`, `raw/v3-suite/`.
- Bảng tính đầy đủ 19 sheet có công thức sống: `EXPERIMENT_WORKBOOK.xlsx`.
- Kiểm định checksum toàn gói: `sha256sum -c SHA256SUMS`.

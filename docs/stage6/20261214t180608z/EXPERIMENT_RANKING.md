# Bảng xếp hạng 115 hướng nghiên cứu S/A theo Master Handoff V2 §8.1 (`EXPERIMENT_RANKING`)

> **Nguyên tắc khoa học:** Tuyệt đối không xếp chung một thang đo giữa các kỹ thuật đã đo trên Linux cgroup v2 (`cgra`), các kỹ thuật mới chạy ở mức cohort cục bộ (`LOCAL_COHORT_DIAGNOSTIC`), các fallback đối chứng trên Z3 (`I02, I04`) và các hướng mới hoàn thiện từng phần vật lý (`L01–L03 PHYSICAL_PARTIAL`). **Correctness là Hard Gate:** bất kỳ candidate nào vi phạm hợp đồng đúng đắn hoặc chứng minh tối ưu đều bị `UNRANKED`.

## 1. Xếp hạng chính thức theo Master Handoff V2 §8.1 (`PROVISIONAL — 113/270 lượt`)

Theo [RUBRIC_AND_RANKING_SPEC.md](RUBRIC_AND_RANKING_SPEC.md), công thức §8.1 sử dụng **7 chiều cố định**:
- **II quality (20)** + **Runtime (20)** + **RAM (15)** + **Scalability / Success (15)** + **Correctness (15, Hard Gate)** + **Novelty (10)** + **Combinability (5)** = **100 điểm**.
- Do Round 2–3 (`144` lượt) và `a0-sha11` (`6 NOT_RUN` + `1 WATCHDOG_LOST`), `a1-bit-count1-r10` (`7 NOT_RUN`) chưa chạy xong, bảng này mang nhãn **`PROVISIONAL (Round-1 Screening: 16/18 khối khớp, 113/270 lượt)`**. Giá trị OOM giữ nguyên trong mẫu số tỷ lệ giải và **không** quy đổi thành speedup vô hạn.

| Hạng §8.1 | Biến thể | `MAPPED / 16` | Trạng thái | II (20) | Runtime (20) | RAM (15) | Scalability (15) | Correctness (15) | Novelty (10) | Combinability (5) | Tổng §8.1 (/100) |
|---:|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **#1** | `v2_all` | 16/16 | `PROVISIONAL` | 20.0 | 20.0 | 14.1 | 15.0 | 15.0 | 8.5 | 5.0 | **97.6** |
| **#2** | `v2_cd19` | 16/16 | `PROVISIONAL` | 20.0 | 19.4 | 13.3 | 15.0 | 15.0 | 7.5 | 4.5 | **94.7** |
| **#3** | `v2_cegar` | 16/16 | `PROVISIONAL` | 20.0 | 17.7 | 15.0 | 15.0 | 15.0 | 8.0 | 4.5 | **95.2** |
| **#4** | `s2_only` | 16/16 | `PROVISIONAL` | 20.0 | 12.0 | 12.6 | 15.0 | 15.0 | 8.0 | 4.5 | **87.1** |
| **#5** | `s1_only` | 14/16 | `PROVISIONAL` | 17.5 | 7.3 | 5.1 | 10.5 | 15.0 | 6.5 | 4.0 | **65.9** |
| **#6** | `c03_d12` | 14/16 | `PROVISIONAL` | 17.5 | 2.0 | 1.4 | 10.5 | 15.0 | 3.0 | 3.0 | **52.4** |
| **#7** | `v1` | 8/16 | `PROVISIONAL` | 10.0 | 0.2 | 0.2 | 3.0 | 15.0 | 0.0 | 2.0 | **30.4** |

- **Biên Pareto (Pareto Frontier trên 16/16 khối giải được):**
  - **`v2_all`** thống trị về **tốc độ** (`GM_wall / c03_d12 = 0.0992x`, `sha11 A1 = 0.960s`, `56.34 MiB`).
  - **`v2_cegar`** thống trị về **bộ nhớ đỉnh** (`GM_RAM / c03_d12 = 0.0919x`, `sha11 A1 = 31.25 MiB`, `3.470s`).
  - **`s2_only`** là **điểm tối giản** (`16/16 MAPPED`, không cần toàn bộ S1/S3, `sha11 A1 = 3.016s`, `166.25 MiB`).

## 2. Chỉ số sàng lọc phụ trợ (Auxiliary Screening Index — 50/30/20)

Chỉ số phụ trợ dưới đây chỉ dùng để tóm tắt nhanh hiệu năng thô trên Round-1 screening (50% Success + 30% Runtime + 20% RAM), **không** thay thế bảng §8.1 chính thức ở Mục 1:

| Biến thể | `MAPPED / 16` | `OOM` | `GM_wall / c03_d12` | `GM_RAM / c03_d12` | Auxiliary Index (/100) | Thành phần mã đại diện |
|---|---:|---:|---:|---:|---:|---|
| `v2_all` | 16/16 | 0 | 0.0992 | 0.0978 | **99.99** | `S1(C01,C02,C04,B02,F01,C06,C07,C10,C12) + S2(D09,D10,D13,D14,D21,K01,K03) + S3(G05)` trên `Glucose3` |
| `v2_cd19` | 16/16 | 0 | 0.1023 | 0.1033 | **98.04** | Giống `v2_all`, đổi SAT backend sang `CaDiCaL 1.9.5` (`E01`) |
| `v2_cegar` | 16/16 | 0 | 0.1124 | 0.0919 | **96.49** | Giống `v2_all`, thay bảo toàn eager bằng `D17+I08` Lazy C3 CEGAR |
| `s2_only` | 16/16 | 0 | 0.1656 | 0.1089 | **85.91** | Cô lập `S2` (`D14+D21` factorized `occ[pe,cycle]` + `K01` streaming) |
| `s1_only` | 14/16 | 2 | 0.2719 | 0.2686 | **61.98** | Cô lập `S1` (bounds + AC + symmetry; OOM `sha11 A1`) |
| `c03_d12` | 14/16 | 2 | 1.0000 | 1.0000 | **48.68** | Screen-R1 baseline (`C03` offset + `D12` support tường minh) |
| `v1` | 8/16 | 8 | 8.3499 | 7.6722 | **25.61** | Baseline Stage 4 gốc (`A05, G01, M01, D01`) |

## Bậc 2 — Kỹ thuật đối chứng hoặc baseline gốc

- **`A05, C03, G01, M01` (`EXISTING_BASELINE`)** và **`D01` (`pairwise AMO`)**, **`D02` (`seq AMO`)**: mốc đối chứng cơ bản (`v1` chỉ giải được `8/16` khối do OOM ở `gsm1`, `stringsearch1`, `sha11`).

## Bậc 3 — Kỹ thuật Cohort chuyên biệt (`APPROVED_FOR_BENCHMARK`, đã qua Codex P0/P2 + chạy cohort cục bộ)

| Nhóm | Mã | Phạm vi & kết luận xếp hạng cục bộ |
|---|---|---|
| S1 bổ sung & Wave1 | `B05, A01, A04, A06, A07, A09, B01, B03, B06, B07, B08, C05, C08, C09, C11` | `B05` (Bellman-Ford RecMII) là nền tảng của `S1`; `A06` exact separator đã sửa xong `AW-H01`; `C08` và `C11` là bổ trợ đắt hơn `C07` nên chưa bật mặc định ở V3-Core. |
| Mã hóa & Tìm kiếm Wave2 | `D03, D04, D05, D08, D11, D15, D16, D18, D19, D20, E03..E10, E13, F02..F07, F09, K04..K09` | Dùng cho ablation cục bộ và kịch bản đặc thù; trong đó `D19` subsumption và `D15` factored primary không vượt trội cặp `D14+D21+K01` trên quy mô lớn. |
| Routing & RA Wave3 | `G02, G03, G06, G07, G11..G14, H01..H03, H05, H07..H10` | Giải mở rộng cho routing đa chặng và hợp tác SAT-RA; khác hợp đồng hop-0 mặc định nên xếp bảng Cohort R riêng. |
| Phần cứng, Alt-Solver & Đa mục tiêu Wave4 | `I01, I04, I05, I07, I09, I10, J01..J03, L04..L07, M02..M05, M09, M10` | Mở rộng năng lực phần cứng (`L04–L07`) và tối ưu Pareto/makespan (`M02–M10`, đã sửa `REV-01` & `CODEX-P0-01`); `I01, I04, I05` chậm hơn hoặc chỉ đối chứng trên DFG lớn. |

## Bậc 4 — Fallback & Partial (`NO` trong bảng xếp hạng lõi)

- **`I02, I03` (`FALLBACK_Z3`):** Chạy qua `Z3_MILP_FALLBACK` và `Z3_PB_CP_FALLBACK` do thiếu `scipy`/`ortools` trong `.venv` (`I04` chạy qua `PYSAT_CARDENC`).
- **`L01, L02, L03` (`PHYSICAL_PARTIAL`):** Đã kiểm chứng từ chối `7/7` đột biến ISA/branch/RF vật lý, tách biệt hoàn toàn khỏi hợp đồng trừu tượng `A0/A1`.

## Toàn bộ 115 mã S/A theo bậc và trạng thái hiện tại

| ID | Nhóm | `impl_kind` | Bậc xếp hạng | Trạng thái bằng chứng |
|---|---|---|---|---|
| `A05` | `S` | `EXISTING_BASELINE` | Bậc 2 (Baseline/Control) | `ALREADY_IMPLEMENTED` |
| `A01` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `A04` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `A06` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `A07` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `A09` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `B02` | `S` | `REAL_IMPL` | Bậc 1 (V2 Core/Ablation) | `PARTIAL_PRODUCTION` |
| `B05` | `S` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `B01` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `B03` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `B06` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `B07` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `B08` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `C01` | `S` | `REAL_IMPL` | Bậc 1 (V2 Core/Ablation) | `PARTIAL_PRODUCTION` |
| `C02` | `S` | `REAL_IMPL` | Bậc 1 (V2 Core/Ablation) | `PARTIAL_PRODUCTION` |
| `C03` | `S` | `EXISTING_BASELINE` | Bậc 2 (Baseline/Control) | `PARTIAL_PRODUCTION` |
| `C04` | `S` | `REAL_IMPL` | Bậc 1 (V2 Core/Ablation) | `PARTIAL_PRODUCTION` |
| `C06` | `S` | `REAL_IMPL` | Bậc 1 (V2 Core/Ablation) | `PARTIAL_PRODUCTION` |
| `C07` | `S` | `REAL_IMPL` | Bậc 1 (V2 Core/Ablation) | `PARTIAL_PRODUCTION` |
| `C10` | `S` | `REAL_IMPL` | Bậc 1 (V2 Core/Ablation) | `PARTIAL_PRODUCTION` |
| `C12` | `S` | `REAL_IMPL` | Bậc 1 (V2 Core/Ablation) | `PARTIAL_PRODUCTION` |
| `C05` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `C08` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `C09` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `C11` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `D01` | `S` | `REAL_IMPL` | Bậc 2 (Baseline/Control) | `PARTIAL_PRODUCTION` |
| `D02` | `S` | `REAL_IMPL` | Bậc 1 (V2 Core/Ablation) | `PARTIAL_PRODUCTION` |
| `D09` | `S` | `REAL_IMPL` | Bậc 1 (V2 Core/Ablation) | `PARTIAL_PRODUCTION` |
| `D10` | `S` | `REAL_IMPL` | Bậc 1 (V2 Core/Ablation) | `PARTIAL_PRODUCTION` |
| `D11` | `S` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `D12` | `S` | `REAL_IMPL` | Bậc 1 (V2 Core/Ablation) | `PARTIAL_PRODUCTION` |
| `D13` | `S` | `REAL_IMPL` | Bậc 1 (V2 Core/Ablation) | `PARTIAL_PRODUCTION` |
| `D14` | `S` | `REAL_IMPL` | Bậc 1 (V2 Core/Ablation) | `PARTIAL_PRODUCTION` |
| `D17` | `S` | `REAL_IMPL` | Bậc 1 (V2 Core/Ablation) | `PARTIAL_PRODUCTION` |
| `D21` | `S` | `REAL_IMPL` | Bậc 1 (V2 Core/Ablation) | `PARTIAL_PRODUCTION` |
| `D03` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `D04` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `D05` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `D08` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `D15` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `D16` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `D18` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `D19` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `D20` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `E01` | `S` | `REAL_IMPL` | Bậc 1 (V2 Core/Ablation) | `PARTIAL_PRODUCTION` |
| `E02` | `S` | `REAL_IMPL` | Bậc 1 (V2 Core/Ablation) | `PARTIAL_PRODUCTION` |
| `E13` | `S` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `E03` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `E04` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `E05` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `E06` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `E09` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `E10` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `F01` | `S` | `REAL_IMPL` | Bậc 1 (V2 Core/Ablation) | `PARTIAL_PRODUCTION` |
| `F08` | `S` | `REAL_IMPL` | Bậc 1 (V2 Core/Ablation) | `PARTIAL_PRODUCTION` |
| `F09` | `S` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `F02` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `F03` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `F05` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `F06` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `F07` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `G01` | `S` | `EXISTING_BASELINE` | Bậc 2 (Baseline/Control) | `ALREADY_IMPLEMENTED` |
| `G04` | `S` | `REAL_IMPL` | Bậc 1 (V2 Core/Ablation) | `PARTIAL_PRODUCTION` |
| `G05` | `S` | `REAL_IMPL` | Bậc 1 (V2 Core/Ablation) | `PARTIAL_PRODUCTION` |
| `G02` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `G03` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `G06` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `G07` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `G11` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `G12` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `G13` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `G14` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `H01` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `H02` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `H03` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `H05` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `H07` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `H08` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `H09` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `H10` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `I08` | `S` | `REAL_IMPL` | Bậc 1 (V2 Core/Ablation) | `PARTIAL_PRODUCTION` |
| `I01` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `I02` | `A` | `FALLBACK_Z3` | Bậc 4 (`FALLBACK_Z3` — MILP) | `APPROVED_FOR_BENCHMARK` |
| `I03` | `A` | `REAL_IMPL` | Bậc 3 (`solve_cp_backtracking`) | `APPROVED_FOR_BENCHMARK` |
| `I04` | `A` | `FALLBACK_Z3` | Bậc 4 (`Z3_PB_CP_FALLBACK` — CP-SAT) | `APPROVED_FOR_BENCHMARK` |
| `I05` | `A` | `REAL_IMPL` | Bậc 3 (`PYSAT_CARDENC` — PB) | `APPROVED_FOR_BENCHMARK` |
| `I07` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `I09` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `I10` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `J12` | `S` | `REAL_IMPL` | Bậc 1 (V2 Core/Ablation) | `PARTIAL_PRODUCTION` |
| `J01` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `J02` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `J03` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `K01` | `S` | `REAL_IMPL` | Bậc 1 (V2 Core/Ablation) | `PARTIAL_PRODUCTION` |
| `K02` | `S` | `REAL_IMPL` | Bậc 1 (V2 Core/Ablation) | `PARTIAL_PRODUCTION` |
| `K03` | `S` | `REAL_IMPL` | Bậc 1 (V2 Core/Ablation) | `PARTIAL_PRODUCTION` |
| `K10` | `S` | `REAL_IMPL` | Bậc 1 (V2 Core/Ablation) | `PARTIAL_PRODUCTION` |
| `K04` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `K05` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `K06` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `K09` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `L01` | `S` | `PHYSICAL_PARTIAL` | Bậc 4 (PHYSICAL_PARTIAL) | `APPROVED_FOR_BENCHMARK` |
| `L02` | `S` | `PHYSICAL_PARTIAL` | Bậc 4 (PHYSICAL_PARTIAL) | `APPROVED_FOR_BENCHMARK` |
| `L03` | `S` | `PHYSICAL_PARTIAL` | Bậc 4 (PHYSICAL_PARTIAL) | `APPROVED_FOR_BENCHMARK` |
| `L04` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `L05` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `L06` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `L07` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `M01` | `S` | `EXISTING_BASELINE` | Bậc 2 (Baseline/Control) | `ALREADY_IMPLEMENTED` |
| `M02` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `M03` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `M04` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `M05` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `M09` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `M10` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |

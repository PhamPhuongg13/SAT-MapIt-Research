# Bảng xếp hạng 115 hướng nghiên cứu S/A theo từng bậc bằng chứng (`EXPERIMENT_RANKING`)

> **Nguyên tắc khoa học:** Tuyệt đối không xếp chung một thang đo giữa các kỹ thuật đã đo trên Linux cgroup v2 (`cgra`), các kỹ thuật mới chạy ở mức cohort cục bộ (`LOCAL_COHORT_DIAGNOSTIC`), các fallback đối chứng trên Z3 (`I02, I04`) và các hướng mới hoàn thiện từng phần vật lý (`L01–L03 PHYSICAL_PARTIAL`).

## Bậc 1 — Nhóm lõi đã chứng minh trên Linux cgroup v2 (`V2 Confirm`, 16 khối khớp + `sha11`)

| Hạng | Nhóm kỹ thuật | Đóng góp chính theo thực nghiệm cgroup v2 (`sha11` & 16 khối khớp) |
|---:|---|---|
| **#1** | **`D14 + D21` (`iter_factorized_c3_clauses`) + `K01/K03` Streaming** | Cứu `sha11` khỏi OOM > 8192 MiB: biến `s2_only` đạt `16/16 MAPPED`, `sha11` trong `3.02–3.07s` / `166 MiB`. Là thành phần bắt buộc quan trọng nhất. |
| **#2** | **`v2_all` (`S1 + S2 + S3` trên `Glucose3`)** | Nhanh nhất trên toàn khối: `16/16 MAPPED`, median `0.163s` / `17.52 MiB`, giải `sha11` trong **`0.960–0.967s`** / `56.2 MiB` (`10.08x` nhanh hơn `c03_d12`). |
| **#3** | **`S1` (`C01, C02, C04, B02, F01, C06, C07, C10, C12`)** | Giảm horizon `sha11` `88 -> 35`, giảm biến chính `18096 -> 6895`; khi ghép với `S2+S3` làm thời gian solve `sha11` giảm `37x`. Đứng riêng (`s1_only`) vẫn OOM `sha11`. |
| **#4** | **`D17 + I08` (`solve_lazy_c3_cegar`, `v2_cegar`)** | Đạt Peak RAM thấp nhất toàn chiến dịch: `sha11` chỉ còn **`31.1–31.3 MiB`** (`56,298` mệnh đề), đổi lại giải lâu hơn `v2_all` (`3.42s` so với `0.96s`). |
| **#5** | **`G05 + G04 + F08` (`extract_ra_conflict_clause`)** | Cắt xung đột RA cục bộ đúng chứng minh trên `M_abstract` và giữ trạng thái solver tăng dần theo `II`. |
| **#6** | **`D09 + D10 + D13 + K10 + J12`** | Hybrid AMO (`threshold=6`), lập chỉ mục hỗ trợ và bộ chọn ngưỡng thích nghi `K10`. |
| **#7** | **`E01/E02` (`v2_cd19` CaDiCaL 1.9.5)** | Giải đủ `16/16`, nhưng trên đồ thị lớn chậm hơn `1.111x` và tốn RAM gấp `1.196x` so với `Glucose3` (`sha11`: `1.81s` / `160.3 MiB`). |
| **#8** | **`C03 + D12` (`c03_d12`, Screen-R1)** | Vượt trội `v1` trên `gsm1` và `stringsearch1` (`14/16`), nhưng vẫn OOM trên `sha11` (`8192 MiB`). |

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
| `I02` | `A` | `FALLBACK_Z3` | Bậc 4 (FALLBACK_Z3) | `APPROVED_FOR_BENCHMARK` |
| `I03` | `A` | `FALLBACK_Z3` | Bậc 4 (FALLBACK_Z3) | `APPROVED_FOR_BENCHMARK` |
| `I04` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
| `I05` | `A` | `REAL_IMPL` | Bậc 3 (Cohort/Approved) | `APPROVED_FOR_BENCHMARK` |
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

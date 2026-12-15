# Bảng xếp hạng 115 hướng nghiên cứu S/A theo từng bậc bằng chứng (`EXPERIMENT_RANKING`)

> **Nguyên tắc khoa học:** Tuyệt đối không xếp chung một thang đo giữa các kỹ thuật đã đo trên Linux cgroup v2 (`cgra`), các kỹ thuật mới chạy ở mức cohort cục bộ (`LOCAL_COHORT_DIAGNOSTIC`), các fallback đối chứng trên Z3 (`I02, I03`) và các hướng mới hoàn thiện từng phần vật lý (`L01–L03 PHYSICAL_PARTIAL`).

## Công thức xếp hạng định lượng (§8.1 — Round-1 Screening trên 16 khối khớp Linux cgroup v2)

- **Công thức tổng hợp (`Score_100`):**
  $$\text{Score}_{\text{§8.1}}(v) = 50 \cdot \frac{\text{MAPPED}(v)}{16} + 30 \cdot \min\!\left(1,\; \frac{1/\text{GM}_{\text{wall}}(v / \text{c03\_d12})}{10.08}\right) + 20 \cdot \min\!\left(1,\; \frac{1/\text{GM}_{\text{RAM}}(v / \text{c03\_d12})}{10.23}\right)$$
- **Phạm vi dữ liệu:** Tính trực tiếp từ `raw/v2-confirm/` trên 16 khối Round 1 đủ cả 7 biến thể (trong đó `a1-sha11` ở `R=4` và `R=10` có `8/8` lượt `MAPPED` với `s2_only, v2_all, v2_cd19, v2_cegar` và `6/6` lượt `OOM` với `v1, c03_d12, s1_only`; còn `a0-sha11` có `1 WATCHDOG_LOST` ở `v1` và `6 NOT_RUN`). Đây là kết quả Round-1 single-repeat screening (`113/270` lượt).

| Hạng | Biến thể | `MAPPED / 16` | `OOM` | Tỷ lệ giải | `GM_wall / c03_d12` | `GM_RAM / c03_d12` | Điểm §8.1 (/100) | Thành phần mã đại diện |
|---:|---|---:|---:|---:|---:|---:|---:|---|
| **#1** | `v2_all` | 16/16 | 0 | 1.0000 | 0.0992 | 0.0978 | **99.99** | `S1(C01,C02,C04,B02,F01,C06,C07,C10,C12) + S2(D09,D10,D13,D14,D21,K01,K03) + S3(G04,G05,F08)` trên `Glucose3` (`sha11 A1`: 0.96–0.97s, 56.2 MiB) |
| **#2** | `v2_cd19` | 16/16 | 0 | 1.0000 | 0.1023 | 0.1033 | **98.04** | Giống `v2_all`, đổi backend sang `CaDiCaL 1.9.5` (`E01/E02`; `sha11 A1`: 1.81s, 160.3 MiB) |
| **#3** | `v2_cegar` | 16/16 | 0 | 1.0000 | 0.1124 | 0.0919 | **96.49** | Giống `v2_all`, thay bảo toàn bằng `D17+I08` Lazy C3 CEGAR (`sha11 A1`: 3.42–3.47s, Peak RAM thấp nhất 31.1–31.3 MiB) |
| **#4** | `s2_only` | 16/16 | 0 | 1.0000 | 0.1656 | 0.1089 | **85.91** | Cô lập `S2` (`D14+D21` factorized `occ[pe,cycle]` + `K01` streaming; `sha11 A1`: 3.02–3.07s, 166 MiB) |
| **#5** | `s1_only` | 14/16 | 2 | 0.8750 | 0.2719 | 0.2686 | **61.98** | Cô lập `S1` (bounds + AC + symmetry; vẫn OOM `sha11 A1` ở 8192 MiB do thiếu nhân tử hóa C3) |
| **#6** | `c03_d12` | 14/16 | 2 | 0.8750 | 1.0000 | 1.0000 | **48.68** | Screen-R1 baseline (`C03` offset + `D12` support tường minh; giải `gsm1`, OOM `sha11 A1`) |
| **#7** | `v1` | 8/16 | 8 | 0.5000 | 8.3499 | 7.6722 | **25.61** | Baseline Stage 4 gốc (`A05, G01, M01, D01`; OOM ở `gsm1`, `stringsearch1`, `sha11 A1`) |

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

# Báo cáo Ablation V2 & Phân tích đóng góp từng thành phần (`ABLATION_VI`)

- **Phạm vi đối chứng khớp khối trên Linux cgroup v2 (`cgra`):** `16` tổ hợp `(model, benchmark, R)` trong Round 1 đã chạy đủ cả 7 variant (`v1, c03_d12, s1_only, s2_only, v2_all, v2_cd19, v2_cegar`), không gồm `a1-bit-count1-r10` (`NOT_RUN`) và `a0-sha11` (`1 WATCHDOG_LOST`, `6 NOT_RUN`). Release SHA-256: `68f335d244e792ca2e88f51d92f87f8be24821ab6fa7ebe2b0b8f68387876d7d`.
- **Phạm vi Ablation cô lập (§5.1–5.5 trên Mac cục bộ, `mac_tracemalloc_kib` tách biệt hoàn toàn với cgroup v2):** Xem toàn bộ 42 dòng dữ liệu thô tại [tables/COMPONENT_CONTRIBUTION_MATRIX.csv](tables/COMPONENT_CONTRIBUTION_MATRIX.csv) (tạo bởi [scripts/run_focused_ablation.py](scripts/run_focused_ablation.py)).

## 1. Tổng hợp trên 16 tổ hợp khớp khối (`cgra` cgroup v2, giữ OOM trong mẫu số)

| Variant | Đã giải (`MAPPED`) / 16 | `OOM` (8192 MiB) | Median wall_s (MAPPED) | Median peak_MiB (MAPPED) | Max wall_s (MAPPED) | Max peak_MiB (MAPPED) | So sánh vai trò |
|---|---:|---:|---:|---:|---:|---:|---|
| `v1` | 8/16 | 8 | 8.927 | 711.82 | 15.546 | 1607.65 | Baseline Stage 4 (OOM trên `gsm1`, `stringsearch1`, `sha11`) |
| `c03_d12` | 14/16 | 2 | 1.011 | 114.98 | 14.693 | 1108.06 | Screen-R1 (`C03` + `D12`; giải `gsm1`, vẫn OOM `sha11`) |
| `s1_only` | 14/16 | 2 | 0.310 | 35.18 | 3.315 | 198.43 | Cô lập `S1` (bounds + AC + đối xứng; vẫn OOM `sha11`) |
| `s2_only` | 16/16 | 0 | 0.210 | 19.64 | 3.067 | 166.25 | Cô lập `S2` (`D14+D21` factorized `occ` + `K01` streaming; hết OOM 16/16) |
| `v2_all` | 16/16 | 0 | 0.163 | 17.52 | 0.967 | 56.34 | `S1 + S2 + S3` trên `Glucose3`; nhanh nhất |
| `v2_cd19` | 16/16 | 0 | 0.160 | 18.34 | 1.815 | 160.39 | Giống `v2_all`, đổi backend sang `CaDiCaL 1.9.5` |
| `v2_cegar` | 16/16 | 0 | 0.187 | 17.04 | 3.470 | 31.25 | Giống `v2_all`, thay bảo toàn eager bằng Lazy C3 CEGAR; RAM thấp nhất |

## 2. Phân tách nhân tố 2×2: Factorized C3 × Streaming CNF (§5.1, Mac `tracemalloc`)

| Bài thử | Cấu hình | Số mệnh đề | Thời gian encode (s) | Thời gian tổng (s) | `mac_tracemalloc_kib` | Trạng thái |
|---|---|---:|---:|---:|---:|---|
| `med12_ii4` | `A_explicit_materialized` | 367,212 | 1.635 | 1.672 | 69,034.62 | `SAT` |
| `med12_ii4` | `B_explicit_streaming` | 367,212 | 0.882 | 0.897 | 192.80 | `SAT` |
| `med12_ii4` | `C_factorized_materialized` | 32,956 | 0.207 | 0.211 | 6,004.77 | `SAT` |
| `med12_ii4` | `D_factorized_streaming` | 32,956 | 0.175 | 0.177 | 139.81 | `SAT` |
| `large20_ii6` | `A_explicit_materialized` | 500,000+ | 2.047+ | — | 93,308.17+ | `CAP_ABORTED_SAFE` |
| `large20_ii6` | `B_explicit_streaming` | 500,000+ | 1.141+ | — | 473.86+ | `CAP_ABORTED_SAFE` |
| `large20_ii6` | `C_factorized_materialized` | 192,196 | 1.373 | 1.629 | 35,817.91 | `UNSAT` |
| `large20_ii6` | `D_factorized_streaming` | 192,196 | 0.941 | 1.176 | 484.97 | `UNSAT` |

- **Kết luận §5.1:** `D14+D21` (factorization) giảm **91.0%** số mệnh đề trên `med12_ii4` (`367,212 -> 32,956`), còn `K01` (streaming) giảm **358x–494x** đỉnh cấp phát Python `tracemalloc` (`69,035 KiB -> 139.8 KiB`). Thiếu một trong hai thành phần sẽ gây phình danh sách Python (`C`) hoặc bùng nổ số mệnh đề (`B`).

## 3. Eager vs Lazy CEGAR vs R8 Interval vs R10 Adaptive (§5.4) & Leave-One-Out (§5.5)

- **Eager vs Lazy vs R8 Interval (§5.4 trên `large20_ii6` UNSAT):**
  - `eager_factorized`: `192,196` mệnh đề, `1.190s`, `411.72 KiB`.
  - `r8_interval_factorized`: `124,868` mệnh đề (**-35.0%**), `1.016s`, `424.53 KiB`.
  - `pure_lazy_cegar`: chỉ `53,387` mệnh đề, nhưng trên ca `UNSAT` cần tới **`1,508` vòng CEGAR (`34,759` cuts)** mất `12.037s`. Điều này khẳng định chỉ nên bật CEGAR khi ước lượng mệnh đề vượt ngưỡng bộ nhớ (`K10/R10`), không bật mặc định cho mọi bài nhỏ/vừa.
- **Leave-One-Out từ `v2_all` (§5.5 trên `synth16_ii5`):**
  - Bỏ đối xứng (`wo_symmetry`): tăng mệnh đề `+37.3%` (`84,293 -> 115,728`) và chậm `1.61x` (`0.382s -> 0.615s`).
  - Bỏ AC (`wo_ac_propagation`): tăng mệnh đề `+24.9%` (`84,293 -> 105,286`), `0.503s`.
  - Bỏ Hybrid AMO (`wo_hybrid_amo`): tăng mệnh đề `+145.6%` (`84,293 -> 207,063`).
  - Bỏ Streaming (`wo_streaming`): đỉnh Python `tracemalloc` tăng **`64.6x`** (`241.5 KiB -> 15,609.3 KiB`).
- **Tập cải tiến hiệu quả tối thiểu (Minimum Effective Set):** `Tight Domains + Symmetry + AC (S1)` + `Hybrid AMO + Factorized occ[pe, cycle] + Streaming (S2)` + `G05/R9 RA cuts (S3)` trên `Glucose3`.

# Quyết định lựa chọn Candidate cuối cùng (`FINAL_CANDIDATE_DECISION_VI`)

> **Trạng thái hiện tại:** `CONFIRMED` — đã hoàn tất **270/270 lượt V2** (`raw/v2-confirm/` + `raw/v2-cont/`) và **51/51 lượt Research V3** (`raw/v3-suite/`) trên VM `cgra` (Linux cgroup v2 `8192 MiB`, `swap=0`, `CPU 0`).

## 1. Các Candidate được đánh giá đối chứng

1. **Candidate A — Simpler Exact Engine (`s2_only`):**
   - Thành phần: `D09` (hybrid AMO) + `D10` (indexed compatible supports) + `D14+D21` (factorized slot occupancy `occ[pe, cycle]`) + `K01` (streaming CNF), chạy trên `Glucose3`.
   - Ưu điểm: Rất đơn giản, ít phụ thuộc preprocessing `S1`; đã giải `16/16` khối Round-1 (`100%` qua validator), giải được `sha11 A1` (`II=8`, `3.016s`, `166.25 MiB`).
   - Nhược điểm: Chậm hơn `v2_all` khoảng `1.81x` theo trung bình nhân trên 16 khối và tốn RAM gấp ~`2.95x` trên `sha11 A1` do thiếu thu hẹp miền `S1`.

2. **Candidate B — Fast Exact Engine (`v2_all` — Default Screening Leader hiện tại):**
   - Thành phần thực thi thực tế (theo `RUNTIME_FEATURE_MANIFEST.json`): `S1` (`C01, C02, C04, B02, F01, C06, C07, C10, C12`) + `S2` (`D09, D10, D13, D14, D21, K01, K03`) + `S3` (`G05` localized RA conflict cuts) trên `Glucose3`.
   - Lưu ý minh bạch (`HIGH-03`): `v2_all` **không** gọi `K10`, `F08`, `J12`, `E02` trong đường chạy production.
   - Ưu điểm: Đạt `16/16 MAPPED` trên Round-1, đứng `#1` về tốc độ (`sha11 A1`: `0.960s`, `56.34 MiB`; trung bình nhân cải thiện `10.08x` thời gian và `10.23x` RAM so với `c03_d12` trên 14 khối giải chung).
   - Nhược điểm: Cần bộ nhớ hơn `v2_cegar` trên các DFG có số mệnh đề bảo toàn cực lớn (`56.34 MiB` so với `31.25 MiB` ở `sha11 A1`).

3. **Candidate C — Low-Memory Engine (`v2_cegar`):**
   - Thành phần: Giống `v2_all`, thay pha bảo toàn `C3` eager bằng `D17 + I08` Lazy C3 CEGAR.
   - Ưu điểm: Đỉnh RAM thấp nhất trong Round-1 (`sha11 A1`: `31.25 MiB`), giải `16/16 MAPPED`.
   - Nhược điểm: Thời gian giải `sha11 A1` là `3.470s` (chậm hơn `v2_all` ~`3.6x`).

4. **Candidate D — Unified Adaptive Research V3 (`v3_adaptive`, `src/cgra_v3_research.py`):**
   - Thành phần thực thi thực tế: `S1` (certified bounds + tight domains + symmetry + AC) + **R7** (Hopcroft–Karp Hall bipartite matching precheck) + **K10/R10** (`select_v3_policy` chọn `eager_factorized` vs `lazy_cegar` dựa trên `estimated_literals` và `pres_obligations`) + **R9** (`extract_certified_ra_core_cut` có chứng nhận với fallback về `G05`/`build_blocking_clause`).
   - Vai trò: Hợp nhất tốc độ của `v2_all` trên bài vừa/nhỏ với ngưỡng an toàn bộ nhớ của `v2_cegar` trên bài cực lớn, đồng thời bổ sung cắt RA chặt hơn khi áp lực thanh ghi cao.

## 2. Khuyến nghị lựa chọn kiến trúc (Pareto & Operational Policy)

| Chế độ vận hành | Candidate chọn | Khi nào dùng | Lý do khoa học |
|---|---|---|---|
| **Default Exact Engine** | `v2_all` / `v3_eager` | Mọi benchmark chuẩn dưới ngân sách 8 GiB RAM | Nhanh nhất trên 16/16 khối V2 (`0.960s` trên `sha11 A1`) và `5/5` đối chứng V3 (`0.861s` trên `sha11 A1`, `16.369s` trên `scale_24`), toàn bộ witness hợp lệ. Không dùng `v3_adaptive` làm default vì `R10` chuyển sang lazy gây `TIMEOUT` (90.0s) trên `scale_24`. |
| **Low-Memory Mode** | `v2_cegar` / `v3_lazy` | Khi ngân sách RAM cực hạn (< 64 MiB) | Giảm đỉnh RAM xuống `28.84–31.25 MiB` trên `sha11` nhưng chậm hơn `~3.8x` và có nguy cơ timeout trên đồ thị 24 node có nhiều vòng lặp CEGAR (`scale_24`). |
| **Interval Preservation Mode (Optional)** | `v3_interval` (`R8`) | Khi `II` lớn và khoảng giữ dữ liệu dài (`long_pres_16`) | Đạt `5/5` (`0.171s` trên `long_pres_16`, `16.663s` trên `scale_24`), nhưng chậm hơn `v3_eager` ~`1.49x` trên `sha11`. |
| **Minimal Baseline Engine** | `s2_only` | Khi cần kiến trúc mã hóa tối giản không phụ thuộc `S1` | Chứng minh `D14+D21+K01` đủ giải `16/16` khối kể cả `sha11 A1`. |

- **Khẳng định phạm vi:** Không tuyên bố bất kỳ candidate nào là "tối ưu toàn cục (globally optimal)" ngoài tập hợp DFG và kiến trúc đã kiểm chứng.

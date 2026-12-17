# WP29 — GENERALIZATION REPAIR REPORT

- **Script tái lập:** `scripts/run_wp29_generalization_repair.py`
- **Dữ liệu gốc:** `docs/wp26_remediation_campaign/20261217t0932z/results_wp29_generalization.json`
- **Artifacts đầy đủ (input, witness, topology hash, validator stdout):** `docs/wp26_remediation_campaign/20261217t0932z/wp29_generalization/`

## 1. Tổng hợp Kết quả trên 25 Trường hợp (100 Lượt Cô lập, `wall_timeout=8s`)
- **0 invalid witness** trên toàn bộ 100 lượt (`o6`: `13/25`, `o6_sb_twin`: **`15/25`**, `dir_g_lite`: **`15/25`**, `o6_h2_anon`: `13/25`).
- Các lượt thoát khác 0 trong `<8s` được gắn đúng nhãn `RUNNER_ERROR_EXIT_2` (không còn gán nhầm `OUTER_TIMEOUT`).

## 2. Xác minh Sửa Topology Loader (`architecture.connections`) & Cài đặt Đa Thanh ghi
- `famA_tiny_pure_star_6_A0` (`2x2_torus`, `A0`, `R=0`): Cả 4 biến thể trả **`II=3`** (`0.035s–0.041s`), khớp oracle `2x2` (trước đây loader cũ rơi nhầm về `4x4_torus` cho `II=2`).
- `famC_tiny_near_twin_diff_dist_5` (`2x2_torus`, `A0`): Cả 4 biến thể trả **`II=4`**.
- `famB_med_king_twins_28` (`4x4_king`, `A1`, `R=4`): Cả 4 biến thể trả **`II=2`**, trong đó `o6_sb_twin` (`0.166s`) và `dir_g_lite` (`0.186s`) nhanh hơn **`6×`** so với `o6_h2_anon` (`1.011s`).
- `famB_med_asym_arch_24` (`4x4_directed_asym`, `A1`, `R=4`): `o6_sb_twin` (`0.297s`) nhanh hơn **`5.7×`** so với `o6_h2_anon` (`1.703s`).

## 3. So sánh Khả năng Giải trên Các Ca Khó
- **`wp29_connected_near_star_24`** (`4x4_torus`, `A1`, `R=4`): Chỉ **`o6_sb_twin` (`II=5`, `0.404s`)** và **`dir_g_lite` (`II=5`, `0.506s`)** giải được; `o6` và `o6_h2_anon` đều thất bại (`RUNNER_ERROR_EXIT_2`).
- **`famA_med_shared_consumer_24`** (`4x4_torus`, `A1`, `R=4`): Chỉ **`o6_sb_twin` (`II=6`, `3.339s`)** và **`dir_g_lite` (`II=6`, `3.418s`)** giải được; `o6` và `o6_h2_anon` đều thất bại (`RUNNER_ERROR_EXIT_2`).
- **6 author kernels (`BitCount`, `GSM`, `ReverseBits`, `SHA1`, `SHA2`, `StringSearch`):** Cả 4 biến thể đều giải `6/6` đúng II và qua `stage6_validator.py`.

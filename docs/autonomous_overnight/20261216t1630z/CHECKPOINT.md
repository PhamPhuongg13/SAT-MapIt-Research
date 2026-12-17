# CHECKPOINT — AUTONOMOUS OVERNIGHT CAMPAIGN `20261216t1630z`

- **Trạng thái nghiệm thu:** **`PENDING_INDEPENDENT_SCIENTIFIC_REVIEW`** (không tự `APPROVE`, không merge `main`).
- **Branch:** `agy/overnight-opt-20261215`
- **Base commit ban đầu:** `a95cb8237710920564c1be8def0c37279bbdd298`
- **Commit kỹ thuật mới nhất trước consolidation:** `e7d2aeef8ad62e30913f584ed5e6428587a4fa3b` (cộng `NIGHT-WP15` Direction F `SB-Twin + SB-Stab` ở HEAD hiện tại)
- **Trạng thái VM `cgra`:** **`TERMINATED`** (đã bật 1 lần cho Wave 4: `2026-12-16T17:25:07.547Z` → `17:34:05.326Z`, tổng **8m 58s** / 90m).
- **Trạng thái Codex `gpt-6-luna high`:** Đã hoàn thành Waves 0, 1B, 1, 2–3 và phần kỹ thuật của Wave 6 (`NIGHT-WP14`); chạm usage limit lúc `17:47Z` (`try again at 4:44 AM`). Wave 5 (`NIGHT-WP12+13`) và nghiên cứu mở rộng **Direction F (`NIGHT-WP15`: `SB-Twin + SB-Stab`)** được thực hiện bởi AGY mà không hạ model Codex.
- **Bảo toàn dữ liệu lịch sử & Holdout:** Toàn bộ thư mục chiến dịch cũ không bị sửa đổi; frozen V3 holdout không bị mở.
- **Các điểm mở cho phiên kế tiếp / Independent Review:**
  1. Đánh giá độc lập `B3-P` (`src/cgra_b3p_phase_lifted.py`), `Direction E` (`src/cgra_direction_e.py`), và **Direction F (`src/cgra_symmetry_breaking.py` — `o6_sb_twin` / `o6_sb` giải 12/12 workload bao gồm `near_star-24` ở `II=5` trong `0.31s`)**.
  2. Chạy ma trận Linux `cgra` xác nhận đầy đủ bao gồm `o6_sb_twin` / `o6_sb` và `direction_e` sau khi có phê duyệt của owner.

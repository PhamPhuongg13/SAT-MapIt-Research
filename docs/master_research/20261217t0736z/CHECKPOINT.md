# CHECKPOINT — MASTER RESEARCH CAMPAIGN (`20261217t0736z`)

- **Trạng thái nghiệm thu độc lập:** **`APPROVED_FOR_NEXT_RESEARCH_STAGE`** (theo `FINAL_INDEPENDENT_REVIEW_VI.md`, commit `62f8e4e1f`; không đồng nghĩa sẵn sàng xuất bản — `PAPER_READINESS_ASSESSMENT_VI.md`).
- **Branch:** `agy/overnight-opt-20261215`
- **Base commit ban đầu:** `12f877d09390dde583e3ca059df3a0e49124dd0f`
- **Trạng thái VM `cgra`:** **`TERMINATED`** (đã bật 1 lần cho Linux 144-trial pilot: `2026-12-17T09:02:57.054Z` → `09:08:59.218Z`, tổng **6m 2s** / 60m; xác nhận `53 passed` và `144/144` trials `0` invalid witness, `o6_sb_twin` 36/36 PAR-2 `1.0056s` vs `o6` `4.3291s`).
- **Bảo toàn di sản & Holdout:** `HISTORICAL_DOCS_CLEAN`; frozen V3 holdout không bị mở.
- **Các điểm mở cần xử lý ở giai đoạn tiếp theo (từ `FINAL_INDEPENDENT_REVIEW_VI.md`):**
  1. **(Medium)** Bổ sung suy diễn chứng minh tường minh cho cận fanout trong Định lý 3 (`MATHEMATICAL_PROOFS_VI.md`).
  2. **(Medium)** Chuẩn hóa nhãn lỗi setup/runner cho 6 ca `2x2_torus`/`3x3_mesh` trong `results_wp22_23_generalization.json` (không gán `OUTER_TIMEOUT` khi `exit_code=2` trong `~0.2s`).
  3. **(Low — Đã sửa ở commit cuối)** Đã cập nhật mock validator trong `tests/minimum_ii/test_night_wp01_remediation.py` trả thêm `"ii": 2` đúng hợp đồng mới của `WP16`.
  4. **(Thực nghiệm)** Xin phê duyệt owner chạy pilot Linux 144 lượt trên VM `cgra` cho `o6`, `o6_b`, `o6_sb_twin`, `dir_g` (12 workloads × 4 variants × 3 reps).

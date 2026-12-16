# OVERNIGHT MASTER PLAN — CAMPAIGN `20261216t1630z`

## 1. Thông tin chung & Mốc thời gian
- **Repository:** `https://github.com/PhamPhuongg13/SAT-MapIt-Research`
- **Branch:** `agy/overnight-opt-20261215`
- **Base commit (sau kiểm toán độc lập trước đó):** `a95cb8237710920564c1be8def0c37279bbdd298`
- **Bắt đầu chiến dịch:** `2026-12-16T16:30:03Z` (`23:30 ICT`)
- **Hard deadline 8 giờ:** `2026-12-17T00:30:00Z` (`07:30 ICT`)
- **Nguyên tắc điều phối:** AGY Orchestrator (`Neon Medium`) + Codex CLI (`gpt-6-luna`, `reasoning_effort=high`, không hạ model) + cô lập git worktree/bundle + `ponytail` + bảo toàn toàn bộ thư mục lịch sử và frozen V3 holdout.

## 2. Cấu trúc các Wave thực thi
| Wave | Work Packages | Executor / Model | Commit SHA | Nội dung chính | Trạng thái |
|---|---|---|---|---|---|
| Preflight | `PREFLIGHT` | AGY + Codex `gpt-6-luna high` | `a95cb823` | Kiểm tra git, `gpt-6-luna high`, pytest, VM `cgra` `TERMINATED`, giải nén repro zips | DONE |
| Wave 0 | `NIGHT-WP01` | Codex `gpt-6-luna high` | `32fc98fc9fa1672b593fbf0f344672b2e61efdff` | Khắc phục `HIGH-01..HIGH-06`, regression tests (`132 passed`) | MERGED & PUSHED |
| Wave 1B | `NIGHT-WP04+05+06` | Codex `gpt-6-luna high` | `fdc0dec5e504d0fb89b3511f84e8401b33f2a6ff` | Đánh giá B2 sửa lỗi (`HIGH-04`), A2 adaptive (`HIGH-02`), C2 (`HIGH-05`), `results_wp04_06.json` | MERGED & PUSHED |
| Wave 1 | `NIGHT-WP02+03` | Codex `gpt-6-luna high` | `b1c0b7a1f090af318a527c7a24b99e82cb850ef4` | Triển khai & chứng minh `B3-P` (`src/cgra_b3p_phase_lifted.py`), kiểm tra 120+64 oracle cases, `results_b3p.json` | MERGED & PUSHED |
| Wave 2–3 | `NIGHT-WP07+08+09` | Codex `gpt-6-luna high` | `dbf8ed659418e733dfca6edc7ef82ae265dfb668` | `src/cgra_night_unified.py`, 6 author kernels × 5 reps (240 validated witnesses), 24-node structural cohort (60 trials, 30 validated), `160 passed` | MERGED & PUSHED |
| Wave 4 | `NIGHT-WP11` | Linux VM `cgra` (`taskset -c 0`, `MemoryMax=8G`) | `c7c30e2d705bdf12d350fd6862102ee7a270e0f4` | Linux pytest gate (`161 passed, 1 failed` do macOS path → đã sửa `sys.executable`) + 84 isolated pilots (`51/51` valid), tắt VM `cgra` (`8m 58s`) | HARVESTED & TERMINATED |
| Wave 6 | `NIGHT-WP14` | Codex `gpt-6-luna high` (chạm quota cuối lượt) + AGY salvage | `27d135d262622c4d9fd0660a81ff6fa8783efc53` | Chẩn đoán `near_star-24` & `long_preservation-24`, triển khai **Direction E** (`src/cgra_direction_e.py`), khôi phục `docs/overnight_optimization/` | MERGED & PUSHED |
| Wave 5 | `NIGHT-WP12+13` | AGY/Hydrogen (do Codex `gpt-6-luna` chạm usage limit tới `4:44 AM`) | Head mới nhất | Tổng hợp registry, novelty matrix, paper assessment, next Linux plan, 20-question report, `CHECKPOINT.md`, `SHA256SUMS` | COMPLETED |

## 3. An toàn VM `cgra` & Tuân thủ Chính sách
- **Thời gian bật VM thực tế:** `2026-12-16T17:25:07.547Z` → `2026-12-16T17:34:05.326Z` (**8 phút 58 giây** / giới hạn 90 phút).
- **Trạng thái xác minh control plane:** `TERMINATED`.
- **Quota Codex:** `gpt-6-luna high` chạm usage limit lúc `17:47Z` (`try again at 4:44 AM`) khi kết thúc `NIGHT-WP14`. Không hạ model; phần tổng hợp tài liệu `NIGHT-WP12+13` được chuyển giao cho AGY theo quy tắc re-plan.
- **Bảo toàn di sản:** Không sửa các thư mục `docs/overnight_optimization/`, `docs/post_overnight_continuation/`, `docs/correctness_recovery/`, `docs/official_experimental_campaign/`, `docs/scientific_breakthrough/`, `docs/bt_wp06_generalized/`, không mở frozen V3 holdout, không tự `APPROVE`, không merge `main`.

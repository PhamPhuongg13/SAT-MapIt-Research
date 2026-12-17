# MODEL & QUOTA REPORT — MASTER RESEARCH CAMPAIGN (`20261217t0736z`)

## 1. Cấu hình Model Thực tế & Tuân thủ Chính sách
- **Orchestrator:** AGY Neon Medium.
- **Implementation & Experimental Executor:** Hydrogen Medium (`scripts/profile_wp16_causal.py`, `scripts/generate_wp20_generalization_suite.py`, `scripts/run_master_research_ablation.py`, tổng hợp dữ liệu & báo cáo).
- **Research & Audit Workers (Codex CLI):** **`gpt-6-luna` với `reasoning_effort=high`** cho 100% lượt Codex. **Không hạ model** sang Sol, Light, Medium hoặc model khác.
- **VM `cgra`:** Giữ nguyên trạng thái **`TERMINATED`** xuyên suốt chiến dịch (không tự ý khởi động vì chưa có phê duyệt mới).

## 2. Nhật ký Sử dụng Codex `gpt-6-luna high`
| Task ID | Vai trò | Branch / Worktree | Thời lượng | Tokens | Commit SHA | Kết quả |
|---|---|---|---:|---:|---|---|
| `PREFLIGHT` | Preflight `gpt-6-luna high` | `/tmp` | ~10s | 19,640 | — | `LUNA_HIGH_PREFLIGHT_OK` |
| `WP16-AUDIT` | Soundness & certification remediation | `mr/wp16-remediation` (`/tmp/mr_wp16`) | 4m46s | 78,565 | `f4af7deac` | 0 counterexamples (512 digraphs), `12 passed` |
| `WP17` | Direction G selective mapper | `mr/wp17-dir-g` (`/tmp/mr_wp17`) | 14m03s | 121,438 | `5d4131d24` | `dir_g` + 25 oracle cases + 4 Stage6 checks |
| `WP18` | Direction H advanced quotient | `mr/wp18-dir-h` (`/tmp/mr_wp18`) | 3m25s | 60,964 | `11afce67a` | Pairwise ablation + H2–H4 negative verdicts |
| `WP19` | Direction I decomposition | `mr/wp19-dir-i` (`/tmp/mr_wp19`) | 8m19s | 79,522 | `a349894d7` | `sparse_recurrence-24` `II=24` validated + 22 oracle cases |
| `WP24+25` | Literature, proofs & paper readiness | `mr/wp24-lit-paper` (`/tmp/mr_wp24`) | 4m19s | 101,709 | `529925bc4` | `NOVELTY_MATRIX_V2_VI.md`, `MATHEMATICAL_PROOFS_VI.md`, `PAPER_READINESS_ASSESSMENT_VI.md` |
| `FINAL-REVIEW` | Independent scientific review (fresh session) | `mr/final-review` (`/tmp/mr_review`) | 7m48s | 120,371 | `62f8e4e1f` | **`APPROVED_FOR_NEXT_RESEARCH_STAGE`** |
| **Tổng Codex** | **6 work packages + preflight** | — | **42m50s** | **582,209** | — | **0 lỗi quota, 0 model downgrade** |

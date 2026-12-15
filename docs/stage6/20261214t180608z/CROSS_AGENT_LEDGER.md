# Stage 6 Cross-Agent Task Ledger

Cập nhật: 2026-12-15T10:50Z (17:50 ICT) | Nhánh tích hợp: `agy/stage6-20261215` | HEAD cơ sở: `c377e00` (đang tích hợp `REV-01` + R1 harvest + R2 Codex P2)

## 1. Preflight đa tác nhân (đã kiểm tra thực tế)

| Hệ thống | Trạng thái | Chi tiết xác minh | Chính sách sử dụng |
|---|---|---|---|
| **Antigravity Master + Executor** | `AVAILABLE` | Điều phối DAG, tích hợp SHA, VM `cgra`, phân tích khoa học và sửa `REV-01` | Tối đa 2 specialist bên ngoài đồng thời |
| **Codex CLI** (`0.172.0`) | `AVAILABLE` | `/Users/vuphuongpham/.volta/bin/codex`; đang chạy `TASK-CODEX-03` (`P2`) trên detached worktree `<scratch>/codex-r2` | Dùng cho correctness audit, soundness proof (`P0..P3`), `model_reasoning_effort=high` |
| **Devin** | `BLOCKED_FREE_PLAN_OUT_OF_QUOTA` | MCP `devin_session_create` tạo được `b6296147c80f4886b49d468782aec1f8` nhưng chuyển ngay sang `status=suspended, status_detail=out_of_quota, acus_consumed=0.0` | Giữ `$0` extra budget; chuyển `TASK-DEVIN-01/02` sang Python scripts và Executor nội bộ |
| **VM `cgra`** (`3830561019432142323`) | `TERMINATED` | V2 hoàn tất `270/270` (`231 MAPPED`, `39 OOM`, `0 NOT_RUN`); shared cohort `81/81` PASS; R8/V3 trên cgroup v2 `20/20` hoàn tất. VM đã xác nhận `TERMINATED`. | VM đã dừng; không còn continuation đang chờ. |

## 2. Bảng điều phối nhiệm vụ (Task DAG)

| Task ID | Agent | Model / Effort | Pinned Input SHA | Worktree / Branch | Allowed Write Files | Trạng thái |
|---|---|---|---|---|---|---|
| `TASK-LEDGER-01` | Master (AGY) | Claude Opus Low | `c377e00` | `agy/stage6-20261215` | `CROSS_AGENT_LEDGER.md`, `codex_packets/*` | `DONE` |
| `TASK-DEVIN-01` | Devin -> Python script (AGY) | `build_coverage_matrix.py` | `c377e00` | `agy/stage6-20261215` | `COVERAGE_MATRIX.csv`, `COVERAGE_MATRIX_VI.md`, `scripts/build_coverage_matrix.py` | `DONE_LOCAL_AFTER_DEVIN_OUT_OF_QUOTA` |
| `TASK-DEVIN-02` | AGY Executor | Sonnet / Python | post-P2/V2 SHA | `agy/stage6-20261215` | `docs/overnight/supervisor/{stage6_cohort_adapter.py,draft_stage6_cohort_rows.py,test_stage6_cohort_adapter.py}` | `QUEUED` |
| `TASK-CODEX-01` (`P0`) | Codex CLI | `gpt-6-luna` / `high` | `29cc41f` | detached `<scratch>/codex-r3` | `docs/stage6/20261214t180608z/reviews/CODEX_P0.md` | `DONE_FIXED_P0_01` (0 Crit, 0 High, 1 Med fixed `83/83`) |
| `TASK-CODEX-02` (`P1`) | Codex CLI | `gpt-6-luna` / `medium` | post-Wave3 SHA | detached `<scratch>/codex-p1` | `docs/stage6/20261214t180608z/reviews/CODEX_P1.md` | `QUEUED` |
| `TASK-CODEX-03` (`P2`) | Codex CLI | `gpt-6-luna` / `high` | `c377e00` | detached `<scratch>/codex-r2` | `docs/stage6/20261214t180608z/reviews/CODEX_P2.md` | `DONE_FIXED_P2_1` |
| `TASK-AGY-01` | Master + Python | scripts + V2 harvest | `68f335d2` (VM) | `agy/stage6-20261215` | `raw/v2-confirm/`, `scripts/analyze_v2.py`, `V2_RESULTS_VI.md`, `SHA11_PROFILE_VI.md`, `ABLATION_VI.md`, `VM_SHUTDOWN_REPORT.md` | `DONE_270_OF_270_V2_81_OF_81_SHARED_20_OF_20_R8_V3_VM_TERMINATED` |
| `TASK-CODEX-04` (`P3`) | Codex CLI | `gpt-6-luna` / `high` | `a17c88e` | detached `<scratch>/codex-p3-v2` | `docs/stage6/20261214t180608z/reviews/CODEX_P3.md` | `APPROVED_96_OF_100` (0 Crit, 0 High, 0 Med, 1 Low) |
| `TASK-AGY-02` | Master (AGY) | Claude Opus Low | post-P0/V2 | `agy/stage6-20261215` | `RUN_QUEUE.json`, next cohort batch plans | `PENDING_GATES` |

## 3. Quy tắc đồng thời Git và an toàn

1. Mỗi implementation subagent chỉ sửa đúng danh sách file được cấp (`write_allowlist`), không sửa cùng một nhóm file đồng thời.
2. Reviewer (Codex / independent-reviewer) chỉ chạy trên worktree detached tại candidate SHA đã ghim; không sửa `src/`, `tests/` hoặc `docs/overnight/supervisor/`.
3. Không merge vào `main`, không `force push`, không ghi đè evidence hoặc raw logs của tác nhân khác.
4. `EXPERIMENT_REGISTRY.csv` và `CROSS_AGENT_LEDGER.md` là nguồn chuẩn duy nhất.

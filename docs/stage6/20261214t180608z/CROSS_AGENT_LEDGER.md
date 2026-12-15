# Stage 6 Cross-Agent Task Ledger

Cập nhật: 2026-12-15T07:05Z (14:05 ICT) | Nhánh tích hợp: `agy/stage6-20261215` | HEAD cơ sở: `a2bdf30aafe14c2f522b1c9b6b69e47d59241429`

## 1. Preflight đa tác nhân (đã kiểm tra thực tế)

| Hệ thống | Trạng thái | Chi tiết xác minh | Chính sách sử dụng |
|---|---|---|---|
| **Antigravity Master** (Claude Opus Low) | `AVAILABLE` | Điều phối hiện tại | Quản lý DAG, ledger, tích hợp SHA, VM `cgra`, phân tích khoa học |
| **Antigravity Subagents** (Sonnet-class `inherit`) | `AVAILABLE` | `define_subagent` / `invoke_subagent` hoạt động | Thay thế tạm thời các tác vụ implementation/adapter của Devin; tối đa 2 specialist song song |
| **Codex CLI** (`0.172.0`) | `LIMITED_QUOTA` | `/Users/vuphuongpham/.volta/bin/codex`, `Logged in using ChatGPT`; quota còn ~11%, hồi ~14:26 ICT | Giữ 11% hiện tại, chỉ giao `P0..P3` sau khi hồi quota (~14:30 ICT); reviewer dùng worktree detached read-only trên candidate |
| **Devin** | `AUTH_VERIFIED_PENDING_ACU_BUDGET` | MCP `https://mcp.devin.ai/mcp` đã kết nối (30 tools), auth `Member` PASS (`devin_session_search`, `devin_session_insights`, `devin_list_integrations` OK; `devin_user_list` 403 thiếu `org.membership.view`); GitHub integration đã cài; chờ owner chốt ACU để smoke-test `devin_session_create` + repo `SAT-MapIt-Research` | Xem [DEVIN_INTEGRATION_REPORT.md](DEVIN_INTEGRATION_REPORT.md); chưa mở session tốn ACU trước khi owner duyệt ngân sách |
| **Gemini** | `LOW_QUOTA` | Gần hết quota | Không giao thêm tác vụ khi chưa hồi phục |
| **VM `cgra`** (`35.253.150.155`) | `RUNNING_V2_QUEUE` | Đang chạy `stage6-production-v2-confirm.service` (270 lượt, `68f335d2…`), self-cutoff `10:52:59Z` (17:52:59 ICT) | Chỉ Master được đụng VM; các agent khác tuyệt đối không truy cập VM |

## 2. Bảng điều phối nhiệm vụ (Task DAG)

| Task ID | Agent | Model / Effort | Pinned Input SHA | Worktree / Branch | Allowed Write Files | Trạng thái |
|---|---|---|---|---|---|---|
| `TASK-LEDGER-01` | Master (AGY) | Claude Opus Low | `a2bdf30` | `agy/stage6-20261215` | `CROSS_AGENT_LEDGER.md`, `codex_packets/*` | `IN_PROGRESS` |
| `TASK-DEVIN-01` (reassigned) | AGY `alg-specialist` | Sonnet-class (`inherit`) | `a2bdf30` | `agy/stage6-20261215` | `COVERAGE_MATRIX.csv`, `COVERAGE_MATRIX_VI.md`, `scripts/build_coverage_matrix.py` | `QUEUED` |
| `TASK-DEVIN-02` (reassigned) | AGY `alg-specialist` | Sonnet-class (`inherit`) | post-coverage SHA | `agy/stage6-20261215` | `docs/overnight/supervisor/{stage6_cohort_adapter.py,draft_stage6_cohort_rows.py,test_stage6_cohort_adapter.py}` | `PENDING_COVERAGE` |
| `TASK-CODEX-01` (`P0`) | Codex CLI | default / `high` | `a2bdf30` | detached `<scratch>/codex-review` | `docs/stage6/20261214t180608z/reviews/CODEX_P0.md` | `SCHEDULED_1430_ICT` |
| `TASK-CODEX-02` (`P1`) | Codex CLI | default / `medium` | post-coverage SHA | detached `<scratch>/codex-review` | `docs/stage6/20261214t180608z/reviews/CODEX_P1.md` | `PENDING_COVERAGE` |
| `TASK-CODEX-03` (`P2`) | Codex CLI | default / `high` | `a2bdf30` | detached `<scratch>/codex-review` | `docs/stage6/20261214t180608z/reviews/CODEX_P2.md` | `PENDING_P0` |
| `TASK-AGY-01` | Master + Python | scripts + Opus | `68f335d2` (VM) | `agy/stage6-20261215` | `raw/v2-confirm/`, `scripts/analyze_v2.py`, `V2_RESULTS_VI.md`, `VM_SHUTDOWN_REPORT.md` | `RUNNING_ON_VM_CUTOFF_1755_ICT` |
| `TASK-CODEX-04` (`P3`) | Codex CLI | default / `high` | post-V2 harvest SHA | detached `<scratch>/codex-review` | `docs/stage6/20261214t180608z/reviews/CODEX_P3.md` | `PENDING_V2_HARVEST` |
| `TASK-AGY-02` | Master (AGY) | Claude Opus Low | post-P0/P1/V2 | `agy/stage6-20261215` | `RUN_QUEUE.json`, next cohort batch plans | `PENDING_GATES` |

## 3. Quy tắc đồng thời Git và an toàn

1. Mỗi implementation subagent chỉ sửa đúng danh sách file được cấp (`write_allowlist`), không sửa cùng một nhóm file đồng thời.
2. Reviewer (Codex / independent-reviewer) chỉ chạy trên worktree detached tại candidate SHA đã ghim; không sửa `src/`, `tests/` hoặc `docs/overnight/supervisor/`.
3. Không merge vào `main`, không `force push`, không ghi đè evidence hoặc raw logs của tác nhân khác.
4. `EXPERIMENT_REGISTRY.csv` và `CROSS_AGENT_LEDGER.md` là nguồn chuẩn duy nhất.

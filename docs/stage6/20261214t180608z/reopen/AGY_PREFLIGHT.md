# Preflight tiếp quản AGY Stage 6

Thời điểm kiểm tra: 2026-12-15T05:25Z (12:25 ICT).

## 1. Cấu hình điều phối và quyền hạn thực tế

- Master Orchestrator: Gemini 4 Neon Medium.
- Default Executor: Gemini 4 Hydrogen Medium (áp dụng ở các pha triển khai tiếp theo khi điều phối subagent).
- Nhánh mới: `agy/stage6-20261215`, tạo từ checkpoint Codex `1b59f166df826481e8b15d3b267ab85a4b7fc2fa` (`codex/stage6-20261214t180608z`) và cherry-pick commit hạ tầng `abd81477c1a063e534d88e3d743501ee1446a67d` (`codex/stage6-infra`) thành `a21412c3db5ecf547e45531708af5daca9fd8047`.
- Worktree sạch tại thời điểm tạo, tách khỏi workspace `main` (vốn có file chưa commit từ trước).
- Công cụ cloud: `/private/tmp/cgra-gcloud.oVI8MM9n/google-cloud-sdk/bin/gcloud`.
- Trạng thái VM trước pilot: `cgra`, instance ID `3830561019432142323`, project `project-91efc1a9-daf9-4db1-89e`, zone `us-central1-b`, trạng thái `TERMINATED` (lastStopTimestamp `2026-12-14T20:41:46.335-08:00`, tức 11:41:46 ICT 15/12/2026).

## 2. Kiểm tra cục bộ trước Linux pilot

- Python venv: Python 3.15.2, pytest 9.2.0.
- `pytest docs/overnight/supervisor/test_stage6_adapter.py docs/overnight/supervisor/test_stage6_release.py docs/overnight/supervisor/test_supervisor.py tests/minimum_ii/test_stage6_encoding.py tests/minimum_ii/test_stage6_propagation.py`: **88 passed, 28 subtests passed** trong 3.34s.
- Registry `EXPERIMENT_REGISTRY.csv`: đủ 115 mã (40 S, 75 A); trạng thái kế thừa gồm 3 S `ALREADY_IMPLEMENTED` (A05, G01, M01), 10 S `PARTIAL` (B05, C03, C06, C07, D11, D12, D13, L01, L02, L03), 27 S `NOT_STARTED`, 75 A `NOT_STARTED`.

## 3. Đối chiếu số lượng dòng 60 và 72 trong bản nháp production

Kiểm tra trực tiếp `docs/overnight/supervisor/draft_stage6_rows.py` và `stage6_inputs.py` cho thấy mỗi lượt (repeat) sinh đúng **60 dòng**, không phải 72 dòng:

1. Cohort A1: 6 đồ thị × 2 cấu hình thanh ghi (`R=4`, `R=10`) × 4 biến thể (`v1`, `c03`, `d12`, `combined`) = **48 dòng**.
2. Cohort A0: 6 đồ thị × 2 biến thể (`v1`, `d12`) = **12 dòng**. `stage6_adapter.py` và `draft_stage6_rows.py` giới hạn A0 chỉ gồm `v1` và `d12` vì A0 lịch sử đã dùng miền offset (`c03` trùng `v1`, `combined` trùng `d12`). Các biến thể `d11` và `d13` chưa nằm trong `VARIANTS` của bản nháp này và được xếp vào pha mở rộng riêng sau khi đóng batch đầu tiên.
3. Tổng một lượt: 48 + 12 = **60 dòng** (không có trường hợp bị thiếu âm thầm trong phạm vi `v1/c03/d12/combined`).

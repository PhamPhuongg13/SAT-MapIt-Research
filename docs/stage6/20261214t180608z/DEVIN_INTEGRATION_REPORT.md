# Devin Integration Report (`TASK-DEVIN-SETUP`)

- **Thời điểm xác minh gần nhất:** 2026-12-15T10:48Z (17:48 ICT)
- **Trạng thái tổng thể:** `BLOCKED_FREE_PLAN_OUT_OF_QUOTA` (MCP auth + 30 tools PASS, nhưng `devin_session_create` trên Free Plan với ngân sách `$0` bị đình chỉ ngay với `status=suspended`, `status_detail=out_of_quota`, `acus_consumed=0.0`)

## 1. Môi trường, xác thực và kết nối MCP

- **Đường dẫn cấu hình MCP:** `~/.gemini/config/mcp_config.json` (server `devin`, Streamable HTTP `https://mcp.devin.ai/mcp`, không lưu hoặc in API key vào logs/Git).
- **MCP Initialization & Tool Discovery:** **PASS.** Antigravity đã nạp đủ **30 tool** dưới namespace `# devin`, gồm:
  - Quản lý session: `devin_session_create`, `devin_session_search`, `devin_session_interact`, `devin_session_gather`, `devin_session_events`, `devin_session_insights`
  - Repo / DeepWiki / Knowledge / Playbook: `list_wiki_repos`, `read_wiki_structure`, `read_wiki_contents`, `ask_wiki_question`, `devin_knowledge_manage`, `devin_playbook_manage`
  - Hệ thống & tích hợp: `devin_list_integrations`, `devin_find_setting`, `devin_user_list`, `devin_mcp_server_manage`, `devin_shared_file_manage`, `devin_automation_manage`, `devin_schedule_manage`, `devin_code_scan_manage`, `devin_threat_search`, `devin_oncall_manage`, `devin_review_manage`, `devin_review_billing_manage`, `devin_billing_tag_manage`, `devin_bot_create`, `devin_bot_templates`, `devin_blueprint_test`, `devin_reminder_manage`, `generate_wiki`.
- **Authentication & Role (`Member`):** **PASS cho các thao tác cốt lõi.**
  - Org ID tự động phân giải từ Service User key: `org-398a27a64cc9448fa631db6bb708e70c`.
  - `devin_session_search(first=5)` và `devin_session_insights(action="list", first=5)` đều thành công, trả về 3 session lịch sử của org.
  - `devin_user_list` trả lỗi **403 Forbidden** (`Missing required permission 'org.membership.view' on this organization`). Đây là giới hạn bình thường của role `Member` và không ảnh hưởng tới việc giao/theo dõi session lập trình.

## 2. Quyền truy cập repository `PhamPhuongg13/SAT-MapIt-Research`

- `devin_list_integrations(filter="installed")` xác nhận **GitHub** (`is_installed: true`, `/settings/integrations/github`) và **Slack** (`is_installed: true`) đã được cài đặt trên org.
- `list_wiki_repos` liệt kê **35** repository đã đánh chỉ mục DeepWiki dưới `PhamPhuongg13/*` (ví dụ `UniPass`, `NSC-SAT`, `nqueens-SAT`, `SAT_VuPhuong`); `PhamPhuongg13/SAT-MapIt-Research` chưa có trong danh mục DeepWiki (chỉ phản ánh việc chưa index wiki, không kết luận mất quyền GitHub).
- **Phần chưa kiểm chứng thực tế:** Quyền `devin_session_create` dưới role `Member` và quyền clone/push trực tiếp vào `PhamPhuongg13/SAT-MapIt-Research` trong sandbox Devin (cần kiểm chứng bằng 1 smoke-test session read-only sau khi owner duyệt mức ACU).

## 3. Quota, ACU và chi phí

- Các session lịch sử (`d99c564c...`, `1a40cbe5...`, `e5487447...`) đều ghi `acus_consumed=0.0` (được gói org bao phủ).
- MCP dưới role `Member` không có endpoint đọc trực tiếp số ACU còn lại của org; trang xem số liệu tiêu thụ trên Web UI là `https://app.devin.ai/settings/analytics?tab=consumption#analytics-consumption-dashboard` (yêu cầu quyền `org.consumption.view`).
- **Đã tuân thủ không tạo session phát sinh ACU** trong lượt kiểm tra này (`0` session mới được tạo).

## 4. Quy trình chuẩn hóa cho Stage 6

```text
Neon Medium (Master) -> Task Packet -> Devin Session -> Git Branch -> Tests -> Commit SHA -> AGY Integration -> Codex Independent Review
```

- Mỗi task giao Devin bắt buộc đính kèm `pinned_sha`, `allowed_files`, `acceptance_criteria`, giới hạn ACU và `stop_condition`.
- Devin không được phép tự merge `main`, sửa scientific contract hoặc truy cập VM `cgra`.

## 5. Kết luận & đề xuất bước tiếp theo

| Hạng mục | Trạng thái |
|---|---|
| Connection & MCP Discovery | `PASS` (30 tools) |
| Authentication | `PASS` (Service User `Member`, org `org-398a27a64cc9448fa631db6bb708e70c`) |
| Read-only Session Search/Insights | `PASS` (3 sessions) |
| GitHub Integration | `INSTALLED` (`SAT-MapIt-Research` chưa có DeepWiki; cần kiểm tra chọn repo trong GitHub App nếu là repo private) |
| Session Create / Gather Smoke Test | `BLOCKED_OUT_OF_QUOTA` (`b6296147c80f4886b49d468782aec1f8`: `status=suspended`, `status_detail=out_of_quota`, `acus_consumed=0.0`) |
| Tổng kết trạng thái | `BLOCKED_FREE_PLAN_OUT_OF_QUOTA` (`TASK-DEVIN-01` chuyển về Python/Executor cục bộ theo chính sách `$0` extra budget) |

## 6. Bằng chứng smoke-test thực tế (Free Plan, `$0` extra budget)

- **Session ID:** `b6296147c80f4886b49d468782aec1f8` ([Devin UI](https://app.devin.ai/sessions/b6296147c80f4886b49d468782aec1f8))
- **Thời điểm tạo:** `2026-12-15 10:46:46 UTC` (`devin_session_create` thành công, `status=claimed`)
- **Trạng thái kiểm tra:** `2026-12-15 10:48:13 UTC` (`devin_session_interact(action="get")` trả `status=suspended`, `status_detail=out_of_quota`, `acus_consumed=0.0`)
- **Kết luận vận hành:** Giữ nguyên cam kết `$0` không mua thêm credit/bật overage; chuyển các tác vụ implementation/coverage matrix/adapters có đặc tả rõ (`TASK-DEVIN-01`, `TASK-DEVIN-02`) sang Python scripts và Executor nội bộ để không làm gián đoạn chiến dịch.

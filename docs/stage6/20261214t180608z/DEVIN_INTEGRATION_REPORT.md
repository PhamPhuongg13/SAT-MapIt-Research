# Devin Integration Report (`TASK-DEVIN-SETUP`)

- **Thời điểm cập nhật:** 2026-12-15T10:26Z (17:26 ICT)
- **Trạng thái kết nối:** `CONFIGURED_PENDING_AUTH` (chưa đánh dấu `DEVIN_READY`)

## 1. Môi trường & cấu hình MCP

- **Đường dẫn cấu hình MCP của AGY:** `~/.gemini/config/mcp_config.json` (theo tài liệu `agy-customizations/docs/mcp_servers.md`; tệp trước đó rỗng 0 byte và không có server nào bị ghi đè).
- **Server đã khai báo:**
  - Key: `devin`
  - URL: `https://mcp.devin.ai/mcp`
  - Transport: Streamable HTTP
  - Header mẫu: `Authorization: Bearer <DEVIN_API_KEY>` (không lưu khóa thật trong repository, logs hay lịch sử hội thoại).
- **Kiểm tra công cụ cục bộ:** `devin` CLI không có trên PATH; không có biến môi trường `DEVIN*`.

## 2. Trạng thái xác thực, công cụ & quyền truy cập

| Hạng mục | Trạng thái | Ghi chú thực tế |
|---|---|---|
| Connection status | `CONFIGURED_PENDING_AUTH` | Đã cấu hình `https://mcp.devin.ai/mcp` trong `~/.gemini/config/mcp_config.json`; probe POST trả `HTTP 401` (endpoint hoạt động, chờ Bearer auth) |
| Authentication status | `MISSING_API_KEY` | Thiếu Service User API Key (`cog_...`) từ tài khoản Devin |
| Available tools | `NONE_DISCOVERED_YET` | Chưa phát hiện trong AGY vì chưa xác thực; dự kiến sau khi kết nối: `list_available_repos`, `devin_session_search`, `devin_session_create`, `devin_session_interact`, `devin_session_gather` |
| Repository access | `UNVERIFIED_PENDING_AUTH` | Chưa kiểm chứng quyền đọc/ghi nhánh trên `PhamPhuongg13/SAT-MapIt-Research` |
| Session management | `UNVERIFIED_PENDING_AUTH` | Chưa tạo smoke-test session để tránh lỗi auth hoặc tiêu ACU khi chưa xác nhận quota |
| Quota / budget | `UNKNOWN_NEEDS_OWNER` | Owner chưa xác nhận hạn mức ACU cho phép |

## 3. Quy trình chuẩn hóa khi Devin sẵn sàng (`DEVIN_READY`)

```text
Neon Medium (Master) -> Task Packet -> Devin Session -> Git Branch -> Tests -> Commit SHA -> AGY Integration -> Codex Independent Review
```

Quy tắc bắt buộc cho mọi task giao Devin:
1. Ghi rõ `pinned input SHA`, `allowed write files`, `acceptance criteria`, giới hạn ACU và `stop condition`.
2. Devin chỉ làm việc trên nhánh/PR riêng, tuyệt đối không merge `main`, không tự thay đổi scientific contract và không truy cập VM `cgra`.

## 4. Thao tác một lần cần Owner thực hiện để kích hoạt `DEVIN_READY`

1. Đăng nhập tài khoản Devin (Web UI) -> vào phần **Settings / API Keys** -> tạo một **Service User API Key** (định dạng `cog_...`; tránh dùng key cũ `apk_` vì không hỗ trợ session tools) và kiểm tra quyền truy cập repository `PhamPhuongg13/SAT-MapIt-Research` cùng hạn mức ACU.
2. Mở tệp `~/.gemini/config/mcp_config.json` trên máy và thay `<DEVIN_API_KEY>` bằng API key vừa tạo (nếu dùng enterprise/PAT yêu cầu Org ID, thêm `"X-Org-Id": "<ORG_ID>"` trong `headers`). Không dán API key vào chat hoặc commit lên Git.
3. Trong giao diện Antigravity, mở **Additional Options (...) > MCP Servers** để tải lại cấu hình `devin` (hoặc khởi động lại phiên nếu cần).
4. Báo lại cho agent biết khi đã gắn key xong cùng giới hạn ACU cho phép để agent chạy bước kiểm chứng thực tế (`list_available_repos`, `devin_session_search` read-only trước khi chạy smoke-test session) và cập nhật sang `DEVIN_READY`.

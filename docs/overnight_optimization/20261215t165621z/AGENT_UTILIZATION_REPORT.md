# Agent Utilization Report

## Trạng thái tổng hợp

Campaign state ghi nhận Codex `gpt-6-luna` với effort `high`, orchestrator `neon_low`, executor `hydrogen_medium`, và Devin `DISABLED`. `AGENT_LEDGER.csv` hiện chỉ có header, không có hàng worker hay output hash; vì vậy báo cáo này không gán số lượng task, thời lượng hay đóng góp cho từng agent ngoài các trường đã ghi trong campaign state.

Yêu cầu closure gọi Hydrogen là “flash”, nhưng không có trường nào trong repository xác nhận nhãn đó; state chỉ ghi `hydrogen_medium`. Báo cáo giữ nguyên giá trị nguồn.

| Vai trò | Bằng chứng trong repository | Kết luận có thể xác nhận |
|---|---|---|
| Codex | `CAMPAIGN_STATE.json` → `routing.codex_model`, `routing.codex_effort` | `gpt-6-luna`, `high` |
| Hydrogen | `CAMPAIGN_STATE.json` → `routing.executor` | `hydrogen_medium` được khai báo là executor; không có log sử dụng chi tiết trong ledger |
| Neon | `CAMPAIGN_STATE.json` → `routing.orchestrator` | `neon_low` được khai báo là orchestrator; không có log sử dụng chi tiết trong ledger |
| Devin | `CAMPAIGN_STATE.json` → `routing.devin` | `DISABLED`; mức sử dụng 0% chỉ được báo theo trạng thái disabled, không có thống kê runtime riêng |
| cgra VM | `CAMPAIGN_STATE.json` có `vm_status: TERMINATED`; `VM_SHUTDOWN_REPORT.md` mô tả giới hạn bằng chứng | trạng thái lifecycle được campaign ghi là `TERMINATED`; artifact benchmark Linux không chứa event hoặc thời điểm shutdown |

## Giới hạn xác nhận

`raw/overnight_cgra_confirm.json` và `raw/cgra_isolated_confirm.json` là artifact kết quả Linux, không phải lịch sử cloud instance. `VM_SHUTDOWN_REPORT.md` nói rõ direct cloud confirmation và shutdown time không được xác minh trong evidence được cung cấp. Vì vậy “TERMINATED” là trạng thái trong record campaign, không phải xác nhận độc lập từ cloud control plane. Artifact cô lập có 10 hàng: 9 `PROVEN_FEASIBLE` và một `WORKER_ERROR`; hàng A1/R4 của `o19_o6prog` bị Stage 6 validator từ chối allocation evidence.

Nguồn: `CAMPAIGN_STATE.json`, `AGENT_LEDGER.csv`, `VM_SHUTDOWN_REPORT.md`, `raw/cgra_isolated_confirm.json`.

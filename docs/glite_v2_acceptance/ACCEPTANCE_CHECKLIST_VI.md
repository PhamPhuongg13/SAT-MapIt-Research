# Bảng kiểm nghiệm thu bản G-Lite v2 (`v0.6-glite-v2-rc1`)

## 12 tiêu chí kỹ thuật và khoa học đã xác minh

| # | Tiêu chí | Trạng thái | Bằng chứng |
|---:|---|---|---|
| 1 | Đóng băng mã nguồn solver `src/` | [x] ĐẠT | `git diff 6bf3ffa1e..HEAD -- src/` trả về 0 dòng thay đổi. |
| 2 | Toàn vẹn dữ liệu phát triển WP38-WP45 (WP46) | [x] ĐẠT | `audit_wp46_evidence.py`: 2,741/2,741 SHA-256 khớp, 333/333 witnesses hợp lệ. |
| 3 | Chứng minh lý thuyết G-Lite v2 (WP47-WP48) | [x] ĐẠT | 14/14 thành phần `PROVED` trong `M_abstract`, 0 phản ví dụ. |
| 4 | Trung thực ngẫu nhiên bộ giải (WP49) | [x] ĐẠT | 0/8 backend nhận `configure` seed; `solver_seed_applied = false` trên 460/460 nhánh chính. |
| 5 | Ranh giới đối chiếu prior art (WP50) | [x] ĐẠT | `SAT-MapIt Original` gắn nhãn `NOT_COMPARABLE`; số liệu bài báo tách khỏi JSON thực nghiệm. |
| 6 | Giao thức tiền đăng ký Holdout (WP51 + WP53) | [x] ĐẠT | Khóa 23 ca V3 (`holdout_sha256: ff8346e8b7edd6be...`), 118/118 `SHA256SUMS` WP48-WP53 OK. |
| 7 | Thực thi Holdout V3 trên Linux VM `cgra` (WP52) | [x] ĐẠT | 460/460 nhánh chính và 60/60 nhánh `set_phases` (520/520 `cgroup_isolated = true`, `MemoryMax = 8 GiB`, 0 OOM). |
| 8 | Tắt máy GCP VM `cgra` | [x] ĐẠT | `VM_SHUTDOWN_REPORT_WP52.md` xác nhận `gcloud` trạng thái `TERMINATED` (uptime 2h 39m 58s). |
| 9 | Tái kiểm định kép 100% witness WP52 | [x] ĐẠT | `verify_wp52_evidence.py` (0 import `src.*`): 205/205 hợp lệ, 0 sai, 0 lỗi. |
| 10 | Phân tích lỗ hổng và lộ trình v3 tách biệt (WP54) | [x] ĐẠT | Tách khỏi WP52, giữ `src/` bất biến, yêu cầu dùng Holdout V4 mới nếu tối ưu thêm. |
| 11 | Kiểm toán độc lập hậu-Holdout (WP55) | [x] ĐẠT | Phán quyết `APPROVED_POST_HOLDOUT_EVIDENCE` / `READY_FOR_PAPER_DRAFTING_M_ABSTRACT_SCOPE`; 1,462/1,462 `SHA256SUMS` WP52-WP55 OK. |
| 12 | Nhất quán gói hồ sơ nghiệm thu | [x] ĐẠT | 6/6 SVG hợp lệ, tích hợp đủ 4 điểm đính chính WP55, 79/79 pytest PASS và 11/11 `SHA256SUMS` gói nghiệm thu OK. |

## Phần xác nhận của Chủ nhiệm Nghiên cứu

- [ ] Phê duyệt nghiệm thu bản G-Lite v2 (`v0.6-glite-v2-rc1`) với cấu hình chuẩn `dir_g_lite_v2_nostab`.
- [ ] Merge `release/glite-v2-acceptance` về `main`, cập nhật `README.md` và `docs/research_roadmap.md`, gắn tag chính thức `v0.6-glite-v2`.
- [ ] Chọn bước tiếp theo sau nghiệm thu: chuyển sang Chặng 6 (viết bài báo trong phạm vi `M_abstract`) hoặc mở nhánh nghiên cứu mới cho vòng tối ưu v3 kèm bộ Holdout V4.

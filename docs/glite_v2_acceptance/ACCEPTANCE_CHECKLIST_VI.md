# BẢNG KIỂM KÝ DUYỆT NGHIỆM THU — G-LITE v2 (`v0.6-glite-v2-rc1`)

**Chủ nhiệm Nghiên cứu sử dụng tài liệu này để rà soát nhanh và xác nhận chốt bản G-Lite v2.**

---

## 1. Bảng kiểm 12 tiêu chí kỹ thuật & khoa học (đã đối soát tự động)

| # | Tiêu chí nghiệm thu | Trạng thái | Bằng chứng xác minh |
|---:|---|---|---|
| 1 | Mã nguồn solver `src/` đóng băng tuyệt đối | **[x] ĐẠT** | `git diff 6bf3ffa1e..HEAD -- src/` trả về `0` dòng thay đổi. |
| 2 | Toàn vẹn dữ liệu phát triển WP38–WP45 (WP46) | **[x] ĐẠT** | `audit_wp46_evidence.py`: `2,741/2,741` SHA-256 khớp, `333/333` witnesses hợp lệ. |
| 3 | Chứng minh lý thuyết G-Lite v2 (WP47–WP48) | **[x] ĐẠT** | `14/14` thành phần `PROVED` trong `M_abstract`, `0` phản ví dụ qua kiểm tra đối kháng. |
| 4 | Trung thực đo lường ngẫu nhiên bộ giải (WP49) | **[x] ĐẠT** | `0/8` backend nhận `configure` seed; `solver_seed_applied = false` trên 100% Nhánh Chính. |
| 5 | Ranh giới đối chiếu Prior Art (WP50) | **[x] ĐẠT** | `SAT-MapIt Original` gắn nhãn `NOT_COMPARABLE`; số liệu bài báo tách khỏi JSON thực nghiệm. |
| 6 | Giao thức tiền đăng ký Holdout (WP51 + WP53) | **[x] ĐẠT** | Khóa `23` ca V3 (`holdout_sha256: ff8346e8b7edd6be...`), `118/118` `SHA256SUMS` WP48–WP53 OK. |
| 7 | Thực thi Holdout V3 trên Linux VM `cgra` (WP52) | **[x] ĐẠT** | `460/460` Nhánh Chính + `60/60` Nhánh `set_phases` (`520/520` `cgroup_isolated=true`, `MemoryMax=8G`, `0` OOM). |
| 8 | Tắt máy GCP VM `cgra` an toàn | **[x] ĐẠT** | `VM_SHUTDOWN_REPORT_WP52.md` xác nhận `gcloud` **`TERMINATED`** (uptime `2h 39m 58s < 5.5h`). |
| 9 | Tái kiểm định kép 100% witness WP52 | **[x] ĐẠT** | `verify_wp52_evidence.py` (`0` import `src.*`): `205/205` hợp lệ, `0` sai, `0` lỗi. |
| 10 | Phân tích lỗ hổng & lộ trình v3 tách biệt (WP54) | **[x] ĐẠT** | Tách biệt khỏi WP52, giữ `src/` bất biến, khóa quy tắc bắt buộc dùng Holdout V4 mới. |
| 11 | Kiểm toán độc lập hậu-Holdout (WP55) | **[x] ĐẠT** | Phán quyết **`APPROVED_POST_HOLDOUT_EVIDENCE`** / **`READY_FOR_PAPER_DRAFTING_M_ABSTRACT_SCOPE`**; `1,462/1,462` `SHA256SUMS` WP52–WP55 OK. |
| 12 | Hồ sơ nghiệm thu hợp nhất & nhất quán dữ liệu | **[x] ĐẠT** | Sinh 100% tự động từ 8 JSON gốc, `6/6` SVG hợp lệ, đính chính đủ 4 điểm WP55, vượt qua bộ kiểm thử tự động & `SHA256SUMS` gói nghiệm thu. |

---

## 2. Quyết định phê duyệt của Chủ nhiệm Nghiên cứu (chờ bạn xác nhận)

Sau khi đọc [GLITE_V2_ACCEPTANCE_REPORT_VI.html](./GLITE_V2_ACCEPTANCE_REPORT_VI.html) hoặc [GLITE_V2_ACCEPTANCE_DOSSIER_VI.md](./GLITE_V2_ACCEPTANCE_DOSSIER_VI.md), bạn chỉ cần nhắn chọn các bước tiếp theo:

- [ ] **Phê duyệt nghiệm thu bản G-Lite v2 (`v0.6-glite-v2-rc1`)** với cấu hình chuẩn `dir_g_lite_v2_nostab`.
- [ ] **Đồng bộ về nhánh `main`:** Merge `release/glite-v2-acceptance` về `main`, cập nhật `README.md` & `docs/research_roadmap.md` ở thư mục gốc và gắn tag chính thức `v0.6-glite-v2`.
- [ ] **Lựa chọn hướng đi tiếp theo sau nghiệm thu:**
  - *Hướng A (Chặng 6 — Xuất bản):* Soạn bản thảo bài báo khoa học hoàn chỉnh theo khung Chương 8 (phạm vi `M_abstract`).
  - *Hướng B (Vòng nghiên cứu v3):* Mở nhánh mới triển khai 5 tối ưu WP54 (ngưỡng `SB-Twin`, khởi đầu `fanout_lb` từ `max(ResMII, RecMII)`, tắt mặc định `SB-Stab`, bắt sớm chu trình âm) kèm bộ **Holdout V4 đóng băng hoàn toàn mới**.

# Checklist nghiệm thu bản G-Lite v2 (`v0.6-glite-v2-rc1`)

## 12 tiêu chí kỹ thuật và khoa học đã xác minh

| # | Tiêu chí | Trạng thái | Bằng chứng |
|---:|---|---|---|
| 1 | Đóng băng source `src/` | [x] PASS | `git diff 6bf3ffa1e..HEAD -- src/` trả về 0 dòng thay đổi. |
| 2 | Toàn vẹn dữ liệu dev WP38-WP45 (WP46) | [x] PASS | `audit_wp46_evidence.py`: 2,741/2,741 SHA-256 khớp, 333/333 witnesses valid. |
| 3 | Proof audit G-Lite v2 (WP47-WP48) | [x] PASS | 14/14 thành phần `PROVED` trong `M_abstract`, 0 counterexamples. |
| 4 | Trung thực solver randomization (WP49) | [x] PASS | 0/8 backend nhận `configure` seed; `solver_seed_applied = false` trên 460/460 primary trials. |
| 5 | Ranh giới đối chiếu prior art (WP50) | [x] PASS | `SAT-MapIt Original` gắn nhãn `NOT_COMPARABLE`; paper numbers tách khỏi pilot JSON. |
| 6 | Preregistration Holdout (WP51 + WP53) | [x] PASS | Khóa 23 V3 cases (`holdout_sha256: ff8346e8b7edd6be...`), 118/118 `SHA256SUMS` WP48-WP53 OK. |
| 7 | Chạy Holdout V3 trên Linux VM `cgra` (WP52) | [x] PASS | 460/460 primary và 60/60 `set_phases` (520/520 `cgroup_isolated = true`, `MemoryMax = 8 GiB`, 0 OOM). |
| 8 | Tắt GCP VM `cgra` | [x] PASS | `VM_SHUTDOWN_REPORT_WP52.md` xác nhận `gcloud` status `TERMINATED` (uptime 2h 39m 58s). |
| 9 | Re-validate độc lập 100% witness WP52 | [x] PASS | `verify_wp52_evidence.py` (0 import `src.*`): 205/205 valid, 0 invalid, 0 errors. |
| 10 | Gap analysis và roadmap v3 tách biệt (WP54) | [x] PASS | Tách khỏi WP52, giữ `src/` bất biến, yêu cầu Holdout V4 mới nếu tối ưu thêm. |
| 11 | Audit độc lập hậu-Holdout (WP55) | [x] PASS | Verdict `APPROVED_POST_HOLDOUT_EVIDENCE` / `READY_FOR_PAPER_DRAFTING_M_ABSTRACT_SCOPE`; 1,462/1,462 `SHA256SUMS` WP52-WP55 OK. |
| 12 | Nhất quán gói nghiệm thu | [x] PASS | 6/6 SVG valid, tích hợp đủ 4 điểm đính chính WP55, 79/79 pytest PASS và 11/11 `SHA256SUMS` gói nghiệm thu OK. |

## Phần xác nhận của Principal Investigator

- [ ] Duyệt nghiệm thu bản G-Lite v2 (`v0.6-glite-v2-rc1`) với canonical variant `dir_g_lite_v2_nostab`.
- [ ] Merge `release/glite-v2-acceptance` về `main`, cập nhật `README.md` và `docs/research_roadmap.md`, gắn tag chính thức `v0.6-glite-v2`.
- [ ] Chọn bước tiếp theo: sang Chặng 6 (viết paper trong scope `M_abstract`) hoặc mở nhánh mới cho vòng tối ưu v3 kèm Holdout V4.

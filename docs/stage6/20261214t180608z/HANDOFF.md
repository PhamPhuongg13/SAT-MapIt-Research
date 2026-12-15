# Stage 6 Handoff Checkpoint (`agy/stage6-20261215`)

- **Thời điểm cập nhật:** 2026-12-15T12:00Z (19:00 ICT)
- **Nhánh Git:** `agy/stage6-20261215`
- **Trạng thái chiến dịch:** `CHANGES_REQUIRED — PARTIAL_COMPLETION` (đang thực hiện Finalization Wave 1)
- **Trạng thái VM `cgra`:** **`TERMINATED`** (Instance `3830561019432142323`, `lastStopTimestamp: 2026-12-15T02:55:29.578-08:00`)

## 1. Tiến độ hiện tại (đã đồng bộ)

- **Screen-R1 (`raw/screen-r1/`):** `60/60` lượt hoàn tất (`41 MAPPED` pass validator `41/41`, `3 TIMEOUT`, `16 OOM`).
- **V2 Production Screening (`raw/v2-confirm/`, release `68f335d2…`):**
  - Thiết kế queue chuẩn: `Round 1: 126` lượt (`18` cấu hình × `7` biến thể), `Round 2: 72` lượt (`18 × 4` core), `Round 3: 72` lượt (`18 × 4` core) = `270` lượt.
  - Đã thực thi: **`113/270`** lượt (`100 MAPPED` pass validator `100/100`, `12 OOM`, `1 WATCHDOG_LOST`, còn `157 NOT_RUN`).
  - Hoàn tất **`16/18`** matched blocks Round 1; riêng `sha11 A1` (`R=4, 10`) giải được ở `II=8` trên `s2_only` (`3.02s/166 MiB`), `v2_all` (`0.96s/56.3 MiB`), `v2_cd19` (`1.81s/160.3 MiB`), `v2_cegar` (`3.47s/31.25 MiB`) trong khi `v1`, `c03_d12`, `s1_only` đều OOM (`8192 MiB`). `sha11 A0` chưa hoàn thành.
- **Điều tra dừng sớm VM (`HIGH-05`):** [VM_EARLY_SHUTDOWN_ROOT_CAUSE_VI.md](VM_EARLY_SHUTDOWN_ROOT_CAUSE_VI.md) — xác định dừng sớm `07:13:49Z` do lệnh `operationType: stop` từ host API lúc `07:12:58.700Z`, không phải preemption hay supervisor crash.
- **Sổ khắc phục & Rubric chuẩn:** [FINALIZATION_REMEDIATION_REGISTER.csv](FINALIZATION_REMEDIATION_REGISTER.csv) · [RUBRIC_AND_RANKING_SPEC.md](RUBRIC_AND_RANKING_SPEC.md) · [RUNTIME_FEATURE_MANIFEST.json](RUNTIME_FEATURE_MANIFEST.json).

## 2. Việc còn lại theo DAG

1. **Wave 2:** Chạy nốt `158` lượt V2 continuation (`157 NOT_RUN` + `1 WATCHDOG_LOST` retry) trên `cgra` theo bounded release an toàn.
2. **Wave 3–5:** Focused ablation tách nhân tử hóa vs streaming, domain, G05, eager vs lazy; profiling 16 pha `sha11`; đánh giá R7–R10 (`Hall`, `Interval`, `RA core`, `Adaptive RecMII`) và đóng gói Research V3 adaptive mapper thực sự.
3. **Wave 6–8:** Mở rộng holdout/scalability, nâng cấp 115 báo cáo theo khung 25 mục §13.1, khôi phục bảng xếp hạng §8.1 (`20/20/15/15/15/10/5`) + workbook công thức + cache, và chạy final independent audit `>= 90/100` theo đúng §8.4.

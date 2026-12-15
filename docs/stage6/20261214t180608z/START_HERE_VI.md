# SAT-MapIt Stage 6 — Tổng quan điều hành và điểm bắt đầu (`START_HERE_VI.md`)

Cập nhật lúc: 2026-12-15T12:00Z (19:00 ICT) | Nhánh: `agy/stage6-20261215` | Trạng thái: **`CHANGES_REQUIRED — PARTIAL_COMPLETION`** | VM `cgra`: **`TERMINATED`**

## 1. Đọc gì trước tiên

1. Sổ theo dõi khắc phục (`HIGH-01..05`, `MEDIUM-01..05`): [FINALIZATION_REMEDIATION_REGISTER.csv](FINALIZATION_REMEDIATION_REGISTER.csv)
2. Rubric & công thức xếp hạng chuẩn §8.1 / §8.4: [RUBRIC_AND_RANKING_SPEC.md](RUBRIC_AND_RANKING_SPEC.md)
3. Điều tra nguyên nhân dừng sớm VM `cgra`: [VM_EARLY_SHUTDOWN_ROOT_CAUSE_VI.md](VM_EARLY_SHUTDOWN_ROOT_CAUSE_VI.md)
4. Runtime feature manifest thực tế của từng variant: [RUNTIME_FEATURE_MANIFEST.json](RUNTIME_FEATURE_MANIFEST.json)
5. Trạng thái bàn giao & hàng đợi: [HANDOFF.md](HANDOFF.md) · [RUN_QUEUE.json](RUN_QUEUE.json) · [GATE_STATUS.json](GATE_STATUS.json) · [VM_SHUTDOWN_REPORT.md](VM_SHUTDOWN_REPORT.md)

## 2. Kết quả đã xác thực

- **Screen-R1:** `60/60` (`41 MAPPED` pass validator, `3 TIMEOUT`, `16 OOM`; `C03+D12` giải `gsm1` & `stringsearch1`, `sha11` OOM `10/10`).
- **V2 Screening (`68f335d2…`, `113/270` lượt):** `100 MAPPED` (`100/100` pass validator), `12 OOM`, `1 WATCHDOG_LOST`, `157 NOT_RUN`. `v2_all` là leading screening candidate (`sha11 A1`: `0.960s / 56.34 MiB`), `s2_only` (`3.016s / 166.25 MiB`) và `v2_cegar` (`3.470s / 31.25 MiB`) đạt kết quả tốt về tính đơn giản và RAM thấp.
- **Lưu ý trung thực:** Các số V2 hiện tại mới là Round-1 screening (`16/18` khối), chưa phải 3-round confirmation; bảng xếp hạng chính thức theo §8.1 (`PROVISIONAL`) sẽ được cập nhật sau khi hoàn tất continuation, ablation cô lập và final independent audit.

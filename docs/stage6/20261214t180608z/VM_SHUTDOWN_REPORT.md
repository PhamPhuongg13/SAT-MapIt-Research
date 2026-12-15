# Báo cáo trạng thái tắt máy ảo `cgra` (`VM_SHUTDOWN_REPORT`)

- **VM Instance:** `cgra` (ID: `3830561019432142323`, Project: `project-91efc1a9-daf9-4db1-89e`, Zone: `us-central1-b`).
- **Trạng thái xác minh cuối cùng:** **`TERMINATED`** (`lastStopTimestamp: 2026-12-15T05:19:46.063-08:00`, xác minh trực tiếp qua `gcloud compute instances describe cgra`).
- **Lịch sử phiên làm việc gần nhất:**
  1. Khởi động `cgra` để chạy bộ Research V3 cgroup v2 (`run_v3_cgra_suite.py`: 51/51 lượt hoàn tất).
  2. Chạy tiếp batch nối tiếp V2 (`s6-v2-cont-20261215`, `release_sha256: b71bec219e5e06c942781aaa8f225ce8930e5435d07aff91bc640dfa7dcf94c0`): 158/158 lượt hoàn tất trong 39m 57s (`status=0`, không còn `NOT_RUN` hay `WATCHDOG_LOST`).
  3. Thu hoạch toàn bộ dữ liệu thô về `raw/v3-suite/` và `raw/v2-cont/` (bảo toàn nguyên vẹn `raw/v2-confirm/`).
  4. Dừng `cgra` ngay lập tức bằng `gcloud compute instances stop cgra` và xác nhận `TERMINATED`.

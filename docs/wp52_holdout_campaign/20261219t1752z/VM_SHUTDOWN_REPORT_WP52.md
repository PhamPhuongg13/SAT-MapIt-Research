# WP52 — Báo cáo Thực thi và Tắt máy GCP VM `cgra` (`VM_SHUTDOWN_REPORT_WP52`)

- **Chiến dịch:** WP52 Frozen V3 Holdout Campaign (`20261219t1752z`)
- **Worktree lưu trữ:** `/Users/vuphuongpham/.gemini/antigravity/brain/5a196b19-505d-4b09-a5f1-5322b14cd93e/scratch/overnight-opt`
- **Nhánh & Commit thực thi trên VM:** `agy/wp52-54-holdout-20261220` (`git_head`: `e3e519c14b6e56de2054c8f6f5a6c4ed07a6d8ac`; `src/` đóng băng hoàn toàn tại `6bf3ffa1e`)
- **Thư mục artifact:** `docs/wp52_holdout_campaign/20261219t1752z/`

---

## 1. Định danh hạ tầng & Thời gian vận hành (UTC)

| Tham số | Giá trị xác minh |
|---|---|
| **Instance Name** | `cgra` |
| **Instance ID** | `3830561019432142323` |
| **GCP Project** | `project-91efc1a9-daf9-4db1-89e` |
| **Zone** | `us-central1-b` |
| **Machine Type** | `c4-highcpu-8` (`8` vCPU, `x86_64`) |
| **Hệ điều hành / Kernel** | Linux `6.8.0-1077-gcp` |
| **Môi trường Python / SAT** | Python `3.10.12`, `python-sat==1.9.dev27` |
| **Thời điểm khởi động VM (Start UTC)** | `2026-12-19T17:52:52.632Z` (`2026-12-19T09:52:52.632-08:00`) |
| **Preflight cgroup v2 (`wp52_linux_cgroup_proof.json`)** | `2026-12-19T17:54:25.478086+00:00` (`preflight_passed: true`) |
| **Thời điểm bắt đầu chiến dịch (`campaign_meta.json`)** | `2026-12-19T17:54:26Z` (`2026-12-19T17:54:26.103739+00:00`) |
| **Thời điểm hoàn tất chiến dịch (`520/520` trials)** | `2026-12-19T19:53:40Z` (`CAMPAIGN_EXIT_CODE=0`, ~`119m 14s` chạy benchmark) |
| **Thời điểm gửi lệnh tắt máy (`gcloud compute instances stop`)** | `2026-12-19T20:31:57Z` |
| **Thời điểm tắt máy hoàn tất (Stop Completed UTC)** | `2026-12-19T20:32:52Z` (`lastStopTimestamp: 2026-12-19T20:32:50.295Z` / `2026-12-19T12:32:50.295-08:00`) |
| **Tổng thời gian bật VM (Total VM Uptime)** | **`2h 39m 58s`** (`159m 58s` / `9,598s`) |
| **Ngưỡng giới hạn cứng theo giao thức (Hard Uptime Cap)** | `5.5h` (`330m` / `19,800s`) — **KHÔNG chạm ngưỡng** (`timeout 19800` không kích hoạt) |

---

## 2. Tóm tắt kiểm tra cô lập cgroup v2 trước khi chạy và thu hoạch dữ liệu

1. **Preflight cgroup v2 (`wp52_linux_cgroup_proof.json`):**
   - `outer_scope_check`: `cpus_allowed_list = "0"` (`taskset -c 0`), `memory_max_bytes = 8589934592` (`8 GiB`).
   - Kiểm tra 2 tiến trình High (`64 MiB`) rồi Low (`1 MiB`) qua `cgra_repro_runner`: `high_trial.cgroup_peak_bytes = 70066176` (`66.82 MiB`), `low_trial.cgroup_peak_bytes = 4034560` (`3.85 MiB`), `high_trial.cgroup_identity != low_trial.cgroup_identity`, cả hai đều ghi nhận `cgroup_isolated: true`, `cgroup_worker_membership_verified: true`, và `cgroup_memory_max_bytes: 8589934592`.
2. **Hoàn tất chạy và thu hoạch (Harvest):**
   - Chiến dịch hoàn tất toàn bộ `520/520` trial (`460` Nhánh Chính + `60` Nhánh phụ `set_phases`) lúc `2026-12-19T19:53:40Z` với mã thoát `0`.
   - Toàn bộ artifact (`campaign_meta.json`, `wp52_linux_cgroup_proof.json`, `raw_trials.jsonl`, `results_wp52_primary.json`, `results_wp52_set_phases.json`, `inputs/`, `trials/`, `set_phases_track/`) đã được đóng gói và tải đầy đủ về máy cục bộ trước khi tắt VM.
   - Kiểm định độc lập cục bộ sau thu hoạch bằng `scripts/verify_wp52_evidence.py` (không gọi solver):
     `[WP52-VERIFY] PASS | primary=460 set_phases=60 revalidated_witnesses=205/205 invalid_witnesses=0 errors=0`.

---

## 3. Bằng chứng gốc xác nhận VM `cgra` đã `TERMINATED`

Lệnh tắt VM đã thực thi tại `2026-12-19T20:31:57Z`:

```bash
gcloud compute instances stop cgra \
  --project=project-91efc1a9-daf9-4db1-89e \
  --zone=us-central1-b \
  --quiet
```

Kết quả nguyên văn từ `gcloud compute instances describe cgra` kiểm tra trực tiếp sau khi tắt (`VERIFY_UTC=2026-12-19T20:32:51Z`, hoàn tất tắt lúc `2026-12-19T20:32:52Z`):

```yaml
VERIFY_UTC=2026-12-19T20:32:51Z
id: '3830561019432142323'
lastStartTimestamp: '2026-12-19T09:52:52.632-08:00'
lastStopTimestamp: '2026-12-19T12:32:50.295-08:00'
machineType: https://www.googleapis.com/compute/v1/projects/project-91efc1a9-daf9-4db1-89e/zones/us-central1-b/machineTypes/c4-highcpu-8
name: cgra
status: TERMINATED
zone: https://www.googleapis.com/compute/v1/projects/project-91efc1a9-daf9-4db1-89e/zones/us-central1-b
```

Xác nhận: GCP VM `cgra` (`3830561019432142323`) đang ở trạng thái **`TERMINATED`**, tổng thời gian bật `2h 39m 58s` nằm gọn trong giới hạn `5.5h` (`19,800s`).

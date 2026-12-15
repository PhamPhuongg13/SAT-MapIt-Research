# Điều tra nguyên nhân gốc rễ VM `cgra` dừng sớm (`HIGH-05` — `VM_EARLY_SHUTDOWN_ROOT_CAUSE_VI`)

## 1. Bối cảnh sự cố

- **Batch:** `s6-v2-confirm-20261215` (release SHA-256 `68f335d244e792ca2e88f51d92f87f8be24821ab6fa7ebe2b0b8f68387876d7d`, 270 lượt).
- **Thời điểm khởi chạy dịch vụ trên VM:** `2026-12-15T06:53:03Z` (`2026-12-14T22:53:03-08:00`), với `hard_deadline` trong `checkpoint.json` là `2026-12-15T10:52:59.543066+00:00` (cửa sổ 4 giờ).
- **Thời điểm VM dừng thực tế:** `2026-12-15T07:13:49.613Z` (`lastStopTimestamp: 2026-12-14T23:13:49.613-08:00`), sớm hơn `hard_deadline` khoảng **3 giờ 39 phút**, sau khi mới hoàn thành `113/270` lượt (`100 MAPPED`, `12 OOM`, `1 WATCHDOG_LOST`, `157 NOT_RUN`).

## 2. Dòng thời gian đối chiếu từ bằng chứng thực tế

Nguồn đối chiếu: [cgra-operations-history.json](reopen/raw/cgra-operations-history.json), [checkpoint.json](raw/v2-confirm/checkpoint.json), [s6v2-a0-sha11-r0-v1-01/result.json](raw/v2-confirm/s6v2-a0-sha11-r0-v1-01/result.json) và `journalctl` lưu trong `steps/494/output.txt` / `steps/649/output.txt`.

| Thời điểm (UTC) | Nguồn | Sự kiện xác minh được |
|---|---|---|
| `06:51:45.498Z` | GCE Operations API | `operationType: start`, `user: phamvuphuong2008@gmail.com` (`DONE` lúc `06:51:53.622Z`). |
| `06:53:03Z` | `journalctl` (`systemd[955]`) | Bắt đầu `stage6-production-v2-confirm.service` chạy `supervisor.py ... --execute`. |
| `06:54:48Z` – `07:12:37Z` | `journalctl` (`systemd[955]`) | Hoàn thành `100 MAPPED` + `12 OOM` (cgroup killer). |
| `07:12:54.745Z` | `result.json` | Bắt đầu trial thứ 113 (`s6v2-a0-sha11-r0-v1-01`). |
| **`07:12:58.700Z`** | **GCE Operations API** | **Nhận lệnh API `operationType: stop` từ `user: phamvuphuong2008@gmail.com` (`insertTime: 2026-12-14T23:12:58.700-08:00`).** |
| `07:13:30Z` | `journalctl` (`systemd[955]`) | Hệ điều hành guest nhận tín hiệu ACPI shutdown, phát `SIGTERM` dừng `stage6-production-v2-confirm.service`. |
| `07:13:31.037Z` | `result.json` + `journalctl` | `s6v2-a0-sha11-r0-v1-01` ghi `exit_code: -15`, `status: WATCHDOG_LOST`; `delegated_scope.sh` báo `dispatch_stopped: true`. |
| `07:13:35Z` | `journalctl` (`systemd[1]`) | `systemd-poweroff.service` hoàn tất unmount filesystem và tắt máy sạch. |
| `07:13:49.613Z` / `07:13:51.418Z` | GCE API | `lastStopTimestamp` & `operationType: stop` chuyển `DONE` -> `TERMINATED`. |

## 3. Kết luận nguyên nhân gốc rễ (Root Cause)

1. **Không phải VM preemption (`STANDARD` VM, `preemptible: false`), không phải supervisor crash, và không phải guest timer tự tắt:** khi guest tự gọi `systemctl poweroff` (như lần pilot `21:30:16-08:00`), GCE API ghi nhận `operationType: compute.instances.guestTerminate` với `user: system`. Ngược lại, ở lần dừng `07:13:49Z`, GCE API ghi nhận rõ lệnh **`operationType: stop` phát từ `user: phamvuphuong2008@gmail.com` lúc `07:12:58.700Z`**.
2. **Nguyên nhân trực tiếp:** một controller / lệnh `gcloud compute instances stop cgra` phía host (với cửa sổ lease ngắn ~21 phút tính từ lúc start `06:51:45Z`) đã gửi lệnh dừng instance trong khi queue V2 dài hơn (~270 lượt, `hard_deadline` 4 giờ). Lệnh `stop` kích hoạt tắt máy ACPI sạch, gửi `SIGTERM` vào `delegated_scope.sh` giữa lúc `s6v2-a0-sha11-r0-v1-01` đang chạy, tạo ra đúng 1 trạng thái `WATCHDOG_LOST` (mà `supervisor.py` xếp vào nhóm không `CONTINUABLE`) và khiến batch không thể tự resume tiếp về sau khi kết hợp với `hard_deadline` đã qua.

## 4. Biện pháp khắc phục và quy trình an toàn trước khi chạy Continuation

1. **Khớp thời lượng Host Lease >= Guest Cutoff + 15 phút:** Không bao giờ dùng `integration_vm_lease.py` hoặc lệnh `stop` ngắn hơn cửa sổ dự kiến của batch.
2. **Kiểm tra sạch process & timer trước khi bật tải:**
   - Phía host Mac: kiểm tra `ps aux | grep integration_vm_lease` bảo đảm không còn watchdog cũ chạy ngầm.
   - Phía guest `cgra`: kiểm tra `systemctl list-timers --all` và `systemctl --user list-timers --all` để hủy mọi timer `stage6-*` còn sót trước khi đặt timer mới.
3. **Chia nhỏ batch Continuation 158 lượt:** Chia thành release giới hạn thời gian hợp lý (mỗi cửa sổ <= 45 phút có guest cutoff timer khớp host lease >= 60 phút) để hoàn thành sạch 158 lượt còn lại mà không bị `WATCHDOG_LOST`.

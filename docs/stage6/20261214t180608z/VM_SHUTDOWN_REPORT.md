# Trạng thái VM khi kết thúc Stage 6

**VM cgra đã tắt. Compute Engine trả TERMINATED.**

Instance ID 3830561019432142323, project project-91efc1a9-daf9-4db1-89e, zone us-central1-b.

Controller kiểm quyền get/start/stop rồi khởi động cgra lúc 01:27:39 ICT ngày 15/12 cho kiểm tra hạ tầng. Watchdog chạy tách khỏi phiên Codex, có cutoff 01:52:25 ICT. Compute Engine ghi yêu cầu stop bắt đầu lúc 01:56:16 ICT, hoàn tất lúc 01:57:07 ICT. Watchdog ghi TERMINATED lúc 01:57:16 ICT. Stop thực tế bắt đầu trễ khoảng 3 phút 51 giây so với cutoff nội bộ và hoàn tất trước deadline 08:00 ICT. Chưa xác định nguyên nhân độ trễ và chưa đánh giá watchdog cho production.

Sau deadline, đã đọc lại đúng instance và thấy TERMINATED. Không khởi động lại. [Trạng thái API](resume/raw/vm-final.json) · [Giờ xác minh UTC](resume/raw/vm-final-checked-utc.txt) · [Thao tác stop](resume/raw/vm-stop-operation.json) · [Log watchdog](resume/raw/integration-lease.log)

Dữ liệu và log Linux giữ trên đĩa persistent theo [ghi nhận batch](resume/RESULTS_VI.md). Evidence đã thu cục bộ nằm trong resume/raw và được ghim bằng [SHA256SUMS](SHA256SUMS).

## Các lần bật ngắn sau khi mở lại Stage 6

Lần thu hồi dữ liệu và replay 19cfad1 được dừng qua API. Lần replay dc61351 kết thúc bằng thử nghiệm timer one-shot gọi poweroff trong guest. Compute Engine trả TERMINATED lúc 11:41:46 ICT, trước mốc controller 11:43:12 ICT. Không có unit Stage 6 hoạt động khi dừng. [Lần dừng qua API](reopen/raw/vm-status.json) · [Lần dừng từ guest](reopen/raw/vm-guest-timer-status.json) · [Giờ xác minh UTC](reopen/raw/vm-guest-timer-status.checked-utc)

## Lần pilot tích hợp AGY và thử nghiệm ngắt tải kiểm soát

Controller `integration_vm_lease.py` đặt cutoff 25 phút tới `2026-12-15T05:46:37.242993+00:00` (12:46:37 ICT) trước khi bật `cgra` (ID `3830561019432142323`, IP phiên `34.171.145.200`). Sau khi chạy 6 fixture cgroup Linux và pilot 6 lượt A0/A1, VM chạy unit kiểm soát `stage6-production-pilot-cleanup.service` giữ khóa `flock` trên `~/CGRA-Research/logs/.review-run.lock`. Lệnh `guest_batch_cutoff.sh dry-run` pass lúc `05:29:09Z`, sau đó timer `stage6-agy-pilot-cutoff.timer` kích hoạt `guest_batch_cutoff.sh shutdown` sau 30 giây (`05:29:39Z`), dừng sạch unit kiểm soát, xác minh nhả khóa và gọi `systemctl poweroff`. Compute Engine xác nhận `TERMINATED` lúc `05:30:47Z` (`lastStopTimestamp`: `2026-12-14T21:30:39.194-08:00`, tức `12:30:39 ICT`, sớm hơn cutoff controller ~16 phút). [Lease record](reopen/raw/agy-pilot/agy-pilot-lease.json) · [Trạng thái API sau pilot](reopen/raw/agy-pilot/vm-post-pilot-status.json) · [Giờ xác minh UTC](reopen/raw/agy-pilot/vm-post-pilot-status.checked-utc)

## Lần chạy production Screen-R1 (60/60 lượt hoàn tất)

Batch `s6-screen-r1-20261215` (release SHA-256 `ed26e5f99b93a11efe53ca5b55777f7ca05fd02b2eccdce4bd04561e5c6f4929`) khởi chạy lúc `05:42:31Z` (cutoff `08:12:31Z`, timer guest `stage6-production-screen-r1-cutoff.timer`). Toàn bộ **60/60** lượt kết thúc trước cutoff (`41 MAPPED` với `41/41` pass validator độc lập: `9 VALID_PRE_RA_WITNESS` + `32 VALID_M_ABSTRACT_RA_WITNESS`; `3 TIMEOUT`; `16 OOM` ở mức 8192 MiB). Sau khi thu hoạch dữ liệu về `raw/screen-r1/` và tắt timer guest, lệnh `gcloud compute instances stop cgra` hoàn tất và xác nhận `TERMINATED` (`lastStopTimestamp`: `2026-12-14T22:20:33.408-08:00`, tức `06:20:33Z` / `13:20:33 ICT`, sớm hơn cutoff ~112 phút). [Trạng thái VM sau Screen-R1](reopen/raw/screen-r1-vm-status.json) · [Giờ xác minh UTC](reopen/raw/screen-r1-vm-status.checked-utc) · [Checkpoint Screen-R1](raw/screen-r1/checkpoint.json)

## Lần chạy production V2-Confirm (`s6-v2-confirm-20261215`) và phiên thu hoạch R1

- **Chạy batch V2:** Batch `s6-v2-confirm-20261215` (release SHA-256 `68f335d244e792ca2e88f51d92f87f8be24821ab6fa7ebe2b0b8f68387876d7d`, 270 lượt, `hard_deadline` `2026-12-15T10:52:59.543066+00:00`) khởi chạy lúc `06:53:03Z`. VM `cgra` dừng sạch lúc `07:13:49Z` (`lastStopTimestamp`: `2026-12-14T23:13:49.613-08:00`); `journalctl` ghi nhận `stage6-production-v2-confirm.service` dừng sạch với `dispatch_stopped: true` tại `07:13:31Z` sau khi hoàn thành **113/270** lượt (`100 MAPPED`, `12 OOM`, `1 WATCHDOG_LOST`, còn `157 NOT_RUN`).
- **Phiên thu hoạch R1:** Bật ngắn `cgra` lúc `10:46:27Z` (`2026-12-15T02:46:27.889-08:00`), đóng gói `checkpoint.json` và toàn bộ 113 thư mục kết quả về `raw/v2-confirm/`, sau đó gọi `gcloud compute instances stop cgra` và xác nhận `status == "TERMINATED"` (`lastStopTimestamp`: `2026-12-15T02:47:57.348-08:00`, tức `10:47:57Z`). [Trạng thái API sau thu hoạch V2](reopen/raw/v2-confirm-vm-status.json) · [Checkpoint V2](raw/v2-confirm/checkpoint.json) · [Kết quả V2](V2_RESULTS_VI.md)

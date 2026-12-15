# Kết quả fixture Linux quan sát qua Console SSH

Instance ID từ metadata: 3830561019432142323. Ubuntu 22.04.5 LTS, kernel 6.8.0-1077-gcp x86_64, systemd 249, 8 CPU, 15 GiB RAM, 0 swap. Có cgroup v2 với memory và pids controllers.

- Checkout đã chạy: ab5419c4a0017a0708343c997f8c59adf030122b.
- Chạy trong transient unit user với Delegate=yes và RuntimeMaxSec=60s.
- supervisor.py SHA-256: f5f8940c97f4e66336e10f5161781327b2af6bba0bc8dde0496f5b00bbbb6723
- delegated_scope.sh SHA-256: eb007a9e0cd0cd84d82458243cfab60c15208524fecf3012fc4ccbd7fe3a9c50
- test_linux_integration.py SHA-256: 67180fbe97a17504dfaad3183a3b861696efc68b22a97869996b79389d42d582
- Kết thúc success, exit 0, runtime 5,842 giây, CPU time 685 ms.

| Fixture | Trạng thái | Exit |
|---|---|---:|
| Process bình thường, không adapter result | UNKNOWN | 0 |
| Crash | PROCESS_ERROR | 77 |
| Timeout và dọn tiến trình con | TIMEOUT | −9 |
| OOM với cap riêng 64 MiB | OOM | −9 |
| Gián đoạn | INTERRUPTED | −9 |
| Dispatcher SIGKILL | INTERRUPTED, phục hồi sau cleanup | |

Cgroup của fixture thông thường đo trực tiếp memory.max=8589934592, memory.swap.max=0 và pids.max=64. CPU affinity là 0. Log gốc vẫn còn trên ổ đĩa của VM và được ghi checksum trong RESULTS_VI.md. Bảng này chép dữ liệu quan sát qua Console.

# Thu hồi batch A1 và replay runner

Đã tải toàn bộ thư mục batch và hai log từ đĩa persistent. Hash gói tải khớp VM, các hash theo lượt đều khớp. Audit đối chiếu SHA ứng viên 3cd2fd0, pin Original, nút/cạnh, biến thể và CPU affinity. Bộ mô phỏng A1 độc lập chấp nhận cả chín witness.

| Graph | V1 s / MiB | C03 s / MiB | D12 s / MiB | Kết hợp s / MiB |
|---|---:|---:|---:|---:|
| bit-count1 | 3,048 / 366,1 | 0,124 / 38,5 | 2,495 / 288,8 | 0,087 / 33,6 |
| reverse-bits1 | 14,913 / 1.615,2 | 0,494 / 80,8 | 11,495 / 1.289,3 | 0,354 / 65,0 |
| stringsearch1 | TIMEOUT 45 s | — | — | 0,865 / 125,3 |
| sha11 | TIMEOUT 45 s | — | — | TIMEOUT 45 s |

Hai block đầy đủ giữ II=3 cho cả bốn biến thể. Combo stringsearch1 xác minh A1 ở II=2. RSS là process RSS. sha11 timeout ở cả hai biến thể. Một lượt mỗi cấu hình chỉ đủ phạm vi chẩn đoán.

Runner 19cfad1 đã replay đủ sáu fixture Linux. Log khớp SHA-256 987dbaecd7a4dbc38b4f8687dce865cd9b25f4f57b96019aeb524af20df8bf87. Reviewer sau đó duyệt dc61351 ở phạm vi khắc phục resume cục bộ, sau 67 bài test và case đối kháng thiếu/sai hash, thiếu schema, thiếu role hoặc stale attempt. Cần replay cgroup đúng SHA mới và nghiệm thu adapter, release, watchdog production.

## Watchdog

Mac vào Clamshell Sleep lúc 01:40:43 ICT và DarkWake lúc 01:56:10 ICT, bao trùm cutoff 01:52:25 ICT. Compute Engine nhận stop lúc 01:56:16 ICT. Lease thu hồi bổ sung log các mốc, đồng hồ monotonic và caffeinate để ngừa idle sleep. Chế độ này chưa kiểm chứng chống đóng nắp hay mất nguồn. Lần thu hồi dừng VM chủ động và xác minh TERMINATED lúc 11:36:15 ICT.

Đối chứng độc lập kiểm các chu trình cận dưới từ cạnh native. bit-count1 có 0→3→4→0 và reverse-bits1 có 0→3→5→0, mỗi chu trình dài 3, distance tổng 1. stringsearch1 có 0→12→0, dài 2, distance tổng 1. Do cả 9 witness đạt cận tương ứng, II đạt tối ưu trong hợp đồng A1 đã xác minh. Trong hai block factorial, hiệu ứng giảm wall chủ yếu đến từ offset theo thang log₂. Tương tác wall là −0,231 và −0,104 log₂, là quan sát một lượt. Không suy rộng mức này ra các graph khác.

Log công bố đã thay thư mục cá nhân trên VM bằng biến HOME. SHA256SUMS.vm-original giữ hash gốc cho các log có thay đường dẫn. Gói tải gốc ở máy điều phối có hash được nêu ở trên.

Hash gói tải gốc: 217abab5c7741b8cdcefebabaef9f2892e612d978dcb3a697bfee6cd872c0fb2.

Bản dc61351 đã replay đúng SHA trên cgra và pass đủ sáu fixture. SHA-256 log replay: ca85fb6918130f790e5f1b629eb583204b6eece1b190eeab973173e66d50fe44. Cũng trên lần boot đó, transient systemd timer trong guest gọi poweroff sau khi kiểm instance ID, sync và xác nhận không có workload đang hoạt động. Cloud xác minh VM TERMINATED trước cutoff của controller. Đây là bằng chứng poweroff thực trên guest, không thay cho pilot toàn bộ quy trình dọn cgroup cùng workload production.

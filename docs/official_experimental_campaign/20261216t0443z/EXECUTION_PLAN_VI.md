# Kế hoạch thực thi — EXP-WP03

## Thứ tự pha

| Pha | Phạm vi | Điều kiện/đầu ra |
| --- | --- | --- |
| `env` | Thu thập hệ điều hành, kernel, CPU, Python, solver, commit và giới hạn thực tế | Ghi `VM_ENVIRONMENT_MANIFEST.json`; không chạy solver |
| `regression` | 7 workload chuẩn × 6 biến thể × 1 lần | Triage lỗi và xác thực witness trước main |
| `main` | 7 workload × 6 biến thể × 3 lần = 126 trial; thứ tự ngẫu nhiên seed 20261216 | Ma trận kết quả chính; cap 30 giây/trial |
| `ablation` | 4 workload local (`sha11`, `long_pres_16`, `high_fanout`, `scale_24`) × 6 biến thể × 1 lần | So sánh đóng góp biến thể trên fixture local |
| `scalability` | 3 workload dev 24-node × 6 biến thể × 1 lần | Đọc riêng theo kích thước/kiến trúc |
| `holdout` | 23 case đã đóng băng; chạy sau khóa cấu hình | Một lượt duy nhất, không dùng để chọn biến thể |
| `original` | Workload `sha11` × 6 biến thể × 1 lần | So sánh benchmark gốc |

`all` lần lượt chạy các pha trên; `main` vẫn xáo trộn độc lập và giữ nguyên seed. Mỗi solver trial là một process mới. Lease hết thì không bắt đầu trial mới; tiến trình hiện tại được chờ tới cap 30 giây rồi dữ liệu được flush.

## Ghi nhận và quyết định

Lưu một JSON record cho từng trial cùng lệnh thực thi, thời điểm, status, thời gian, checksum đầu vào, cấu hình solver, stdout/stderr, trạng thái taskset/cgroup và validator witness nếu có. CSV kết quả có thể được tái tạo từ raw JSONL. Ghi lỗi/timeout/UNKNOWN vào failure ledger và mọi witness vào witness ledger, kể cả witness bị từ chối.

Chỉ nhận so sánh main khi đủ 126 record hoặc khi campaign được đánh dấu dừng do lease với số trial còn thiếu được công khai. Kết quả fixed-II, minimum-II, known-witness, UNSAT replay và scalability được phân tích riêng. Không thay đổi đầu vào, biến thể, cap, affinity, memory cap, số worker hoặc seed sau khi bắt đầu main.

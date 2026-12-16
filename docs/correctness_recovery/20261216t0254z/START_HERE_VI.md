# Bắt đầu tại đây — REC-WP23-27

**Checkout thí nghiệm:** `rec/wp23-27` tại `0c3c1ae0b7a2cadbc5d76f201948a4e859ac197f`.  
**Phạm vi:** ablation giới hạn, profiling quy mô, củng cố bằng chứng khoa học và đóng gói tài liệu.  
**Trạng thái VM:** `TERMINATED` theo checkpoint được yêu cầu, chỉ ghi nhận trạng thái read-only lúc `2026-12-16T02:54:54Z`; không khởi chạy VM.

## Đọc theo thứ tự

1. [Kế hoạch thực thi](RECOVERY_EXECUTION_PLAN_VI.md) — mục tiêu, giới hạn và quy trình tái lập.
2. [Báo cáo phục hồi tính đúng đắn](CORRECTNESS_RECOVERY_REPORT_VI.md) — phân biệt kiểm chứng lịch sử với phép đo mới.
3. [Kế hoạch ablation](ALGORITHM_ABLATION_PLAN_VI.md) — bảng đủ 42 cặp bộ giải/benchmark và diễn giải thận trọng.
4. [Nghiên cứu nút thắt](SCALABILITY_BOTTLENECK_STUDY_VI.md) — profile recurrence 16 nút.
5. [Ma trận tuyên bố–bằng chứng](SCIENTIFIC_CLAIM_EVIDENCE_MATRIX.csv), [đăng ký nghiên cứu](RESEARCH_REGISTRY.csv), [dàn ý bài báo](RESEARCH_PAPER_OUTLINE_VI.md), [báo cáo cuối](FINAL_RESEARCH_REPORT_VI.md), [checkpoint](FINAL_CHECKPOINT.md).

## Số liệu gốc

- `CONTROLLED_ABLATION_RESULTS.csv` và `CONTROLLED_ABLATION_RAW.jsonl`: 42 lượt có hard timeout 12 giây/lượt.
- `SPARSE16_PROFILE.json`: phase counters, wall time và peak cấp phát Python cho recurrence 16 nút.
- `ABLATION_INPUTS.json`: fixture, split, fingerprint/hash và kiến trúc.
- Ba script `RUN_CONTROLLED_ABLATION.py`, `RUN_ABLATION_WORKER.py`, `RUN_SPARSE16_PROFILE.py` lưu giao thức gọi. Chạy từ thư mục gốc repo bằng Python tại `/Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python`.

## Cách đọc kết quả

`PROVEN_FEASIBLE` và `minimum_ii` là trạng thái trả về của solver trong lượt đó. `TIMEOUT`, `UNKNOWN` và `WALL_TIMEOUT` được giữ riêng; không coi là UNSAT. Bộ dữ liệu nhỏ, một lượt mỗi cấu hình, và giới hạn temporal khác nhau nên chỉ hỗ trợ mô tả quan sát; chưa xác lập người thắng phổ quát hay tính tối ưu của adaptive. O6 vẫn là finalist tham chiếu.

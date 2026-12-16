# Kế hoạch thực thi phục hồi — REC-WP23-27

## Mốc và ranh giới

- Mã nguồn cố định: `0c3c1ae0b7a2cadbc5d76f201948a4e859ac197f`, nhánh `rec/wp23-27`.
- Chỉ ghi tài liệu và chứng cứ trong `docs/correctness_recovery/20261216t0254z/`.
- Không sửa `docs/overnight_optimization/20261215t165621z/` hoặc `docs/post_overnight_continuation/20261216t0209z/`.
- Mọi lệnh Python dùng `/Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python`. Không khởi chạy VM.

## Quy trình đã dùng

1. Đọc các giao diện solver tại `src/cgra_min_ii_verified.py`, `src/cgra_compact_o456.py`, `src/cgra_o6_progressive.py`, `src/cgra_progressive_cegar_o9.py`, `src/cgra_exact_search_marathon.py`, `src/cgra_portfolio_marathon.py`.
2. Chạy sáu cấu hình O0, O6, O6-Prog, O9, exact-temporal+O6 và adaptive trên 7 input: `sha11`, `long_pres_16`, `high_fanout`, `scale_24`, và ba input dev của challenge suite. Mỗi worker bị dừng sau 12 giây; temporal prepass bị giới hạn 4 assignment/2 giây; RA timeout 5 giây.
3. Chạy profile có instrumentation cho recurrence 16 nút ở II=16, tách thời gian tạo miền, placement, sinh C3, thêm clause, solve master/spatial, và RA.
4. Giữ nguyên status solver/timeout trong CSV/JSONL; không quy `UNKNOWN` thành UNSAT.
5. Ghi tài liệu, tạo checksum toàn thư mục, kiểm tra checksum, tạo clone/bundle từ nhánh đã khóa và xác minh bundle.

## Ghép cặp và khả năng so sánh

Mỗi thuật toán dùng cùng DFG/kiến trúc/register count trong một case. SHA11 đọc từ `/private/tmp/stage6-sat-mapit-original/benchmarks/SHA2`; ba case challenge lấy từ suite V3, chỉ chọn `split=dev`. `long_pres_16`, `high_fanout`, `scale_24` và recurrence-16 là fixture local matched; không phải kết quả holdout. Một lượt/cấu hình và timeout hữu hạn khiến độ trễ là quan sát bị kiểm duyệt; không dùng các giá trị này để tuyên bố tối ưu hoặc speedup tổng quát.

## Tiêu chí kết thúc

Đủ deliverables trong yêu cầu; mọi con số mới truy về file JSON/CSV được giữ nguyên; checksum hợp lệ; bundle chứa commit tài liệu trên nhánh `rec/wp23-27`; VM không được khởi động. Chi tiết commit/bundle nằm trong `FINAL_CHECKPOINT.md`.

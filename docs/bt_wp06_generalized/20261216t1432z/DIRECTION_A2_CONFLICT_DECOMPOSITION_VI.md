# Direction A2 — Phân rã xung đột raw và budgeted core

## Phạm vi

A2 giữ temporal master và spatial O6 của Direction A1, nhưng tách chính sách cắt UNSAT thành `raw`, `budgeted` và `mus`. Mặc định là `raw`: dùng trực tiếp assumption core do solver trả về. `budgeted` thử bỏ tối đa `core_minimization_cap` literal trên mỗi core (mặc định 8); `mus` giữ phép rút gọn toàn phần để làm đối chứng. Tất cả các cắt đều là phủ định của các selector thời gian trong core, nên chỉ loại các tổ hợp đã chứng minh không thể mở rộng thành placement O6.

Khi hết ngân sách vòng phân rã hoặc ngân sách thời gian phân rã, A2 gọi O6 tích hợp tại đúng II đang xét. Lệnh O6 chạy trong tiến trình con với timeout bằng thời gian wall còn lại. Nếu O6 chứng minh II đó bất khả thi, A2 tiếp tục O6 chính xác từ II kế tiếp; nếu O6 tìm được witness, witness được trả về ngay. Hết wall budget khi fallback chưa kết thúc thì trạng thái vẫn là `UNKNOWN` tại II đó.

## Ràng buộc fanout được chứng nhận

Với nguồn chiếm một PE-slot, nhiều nhất `II - 1` sink có thể cùng PE nguồn. Sink ở PE khác chiếm các slot có thể định tuyến; dùng bậc ra lớn nhất `D` của topology cho cận trên `D × II`. Do đó, với `F` sink phân biệt của một nguồn, điều kiện cần là:

`F ≤ (II - 1) + D × II = II × (D + 1) - 1`.

Nếu điều kiện này sai, temporal master nhận mệnh đề rỗng và chứng minh II đó UNSAT trước khi liệt kê assignment. Đây là cận cần, không đủ; không dùng nó để chấp nhận placement.

## Kiểm tra đối chiếu

`tests/minimum_ii/test_bt6_direction_a2.py` so sánh 43 đồ thị (3 ca cố định và 40 ca sinh seed cố định), cho cả A0/A1 và raw/budgeted: tổng 172 phép so sánh với bounded oracle, không có sai khác. Các witness A1 được kiểm tra độc lập bằng `strict_ra_validator` và `stage6_validator`. Kiểm tra bổ sung bao gồm phân biệt raw và budgeted core, fallback cùng II khi hết budget, và cận fanout.

Lệnh kiểm tra:

```sh
/Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python -m pytest -q tests/minimum_ii/test_bt6_direction_a2.py
```

Kết quả: **91 passed**.

## Đo hiệu năng

Đo trên macOS arm64, Python 3.15.2, A1 với `R=4`, giới hạn 8 giây cho mỗi tiến trình. Bốn workload là kernel tác giả `bit_count1`, `stringsearch1`, `sha11`, `gsm1`; hai workload còn lại là `star12` và DAG không phải sao `nonstar12`, đều trên topology torus 4×4. Mỗi biến thể được chạy riêng. Chi tiết đầy đủ, phase timings, kích thước raw core/no-good và trạng thái lưu ở [results_a2.json](results_a2.json).

| Ca | O6 (s) | A1 MUS (s) | A2 raw (s) | A2 budgeted (s) | II |
|---|---:|---:|---:|---:|---:|
| bit_count1 | 0.063 | 0.060 | 0.057 | 0.056 | 3 |
| stringsearch1 | 0.071 | 0.077 | 0.078 | 0.079 | 2 |
| sha11 | 0.305 | 0.325 | 0.327 | 0.373 | 8 |
| gsm1 | 0.103 | 0.476 | 0.352 | 0.487 | 4 |
| star12 | 0.055 | 7.472 | 0.474 | 1.659 | 3 |
| nonstar12 | 0.074 | 0.065 | 0.066 | 0.066 | 7 |

Trên `gsm1`, core phase giảm từ 0.336 giây ở budgeted xuống 0.00025 giây ở raw; trên `star12`, giảm từ 1.352 giây xuống 0.00028 giây. Budgeted tạo no-good nhỏ hơn ở hai ca này, nhưng tổng thời gian tăng. Trên các workload còn lại chỉ có một assignment temporal được kiểm tra nên không phát sinh core để rút gọn. O6 vẫn nhanh nhất trên năm trong sáu workload; A2 cải thiện rõ so với A1 MUS ở `gsm1` và `star12`. Đây là lượt đo đơn lẻ, dùng để xác nhận nút thắt và hành vi, chưa đủ để kết luận độ ổn định giữa các máy.

## Tính đúng

Master chỉ loại tổ hợp selector khi spatial O6 chứng minh UNSAT dưới các assumption đó. Raw core là tập con các assumption UNSAT; phép xóa assumption trong budgeted/MUS chỉ giữ một literal khi công thức vẫn UNSAT. Fanout chỉ loại các II vi phạm cận cần. Cuối cùng, fallback O6 giải cùng II một cách đầy đủ trước khi A2 kết luận trạng thái chưa giải được; vì vậy tìm kiếm giữ tính sound và minimum-II trong giới hạn đã cho.

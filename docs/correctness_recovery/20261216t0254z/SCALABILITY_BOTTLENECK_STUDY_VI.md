# Nghiên cứu nút thắt quy mô — REC-WP24

## Ca profile

DFG recurrence thưa 16 nút, 16 cạnh: chuỗi `0→1→…→15` và cạnh hồi quy `(15,0,1)`. Kiến trúc torus 2×2, register count 4, II cố định 16. Lượt exact temporal+O6 trả `PROVEN_FEASIBLE`, II=16. Instrumentation chạy trên commit `0c3c1ae0b7a2cadbc5d76f201948a4e859ac197f`; nguồn thô `SPARSE16_PROFILE.json` có SHA-256 `0cd64ce37c7b273c81f9668a7501f729130da029e0c93098cb75072e6fff164c`.

## Phase breakdown

| Thành phần | Thời gian | Bộ đếm / ghi chú |
|---|---:|---|
| Temporal domain construction | 0.000248 s | `tight_offset_time_domains` |
| Placement generation | 0.000148 s | 1 lần `build_sparse_placements` |
| C3 clause generation | 0.002371 s | 192 C3 clauses được sinh; thời gian đo giữa các lần `next()` |
| Clause insertion vào solver | 0.000299 s | 336 lần `add_clause`, cả master/spatial |
| SAT solve — temporal master | 0.000016 s | Một lời gọi được ghi nhận |
| SAT solve — spatial subproblem | 0.000025 s | Lời gọi solve spatial được cộng dồn |
| Register allocation | 0.000141 s | Một lần gọi RA |
| Tổng wall time | 0.010863 s | Có Python overhead và phần chuẩn bị/giải mã khác; phase không cộng thành tổng |
| Peak Python allocation | 0.089981 MiB | `tracemalloc`, không phải RSS/peak resident memory |

Số được làm tròn từ `SPARSE16_PROFILE.json`. Tổng số clause insertion không bằng số C3 clause vì còn master/C1/C2 và temporal no-good clauses. C3 iteration timer đo thời gian thực thi generator tới mỗi `yield`, còn solver insertion được đo riêng. Profile này không phân tách hết Python orchestration và không cho phép suy ra bottleneck ở graph lớn.

## Diễn giải

Trong fixture này, sinh C3 clauses chiếm nhiều hơn riêng lẻ các phase được instrument, nhưng tổng wall time vẫn rất nhỏ. Kết quả gợi ý đo clause generation/insertion kỹ hơn ở input lớn hơn; chưa đủ chứng minh nó là bottleneck chi phối nói chung. RA, placement, miền thời gian và SAT solve đều dưới 0.0003 giây trong ca nhỏ này. Đây là đo cục bộ một lượt, không phải dự báo scalability.

Để so sánh ablation theo input lớn/khó, xem `CONTROLLED_ABLATION_RESULTS.csv`: `high_fanout-24` có nhiều timeout; `long_preservation-24` cho thấy O6 eager và O6-Prog hoàn tất II=8, trong khi temporal prepass hết budget. O6 tiếp tục là finalist tham chiếu. Chưa có kết luận adaptive tối ưu.

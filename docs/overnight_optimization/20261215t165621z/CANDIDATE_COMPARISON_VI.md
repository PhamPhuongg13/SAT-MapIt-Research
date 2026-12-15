# So sánh ứng viên O0–O13

| ID | Verdict | Căn cứ và vai trò |
|---|---|---|
| O0 | FROZEN_REFERENCE | V3 Eager, mốc đối chiếu với tham chiếu V2 All. [C01](dossiers/C01_AUXID_PROFILE.md) |
| O1 | NEGATIVE_RESULT | Bitset và witness watch bảo toàn domain, song tiền xử lý tăng trên cả ba tải. [O1/O2](dossiers/O1_O2.md) |
| O2 | NEGATIVE_RESULT | Chỉ mục hỗ trợ dùng chung bảo toàn C3; tăng chi phí và cấp phát tiền xử lý. [O1/O2](dossiers/O1_O2.md) |
| O3 | NEGATIVE_RESULT | Một số giảm literal hoặc thời gian đơn lẻ; mọi biến thể tăng clause, aux và đỉnh Python. [O3](dossiers/O3.md) |
| O4 | DOMINATED | Kênh PE/giờ bảo toàn tập nghiệm; giữ preservation theo cặp và kém O6 trên tập đo. [O4–O6](dossiers/O4_O5_O6.md) |
| O5 | DOMINATED | Ngưỡng thời gian chính xác; chi phí preservation theo cặp vẫn còn. [O4–O6](dossiers/O4_O5_O6.md) |
| O6 | VERIFIED_IMPROVEMENT | Giảm CNF và thời gian trên các tải đo, có đối chiếu Linux. Các lượt Linux A1 có cờ xác thực cần kiểm tra lại. [Linux](raw/overnight_cgra_confirm.json) |
| O7 | PROMISING | Bộ đếm dùng chung giảm CNF; runtime so với O6 thay đổi theo tải. [O7/O11](dossiers/O7_O11.md) |
| O8 | OPTIONAL_MODE | Lọc chính xác theo matching, giảm CNF ở ca Hall tight, không loại placement ở ba tải chính. [O8](dossiers/O8.md) |
| O9 | OPTIONAL_MODE | Refinement có chứng minh; nhanh ở một số tải nhỏ, chậm hơn O6 trên scale_24. [O9](dossiers/O9.md) |
| O10 | PROMISING | Lõi cấp phát có chứng chỉ làm ngắn cut trên bốn ca áp lực thanh ghi; lợi ích thời gian tùy ca. [O10](dossiers/O10.md) |
| O11 | PROMISING | Ít aux, clause và literal hơn O6 trên ba tải; có đánh đổi với wall time. [O7/O11](dossiers/O7_O11.md) |
| O12 | DEFERRED_BY_BUDGET | Native encoding/solver. Tệp tên `o12_prop_bench.json` đo O1/O2. |
| O13 | DEFERRED_BY_BUDGET | Temporal-assisted Joint SAT. |

## Pareto theo cohort và mục tiêu

Trong cohort O7/O11 có tracing, lấy hai mục tiêu là wall time và số clause ban đầu, chỉ so hàng có cùng tải và cùng II tối thiểu. sha11 và scale_24 có O6 (nhanh hơn) và O11 (ít clause hơn) trên biên quan sát. O11 lấn át O7 về cả hai mục tiêu ở scale_24. Trên sha11, O7 nhanh hơn O11 0,024 s và nằm giữa O6 với O11 về clause, nên cả ba cùng nằm trên biên. Trên long_pres_16, O11 dẫn cả hai mục tiêu trong lượt đó. [Bảng O7/O11](tables/o7_o11_bench.json)

Với thời gian Linux, O6 dẫn sha11 và scale_24 trong cả các biến thể được đo của từng ca, O9 threshold dẫn long_pres_16. Các hàng Linux có RSS lũy kế và trường CNF trống, nên biên theo RAM hoặc theo CNF cần phép đo riêng. O8 và O10 phục vụ điều kiện Hall tight và áp lực thanh ghi; phép đo của chúng trả lời các câu hỏi khác với cohort O7/O11. [Bảng Linux](raw/overnight_cgra_confirm.json) · [Hall](tables/o8_hall_bench.json) · [RA](tables/o10_ra_bench.json)

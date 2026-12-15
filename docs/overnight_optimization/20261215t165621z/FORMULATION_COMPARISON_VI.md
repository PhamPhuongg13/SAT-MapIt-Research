# So sánh mã hóa O0, O6 và các nhánh Wave E1

## Phạm vi và cách đọc

Bảng Linux trong `raw/extended_cgra_confirm.json` chạy A1/R4 trên sha11, long_pres_16, high_fanout và scale_24. Cả **20/20** hàng đều `PROVEN_FEASIBLE`, `validator_ok=true`, và mỗi biến thể cho cùng II tối thiểu trong từng ca. Thời gian dưới đây là wall time của lượt xác nhận Linux. Bảng O14 và O15/O16 trong `tables/` là phép đo cục bộ macOS riêng; không gộp hai môi trường thành một thứ hạng duy nhất.

## Xác nhận Linux: O0/O6/O9/O14-D/O15

| Ca (II) | O0 | O6 | O9 | O14-D | O15 |
|---|---:|---:|---:|---:|---:|
| sha11 (8) | 0,776 | 0,365 | 0,654 | 0,780 | 0,910 |
| long_pres_16 (6) | 0,086 | 0,036 | 0,026 | 0,069 | 0,113 |
| high_fanout (3) | 0,0054 | 0,0053 | 0,0065 | 0,0060 | 0,0072 |
| scale_24 (9) | 16,393 | 1,713 | 9,166 | 7,043 | 6,534 |

O6 giảm thời gian trên ba trong bốn ca so với O0; O9 nhanh nhất trên long_pres_16. Trên scale_24, O14-D và O15 đều cải thiện so với O0, nhưng O6 nhanh hơn cả hai. Các lượt Linux tại đây không có O14-A/B/C hay O16.

## Phép đo mã hóa cục bộ O14

`tables/o14_phase_bench.json` dùng A1/R4, Glucose3, cap 60 giây trên macOS. Trên scale_24, O14-A/B/C đều `WALL_TIMEOUT` ở 60 giây. O14-D đạt II=9 trong 29,409 giây; O0 đạt II=9 trong 39,352 giây; O6 đạt II=9 trong 6,026 giây. Vì vậy O14-D thắng O0 ở phép đo này, nhưng vẫn chậm hơn O6 khoảng 4,9 lần. Trên long_pres_16, tổng thời gian O0/O6/O14-D lần lượt là 0,483/0,185/0,608 giây; trên sha11, O0/O6/O14-D là 5,472/1,729/5,231 giây. A/B/C cũng timeout trên sha11, còn trên long_pres_16 hoàn tất nhưng tạo CNF lớn: lần lượt 3.761.120, 1.395.479 và 488.817 clause, so với 21.308 của O6.

## Phép đo O15/O16

`tables/o15_o16_bench.json` là một lần chạy macOS riêng. Trên scale_24, O0=12,577 s, O6=1,188 s, O15=4,190 s, O15+O16=5,945 s; O16 riêng timeout ở 60 s. Cùng II tối thiểu 9. Kết quả Linux khác về tuyệt đối nhưng cùng hướng trên ca này: O6 1,713 s, O15 6,534 s, O0 16,393 s. Không suy ra rằng kết hợp O15+O16 cải thiện O15: trong bộ đo macOS, kết hợp chậm hơn O15. O16 riêng là kết quả âm ở scale_24.

## O17

`tables/o17_o24_o27_bench.json` đo kích thước mã hóa sparse, không đo thời gian tìm kiếm end-to-end. Với chân trời H=512 và |D|=16, O6-compressed cần 254 clause thứ tự và 15 biến phụ; unary cần 8.686 clause và 511 biến; binary cần 319 clause và 19 biến. Kết quả này hỗ trợ tiếp tục dùng cấu trúc ngưỡng nén theo miền trong trường hợp sparse; nó chưa chứng minh một solver end-to-end mới vượt O6.

Nguồn: [xác nhận Linux](raw/extended_cgra_confirm.json), [benchmark O14](tables/o14_phase_bench.json), [benchmark O15/O16](tables/o15_o16_bench.json), [benchmark O17/O24/O27](tables/o17_o24_o27_bench.json).

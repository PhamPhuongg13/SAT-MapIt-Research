# Phân tích độ phức tạp: O0, O6 và các biến thể

## Phạm vi và cách đọc

Phân tích này tách kích thước công thức CNF khỏi thời gian giải SAT. Các ký hiệu dưới đây mô tả cấu trúc đã triển khai, không phải cận đo được cho mọi đầu vào: `n` là số nút DFG, `m` là số cạnh phụ thuộc, `P` là số PE, `II` là initiation interval, và `D(u)` là miền vị trí ứng viên của nút `u`. SAT vẫn có thể có thời gian giải theo hàm mũ trong kích thước công thức; số liệu một lần chạy trong hồ sơ chỉ là kết quả cho đúng workload, solver và cấu hình được ghi.

## O0 và O6

O0 là tham chiếu V3 eager. O6 dùng các kênh PE gọn và ngưỡng thời gian có thứ tự để mã hóa topology, timing và bảo toàn giá trị nguồn. Với mỗi cạnh, cách viết cặp placement/time đầy đủ của O0 có thể lặp lại ràng buộc cho nhiều cặp ứng viên. O6 gom phần bảo toàn theo các ngưỡng thời gian của đích và chỉ giữ các kênh liên quan. Do đó kích thước bảo toàn trong O6 phụ thuộc vào số ngưỡng hữu ích trên mỗi cạnh và miền ứng viên của hai đầu mút, thay vì khai triển mọi tổ hợp thời gian như cách eager. Đây là giải thích cấu trúc, không khẳng định một cận tiệm cận chặt hơn cho mọi đồ thị.

Trong benchmark WP02–03 trên A1/R4, lưới xuyến 4×4 và Glucose3, O6 giảm số mệnh đề/literal so với O0 ở cả ba workload:

| Workload | O0 mệnh đề / literal | O6 mệnh đề / literal | Tổng giây O0 → O6 |
|---|---:|---:|---:|
| sha11 | 719,247 / 2,346,896 | 120,165 / 347,342 | 0.605 → 0.285 |
| long_pres_16 | 72,988 / 238,559 | 21,308 / 56,721 | 0.084 → 0.046 |
| scale_24 | 4,782,986 / 15,775,917 | 641,232 / 1,959,300 | 12.804 → 1.280 |

Các giá trị này là bằng chứng thực nghiệm cho cohort đó. Trên tập finalist Linux độc lập, `sha11` A0 cho O0 1.746410 giây và 73.535 MiB RSS đỉnh; O6 0.643180 giây và 49.289 MiB. Bằng chứng này cùng II=8 và validator hợp lệ cho thấy O6 trội hơn O0 trên workload đã chạy, không chứng minh O6 luôn nhanh hơn trên mọi đầu vào.

## O6-B và O6-C

O6-B gom các nguồn có cùng slot bảo toàn PE/chu kỳ vào predicate dùng chung; predicate được ràng buộc hai chiều với OR các literal nguồn. O6-C dùng predicate occupancy dùng chung, thêm implication từ writer và một sequential AMO độc lập cho C2. AMO prefix không bị xem nhầm là occupancy chính xác. Cả hai giữ projection của placement chính.

Các kiểm tra Tier-0 so sánh projection O0/O6/O6-B/O6-C/O6-BC ở II 1–4 trên các trường hợp biên đã nêu trong dossier. Nhưng benchmark cho thấy overhead ở cohort này: trên `scale_24`, O6 chạy 1.280 giây, O6-B 2.804, O6-C 3.916; trên `sha11`, lần lượt 0.285, 0.982, 1.755 giây. B/C thêm liên kết và cấu trúc phụ trợ, nhưng không giảm thời gian giải so với O6 trong ba workload báo cáo. Đây là lý do thực nghiệm để không chọn chúng làm mặc định.

## O6-E/F/G/H

E chọn các mệnh đề modulo-phase cho nguồn có ít nhất bốn offset iteration phân biệt; F dùng shared no-write prefix khi span tương thích đạt `max(3, II//2)`; G gom `Required` cho nguồn có ít nhất ba cạnh đi ra; H so sánh ước lượng cấu trúc theo từng cạnh để chọn giữa các dạng bảo toàn chính xác. E/F/G/H giữ công thức đúng theo projection tests; riêng lợi ích tốc độ của H được dossier ghi rõ là phỏng đoán, vì bộ ước lượng chi phí chỉ là proxy cấu trúc.

Trong race đơn lần chạy, mọi biến thể hoàn tất trên `sha11`, `long_pres_16`, `high_fanout` trừ O6-G timeout ở `scale_24`. Trên `scale_24`, O6 là 1.191 giây; O6-E/F/G/H lần lượt 5.072, 4.245, timeout 15 giây, và 4.073 giây. O6-H nhanh nhất trong nhóm E–H tại hàng đó, nhưng vẫn chậm hơn O6. Trên `long_pres_16`, O6 là 0.022843 giây, còn E/F/G/H là 0.061658/0.062798/0.058786/0.061623. Các phép chọn dạng mệnh đề và cấu trúc phụ trợ tạo chi phí đủ để triệt tiêu lợi ích dự kiến trong cohort đã đo.

## O6-Prog

O6-Prog bắt đầu bằng nền O4 hoặc O5 gọn, trì hoãn các mệnh đề bảo toàn O6, rồi nâng cấp theo cạnh/producer/producer-PE sau vi phạm; chính sách `conflict_budget` có cơ chế escalation. Chi phí ban đầu vì vậy có thể thấp khi chỉ một phần cạnh cần refinement, nhưng tổng chi phí phụ thuộc vào số vòng vi phạm, kích thước promotion và ngưỡng dừng. Timeout hoặc cạn ngân sách trả về TIMEOUT/UNKNOWN, không được đổi thành UNSAT.

Trong benchmark WP12, `sha11` O6-Prog nhanh nhất là 0.142 giây, O6 là 0.249 giây; `long_pres_16` O6-Prog 0.017 giây, O6 0.024; `scale_24` O6-Prog O4/conflict-budget 1.157 giây so với O6 1.216. Trong WP15–16, portfolio budgeted khớp exact decomposition trên hai workload nhỏ, nhưng ở `scale_24` hoàn tất 1.583 giây và O6-Prog g3 là 1.173 giây. Không thể suy ra một thứ hạng phổ quát giữa các cấu hình từ các cohort khác nhau.

## O19 → O6-Prog portfolio và O9

Portfolio WP15–16 cho exact temporal decomposition tối đa bốn assignment mỗi II, sau đó khởi động lại từ `min_ii` ban đầu bằng O6-Prog đầy đủ nếu nhánh exact chưa kết luận. Khởi động lại từ cận dưới giữ tính tối ưu II; hết ngân sách temporal trả UNKNOWN. Dossier ghi portfolio 0.023 giây trên sha11, 0.006 trên `long_pres_16`, 0.044 trên `high_fanout` và 1.583 trên `scale_24`. Exact temporal không bị giới hạn có thể rất nhanh trên sha11/long_pres_16, nhưng 20.976 giây trên high_fanout và timeout 60 giây ở scale_24. Đây là lý do chuyển sang portfolio có fallback theo workload.

O9 là progressive hybrid CEGAR và là chế độ tùy chọn. Nó không nhất quán vượt O6: trong race `scale_24`, O9 threshold cần 7.735 giây so với O6 1.191; ở `long_pres_16`, O9 0.017308 so với O6 0.022843. Số liệu finalist Linux `sha11` A0 cho O9 1.215775 giây, O6 0.643180. Các kết quả này minh họa trade-off phụ thuộc đồ thị.

## Kết luận

O6 là lựa chọn mặc định có bằng chứng mạnh nhất trong các cohort nhỏ và vừa được ghi: công thức nhỏ hơn O0 ở ba workload WP02–03 và thời gian thấp hơn O0 trên các hàng đối chiếu; B/C/E/F/G/H thêm cấu trúc nhưng không thắng O6 trong các hàng tương ứng. O6-Prog hoặc portfolio có ích khi refinement hoặc decomposition hợp với workload. Các tập dữ liệu không đủ để đưa ra cận tiệm cận chính xác hoặc tuyên bố ưu thế phổ quát.

## Hồ sơ nguồn

Số liệu và định nghĩa: `dossiers/WP02_03_O6PLUS.md`, `dossiers/WP04_22_SELECTIVE_RACING.md`, `dossiers/WP12_O6PROG.md`, `dossiers/WP15_16_PORTFOLIO.md`, `tables/CONFIGURATION_RACING.csv`, `tables/FINALIST_MATCHED_RESULTS.csv`, `raw/cgra_isolated_confirm.json`.

# NIGHT-WP14 — Direction E discovery report

## Kết luận

Direction E thêm một bộ định tuyến bảo thủ: bỏ B3-P ở mọi trường hợp; chọn O6 trực tiếp khi `|E| >= |V|`, còn đồ thị thưa dùng B2 rồi O6. B2 và O6 đều là các bước cần thiết/giải chính xác; không dùng kết quả B3-P thất bại để kết luận UNSAT.

Trên `long_preservation-24`, nhánh O6 trực tiếp trả II=8, được Stage6 validator độc lập xác nhận, trong 3.82 s trên máy phát triển. Pilot Linux ghi O6 3.57 s và `night_unified` timeout sau 15 s. Vì các số mới chạy trên macOS và pilot chạy Linux, không coi đây là phép đo matched cùng máy; bằng chứng hiện có xác nhận hướng handoff, chưa xác nhận mức tăng tốc ngang hàng.

H1 chưa giải quyết: B2 loại được II 1–4 của `near_star-24` (16 literal bị loại mỗi II, miền rỗng) và tốn 0.003, 0.019, 0.050, 0.097 s tương ứng. II 5–12 không loại literal. O6 còn lại vẫn timeout ở giới hạn 8 s trên máy phát triển. Pilot Linux cũng timeout cả bốn biến thể sau 15 s. Không có lời giải mới hay tuyên bố minimum II cho near-star.

## Chẩn đoán theo pha

- **near-star:** đúng cấu trúc đầu vào là một hub phát tới 17 lá, một thành phần chuỗi sáu nút, cùng một nút cô lập. B2 chứng minh các II đầu 1–4 bất khả thi nhanh; ở II 5 trở lên, phép hỗ trợ first-overwrite không lọc miền. Điểm nghẽn đo được là O6 exact encoding/search sau lọc, không phải B2 hay B3-P đã được chứng minh là nguyên nhân duy nhất. Chưa có thống kê SAT nội bộ đủ để tách kích thước CNF và xung đột tìm kiếm.
- **long-preservation:** pilot cho thấy O6 3.573 s, O6+B3-P 7.401 s và `night_unified` timeout 15 s. Direction E bỏ tìm kiếm kiến tạo trước O6. Chạy local đạt II=8 trong 3.817 s; independent validator trả `VALID_M_ABSTRACT_RA_WITNESS`.
- **scale-24:** Direction E trực tiếp đạt II=9 local trong 5.112 s; independent validator chấp nhận. Linux pilot O6 là 3.784 s, còn O6+B3-P là 7.032 s.

## Tính đúng đắn

B2 chỉ xóa placement không có hỗ trợ cần thiết theo kiểm tra matching first-overwrite; nếu không tìm thấy miền rỗng thì lời giải vẫn do O6 quyết định. Nhánh trực tiếp gọi O6. Vì vậy Direction E không thêm quy tắc loại bỏ dựa trên UNKNOWN, timeout hay hết ngân sách. Test mới so minimum II với `cgra_bounded_oracle.py` cho hub, multi-hub, self-edge và bốn mẫu HIGH; cả bảy đều khớp. Một test pass, bảy trường hợp oracle.

## Đo matched từ pilot Linux

| Case | O6 (s) | O6+B3-P (s) | night_unified (s) | Direction E local (s) | II |
|---|---:|---:|---:|---:|---:|
| near_star-24 | timeout 15 | timeout 15 | timeout 15 | timeout 8 | unresolved |
| high_fanout-24 | timeout 15 | 0.268 | 0.268 | chưa chạy | 6 baseline |
| long_preservation-24 | 3.573 | 7.401 | timeout 15 | 3.817 | 8 |
| scale_24 | 3.784 | 7.032 | 7.047 | 5.112 | 9 |
| sha11 | 0.937 | 1.447 | 1.460 | chưa chạy | 8 baseline |
| long_pres_16 | 0.153 | 0.657 | 0.657 | chưa chạy | 6 baseline |

Baseline là các lượt pilot `rep=1`; local Direction E dùng cùng solver/validator runner, nhưng máy khác. Không chạy đủ ma trận bốn biến thể × sáu case và sáu author kernels. Không chạy VM `cgra` hoặc frozen V3 holdout.

## Thay đổi và kiểm tra

- `src/cgra_direction_e.py`: bộ định tuyến `|E| >= |V|` → O6; nếu không → B2 rồi O6.
- `src/cgra_a1_official_runner.py`: đăng ký biến thể `direction_e`.
- `tests/minimum_ii/test_night_wp14_discovery.py`: differential oracle.
- Thêm fixture `inputs/near_star-24.json` từ nguồn được yêu cầu.
- `python3 -m pytest tests/minimum_ii/test_night_wp14_discovery.py -q`: **1 passed**.
- Local Stage6 validation: long-preservation II=8 và scale II=9, cả hai hợp lệ.

## Việc còn lại

Direction E hiện không giải được bottleneck near-star; cần symmetry breaking có chứng minh cho các lá song sinh hoặc xử lý phân rã thành phần để tránh O6 search bùng nổ. Trước khi dùng như mặc định chung, cần chạy ma trận đầy đủ và author kernels trên cùng VM Linux với timeout/seed giống baseline.

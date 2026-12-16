# Báo cáo nghiên cứu B3-P

## Thay đổi và kiểm thử

Đã thêm cờ `closure=True|False` vào `solve_b3p_fixed_ii` để đo ablation bao đóng thời gian. Mặc định vẫn bật. Thêm test nhỏ xác minh cả hai chế độ tạo mapping hợp lệ.

Lệnh pytest bằng interpreter yêu cầu được chạy sau cập nhật:

```text
/Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python -m pytest -q tests/minimum_ii/test_night_b3p_phase_lifted.py
```

Bộ test hiện có đối chiếu 120 ca fixed-II và 64 ca minimum-II với bounded oracle.

## Đo B3-P mới

- SHA2/sha11 tại II=8, R=4: 5 lần closure bật/tắt theo thứ tự luân phiên, mỗi lượt 0,75 giây. Closure bật đều trả `UNKNOWN` sau khoảng 0,176–0,193 giây; closure tắt đều chạm khoảng 0,725–0,750 giây rồi trả `UNKNOWN`. Không có witness nào được chấp nhận. Đây là kết quả âm về khả năng tìm witness trong budget, không phải chứng minh II=8 bất khả thi.
- `near_star-24` và bản nối thêm cạnh (17,18,0), II=5: đã thử R=0 và R=4. Cả bốn lượt trả `UNKNOWN` trong khoảng 0,213–0,269 giây; không có witness để xác thực.
- Bảy kernel tác giả, A1 R=4, giới hạn tìm kiếm 5 giây: sáu input được strict validator đọc; cả sáu cho witness được kiểm tra bằng `strict_ra_validator` và `stage6_validator`, với tổng 116 edge-channel checks. `bit_count1` và `stringsearch1` được giải trực tiếp bởi B3-P; `gsm1`, `ReverseBits1`, `sha_transform1`, `sha11` dùng O6 fallback cùng-II. II lần lượt là 3, 4, 3, 3, 8, 2 theo thứ tự kernel vừa nêu trong JSON. Input `isqrt321` bị strict validator từ chối vì có cặp cạnh có hướng trùng lặp.
- Bốn JSON canonical và năm họ synthetic, mỗi ca cùng một hoán vị ID affine và thứ tự cạnh đảo ngược: 18 lời gọi constructive-only với fallback tắt, giới hạn 0,6 giây và 400.000 bước. Tất cả dừng ở II=1 với `UNKNOWN`; đây không phải phép đo minimum-II end-to-end vì wrapper không thể bỏ qua II chưa được chứng minh bất khả thi. Không có witness được xác thực.

Chi tiết từng lượt, thời gian, phương pháp tạo witness và số đếm validator nằm trong `results_b3p.json`.

## Đối chiếu O6

Đã so sánh bằng worker subprocess để giới hạn SAT. Mỗi worker nhận budget 0,65 giây và bị hủy sau 1,3 giây; các timeout được ghi rõ. Kết quả end-to-end (29 trial/method): B3-P 12 feasible, 13 UNKNOWN, 4 outer timeout; O6 frozen 15 feasible, 2 SEARCH_LIMIT_REACHED, 12 timeout; O6+B 16 feasible, 2 SEARCH_LIMIT_REACHED, 11 timeout. Fixed-II (13 trial/method, gồm near-star ở R=0/R=4 và author kernels): B3-P 11 feasible/2 timeout; O6 frozen 11/2; O6+B 13/13. Mọi witness feasible được ghi nhận đều qua validator độc lập: lần lượt 12/15/16 witness cho minimum-II, 11/11/13 cho fixed-II. Bảng từng trial, II, thời gian và edge checks nằm trong `results_b3p.json`. Outer timeout là hard limit 1,3 giây; API solver không tự dừng SAT tại 0,65 giây.

## Kết quả probe độc lập được cung cấp

`overnight_refs/b3_repro/b3_experiment` chứa thí nghiệm của một implementation độc lập, không phải mapper B3-P này. Probe đó ghi nhận SHA2 II=8 tìm được witness R=4 trong cả 5 lượt khi bật path closure (0,115–0,134 giây); khi tắt path closure, cả 5 lượt hết 0,75 giây mà không có witness R=4. Trong 18 ca tổng quát hóa, 13 ca có witness R=4 được kiểm chứng; năm archive cases unresolved. Dữ liệu này được giữ riêng trong JSON như lịch sử tham khảo.

## Giới hạn

Các kết quả UNKNOWN chỉ nói rằng phép tìm kiếm constructive có giới hạn không tìm được witness. Bản chạy mới hiện chưa có đối chiếu O6 hoàn chỉnh, và các family permutations chỉ gồm phép remap ID cùng đảo thứ tự cạnh.

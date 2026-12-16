# WP06 — Tổ hợp và ablation

Ngày 2026-12-16 · nhánh `bt6/wp05-07` · SHA nền `cb5eba4ad4296e10733f5f4db91796dc2010b627`

## Cách ghép

Runner thêm các chế độ `o6_a2`, `o6_b2`, `o6_c2`, `o6_b_b2`, `o6_b2_c2`, `o6_a2_b`, `o6_bound_only`; `o6` và `o6_b` tiếp tục là hai đối chứng O6 và O6+B. Tổ hợp `o6_b_b2` dùng bộ dựng sao B khi đồ thị là sao khoảng cách 0 hoàn chỉnh; các đồ thị khác dùng B làm cận xuất phát rồi truyền miền B2 và gọi O6. `o6_b2_c2` áp cận C2 trước B2. A2+B gọi A2, trong đó cận sức chứa fanout cần thiết đã được áp dụng bên trong master A2.

Factorial dùng thứ tự bit `A2, B, B2, C2` trong tên `o6_factorial_0000`…`o6_factorial_1111`: A2 thay bộ tìm kiếm bằng phân rã và học xung đột; B bật cận fanout cùng đường dựng sao; B2 bật lọc miền; C2 bật tiền tố II có chứng chỉ. Bốn yếu tố được bật/tắt độc lập; đây là ablation theo thiết kế, còn thời gian đo chỉ là một lượt cho mỗi ô.

## Bằng chứng Wave 1 được giữ nguyên

- `results_a2.json` thuộc SHA `c99427910eee14599a2017d4b3b3fd64274856b9`, nhánh `bt6/wp03`; bảng ghi 24 lượt trên 6 ca, với giới hạn 8 giây/lượt. Đây không phải phép đo lại trên SHA WP06.
- `results_b2.json` ghi 75 lượt: 65 `PROVEN_FEASIBLE`, 10 `SEARCH_LIMIT_REACHED`; tổng số literal B2 bị loại là 0.
- `results_c2.json` thuộc SHA `c99427910eee14599a2017d4b3b3fd64274856b9`, nhánh `bt6/wp04`; 14 input có tổng số II loại thêm bằng 0.
- `REMEDIATION_AMENDMENT_VI.md` nêu rõ quy tắc phân biệt nghiệm solver báo cáo với minimum-II được validator độc lập chứng nhận; quy tắc đó tiếp tục áp dụng cho kết quả ở đây.

## Factorial cục bộ WP06

`results_wp06_generalized.json` lưu 258 lượt trên 18 input. Trong đó có 96 lượt factorial trên 6 ca đại diện: `BitCount`, `SHA2`, `pure_star_high_fanout_24`, `high_fanout_scc`, `register_pressure`, `topology_mesh`. Mỗi lượt có giới hạn solver 5 giây, `max_ii=12`, A1 với 4 thanh ghi. Tất cả 16 cấu hình giữ nguyên II được chứng nhận độc lập trong mỗi ca mà cả hai lượt giải được; hồ sơ có 210 nghiệm được Stage6/strict RA chấp nhận, 48 timeout và 0 witness không hợp lệ.

Với `BitCount`, cả 16 ô đều chứng nhận II=3. Với `high_fanout_scc` và `topology_mesh`, 16 ô cũng giữ cùng II lần lượt là 3 và 3 khi chứng minh xong. Trên `pure_star_high_fanout_24`, các ô bật B (`0100`–`0111`, `1100`–`1111`) chứng minh II=6; các ô không bật B chạm timeout. Trên `SHA2`, một số tổ hợp chạm timeout; các nghiệm được chứng nhận đều II=8. Trên `register_pressure`, nghiệm được chứng nhận đều II=4, nhưng một số ô timeout.

Đây là bằng chứng về tính tương đương II trên các lượt đã giải, không xác lập cấu hình nhanh nhất tổng quát. B2 loại 0 literal trên toàn bộ 75 lượt Wave 1; C2 không bỏ thêm II trên 14 input Wave 1. Vì vậy dữ liệu hiện có không chứng minh lợi ích hiệu năng phổ quát từ hai phép lọc này. Bộ dựng B có ích chuyên biệt trên pure-star: các lượt B giải được `pure_star_high_fanout_24`, còn các đối chứng không B hết giới hạn 5 giây trong factorial này.

## Artifact

Mã dispatcher: [cgra_bt6_unified.py](../../../../src/cgra_bt6_unified.py). Đăng ký CLI: [cgra_a1_official_runner.py](../../../../src/cgra_a1_official_runner.py). Harness, cấu hình thô và từng trial: [results_wp06_generalized.json](results_wp06_generalized.json).

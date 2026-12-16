# B3-P: cơ sở toán học và ranh giới chứng nhận

## Mô hình phase-lift

Với chu kỳ II, biểu diễn thời điểm của nút `v` là `t_v = phi_v + k_v II`, trong đó `0 <= phi_v < II`, `k_v` nguyên. Với cạnh `(u,v,d)`, điều kiện độ trễ `1 <= t_v + d II - t_u <= II` tương đương

`k_v - k_u = [phi_v <= phi_u] - d`.

Do đó, sau khi gán phase cho hai đầu cạnh, cạnh áp đặt một hiệu thế nguyên chính xác. DSU có potential lưu `k_v-k_u`; thao tác rollback hoàn tác mọi phép hợp khi nhánh tìm kiếm quay lui. Cạnh đóng chu trình phải khớp hiệu thế đã có, nếu không nhánh đó mâu thuẫn.

## Bao đóng thời gian

Mỗi cạnh còn cho khoảng sai phân `1-d II <= t_v-t_u <= II-d II`. Bộ kiểm tra Floyd–Warshall chạy trên đồ thị con đã gán và loại chu trình âm. Đây là phép kiểm tra cần, không phải chứng minh khả thi toàn cục. Ràng buộc phase-residue được kiểm tra riêng bằng potential DSU.

Các thành phần liên thông có thể dịch độc lập theo bội nguyên của II. Khi một nút mới nối các thành phần đã gán, bộ tìm kiếm căn chỉnh lift tuyệt đối của nút đó theo từng láng giềng và từ chối nhánh nếu các lift không đồng nhất. Thành phần rời rạc chưa nối dùng `k=0` làm mốc tạm; phép dịch thành phần không đổi phase hay slot modulo II.

## Bảo toàn và RA

Mỗi nút chiếm duy nhất một slot `(PE, phi)`. Cạnh khác PE cần PE đích là PE kề; kiểm tra first-overwrite yêu cầu các slot trung gian trên PE nguồn chưa bị chiếm. Witness hoàn chỉnh vẫn được kiểm tra bằng `validate_mapping`. Với A1, bộ cấp phát thanh ghi phải trả trạng thái chứng minh khả thi mới chấp nhận witness.

## Phạm vi kết luận

B3-P chỉ sinh witness. Hết ngân sách, mâu thuẫn trong heuristic tìm kiếm, hay RA thất bại đều không chứng minh II bất khả thi. Khi O6 chạy đúng tại II được hỏi và vét cạn, kết quả O6 mới là chứng nhận; nếu không thì trả `UNKNOWN` tại II chưa phân giải. Minimum-II chỉ đi qua một II thấp hơn sau khi O6 trả trạng thái vét cạn cho II đó.

Phần kiểm chứng brute-force hiện có trong bộ test bao phủ 120 trường hợp fixed-II nhỏ và 64 trường hợp minimum-II A0/A1. Đây không phải chứng minh máy hình thức cho mã nguồn và không thay cho chiến dịch dữ liệu thực.

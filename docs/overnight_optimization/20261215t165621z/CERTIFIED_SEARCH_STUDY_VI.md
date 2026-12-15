# Nghiên cứu tìm kiếm có chứng nhận: O24, O27, O28, O29

## O24 · Mệnh đề áp lực thanh ghi tuần hoàn

Bộ sinh O24 mã hóa điều kiện cần: với R thanh ghi tường minh và một IR, không thể có hơn R+1 giá trị sống đồng thời tại một PE/chu kỳ. Các khoảng sống strict-interior được xét tuần hoàn modulo II. Trong microbench tổng hợp, với 12 khoảng ứng viên, II=8 sinh 58, 120 và 139 mệnh đề cho R=0/1/2; II=16 sinh 62, 148 và 213. Độ rộng lần lượt là 2/3/4. Các số này là chi phí dựng mệnh đề, không phải tốc độ giải toàn bài. Tham chiếu RA-0/RA-1 trong JSON là số liệu đối chiếu; O24 chưa được tích hợp vào vòng tìm kiếm chính.

## O27 · Phát lại UNSAT theo giả thiết

Ledger có một ví dụ Tier-0: CNF SHA-256 `48b3ce…eb8fa81`, giả thiết `[-2]`, solver `python-dpll`, kết quả UNSAT và `replay_verified=true`. Quy trình dựng lại công thức, kiểm digest rồi phát lại truy vấn theo giả thiết. Đây là replay có kiểm tra digest dựa trên solver; **không phải DRAT/LRAT proof độc lập**. Do đó O27 được lưu như chế độ tùy chọn/ledger kiểm toán, chưa phải chứng minh UNSAT dạng proof-carrying tổng quát.

WP17 bổ sung kiểm tra RUP độc lập cho trace CaDiCaL153/195 và ghi hai CNF áp lực tài nguyên tổng hợp trong [ledger chứng nhận](tables/CERTIFICATE_LEDGER.csv). Các mục này là proof UNSAT RUP đã được kiểm; trường hợp solver khác vẫn chỉ được gọi là solver replay. Chưa có ở đây chứng nhận tổng quát cho toàn bộ mô hình CGRA hay các mục O29.

## O28 · Oracle vi sai

Manifest ghi 17 ca xác định, ba nhóm vi sai (`sparse_disconnected`, `boundary_ii`, `high_distance`) và bốn mục tiêu O0/O6/O9/O10. Không có counterexample nào được ghi nhận. Tuy nhiên, chính kết quả thực thi ghi `BLOCKED_ENVIRONMENT`: `py_compile` đã chạy, còn pytest không chạy được vì thiếu pytest/python-sat/z3-solver và không thể tải phụ thuộc do DNS/PyPI. Vì vậy “0 discrepancy” ở đây nghĩa là **0 phản-example ghi nhận trong artifact**, không phải kết quả xác nhận đầy đủ của suite runtime. Cần chạy lại suite trong môi trường có dependencies để khép vòng kiểm chứng.

## O29 · Challenge set có tham số

`CHALLENGE_SET_MANIFEST.json` có sáu họ cấu trúc: hard_unsat (32 nút), large_encoding (48), high_fanout (40), ra_stress (36), hall_bottleneck (32), directed_sparse (48). Ca hard_unsat có nhãn kỳ vọng UNSAT; năm ca còn lại là discovery. Generator cho phép override số nút theo họ (từ 2; hard_unsat từ 3). Manifest nêu rõ giới hạn: các cấu trúc lớn không được giải vét cạn bởi oracle đồ thị nhỏ bị chặn. Đây là bộ benchmark/challenge tái lập, không phải kết quả đã giải cho tất cả đầu vào.

Nguồn: [kết quả oracle](DIFFERENTIAL_ORACLE_RESULTS.json), [manifest challenge](CHALLENGE_SET_MANIFEST.json), [ledger O27](tables/UNSAT_CERTIFICATE_LEDGER.csv), [benchmark O24/O27](tables/o17_o24_o27_bench.json).

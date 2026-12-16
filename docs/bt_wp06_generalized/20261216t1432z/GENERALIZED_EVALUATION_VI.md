# WP06 — Đánh giá tổng quát hóa

Ngày 2026-12-16 · nhánh `bt6/wp05-07` · SHA nền `cb5eba4ad4296e10733f5f4db91796dc2010b627`

## Thiết kế

Harness chạy từng trial bằng subprocess độc lập, cùng kiến trúc 4×4 và mô hình A1, `R=4`, `max_ii=12`, giới hạn solver 5 giây/lượt, RA timeout 2 giây. Seed khởi chạy là `20261216`; runner ghi rõ backend không áp dụng seed. Mỗi witness được xác thực độc lập; II chỉ được điền vào trường `independently_certified_minimum_ii` sau khi validator thành công.

Seed gốc là `20261216`; lệnh của từng trial ghi seed `20261217` do chỉ chạy repetition 1. Runner ghi `solver_seed_applied=false`, vì backend không dùng seed. Tập gồm 7 kernel tác giả (`bit_count1`, `gsm1`, `ReverseBits1`, `sha_transform1`, `sha11`, `stringsearch1`, `sqrt`); sao thuần `high_fanout` và `high_fanout-24`; near-star; nhiều hub; consumer dùng chung; SCC fanout; cạnh loop-carried; đồ thị gây áp lực thanh ghi; và topology torus, mesh, king. Factorial bốn yếu tố chạy thêm trên 6 ca được liệt kê trong `results_wp06_generalized.json`.

## Kết quả tổng hợp

Trong 258 trial, 210 nghiệm được Stage6 và kiểm tra strict RA chấp nhận; không có witness bị validator bác bỏ. 48 trial kết thúc bằng timeout, không được tính là UNSAT hay là minimum-II. Không còn witness ứng viên chưa được xác thực độc lập trong artifact cuối.

| Input | II được chứng nhận trong các trial thành công |
|---|---:|
| `bit_count1` | 3 |
| `gsm1` | 4 |
| `ReverseBits1` | 3 |
| `sha_transform1` | 3 |
| `sha11` | 8 |
| `stringsearch1` | 2 |
| `sqrt` | 5 |
| sao thuần 12 node | 3 |
| sao thuần 24 node | 6 |
| near-star 24 node | Chưa có witness trong giới hạn |
| nhiều hub | 2 |
| consumer dùng chung | 1 |
| high-fanout SCC | 3 |
| loop-carried | 6 |
| áp lực thanh ghi | 4 |
| mesh / king / torus | 3 / 2 / 3 |

Đối với SHA-2, 12 trial chứng minh được II=8 và 13 timeout. Với near-star, cả 9 biến thể comparison timeout. Các trường hợp đó là chưa kết luận trong ngân sách đo.

## Đối chiếu và diễn giải

O6 và O6+B giữ vai trò đối chứng đã đóng băng. Ở 7 kernel tác giả, những nghiệm được xác thực nhất quán cho cùng II giữa các chế độ đã giải; dữ liệu một lượt chưa đủ kết luận về tốc độ. Trong bộ factorial, các ô hoàn thành không làm thay đổi II giữa cấu hình; B có lợi thế thực nghiệm riêng trên sao thuần 24 node trong giới hạn 5 giây. B2 loại 0 literal trong cohort Wave 1 `results_b2.json`; C2 loại thêm 0 II trên 14 input trong `results_c2.json`.

Kiểm tra vi sai trong `tests/minimum_ii/test_bt6_wp05_unified.py` đối chiếu A2, B2, C2 và B2+C2 với bounded oracle trên các DFG nhỏ tạo seed cố định; kết quả của toàn bộ nhóm `test_bt6_*.py` là 118 passed. Những kiểm tra này cung cấp bằng chứng bounded về soundness, không chứng minh completeness ngoài giới hạn oracle.

## Artifact và giới hạn

Raw command, raw config, hash input/witness, topology hash, exit/timeout và trường xác thực độc lập được ghi trong [results_wp06_generalized.json](results_wp06_generalized.json). Một phép đo mỗi cấu hình, host macOS và giới hạn II hữu hạn không hỗ trợ tuyên bố thắng phổ quát hoặc benchmark Linux. Kế hoạch Linux chỉ được chuẩn bị; chưa khởi chạy VM.

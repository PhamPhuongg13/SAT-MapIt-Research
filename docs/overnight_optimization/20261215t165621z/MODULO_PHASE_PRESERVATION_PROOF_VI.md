# O14 · Chứng minh bảo toàn pha modulo

## Mô hình

Với biến placement `X[u,p,c,i]`, thời gian mở rộng là `t = c − (i+1)II`. O14 giữ nguyên C1, C2, topology và hai chiều ràng buộc thứ tự thời gian của O5. Vì thế O14 chỉ thay cách mã hóa điều kiện bảo toàn truyền; miền nghiệm trên các biến X vẫn cần đối chiếu từng ánh xạ.

Với một cạnh có khoảng cách lặp `d`, độ trễ là `δ = t_v + d·II − t_u`, và O5 buộc `1 ≤ δ ≤ II`. Do `c` là thời điểm modulo II, `δ` được xác định duy nhất bởi hai pha:

`δ = (c_v − c_u) mod II`, lấy giá trị `II` khi hai pha bằng nhau.

Các slot trung gian của PE nguồn là `(p, (c_u+s) mod II)` với `1 ≤ s < δ`. Đây chính xác là các slot mà O14 cấm có writer được chọn nếu đích nằm trên PE lân cận khác PE nguồn. `d` không xuất hiện thêm trong phép tính pha vì `d·II` chia hết cho II; `d` vẫn được O5 dùng để giới hạn độ trễ thực.

## Các kênh và mệnh đề

- `S[u,p,c]` tương đương OR các X của nút `u` có PE `p`, pha `c`.
- `D[v,c,k]` tương đương OR các X đích ở pha `k`, được sao chép theo pha nguồn `c`. Mã hiện thực thêm chỉ số PE đích khi cần phân biệt trường hợp cùng PE với truyền qua liên kết.
- Ở biến thể D, `O[p,r]` tương đương OR toàn bộ X có thể ghi slot chu kỳ `(p,r)`.

Với từng pha nguồn `c`, pha đích `k`, và mỗi pha trung gian `r`, O14 thêm `¬S ∨ ¬D ∨ ¬O`. Vì vậy, nếu chọn nguồn, đích qua PE khác, và có writer trong bất kỳ slot trung gian nào, công thức trở thành UNSAT. Với slot không có writer thì không có mệnh đề nào cần thêm. Biến thể A viết trực tiếp các mệnh đề trên từng cặp X; B gom X nguồn bằng S; C thêm D; D thêm kênh occupancy O. Các kênh là định nghĩa OR đầy đủ, nên mọi nghiệm X hợp lệ đều mở rộng được bằng cách gán đúng giá trị OR; chiều ngược lại, mệnh đề cấm loại đúng các ánh xạ vi phạm.

II=1 có `δ=1`, nên tập slot trung gian rỗng. Cạnh tự thân không phát sinh cấm giả: một placement được chọn không thể đồng thời chọn placement khác PE của cùng nút do C1. Cạnh song song cùng bộ ba được khử trùng khi sinh ràng buộc pha; các khoảng cách khác nhau vẫn giữ nguyên trong O5. Cạnh cùng PE không cần bảo toàn truyền. Hướng topology được giữ bằng cách chỉ xét `connections[p]`, không giả định đối xứng.

Auxiliary ID bắt đầu từ `max(next_var, max(var_info)+1)`; các nhóm pha và occupancy chỉ tăng bộ cấp phát này. Điều này bảo toàn tính duy nhất khi primary ID thưa hoặc lớn.

## Kiểm chứng Tier-0

`tests/minimum_ii/test_overnight_o14.py` dựng các miền nhỏ hữu hạn, liệt kê tích Descartes của placement, và dùng `validate_mapping` làm oracle độc lập. Bộ ca bao phủ II 1–4, mọi độ trễ, wraparound, nhiều iteration offset, self/parallel edges, miền rỗng/thưa, topology có hướng, same-PE, writer slot đơn/nhiều và so sánh minimum-II A1 với O0.

Tại checkpoint này không thể chạy pytest: Python 3.15 hiện có thiếu `pytest` và `python-sat`; tải qua `uv` thất bại do môi trường không phân giải được PyPI. Vì vậy chứng minh ở trên là lập luận về phép chiếu; kiểm thử thực thi vẫn cần chạy trong môi trường có hai phụ thuộc.

## Benchmark

Runner [run_o14_bench.py](tables/run_o14_bench.py) đo O14-A/B/C/D cùng O0/O6 trên sha11, long_pres_16, scale_24 với A1/R4, đồng thời ghi vars, clauses, literals, encode_s, solve_s và total_s. File [o14_phase_bench.json](tables/o14_phase_bench.json) ghi metadata và trạng thái chưa đo. Không có native sha11 role files trong workspace này và thiếu SAT dependencies, nên không ghi số đo giả hoặc suy luận O14 từ các phiên bản trước. Benchmark và chuỗi mở rộng horizon cần chạy lại khi fixture và runtime sẵn sàng.

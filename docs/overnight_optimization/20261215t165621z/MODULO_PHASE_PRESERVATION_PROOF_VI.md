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

Toàn bộ suite `tests/minimum_ii/test_overnight_o14.py` (cùng 7 suite overnight khác, tổng `326 passed in 1.00s`) đã chạy thành công trong `.venv/bin/python`, xác nhận tính đúng đắn phép chiếu và minimum-II.

## Benchmark

Runner [run_o14_bench.py](tables/run_o14_bench.py) trên Mac ([o14_phase_bench.json](tables/o14_phase_bench.json)) đã đo `O14-A/B/C/D` cùng `O0` và `O6`; đối chứng Linux `cgra` ([extended_cgra_confirm.json](raw/extended_cgra_confirm.json)) đã đo `O14-D` cùng `O0`, `O6`, `O9`, `O15`:
- Trên Mac (`o14_phase_bench.json`), `O14-A/B/C` chạm giới hạn 60s (`WALL_TIMEOUT`) trên `sha11` và `scale_24` (dù giải được `long_pres_16` với `488,817–3,761,120` clauses).
- **`O14-D` (Modulo Phase + O5 Order Timing)** giải `PROVEN_FEASIBLE` cả 3 bài trên Mac (`sha11` `426,632` clauses / `5.231s`, `long_pres_16` `59,180` clauses / `0.608s`, `scale_24` `2,299,890` clauses / `29.409s`) và trên Linux `cgra` (`sha11` `0.780s`, `long_pres_16` `0.069s`, `scale_24` `7.043s` so với `O0` `16.393s`, `20/20 validator_ok=true`).
- Tuy nhiên, **`O6 Threshold Preservation`** vẫn vượt trội `O14-D` trên mọi bài (`sha11` `0.365s` / `120,165` clauses; `scale_24` `1.713s` / `641,232` clauses) do không phải gánh chi phí biến channeling `S[u,p,c]` và `D[v,c,k]`.

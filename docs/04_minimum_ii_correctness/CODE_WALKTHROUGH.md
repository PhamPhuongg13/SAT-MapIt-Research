# Đọc code Stage 4

Chạy từ repository root bằng `python -m src.cgra_min_ii_verified`. Source đi theo thứ tự tính bound, lấy placement literals, giải ở một II, rồi tìm minimum. Các hàm public dùng dict, tuple và list. Stage 4 gọi encoder, validator và allocator hiện có. [Mã nguồn](../../src/cgra_min_ii_verified.py).

## 1. `compute_res_ii(node_count, pe_count)`

Hàm đếm số chu kỳ tối thiểu theo capacity. Input là hai số nguyên $N\ge0$, $P\ge1$, output là một số nguyên. Nếu mỗi II có $P\,II$ slots, ta cần làm tròn lên $N/P$. Code dùng `(node_count + pe_count - 1) // pe_count`. Ví dụ 5 operations trên 2 PE cần $(5+2-1)//2=3$. Empty graph trả 0. PE count 0 và bool không hợp lệ. Kết quả đi vào `compute_mii`.

## 2. `compute_rec_ii(nodes, edges)`

Hàm nhận các operations và cạnh distance, rồi trả RecII. `_checked_graph` dùng indegree để kiểm tra DAG ở distance 0. Sau đó `recurrence_cycles` của Stage 1 liệt kê các cặp latency và distance của simple directed cycles. Unit latency cho mỗi node góp 1. Mỗi cặp được đổi sang `(latency + distance - 1) // distance` và lấy cực đại. Với cycle MII-CE-004 có ba operations và tổng distance 2, kết quả là 2. Self-loop distance 1 góp 1, disconnected hoặc acyclic graph không có cycle góp 0 cho các phần đó. Zero-distance cycle là lỗi input. Dùng arithmetic nguyên giải quyết giới hạn số lớn của helper cũ.

## 3. `compute_mii(nodes, edges, pe_count)`

Hàm nhận DFG và số PE, trả bound đầu tiên cho vòng tìm kiếm. Nó materialize danh sách nodes một lần, gọi hai hàm bên trên, rồi trả `max(1, ResII, RecII)`. Với MII-CE-001, $\max(1,4,0)=4$. Empty graph có mII bằng 1. Bound có thể chưa đạt được vì topology hoặc finite IR. Ví dụ hai PE cô lập với một DAG edge có mII 1 nhưng phải thử đến 2.

## 4. `get_selected_literals(model, var_info, nodes)`

SAT model gồm cả placement literals và auxiliary literals dưới dạng signed integers. Hàm giữ literal dương có metadata trong `var_info`, lấy node từ metadata và kiểm tra tập node đúng với input. `len(selected) == len(selected_nodes)` bắt việc một operation có nhiều placement. Ví dụ MII-CE-001 Mapping A có `[1,26,15,40]` theo thứ tự A,B,X,Y. Một auxiliary dương không thuộc metadata bị bỏ qua. Thiếu hoặc thừa placement phát sinh lỗi trước khi decode. Empty graph cho list rỗng.

## 5. `build_blocking_clause(selected_literals)`

Input là các literal placement dương đã qua bước 4. Hàm đổi dấu từng literal bằng `[-literal for literal in selected_literals]`. Mapping A nhận mệnh đề `[-1,-26,-15,-40]`. Một model khác của A vẫn làm cả bốn literal âm sai. Mapping B thay v26,v15 bằng v14,v27 nên thỏa clause. List rỗng tạo empty clause về mặt logic, nhưng allocator chấp nhận empty kernel nên fixed-II search thực tế không thêm clause đó. Hàm được gọi duy nhất sau bằng chứng RA-infeasible.

## 6. `solve_fixed_ii_with_ra(nodes, edges, connections, II, register_count, ...)`

Hàm trả dict chứa status, witness khi có, và thống kê cho một II. Nó xác thực input, tạo complete-domain CNF và tái sử dụng một incremental solver. SAT `False` là chứng minh cạn CNF. Trạng thái khác `True` hoặc `False` là unresolved. Sau SAT, hàm lấy placement, decode và kiểm tra absolute mapping. Nó đối chiếu mỗi tuple folded với absolute time rồi chuyển sang exact Stage 3 allocator. Chỉ khi `model == "M_abstract"` và cờ proof phù hợp, hàm dùng kết quả để trả witness hoặc block. Các unresolved statuses dừng vòng lặp. Bug ở validator hoặc interface làm phát sinh lỗi thay vì báo infeasible.

Trace bằng tay trên MII-CE-001, cùng thứ tự với controlled SAT test

| Lượt | Placement tuyệt đối | Fold và RA | Hành động |
|---|---|---|---|
| Khởi tạo | $II=4$, $H=12$ | $c=(t-12)\bmod4$, $it=\lfloor(11-t)/4\rfloor$ | Tạo complete CNF |
| 1 | A,X,B,Y tại t=0,1,2,3 | $it=2$ cho cả bốn, $c=t$ cho các t này, A và X xung đột IR | Thêm clause của A, giữ II=4 |
| 2 | A,B,X,Y tại t=0,1,2,3 | $it=2$, $c=t$, OR đủ cho cả hai cạnh | Trả witness, test 2 mapping, block 1 |

Nếu SAT cạn sau mọi block, status là `PROVEN_INFEASIBLE`. Nếu Stage 3 hết thời gian tô màu, status là `TIMEOUT` với số block chỉ gồm các proof trước đó. `solver_name` chọn backend PySAT. `ra_timeout_seconds` được truyền tới Stage 3, theo từng lượt coloring, và không đặt deadline cho SAT.

## 7. `solve_minimum_ii(nodes, edges, connections, register_count, ...)`

Hàm trả status, `minimum_ii`, witness, mII, các II đã xét và tổng số mapping/SAT time/RA time. Tính mII trước. Mỗi II gọi hàm 6 rồi lưu kết quả vào `per_ii_results[II]`. Nhánh `PROVEN_INFEASIBLE` tăng II đúng một đơn vị. Nhánh có witness gán `minimum_ii` và dừng. Mọi unresolved status dừng ngay tại II đó với `minimum_ii=None`.

Với MII-CE-001, mII bằng 4 và `max_II=4`. Lượt fixed II đầu tiên test A, loại A rồi nhận B. Vòng ngoài ghi `examined_ii=[4]`, `mappings_tested=2`, `mappings_blocked=1` trong harness. Không cần query 1, 2 hay 3 vì resource bound. Nếu cap bằng 3, miền từ 4 tới 3 rỗng và hàm trả `SEARCH_LIMIT_REACHED`. Nếu một II chưa kết luận, solver giữ trạng thái đó thay vì trả minimum. [Bảng trạng thái](VERIFIED_MINIMUM_II.md#kết-quả-và-trạng-thái).

## Helpers và ranh giới giữa các Stage

`_check_int` kiểm tra số nguyên có cận dưới. `_checked_graph` giữ node order, kiểm tra endpoint và zero-distance DAG. `_checked_connections` giữ hướng của adjacency, dùng PE IDs nguyên theo Stage 3. Mỗi helper bao phủ input rỗng hoặc một lần đọc generator theo contract. Việc chọn miền và giải mã thuộc Stage 2. Việc tạo live ranges và xác thực coloring thuộc Stage 3. Stage 4 sử dụng các quyết định có proof để nối hai vòng lặp.

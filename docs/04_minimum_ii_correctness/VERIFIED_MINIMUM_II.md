# Đặc tả Minimum II đã kiểm chứng

## Contract

Đầu vào gồm danh sách node phân biệt, các cạnh `(u,v,d)` với distance nguyên không âm, và bảng adjacency có hướng trên ít nhất một PE. PE dùng ID nguyên. Mỗi PE thực hiện tối đa một operation mỗi modulo slot, mỗi operation có latency 1. Các cạnh distance 0 tạo DAG. Số IR nguyên không âm, đồng nhất trên các PE. Các thao tác đọc trước ghi. Operation thường cập nhật OR và được ghi thêm một IR, NOP giữ OR. Cross-PE đọc OR qua cạnh topology trực tiếp. Mọi cạnh có delay thuộc `[1,II]`. Mô hình xét steady-state kernel.

Các đặc tả Stage trước là tiền đề của phép hợp thành này. [Stage 2](../02_mapping_correctness/VERIFIED_MAPPING.md) chứng minh domain và encoding. [Stage 3](../03_register_allocation/VERIFIED_REGISTER_ALLOCATION.md) chứng minh RA cố định cho `M_abstract`. Heterogeneous PE, multi-hop, predicates, assembly, prologue/epilogue, live-in/live-out và dynamic RTL nằm ngoài contract. Các kết quả single-destination có contract riêng.

### Định lý 1 — Lower bound

Có $P\,II$ slots cho $N$ operations phân biệt, nên $N\le P\,II$. Điều này cho $ResII=\lceil N/P\rceil$. Với một directed cycle có $k$ cạnh, cộng $\Delta_e=t_v+d_eII-t_u$ quanh cycle làm triệt tiêu các hiệu thời gian. Vì $\Delta_e\ge1$, ta có $k\le II\sum_e d_e$. Tổng distance dương theo giả thiết DAG của các cạnh distance 0. Do đó $II\ge\lceil k/\sum_e d_e\rceil$. Mỗi directed closed walk phân rã thành simple cycles. Tỷ lệ của walk là trung bình có trọng số distance của các tỷ lệ thành phần, nên duyệt mọi simple cycle đủ để lấy cực đại. Self-loop là cycle một cạnh. Khi không có cycle, đặt $RecII=0$.

Kết hợp hai bất đẳng thức với $II\ge1$ cho $mII=\max(1,ResII,RecII)\le II$ của mọi nghiệm. Công thức nguyên `(numerator + denominator - 1) // denominator` giữ nguyên giá trị với số lớn. Stage 4 tái sử dụng hàm liệt kê cycle của Stage 1 và tính ceiling mới. Test cho thấy helper ceiling cũ làm tròn sai khi numerator là $2^{53}+1$ và denominator là 1. Lower bound cần thiết có thể nhỏ hơn optimum, ví dụ một cạnh distance 0 với hai PE cô lập có $mII=1$ nhưng cần $II=2$.

### Định lý 2 — Mệnh đề loại mapping

Gọi $S=\{v_n\mid n\in N\}$ là tập các placement literal dương đã chọn. Stage 1 C1 buộc mỗi operation có đúng một placement. Mệnh đề $\bigvee_{v\in S}\neg v$ sai khi tất cả $v\in S$ đều đúng, tức đúng mapping vừa bị RA bác bỏ. Một mapping khác đổi placement của ít nhất một $n$. Literal cũ của $n$ phải sai do C1, nên mapping đó thỏa mệnh đề. Mệnh đề không phụ thuộc auxiliary variables. Các model có cùng mapping projection đều bị loại cùng lúc. Với empty DFG, projection rỗng biểu diễn đúng một mapping, và RA thực tế chấp nhận mapping này.

### Định lý 3 — Soundness tại II cố định

Mỗi placement được khôi phục từ một SAT model của Stage 2. Bộ kiểm tra absolute-time xác thực độc lập capacity, timing, topology và cross-PE OR preservation. Với horizon $H$, $t=H-(it+1)II+c$. Solver kiểm tra $c=(t-H)\bmod II$ và $it=\lfloor(H-1-t)/II\rfloor$. Như vậy folded kernel chỉ khác absolute kernel một phép quay phase chung. Hiệu thời gian của mỗi cạnh tính theo $(it_u-it_v+d)II+c_v-c_u$ có đúng giá trị absolute. RA chỉ được gọi trên dữ liệu đã đối chiếu. Stage 3 trả witness đã tô màu đúng dưới `M_abstract`, với mỗi read nhận token qua OR hoặc IR đúng theo dependency. Vì solver chỉ trả witness khi đã có cả validation và bằng chứng RA, witness thỏa toàn bộ contract.

### Định lý 4 — Completeness tại II cố định

Với một nghiệm có hữu hạn IR, áp dụng phép dịch Stage 2 $t'_v=t_v+k_C II$ cho mọi $v$ trong cùng weak component $C$. Chọn $k_C$ để root của component nằm giữa $B_C$ và $B_C+II-1$, với $B_C$ là tổng bound trên các cạnh spanning tree. Mọi node nằm trong $[0,2B_C+II-1]$, nên nghiệm dịch có đại diện trong miền chung $[0,H-1]$.

- PE và modulo cycle giữ nguyên với mọi node, kể cả các node thuộc component khác. Vì vậy toàn bộ kernel occupancy tại từng PE/phase giữ nguyên.
- Hai đầu cạnh thuộc cùng component. Do đó $\Delta'_e=\Delta_e$ và quan hệ topology giữ nguyên.
- Tập các phase đọc/ghi trung gian nghiêm ngặt phụ thuộc vào source phase và delay. Occupancy giống nhau trên toàn kernel nên tình trạng giữ OR và nhu cầu IR của từng cạnh giữ nguyên, kể cả khi operation ghi đè thuộc component khác.
- Với mỗi producer phải dùng IR, live range bắt đầu tại source phase và kết thúc sau delay lớn nhất của các consumer dùng IR. Các khoảng nửa mở và mọi bản sao cách nhau $II$ giữ nguyên modulo. Sau khi chuẩn hóa về cùng phase, chúng là cùng các khoảng. Do đó mọi periodic interference trên từng PE giữ nguyên, kể cả giữa hai component độc lập.
- Giữ nguyên register ID của mỗi producer và phương thức đọc của mỗi cạnh. Token được đánh lại iteration index theo component, nhưng hai đầu cạnh đổi cùng một lượng nên quan hệ producer-consumer giữ nguyên. Tô màu cũ vẫn hợp lệ. Phép quay chung do reverse-fold cũng bảo toàn mọi quan hệ trên.

Stage 2 CNF có một model cho đại diện hữu hạn đó. Theo Định lý 2, các block chỉ loại projection đã chứng minh RA-infeasible và không loại đại diện feasible. Nếu SAT và RA đi đến kết luận tại mọi query, solver phải gặp một witness trước khi báo UNSAT. Khi subsolver trả trạng thái unresolved, phép tìm kiếm dừng và không đưa kết luận về existence.

### Định lý 5 — Termination tại II cố định

Với $H$ và $P$ hữu hạn, có tối đa $(PH)^N$ mappings cho $N>0$. Mỗi lần tiếp tục sau RA loại đúng một mapping chưa loại. Tối đa từng ấy query SAT có mapping, rồi một query terminal nếu hết mapping. Trường hợp $N=0$ có một mapping. Kết luận termination giả sử việc tạo domain và mỗi subsolver kết thúc. Chi phí có thể tăng theo cấp số nhân.

### Định lý 6 — Minimum-II optimality

Nếu trả `minimum_ii=II*`, witness tại $II^*$ được chứng minh khả thi theo Định lý 3. Mọi $II<mII$ bất khả thi theo Định lý 1. Mọi $II$ trong $[mII,II^*-1]$ đã được duyệt liên tiếp và chứng minh bất khả thi theo Định lý 4. Ba mệnh đề này cho optimality, không cần tính đơn điệu theo II.

## Kết quả và trạng thái

| Trạng thái | Fixed II | Minimum II |
|---|---|---|
| `PROVEN_FEASIBLE` | Mapping đã validate và RA witness | Witness tại II nhỏ nhất |
| `PROVEN_INFEASIBLE` | CNF cạn sau các block có bằng chứng | Cho phép kiểm tra II kế tiếp |
| `TIMEOUT`, `UNKNOWN`, `UNSUPPORTED`, `CONSERVATIVE_REJECT` | Chưa đủ bằng chứng | Dừng tại II đó, `minimum_ii=None` |
| `SEARCH_LIMIT_REACHED` | — | Miền từ mII đến max_II đã cạn hoặc rỗng |

Input sai contract phát sinh lỗi. Lỗi decode/validation phát sinh exception để lộ lỗi tích hợp. Một trạng thái RA không rõ provenance được chuyển thành `UNKNOWN`. Không có hard timeout toàn pipeline. `ra_timeout_seconds` được truyền xuống từng lần coloring của Stage 3. Đồng hồ SAT thống kê các lần `solve()`, đồng hồ RA đo các lần allocator, tổng thời gian bao gồm tạo CNF, validation và các chi phí khác. Tìm kiếm không có cap có thể chạy mãi trên instance không có nghiệm. Không suy global infeasibility từ một cap.

Oracle trong tests dùng miền có bound chung theo đường đi từ Stage 2. Nó kiểm tra từng absolute placement bằng executable specification Stage 2, duyệt trực tiếp output/register choices và kiểm tra token bằng simulator Stage 3 độc lập. Oracle bắt đầu từ 1 để kiểm tra cả việc bỏ qua các II dưới mII. Differential testing kiểm tra solver thực tế trên miền nhỏ, còn chứng minh translation bảo đảm việc giới hạn horizon trên miền vô hạn.

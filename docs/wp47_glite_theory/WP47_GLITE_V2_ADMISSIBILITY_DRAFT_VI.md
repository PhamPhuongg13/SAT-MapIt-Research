# WP47 — Draft proof: admissibility của fanout bound G-Lite v2

**Trạng thái:** PROVISIONAL, proof draft cần independent scientific review. Đối tượng: `certified_fanout_lower_bound_v2`, `_producer_capacity_v2` và pure-star route của `solve_direction_g_lite_v2_min_ii`, trong `M_abstract` unit latency, direct directed links, một node trên mỗi `(PE, phase)`, same-PE abstract storage và cross-PE preservation theo `fixed_ii_reference.validate_mapping`. Không claim physical ISA hoặc end-to-end completeness của solver/RA. Không mở frozen holdout.

## 1. Điều kiện cần theo first overwrite

Giả sử có witness hợp lệ tại II = I. Với producer u đặt tại (p,t), đặt s là khoảng cách dương nhỏ nhất từ t tới một slot modulo I có node khác thực thi trên p; nếu không có, đặt s=I. Xét consumer v khác u, mỗi cạnh (u,v,d) có độ trễ delta = t_v + dI - t trong [1,I].

- Nếu v ở PE p, resource uniqueness loại phase của u; do đó delta không thể bằng I, và phase v là một slot source-PE có node khác, suy ra s <= delta < I.
- Nếu v ở q khác p, phải có q trong N+(p). Nếu s < delta, node chiếm slot s là overwriter ở source PE trong khoảng strict intermediate, trái C3. Do đó 1 <= delta <= s <= I. Equality delta=s hợp lệ bởi read-before-write và kiểm tra chỉ strict intermediate.
- Hai consumer phân biệt phải chiếm hai slot `(PE, phase)` khác nhau, và cả hai đều khác slot u. Mọi parallel edge với cùng consumer phải đồng thời thỏa các bất đẳng thức trên. Self-edge không tăng số consumer (ràng buộc thời gian tự thân vẫn ở domain/solver).

Lập luận không giả thiết topology đối xứng. Bỏ các cạnh khác, occupancy của node ngoài tập consumer hoặc giới hạn thanh ghi là relaxation, không phải thêm ràng buộc.

## 2. Từ witness tới matching

Giả sử định lý normalization/bounds của `tight_offset_time_domains` bảo đảm tồn tại đại diện của mọi witness trong các miền thời gian D_v, hoặc trả certificate difference-constraint negative cycle đúng. Đây là dependency cần đối chiếu proof riêng (Stage 4 và domain implementation), không mặc nhiên coi như chứng minh mới.

Ở view `(p,t,s)` của witness đã normalize, tạo bipartite graph consumer ↔ modulo slot. Một cạnh tồn tại khi có absolute time trong miền D_v thỏa mọi delay cạnh u→v và điều kiện mục 1. Mỗi consumer lấy slot từ witness, nên có matching kích thước |C(u)|. Vì vậy max over mọi view không nhỏ hơn |C(u)| nếu có witness. Nếu code tính max matching nhỏ hơn |C(u)| ở mọi view, không có witness tại I. Exact matching chỉ là relaxation: matching đủ không kéo theo witness toàn cục.

Implementation correspondence: `_producer_capacity_v2` duyệt D_u, PE và s∈[1,I]; cho mỗi consumer, union slot qua mọi D_v, kiểm tất cả parallel deltas, lọc source slot. Cache key chứa consumer và toàn bộ tập slot kề; đồ thị bipartite giống hệt có matching size giống hệt. Budgeted search trả None thì `_matching_size` chạy exact fallback; không coi partial match là infeasible. Early return khi match size = |C(u)| là safe vì đây là cận trên cardinality.

## 3. Cheap slot bound và skip

Tập slot có thể dùng tối đa `(deg+(p)+1)I-1`, loại slot producer; lấy max theo p vẫn là cận trên. Nếu |C(u)| vượt max, refute I sound. Điều kiện nhỏ `|C(u)| <= max_pe_degree+1` chỉ bỏ qua matching, tức không thêm refutation: có thể yếu hơn nhưng không mất nghiệm. Duyệt I riêng từ min tới max; không giả thiết feasibility monotonic theo I. Giá trị `max_ii+1` chỉ có nghĩa không có II trong miền đã refute bởi bound (không chứng nhận infeasible ở mọi II).

## 4. Pure-star direct construction

Chỉ xét complete distance-zero star, không cạnh khác, n≥2. Đặt F=n-1, D=max_p deg+(p). Với p của producer, remote consumers chiếm ≤ deg+(p)*s slot và local consumers ≤ I-s slot. Nếu D≥1 thì F ≤ D*s + I-s ≤ D*I (kể cả PE hiện tại không có outgoing). Nếu D=0, tất cả cùng PE: F≤I-1. Suy ra lower bound ceil(F/D) nếu D>0, F+1 nếu D=0.

Nếu D>0, chọn p đạt D; đặt hub t=0, assign F leaves vào distinct neighbor×delay (delay=1..I), I=max(min_ii,ceil(F/D)). Không leaf nào trên p, do đó output hub không bị overwrite trước khi tới leaf; không edge leaf→*; mapping satisfiable trong A0 và không cần IR cho A1 `M_abstract` (mọi edge cross-PE). Constructor vẫn gọi validator/RA; chỉ trả witness đã được chứng minh feasible, timeout/unknown không được diễn giải là infeasible/minimum. Nếu D=0, code giữ safe lower bound rồi fallback, không áp dụng direct construction.

## 5. Kiểm tra phản ví dụ mới (development-only)

`tests/minimum_ii/test_mr_wp47_glite_bound.py`: seed 20261217, 60 generated DFG × 4 fixed I (1–4) = 240 checks với independent bounded oracle A0; 92 feasible, 120 bound rejection, 0 counterexample, 0 oracle unresolved. Có topology directed/asymmetric, degree 0, backedge, self recurrence, parallel-distance. Thêm 16 pure-star comparisons A1 R=0, 4 directed topologies × 4 node counts (2–5), max_ii=5: tất cả khớp oracle. `2 passed` (pytest). A1 subset A0 nên bound relaxation không dựa trên RA; đây không thay proof RA hoặc tổng quát hóa sang ISA.

## 6. Paper gate tiếp theo

- Independent review dependency normalization, lemma C3/overwrite, cardinality/matching implementation, pure-star RA abstraction; kiểm tra adversarial ngoài bộ tạo ở đây.
- Xác minh SB-Twin/Stab equivalence (riêng, không suy ra từ bound), timeout/minimum-II semantics và provenance của matched baseline.
- Cho G-Lite v2 và no-stab vào protocol dev mới, cố định threshold và solver config trước frozen holdout. Không chọn finalist dựa vào holdout; không coi 5 deterministic reps là 5 random seeds.
- H3/H4/Aut-SB là negative development results và proof obligations còn mở; chỉ xem xét claim sau review. Không claim novelty của matching hoặc symmetry breaking chung.

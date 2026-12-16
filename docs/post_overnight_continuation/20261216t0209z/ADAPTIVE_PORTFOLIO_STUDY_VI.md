# Nghiên cứu WP08–WP12: danh mục thích nghi và giới hạn thực thi

Mã nguồn tại SHA gốc `3ed725e50ee6004586b3d5a70539e6e01a411377`; các số liệu lịch sử bên dưới được trích từ cohort cục bộ Stage 6 đã ghi lại trong `docs/stage6/20261214t180608z`. Chúng là dữ liệu so sánh các bộ mã hóa/solver đã chạy, không phải benchmark end-to-end mới của wrapper portfolio WP09. Kết quả WP09 ở đây là kiểm thử dispatch, ngân sách và witness trên bài toán nhỏ.

## WP08 — Độ phức tạp và kích thước công thức O0/O6

Gọi `P_v` là số placement còn lại của node `v`, `P=ΣP_v`, `E` là số cạnh dữ liệu và `H` là số slot thời gian. Khi dùng exactly-one pairwise, ràng buộc AMO cần tổng `Σ_v Θ(P_v²)` clause; compatibility theo cạnh có cận `Θ(Σ_(u,v) P_u P_v)`. Vì vậy O0 và O6 đều có trường hợp xấu nhất bậc hai theo miền placement. Streaming giảm bộ nhớ của danh sách clause phía Python, không làm biến mất số clause mà solver phải nhận.

O6 chia sẻ predicate chiếm dụng `occ[PE,cycle]` trong các kiểm tra bảo toàn. Với slot có `W` writer và `Q` kiểm tra khoảng sống, phần lặp trực tiếp giảm từ tối đa `Q·W` clause xuống `W+Q` clause. Slot rỗng không sinh clause; slot một writer vẫn dùng clause trực tiếp. Phần timing/topology C3 còn có thể là quadratic theo placement ở hai đầu cạnh. Do đó O6 cải thiện kích thước thực tế khi có nhiều predicate lặp lại, nhưng không đổi worst-case tổng thể nếu compatibility vẫn chi phối.

Propagation tăng sức mạnh bằng cách xóa placement không có hỗ trợ tương thích, Hall failure và các bất khả thi cục bộ trước SAT. Lợi ích là giảm `P_v` và các tích placement sau đó. Chi phí là tạo chỉ mục/support và truyền miền; arc consistency lặp lại có thể tốn thời gian và bộ nhớ khi quan hệ dày. Peak memory cũng gồm trạng thái nội bộ solver, nên số clause không thể dùng thay thế hoàn toàn cho phép đo RAM.

Bằng chứng cohort sẵn có không phải phép O0/O6 cô lập: nghiên cứu D14 so sánh cấu hình gộp. Trên `holdout_unsat_12n_3x3`, `c03_d12_ref` dùng 2.826 MiB Python peak và 0.1726 s; `s2_only` dùng 0.15 MiB và 0.0516 s, còn `v2_all` dùng 0.212 MiB và 0.0201 s. Đây là hiệu ứng bundled S2/streaming/propagation, không thể quy toàn bộ delta cho O6. Dossier D14 cũng ghi nhận giảm từ `Q·W` thành `W+Q` tại slot nhiều writer, nhưng giữ nguyên cận quadratic của compatibility.

## WP09 — Quy tắc chọn cấu trúc và ngữ nghĩa ngân sách

`extract_structural_features` đo node count, edge density, recurrence density, max/mean fanout, slack miền thời gian ở II dưới, số placement ước lượng và proxy kích thước CNF. Proxy CNF gồm placement, AMO pairwise ước lượng và chi phí theo cạnh; đây là cỡ bậc để phân luồng, không phải số clause đã encode. Không có benchmark ID, tên workload hay kết quả runtime làm đầu vào.

Quy tắc được cố định để giải thích được:

1. Chọn `o6` nếu `node_count ≥ 24` hoặc `estimated_cnf_size ≥ 1,000,000`.
2. Nếu không, chọn `o19_o6prog` nếu recurrence density `≥ 0.20`, max fanout `≥ 6`, hoặc temporal slack `≥ 500`.
3. Còn lại chọn `o6_prog`.

`o19_o6prog` chạy refinement threshold O19 rồi chuyển sang O6-Prog nếu refinement unresolved/timeout. `o6_prog` và `o6` là hai complete fallback riêng. Temporal prepass chạy trước mọi nhánh. `max_temporal_checks` là số assignment thời gian tối đa được đưa qua spatial check (0 nghĩa là không check assignment nào); `temporal_timeout_seconds` là deadline theo giây được kiểm tra giữa các lượt. Deadline không thể ngắt cứng một lời gọi SAT đang chạy. Khi temporal pass unresolved, fallback khởi động lại toàn bộ `[min_ii,max_ii]`; kết quả temporal-feasible trả về trực tiếp. Kết quả khả thi giữ nguyên `minimum_ii`, `mapping`, `horizon`, `folded_mapping` và chứng cứ RA. `timeout_seconds` là timeout của O6-Prog fallback; O6 compact không hỗ trợ hard wall-clock fallback timeout và API từ chối tham số này thay vì bỏ qua.

### Screening cấu trúc trên cohort được yêu cầu

Đây là một lần đánh giá local feature extractor trên SHA2 `sha11` từ `/private/tmp/stage6-sat-mapit-original/benchmarks/SHA2`, synthetic `long_pres_16` và `scale_24` từ script R8, cùng fixture `high_fanout_40` (40 node, một nguồn nối tới 39 node). Kích thước công thức là proxy WP09. Bốn lượt portfolio mới dùng cùng cấu hình: A1/R4, `max_temporal_checks=2`, `temporal_timeout_seconds=2`, cùng 4×4 toroidal links. High-fanout bị ngắt thủ công sau cửa sổ 30 giây; đây không phải timeout do solver và không suy ra UNSAT.

| Cấu trúc | N/E | Recurrence density | Max fanout | Slack | CNF proxy | Dispatch | Kết quả WP09 local (s) |
|---|---:|---:|---:|---:|---:|---|---|
| `sha11` | 25/33 | 0.182 | 4 | 638 | 2,301,208 | O6 | PROVEN_FEASIBLE, II=8, temporal pass, 0.026 |
| `long_pres_16` | 16/20 | 0.100 | 2 | 93 | 234,580 | O6-Prog | PROVEN_FEASIBLE, II=6, temporal pass, 0.006 |
| `scale_24` | 24/45 | 0.044 | 4 | 74 | 61,581 | O6 | PROVEN_FEASIBLE, II=9, O6 fallback after 2 checks, 1.200 |
| `high_fanout_40` | 40/39 | 0 | 39 | 78 | 33,673 | O6 | SAT solve >30 s; manually interrupted, status unresolved |

Thời gian là một lượt trên workstation local, không phải peak-memory result hay benchmark có lặp. Các lượt thành công trả mapping qua solver validator nội bộ; độc lập `stage6_validator.py` chỉ được chạy trong test A0/A1 nhỏ bên trên. So sánh ngoài lượt WP09: V3 eager trước đó báo `sha11` 0.861 s A1/R4, `long_pres_16` 0.184 s, và `scale_24` 16.369 s; chúng chạy trong campaign/VM khác nên không đối chiếu trực tiếp với wall time mới.

Việc `scale_24` bị đưa tới O6 là guard theo quy mô node; kết quả lịch sử và lượt local đều hoàn tất với eager, nhưng không xác nhận ngưỡng 24 tối ưu. `long_pres_16` giải trong temporal prepass nên chưa đo được hiệu năng fallback O6-Prog. Lượt high-fanout cho thấy quy mô node đơn thuần có thể chọn O6 dù độ fanout cực cao; nút thắt của case này còn cần xử lý. Cần lặp matched cùng phần cứng, giới hạn, allocator và validator trước khi diễn giải ngưỡng là tối ưu hiệu năng.

## WP10 — Nút thắt phân rã thời gian

Temporal decomposition thu hẹp `t_v` trước rồi chạy spatial SAT riêng cho mỗi vector thời gian. Với miền thời gian rộng, master có thể sinh nhiều vector khác nhau nhưng tương đương về độ khó spatial. Mỗi vector bất khả thi cần một spatial solve mới rồi mới thêm no-good; assignment space có thể là tích các miền node. `scale_24` có 24 node, 23 cạnh chuỗi cùng shortcut và recurrence; ngay cả miền mỗi node không quá rộng vẫn cho tích tổ hợp lớn. Bởi vậy `max_temporal_checks` là guard hữu hạn quan trọng, và timeout phải độc lập. Số liệu eager 16.369 s so với CEGAR timeout 90 s trên `scale_24` là bằng chứng rằng cấu trúc bảo toàn/propagation cũng quyết định, không chỉ số node. Chưa có số đếm runtime của temporal master/spatial subproblem cho chính portfolio này; giải thích bottleneck là suy luận từ thuật toán và dữ liệu solver liên quan.

## WP11–12 — RA và encoding compact/incremental

G05 chỉ thêm cut sau khi allocator chứng minh `PROVEN_INFEASIBLE`; cut cục bộ có độ dài tỷ lệ với các placement nguyên nhân, và nếu không dựng được cut sound thì dùng no-good toàn mapping. Đây là lợi thế về tính đúng đắn và có thể giảm số mapping lặp lại. Đối chứng R9/G05 hiện có không kết luận tốc độ: cả hai nhánh trên `5nodes_fanout_1x2_r0` đạt `SEARCH_LIMIT_REACHED`, 244 RA call và 244 cut; runtime lần lượt 0.010491/0.010934 s. O24/static-R0 được xem như baseline RA tĩnh ở đây; không tìm thấy phép đo matched WP08–12 trong tree này để khẳng định lợi thế của nó so với G05. Với áp lực RA thấp, setup/cut processing có thể lớn hơn phần tiết kiệm; với áp lực cao, localized cuts có cơ hội giảm lặp, nhưng phải chứng minh bằng cohort matched.

O17/compact order-channel và incremental SAT có giá trị khi tái dùng cùng một fixed-II formula qua nhiều cut. Reuse giữ learned clauses và tránh nạp lại CNF, trong khi rebuild giảm bộ nhớ solver tích lũy và có thể tốt hơn nếu cut ít. Hàm `solve_same_ii_incremental_vs_rebuild` đã có trong source để so sánh outcome và thời gian; dossier E02 không có timing matched theo ID. `cgra_order_ra_cert_o17_o24_o27.py` có encoding compressed/unary/binary nhưng fallback `_sat` là DPLL đệ quy exponential, nên không phải backend thích hợp cho công thức lớn. Không nên gọi “compact” là bảo đảm memory thấp nếu runtime vẫn giữ cả clause list, solver database hoặc learned clauses.

Kết luận WP11–12 do đó ở mức trade-off thiết kế, không phải thắng-thua thực nghiệm: giữ G05 làm đường RA sound hiện tại, dùng incremental SAT khi nhiều query trên cùng II và theo dõi peak RAM, đồng thời thu thập matched trials trước khi đặt O24/static-R0 hoặc O17 làm mặc định.

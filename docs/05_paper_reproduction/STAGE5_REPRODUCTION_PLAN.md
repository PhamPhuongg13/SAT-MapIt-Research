# Kế hoạch tái lập DATE 2023 sau Stage 5A

**Trạng thái Stage 5A: `PENDING_INDEPENDENT_REVIEW`.** Audit có 44 kết quả tham chiếu đã công bố và 44 cấu hình chạy lại đang `BLOCKED`. Sáu benchmark có ứng viên public từ SAT-MapIt hoặc CCF để tiếp tục xác minh. Năm benchmark còn thiếu graph ứng viên có căn cứ. Hiện chưa có hàng đạt `EXACT_REPRODUCTION` hoặc `EQUIVALENT_REPRODUCTION`. Approval Stage 4 chỉ áp dụng cho minimum-II trong `M_abstract`. [Protocol](PAPER_EXPERIMENTAL_PROTOCOL.md) · [Manifest](benchmark_manifest.json) · [Stage 4](STAGE4_PAPER_COMPATIBILITY.md).

| Nhãn | Điều kiện theo đơn vị kernel × cấu hình × phép đo |
| --- | --- |
| EXACT_REPRODUCTION | Input liên kết với run gốc, revision/config/runner và điều kiện thực nghiệm đủ xác định, witness và kết quả chạy lại độc lập được kiểm tra. Với runtime cần môi trường và phép đo có thể đối chiếu trực tiếp. |
| EQUIVALENT_REPRODUCTION | Graph/loop và protocol được chứng minh tương đương trong phạm vi metric. Sai khác artifact/toolchain được ghi và reviewer xác nhận tác động. Có verified rerun. Có thể đủ cho II nhưng runtime vẫn bị chặn. |
| PARTIAL_REPRODUCTION | Có evidence cho một phần của input, quy trình hoặc metric. Sáu benchmark có ứng viên public trong manifest chỉ đạt mức provenance này. Với Figure 2 chỉ phục dựng được ví dụ minh họa ở phạm vi hình. |
| INDEPENDENT_EVALUATION | Input có lineage khác hoặc chưa nối với DATE và được dùng để kiểm thử riêng. Các mẫu ReverseBits/sqrt và graph tự tạo nếu dùng sau này thuộc nhóm này. |
| BLOCKED | Hiện thiếu chứng cứ, khả năng chạy lại hoặc approval cần thiết. Phân loại riêng tình trạng kết quả paper, input, khả năng rerun và phạm vi phép đo. |

## Việc cần giải quyết trước khi chạy

| Ưu tiên | Hồ sơ cần phục hồi | Điều kiện để gỡ blocker |
| --- | --- | --- |
| 1. Inputs | Cả 11 loop, suite release/commit/variant, file và loop region, flags/extractor version, DFG dùng bởi từng tool, hash và raw metadata. Ưu tiên xin artifact input từ tác giả hoặc run manifests, sau đó đối CCF, Original history, JETC Table 3 và các snapshots public. | Có run-linked source/graph cho từng hàng hoặc chứng minh graph semantics tương đương được reviewer xác nhận. So node/edge count, opcode/operand/data width/predicate, loop-carried distance, latency, typed dependencies, live-in/out/constants, memory order và graph/ID translation. Kiểm tra bijection graph bảo toàn direction, multiplicity và attributes. Nếu baseline thêm routing node, giữ mapping lineage từ graph input trước transform. Ghi bằng chứng tới file/commit cho từng hàng. |
| 2. SAT-MapIt và hardware | Tìm pin của SAT-MapIt DATE, LLVM/opt/Clang, Python/Z3 build+tactic/seed, architecture config thật, IR/OR behavior, read/write order, memory/FU/link constraints, RA failure policy, lệnh chạy và witness mẫu. | Chốt adjacency 4 kích thước từ artifact, số IR=4 và cách đếm OR, preserved dependencies, RA/pass pipeline và tiêu chí final mapping. Ghi phiên bản tương ứng với run, kiểm tra hành vi tại giới hạn II=50 và timeout. |
| 3. Baseline | RAMP và PathSeeker executable/revision chính thức cùng tham số, input format/adapter, architecture, seed/retry, per-trial raw results và phép chọn best SoA/runtime. | Có thể gọi đúng hai thuật toán độc lập, phát hiện họ chọn II gì và run nào cung cấp runtime. 10 lần cho PathSeeker với seed policy có nguồn. Khi chưa phục hồi aggregation, giữ raw baseline trials và ghi mức bất định. Không điền method identity cho các ô published gộp. |
| 4. Measurement | Xác định OS, exact CPU/RAM, subprocess policy, 4000 s scope, clock, các pha trong timing, tính overhead và xử lý timeout. | So sánh runtime trực tiếp khi có bằng chứng môi trường/measurement tương thích. Nếu khác host hoặc software stack, báo runtime observed với host/toolchain của nó và mô tả giới hạn. Báo timeout/cap là censored status, không thay bằng một II hay successful time. |
| 5. Independent review | Đưa 7 file, hash nguồn, 44-row CSV, candidate graph pins, gaps và blocked scope cho reviewer. Yêu cầu họ đối chiếu riêng Figure 6, Tables I–IV, compute deltas, kiểm re-pin và đánh giá eligibility từng row. | Chỉ tiếp tục phần Stage 5B được duyệt sau khi có kết quả **APPROVED** độc lập. Nếu reviewer chỉ approve audit khi còn blocker, giữ từng cấu hình blocked tới khi có đủ evidence cho cấu hình đó. |

## Trình tự sau approval

1. Pin input và binary/toolchain cho từng hàng đủ điều kiện. Lưu raw graph và graph digest, source diff/hàm/line, tool config, adjacency matrix, compiler pipeline và provenance. Rebuild hoặc re-extract chỉ khi đã có phê duyệt và lưu intermediate data trước khi wrapper xóa.
2. Dry run có giới hạn với một hàng đủ điều kiện để xác minh CLI, termination, proof semantics, cách xuất witness, thời gian từng phase và raw logs. Nếu mới có CCF demo hoặc public Lite có thể smoke test sau approval theo scope độc lập. Một checksum file giống nhau và phép đối chiếu cùng tên đều chưa chứng minh đúng input DATE.
3. Chạy từng mapper với cơ chế routing/RA và constraints thuộc protocol đã xác minh. Kiểm placement, resource, timing và period, dependence và routing, clobber/register occupancy và khả năng thực thi theo model. Lưu II candidate, II đã kiểm, output status, lý do dừng, timings, validation report và witness có digest. Đánh dấu thiếu evidence nếu tool chỉ báo SAT/exit 0.
4. Giữ [CSV published](PAPER_REFERENCE_RESULTS.csv) làm nguồn nguyên gốc. Reproduced baseline results lưu theo từng phương pháp và seed. Kết quả Research lưu theo commit Stage 4, `M_abstract` và scope đã kiểm chứng. Chỉ tạo series gộp mới nếu phục hồi được selection/aggregation rule của DATE; giữ raw attempts để kiểm lại. Một witness và cận dưới đã chứng minh theo Stage 4 có thể xác nhận minimum trong contract của Stage 4, không thay được kết quả author pipeline.
5. Kết luận theo từng hàng và metric. Ghi bằng chứng đạt exact/equivalent hay lý do vẫn partial/blocked. Dataset có case độc lập nên bảng kết luận DATE chỉ chứa case đã qua provenance gate.

Stage 5A dừng ở đọc paper, so byte/tệp/commit, kiểm source và chép/kiểm dữ liệu công bố. Không có kết quả benchmark mới, thay đổi solver, merge branch hay phê duyệt tự động. [Baseline audit](BASELINE_REPRODUCTION_AUDIT.md).

## Kiểm tra hồ sơ Stage 5A

Đã đối chiếu 44 khóa kernel × kiến trúc giữa CSV và manifest, 88 quan sát hai series của Figure 6, 44 phép trừ Δ, và trạng thái các ô timeout/II limit. Đã kiểm lại 59 tệp DFG Original/Lite, 14 tệp C/LLVM IR ở hai pin, 24 tệp raw DFG của CCF v1.00, và các liên kết tệp nội bộ. Đây là kiểm tra dữ liệu và provenance. Việc build toolchain, xác minh mapping của một run DATE và independent review vẫn chưa diễn ra trong Stage 5A.

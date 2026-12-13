# Giao thức thực nghiệm SAT-MapIt tại DATE 2023

Nguồn chuẩn là Tirelli, Ferretti và Pozzi, DOI 10.23919/DATE56975.2023.10137123. Số trang dưới đây đếm từ trang đầu của PDF proceedings sáu trang, SHA-256 `d2d5f4146043e6a23d519257627d769e1dee18eee09e47f9a58646468890bebd`. PDF có sẵn trong checkout và README nghiên cứu thuộc bài ACM JETC 2024, DOI 10.1145/3663675. Bài 2024 giúp tìm artifact nhưng các bảng, thông số và kết quả DATE ở đây lấy từ bản proceedings. [DATE 2023](https://past.date-conference.com/proceedings-archive/2023/DATA/165.pdf) · [Hồ sơ DOI của USI](https://search.usi.ch/it/pubblicazioni/67631) · [Bản mở rộng 2024](https://arxiv.org/html/2402.12834v2).

## Thiết kế thí nghiệm

| Hạng mục | Thông tin xác minh được | Phần còn thiếu để chạy lại |
| --- | --- | --- |
| Input | Loop kernel từ MiBench và Rodinia. Figure 6 và Tables I–IV có 11 nhãn: `sha`, `gsm`, `patricia`, `bitcount`, `backprop`, `nw`, `srand`, `hotspot`, `sha2`, `basicmath`, `stringsearch`. Tổng cộng 44 cặp kernel × array. DATE pp. 4–6 §V. | Phiên bản suite, file/hàm/đoạn loop, dữ liệu profiling, biến thể CPU/GPU, DFG từng hàng và hash. [Ma trận provenance](BENCHMARK_PROVENANCE_MATRIX.md) ghi manh mối 2024 riêng. |
| Frontend được DATE mô tả | Chỉ định loop bằng pragma thủ công, C → LLVM IR → DFG qua LLVM pass riêng. Node là instruction, cạnh là dependency có hướng, back-edge biểu diễn loop-carried dependency. DATE p. 2 §III.A, p. 3 §IV.A. | Compiler build và target, pass revision/flags, instruction selection đã bật hay tắt, tập node và edge dùng cho mỗi mapper, latency/operand/predicate và memory dependence từng cạnh. |
| CGRA | 2×2, 3×3, 4×4, 5×5. Bốn local registers/PE. §V gọi là mesh với bốn láng giềng gần nhất và dẫn Figure 1. Sơ đồ 3×3 vẽ dây xanh nối hai đầu hàng/cột, phù hợp với wrap-around ở cả hai trục. Original thời kỳ DATE, Original hiện hành và Lite đều mã hóa wrap theo cross-check tĩnh. | Adjacency dump của chính run, xử lý link trùng cùng neighbor trên 2×2, data memory/bus/port, số load/store cùng thời điểm, ISA/FU/latency, quy tắc read/write và fan-out của OR. Figure 1 minh họa ALU, local storage, instruction/data memory; chi tiết trên không được lượng hóa. |
| Phương pháp | SAT-MapIt dùng Z3, đối chiếu RAMP [13] và PathSeeker [15] qua mã do các tác giả baseline công bố. PathSeeker được lặp 10 lần mỗi thí nghiệm vì có randomization. DATE pp. 4, 6 §V. | Commit và lệnh mỗi tool, Z3/Python/compiler version, seed, tactic, threads, retry budget và các cờ SAT; quan hệ giữa run thắng II và runtime in bảng, tie-break và cách lấy mẫu/tổng hợp 10 run. |
| Host và metric | Intel Core i7 6 nhân 2.6 GHz. Metric chính là II tính theo chu kỳ của kernel, càng nhỏ càng tốt. Metric thứ hai là mapping time tính bằng giây. Fig. 6 vẽ kết quả SoA tốt nhất của hai phương pháp, Tables I–IV in cột gộp [13]/[15], SAT-MapIt và Δ. DATE pp. 5–6 §V. | CPU SKU, OS/RAM/toolchain, clock loại nào, timing bao gồm những pha nào (build/extraction, SAT, RA, I/O), số lần đo của SAT-MapIt/RAMP, raw logs. Không có metric latency/energy phần cứng trong §V. |
| Dừng | Figure 6 p. 5: dấu đỏ = vượt cửa sổ 4000 s, dấu đen = dừng khi đạt II hiện tại 50 và vẫn chưa tìm được nghiệm. Một kết quả mapping hợp lệ được mô tả sau RA tại §IV.A/D. | Scope và cách áp timeout, kiểm tra II=50 inclusive hay trước solve, kill/cleanup, retry/same-II trên RA failure và UNKNOWN, cách cắt 10 trial của PathSeeker. Dấu đen và timeout đều thiếu witness, không chứng minh global infeasibility. |

[DATE p. 1 Fig. 1](https://past.date-conference.com/proceedings-archive/2023/DATA/165.pdf#page=1) · [DATE pp. 4–6 §V, Fig. 6, Tables I–IV](https://past.date-conference.com/proceedings-archive/2023/DATA/165.pdf#page=4) · [Original 2023 `isNeighbor`](https://github.com/CristianTirelli/SAT-MapIt/blob/4c2b09452f6cfccd708449da9a2630a39fd32833/Mapper/mapper.py#L660-L686).

## Mapping, vòng đời dữ liệu và RA

- §III.B và §IV.B, pp. 2–3. ASAP/ALAP và MS theo thời gian, fold MS theo II tạo KMS với nhãn iteration. Prologue/epilogue chạy một lần, kernel lặp với chu kỳ II. DATE không ghi công thức ResMII/RecMII hoặc II khởi tạo thực nghiệm. Bản mở rộng 2024 §4.1 có công thức, còn Original 2023 `mapper.py:61–80` dùng số node/PE và path delay trên SCC.
- §IV.C, pp. 3–4, Eqs. (1)–(5). C1 yêu cầu đúng một vị trí cho mỗi node. C2 yêu cầu tối đa một operation mỗi PE/cycle modulo. C3 yêu cầu cùng PE hoặc neighbor, chênh nhãn KMS tối đa một và thứ tự cycle theo Eq. (3). Eq. (4) mô tả nhánh dựa vào thanh ghi và Eq. (5) bảo vệ giá trị ở output register khỏi ghi đè trước consumer. Văn bản chưa cho contract opcode/latency hoặc tổng quát hóa dependence distance. Ký hiệu ghép cặp ở Eqs. (1)–(2) và cách diễn đạt neighbor/internal register cần đối chiếu implementation trước khi biến thành một spec thực thi.
- §IV.A và Fig. 3, p. 3. SAT trả candidate. RA phải thành công để trả mapping cuối. Fig. 3 mô tả tăng II khi UNSAT hoặc coloring của model thất bại. §IV.D, p. 4 mô tả interference graph riêng cho mỗi PE, coloring dựa trên SSA [19] và split live intervals qua load/store nếu coloring thất bại. Paper không chỉ rõ nhánh nào đã được dùng trong 44 run, có retry model cùng II hay có thực hiện spill, và thời gian đo có gồm RA hay không. Giữ cả hai mô tả; một kết quả SAT trước RA chỉ xác nhận candidate. DATE §VI nêu mục tiêu minimum; số liệu §V chỉ báo II đã tìm được trong điều kiện run.
- §V p. 6 ghi SAT-MapIt thiếu routing strategy. Với `sha` 5×5, SoA thêm routing node và đạt II 2, SAT-MapIt đạt II 3. Lợi thế này thuộc thiết kế phép so sánh gốc. Tính thời gian/II với cùng input ban đầu và giữ routing được công bố của từng mapper.

[DATE pp. 2–4](https://past.date-conference.com/proceedings-archive/2023/DATA/165.pdf#page=2) · [DATE p. 6](https://past.date-conference.com/proceedings-archive/2023/DATA/165.pdf#page=6) · [Original 2023 lower bound code](https://github.com/CristianTirelli/SAT-MapIt/blob/4c2b09452f6cfccd708449da9a2630a39fd32833/Mapper/mapper.py#L61-L80) · [Hack et al., ref. 19](https://doi.org/10.1007/11688839_20).

## Đọc từng figure và table

| Vị trí | Nội dung |
| --- | --- |
| Fig. 1, p. 1 | Sơ đồ kiến trúc 3×3, dây dữ liệu/lệnh và links trực tiếp, có đường vòng green trên hàng/cột. |
| Fig. 2, p. 2 | Ví dụ DFG 11 node, 10 cạnh xuôi và 4 back-edge đỏ đọc từ hình. Lịch có iteration thứ hai dịch 3 chu kỳ; prologue, kernel 3 cycle, epilogue ở Fig. 2b và placement 2×2 ở 2c. Đây là ví dụ phương pháp. |
| Fig. 3, p. 3 | DFG → SAT → RA → final mapping, hai vòng tăng II tương ứng điểm fail. |
| Fig. 4, p. 3 | Các nhóm ASAP cho cycle 0–4 lần lượt `1 2 3 4 / 5 7 10 / 6 11 / 8 / 9`. ALAP `3 / 4 5 / 1 6 7 / 2 8 10 / 9 11`. MS `1 2 3 4 / 1 2 4 5 7 10 / 1 2 6 7 10 11 / 2 8 10 11 / 9 11`. |
| Fig. 5, p. 3 | KMS có hai iteration ở II=3 và ba phase. Hàng xanh dương gồm `1 2 6 7 10 11 / 2 8 10 11 / 9 11` (it=0); xanh lá gồm `∅ / 1 2 3 4 / 1 2 4 5 6 10` (it=1). Panel in `6₁` ở phase 2 dù hàng MS tương ứng có node 7. Giữ sai khác khi trích dẫn hình. |
| Fig. 6, p. 5 | Toàn bộ 44 cặp II và trạng thái trong [CSV](PAPER_REFERENCE_RESULTS.csv). Cột `soa_ii` đọc cột xanh lá, `sat_mapit_ii` xanh dương. Giá trị nguyên xác nhận qua chiều cao cột theo grid và đối chiếu trực quan. Ô II trống khi có dấu đỏ hoặc đen. |
| Tables I–IV, p. 5 | Toàn bộ thời gian và Δ in tại đây nằm trong cùng CSV, theo thứ tự 2×2 đến 5×5. Giữ nguyên 4000 ở ô bảng, diễn giải là timeout khi Fig. 6 có dấu đỏ. Thời gian có thể được báo ở một lần dừng do II=50, ví dụ SoA `sha` 2×2 in 41.01 s. Δ là SAT-MapIt trừ SoA. |

[Figures 1–5](https://past.date-conference.com/proceedings-archive/2023/DATA/165.pdf#page=1) · [Figure 6 và Tables I–IV](https://past.date-conference.com/proceedings-archive/2023/DATA/165.pdf#page=5).

Đếm từ Fig. 6 cho 15 trường hợp II thấp hơn khi cả hai có mapping, 6 trường hợp chỉ SAT-MapIt có mapping, 21 bằng II, 1 cao hơn (`sha` 5×5), 1 cả hai timeout (`hotspot` 2×2). Tổng 21/44 giải thích tỷ lệ 47.72% được in ở abstract và §VI. Ở 2×2, Fig. 6 có ba dấu đen SoA (`sha`, `patricia`, `backprop`) và thêm timeout SoA `sha2` mà SAT-MapIt ánh xạ được. Văn bản §V chỉ nêu `patricia` và `backprop` khi nói về hai trường hợp thiếu mapping. CSV giữ quan sát từ figure. [DATE pp. 5–6](https://past.date-conference.com/proceedings-archive/2023/DATA/165.pdf#page=5).

§V p. 6 báo 26 trường hợp lâu hơn, trung bình 15.28 s (SD 34.97) và 18 trường hợp nhanh hơn, trung bình 962.24 s (SD 1438.78). Tables I–IV cho 25 Δ dương, 18 âm, một bằng 0 tại double timeout. Gộp ô bằng 0 vào nhóm không âm cho 26, mean 15.2846 và sample SD 34.9785. 18 Δ âm có mean độ lớn 962.2633 và sample SD 1438.7698. Số tổng hợp trong văn bản và phép tính từ các ô làm tròn được lưu với nguồn riêng. Các chênh lệch chứa timeout là phép trừ giá trị in, không phải thời gian để cả hai tìm được nghiệm. [DATE Tables I–IV và §V](https://past.date-conference.com/proceedings-archive/2023/DATA/165.pdf#page=5).

## Nguồn gốc DFG so sánh và phạm vi đo mới

Mô tả frontend ở §III/IV của DATE áp dụng cho thiết kế toolchain. Đối với phép so sánh mapper trong bài mở rộng, JETC §5 xác định RAMP trích từng loop, §5.1 xác nhận các tool dùng cùng DFG và §7.1 xác nhận graph cho OpenEdgeCGRA đã được tạo lại. Luận án Table 3.2 và Fig. 3.9 bổ sung kích thước cả 11 graph và dấu vết hai cạnh của sha. Bằng chứng tái sử dụng 44 bộ kết quả nằm trong gói TeX của tác giả. Vẫn thiếu bản ghi nối từng input/run với DATE. [Nguồn, hình và phép so số liệu](ADDITIONAL_SOURCE_EVIDENCE.md) · [Đường trích CCF](BENCHMARK_RECOVERY_STRATEGY.md).

JETC §4.3 báo backprop 3×3, 4×4 và 5×5 gặp coloring failure; phương pháp tăng II và bỏ qua graph splitting. Luận án mô tả retry cùng II với giới hạn số lần. Khi cần tái lập chính sách DATE, phải lấy revision/driver/trace để phân giải khác biệt giữa mô tả và mã công khai. [So sánh RA theo nguồn](STAGE4_PAPER_COMPATIBILITY.md).

Product Owner đã chấp thuận VM Google Cloud hiện có cho cả hai nhóm chạy mới. Cột runtime DATE luôn thuộc host lịch sử. Trong CSV, các trường jetc_t4_* là trích dẫn để kiểm nguồn gốc bảng. [Protocol đo chung, giới hạn tài nguyên và cách xử lý timeout](STAGE5_REPRODUCTION_PLAN.md#phép-đo-đối-chứng-trên-vm-chung).

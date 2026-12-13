# Phục hồi 11 DFG dùng cho so sánh mapper

**Trạng thái: BLOCKED cho cả 44 cấu hình DATE.** Ưu tiên archive RAMP trước khi qua routing, cùng bảng nối nhãn paper với các file. Phép đo và checksums hiện có chỉ áp dụng các tệp công khai trong [manifest](benchmark_manifest.json). Việc tìm kiếm ở Stage 5A chỉ đọc source, lịch sử và dữ liệu công bố.

## Đường trích xuất cần khôi phục

| Điểm kiểm | CCF v1.00 | CCF v2.0 |
| --- | --- | --- |
| Compiler và selector | CCF LLVM/Clang 5.0. Wrapper cgracc dùng ARMv7a Linux EABI và O3. Các dòng build thư viện CGRA có cờ riêng. Kiểm pragma CGRA và IR metadata llvm.loop.CGRA.enable/disable trước khi xác định loop được chọn. | LLVM 13, cgracc dùng ARMv7a, O3, force-vector-width=1, no-unroll. Cùng họ loop metadata. Ghi target, flags từng translation unit, vị trí pragma, IR trước/sau tối ưu. |
| Pass và output | opt.sh chạy strip-debug/O3 rồi LLVMDDGGen.so với -DDGGen. DDGGen ghi CGRAExec/L*/loopN, live-in, live-out và loop_iterations. Sau đó có InvokeCGRA/CGRAGen. map.sh chuyển cặp node/edge vào RAMP, kèm X/Y/R. | opt.sh chạy loop-simplify, strip-debug, O3, force-vector-width=1 và legacy PM với LLVMCondDDGGen.so/-CondDDGGen, tiếp đó CGRAGen. CondDDGGen còn xuất Control_Node. Giữ graph trước khi mapping thay đổi DFG. |
| Thông tin lịch sử còn thiếu | DAC 2018 và PathSeeker DATE 2022 mô tả CCF LLVM 4.0. | Ngày công bố tag v2 muộn hơn DATE 2023. Không suy ra bản private trước đó hay một tag bất kỳ chính là bản nhóm SAT-MapIt dùng. |

[V1 wrapper](https://github.com/MPSLab-ASU/ccf/blob/1dd8772d88d867b6051226ed273f4109da41099f/scripts/CGRALib/cgracc) · [V1 opt](https://github.com/MPSLab-ASU/ccf/blob/1dd8772d88d867b6051226ed273f4109da41099f/scripts/opt.sh) · [V1 pass, output tại L2508–2623](https://github.com/MPSLab-ASU/ccf/blob/1dd8772d88d867b6051226ed273f4109da41099f/llvm/lib/Transforms/DDGGen/DDGGen.cpp#L2508) · [V2 wrapper](https://github.com/MPSLab-ASU/ccf/blob/866785044bd915e4c1d5dce3d601fbe3886bd4e8/scripts/CGRALib/cgracc) · [V2 opt](https://github.com/MPSLab-ASU/ccf/blob/866785044bd915e4c1d5dce3d601fbe3886bd4e8/scripts/opt.sh) · [V2 pass, output tại L5197–5366](https://github.com/MPSLab-ASU/ccf/blob/866785044bd915e4c1d5dce3d601fbe3886bd4e8/llvm-project/llvm/lib/Transforms/CondDDGGen/CondDDGGen.cpp#L5197).

## Hành động theo kernel

Mục tiêu N/E/LOC lấy từ JETC Table 3 và luận án Table 3.2. Tên file trong các mirror là vị trí để khoanh vùng tìm kiếm. Muốn xác định selector phải có phiên bản suite, source đã đánh dấu hoặc IR và liên hệ tới run công bố. [Bảng tác giả](https://arxiv.org/html/2402.12834v2#S5.T3) · [MiBench trong cây CCF](https://github.com/MPSLab-ASU/ccf/tree/1dd8772d88d867b6051226ed273f4109da41099f/llvm/projects/test-suite/MultiSource/Benchmarks/MiBench) · [Các variant OpenMP trong mirror Rodinia](https://github.com/yuhc/gpu-rodinia/tree/9c10d3ea16ddba2ba057cc3951a9efc4c2cc18a4/openmp) · [PathSeeker Figs. 3–4](https://mpslab-asu.github.io/publications/papers/Balasubramanian2022DATE.pdf#page=5).

| Khóa DATE | N/E/LOC | Bước phục hồi cụ thể và căn cứ phân biệt |
| --- | --- | --- |
| sha | 30/33/1 | Yêu cầu cặp RAMP mang alias sha1, graph trước khi thêm node 46 và ID map tới Fig. 3.9. Xác nhận hai cạnh minh họa 23→0, 12→13 và toàn bộ 33 cạnh. Đối security-sha/sha.c với vòng mở rộng W trong Original 25/29. |
| gsm | 20/24/3 | Xác định hàm và loop đánh dấu trong telecomm-gsm. Hỏi về loop36/116 và loop6/501 trong CCF v2, cả hai lớn hơn mục tiêu. Original gsm1 là 14/20. Cần IR và output RAMP của chính loop có ba LOC. |
| patricia | 42/46/3 | So source network-patricia/patricia.c và patricia_test.c. Yêu cầu crosswalk giữa patricia1/2 của PathSeeker và loop8/75 fixture CCF. Sau loại constants fixture có 42 node nhưng 53 edge, trong đó 44 TRU, 5 LRE, 4 PRE. Cần quy ước edge thật và graph 46 cạnh. Giữ cả predicate và address/data edges trong dữ liệu gốc. |
| bitcount | 26/29/1 | Tra workbook MiBench Loops, sheet bitcount có các hàng Yes 8, 9, 22, 23, rồi xác định variant, input và inlining thực tế. Yêu cầu lựa chọn giữa loop bitcnt_1.c và call-site ở bitcnts.c. Đối cả 10 cặp tagged, loop64 đã xóa, và mẫu SAT-MapIt 6/7. Hai cặp lọc được 26/32. |
| backprop | 35/39/1 | Hỏi variant Rodinia, backprop1 hay backprop2 hoặc loop khác. Đối hàm được chọn trong backprop.c/backprop_kernel.c với IR đã mark. Xin ba RA traces có pre-RA placement, II và coloring fail cho 3×3, 4×4, 5×5, cùng graph dùng cho cả bốn array. |
| nw | 16/16/1 | Xin kernel/phase Needleman–Wunsch và selector của vòng trong, phân biệt các pha trong needle.cpp và variant CPU/GPU. So stencil, operand order, loop-carried edge theo IR. 16/16 cũng là kích thước stringsearch nên count không phân biệt được hai graph. |
| srand | 22/22/3 | Xin tác giả xác nhận alias srand/srad, phiên bản SRAD và stage giải tích nào. Đối srad_v1/main.c và srad_v2/srad.cpp với srad1/2 trong PathSeeker Fig. 3. Giữ nhãn nguyên văn từng nguồn cho đến khi có câu trả lời. |
| hotspot | 67/76/8 | Xin loop thermal stencil, phân biệt update trong miền với tính biên, xác định phiên bản 2D/khác và timestep/inner-loop selector. So hotspot_openmp.cpp với IR đánh dấu. Xin graph 2×2 timeout và xác nhận có tái dùng cho phép thử timeout theo từng II của §5.5. Tách log hai thí nghiệm. |
| sha2 | 26/28/1 | Xin cặp selector riêng của hai nhãn sha/sha2 trong MiBench và raw graph tương ứng. So loop ứng viên trong SHA2/sha.c (tên hàm sha1), graph 25/33 và phiên bản đã đổi tháng 8/2023. Không suy từ tên thuật toán. |
| basicmath | 19/20/6 | Workbook sheet basicmath #13 chọn isqrt.c dòng 52. Xin xác nhận/loại usqrt và L1/L2 loop32; hỏi danh mục cạnh được đếm trong 19/20. Hai fixture đạt 19/24 sau lọc. Đối constants, live-ins và cạnh điều kiện bằng ID map; giữ Lite sqrt ngoài tập DATE. |
| stringsearch | 16/16/2 | Xin tên search routine và variant stringsearch1/2 của PathSeeker nếu có liên hệ. Đối bốn source trong office-stringsearch, legacy 15/17, native smoke 14 instruction nodes và graph hardware JETC Table 6 (16/18). Xác minh compare/branch và loop-carried state trên raw RAMP pair. |

## Tiêu chí tiếp nhận

1. Với mỗi delivery, lưu URI, revision, license/quyền chia sẻ, package và SHA-256 từng file; yêu cầu tác giả chỉ ra chính xác hàng, paper và giai đoạn graph. Nếu chỉ có source, sau approval mới chạy extraction với chính selector, pass, target, flags và dependency versions của tác giả. Lưu IR, metadata, graph pre-route và adapter cho cả ba mapper.
2. Nếu byte khác, đối chiếu multigraph có hướng bằng song ánh node. Bảo toàn opcode/width/latency, constants và giá trị, tính live-in/out, multiplicity, operand position, predicate/control, load/store address-data, memory order và iteration distance. Ghi mapping ID, tập cạnh đã đối chiếu, quy tắc cho mỗi biến đổi và lý do bảo toàn semantics. So số node/edge chỉ là bước sàng lọc. Hình sha thiếu phần lớn danh sách cạnh nên tự nó không cho phép kiểm đẳng cấu.
3. Với graph route thêm, lưu input chung cùng trace biến đổi của từng mapper. Cho từng (kernel, architecture, metric), gắn config thật, revision và witness validation. Chỉ đề nghị reviewer đổi eligibility ở hàng đủ bằng chứng. Nếu thiếu graph đối chứng thì trạng thái kiểm đẳng cấu là **chưa thực hiện được**. Tái tạo một DFG có cùng kích thước không cung cấp phần bằng chứng còn thiếu.

Nếu nhóm SAT-MapIt chỉ còn graph mà thiếu mapper, cần hỏi Balasubramanian và Shrivastava về tên binary/pass, revision CCF, lệnh gọi và cấu hình randomization của bản họ đã chia sẻ. Dùng [dấu vết CCF/COMSAT](BASELINE_REPRODUCTION_AUDIT.md#pathseeker-15) để hỏi về mối liên hệ với FalconIMS. Giữ trạng thái BLOCKED cho đến khi có bằng chứng về entry point.

## Bản nháp xin artifact từ tác giả (chưa gửi)

Dear SAT-MapIt authors,

We are auditing the 11-loop comparison in DATE 2023 Fig. 6 and Tables I–IV. JETC §§5 and 7.1 identify the shared RAMP-generated DFGs. Could you share the original pre-routing node/edge files and metadata, or the marked source/IR with suite revisions, loop selectors, CCF/LLVM commit, flags and extraction command? A small manifest mapping each paper label to its files would help, especially for sha/sha2 and srand/srad.

Were the DATE and JETC comparison tables derived from the same saved runs and input graphs? If available, we would appreciate the mapper input adapters, SAT-MapIt, RAMP and PathSeeker revisions or binaries, architecture/RA configuration, backprop coloring traces, and driver or logs specifying seeds, retries, timing boundaries and selection of the combined SoA results. A partial archive or a pointer to its maintainer would also help. Please indicate which files we may redistribute.

Thank you.

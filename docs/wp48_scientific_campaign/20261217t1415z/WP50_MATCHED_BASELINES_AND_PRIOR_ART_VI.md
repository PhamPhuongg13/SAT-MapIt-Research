# WP50 — So sánh baseline và prior-art (pilot matched)

**Nhánh/base:** `mr/wp50-baselines` / `6bf3ffa1e502de16b8f096087a986f30c27d8710`

**Ngày chạy:** 17-12-2026, máy cục bộ macOS arm64, Python 3.15.2

**Phạm vi:** đối chiếu code gốc SAT-MapIt, SAT-MapIt-Lite, MonoMap và các baseline WP42; chạy một pilot trên bảy DFG author cung cấp. Đây là tổng quan có nguồn, không phải kết luận pháp lý về novelty.

## Kết luận và cách đọc số liệu

- Chỉ bốn biến thể trong repo được chạy dưới cùng một cấu hình `M_abstract`: `o6`, `o6_sb_twin`, `dir_g_lite_v2`, `dir_g_lite_v2_nostab`. Runner đặt tên contract là `A1`; trong repo, A1 là `M_abstract` cộng allocator đăng ký hữu hạn. Cấu hình: torus 4×4, 10 register/PE, II tối đa 12, 8 giây wall timeout/worker, 2 giây mỗi lần RA, một lượt/ca. Các trial được validate độc lập; đây là pilot trên laptop, không phải benchmark đánh giá hiệu năng có kiểm soát.
- Bảy lượt chạy SAT-MapIt Original đã hoàn tất trong cùng giới hạn ngoài 8 giây. Chúng được ghi `NOT_COMPARABLE`: Original đọc thêm opcode/predicate/constants/live-in/out và tạo assembly/PC, prologue/epilogue cùng register assignment theo ISA. Cùng tên DFG và kích cỡ torus không làm cho hai semantics trở nên tương đương `M_abstract`.
- `src/cgra_original.py` **không tương đương** với checkout upstream: đây là mã CNF minh họa edge-only dùng PySAT/Glucose3, không có parser LLVM author, thông tin opcode/ISA, code generation hay allocator vật lý. Không sử dụng file này thay thế Original.
- Các số II trong pilot của repo là II mà solver báo có witness, đã được validator độc lập chấp nhận; artifact ghi `PROVEN_FEASIBLE` và `independently_certified_minimum_ii=null`. Vì vậy bảng dưới gọi là **II khả thi đã xác minh**, không khẳng định đây là optimum độc lập tái chứng nhận. Định lý minimum-II trong spec repo áp dụng khi toàn bộ các II thấp hơn đã kết thúc với chứng minh UNSAT, không UNKNOWN/timeout.
- Kết quả paper được để riêng trong phần “Số paper báo cáo”; chúng không được nhập vào JSON pilot. Chẳng hạn 47.72% của SAT-MapIt và speedup MonoMap là số tác giả công bố, không phải số WP50 tái tạo.

## Ma trận 12 trục

Ký hiệu **NOT_COMPARABLE**: formulation/semantics không có ánh xạ chứng minh sang `M_abstract` WP50. **BLOCKED**: nguồn không xác định đủ chi tiết để khẳng định. “Không thấy license” chỉ ghi nhận trạng thái quan sát repository, không đưa ra diễn giải pháp lý.

| Trục | SAT-MapIt Original upstream | SAT-MapIt-Lite | MonoMap / Mono-MapIt | WP42 O6 | WP42 O6 + SB-Twin | WP42 G-Lite v2 |
|---|---|---|---|---|---|---|
| **1. Công thức chính xác** | KMS sinh các literal `(node, PE, cycle, iteration)`; Z3 ràng buộc exactly-one, capacity/one-op-per-PE-slot, dependency/timing/connectivity và preservation; sau đó allocator kiểm tra. Tác giả mô tả SAT cho mapping tại II cố định, tăng II tới khi tìm thấy. | Cùng họ KMS/Z3, tối giản từ upstream; README nói rõ không tạo assembly và không làm RA. Không có bằng chứng đã sửa công thức để thành `M_abstract`. | Hai pha: SMT chọn lịch thời gian với modulo/capacity/connectivity đủ để bảo đảm spatial feasibility; tìm phép monomorphism để gán lên MRRG ở pha không gian. Có chứng minh tồn tại spatial solution theo điều kiện paper. | CNF compact C1/C2/C3, threshold-based preservation của O6, kiểm tra RA `M_abstract` qua allocator có kiểm chứng; mã nguồn tại [`src/cgra_compact_o456.py`](../../../src/cgra_compact_o456.py), [`src/cgra_min_ii_verified.py`](../../../src/cgra_min_ii_verified.py). | O6 cộng lex ordering để chọn đại diện cho nhóm structural twins với placement domain tương ứng; ladder/prefix encoding. Xem [`src/cgra_symmetry_breaking.py`](../../../src/cgra_symmetry_breaking.py). | Fast path pure-star + bound/matching producer-local và fallback O6/SB; đây là cấu hình nội bộ WP42, không phải baseline literature. Xem [`src/cgra_direction_g_selective.py`](../../../src/cgra_direction_g_selective.py). |
| **2. Ngữ nghĩa mô hình** | Semantics mapper đi tới compiler/physical ISA: tên op, predicate, constants, live-in/out và quy tắc branch ảnh hưởng đầu ra; assembly/PC được sinh. **NOT_COMPARABLE** với abstract edge-only `M_abstract` nếu chưa có refinement proof. | Mapping không có assembly/RA theo README; vẫn là KMS graph mapper, không phải chứng nhận của `M_abstract` có hữu hạn IR. **NOT_COMPARABLE** với full A1. | Lịch/khả thi bám architecture connectivity và register visibility giả thiết; paper nhắm CGRA mà neighbor PE đọc được internal registers của nhau. Không chứng minh đồng nhất với `M_abstract` WP50. **NOT_COMPARABLE**. | `M_abstract`: op latency 1, PE đồng nhất/capacity 1, dependency distance nguyên, cạnh PE có hướng/tĩnh, direct neighbor hoặc cùng PE, finite IR và OR/preservation contract. | Như O6; symmetry breaking chỉ hợp lệ nếu hoán vị node giữ nguyên toàn bộ semantics của model/allocator. | Như O6 cho exact fallback; bound và fast path chỉ áp dụng đúng lớp/điều kiện được cài đặt. Kết quả không tự mở rộng ra physical ISA. |
| **3. Biểu diễn DFG** | LLVM pass xuất node/edge cùng opcode/name, operands/predicate, constants, live-in/out; benchmark bundle có các tệp author. DFG có nhiều thuộc tính không hiện diện trong `M_abstract`. | Đọc bộ tệp từ flow SAT-MapIt; solver cốt lõi làm việc với node/edge/KMS, output chỉ mapping/schedule. | DFG của innermost loops lấy qua LLVM; paper dùng MiBench/Rodinia, lọc loop có function call hoặc conditional. KMS phục vụ time search, rồi graph trên MRRG. | `nodes` phân biệt, `edges=(u,v,d)`, danh sách PE và adjacency; node semantics không có opcode color trong contract. | Cùng đầu vào O6; phát hiện structural twins trên edge signature và đòi miền placement trùng. | Cùng DFG edge/distance; nhận dạng lớp fanout/pure-star với preconditions riêng. |
| **4. Topology CGRA** | `Mapper.isNeighbor` của checkout hỗ trợ self và wrap theo hai trục; đặt 4×4 tạo torus. Paper DATE so sánh mesh 2×2–5×5. | README: mặc định 4×4; topology đổi bằng sửa `isNeighbor`; không khóa torus phổ quát. | Các kích cỡ paper: 2×2, 5×5, 10×10, 20×20; kiến trúc được giả định neighbor-register access. | Topology bất kỳ là adjacency có hướng/tĩnh; pilot dùng 4×4 torus. | Như O6. | Như O6; bound dùng adjacency được chuyển vào. |
| **5. Ràng buộc register** | Physical local register file/graph coloring, 10 registers trong cấu hình main upstream; README lưu ý xử lý failure RA chưa hoàn tất và cần kiểm tra thủ công. | Không làm RA; số register không bị ràng buộc trong Lite. Vì thế II có thể không chạy được trên register file cố định. | Paper cho phép PE lân cận đọc register nội bộ; không có bằng chứng tương đương finite-IR allocator `M_abstract`. **NOT_COMPARABLE** khi so register-limited result. | Hữu hạn IR đồng nhất mỗi PE và allocator đã validate theo `M_abstract`; pilot R=10. | Như O6 và RA vẫn chạy sau mapping. | Như O6 và RA vẫn chạy sau mapping/fallback. |
| **6. Kiến trúc routing** | Không chèn routing node/multi-hop đầy đủ; phụ thuộc direct neighbor và preservation/đọc register, assembly có lệnh route riêng. Bản DATE nêu rõ giới hạn không áp dụng routing strategy. | Giống họ mapper gốc, chỉ bỏ assembly và allocator; không được suy ra router tổng quát. | Không gian temporal có connectivity constraints; không gian spatial là monomorphism trên MRRG. Giả thiết neighbor có thể đọc internal registers; không phải cùng route semantics WP50. | Chỉ direct edge topology hoặc same-PE internal storage trong contract; không route multi-hop/route-node, không prologue/epilogue. | Như O6. | Như O6. |
| **7. Định nghĩa minimum-II** | Khởi đầu từ `max(ResII, RecII)`, tăng II khi UNSAT/không encode được; không thấy hard upper cap trong `findMapping`; termination phụ thuộc thành công. Mỗi II SAT là mapping của semantics upstream, không chứng nhận `M_abstract`. | Tăng II theo flow; README không nêu timeout/cap chung. Output không xác nhận RA feasibility hoặc optimum dưới finite RF. | Tìm chất lượng II ở temporal SMT rồi spatial mapping; paper báo 62/68 case thành công và bằng SAT-MapIt ở 57 case so sánh được. Không coi là optimum trên `M_abstract`. | Search II liên tiếp từ lower bound; contract đạt minimum nếu mọi II thấp hơn đã UNSAT có resolve và witness feasible. Pilot chỉ lưu feasible II và independent witness validation; trường independent minimum proof null. | Như O6. | Như O6; G-bound phải là admissible để skip II an toàn, còn fallback exact. |
| **8. Solver/version** | Upstream gọi `z3.Solver()`; repo upstream không khóa version. Pilot hiện tại chạy bằng z3-solver **5.4.1.0**, Python 3.15.2. Đây là environment của run này, không phải version paper. | README yêu cầu `z3-solver`, không khóa version; solver Z3. | Paper nói dùng Z3, không nêu version; public MonoMap repository/setup scripts giúp tải source nhưng không pin được solver trong bài báo được rà. | PySAT Glucose3 (`g3`); environment pilot python-sat **1.9.dev27**. | PySAT Glucose3, cùng environment O6; encoder bổ sung SB. | PySAT Glucose3 qua fallback/O6; dùng bound/constructor trước tùy input. |
| **9. Timeout policy** | Mapper upstream không đặt timeout Z3, không thấy max-II; WP50 bao outer timeout 8 s/process để tránh treo pilot. | README yêu cầu chờ output, không công bố timeout policy chung; không được nhầm outer timeout WP50 với paper. | Paper áp dụng timeout 4000 s cho từng experiment; Z3 timeout/version cụ thể không báo trong bài được rà. | Pilot worker timeout 8 s; RA timeout 2 s; max II 12; các trial hiện không hết timeout. Thông số test cục bộ, không phải quy tắc paper. | Như O6. | Như O6; bound/matcher có thể có ngân sách nội bộ theo implementation. |
| **10. Môi trường hardware** | Paper DATE: Linux workstation, Intel Core i7 2.6 GHz 6-core, 4 local registers/PE theo thiết lập paper; upstream README: Ubuntu 20.04.6, CMake 3.23, Ninja 1.10.0. Pilot riêng dùng Mac arm64. | Không tìm thấy benchmark hardware độc lập cho riêng Lite trong README/repo; phần paper numbers là SAT-MapIt chung. **BLOCKED** cho môi trường riêng Lite. | Linux, Intel Core i9 3.30 GHz, RAM 256 GB. | Pilot này macOS Darwin arm64; không pin CPU/cgroup. | Như O6. | Như O6. |
| **11. Source availability** | [Public upstream GitHub](https://github.com/CristianTirelli/SAT-MapIt); checkout thí nghiệm `/private/tmp/stage6-sat-mapit-original`, commit `4c2b09452f6cfccd708449da9a2630a39fd32833`. Author benchmarks có đủ 7 DFG dùng pilot. | Có [public repository](https://github.com/CristianTirelli/SAT-MapIt-Lite) được upstream trỏ tới; không có checkout Lite trong repo WP50 tại base. Không chạy Lite trong pilot được yêu cầu. | Có [public source repository](https://github.com/CristianTirelli/MonoMap) và paper DATE 2025. Không build/chạy trong pilot này. | Source nằm trong repo tại pinned base; executable dưới runner WP50. | Cùng repo, `src/cgra_symmetry_breaking.py`. | Cùng repo, `src/cgra_direction_g_selective.py`. |
| **12. License / reproducibility** | Không thấy tệp LICENSE trong checkout upstream được kiểm tra; do vậy license/reuse status **BLOCKED**. Public code và bundled benchmarks, nhưng tool README cảnh báo output chưa đủ tin cậy như black box; phải manual check. | Repo public, nhưng không thấy license ở danh sách root đã kiểm tra; **BLOCKED**. Không có RA/assembly; không có Lite-specific reproduced paper result trong pilot. | Public paper/code; paper công bố benchmark, timeout và hardware, nhưng không nêu solver version. Repo README hướng dẫn setup; license chưa xác minh trong phạm vi này. Pilot WP50 không tái lập số paper. | Source và proof/log/witness trong repo WP50. Không thấy license file ở root snapshot kiểm tra; license **BLOCKED/không khai báo thấy được**. Pilot là local, không CPU pin. | Như O6; giới hạn symmetry là nhóm twin có đủ điều kiện. | Như O6; exactness của bound phải nằm trong miền precondition và có chứng minh. |

### Ranh giới so sánh ngắn

1. **Được so sánh trực tiếp trong pilot:** O6, O6+SB-Twin, G-Lite v2 và G-Lite v2 no-stabilizer, vì cùng payload, runner, model, 4×4 torus, R=10, II cap và timeout.
2. **Chạy được nhưng `NOT_COMPARABLE`:** upstream Original. Script chạy upstream entry flow thật với author files; pilot II hữu ích để dò chênh lệch nhưng không phải kết quả speed/quality matched vì physical ISA/RA semantics khác.
3. **Chưa chạy:** SAT-MapIt-Lite và MonoMap. Có source công khai, nhưng chúng không nằm trong bộ lệnh thí nghiệm được giao (bộ yêu cầu chạy nêu Original và bốn biến thể repo); Lite bỏ allocator/codegen, MonoMap cần build/toolchain riêng. Số từ paper được giữ tách biệt bên dưới.
4. Dù cùng là 4×4 torus, Original và repo chỉ cùng topology/benchmark family, không cùng model semantics. Không tính phần trăm thắng/thua qua hai nhóm.

## Pilot độc lập WP50

Input là các file author gốc tại `/private/tmp/stage6-sat-mapit-original/benchmarks`; script giữ SHA-256 cho node/edge files để định danh workload. `ReverseBits` chọn `ReverseBits1`; `sha11` là alias chạy riêng của cùng DFG SHA2 `sha11`. Mỗi phương pháp chạy một lần với seed 20261217; runner ghi rõ seed có được backend sử dụng hay không. Không có VM được bật.

Trong bảng, `II khả thi` là `solver_reported_minimum_ii` có validator xác nhận; mọi số repo đều có witness `M_abstract` độc lập hợp lệ. Cột Original là II từ flow vật lý upstream và được giữ tách biệt.

| DFG | O6 | O6+SB-Twin | G-Lite v2 | G-Lite v2 no-stab | SAT-MapIt Original |
|---|---:|---:|---:|---:|---:|
| BitCount | 3 | 3 | 3 | 3 | 4 † |
| GSM | 4 | 4 | 4 | 4 | 4 † |
| ReverseBits | 3 | 3 | 3 | 3 | 3 † |
| SHA1 | 3 | 3 | 3 | 3 | 3 † |
| SHA2 | 8 | 8 | 8 | 8 | 8 † |
| StringSearch | 2 | 2 | 2 | 2 | 2 † |
| sha11 | 8 | 8 | 8 | 8 | 8 † |

† `NOT_COMPARABLE`: thực thi thành công, nhưng đo trên mapper semantics Original, không phải `M_abstract`. Không diễn giải II giống nhau là parity đã chứng minh; BitCount II khác nhau cũng không phải bằng chứng WP42 tốt hơn.

**Tổng hợp chạy được:** 35 trial; 28/28 trial WP42 có status `PROVEN_FEASIBLE`, `independent_validation=true`, có witness hash; 7/7 upstream flow trả về kết quả trong timeout ngoài 8 giây. 0 timeout ở pilot này. Không có cgroup/CPU pin; runtime ghi trong JSON là trên máy arm64 hiện tại. Từng thời gian, command, stdout/stderr tail, SHA input, witness hash và artifacts directory nằm trong [results JSON](./results_wp50_matched_pilot.json). Đây là pilot một lần, nên chênh lệch runtime nhỏ không có ý nghĩa thống kê.

## Số paper báo cáo — không phải WP50 reproduction

- **SAT-MapIt DATE 2023:** tác giả nói II SAT-MapIt tốt hơn phương pháp SoA trong **47.72%** benchmark được xét; đánh giá dùng Z3 trên mesh 2×2 đến 5×5, bốn register/PE, Linux/Core i7 2.6 GHz 6-core. Paper cũng nêu hệ thống chưa triển khai chiến lược routing tổng quát; một SHA kernel cần routing node để đạt II thấp hơn. Số này không đối chiếu với WP42 pilot ([paper DATE 2023](https://past.date-conference.com/proceedings-archive/2023/DATA/165.pdf)).
- **MonoMap DATE 2025:** tác giả báo 17 benchmark và bốn cỡ CGRA; trong các trường hợp thành công, MonoMap đạt cùng II SAT-MapIt ở 57 case, tìm lời giải thêm 5 case SAT-MapIt timeout; trung bình compilation speedup 30.85× / 103.76× / 887.84× / 10,288.89× lần lượt trên 2×2 / 5×5 / 10×10 / 20×20. Mỗi experiment timeout 4000 s; phép tính speedup loại case có timeout. Các số này phụ thuộc workload/toolchain/hardware paper, không suy rộng thành kết quả trên `M_abstract` hay workload WP50 ([paper MonoMap](https://arxiv.org/abs/2512.02859)).
- **SAT-MapIt-Lite:** trang [source Lite](https://github.com/CristianTirelli/SAT-MapIt-Lite) gọi đây là Lite, không assembly và không register allocation; repo nhắc lại abstract của SAT-MapIt. Không thấy một tập số độc lập gắn riêng Lite trong tài liệu đã xem, nên ghi **BLOCKED/không có paper result riêng** thay vì gán số Original cho Lite.

Nguồn sơ cấp: [SAT-MapIt DATE 2023 paper](https://past.date-conference.com/proceedings-archive/2023/DATA/165.pdf), [SAT-MapIt upstream source](https://github.com/CristianTirelli/SAT-MapIt), [SAT-MapIt-Lite source](https://github.com/CristianTirelli/SAT-MapIt-Lite), [MonoMap DATE 2025 paper](https://arxiv.org/abs/2512.02859), [MonoMap source](https://github.com/CristianTirelli/MonoMap). SAT-MapIt JETC 2024 expansion: [author manuscript](https://arxiv.org/abs/2402.12834).

## Cách tái chạy

```bash
python3 scripts/run_wp50_matched_baselines.py \
  --original-root /private/tmp/stage6-sat-mapit-original \
  --timeout 8 --original-timeout 8 \
  --output docs/wp48_scientific_campaign/20261217t1415z/results_wp50_matched_pilot.json
```

Script lưu trial artifacts dưới `docs/wp48_scientific_campaign/20261217t1415z/trials/`. Nó không sửa checkout Original. Thay đổi `--timeout`, backend/package version, kiến trúc, register count hoặc input root tạo một lần chạy khác và không nên gộp với số pilot trong tài liệu này.

## Giới hạn

- Chỉ một repetition, laptop, không pin CPU; số thời gian không dùng cho kết luận hiệu năng.
- SAT-MapIt Original chạy đủ entry flow vật lý (mapping/RA/assembly); sự khác model vẫn đánh dấu `NOT_COMPARABLE`.
- WP42 pilot có independent witness validation nhưng artifact hiện không có independent minimum-II proof; báo feasible II, không gắn nhãn optimum độc lập.
- MonoMap/Lite được so sánh từ paper/source, chưa được chạy; số paper là self-reported.
- Không khởi chạy VM.

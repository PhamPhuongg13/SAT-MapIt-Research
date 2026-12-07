# Stage 3 — Register Allocation Correctness

**SAT-MapIt Research | Phân bổ thanh ghi và bảo toàn dữ liệu**  
**Trạng thái:** Approved with limitations — steady-state M_abstract · [Checkpoint](https://github.com/PhamPhuongg13/SAT-MapIt-Research/commit/c8f33507d3b45d12390f8e89620b85dea0c3c08e)

## 1. Nghiên cứu bài toán gì?

Stage 2 tìm được mapping hợp lệ khi chưa giới hạn số internal register. Stage 3 trả lời: với đúng mapping đó và $R$ thanh ghi mỗi PE, có thể cấp phát thanh ghi sao cho mọi consumer đọc đúng giá trị không?

Một PE có một Output Register (OR) và một register file gồm các Internal Registers (IR). OR truyền kết quả cho PE lân cận hoặc cho operation trên cùng PE. Nếu một operation khác ghi đè OR trước lúc consumer đọc, giá trị phải được giữ trong IR (nếu consumer cùng PE).

```mermaid
flowchart LR
    A[ALU của PE0] --> O[OR]
    A -->|Write enable| R[IR: R0, R1, ...]
    O --> B[Consumer cùng PE]
    O --> C[Consumer PE lân cận]
    R --> B
    classDef good fill:#dcfce7,stroke:#15803d,color:#14532d
    class R good
```

Đây là sơ đồ giản lược cho operation ALU thông thường theo RTL OpenEdgeCGRA đã kiểm tra tĩnh, không phải sơ đồ cho mọi opcode.

## 2. Cơ chế đúng của RA trong M_abstract

Ví dụ $II=4$, mọi node ở PE0, có cạnh A → B. A thực thi cycle 0, X thực thi cycle 1, B thực thi cycle 3.

| Cycle | 0 | 1 | 2 | 3 |
|---|---|---|---|---|
| PE0 | A | X | — | B |
| OR sau khi thực thi | A | X | X | B |
| IR R0 sau khi thực thi A | A | A | A | Có thể tái sử dụng sau lần đọc |

Nếu B đọc OR tại cycle 3 thì nhận X, không phải A. Vì vậy A cần IR. Với true delay $\Delta$, các cycle trung gian cần kiểm tra là $Q=\{(c_s+k)\bmod II:1\le k<\Delta\}$. Delay 1 không có cycle trung gian, nên OR đủ dùng trong M_abstract.

Mỗi producer cần IR có một live range đến lần đọc IR cuối cùng. Với read-before-write, biểu diễn theo slot chiếm dụng giữa các cycle là $[c_s,c_s+\Delta_{max})$. Ví dụ A chạy ở cycle 4 và consumer ở cycle 2 tiếp theo ($II=6$), range là $[4,8)$, không phải $[4,2)$.

Hai producer trên cùng PE có live ranges xung đột nếu tồn tại hai dynamic instances chiếm dụng IR cùng lúc. Interference graph biểu diễn mỗi producer bằng một đỉnh, mỗi xung đột bằng một cạnh. Mỗi màu là một IR.

```mermaid
flowchart TD
    A[Mapping + DFG] --> B[need_register: OR có được bảo toàn?]
    B --> C[Gộp live range theo producer]
    C --> D[Kiểm tra overlap tuần hoàn]
    D --> E[Interference graph theo từng PE]
    E --> F[Exact R-coloring]
    F --> G[Register assignment]
```

Đây là contract nghiên cứu chính: unit latency, $1\le\Delta\le II$, read-before-write, mọi operation thông thường cập nhật OR, NOP bảo toàn OR, IR là PE-local, static allocation trong steady-state kernel.

## 3. Lỗi 1 — Graph Coloring bỏ sót producer (RA-CE-001)

**Vấn đề.** Trong `allocateRegisters()`, tác giả khởi tạo `tmp_max = -1` trước vòng lặp chọn vertex nhưng không reset nó ở mỗi lượt. Khi những vertex còn lại có weight nhỏ hơn maximum cũ, thuật toán có thể chọn lại `max_v` đã bị loại, lặp đến giới hạn 1.000 lần và bỏ sót vertex.

Ví dụ đã kiểm thử: $II=5, R=2$, một PE chạy N0…N4 lần lượt tại cycle 0…4; các cạnh là N0 → N2, N2 → N4 và N3 → N0 của iteration sau.

| Producer | Live range |
|---|---|
| N0 | [0,2) |
| N2 | [2,4) |
| N3 | [3,5) |

```mermaid
flowchart LR
    A((N2)) --- B((N3))
    C((N0))
    classDef bad fill:#fee2e2,stroke:#dc2626,color:#991b1b
    class C bad
```

N0 không xung đột với hai range còn lại, nhưng vẫn phải có màu. Sau khi xử lý cặp N2–N3, maximum weight cũ có thể ngăn N0 (weight 0) được chọn. Official trả về thành công nhưng N0 không có IR; N1 ghi đè OR trước N2 đọc. Token simulator phát hiện dữ liệu sai.

**Hướng sửa:** không dựa vào vòng lặp chọn vertex thiếu đảm bảo tiến triển. Verified dùng DSATUR + backtracking, đồng thời kiểm tra tập đỉnh được tô có đúng bằng toàn bộ tập đỉnh của graph hay không, mọi cạnh khác màu và register ID nằm trong miền hợp lệ.

## 4. Lỗi 2 — Một producer bị tách thành nhiều live range (RA-CE-002)

**Vấn đề.** Official tạo một interval cho từng edge. Hàm `removeOverlappingIntervals()` không được gọi trong pipeline. Nếu A có nhiều consumer, các interval của chính một giá trị A lại trở thành những đỉnh xung đột giả. Khi `setOutputRegisters()` chạy, nhiều màu còn có thể ghi đè lên cùng trường `outreg` của A.

Ví dụ đã kiểm thử: $II=4$, một PE có N0,N1,N2,N3 ở cycles 0,1,2,3. Cạnh: N0 → N2, N0 → N3, N2 → N0 của iteration kế tiếp.

| Interval tạo theo edge | Khoảng |
|---|---|
| N0 → N2 | [0,2) |
| N0 → N3 | [0,3) |
| N2 → N0 tiếp theo | [2,4) |

```mermaid
flowchart LR
    subgraph Old[Per-edge: hai đỉnh cho N0]
        A[N0 tới N2] --- B[N0 tới N3]
        B --- C[N2 tới N0]
    end
    subgraph New[Per-producer: đúng allocation unit]
        D[N0: 0 tới 3] --- E[N2: 2 tới 4]
    end
    classDef bad fill:#fee2e2,stroke:#dc2626,color:#991b1b
    classDef good fill:#dcfce7,stroke:#15803d,color:#14532d
    class A,B bad
    class D,E good
```

Sơ đồ minh họa việc tách/gộp đỉnh; không mô tả đầy đủ mọi cạnh mà routine overlap gốc có thể sinh ra. Hai consumer của N0 đọc cùng giá trị N0 trong cùng producer iteration. Chỉ cần một range [0,3). N0 và N2 thực sự xung đột, nên cấp N0=R0, N2=R1 là đủ.

| Register budget | Official | Verified |
|---|---|---|
| R=2 | EXIT_0 dù có nghiệm | Thành công |
| R=3 | Trả thành công, N0 và N2 cùng R0, dữ liệu có thể sai | Thành công, witness hợp lệ |

Ở cycle 2, N2 ghi R0 nếu bị gán cùng register với N0; cycle 3 N3 đọc giá trị N2 thay cho N0. Đây là lỗi bảo toàn dữ liệu, không chỉ là dùng thừa màu.

**Hướng sửa:** gộp các IR-use intervals của cùng static producer bằng end lớn nhất. Các dynamic iterations vẫn là những giá trị khác nhau; tính tuần hoàn của range được xử lý khi kiểm tra overlap. Mệnh đề này đúng trong contract M_abstract, không mặc định cho mọi ISA.

## 5. Lỗi 3 — Cùng modulo cycle không có nghĩa delay bằng 0 (RA-CE-003)

Ví dụ một node A có self-loop distance 1, $II=1, R=0$.

| Thời gian thật | 0 | 1 | 2 |
|---|---|---|---|
| Modulo cycle | 0 | 0 | 0 |
| Dynamic operation | A₀ | A₁ | A₂ |

A₁ đọc A₀ trước khi ghi kết quả mới. True delay bằng 1; không cần IR trong M_abstract. Official `needRegister()` gọi `exit(0)` khi `time_s == time_d`. Mapping hợp lệ trong mô hình Stage 2 bị loại dù OR đủ dùng.

**Hướng sửa:** kiểm tra true delay từ thời gian và iteration distance, không dùng việc hai phase giống nhau làm lỗi. Với mapping hợp lệ, residue 0 tương ứng $\Delta=II$. Không quy kết rằng mọi self-loop đều cần 0 IR; nếu $II>1$ và OR bị ghi đè giữa các lần thực thi thì IR có thể cần thiết.

## 6. Lỗi 4 — Overlap phụ thuộc thứ tự edge (RA-CE-004)

Ví dụ $II=4,R=1$, một PE có N0…N3 ở cycles 0…3. Hai cạnh: N0 → N2 và N2 → N0 của iteration tiếp theo.

| Slot chiếm dụng | [0,1) | [1,2) | [2,3) | [3,4) |
|---|---|---|---|---|
| Range N0 | R0 | R0 | — | — |
| Range N2 | — | — | R0 | R0 |

```mermaid
flowchart LR
    A[N0 ghi R0 tại 0] --> B[N2 đọc N0 rồi ghi R0 tại 2]
    B --> C[N0 tiếp theo đọc N2 rồi ghi R0 tại 4]
    classDef good fill:#dcfce7,stroke:#15803d,color:#14532d
    class A,B,C good
```

Hai range [0,2) và [2,4) chỉ chạm biên, không overlap theo read-before-write. Official dùng điều kiện không nhất quán (`<` và `<=` ở các nhánh wrap), nên thứ tự edge `(2,0,1)` trước `(0,2,0)` trả EXIT_0; đảo thứ tự lại SAT.

**Hướng sửa:** chuẩn hóa start về [0,II−1], giữ nguyên độ dài, rồi kiểm tra B dịch −II, 0, +II so với A. Với length không vượt II, ba dịch chuyển này đủ; overlap của khoảng nửa mở xảy ra khi $s_A<e_B$ và $s_B<e_A$. Biên phải xét theo quy ước đọc/ghi; WBR có thể khác. Không khẳng định official bỏ sót true overlap chỉ vì phát hiện false edge.

## 7. Lỗi 5 — Maximum degree + 1 không phải chromatic number (RA-CE-005)

Một graph có degree lớn không nhất thiết cần nhiều màu. Official tính `colors_needed = max_degree + 1` rồi gọi `exit(0)` nếu vượt R. Đây là dùng cận trên như điều kiện cần.

Ví dụ $II=5$, một PE chạy N0…N4 ở cycles 0…4; cạnh N0 → N2, N1 → N3, N2 → N4. Các range là [0,2), [1,3), [2,4).

| Slot chiếm dụng | 0→1 | 1→2 | 2→3 | 3→4 |
|---|---|---|---|---|
| N0 | R0 | R0 | — | — |
| N1 | — | R1 | R1 | — |
| N2 | — | — | R0 | R0 |

```mermaid
flowchart LR
    A[N0: R0] --- B[N1: R1] --- C[N2: R0]
    classDef r0 fill:#dbeafe,stroke:#2563eb,color:#1e40af
    classDef r1 fill:#fef3c7,stroke:#d97706,color:#78350f
    class A,C r0
    class B r1
```

![Hình 1 — Live ranges và hai màu hợp lệ của P3](figures/max_degree_counterexample.svg)

Graph $P_3$ có max degree 2, nên official đòi 3 màu và loại khi R=2. Nhưng chromatic number bằng 2; bảng trên chính là witness. Audit cũng có phản ví dụ star $K_{1,4}$ với R=4, chỉ cần 2 màu dù max degree + 1 bằng 5.

**Hướng sửa:** sử dụng exact coloring. DSATUR chọn đỉnh có nhiều màu khác nhau trong neighbors nhất, ưu tiên degree khi hòa, sau đó backtracking thử mọi lựa chọn màu cần thiết (có symmetry breaking). Chỉ trả proven infeasible nếu tìm kiếm hoàn tất mà không có proper R-coloring. Timeout là UNKNOWN/TIMEOUT, không phải UNSAT.

## 8. Vấn đề kiến trúc — OR và IR có thể ghi đồng thời? (RA-CE-006, 009)

### 8.1. Vì sao cần phân biệt hai mô hình?

Assembly của SAT-MapIt có một trường `outreg`, nhưng điều này không đủ để kết luận hardware chỉ ghi một trong hai đích. Static RTL OpenEdgeCGRA cho thấy OR cập nhật ở non-NOP khi PC enable, còn IR ghi khi write enable và clock enable được bật. Hai đường ghi không loại trừ nhau đối với đường dữ liệu ALU thông thường.

Ví dụ RA-CE-006: $II=3,R=1$; PE0 chạy A,X,B ở cycles 0,1,2; PE1 chạy C,D ở cycles 1,2. Cạnh A→B, A→C, X→D. A cần IR cho B, cần OR cho C; X cần OR cho D.

```mermaid
flowchart LR
    A[PE0: A] --> I[IR R0] --> B[PE0: B]
    A --> O[OR] --> C[PE1: C]
    X[PE0: X] --> O2[OR sau X] --> D[PE1: D]
```

M_abstract cho phép A ghi đồng thời OR và IR. Single-destination giả định chỉ ghi một đích nên witness kiểu này không hợp lệ. **RA-CE-006 là phát hiện phụ thuộc mô hình; không phải lỗi phần cứng OpenEdgeCGRA đã được chứng minh.**

### 8.2. Phản ví dụ mới: ghi IR để giữ OR (RA-CE-009)

Thay đổi ví dụ: bỏ D và cạnh X→D. X không có consumer. $II=3,R=1$.

| PE | Cycle 0 | Cycle 1 | Cycle 2 |
|---|---|---|---|
| PE0 | A | X | B |
| PE1 | — | C | — |

Nếu kiến trúc single-destination cho phép ghi IR mà không clobber OR, ta có thể chọn A ghi OR, X ghi dummy R0. C đọc OR tại cycle 1; B đọc OR tại cycle 2, vẫn là A. B đọc trước khi ghi kết quả mới.

```mermaid
flowchart LR
    A[A ghi OR] --> C[C đọc A]
    A --> X[X ghi dummy IR, giữ OR]
    X --> B[B đọc A]
    classDef good fill:#dcfce7,stroke:#15803d,color:#14532d
    class X,B good
```

Allocator bảo thủ cũ loại mapping vì cho rằng X chắc chắn ghi đè OR. Brute-force oracle cũ cũng bỏ lựa chọn IR của node không có consumer. Sau sửa, oracle và exact PySAT physical-constraint solver thống nhất có nghiệm trong M_isa_general. Conservative rejection không còn được báo là proven infeasible.

**Lưu ý:** cơ chế dummy IR giữ OR này không áp dụng trực tiếp cho OpenEdgeCGRA với always-write-OR; nó là mô hình phần cứng giả định khác, dùng để kiểm chứng giới hạn của phương pháp. Stage 4 dùng M_abstract.

## 9. Hai nhóm lỗi triển khai bổ sung

| ID | Vấn đề | Hướng sửa |
|---|---|---|
| CE-007 | `interference_graphs = {}` ở cấp class làm rò trạng thái qua các instance; danh sách màu có cả index R. Chưa xác nhận index R thực sự được xuất trên normal simple graphs. | State riêng, miền màu 0…R−1, validate witness. |
| CE-008 | Learning allocator bỏ kiểm tra timing trên một số edge, ghi đè resource collision, overlap chưa chuẩn hóa start. | Validate mọi mapping slot và dependency, normalize periodic range. |

Ví dụ CE-008: hai node cùng PE và cycle dù khác iteration label vẫn tranh chấp vì mỗi iteration lặp lại sau II. Không được silently overwrite `kernel[cycle][pe]`. Với interval, dịch cả range thêm II không được thay đổi overlap tuần hoàn.

Các vấn đề về predicate `muxflag`, operand ports, live-in/live-out và init/prologue/epilogue/fini được ghi nhận ở audit chi tiết; chưa có guarantee executable assembly toàn bộ.

## 10. Hướng sửa tổng hợp và bằng chứng

```mermaid
flowchart TD
    A[Mapping đã kiểm tra] --> B[True delay + OR preservation]
    B --> C[Per-producer periodic live ranges]
    C --> D[Interference graph trên từng PE]
    D --> E[Exact DSATUR coloring]
    E -->|Có nghiệm| F[Register assignment]
    E -->|Đã chứng minh không có| G[PROVEN_INFEASIBLE cho mapping này]
    E -->|Timeout| H[TIMEOUT]
    F --> I[Independent token simulation trong audit]
    classDef good fill:#dcfce7,stroke:#15803d,color:#14532d
    class F,I good
```

Trong M_abstract, mọi producer bắt buộc dùng IR cần một allocation unit; hai unit chồng lấp bắt buộc khác register. Ngược lại, proper R-coloring bảo đảm không có write nào ghi đè IR trước lần đọc cuối cùng. Kết hợp OR preservation, mọi dependency nhận đúng dynamic producer token. Vì vậy tồn tại static RA khi và chỉ khi mọi interference graph của PE có proper R-coloring, trong contract đã nêu.

| Bằng chứng tại checkpoint closure | Kết quả ghi nhận |
|---|---|
| Full Stage 1–3 regression | 197 PASS, 1 optional skip, 0 FAIL |
| Stage 3 tests | 49 PASS |
| Exhaustive coloring, n=0…6 | 33.868 graph, 235.881 graph-budget checks |
| Bounded E2E | 5.257 case DFG-mapping (1 PE); 2.590 case (2 PE), nhiều register budget |
| Randomized overlap/coloring/E2E | 25.000 cases |
| Targeted mutation testing | 26/26 killed, baseline PASS |
| Executable line / bytecode branch coverage | 96,46% / 88,25% (branch dưới mục tiêu 95%, ngoại lệ được chấp nhận) |

Independent brute-force, SAT/Z3 và simulator được dùng làm reference; không đòi các allocator chọn cùng số register, chỉ kiểm tra feasibility và witness. Simulator gắn token `(producer, iteration)` cho mỗi kết quả để phát hiện stale value hoặc sai iteration. Không cộng các metric khác loại thành một tổng số test độc lập.

## 11. Kết luận và phạm vi nghiệm thu

Chín counterexamples gồm lỗi official, lỗi learning và giới hạn model/oracle; không gọi cả chín là lỗi paper. Các lỗi official mạnh nhất là bỏ sót vertex, unmerged intervals, false overlap và max-degree rejection. CE-003 áp dụng trong miền mapping nghiên cứu, không suy diễn rằng official C3 luôn sinh self-loop đó.

M_abstract được nghiệm thu cho steady-state RA; static RTL ủng hộ cơ chế đọc/ghi cho đường dữ liệu thông thường. Chưa chạy dynamic SystemVerilog simulation; chưa kiểm chứng đầy đủ opcode, predicate, prologue/epilogue hay executable assembly. Một tổ hợp phụ M_isa_general với `nop_preserves_or=False` còn có guard cross-PE quá bảo thủ theo review tĩnh, ngoài contract chính. Không tuyên bố mọi tổ hợp HardwareSpec đã verified.

**Câu hỏi Stage 4:** nếu RA chứng minh một mapping tại II không có cách cấp phát, có thể vẫn có mapping khác tại cùng II khả thi. Vì vậy không được tăng II chỉ vì một mapping thất bại.

**Nguồn đọc sâu:** [Paper §4.3 và §6](https://doi.org/10.1145/3663675) · [Verified RA](https://github.com/PhamPhuongg13/SAT-MapIt-Research/blob/c8f33507d3b45d12390f8e89620b85dea0c3c08e/src/register_allocator_verified.py) · [Closure](CLOSURE_REPORT.md) · [Final audit](FINAL_AUDIT_REPORT.md) · [Counterexamples](counterexamples/) · [Evidence](evidence/) · [RTL cgra_rcs.sv](https://github.com/esl-epfl/OpenEdgeCGRA/blob/4a179fcf6faee18765f66baa0a30af91e3840728/hw/rtl/cgra_rcs.sv#L220-L260) · [RTL reg_file.sv](https://github.com/esl-epfl/OpenEdgeCGRA/blob/4a179fcf6faee18765f66baa0a30af91e3840728/hw/rtl/reg_file.sv#L23-L35).

Các hình là sơ đồ minh họa từ counterexamples, không phải hình chép từ paper. Kết quả execution lấy từ báo cáo và evidence checkpoint đã review; không phải lần chạy test độc lập mới.

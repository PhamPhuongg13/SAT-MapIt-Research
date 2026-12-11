# Minimum II với số thanh ghi hữu hạn

Để khởi động một vòng lặp mới mỗi $II$ chu kỳ, mỗi operation phải được đặt vào một PE và một phase, rồi mỗi consumer phải nhận đúng giá trị của producer. Có thể đủ chỗ đặt operation nhưng thiếu thanh ghi để giữ các giá trị đang chờ. Stage 4 tìm II nhỏ nhất thỏa cả hai điều kiện trong mô hình steady-state `M_abstract`.

![Hình 1. Pipeline từ Stage 1 đến Stage 4](figures/svg/pipeline.svg)

Stage 1 kiểm tra công thức và mã hóa SAT. Stage 2 mở rộng miền để có đại diện cho mọi nghiệm theo phép dịch component. Stage 3 kiểm tra phân bổ register chính xác trên một mapping. Stage 4 nối các kết quả đó bằng hai vòng lặp có điều kiện tiến khác nhau. [Đặc tả và phạm vi](VERIFIED_MINIMUM_II.md).

## Reading Guide

![Hình 2. Quy trình đọc tám bước](figures/svg/reading.svg)

| Bước | Câu hỏi |
|---|---|
| 01 · Kiến thức nền | Cần biết khái niệm nào để đọc ví dụ? |
| 02 · Thuật toán gốc | Phương pháp gốc quyết định điều gì? |
| 03 · Vấn đề | Quyết định nào thiếu bằng chứng? |
| 04 · Phản ví dụ | Input nào bộc lộ vấn đề? |
| 05 · Nguyên nhân | Trace nào dẫn đến kết quả sai hoặc thiếu? |
| 06 · Hiệu chỉnh | Điều kiện quyết định cần đổi ra sao? |
| 07 · Kiểm chứng lại | Cùng input cho kết quả gì khi chạy? |
| 08 · Kết luận và giới hạn | Kết quả áp dụng ở đâu và có bằng chứng nào? |

## Phát hiện 1 — Một mapping thất bại vẫn có thể ở II tối thiểu

### 01 — Kiến thức nền

DFG mô tả operations và dependency. Cạnh distance 0 nối producer và consumer của cùng lần lặp. Absolute time $t$ là thời gian gốc của operation. Khi lặp kernel, operation chạy tại $t+kII$ và chiếm phase $t\bmod II$. PE có một OR giữ output gần nhất và một số IR có thể giữ thêm output. Với đọc trước ghi, khoảng IR từ lúc producer ghi đến lần đọc cuối có dạng nửa mở $[start,end)$.

### 02 — Thuật toán gốc

Paper sinh ASAP, ALAP và mobility schedule, rồi fold thành KMS và xây CNF. SAT trả placement mà chưa quyết định IR. §4.3 mô tả tô màu interference graph sau SAT và tăng II nếu tô màu thất bại. Trong CLI đã pin, `findMapping()` trả sau SAT đầu tiên. CLI gọi `generateMapping()` sau đó, nơi một số lỗi RA dẫn tới `exit(0)`. [Paper §4.3](https://arxiv.org/html/2402.12834v2#S4.SS3) · [Dòng code đã kiểm tra](audit/SOURCES.md).

![Hình 3. Paper và pinned CLI](figures/svg/official.svg)

### 03 — Vấn đề

Thất bại của RA là thông tin về một placement cụ thể. Dùng nó để tăng II sẽ bỏ qua mọi placement còn lại tại II hiện tại. Pinned CLI cũng kết thúc lượt tìm mapping trước khi biết RA có witness hay không.

### 04 — Phản ví dụ MII-CE-001

DFG có hai cạnh $A\to B$ và $X\to Y$, đều distance 0. Có một PE 0 với một IR, topology `{0: []}`, và $II=4$. Bảng dưới ghi absolute times. Với input này, chúng cũng là các phase 0–3.

| Mapping | t=0 | t=1 | t=2 | t=3 | Delay A→B / X→Y |
|---|---|---|---|---|---|
| A | A | X | B | Y | 2 / 2 |
| B | A | B | X | Y | 1 / 1 |

![Hình 4. DFG, hai placement, live ranges và interference](figures/svg/first-mapping.svg)

### 05 — Phân tích nguyên nhân

Với Mapping A, tại $t=1$, X ghi đè OR của A trước khi B đọc ở $t=2$. B đọc trước khi nó ghi OR của mình, nhưng lần ghi của B vẫn phá OR của X trước khi Y đọc ở $t=3$. Do đó A cần IR trong $[0,2)$ và X cần IR trong $[1,3)$. Chúng giao nhau trong $[1,2)$. Hai vertex có cạnh conflict và cần hai màu, vượt budget 1. Nếu thử một lần rồi tiếp tục, vòng tìm kiếm mất cơ hội thử B.

### 06 — Hướng hiệu chỉnh

Đặt complete CNF một lần cho $II=4$. Khi Stage 3 chứng minh A bất khả thi, thêm phủ định của bốn placement literals của A vào một mệnh đề và giải tiếp. Những gán SAT phụ khác của A cũng bị loại. Mapping B đổi placement của B và X nên thỏa clause. Hai lần đọc của B và Y đều xảy ra ngay chu kỳ sau lần ghi producer và trước lần ghi tiếp theo, nên dùng OR.

![Hình 5. Blocking clause trong harness](figures/svg/blocking.svg)

### 07 — Kiểm chứng lại

| Bước thử | Kết quả thực thi |
|---|---|
| Stage 2 validator với A và B | Cả hai trả `(True, [])` |
| Stage 3 với A | `PROVEN_INFEASIBLE`, `INSUFFICIENT_REGISTERS`, graph có cạnh A–X |
| Stage 3 với B | `PROVEN_FEASIBLE`, live ranges rỗng, hai cạnh đọc OR |
| Stage 4 với real SAT assumptions ép A trước | Test 2 mappings, block 1, trả B tại II=4 |
| Stage 4 với thứ tự tự nhiên trên backend g3 của lần chạy | Test 1 mapping, block 0, trả thứ tự X,Y,A,B tại t=0–3 |

Hai lần chạy Stage 4 có mục đích khác nhau. Controlled harness ép A và B chỉ để kiểm thử nhánh retry bằng solver SAT thật. Nó còn hỏi lại A sau khi block và nhận UNSAT. Lần chạy tự nhiên là của Stage 4. Chưa có lần chạy pinned CLI tự nhiên chọn A. [Input và command](counterexamples/MII-CE-001.json) · [Log hồi quy](evidence/full-regression.log).

### 08 — Kết luận

$ResII=\lceil4/1\rceil=4$. Mapping B là witness có thật ở 4, nên minimum bằng 4. Đây là phản ví dụ cho quy tắc suy từ một RA failure sang cả II. Chứng minh tổng quát dựa vào việc chỉ block projection bất khả thi và thực sự cạn miền trước khi tăng II. [Định lý 2 và 4](VERIFIED_MINIMUM_II.md).

## Phát hiện 2 — Restricted KMS có thể báo UNSAT ở II nhỏ nhất

### 01 — Kiến thức nền

MS ghi các thời điểm tuyệt đối mà một operation được phép chọn. KMS gấp các thời điểm đó thành cặp phase và iteration label. Một candidate biến mất khỏi MS sẽ không xuất hiện khi gấp. Ngược lại, capacity của PE áp dụng trên phase lặp, nên hai absolute times cách nhau đúng II vẫn dùng cùng một slot nếu cùng PE.

### 02 — Thuật toán gốc

Với một producer A và bốn consumer độc lập, critical path có hai thời điểm 0 và 1. Tất cả cạnh có latency 1. ASAP đặt A ở 0 và các consumer ở 1. ALAP với cùng deadline cũng chỉ cho A ở 0 và các consumer ở 1. Khi fold với II=2 và horizon 2, MS và KMS lần lượt là

| Operations | ASAP | ALAP | Absolute candidates | KMS (phase, reverse iteration) |
|---|---:|---:|---|---|
| A | 0 | 0 | {0} | (0,0) |
| B, C, D, E | 1 | 1 | {1} | (1,0) cho mỗi node |

### 03 — Vấn đề

Paper §4.1 mô tả KMS được xây từ MS. Nếu CNF trên miền này trả UNSAT, kết luận chỉ áp dụng với candidates đã đưa vào. Stage 2 đã tái lập giới hạn đó. Stage 4 kiểm tra liệu II bị bỏ có còn khả thi khi budget IR bằng 0. [Audit KMS Stage 2](../02_mapping_correctness/audit/03_kms_completeness.md).

### 04 — Phản ví dụ MII-CE-002

DFG là A→B,C,D,E với tất cả distances bằng 0. PE0 nối hai chiều với PE1 và PE2. PE1 và PE2 không nối trực tiếp. Xét II=2 với mỗi PE có 0 IR.

![Hình 6. Fan-out, topology, KMS và witness](figures/svg/ce002-fanout.svg)

### 05 — Phân tích nguyên nhân

Mỗi consumer phải chọn một trong ba slots ở phase 1. Uniqueness buộc bốn consumer khác nhau chiếm bốn slots khác nhau. Đây là mâu thuẫn capacity ngay cả trước khi kiểm tra topology hoặc thanh ghi. Thêm IR cũng không tạo thêm slot trong restricted KMS.

### 06 — Hướng hiệu chỉnh

Dùng miền đầy đủ cho phép consumer đến sau hai chu kỳ. Giữ A trên PE0 tại t=0 và để PE0 trống suốt phase 1. Hai consumer đọc tại t=1. Hai consumer khác đọc tại t=2, tương ứng phase 0 của lần lặp kế tiếp. Cùng PE có thể chạy một consumer ở phase 1 và một consumer ở phase 0. Đọc trước ghi cho phép consumer tại t=2 đọc OR của A trước khi lần firing kế tiếp của A cập nhật OR ở chính t=2.

| Node | PE | Absolute t | Modulo phase | Delay từ A |
|---|---:|---:|---:|---:|
| A | 0 | 0 | 0 | — |
| B | 1 | 1 | 1 | 1 |
| D | 2 | 1 | 1 | 1 |
| E | 1 | 2 | 0 | 2 |
| C | 2 | 2 | 0 | 2 |

### 07 — Kiểm chứng lại

Brute force trong horizon 2 không tìm được placement. Stage 4 trả đúng witness trong bảng trên trên backend được ghi ở audit. Stage 2 validator chấp nhận mỗi cạnh và simulator kiểm tra cả bốn lần đọc OR với R=0. Đây là kết quả trên miền đầy đủ trong mô hình nghiên cứu. [Input, lệnh và nguồn](counterexamples/MII-CE-002.json) · [Log re-review](evidence/re_review/full-regression.log).

### 08 — Kết luận và giới hạn

Năm operations trên ba PE cho ResII=2 và DFG không có cycle. Witness trên đủ chứng nhận II=2 là minimum. Phép tái lập đối chiếu miền KMS với solver Stage 4. Thứ tự chọn mapping và kết quả tự nhiên của official CLI vẫn chưa được quan sát.

## Phát hiện 3 — Heuristic coloring có thể loại một witness hợp lệ

### 01 — Kiến thức nền

Khi OR bị ghi đè trước consumer, producer cùng PE có thể giữ giá trị trong IR. Hai khoảng sống giao nhau phải dùng IR khác nhau. Với read-before-write, các khoảng nửa mở tiếp xúc ở một endpoint có thể chia sẻ IR. Max degree Δ là số hàng xóm lớn nhất của một vertex. Greedy coloring luôn có thể chọn một trong Δ+1 màu vì nhiều nhất Δ màu bị hàng xóm cấm. Graph cụ thể có thể dùng ít màu hơn.

### 02 — Thuật toán gốc

Allocator đã pin tính số màu từ degree lớn nhất và thoát nếu số đó vượt register file size. Điều kiện đủ cho một ngân sách dùng được bị áp dụng như điều kiện cần. [Allocator, dòng 73–80](https://github.com/CristianTirelli/SAT-MapIt/blob/82c30993b087fb1b836f7e5d485bcc6db04b6fe7/mapper/RegisterAllocator.py#L73-L80).

### 03 — Vấn đề

Một mapping bị loại ở bước này dù tồn tại valid coloring. Nếu phép tìm minimum tin kết quả đó là chứng minh infeasibility, nó có thể mất một placement khả thi ngay tại minimum II.

### 04 — Phản ví dụ MII-CE-003

Một PE với hai IR chạy 0,1,2,3,4 tại t=0,1,2,3,4 ở II=5. Các cạnh 0→2, 1→3, 2→4 đều distance 0 và delay 2. Operation nằm giữa mỗi cặp ghi đè OR trên PE0.

![Hình 7. Mapping, live ranges, overlap và cách tô màu](figures/svg/ce003-coloring.svg)

### 05 — Phân tích nguyên nhân

| Producer | Consumer | Ghi đè OR | IR live range | Giao với |
|---|---|---|---|---|
| 0 | 2 | 1 tại t=1 | [0,2) | 1, trên [1,2) |
| 1 | 3 | 2 tại t=2 | [1,3) | 0 trên [1,2), 2 trên [2,3) |
| 2 | 4 | 3 tại t=3 | [2,4) | 1, trên [2,3) |

Graph có đúng hai cạnh 0–1 và 1–2. Vertex 1 có degree 2, khiến heuristic trả 3. Hai khoảng của 0 và 2 chỉ chạm ở t=2. Operation 2 đọc giá trị của 0 trước khi ghi kết quả mới vào cùng IR, nên không có cạnh 0–2.

### 06 — Hướng hiệu chỉnh

Exact coloring gán 0 và 2 vào IR1, gán 1 vào IR0. Nó duyệt các màu khả dĩ khi greedy choice gặp ngõ cụt. Một coloring hợp lệ đủ xác nhận RA. Chỉ sau khi exact search chứng minh mapping không thể tô được trong budget mới được block placement.

### 07 — Kiểm chứng lại

Pinned Stage 3 adapter đưa graph này vào allocator và quan sát `Colors needed: 3` rồi `exit(0)`. Stage 4 đưa chính placement trong bảng qua verified allocator và quan sát `{0: {1: 0, 0: 1, 2: 1}}`. Verified minimum search chứng nhận II=5. [Fixture và hai lệnh tái lập](counterexamples/MII-CE-003.json) · [Log](evidence/re_review/full-regression.log).

### 08 — Kết luận và giới hạn

Năm operations và một PE buộc II≥5. Coloring đã chỉ ra witness ở 5. Kết quả official là ở cấp allocator, với graph được đưa vào có kiểm soát. Full official CLI có thể chọn placement khác.

## Phát hiện 4 — Recurrence path delay có thể làm start II quá cao

### 01 — Kiến thức nền

Với cạnh u→v có iteration distance d, consumer tương ứng chạy sau producer một khoảng Δ=tᵥ+d·II−tᵤ. Khi cộng trên một cycle, các absolute times triệt tiêu. Tổng delay ít nhất bằng số cạnh và bằng II nhân tổng distance. Với cycle có ba cạnh và tổng distance 2, II≥⌈3/2⌉=2.

### 02 — Thuật toán gốc

`getSCCs()` tìm SCC. `getPathDelay()` tìm đích của các cạnh distance dương, đi theo successor trong SCC, bỏ qua successor tên `phi` và lấy latency tích lũy. `getStartingII()` lấy max giữa số đó và ResII. Pinned assembler chưa được gọi trong phép thử này. [Audit dòng code](audit/SOURCES.md).

### 03 — Vấn đề

Path latency được dùng trực tiếp làm RecII. Tổng distance không đi vào mẫu số, nên một path có latency 3 có thể làm start II bằng 3 dù cycle đi qua hai iteration offsets.

### 04 — Phản ví dụ MII-CE-004 và biến thể B

Mỗi input có cycle 0→1→2→0, unit latency, topology nghiên cứu ba PE nối hai chiều từng cặp, R=0. Dùng tên `phi` cho node 0 và `add` cho node 1,2 ở input parser official. Biến thể A có distances (0,0,2). Biến thể B dùng (0,1,1). Cả hai có DAG trên các cạnh distance 0.

![Hình 8. Directed cycle, topology và hai witness](figures/svg/ce004-recurrence.svg)

### 05 — Phân tích nguyên nhân

| Biến thể | Đích có cạnh vào distance dương | Trace dài nhất trong routine | Pinned result |
|---|---|---|---|
| A (0,0,2) | 0 | 0→1→2, latency 1→2→3. Successor 0 là phi nên bị bỏ qua. | REC 3, RES 1 |
| B (0,1,1) | 2 và 0 | Từ 2, successor 0 là phi. Từ 0, path 0→1→2 vẫn đạt latency 3. | REC 3, RES 1 |

Hai SCC có cùng size, và cả hai cycle có tổng distance 2. Chính tổng distance quyết định cần chia tổng latency cho bao nhiêu iteration offsets.

### 06 — Hướng hiệu chỉnh

Dùng RecII=max ceiling của các cycle ratios. Gán node i lên PE i. Với II=2, chọn times (0,1,2) cho A và (0,1,0) cho B.

| Cạnh | Δ biến thể A | Δ biến thể B |
|---|---:|---:|
| 0→1 | 1 + 0·2 − 0 = 1 | 1 + 0·2 − 0 = 1 |
| 1→2 | 2 + 0·2 − 1 = 1 | 0 + 1·2 − 1 = 1 |
| 2→0 | 0 + 2·2 − 2 = 2 | 0 + 1·2 − 0 = 2 |

Mỗi PE có một operation với period 2 nên không có operation ghi đè OR trong strict intermediate phase. Lần đọc delay 2 diễn ra trước lần ghi tiếp theo. Cả ba cạnh đều đi trực tiếp qua topology và chỉ đọc OR.

### 07 — Kiểm chứng lại

Test mới ghi node/edge files, gọi `parser.py`, kiểm tra distances sau parse, rồi gọi `getStartingII()` của official commit 82c3099. Cả hai variants in REC 3, RES 1 và trả 3. Stage 4 và oracle đều trả minimum 2. Simulator kiểm tra các witness từ Stage 4 với R=0. Test cũ gọi recurrence routine qua DFG tạo trực tiếp vẫn được giữ. [Fixture A](counterexamples/MII-CE-004.json) · [Fixture B](counterexamples/MII-CE-004-B.json) · [Log](evidence/re_review/full-regression.log).

#### Kết quả re-review — Cùng cycle, đổi thứ tự nạp node

Reviewer báo cáo rằng official starting II của biến thể B giảm từ 3 xuống 1 khi đổi thứ tự nạp. Closure tái lập hiện tượng bằng hai input dựng độc lập từ mô tả. Fixture gốc của reviewer chưa có trong workspace. Cạnh, distance và tên operation giữ nguyên. Chỉ đổi thứ tự dòng trong file nodes. Mỗi lượt chạy dùng một process mới.

| Thứ tự dòng node | Thứ tự node trong SCC | Roots được thử | Giá trị cuối của path delay | Official start II | Verified minimum II |
|---|---|---|---:|---:|---:|
| 0, 1, 2 | 2, 1, 0 | 2 → 0 | 3 | 3 | 2 |
| 2, 0, 1 | 1, 0, 2 | 0 → 2 | 0 | 1 | 2 |

Parser giữ thứ tự dòng khi thêm node vào DFG. Tarjan bắt đầu từ node đầu tiên và ghi các node của SCC theo thứ tự pop. Trong `getPathDelay()`, mỗi node nhận cạnh distance dương trở thành root và đặt lại `delay=0`. Root 0 đi qua 1, 2 và đạt 3. Root 2 chỉ có successor 0, bị bỏ qua vì tên `phi`, nên giữ kết quả 0. Nếu root 2 chạy cuối, routine trả 0 dù node 2 vẫn mang latency 3 do lần duyệt trước. `getStartingII()` lấy max với ResII=1 nên cho start 1. Stage 4 lấy tỷ lệ trên cycle, vẫn cho RecII=⌈3/2⌉=2 ở cả hai thứ tự. [Pinned parser](https://github.com/CristianTirelli/SAT-MapIt/blob/82c30993b087fb1b836f7e5d485bcc6db04b6fe7/mapper/parser.py#L27-L33) · [Pinned SCC và path delay](https://github.com/CristianTirelli/SAT-MapIt/blob/82c30993b087fb1b836f7e5d485bcc6db04b6fe7/mapper/DFG.py#L142-L228) · [Executable evidence](evidence/closure/reproduce_official_node_order.py) · [Actual output](evidence/closure/official-node-order.log).

### 08 — Kết luận và giới hạn

Bằng chứng cycle loại II=1. Witness loại trừ khả năng minimum lớn hơn 2. Kết quả official mới bao gồm parser và recurrence routine. Full compilation và assembly chưa được chạy trên hai input này. Topology và witness trong hình thuộc mô hình nghiên cứu.

## Independent Review — Những vấn đề còn tồn tại trong phiên bản đầu tiên

![Hình 9. Hai exception và witness sau sửa](figures/svg/review-high.svg)

Hai file reviewer chưa có trong workspace hoặc attachments tại thời điểm sửa. Các fixtures dưới đây được dựng từ mô tả, với topology và IR budget ghi tường minh. [Phản hồi theo finding](INDEPENDENT_REVIEW_RESPONSE.md).

### HIGH-01 — Recurrence traversal vượt recursion depth

1. **Kiến thức nền.** Recurrence là directed cycle. Một đường dẫn DAG có thể rất sâu dù RecII=0.
2. **Thuật toán đầu tiên.** Stage 4 gọi DFS đệ quy Stage 1 để liệt kê simple cycles.
3. **Vấn đề.** DFS tiếp tục đi qua các đường dẫn không thể quay về root. Mỗi bước chiếm một frame của Python.
4. **Phản ví dụ.** 1.005 operations, cạnh i→i+1 distance 0. Dùng 1.005 PE và link PE i→PE i+1. R=0. Mapping i vào PE i tại t=i cho Δ=1 và không có collision ở II=1.
5. **Nguyên nhân.** Commit đã review gọi `visit` lồng nhau tại `src/cgra_verified.py:239` đến khi ném `RecursionError`, trước SAT.
6. **Hiệu chỉnh.** Dùng iterative DFS hai lượt để phân SCC rồi duyệt simple cycles bằng stack tường minh trong từng SCC. Mọi cycle nằm trọn trong một SCC. Root theo thứ tự nhỏ nhất của cycle vẫn sinh đủ cycle, kể cả self-loop.
7. **Kiểm chứng lại.** Regression đi xuyên API minimum, validator và Stage 3 RA, trả II=1 và 1.004 lần đọc OR. Solver có thể trả witness đã xác thực ở II=1 trước khi dựng CNF lớn. Một trial thất bại vẫn đi qua CNF đầy đủ. Test SCC riêng kiểm tra một cycle 1.005 node, self-loop, parallel edges và thành phần rời.
8. **Kết luận và giới hạn.** Đã loại phụ thuộc recursion depth của recurrence traversal. Duyệt simple cycles trong SCC dày vẫn có thể tốn thời gian. Phương pháp lấy witness sớm chỉ tăng tốc các ca II=1 có trial thành công. [Fixture](counterexamples/HIGH-01.json) · [Exception trước sửa](evidence/re_review/reviewed-exceptions.log).

### HIGH-02 — Miền thời gian tuyệt đối tràn khi materialize

1. **Kiến thức nền.** Candidate time có thể rất lớn trong khi số candidate hữu ích rất nhỏ. Python int giữ được toạ độ đó, còn độ dài của một list bị giới hạn bởi kiểu kích thước của runtime.
2. **Thuật toán đầu tiên.** Stage 2 tính common horizon rồi tạo `list(range(H))` cho từng node.
3. **Vấn đề.** Một edge distance rất lớn làm H tăng theo distance, trước khi modulo folding hay SAT chạy.
4. **Phản ví dụ.** Cạnh 0→1 có D=2⁶³. Dùng PE0→PE1, R=0, II=1. Đặt t₀=D−1, t₁=0. Khi đó Δ=0+D−(D−1)=1.
5. **Nguyên nhân.** Tree bound cũ là D−1, nên H=2D−1. `list(range(H))` ném `OverflowError` tại `src/cgra_fixed_ii_verified.py:80` trên reviewed commit.
6. **Hiệu chỉnh.** Chọn offset của đích so với nguồn trên tree edge bằng (1−d)·II. Residual difference còn từ 1−II đến 0 và độc lập với d. Duyệt chỉ các interval của từng node. CNF và RA vẫn dùng original distance và folded absolute time. Mọi cạnh ngoài cây còn nguyên trong C3.
7. **Kiểm chứng lại.** Hai miền đều có một thời điểm. SAT trả witness (D−1,0), fold cho iterations (0,D−1) và RA dùng OR. Test với D=2⁷² kiểm tra traversal cây theo cả hai hướng, component rời và cạnh ngoài cây. Campaign nhỏ ép offset CNF rồi đối chiếu với oracle.
8. **Kết luận và giới hạn.** Distance lớn riêng lẻ không buộc solver cấp vùng nhớ dài tương ứng. Số ứng viên vẫn tăng với kích thước graph, II và số PE. Allocation hoặc backend failure có thể làm một II unresolved. [Fixture](counterexamples/HIGH-02.json) · [Chứng minh miền mới](VERIFIED_MINIMUM_II.md).

## Từ witness tại một II đến chứng minh minimum

![Hình 10. Trạng thái và điều kiện tiến của hai vòng tìm kiếm](figures/svg/verified-search.svg)

Vòng trong phân biệt chứng minh UNSAT của CNF hiện tại với UNKNOWN. UNKNOWN có thể là việc solver dừng trước khi có kết luận. Pinned source gộp chúng trong nhánh else, xác nhận theo control flow. Stage 4 kiểm tra UNKNOWN bằng solver được ép trả `None`. Tương tự, test clock điều khiển một timeout trong allocator thật và xác nhận solver dừng tại II=2, chưa block mapping nào.

Vòng ngoài bắt đầu từ mII và chỉ tiến sau `PROVEN_INFEASIBLE`. Với một cạnh distance 0 và hai PE cô lập, II=1 thiếu hai slots cùng PE, nhưng II=2 cho producer chạy trước consumer trên cùng PE. Test kiểm tra trace `[1,2]`. Một kết quả `SEARCH_LIMIT_REACHED` chỉ nói về miền đã xét. Test `A\to A\; (d=1)` và B độc lập trên một PE với $R=0$ xác nhận nhánh cạn miền với cap bằng mII, và nhánh không có query với cap nhỏ hơn mII.

Một SAT witness được validate bằng absolute times. Một RA witness được kiểm tra trên folded mapping đúng convention. Định lý completeness giải thích vì sao việc dịch từng weak component bảo toàn cả live ranges và interference, kể cả giữa hai component khác nhau. [Sáu định lý](VERIFIED_MINIMUM_II.md) · [Trace theo hàm](CODE_WALKTHROUGH.md) · [Bảng evidence](FINAL_AUDIT_REPORT.md).

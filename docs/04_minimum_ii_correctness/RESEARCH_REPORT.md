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
| 08 · Kết luận | Kết quả áp dụng ở đâu và có bằng chứng nào? |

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

## Các phát hiện về miền, RA và lower bound

![Hình 7. Ba vị trí có thể làm mất II khả thi](figures/svg/other-cases.svg)

### MII-CE-002 — KMS có thể báo UNSAT ở II nhỏ nhất

1. **Kiến thức nền.** KMS chỉ cung cấp placement từ miền mobility đã cho. UNSAT luôn gắn với miền được mã hóa.
2. **Thuật toán gốc.** ASAP/ALAP theo critical path khóa các consumer của fan-out ở $t=1$.
3. **Vấn đề.** Fold miền đó có thể bỏ mọi đại diện khả thi. Đây là finding Stage 2 với hệ quả mới cho minimum có IR budget.
4. **Phản ví dụ.** $A\to B,C,D,E$, tất cả distance 0, $II=2$, $R=0$; PE0 nối hai chiều với PE1 và PE2, PE1/PE2 không nối nhau.
5. **Nguyên nhân.** KMS cho bốn consumer dùng ba slots ở $t=1$. Mỗi PE capacity 1, nên placement không tồn tại trong horizon 2.
6. **Hiệu chỉnh.** Complete domain cho phép hai consumer ở $t=2$. Dùng PE0 cho A ở $t=0$ và tránh ghi đè OR tại phase 1. Hai PE còn lại nhận các consumer ở $t=1$ và $t=2$.
7. **Kiểm chứng lại.** Brute force với horizon 2 không tìm được witness. Stage 4 quan sát A tại (0,0), B tại (1,1), D tại (2,1), E tại (1,2), C tại (2,2), theo dạng (PE,t). Delay là 1 hoặc 2. Simulator xác thực witness và không cần IR.
8. **Kết luận.** $ResII=2$ và witness ở $II=2$. Restricted UNSAT có thể làm mất minimum II. Kết quả này tái lập miền Stage 2, không suy ra thứ tự hay output tự nhiên của CLI. [Fixture](counterexamples/MII-CE-002.json) · [Audit Stage 2](../02_mapping_correctness/audit/03_kms_completeness.md).

### MII-CE-003 — Heuristic coloring có thể bác nhầm một witness

1. **Kiến thức nền.** Mỗi màu là một IR. Hai live ranges overlap tại cùng PE phải khác màu.
2. **Thuật toán gốc.** Một nhánh allocator official so $\mathrm{maxdegree}+1$ với số IR và gọi `exit(0)` nếu thiếu.
3. **Vấn đề.** $\mathrm{maxdegree}+1$ là upper bound của số màu cần, nên upper bound vượt budget chưa chứng minh infeasibility.
4. **Phản ví dụ.** Một PE, $R=2$, $II=5$. Operations 0,1,2,3,4 đặt lần lượt tại $t=0,1,2,3,4$. Cạnh $0\to2$, $1\to3$, $2\to4$ đều distance 0.
5. **Nguyên nhân.** Các producer 0, 1, 2 cần IR với khoảng $[0,2)$, $[1,3)$, $[2,4)$. Graph là đường 0–1–2. Vertex 1 có degree 2, nên heuristic đòi 3 màu dù 0 và 2 chia sẻ một register.
6. **Hiệu chỉnh.** Exact Stage 3 coloring tìm được hai màu và kiểm tra witness. Chỉ một quyết định exact infeasible cho phép block.
7. **Kiểm chứng lại.** Stage 3 pinned adapter tái hiện đường thoát trên graph này. Stage 4 test chạy mapping thật qua Stage 3, cho màu 0→1, 1→0, 2→1. Solver minimum chứng minh $II=5$ bằng resource bound 5 và witness tìm được ở 5.
8. **Kết luận.** Một mapping tại minimum có thể bị heuristic bác nhầm. Evidence là allocator-level và controlled, không chứng minh CLI luôn chọn mapping này. [Fixture](counterexamples/MII-CE-003.json) · [RA-CE-005](../03_register_allocation/counterexamples/RA-CE-005.json).

### MII-CE-004 — Recurrence path delay có thể làm start II quá cao

1. **Kiến thức nền.** Khi cộng các edge delays quanh cycle, absolute times triệt tiêu. Mẫu số của ratio là tổng iteration distance.
2. **Thuật toán gốc.** Official đi từ đích cạnh distance dương trong SCC, bỏ successor tên phi và lấy path latency. Start là max của RecII và ResII tính được.
3. **Vấn đề.** Dùng path delay trực tiếp không tính tổng distance ở mẫu số. Cách duyệt này cũng không liệt kê toàn bộ cycles.
4. **Phản ví dụ.** Cycle $0\to1\to2\to0$ có distances $0,0,2$. Ba PE nối đầy đủ hai chiều, $R=0$, $II=2$. Official fixture đặt node 0 tên phi, node 1 và 2 tên add.
5. **Nguyên nhân.** Path từ node 0 có các latency 1,2,3. Pinned method trả 3 mặc dù một cycle đi qua hai lần lặp.
6. **Hiệu chỉnh.** $RecII=\lceil3/2\rceil=2$. Đặt 0,1,2 trên PE0,PE1,PE2 tại $t=0,1,2$. Hai cạnh đầu có delay 1, cạnh cuối có delay $0+2\cdot2-2=2$. Mỗi PE chỉ có một operation và giữ OR đến lần đọc.
7. **Kiểm chứng lại.** Pinned `getStartingII()` in `REC 3`, `RES 1` rồi trả 3. Oracle và Stage 4 xác nhận minimum 2.
8. **Kết luận.** Pinned start bỏ II=2 trên input này khi đối chiếu với contract nghiên cứu. Trường hợp self-loop singleton bị bỏ đã được đọc từ source, nhưng ở unit latency ResII che bound của self-loop có distance dương. [Fixture](counterexamples/MII-CE-004.json) · [Audit source](audit/SOURCES.md).

## Từ witness tại một II đến chứng minh minimum

![Hình 6. Trạng thái và điều kiện tiến của hai vòng tìm kiếm](figures/svg/verified-search.svg)

Vòng trong phân biệt chứng minh UNSAT của CNF hiện tại với UNKNOWN. UNKNOWN có thể là việc solver dừng trước khi có kết luận. Pinned source gộp chúng trong nhánh else, xác nhận theo control flow. Stage 4 kiểm tra UNKNOWN bằng solver được ép trả `None`. Tương tự, test clock điều khiển một timeout trong allocator thật và xác nhận solver dừng tại II=2, chưa block mapping nào.

Vòng ngoài bắt đầu từ mII và chỉ tiến sau `PROVEN_INFEASIBLE`. Với một cạnh distance 0 và hai PE cô lập, II=1 thiếu hai slots cùng PE, nhưng II=2 cho producer chạy trước consumer trên cùng PE. Test kiểm tra trace `[1,2]`. Một kết quả `SEARCH_LIMIT_REACHED` chỉ nói về miền đã xét. Test `A\to A\; (d=1)` và B độc lập trên một PE với $R=0$ xác nhận nhánh cạn miền với cap bằng mII, và nhánh không có query với cap nhỏ hơn mII.

Một SAT witness được validate bằng absolute times. Một RA witness được kiểm tra trên folded mapping đúng convention. Định lý completeness giải thích vì sao việc dịch từng weak component bảo toàn cả live ranges và interference, kể cả giữa hai component khác nhau. [Sáu định lý](VERIFIED_MINIMUM_II.md) · [Trace theo hàm](CODE_WALKTHROUGH.md) · [Bảng evidence](FINAL_AUDIT_REPORT.md).

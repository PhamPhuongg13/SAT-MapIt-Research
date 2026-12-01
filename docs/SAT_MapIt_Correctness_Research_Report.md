# SAT-MapIt — Tổng kết kiểm chứng tính đúng đắn

*Mathematical Correctness Audit · Round 1 & Round 2 · 01/12/2026*

> **Câu hỏi nghiên cứu:** Trước khi cải tiến cách tìm nghiệm của SAT-MapIt, liệu các công thức đang sử dụng có thật sự mô tả đúng một mapping hợp lệ không?
>
> Nguyên tắc: **Correctness → Optimization.** Tài liệu này chỉ bàn về correctness, chưa tối ưu SAT solver hay thuật toán tìm kiếm.

## 1. Tổng quan kết quả kiểm chứng

Sau hai vòng kiểm định, toàn bộ 18 phương trình đã được phân loại. Bản formulation hiệu chỉnh được chấp nhận **trong phạm vi mô hình đã xác định**, không phải là chứng minh toàn bộ thuật toán mapping đúng hoặc tối ưu trên mọi CGRA.

```mermaid
flowchart TD
    A[18 phương trình được kiểm định] --> B[8 công thức được công nhận đúng]
    A --> C[10 công thức hiệu chỉnh hoặc làm rõ]
    C --> D[Lỗi hoặc thiếu sót trong paper]
    C --> E[Khác biệt trong implementation]
    B --> F[Verified formulation]
    D --> F
    E --> F
    classDef good fill:#dcfce7,stroke:#15803d,color:#14532d
    classDef revise fill:#fef3c7,stroke:#b45309,color:#78350f
    class B,F good
    class C,D,E revise
```

| Câu hỏi | Kết luận |
| --- | --- |
| Paper có sai không? | **Có vấn đề khi đọc theo đúng công thức in ra:** Eq. (4), (5), (6), (17), (18); thêm diễn giải sai về thời gian chờ ở Eq. (10) và claim KMS global superset thiếu điều kiện horizon. |
| Code của tác giả có sai không? | **Có lỗi đã xác nhận bằng thực thi** ở nhánh bảo toàn dữ liệu của back dependency. Các lỗi trình bày trong paper không nhất thiết tồn tại trong code. |
| Bản reproduction ban đầu có sai không? | Có: timing Eq. (6), bảo toàn dữ liệu Eq. (17), đổi quy ước iteration nhưng chưa đổi Eq. (18), và thiếu miền ứng viên KMS khi II > H. |
| Các lỗi trong mô hình đã chọn đã có hướng sửa chưa? | Có. `src/cgra_verified.py` là bản implementation hiệu chỉnh dùng làm nền tảng. |
| Có thể tuyên bố thuật toán SAT-MapIt hoàn toàn đúng chưa? | Không. Corrected fixed-II mapper đã có existence-completeness proof trong stated model; finite registers, routing, latency tổng quát và optimality toàn thuật toán chưa được chứng minh. |

**Bằng chứng closure:** 149/149 pytest items PASS; official fixed-II schedule-to-constraints pipeline và Lite KMS chạy tại pinned commits. 130 fixed mappings Stage 1 và 216 fixed mappings Stage 2 được đối chiếu với oracle. Đây là các đơn vị coverage khác nhau; proof và phạm vi giả thiết mới là căn cứ cho kết luận tổng quát.

---

## 2. Mô hình và các giả thiết

Một literal $x_{n,p,c,it}$ có giá trị True nghĩa là node $n$ được đặt trên PE $p$, ở kernel cycle $c$ và KMS iteration $it$.

| Ký hiệu | Ý nghĩa |
| --- | --- |
| $II$ | Initiation Interval: khoảng cách giữa hai lần bắt đầu iteration liên tiếp |
| $t_n$ | Thời điểm thực của node trong một lịch tham chiếu |
| $c_n$ | Cycle trong kernel, từ 0 đến II−1 |
| $it_n$ | Nhãn iteration của KMS, không phải số lần chạy động của node |
| $d$ | Iteration distance trên cạnh DFG $(s,dest,d)$; 0 là ordinary dependency, 1 là back dependency thông thường |
| $\Delta$ | Thời gian thực từ source đến lần thực thi consumer cần giá trị đó |
| $L(n)$ | Tập literal ứng viên của node $n$ |

Ba nhóm ràng buộc có ý nghĩa như sau:

```mermaid
flowchart LR
    C1[C1: Mỗi node đúng một vị trí] --> F[Mapping hợp lệ trong mô hình]
    C2[C2: Không tranh chấp PE và cycle] --> F
    C3[C3: Đúng thời gian, kết nối và dữ liệu] --> F
```

Một mapping SAT mới chỉ thỏa các ràng buộc đã encode. Nếu công thức thiếu điều kiện, SAT có thể chấp nhận mapping sai (**false acceptance**). Nếu công thức cấm quá nhiều, SAT có thể loại một mapping đúng (**false rejection**). Nếu toàn bộ miền được xét không còn nghiệm vì lỗi đó, ta có thể gặp false UNSAT.

**Giả thiết của audit:** operation latency = 1, dependency delay nằm trong $[1,II]$, PE đồng nhất có một operation mỗi cycle, kết nối trực tiếp theo hướng source → destination hoặc cùng PE, output register không bị ghi đè giữa hai endpoint, còn internal register chưa bị giới hạn số lượng. Giới hạn delay không quá II là giới hạn formulation, không phải định luật vật lý chung.

---

## 3. Nhóm A — 8 công thức được công nhận đúng

Các công thức sau có cấu trúc toán học đúng trong mô hình đã chọn. Những điều kiện đầu vào được nêu rõ để không hiểu nhầm rằng chúng tự đảm bảo toàn bộ mapping đúng.

| Eq. | Nội dung | Vì sao chấp nhận? |
| --- | --- | --- |
| (1) | Ví dụ Boolean/CNF | Phép tách conjunction giữ nguyên logic. |
| (3) | Mapping literals | Liệt kê một ứng viên cho mỗi tổ hợp occurrence trong KMS và PE. |
| (7) | Neighborhood function | Ba trường hợp: cùng PE, PE kề khác nhau, không kết nối; giả thiết cùng PE được phép, không cần khai báo self-loop trong topology. |
| (11) | Gamma | Nếu delay = 1, chỉ cần chọn đúng cặp literal có kết nối; không có cycle trung gian. |
| (13) | Zeta = Zeta1 OR Zeta2 | Chỉ cần một trong hai cơ chế lưu giữ giá trị khả dụng. |
| (14) | Zeta1 | Cùng PE có thể giữ giá trị trong internal register; chưa xét thiếu thanh ghi. |
| (15) | Tập B | Chọn các cặp cùng PE trong miền đã lọc timing. |
| (16) | Zeta2 | Chọn source và destination đồng thời cấm mọi literal gây ghi đè thuộc tập V đúng. |

**Cần chú ý:** Eq. (16) đúng về logic nhưng phụ thuộc vào Eq. (17). Nếu tập V sai, Zeta2 vẫn có thể nhận mapping không hợp lệ. Tương tự, Gamma đúng khi cặp đã được kiểm tra timing và được phân loại bằng true delay.

---

## 4. Nhóm B — 10 công thức được hiệu chỉnh hoặc làm rõ

Không nên nói “paper sai 10 công thức”. Nhóm này bao gồm cả lỗi trình bày, lỗi thật sự về semantics, công thức làm rõ và lỗi chỉ xuất hiện trong code reproduction.

| Eq. | Paper | Official code (SHA đã kiểm tra) | Reproduction / correction |
| --- | --- | --- | --- |
| (2) | Cận dưới đúng dưới giả thiết | RecII chưa tổng quát theo cycle distance, bỏ singleton SCC theo audit | Bổ sung whole-cycle recurrence bound |
| (4) | Điều kiện M(n) trong lời định nghĩa mâu thuẫn với Exactly One và ví dụ | Xét mọi cặp, đúng | AMO đúng; chuẩn hóa công thức |
| (5) | Tập V(n,m) thiếu điều kiện cùng slot | Nhóm theo PE, cycle, đúng | Code đã đúng; bổ sung điều kiện vào công thức |
| (6) | Điều kiện khác iteration thiếu chiều | Xử lý chiều cho ordinary edge | Bổ sung chiều, thống nhất bằng true delay |
| (8) | Ký hiệu tập KMS mơ hồ; prose nói xét từng DFG edge | OR theo từng edge | Viết rõ OR trong một edge, AND giữa các edge |
| (9) | Phân nhánh hợp lý nếu distance là true delay | Có nhánh xử lý residue 0, nhưng có trường hợp loại nghiệm | Phân loại theo true delay, kể cả II = 1 |
| (10) | Modulo đúng, diễn giải là thời gian chờ không luôn đúng | Xử lý riêng residue 0, chưa đầy đủ mọi trường hợp | Tách modulo residue và true delay |
| (12) | Không ghi temporal filter ngay trong tập A | Lọc timing trước | Viết rõ P_e, A_e, B_e |
| (17) | Khoảng tuyến tính sai khi wrap-around; same-PE predicate nằm trong prose | Ordinary wrap được xử lý; nhánh back-edge non-wrap có lỗi riêng | Dùng các bước thời gian tuần hoàn thực |
| (18) | Có dạng forward nhưng Table 2/Eq. (3) dùng reverse; từ chối edge 7→3 của running example | Official dùng forward convention nhất quán cho temporal branch | Code cũ dùng reverse convention nhưng chép nguyên Eq. (18); đã sửa |

Ngoài 18 equation còn có lỗi miền KMS của reproduction khi II > H, được xử lý riêng ở mục 7.

---

## 5. Các vấn đề trong paper — 6 phát hiện

Các phản ví dụ dưới đây minh họa tính đúng/sai của điều kiện được xét. Chúng không tự động chứng minh toàn bộ paper hoặc official solver sai. Nguồn paper: Section 4.2, trang 8:10–8:12 của bản ACM (DOI ở cuối tài liệu).

### 5.1. Eq. (4) — Exactly One: thiếu các cặp cần loại trừ

Mỗi node chỉ được chọn một vị trí. Paper sử dụng:

$$
\phi(n)=\bigvee_{x\in L(n)}x
$$

$$
\alpha(n)=\bigwedge_{(x,y)\in M(n)}\neg(x\land y)
$$

$$
\beta(n)=\phi(n)\land\alpha(n).
$$

Khung OR + AND này đúng. Vấn đề nằm ở phần mô tả $M(n)$, yêu cầu $p_1\ne p_2$, $c_1\ne c_2$ và $it_1\ne it_2$ đồng thời. Thực tế chỉ cần hai literal khác nhau là đã phải cấm chọn đồng thời.

Ví dụ hai candidate cùng node nhưng khác PE, giống chính kiểu literal trong Eq. (3):

| Literal | PE | Cycle | Iteration | Giá trị |
| --- | --- | --- | --- | --- |
| $x$ | 0 | 1 | 1 | True |
| $y$ | 1 | 1 | 1 | True |

Hai literal không thỏa điều kiện khác cycle và iteration nên có thể không được đưa vào AMO nếu đọc phần định nghĩa theo nghĩa đen. C1 nhận hai vị trí cho cùng node; C2 cũng không loại cặp này vì khác PE.

**Sửa:**

$$
M'(n)=\{(x,y):x,y\in L(n),\ x\prec y\}.
$$

Tương đương:

$$
\boxed{\sum_{x\in L(n)}x=1.}
$$

OR buộc ít nhất một literal True; AMO buộc không thể có hai literal True. **Paper có thiếu sót trong trình bày, chính ví dụ C1 trong paper và official code đã dùng tất cả các cặp. Bản reproduction cũng đã encode AMO đúng.**

### 5.2. Eq. (5) — Resource constraint: cấm cả trường hợp hợp lệ

C2 chỉ được cấm hai node chiếm **cùng PE, cùng modulo cycle**, không phụ thuộc iteration label.

| Cycle | PE0 | PE1 |
| --- | --- | --- |
| 0 | a | — |
| 1 | — | b |

Mapping trên hợp lệ với C2. Nhưng tập $V(n,m)$ in trong paper chỉ liệt kê cặp literal theo thứ tự và membership, thiếu predicate cùng PE/cycle. Do đó đọc theo nghĩa đen có thể cấm cả a và b ở hai slot khác nhau.

**Sửa:**

$$
V'(n,m)=\{(x,y):x\in L(n),y\in L(m),\ p(x)=p(y),\ c(x)=c(y)\}.
$$

$$
\boxed{\sum_{x:\,p(x)=p,\,c(x)=c}x\le1.}
$$

Chứng minh: mỗi resource slot có nhiều nhất một literal True, chính là định nghĩa không tranh chấp slot. Với C1, cách viết theo slot cũng tương đương cấm từng cặp thuộc hai node khác nhau. **Official code và reproduction đều đã dùng điều kiện đúng.**

### 5.3. Eq. (6) — Ordinary dependency: sai chiều thời gian

Paper yêu cầu hai literal lệch nhiều nhất một iteration, rồi kiểm tra:

$$
\begin{cases}
c_d\le c_s,&it_s\ne it_d,\\
c_d>c_s,&it_s=it_d.
\end{cases}
$$

Điều kiện $it_s\ne it_d$ chỉ biết hai nhãn khác nhau, không biết source thực thi trước hay sau consumer.

Dùng **forward convention** của paper/official: $t=it\cdot II+c$. Chọn $II=3$, source $(c_s,it_s)=(2,1)$ và consumer $(c_d,it_d)=(0,0)$.

| Thời điểm thực | 0 | 1 | 2 | 3 | 4 | 5 |
| --- | --- | --- | --- | --- | --- | --- |
| Node | D | — | — | — | — | S |

Eq. (6) nhận vì $0\le2$ và $1\ne0$, nhưng $\Delta=0-5=-5$. Consumer đang đọc dữ liệu trước khi source tạo ra nó.

**Sửa forward convention:** nhánh wrap phải là $it_d=it_s+1$. Với reverse convention của bản reproduction, điều kiện tương ứng là $it_s=it_d+1$.

**Kết luận:** paper thiếu chiều; official ordinary-edge code đã xử lý chiều đúng. Reproduction ban đầu sai, bản verified đã sửa.

### 5.4. Eq. (10) — Modulo distance không phải lúc nào cũng là thời gian chờ

Paper tính:

$$
D_{mod}=(c_d-c_s+II)\bmod II.
$$

Công thức này hoàn toàn đúng nếu hiểu là **phần dư modulo**, nhưng không luôn bằng thời gian chờ thực.

Ví dụ $II=4$, source chạy ở $t=2$, consumer chạy ở $t=6$:

| Thời gian thực | 2 | 3 | 4 | 5 | 6 |
| --- | --- | --- | --- | --- | --- |
| Kernel cycle | 2 | 3 | 0 | 1 | 2 |
| Node | S | — | — | — | D |

$\Delta=4$, trong khi $D_{mod}=0$. Cùng modulo cycle không có nghĩa là hai lần thực thi diễn ra cùng thời điểm.

Sau khi đã kiểm tra $1\le\Delta\le II$, ta có:

$$
\Delta=\begin{cases}D_{mod},&D_{mod}>0,\\II,&D_{mod}=0.\end{cases}
$$

Tại $II=1$, delay hợp lệ luôn bằng 1 nhưng residue bằng 0. Do đó Gamma/Zeta phải phân loại theo $\Delta$, không phải residue. Đây là lý do cần làm rõ cả Eq. (9) lẫn Eq. (10).

### 5.5. Eq. (17) — Data preservation: không xử lý wrap-around

Nếu source và destination khác PE, source phải giữ kết quả trên output register cho đến khi consumer đọc nó. Một operation khác ở giữa có thể ghi đè dữ liệu.

Paper dùng khoảng tuyến tính:

$$
c_s<c_k<c_d.
$$

Xét $II=3$, source tại cycle 2, destination tại cycle 1 của lần tiếp theo. Đường thời gian đúng là:

```mermaid
flowchart LR
    S[Cycle 2: Source] --> X[Cycle 0: Operation X] --> D[Cycle 1: Destination]
    classDef bad fill:#fee2e2,stroke:#dc2626,color:#991b1b
    class X bad
```

| Kernel cycle theo thứ tự thời gian | 2 | 0 | 1 |
| --- | --- | --- | --- |
| PE0 | S | X | — |
| PE1 | — | — | D |

X ghi đè output register của PE0 trước khi D đọc. Tuy nhiên không có $c_k$ nào thỏa $2<c_k<1$. Tập V rỗng nên công thức có thể nhận mapping sai. Same-PE predicate cũng cần ghi trực tiếp vào định nghĩa V, thay vì chỉ nêu trong prose.

**Sửa:** dùng các cycle trung gian theo thời gian thực.

$$
Q=\{(c_s+k)\bmod II:1\le k<\Delta\}.
$$

$$
\boxed{V=\{z\in L:p(z)=p_s,\ c(z)\in Q\}.}
$$

Chứng minh: bước thời gian thứ $k$ sau source có đúng phase $(c_s+k)\bmod II$. Mọi bước giữa hai endpoint tương ứng một phase cần bảo vệ; và do $\Delta\le II$, không có phase trung gian lặp lại. Với ví dụ này, $Q=\{0\}$, nên X bị cấm.

### 5.6. Eq. (18) — Không nhất quán với reverse labels của running example

Printed Eq. (18) yêu cầu:

$$
\begin{cases}
c_d\le c_s,&it_s=it_d,\\
c_d>c_s,&it_s>it_d.
\end{cases}
$$

Nhưng Table 2, Eq. (3), Figure 3 và satisfying literals dùng reverse folding. Back edge $7\to3$ có source `(c=0,it=0,t=2)`, destination `(c=1,it=1,t=0)`, `d=1`, `II=3`. True delay là:

$$\Delta=0+3-2=1.$$

Dependency hợp lệ, trong khi printed Eq. (18) từ chối vì `0 > 1` sai. Công thức in ra đúng nếu đọc bằng forward labels, nhưng paper không dùng forward labels trong chính example đó. Đây là paper formulation inconsistency, không phải lỗi của official temporal branch vì official sinh forward KMS.

**Kết luận về paper:** Eq. (4), (5) có thiếu sót ở định nghĩa tập; Eq. (6), (17), (18) có phản ví dụ timing/preservation/convention; Eq. (10) sai ở diễn giải true wait chứ không sai phép modulo. Eq. (8), (9), (12) được viết lại để làm rõ semantics. Không đánh đồng mọi lỗi với lỗi implementation thực thi.

---

## 6. Các vấn đề trong implementation chính thức

### 6.1. Lỗi đã xác nhận: back-edge preservation trong trường hợp không wrap

Source: [`mapper/mapper.py`, dòng 466–485](https://github.com/CristianTirelli/SAT-MapIt/blob/82c30993b087fb1b836f7e5d485bcc6db04b6fe7/mapper/mapper.py#L466-L485) tại official SHA `82c30993b087fb1b836f7e5d485bcc6db04b6fe7`.

Trong nhánh `it1 > it2 and cs < cd`, khi distance > 1, code lại sử dụng hai khoảng dành cho wrap-around:

```python
for ci in range(cs + 1, II):
    ...
for ci in range(0, cd):
    ...
```

Xét back edge có $d=1$, $II=4$ và forward labels $it_s=1$, $it_d=0$, $c_s=0$, $c_d=2$.

$$
\Delta=(it_d-it_s+d)II+c_d-c_s=2.
$$

| Thời gian thực | 4 | 5 | 6 | 7 |
| --- | --- | --- | --- | --- |
| Kernel cycle | 0 | 1 | 2 | 3 |
| PE0 | S | — | — | — |
| PE1 | — | — | D của iteration kế tiếp | — |

Source và consumer khác PE, có kết nối trực tiếp. Chỉ cycle 1 trên PE0 cần được giữ trống. So sánh:

| Cycle | 0 (source) | 1 (trung gian) | 2 (destination phase) | 3 |
| --- | --- | --- | --- | --- |
| Đúng | Không cấm | Cấm ghi đè | Không cấm | Không cấm |
| Official code | **Cấm** | Cấm | Cấm | Cấm |

Official tính $\{1,2,3\}\cup\{0,1\}=\{0,1,2,3\}$. Cycle 0 chứa S, nhưng cũng bị yêu cầu trống: mâu thuẫn.

```mermaid
flowchart TD
    A[Miền ứng viên cố định hợp lệ] --> B[C1 và C2: SAT]
    B --> C[Official C3: cấm cả source cycle]
    B --> D[Verified C3: chỉ bảo vệ cycle 1]
    C --> E[UNSAT sai trong miền kiểm thử]
    D --> F[SAT]
    classDef bad fill:#fee2e2,stroke:#dc2626,color:#991b1b
    classDef good fill:#dcfce7,stroke:#15803d,color:#14532d
    class E bad
    class F good
```

**Bằng chứng thực thi Round 2:** test dựng DFG nhỏ có cả back edge này và một ordinary edge độc lập hợp lệ, cấp một miền literal cố định cho các hàm C1, C2, C3 của official mapper. Official C1+C2 cho SAT; sau C3, Z3 cho UNSAT. Bản verified tương đương cho SAT với Glucose3. Test pin đúng official commit và được ghi PASS trong log.

Đây là **lỗi implementation đã được tái hiện ở cấp constraint encoding**, không chỉ là lỗi trình bày của paper. Test sử dụng miền ứng viên dựng sẵn, không chạy trọn compiler pipeline từ C/LLVM đến mapping; chưa chứng minh một benchmark thực tế bị tăng II hay toàn bộ thuật toán thất bại.

**Sửa tối thiểu** cho nhánh này: `range(cs + 1, cd)`. **Sửa thống nhất** trong verified formulation: dùng $Q$ theo true delay ở mục 5.5, không cần phân riêng non-wrap/wrap/full-period cho tập bảo vệ.

### 6.2. Các hạn chế khác trong official code

| Vấn đề | Mức bằng chứng |
| --- | --- |
| RecII chưa tổng quát theo tổng iteration distance của whole cycle và bỏ singleton SCC | Đối chiếu source và cận dưới toán học; helper tổng quát đã được kiểm thử. Không tuyên bố mọi input official đều bị ảnh hưởng. |
| Bỏ same-PE khi modulo residue = 0 | Source-level finding; ứng viên đáng xét là self-loop recurrence. Với hai node phân biệt cùng PE/cycle, C2 vốn đã loại, nên không được dùng trường hợp này làm phản ví dụ. Chưa có pinned integration test riêng chứng minh ảnh hưởng toàn mapper như mục 6.1. |
| II = 1, cross-PE residue = 0 | Verified formulation xử lý bằng Gamma. Không suy diễn từ sai phân loại rằng mọi mapping official đều sai; phạm vi lỗi cần xét từng nhánh. |

Phát hiện mục 6.1 là bằng chứng mạnh nhất hiện có về lỗi chính thức. Chưa khảo sát toàn bộ literature để khẳng định đây là phát hiện mới trên thế giới.

---

## 7. Các lỗi trong bản reproduction

### 7.1. Eq. (18) — Đổi convention nhưng không đổi công thức

Paper running example và reproduction dùng reverse labels; official code dùng forward labels. Cả hai convention biểu diễn được lịch thời gian, nhưng thứ tự nhãn trái ngược nhau. Printed Eq. (18) có dạng forward nên vừa sai với example của paper, vừa sai khi reproduction chép nguyên sang reverse convention.

| Convention | Công thức thời gian | Chiều iteration khi thời gian tăng |
| --- | --- | --- |
| Forward | $t=it\cdot II+c$ | it tăng qua mỗi chu kỳ |
| Reverse | $t=H-(it+1)II+c$ | it giảm qua mỗi chu kỳ |

Với reverse folding, công thức tổng quát cho cạnh distance $d$ là:

$$
\boxed{\Delta=t_d+dII-t_s=(it_s-it_d+d)II+c_d-c_s.}
$$

Áp dụng giới hạn $1\le\Delta\le II$ suy ra:

$$
\begin{cases}
it_s=it_d-d,&c_d>c_s,\\
it_s=it_d+1-d,&c_d\le c_s.
\end{cases}
$$

Chứng minh ngắn: $c_d-c_s$ nằm giữa $-(II-1)$ và $II-1$. Nếu hiệu cycle dương, hệ số của II phải bằng 0 để delay nằm trong một chu kỳ; nếu hiệu cycle không dương, hệ số phải bằng 1. Đây là hai trường hợp cần và đủ.

| Điều kiện | Ordinary d=0 | Back edge d=1 |
| --- | --- | --- |
| $c_d>c_s$ | $it_s=it_d$ | $it_s=it_d-1$ |
| $c_d\le c_s$ | $it_s=it_d+1$ | $it_s=it_d$ |

Ví dụ reverse: $II=3$, source $(0,1)$, destination $(1,0)$, $d=1$. Code cũ nhận do $it_s>it_d$; thực tế $\Delta=7>3$, vi phạm mô hình. Bản verified từ chối. Đảo hai iteration labels cho $\Delta=1$, code cũ lại từ chối còn verified nhận. Chính edge $7\to3$ của running example là trường hợp thứ hai, nên kết luận Stage 1 “Eq. (18) paper đúng” được đính chính.

### 7.2. KMS — Folding đúng nhưng miền ứng viên thiếu

Hai node a, b độc lập, một PE, $H=1$, $II=2$. MS ban đầu cho cả hai cùng ứng viên $t=0$.

| Miền | Candidate cycles của a | Candidate cycles của b | Kết quả |
| --- | --- | --- | --- |
| KMS cũ | {1} | {1} | C2 bắt buộc xung đột, UNSAT |
| KMS mở rộng | {0,1} | {0,1} | Có thể đặt a và b ở hai cycle khác nhau |

```mermaid
flowchart LR
    A[MS: a và b ở t=0] --> B[KMS cũ: chỉ 1 phase]
    A --> C[Mở rộng deadline tới II]
    C --> D[KMS mới: đủ 2 phase trong ví dụ]
```

**Sửa:** với $S=\max(0,II-H)$, mở rộng MS liên tục bằng

$$
MS_{II}(n)=\{t+s:t\in MS(n),\ 0\le s\le S,\ s\in\mathbb Z\}.
$$

Nếu MS là khoảng nguyên $[a,b]$, miền mới là $[a,b+S]$ (với common deadline được nới và các giả thiết ASAP/ALAP của audit). Sau đó fold bằng cùng một reference H:

$$
c=(t-H)\bmod II,\qquad it=\left\lfloor\frac{H-1-t}{II}\right\rfloor.
$$

Phép nghịch đảo là $t=H-(it+1)II+c$. Euclidean division chứng minh tính một-một. Giữ H gốc làm mốc folding có thể sinh iteration label âm sau khi mở rộng; điều này không sai vì inverse và true delay vẫn nhất quán.

**Phạm vi chứng minh:** đầy đủ đối với extended mobility interval của một zero-distance DAG, không khẳng định MS/KMS chứa mọi schedule khả thi toàn cục. Cả hai lỗi ban đầu Eq. (6), (17) cũng đã được correction trong reproduction; bản `cgra_verified.py` tiếp tục thống nhất timing và preservation.

---

## 8. Hệ thống công thức sau hiệu chỉnh

Phần này gom các correction thành một trình tự dễ áp dụng, thay vì đọc các equation rời rạc.

```mermaid
flowchart TD
    A[MS và KMS] --> B[Mapping literals L]
    B --> C[C1 và C2]
    B --> D[True delay và temporal candidate P]
    D --> E[Connectivity sets A và B]
    E --> F[Gamma nếu delay = 1]
    E --> G[Zeta nếu delay lớn hơn 1]
    G --> H[Same-PE storage hoặc bảo vệ output]
    F --> I[C3 theo từng DFG edge]
    H --> I
    C --> J[Full formula]
    I --> J
```

### 8.1. Lower bound — Eq. (2)

$$
ResII=\left\lceil\frac{|N|}{|PE|}\right\rceil
$$

$$
RecII=\max_{l}\left\lceil\frac{\sum_{n\in l}latency(n)}{\sum_{e\in l}distance(e)}\right\rceil
$$

$$
mII=\max(ResII,RecII).
$$

Với resource đồng nhất, $|N|\le |PE|II$. Cộng các bất đẳng thức precedence trên một directed recurrence cycle làm các start time triệt tiêu, thu được tổng latency $\le II$ nhân tổng iteration distance. Do đó phải xét **cả cycle**, không phải từng cạnh riêng lẻ. Với positive latency, recurrence có tổng distance 0 không có II hữu hạn. RecII là 0 nếu không có recurrence. Đây là cận dưới, chưa phải chứng minh đạt được minimum II.

### 8.2. C1 và C2

$$
C_1:\quad\forall n,\quad \sum_{x\in L(n)}x=1.
$$

$$
C_2:\quad\forall(p,c),\quad\sum_{x:\,p(x)=p,\,c(x)=c}x\le1.
$$

### 8.3. Timing và connectivity cho từng cạnh

Với cạnh $e=(s,dest,d)$:

$$
\Delta_e=(it_s-it_d+d)II+c_d-c_s.
$$

$$
P_e=\{(x_s,x_d)\in L(s)\times L(dest):1\le\Delta_e\le II\}.
$$

$$
N(p_s,p_d)=\begin{cases}
1,&p_s=p_d,\\
2,&p_s\ne p_d\text{ và có kết nối trực tiếp }p_s\to p_d,\\
0,&\text{còn lại}.
\end{cases}
$$

$$
A_e=\{(x_s,x_d)\in P_e:N(p_s,p_d)>0\},\qquad B_e=\{(x_s,x_d)\in P_e:N(p_s,p_d)=1\}.
$$

### 8.4. Gamma và Zeta

| Trường hợp | Điều kiện | Ý nghĩa |
| --- | --- | --- |
| Gamma | $\Delta=1$ | Consumer đọc ngay cycle kế tiếp; không có intermediate cycle |
| Zeta1 | $\Delta>1$, cùng PE | Có thể lưu trong internal register |
| Zeta2 | $\Delta>1$, kết nối trực tiếp/cùng PE | Output register không bị ghi đè trong các cycle trung gian |

Đặt $Q_e=\{(c_s+k)\bmod II:1\le k<\Delta_e\}$ và $V_e=\{z\in L:p(z)=p_s,c(z)\in Q_e\}$, phụ thuộc cặp literal đang xét.

Định nghĩa term hợp lệ cho mỗi cặp trong $A_e$:

$$
G_e=x_s\land x_d\qquad(\Delta_e=1).
$$

$$
Z_e^1=x_s\land x_d\qquad(\Delta_e>1,\ (x_s,x_d)\in B_e).
$$

Ngoài điều kiện của Zeta1, $Z_e^1$ là False.

$$
Z_e^2=x_s\land x_d\land\bigwedge_{z\in V_e}\neg z\qquad(\Delta_e>1).
$$

$$
T_e(x_s,x_d)=\begin{cases}G_e,&\Delta_e=1,\\Z_e^1\lor Z_e^2,&\Delta_e>1.\end{cases}
$$

### 8.5. Công thức tổng hợp — Eq. (8) làm rõ

$$
C_3(e)=\bigvee_{(x_s,x_d)\in A_e} T_e(x_s,x_d).
$$

$$
\boxed{F=C_1\land C_2\land\bigwedge_{e\in E}C_3(e).}
$$

**Tại sao đúng trong fixed domain?** C1 chọn duy nhất một literal cho mỗi node; C2 loại tranh chấp slot. Vì cặp được chọn trên mỗi edge là duy nhất, OR của các term cho edge đúng khi và chỉ khi cặp đó thỏa timing, connectivity và cơ chế lưu giữ dữ liệu. AND trên mọi edge buộc mọi dependency đều hợp lệ. Tseitin encoding bảo toàn tính tương đương sau khi chiếu nghiệm lên mapping variables.

Gọi $P(M)$ là semantics hợp lệ của mapping M trong mô hình này, và $a$ là các biến phụ CNF, ta có:

$$
\boxed{(\exists a:\ F_{CNF}(M,a))\iff P(M).}
$$

Chiều từ trái sang phải là soundness; chiều ngược là completeness **trong miền literal cho trước**. Chứng minh này không đảm bảo miền literal chứa mọi mapping hợp lệ toàn cục và không kiểm tra số lượng register hữu hạn.

---

## 9. Bằng chứng kiểm thử và phạm vi kết luận

### 9.1. Kết quả kiểm thử

| | Round 1 | Round 2 formula closure | Stage 2 fixed-II closure |
| --- | ---: | ---: | ---: |
| Numbered equations đã phân loại | 18 | 18 | 18 |
| PROVEN_CORRECT | 10 | 8 | 8 |
| CORRECTED_AND_PROVEN | 7 | 10 | 10 |
| AMBIGUOUS_SPECIFICATION | 1 | 0 | 0 |
| Pytest items PASS | 98 | 114 | 149 |
| Fixed mappings đối chiếu | 64 | 130 | 130 + 216 |

Thay đổi 10 → 8 công thức đúng trực tiếp là do phân loại lại sau làm rõ và hiệu chỉnh, không phải phát hiện thêm hai lỗi chắc chắn trong paper. Round 2 bao phủ thêm II=1, self-loop, back edge, nhiều iteration, wrap, full-period, directed connectivity, fan-in và fan-out. Các test hữu hạn củng cố proof, không thay thế proof.

### 9.2. Cách tái lập

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-audit.txt

git clone https://github.com/CristianTirelli/SAT-MapIt.git /tmp/sat-mapit-official
git -C /tmp/sat-mapit-official checkout --detach 82c30993b087fb1b836f7e5d485bcc6db04b6fe7
git clone https://github.com/CristianTirelli/SAT-MapIt-Lite.git /tmp/sat-mapit-lite
git -C /tmp/sat-mapit-lite checkout --detach 65f042e4f1e8cf488b366cbc58a5daeea9a308f4
SAT_MAPIT_OFFICIAL_DIR=/tmp/sat-mapit-official \
SAT_MAPIT_LITE_DIR=/tmp/sat-mapit-lite \
.venv/bin/python -m pytest -vv
```

Nếu thiếu một pinned checkout, integration tương ứng sẽ skip; không được ghi 149/149 nếu lần chạy thực tế có skip. Các dependency theo file requirements của repo; không tuyên bố môi trường được khóa tuyệt đối vì `python-sat` trong requirements gốc chưa pin version.

### 9.3. Giới hạn của kết quả

- Original critical-path KMS không globally complete. Corrected finite horizon đã có existence-completeness proof chỉ trong stated fixed-II model.
- Multi-cycle operation latency, dependency delay dài hơn II, kiến trúc heterogeneous.
- Finite register allocation, multi-hop routing và tính khả thi trên phần cứng thật.
- Chiến lược tìm II nhỏ nhất và tối ưu runtime/CNF. Tất cả đều ngoài phạm vi giai đoạn này.

**Correctness Lock có phạm vi:** chấp nhận hệ thống công thức hiệu chỉnh cho fixed-domain, unit-latency, one-period-delay, register-oblivious SAT mapping. Không biến kết luận này thành “SAT iff hardware executable” hay “đã chứng minh minimum II toàn cục”.

---

## 10. Nguồn và provenance

- Paper gốc: C. Tirelli và cộng sự, *SAT-based Exact Modulo Scheduling Mapping for Resource-Constrained CGRAs*, ACM JETC 20(3), 2024. [DOI: 10.1145/3663675](https://doi.org/10.1145/3663675). Section 4.1–4.3, trang 8:8–8:13. Bản PDF ACM được đối chiếu khi tổng hợp; Codex audit dùng bản [arXiv:2402.12834](https://arxiv.org/abs/2402.12834).
- Research base: `523978670e379bac5c2d11c19b45baa59aee53a8`.
- [Round 1 checkpoint](https://github.com/PhamPhuongg13/SAT-MapIt-Research/commit/a73add2c0417b7156ae84087cc22e0a87ef2f1e3).
- [Round 2 checkpoint](https://github.com/PhamPhuongg13/SAT-MapIt-Research/commit/5b83356943e2c19197e21fa1a59499b9ea36d81f).
- Official SAT-MapIt: `82c30993b087fb1b836f7e5d485bcc6db04b6fe7`; Lite tham chiếu trong audit: `65f042e4f1e8cf488b366cbc58a5daeea9a308f4`.
- [Closure report](https://github.com/PhamPhuongg13/SAT-MapIt-Research/blob/5b83356943e2c19197e21fa1a59499b9ea36d81f/docs/audit/CLOSURE_REPORT.md) · [Verified formulation](https://github.com/PhamPhuongg13/SAT-MapIt-Research/blob/5b83356943e2c19197e21fa1a59499b9ea36d81f/docs/audit/VERIFIED_FORMULATION.md).
- [Verified implementation](https://github.com/PhamPhuongg13/SAT-MapIt-Research/blob/5b83356943e2c19197e21fa1a59499b9ea36d81f/src/cgra_verified.py) · [Oracle](https://github.com/PhamPhuongg13/SAT-MapIt-Research/blob/5b83356943e2c19197e21fa1a59499b9ea36d81f/tests/reference_oracle.py).
- [Official back-edge integration test](https://github.com/PhamPhuongg13/SAT-MapIt-Research/blob/5b83356943e2c19197e21fa1a59499b9ea36d81f/tests/test_official_backedge_integration.py) · [Extended differential test](https://github.com/PhamPhuongg13/SAT-MapIt-Research/blob/5b83356943e2c19197e21fa1a59499b9ea36d81f/tests/test_extended_differential.py).
- [Audit results](https://github.com/PhamPhuongg13/SAT-MapIt-Research/blob/5b83356943e2c19197e21fa1a59499b9ea36d81f/results/audit_results.json) · [Counterexamples](https://github.com/PhamPhuongg13/SAT-MapIt-Research/blob/5b83356943e2c19197e21fa1a59499b9ea36d81f/results/counterexamples.json) · [Execution log](https://github.com/PhamPhuongg13/SAT-MapIt-Research/blob/5b83356943e2c19197e21fa1a59499b9ea36d81f/results/test_execution.log).

Các sơ đồ và bảng timeline trong tài liệu là minh họa tự xây dựng từ công thức và phản ví dụ, không phải hình chép từ paper. Research Supervisor đã đọc source, proof, oracle và log tại checkpoint Round 2; số liệu thực thi là kết quả Codex ghi nhận, chưa tự chạy lại toàn bộ suite trong phiên review.

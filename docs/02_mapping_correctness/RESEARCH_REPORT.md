# SAT-MapIt Research — Stage 2: Mapping Correctness

**Chủ đề:** Kiểm chứng tính đúng đắn của MS, KMS và SAT Mapping tại một Initiation Interval cố định.

**Trạng thái:** Đã nghiệm thu trong phạm vi mô hình nghiên cứu.  
**Checkpoint:** `391f2b5035851aff6d76dfafb0a6c8d1400c2b7b`  
**Paper:** *SAT-based Exact Modulo Scheduling Mapping for Resource-Constrained CGRAs*, Tirelli et al., 2024 — [DOI: 10.1145/3663675](https://doi.org/10.1145/3663675).

---

## 1. Vấn đề nghiên cứu

Ở Stage 1, chúng ta đã kiểm chứng và hiệu chỉnh các công thức toán học của SAT-MapIt, đặc biệt là ba nhóm ràng buộc C1, C2 và C3. Tuy nhiên, việc các ràng buộc SAT đúng chưa đủ để kết luận mapper đúng.

**SAT solver chỉ có thể tìm nghiệm trong không gian ứng viên mà chúng ta cung cấp cho nó.** Nếu một mapping hợp lệ không được biểu diễn bởi bất kỳ tổ hợp mapping literals nào, solver sẽ không thể tìm ra mapping đó, dù toàn bộ các ràng buộc đều chính xác.

Stage 2 vì vậy đặt ra câu hỏi: với DFG, CGRA và II đã cho, liệu MS/KMS của tác giả có chứa đủ ứng viên để SAT solver tìm được nghiệm nếu nghiệm tồn tại hay không?

```mermaid
flowchart TD
    A[DFG + CGRA + fixed II] --> B[ASAP / ALAP]
    B --> C[Mobility Schedule - MS]
    C --> D[Kernel Mobility Schedule - KMS]
    D --> E[Mapping literals]
    E --> F[Verified C1, C2, C3]
    F --> G[SAT solver]
    G --> H[Decode and validate mapping]
```

Stage 1 chủ yếu kiểm chứng phần ràng buộc. Stage 2 kiểm chứng cả quá trình sinh ứng viên, giải SAT và giải mã nghiệm. Trong suốt giai đoạn này, II được giữ cố định trong từng bài toán; chưa xét Register Allocation, minimum-II search hay tối ưu hiệu năng.

**Kết quả chính:** miền KMS xây dựng từ critical path có thể bỏ sót nghiệm. Nghiên cứu xây dựng một sufficient finite horizon thay thế và chứng minh rằng miền mới bảo toàn khả năng tìm nghiệm trong mô hình đã xác định.

## 2. Phương pháp gốc: từ ASAP đến KMS

### 2.1. Phân biệt schedule horizon và II

Hai đại lượng này có vai trò khác nhau:

| Đại lượng | Ý nghĩa |
|---|---|
| Schedule horizon $H$ | Số thời điểm nguyên trong miền thời gian đang xét: từ $0$ đến $H-1$. |
| Initiation Interval $II$ | Khoảng cách giữa hai lần khởi động loop iteration liên tiếp. |

Một operation $v$ có thời điểm tham chiếu $t_v$ sẽ lặp lại tại $t_v+kII$ ở iteration $k$. Vì các iteration có thể chồng lấp, một iteration có thể kéo dài hơn II mà vẫn không gây xung đột tài nguyên.

Ví dụ, $H=3$ và $II=2$ hoàn toàn có thể cùng tồn tại. H không phải số cycle của kernel; kernel vẫn chỉ có II cycle.

### 2.2. ASAP và ALAP thực sự tính gì?

Xét subgraph $E_0$ chỉ gồm các dependency có iteration distance bằng 0. Giả sử đây là DAG và mỗi operation có latency bằng 1.

ASAP (As Soon As Possible) tìm thời điểm sớm nhất một node có thể thực thi nếu chỉ xét dependency:

$$
ASAP(v)=\max_{(u,v)\in E_0}\bigl(ASAP(u)+1\bigr).
$$

Node nguồn có ASAP bằng 0. Do đó, chiều dài critical-path schedule là

$$
H_{CP}=\max_v ASAP(v)+1.
$$

ALAP (As Late As Possible) thì khác: để tìm thời điểm muộn nhất, trước tiên phải biết deadline. Với deadline $H$, node đích không có successor trong $E_0$ có ALAP bằng $H-1$. Các node còn lại được tính ngược theo thứ tự topo:

$$
ALAP(u)=\min_{(u,v)\in E_0}\bigl(ALAP(v)-1\bigr).
$$

ASAP không phụ thuộc deadline, còn ALAP phụ thuộc deadline. Hai công thức đều đúng trong phạm vi precedence-only DAG: topo induction cho ASAP, reverse topo induction cho ALAP. Những loop-carried dependency được kiểm tra sau bằng điều kiện timing của Stage 1.

Từ đó, Mobility Schedule của node $v$ là

$$
MS(v)=[ASAP(v),ALAP(v)]\cap\mathbb Z.
$$

MS chỉ mô tả các thời điểm ứng viên. Các node được chọn đồng thời vẫn phải thỏa dependency, resource và connectivity constraints.

### 2.3. Điểm cần kiểm chứng: deadline lấy ở đâu?

Trong phương pháp gốc, schedule được xây dựng theo critical path, và official code sử dụng `scheduleLen` để xác định deadline cho ALAP. Với schedule tạo được từ các dependency, ta có thể viết chiều dài miền thời gian là

$$
H=\max_u(ALAP(u)+1).
$$

Công thức này **không sai**. Nó chỉ tính độ dài của miền đã được xác định bởi ALAP. Vấn đề nằm trước đó: deadline cho ALAP được chọn theo critical path, vốn chưa xét đầy đủ resource và connectivity constraints.

Critical path là cận dưới của chiều dài một schedule khả thi. Nó không tự động là một cận trên đủ lớn cho mapping tại II cố định.

### 2.4. KMS không tạo thêm nghiệm từ những thời điểm bị bỏ sót

KMS chuyển các thời điểm trong MS thành cặp `(cycle, iteration label)`. Trong running example của paper, reverse folding được xác định bởi

$$
c=(t-H)\bmod II,
\qquad it=\left\lfloor\frac{H-1-t}{II}\right\rfloor.
$$

Phép nghịch đảo là

$$
t=H-(it+1)II+c.
$$

Official implementation dùng forward folding: $c=t\bmod II$ và $it=\lfloor t/II\rfloor$. Hai cách đánh nhãn khác nhau nhưng đều có thể biểu diễn cùng lịch, nếu các ràng buộc timing được biến đổi nhất quán.

Phép folding chỉ đổi cách biểu diễn thời gian; nó không tự sinh các thời điểm ngoài MS. Với trường hợp II lớn hơn H, official code còn mở rộng miền bằng slack để lấp đầy II cycle. Tuy nhiên, việc đó không giải quyết trường hợp phản ví dụ $II=H$ dưới đây.

## 3. Phản ví dụ: vì sao KMS của tác giả bỏ sót nghiệm?

### 3.1. Xây dựng bài toán

Xét DFG gồm 5 node, trong đó A là producer của bốn consumer B, C, D, E. Tất cả các cạnh có iteration distance bằng 0.

```mermaid
flowchart TD
    A((A)) --> B((B))
    A --> C((C))
    A --> D((D))
    A --> E((E))
```

CGRA có 3 PE. PE0 kết nối trực tiếp với PE1 và PE2. Mỗi PE có thể thực thi một operation trên mỗi cycle. Chọn $II=2$ và unit latency.

### 3.2. Tác giả xây dựng MS như thế nào?

A không có predecessor nên ASAP bằng 0. Bốn consumer phụ thuộc A nên ASAP đều bằng 1.

Critical path chỉ gồm hai operation, ví dụ A → B. Do đó $H_{CP}=2$. Chọn deadline này cho ALAP, ta có:

| Node | ASAP | ALAP | MS |
|---|---:|---:|---|
| A | 0 | 0 | {0} |
| B | 1 | 1 | {1} |
| C | 1 | 1 | {1} |
| D | 1 | 1 | {1} |
| E | 1 | 1 | {1} |

Đến đây ASAP và ALAP đều đúng. Nhưng MS bắt buộc B, C, D, E phải được đặt tại thời điểm 1.

Với forward cycle numbering (dùng ở đây để dễ nhìn), thử lấp các PE:

| PE | Cycle 0 | Cycle 1 |
|---|---|---|
| PE0 | A | B |
| PE1 | — | C |
| PE2 | — | D |

E không còn vị trí. Bốn consumer cần bốn slot ở cùng một cycle nhưng chỉ có ba PE. Do C1 yêu cầu chọn đúng một placement cho mỗi node và C2 cấm trùng slot, miền này chắc chắn UNSAT. Bảng trên chỉ minh họa tình trạng thiếu slot, không phải một mapping hoàn chỉnh.

Trong khi đó, cycle 0 còn hai PE trống. Tại sao SAT solver không đặt E ở đó?

Vì nếu dùng cycle 0 để thực thi E sau A, E cần được đặt tại absolute time 2, thuộc stage tiếp theo. Nhưng $MS(E)=\{1\}$, nên literal biểu diễn E tại thời điểm 2 không tồn tại.

### 3.3. Chỉ thay đổi H, giữ nguyên II

Giả sử ta cho phép deadline $H=3$. Công thức ASAP và ALAP giữ nguyên, chỉ thay đổi giá trị ALAP do deadline mới:

| Node | ASAP | ALAP mới | MS mới |
|---|---:|---:|---|
| A | 0 | 1 | {0, 1} |
| B, C, D, E | 1 | 2 | {1, 2} |

Một schedule khả thi của một iteration là:

| PE | t = 0 | t = 1 | t = 2 |
|---|---|---|---|
| PE0 | A | — | — |
| PE1 | — | B | D |
| PE2 | — | C | E |

Fold theo $c=t\bmod 2$, ta có kernel:

| PE | Cycle 0 | Cycle 1 |
|---|---|---|
| PE0 | A | — |
| PE1 | D | B |
| PE2 | E | C |

Mỗi `(PE, cycle)` chỉ chứa một operation. Bốn consumer đều nhận dữ liệu từ A qua kết nối trực tiếp. Dependency delay lần lượt là 1, 1, 2, 2, tất cả thuộc $[1,II]$. PE0 không có operation tại cycle trung gian nên output của A được bảo toàn theo semantics của mô hình.

H bằng 3 nhưng II vẫn bằng 2. Quan sát các iteration chồng lấp:

| Thời điểm tuyệt đối | PE0 | PE1 | PE2 |
|---:|---|---|---|
| 0 | A₀ | — | — |
| 1 | — | B₀ | C₀ |
| 2 | A₁ | D₀ | E₀ |
| 3 | — | B₁ | C₁ |
| 4 | A₂ | D₁ | E₁ |
| 5 | — | B₂ | C₂ |

D₀ và E₀ thực thi đồng thời với A₁ ở thời điểm 2 trên các PE khác nhau. Theo mô hình đang kiểm chứng, consumer có thể đọc output trước khi operation mới ghi kết quả. Không có xung đột modulo resource slot.

### 3.4. Kết luận từ phản ví dụ

| | Miền gốc | Miền mở rộng |
|---|---:|---:|
| H | 2 | 3 |
| II | 2 | 2 |
| Số PE | 3 | 3 |
| Kết quả | UNSAT | SAT |

Nghiên cứu đã xác nhận bằng independent oracle rằng horizon 2 không có nghiệm và horizon 3 có nghiệm. Như vậy, trong ví dụ này, chiều dài schedule khả thi nhỏ nhất là 3, lớn hơn critical path bằng 2.

Paper mô tả KMS là tập bao chứa các mapping khả thi (Section 4.1). Nếu hiểu nhận định đó theo nghĩa global fixed-II feasibility, phản ví dụ bác bỏ nhận định khi sử dụng critical-path horizon. Official implementation cũng tự sinh miền hạn chế này và trả UNSAT tại II bằng 2 trong test schedule-to-constraints.

```mermaid
flowchart TD
    A[Critical-path deadline quá nhỏ] --> B[ALAP quá chặt]
    B --> C[MS thiếu thời điểm hợp lệ]
    C --> D[KMS thiếu mapping literals]
    D --> E[False UNSAT]
```

**Lỗi không nằm ở công thức ALAP, phép folding hay SAT solver; lỗi nằm ở việc dùng một deadline chưa đủ để giới hạn không gian nghiệm.**

## 4. Phương pháp hiệu chỉnh: tìm horizon đủ lớn bằng toán học

Chỉ tăng H từ 2 lên 3 giải quyết được ví dụ trên, nhưng chưa giải quyết bài toán tổng quát. Mục tiêu là tìm một horizon hữu hạn $H^*$, tính được từ DFG và II, sao cho nếu tồn tại một mapping hợp lệ thì chắc chắn tồn tại một đại diện hợp lệ nằm trong miền từ 0 đến $H^*-1$.

### 4.1. Tận dụng kết quả timing từ Stage 1

Với dependency $e=(u,v,\delta)$, trong đó $\delta$ là iteration distance, true dependency delay là

$$
\Delta_e=t_v+\delta II-t_u.
$$

Trong mô hình Stage 1 đã kiểm chứng, điều kiện timing là

$$
1\leq t_v+\delta II-t_u\leq II.
$$

Đây là cách diễn đạt thống nhất của dependency timing, không phải một ràng buộc mới được thêm vào để sửa KMS. Cận dưới 1 là giả thiết unit latency; cận trên II là giới hạn của mô hình đang xét, không phải quy luật của mọi bài toán modulo scheduling.

Chuyển vế:

$$
1-\delta II\leq t_v-t_u\leq(1-\delta)II.
$$

Vì vậy, khoảng cách thời gian giữa hai node có dependency bị chặn. Đặt

$$
\boxed{b_e=\max\left(|1-\delta II|,|(1-\delta)II|\right)}.
$$

Ta luôn có $|t_v-t_u|\leq b_e$ đối với một mapping hợp lệ.

Ví dụ với II bằng 2:

| Iteration distance | Khoảng của $t_v-t_u$ | $b_e$ |
|---:|---|---:|
| 0 | [1, 2] | 2 |
| 1 | [-1, 0] | 1 |
| 2 | [-3, -2] | 3 |

### 4.2. Từ một cạnh đến cả thành phần liên thông

Xét đường đi A → B → C, với $II=2$ và hai cạnh có distance 0.

```mermaid
flowchart LR
    A((A)) -->|b = 2| B((B))
    B -->|b = 2| C((C))
```

Ta có $|t_B-t_A|\leq 2$ và $|t_C-t_B|\leq 2$. Theo bất đẳng thức tam giác,

$$
|t_C-t_A|\leq |t_C-t_B|+|t_B-t_A|\leq 4.
$$

Tổng quát, bỏ qua hướng của cạnh để xác định các weakly connected component. Với mỗi component $C$, chọn một spanning tree $T_C$ và một root $r$. Đặt

$$
\boxed{B_C=\sum_{e\in T_C} b_e}.
$$

Đường đi trên cây từ root đến node bất kỳ $v$ chỉ sử dụng một phần các cạnh của cây. Cộng các cận trên dọc đường đi, ta có

$$
|t_v-t_r|\leq B_C.
$$

Hay tương đương:

$$
t_r-B_C\leq t_v\leq t_r+B_C.
$$

$B_C$ không phải thời gian thực thi của component. Nó chỉ là cận trên bảo thủ cho khoảng cách thời gian giữa root và mọi node. Một node đứng riêng có $B_C=0$. Self-loop không thêm cạnh vào spanning tree, nhưng vẫn phải thỏa C3.

### 4.3. Vì sao được dịch thời gian theo bội số của II?

Giả sử II bằng 3 và một component có các node thực thi tại các thời điểm 20, 21, 22. Trừ đồng thời 15 khỏi mọi thời điểm, ta được 5, 6, 7.

| | Trước khi dịch | Sau khi dịch |
|---|---|---|
| Absolute times | 20, 21, 22 | 5, 6, 7 |
| Modulo cycles | 2, 0, 1 | 2, 0, 1 |
| Chênh lệch thời gian | Không đổi | Không đổi |

Tổng quát, với mỗi component $C$, chọn một số nguyên $k_C$ và đặt

$$
t'_v=t_v+k_C II,\qquad v\in C.
$$

Giữ nguyên PE assignment. Phép dịch bảo toàn tính hợp lệ vì:

1. **Timing:** hai đầu của mỗi dependency cùng component, nên hai thời điểm cùng tăng $k_CII$ và triệt tiêu trong $\Delta_e$.
2. **Resource:** $t'_v\bmod II=t_v\bmod II$. Ngay cả xung đột tài nguyên giữa hai component cũng không đổi.
3. **Connectivity:** PE assignment không đổi.
4. **Data preservation:** các cycle trung gian cần bảo toàn output và trạng thái chiếm dụng modulo của source PE không đổi.

Do đó, không cần tìm mọi absolute schedule có thể có. Chỉ cần tìm một đại diện của schedule hợp lệ sau khi dịch.

### 4.4. Đưa node gốc về gần 0

Đây là bước chính để biến không gian thời gian không giới hạn thành một miền hữu hạn.

Giả sử $B_C=4$ và $II=3$. Nếu root ở thời điểm 20, mọi node phải nằm trong khoảng $[16,24]$ theo cận ở trên. Ta dịch toàn bộ component về trái theo từng bước 3.

| Dịch đi | Root mới | Khoảng bao chứa mọi node |
|---:|---:|---|
| 0 | 20 | [16, 24] |
| 12 | 8 | [4, 12] |
| 15 | 5 | [1, 9] |
| 18 | 2 | [-2, 6] |

Dịch đi 15 là đủ để khoảng bao không âm. Ta không cần dịch thêm. Lưu ý khoảng này là cận bảo thủ, không có nghĩa mọi thời điểm trong khoảng đều có node.

Với root bất kỳ, tại sao luôn chọn được root mới trong $\{4,5,6\}$? Vì ba số liên tiếp này đại diện cho đủ ba phần dư modulo 3. Dịch theo bội số của 3 giữ nguyên phần dư, nên root luôn có đúng một đại diện trong khoảng ấy.

Tổng quát, chọn $k_C$ sao cho

$$
B_C\leq t'_r\leq B_C+II-1.
$$

Có thể viết trực tiếp $t'_r=B_C+((t_r-B_C)\bmod II)$, với modulo không âm.

Bây giờ xét hai trường hợp biên:

- Node xa nhất về trái: $t'_v\geq t'_r-B_C\geq B_C-B_C=0$.
- Node xa nhất về phải: $t'_v\leq t'_r+B_C\leq B_C+II-1+B_C$.

Suy ra:

$$
0\leq t'_v\leq 2B_C+II-1.
$$

Trong ví dụ $B_C=4$, $II=3$, root mới nằm trong [4,6]. Biên trái thấp nhất là 0, biên phải cao nhất là 10. Do đếm cả thời điểm 0, horizon bằng 11, không phải 10.

Với một component, horizon đủ là $H_C=2B_C+II$. Với nhiều component, chọn cận lớn nhất:

$$
\boxed{H^*=\max_C(2B_C+II)}.
$$

DFG rỗng được xử lý riêng với $H^*=0$.

### 4.5. Chứng minh existence completeness

Gọi $F_{full}(II)$ là tập mapping hợp lệ của mô hình không giới hạn bởi critical-path horizon, và $F_{H^*}(II)$ là tập mapping hợp lệ có mọi thời điểm thuộc $[0,H^*-1]$.

Nếu $F_{full}(II)$ không rỗng, lấy một mapping hợp lệ bất kỳ. Dịch từng component theo cách ở trên. Mọi ràng buộc được bảo toàn và mọi node đều nằm trong miền hữu hạn. Do đó $F_{H^*}(II)$ cũng không rỗng.

Chiều ngược lại hiển nhiên: một mapping hợp lệ trong miền hữu hạn vẫn là mapping hợp lệ của bài toán đầy đủ.

$$
\boxed{F_{full}(II)\ne\varnothing\iff F_{H^*}(II)\ne\varnothing.}
$$

Đây là **existence completeness**: nếu tồn tại nghiệm, miền mới chứa ít nhất một nghiệm tương đương. Không cần và cũng không thể yêu cầu miền hữu hạn chứa nguyên văn mọi schedule có thể dịch xa tùy ý.

### 4.6. Áp dụng công thức cho phản ví dụ

DFG A → B, C, D, E là một cây. Có 4 cạnh, mỗi cạnh có $\delta=0$ và $II=2$, nên $b_e=2$.

$$
B_C=4\times2=8,
\qquad H^*=2\times8+2=18.
$$

| Horizon | Giá trị | Ý nghĩa |
|---|---:|---|
| Critical path của tác giả | 2 | Quá nhỏ, gây false UNSAT. |
| Horizon nhỏ nhất cho ví dụ | 3 | Đã có witness hợp lệ. |
| Sufficient horizon | 18 | Cận đủ có chứng minh tổng quát trong mô hình. |

Tại sao lại dùng 18 khi chỉ cần 3? Vì mục tiêu hiện tại là correctness, chưa phải tối ưu horizon. Cận 18 không cần biết trước nghiệm và không được tuyên bố là nhỏ nhất. Miền rộng có thể làm tăng số literals và clauses; đây là vấn đề hiệu năng cần nghiên cứu sau, không phải lỗi logic.

## 5. Thay đổi trong implementation

Về tư tưởng, phương án hiệu chỉnh có thể được mô tả như sau: tính $H^*$ trước, giữ nguyên công thức ASAP/ALAP nhưng tính lại ALAP với deadline mới, rồi mở rộng MS/KMS. Đó là cách trực quan để hiểu vì sao phương pháp sửa đúng hướng.

Tuy nhiên, **implementation đã nghiệm thu không thực hiện bước thu hẹp bằng ASAP/ALAP**. Nó sinh trực tiếp mọi absolute time từ 0 đến $H^*-1$ cho mỗi node, sau đó folding và dùng verified constraints để loại bỏ những lựa chọn không hợp lệ. Không được đánh đồng hai implementation này.

```mermaid
flowchart TD
    A[DFG + CGRA + fixed II] --> B[Edge bounds and spanning tree]
    B --> C[Compute sufficient horizon]
    C --> D[All time candidates 0 to H* - 1]
    D --> E[Reverse folding and mapping literals]
    E --> F[Verified C1 C2 C3]
    F --> G{SAT?}
    G -->|No| H[UNSAT in stated model]
    G -->|Yes| I[Decode mapping literals]
    I --> J[Independent absolute-time validator]
```

| Thành phần | Phương pháp gốc | Verified Stage 2 |
|---|---|---|
| Deadline | Critical path | Sufficient horizon $H^*$ |
| Miền thời gian | MS theo ASAP/ALAP | Mọi thời điểm trong miền hữu hạn |
| Folding | Reverse trong paper; forward trong official code | Reverse, cùng verified formulation |
| C1/C2/C3 | Công thức và implementation gốc | Tái sử dụng công thức đã hiệu chỉnh ở Stage 1 |
| II | Cố định trong một lần solve | Không thay đổi |
| Nghiệm SAT | Mapping literals | Giải mã và kiểm tra độc lập |

Các hàm chính trong `src/cgra_fixed_ii_verified.py`:

- `edge_relative_bound`: tính $b_e$.
- `component_tree_bounds`: duyệt weak components và cộng cận trên các cạnh cây khung.
- `sufficient_horizon`: tính $H^*$.
- `build_complete_time_domain`: sinh miền thời gian đầy đủ.
- `build_fixed_ii_problem`: tạo literals và encode CNF.
- `decode_mapping`: chỉ lấy các mapping variables trong `var_info`, bỏ auxiliary variables, inverse-fold về absolute time.
- `solve_fixed_ii`: giải bài toán đúng một II và xác thực witness.

Independent validator trong `src/fixed_ii_reference.py` kiểm tra trực tiếp placement, modulo resource slot, timing, directed connectivity và periodic data preservation mà không gọi các hàm MS/KMS hoặc SAT encoding cần kiểm chứng.

### Correctness của toàn bộ fixed-II mapper

Stage 1 chứng minh verified CNF tương đương với validity predicate trên miền ứng viên đã cho. Stage 2 chứng minh miền hữu hạn không làm mất tính tồn tại nghiệm. Kết hợp hai kết quả:

$$
\boxed{SAT\iff\text{tồn tại mapping hợp lệ tại II đã cho trong mô hình nghiên cứu}.}
$$

Chiều SAT → mapping hợp lệ là soundness. Chiều mapping hợp lệ tồn tại → SAT là existence completeness. Independent validator là lớp kiểm tra thực thi bổ sung, không phải vật thay thế cho chứng minh.

## 6. Đối chiếu paper, official code và reproduction

### 6.1. Kết quả tái hiện running example

Closure test đã gọi trực tiếp các hàm tạo ASAP/ALAP, MS, KMS, literals và C1/C2/C3 trên DFG của paper, sử dụng deadline 5 và II bằng 3. Toàn bộ Table 1 và Table 2 được đối chiếu với dữ liệu trích từ paper. Mapping tác giả công bố thuộc miền đã sinh và được verified CNF cùng independent validator chấp nhận.

Điều đó xác nhận running example hợp lệ; không có nghĩa mọi printed equation trong paper đều đúng.

### 6.2. Đính chính Eq. (18) của Stage 1

Stage 2 làm rõ một vấn đề notation: paper dùng reverse labels trong Table 2, nhưng printed Eq. (18) có dạng forward-shaped. Xét chính back edge 7 → 3 trong running example:

| | Source 7 | Destination 3 |
|---|---:|---:|
| Cycle | 0 | 1 |
| Iteration label | 0 | 1 |
| Absolute time | 2 | 0 |

Với $II=3$ và $\delta=1$, ta có $\Delta=0+3-2=1$, hợp lệ. Nhưng printed Eq. (18) yêu cầu $it_s>it_d$ khi $c_d>c_s$, tức 0 > 1, nên loại bỏ dependency hợp lệ này.

Verified implementation đã dùng quan hệ reverse đúng:

$$
\begin{cases}
it_s=it_d-\delta,& c_d>c_s,\\
it_s=it_d+1-\delta,& c_d\leq c_s.
\end{cases}
$$

Official temporal branch dùng forward labels, vì vậy không thể quy lỗi cho nhánh đó chỉ vì không trùng reverse convention. Closure đính chính phân loại printed Eq. (18) trong Stage 1, không sửa verified source. Chi tiết được giữ ở [Stage 1 Research Report](../01_mathematical_correctness/RESEARCH_REPORT.md).

### 6.3. Ai sai và sai ở đâu?

| Thành phần | Kết luận |
|---|---|
| ASAP/ALAP/MS | Đúng theo deadline và zero-distance DAG. Không có guarantee rằng deadline critical path đủ cho mapping. |
| KMS folding | Đúng khi nhất quán indexing convention. |
| Paper KMS global-superset claim | Có phản ví dụ nếu hiểu là completeness tổng quát của miền critical path. |
| Official SAT-MapIt | Tự sinh MS/KMS hạn chế, dẫn đến false UNSAT trong fixed-II component pipeline đã kiểm thử. |
| Original reproduction và Stage 1 verified reproduction | Cùng bị giới hạn khi sử dụng deadline critical path trong phản ví dụ. |
| Verified Stage 2 | Miền thời gian mới có chứng minh existence completeness. |

Vấn đề preservation ở back edge đã xác nhận tại Stage 1 là một vấn đề riêng. Không đánh đồng lỗi xây dựng miền KMS với lỗi encoding dependency.

## 7. Bằng chứng kiểm chứng thực thi

| Phiên bản | Phản ví dụ A → B,C,D,E tại II = 2 |
|---|---|
| Original reproduction, H = 2 | UNSAT — false UNSAT |
| Stage 1 verified, H = 2 | UNSAT — false UNSAT |
| Official pinned, tự sinh H = 2 | UNSAT — false UNSAT |
| Official constraints với extended domain cung cấp thủ công | SAT |
| Independent oracle, H = 3 | SAT, có witness |
| Stage 2 verified mapper, H* = 18 | SAT, witness được xác thực |
| SAT-MapIt-Lite | Tái hiện restricted KMS trên MS cung cấp thủ công; chưa chạy toàn bộ SAT pipeline |

Official integration sử dụng actual official DFG objects và gọi `generateMS()` (bên trong gọi ASAP/ALAP), `generateKMS(2)` cùng `addConstraint1/2/3`. Test adapter tự tạo literal containers; topology official 3×1 có thêm links so với topology star của witness. Các links bổ sung không thể giải quyết tình trạng bốn consumer tranh ba slot. Witness star vẫn hợp lệ với topology có thêm links. Đây là **schedule-to-constraints fixed-II component pipeline evidence**, không phải kiểm chứng toàn bộ LLVM parser, automatic II loop, assembly hay RA.

Kết quả ghi trong execution log ở checkpoint closure:

| Chỉ số | Kết quả |
|---|---:|
| Full suite | 149 PASS, 0 FAIL, 0 SKIP |
| Clean-checkout suite | 149 PASS |
| Stage 1 regression tests | 114 |
| Stage 2 tests, gồm closure | 35 |
| Fixed assignments đối chiếu Stage 1 | 130 |
| Fixed assignments đối chiếu Stage 2 | 216 |

Các test bao phủ II=1, wrap-around, recurrence, directed connectivity, fan-in/fan-out, disconnected components, isolated nodes, self-loops, iteration distance lớn hơn 1 và empty DFG. Số test PASS là bằng chứng thực thi trên các trường hợp kiểm thử, không tự nó chứng minh correctness tổng quát. Reviewer đã đọc proof, source, tests và log; chưa tự thực thi lại suite trong lần thẩm định này.

Chi tiết reproducibility: [CLOSURE_REPORT.md](CLOSURE_REPORT.md), [execution log](../../results/mapping_test_execution.log), [machine-readable results](../../results/mapping_audit_results.json), [counterexamples](../../results/mapping_counterexamples.json).

## 8. Phạm vi của kết luận và hướng tiếp theo

Corrected mapper được chứng minh sound và existence-complete với các giả thiết: II nguyên dương cố định, unit latency, homogeneous unit-capacity PEs, non-negative integer iteration distance, true delay trong $[1,II]$, direct directed connectivity hoặc same-PE storage, periodic preservation và register-oblivious model.

Chưa có guarantee cho finite register capacity, multi-hop routing, multi-cycle latency, delay lớn hơn II, heterogeneous resources hoặc đầy đủ operation/branch restrictions của official toolchain. Đặc biệt, một SAT mapping tại Stage 2 chưa chắc có thể được cấp phát register hữu hạn thành công.

Stage 2 không chứng minh phương pháp tìm II tối ưu, không đo speedup, không tối ưu CNF hoặc horizon. Cũng chưa xác định tính mới của sufficient-horizon construction so với toàn bộ literature. Những giới hạn này phải được giữ khi sử dụng kết quả trong bài báo nghiên cứu sau này.

## 9. Tổng kết

Stage 1 đảm bảo các ràng buộc SAT đã hiệu chỉnh biểu diễn đúng một mapping hợp lệ trong miền ứng viên. Stage 2 đảm bảo miền ứng viên đủ để không bỏ sót khả năng tồn tại nghiệm tại II cố định.

```mermaid
flowchart LR
    A[Stage 1: Correct constraints] --> C[Verified fixed-II mapper]
    B[Stage 2: Complete candidate domain] --> C
    C --> D[Next: Register Allocation]
```

Phát hiện chính của Stage 2 không phải công thức $H=\max(ALAP+1)$ sai, mà là việc lựa chọn critical-path deadline để giới hạn MS/KMS không bảo đảm completeness. Phản ví dụ 5 node cho thấy có thể giữ nguyên II và tìm được nghiệm bằng cách mở rộng horizon. Phương pháp hiệu chỉnh tính một cận đủ có chứng minh, không cần biết nghiệm trước.

**Checkpoint Stage 2 đã nghiệm thu.** Bước tiếp theo là đọc Section 4.3, tái hiện Register Allocation và kiểm chứng riêng phần đó. Chưa chuyển sang tối ưu.

---

### Nguồn và provenance

- Paper gốc: [ACM DOI 10.1145/3663675](https://doi.org/10.1145/3663675), Section 4.1–4.2, Tables 1–2, Figure 3.
- [Stage 2 initial audit commit](https://github.com/PhamPhuongg13/SAT-MapIt-Research/commit/1fb3df5016a3b3ffd165d94c1c941fdcb3c38a04).
- [Approved closure commit](https://github.com/PhamPhuongg13/SAT-MapIt-Research/commit/391f2b5035851aff6d76dfafb0a6c8d1400c2b7b).
- [Verified mapper source](../../src/cgra_fixed_ii_verified.py) và [independent reference](../../src/fixed_ii_reference.py).
- [Verified Mapping Specification](VERIFIED_MAPPING.md), [Detailed audit](audit/), [Closure Report](CLOSURE_REPORT.md).
- Official SAT-MapIt: [pinned commit 82c3099](https://github.com/CristianTirelli/SAT-MapIt/tree/82c30993b087fb1b836f7e5d485bcc6db04b6fe7).
- SAT-MapIt-Lite: [pinned commit 65f042e](https://github.com/CristianTirelli/SAT-MapIt-Lite/tree/65f042e4f1e8cf488b366cbc58a5daeea9a308f4).

Bản diễn giải này được viết lại từ báo cáo và bằng chứng đã nghiệm thu, không thay đổi source code, proof hoặc kết quả thực thi. Các relative links được thiết kế cho vị trí `docs/02_mapping_correctness/RESEARCH_REPORT.md` trong repository sau restructuring.

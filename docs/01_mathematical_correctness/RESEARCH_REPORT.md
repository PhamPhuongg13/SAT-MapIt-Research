# Stage 1 — Mathematical Correctness

**SAT-MapIt Research | Kiểm chứng các công thức SAT**  
**Trạng thái:** Nghiệm thu trong phạm vi mô hình đã công bố · [Checkpoint Stage 1](https://github.com/PhamPhuongg13/SAT-MapIt-Research/commit/5b83356943e2c19197e21a59499b9ea36d81f)

## 1. Nghiên cứu bài toán gì?

SAT-MapIt biến bài toán đặt các operation của DFG lên CGRA thành bài toán SAT. Một biến $x_{n,p,c,it}$ bằng True nghĩa là node $n$ được đặt tại PE $p$, modulo cycle $c$ và nhãn iteration $it$. Solver chỉ biết những điều kiện được encode; nếu điều kiện sai, kết quả SAT hoặc UNSAT cũng có thể sai.

```mermaid
flowchart LR
    A[DFG và các vị trí ứng viên] --> B[C1: Mỗi node đúng một vị trí]
    A --> C[C2: Mỗi PE-cycle tối đa một node]
    A --> D[C3: Dependency hợp lệ]
    B --> E[SAT formula]
    C --> E
    D --> E
    E --> F[SAT solver]
```

Phạm vi: PE đồng nhất, unit latency, kết nối trực tiếp, $1\le\Delta\le II$, chưa giới hạn IR. $II$ là khoảng cách giữa các lần bắt đầu iteration; $\delta$ là iteration distance của cạnh DFG, còn $\Delta$ là độ trễ thực giữa producer và consumer.

## 2. Eq. (4) và (5) — Chọn đúng vị trí, không tranh chấp tài nguyên

**Vấn đề.** Eq. (4) mô tả tập cặp cần loại trừ với điều kiện PE, cycle và iteration đều khác nhau. Nhưng hai ứng viên khác nhau của cùng node phải bị loại trừ đồng thời, dù chỉ khác một thuộc tính. Ngược lại, Eq. (5) thiếu điều kiện cùng PE và cycle trong định nghĩa tập cặp tranh chấp.

| Tình huống | PE0, cycle 1 | PE1, cycle 1 | Kết luận đúng |
|---|---|---|---|
| C1 | A | A | Sai: A được chọn hai lần |
| C2 | A | B | Đúng: hai slot khác nhau |
| C2 | A và B | — | Sai: cùng slot |

```mermaid
flowchart LR
    subgraph L[Eq. 4: một node hai vị trí]
        A[A tại PE0] --- B[A tại PE1]
    end
    subgraph R[Eq. 5: hai node khác vị trí]
        C[A tại PE0] --- D[B tại PE1]
    end
    classDef bad fill:#fee2e2,stroke:#dc2626,color:#991b1b
    classDef good fill:#dcfce7,stroke:#15803d,color:#14532d
    class A,B bad
    class C,D good
```

**Hướng sửa.** Viết trực tiếp hai điều kiện đếm:

$$C_1: \quad \forall n,\ \sum_{x\in L(n)}x=1.$$

$$C_2: \quad \forall(p,c),\ \sum_{x:p(x)=p,\ c(x)=c}x\le1.$$

Đây là thiếu sót trong cách trình bày của paper; official code và reproduction đã sử dụng logic C1/C2 đúng. Không quy thành hai lỗi runtime của tác giả.

## 3. Eq. (6), (10), (18) — Nhầm modulo cycle với thời gian thật

### 3.1. Eq. (6): chỉ khác iteration chưa đủ

Paper cho phép $c_d\le c_s$ khi $it_s\ne it_d$ (hai nhãn lệch tối đa một). Điều kiện này không nói rõ source ở trước hay sau destination.

Ví dụ forward convention, $II=3$: S có $(c,it)=(2,1)$, D có $(0,0)$; $\delta=0$.

```mermaid
flowchart LR
    D[D tại t=0] --> T1[t=1,2,3,4] --> S[S tại t=5]
    S -. Dependency cần S trước D .-> D
    classDef bad fill:#fee2e2,stroke:#dc2626,color:#991b1b
    class S,D bad
```

Eq. (6) nhận vì $0\le2$ và $1\ne0$. Nhưng $\Delta=0-5=-5$: D đọc trước khi S sinh dữ liệu. Nhánh ordinary edge của official code đã xử lý đúng chiều; lỗi tồn tại trong cách viết paper và reproduction ban đầu.

### 3.2. Eq. (10): phần dư bằng 0 không có nghĩa chờ 0 cycle

Cho $II=4$, S chạy lúc $t=2$, D chạy lúc $t=6$.

| Thời gian thật | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|
| Modulo cycle | 2 | 3 | 0 | 1 | 2 |
| Operation | S | — | — | — | D |

$(2-2)\bmod4=0$ nhưng $\Delta=4$. Phép modulo của Eq. (10) đúng nếu hiểu là phần dư, không đúng nếu dùng nó trực tiếp như thời gian chờ. Eq. (9) cũng cần phân loại theo true delay; đặc biệt $II=1$ vẫn có dependency delay 1.

### 3.3. Eq. (18): hai quy ước nhãn iteration không giống nhau

Forward convention dùng $t=it\cdot II+c$; reverse convention của Table 2 dùng $t=H-(it+1)II+c$. Khi thời gian tăng, nhãn iteration của hai cách đi theo chiều ngược nhau.

Ngay trong running example của paper, cạnh back-edge 7 → 3 có $II=3,\delta=1$:

| | Source 7 | Destination 3 |
|---|---:|---:|
| Cycle | 0 | 1 |
| Reverse iteration label | 0 | 1 |
| Absolute time | 2 | 0 |

Consumer của iteration kế tiếp chạy tại $0+3=3$, đúng một cycle sau source. Nhưng Eq. (18) in ra đòi $it_s>it_d$ khi $c_d>c_s$; điều kiện $0>1$ sai. Official temporal branch dùng forward labels, nên không quy lỗi cho nhánh đó chỉ vì nhãn khác.

**Hướng sửa thống nhất (Eq. 6, 9, 10, 18).** Tính độ trễ thật, không đoán qua thứ tự nhãn:

$$\Delta=t_d+\delta II-t_s.$$

$$\Delta_{reverse}=(it_s-it_d+\delta)II+c_d-c_s.$$

$$\Delta_{forward}=(it_d-it_s+\delta)II+c_d-c_s.$$

Chỉ chấp nhận $1\le\Delta\le II$ trong mô hình nghiên cứu. Sau khi đã kiểm tra điều kiện đó, residue 0 tương ứng delay $II$.

## 4. Eq. (17) — Bảo toàn OR qua biên chu kỳ

**Vấn đề.** Khi hai operation ở khác PE, kết quả của source phải còn trong Output Register (OR) đến lúc consumer đọc. Paper dùng khoảng tuyến tính $c_s<c_k<c_d$; khoảng này không mô tả wrap-around.

Ví dụ $II=3$: S trên PE0 chạy ở cycle 2, D trên PE1 chạy ở cycle 1 tiếp theo; X trên PE0 chạy ở cycle 0.

```mermaid
flowchart LR
    S[Cycle 2: S ghi OR] --> X[Cycle 0: X ghi đè OR] --> D[Cycle 1: D đọc sai]
    classDef bad fill:#fee2e2,stroke:#dc2626,color:#991b1b
    class X,D bad
```

![Hình 1 — OR bị ghi đè qua biên II](figures/eq17_wraparound.svg)

Điều kiện $2<c_k<1$ không chọn được X, dù X nằm đúng giữa producer và consumer. Công thức vì vậy có thể nhận một mapping sai.

**Hướng sửa.** Liệt kê đúng các phase trung gian, chỉ xét source PE:

$$Q_e=\{(c_s+k)\bmod II:1\le k<\Delta_e\}.$$

$$V_e=\{z\in L:p(z)=p_s,\ c(z)\in Q_e\}.$$

Cấm mọi literal trong $V_e$ được chọn khi dependency sử dụng OR. Trong ví dụ, $Q_e=\{0\}$, nên X bị cấm. Hai endpoint không bị cấm.

### Lỗi riêng trong official implementation

[mapper.py, dòng 466–485](https://github.com/CristianTirelli/SAT-MapIt/blob/82c30993b087fb1b836f7e5d485bcc6db04b6fe7/mapper/mapper.py#L466-L485) sử dụng hai khoảng wrap-around cho một nhánh back-edge không wrap. Với $II=4$, forward source $(c,it)=(0,1)$, destination $(2,0)$, $\delta=1$, true delay bằng 2.

| Phase | 0: Source | 1: Trung gian | 2: Destination phase | 3 |
|---|---|---|---|---|
| Đúng | Cho phép | Cấm ghi đè | Cho phép | Cho phép |
| Official code | Cấm | Cấm | Cấm | Cấm |

Official tự cấm cả source, tạo mâu thuẫn. Pinned integration test cho thấy C1+C2 SAT nhưng thêm official C3 thì UNSAT; verified C3 cho SAT với cùng miền ứng viên hợp lệ. Đây là lỗi encoding thực thi đã tái hiện, không chỉ là lỗi ký hiệu. Chưa suy diễn ảnh hưởng tới benchmark hoặc minimum II.

## 5. Các điểm còn lại và formulation sau sửa

| Equation | Kết quả |
|---|---|
| (2) | Cận dưới đúng trong giả thiết; helper RecII official chưa tổng quát. Cần xét tổng latency chia tổng distance của cả recurrence cycle, kể cả singleton SCC. |
| (8), (12) | Làm rõ: OR các cặp hợp lệ của từng edge, AND giữa các edge; lọc timing trước connectivity. |
| (1), (3), (7), (11), (13)–(16) | Đúng về cấu trúc trong miền giả thiết, một số phụ thuộc tập ứng viên và tập bảo vệ đã sửa. |

$$mII=\max\left(\left\lceil\frac{|N|}{|PE|}\right\rceil,\ \max_{\text{recurrence cycle }l}\left\lceil\frac{\sum_{u\in l}latency(u)}{\sum_{e\in l}distance(e)}\right\rceil\right).$$

Cận recurrence bằng 0 nếu không có recurrence; cycle có tổng distance 0 với latency dương không có II hữu hạn. Đây chỉ là cận dưới.

```mermaid
flowchart TD
    A[Cặp literal của một edge] --> B{Timing và connectivity đúng?}
    B -->|Không| X[Loại]
    B -->|Có| C{True delay bằng 1?}
    C -->|Có| D[Gamma: truyền trực tiếp]
    C -->|Không| E[Zeta1: cùng PE có IR trừu tượng]
    C -->|Không| F[Zeta2: OR được bảo toàn]
    D --> G[OR các lựa chọn hợp lệ của edge]
    E --> G
    F --> G
    G --> H[AND tất cả edge với C1 và C2]
```

Với miền literal đã cho, corrected SAT formula tương đương với điều kiện mapping hợp lệ trong mô hình. C1 chọn duy nhất một vị trí; C2 loại tranh chấp; C3 kiểm tra tất cả dependency. Tính đầy đủ của chính miền literal là câu hỏi khác, được giải quyết ở Stage 2.

## 6. Kết quả và giới hạn

- 18 phương trình: 8 được công nhận đúng trực tiếp, 10 được hiệu chỉnh hoặc làm rõ; **không phải 10 lỗi paper**. Sáu vấn đề trình bày/semantics chính nằm ở Eq. (4), (5), (6), (10), (17), (18).
- Round 2: 114 pytest PASS, 130 fixed assignments đối chiếu oracle. Stage 2 closure sau đó đạt 149 PASS tổng hợp.
- Lỗi miền KMS khi $II>H$ của reproduction được xử lý ở Stage 1 bằng mở rộng slack; Stage 2 nghiên cứu completeness tổng quát thay vì coi slack là đủ.
- Không khẳng định finite register feasibility, multi-hop, heterogeneous PE, latency tổng quát hoặc minimum II.

**Nguồn đọc sâu:** [Paper §4.1–4.2](https://doi.org/10.1145/3663675) · [Verified formulation](VERIFIED_FORMULATION.md) · [Closure report](CLOSURE_REPORT.md) · [Audit](audit/) · [Verified source](https://github.com/PhamPhuongg13/SAT-MapIt-Research/blob/5b83356943e2c19197e21a59499b9ea36d81f/src/cgra_verified.py).

Các sơ đồ được dựng lại từ phản ví dụ trong audit, không phải hình trích từ paper. Số liệu thực thi lấy từ evidence đã review, không phải lần chạy mới của bản báo cáo này.

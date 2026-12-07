# Stage 2 — Mapping Correctness

**SAT-MapIt Research | Không gian nghiệm tại II cố định**  
**Trạng thái:** Nghiệm thu trong mô hình register-oblivious · [Checkpoint Stage 2](https://github.com/PhamPhuongg13/SAT-MapIt-Research/commit/391f2b5035851aff6d76dfafb0a6c8d1400c2b7b)

## 1. Nghiên cứu bài toán gì?

Stage 1 sửa các ràng buộc SAT. Nhưng nếu miền ứng viên thiếu một mapping hợp lệ, SAT solver vẫn không thể tìm được nó. Stage 2 kiểm tra liệu cách sinh MS/KMS có bỏ sót nghiệm tại một $II$ cố định hay không.

```mermaid
flowchart LR
    A[DFG] --> B[ASAP / ALAP]
    B --> C[Mobility Schedule]
    C --> D[Kernel Mobility Schedule]
    D --> E[Mapping literals]
    E --> F[C1, C2, C3 và SAT solver]
    F --> G[Mapping]
    classDef focus fill:#fef3c7,stroke:#b45309,color:#78350f
    class B,C,D,E focus
```

$H$ là độ dài miền thời gian tham chiếu (từ 0 đến $H-1$); $II$ là khoảng cách giữa các lần bắt đầu iteration. Hai đại lượng này không nhất thiết bằng nhau.

ASAP tìm thời điểm sớm nhất theo dependency distance 0; ALAP tìm thời điểm muộn nhất theo deadline $H$. MS là khoảng từ ASAP đến ALAP. KMS fold những thời điểm đó thành `(cycle, iteration)`.

**Vấn đề không phải công thức ASAP/ALAP hay phép folding sai.** Vấn đề là tác giả dùng critical path làm deadline, trong khi critical path mới chỉ xét precedence chứ chưa đảm bảo đủ tài nguyên và kết nối.

## 2. Phản ví dụ: Critical path khiến SAT solver bỏ sót nghiệm

### 2.1. DFG và tài nguyên

Cho A sinh dữ liệu cho bốn consumer B, C, D, E. Tất cả cạnh có distance 0. CGRA có ba PE, PE0 kết nối trực tiếp với PE1 và PE2. Chọn $II=2$.

```mermaid
flowchart TD
    A((A)) --> B((B))
    A --> C((C))
    A --> D((D))
    A --> E((E))
```

Critical path dài hai operation (A → B), nên deadline gốc $H=2$. ASAP/ALAP cho A ở $t=0$, tất cả consumer ở $t=1$.

| Node | ASAP | ALAP | MS |
|---|---:|---:|---|
| A | 0 | 0 | {0} |
| B, C, D, E | 1 | 1 | {1} |

### 2.2. Vì sao miền gốc UNSAT?

| PE | Cycle 0 | Cycle 1 |
|---|---|---|
| PE0 | A | B |
| PE1 | — | C |
| PE2 | — | D |

**E không có chỗ.** Bốn consumer cùng cần cycle 1, nhưng chỉ có ba slot. Đổi cách chọn PE không giải quyết được. PE1 và PE2 ở cycle 0 còn trống nhưng không có literal cho consumer chạy tại $t=2$.

```mermaid
flowchart LR
    A[4 consumer tại t=1] --> B[Chỉ 3 slot]
    B --> C[UNSAT trong miền H=2]
    classDef bad fill:#fee2e2,stroke:#dc2626,color:#991b1b
    class B,C bad
```

### 2.3. Giữ nguyên II, chỉ mở rộng horizon

Cho phép $H=3$. Bốn consumer có thể chạy ở $t=1$ hoặc $t=2$.

| PE | t=0 | t=1 | t=2 |
|---|---|---|---|
| PE0 | A | — | — |
| PE1 | — | B | D |
| PE2 | — | C | E |

Fold bằng forward cycle numbering để dễ quan sát:

| PE | Cycle 0 | Cycle 1 |
|---|---|---|
| PE0 | A | — |
| PE1 | D | B |
| PE2 | E | C |

```mermaid
flowchart LR
    S[A ở t=0] --> B[B,C ở t=1]
    S --> D[D,E ở t=2]
    D --> F[Fold t=2 về cycle 0]
    classDef good fill:#dcfce7,stroke:#15803d,color:#14532d
    class D,F good
```

Bốn consumer nhận dữ liệu với delay 1, 1, 2, 2. PE0 trống tại cycle trung gian 1, nên OR được bảo toàn. D và E đọc trước khi A của iteration tiếp theo ghi OR (theo mô hình read-before-write).

| Thời gian thật | PE0 | PE1 | PE2 |
|---:|---|---|---|
| 0 | A₀ | — | — |
| 1 | — | B₀ | C₀ |
| 2 | A₁ | D₀ | E₀ |
| 3 | — | B₁ | C₁ |
| 4 | A₂ | D₁ | E₁ |

![Hình 1 — So sánh miền H=2 và H=3 tại cùng II=2](figures/horizon_counterexample.svg)

**Kết luận:** $H=2$ không có nghiệm, $H=3$ có nghiệm, nhưng cả hai đều có $II=2$. Original KMS sinh từ critical path có thể dẫn tới false UNSAT tại II cố định. Đây là lỗi về completeness của miền ứng viên, không phải SAT solver.

Pinned official schedule-to-constraints test đã tái hiện UNSAT với miền do official tự sinh; independent oracle có witness tại H=3. Đây chưa phải test trọn compiler từ LLVM đến assembly.

## 3. Hướng sửa: xây dựng miền hữu hạn đủ lớn

Tăng H thêm một đơn vị chỉ sửa được ví dụ trên. Muốn tổng quát, cần một cận $H^*$ mà nếu có nghiệm ở bất kỳ thời điểm nào thì có thể dịch nó về miền $[0,H^*-1]$ mà vẫn giữ mapping hợp lệ.

### 3.1. Giới hạn khoảng cách giữa hai node

Từ Stage 1, $1\le t_v+\delta II-t_u\le II$. Chuyển vế:

$$1-\delta II\le t_v-t_u\le(1-\delta)II.$$

Đặt $b_e=\max(|1-\delta II|,|(1-\delta)II|)$. Khi đó $|t_v-t_u|\le b_e$.

Với $II=2$ và các cạnh distance 0, $b_e=2$. Nếu A nối B, B nối C thì A và C cách nhau tối đa 4 cycle.

```mermaid
flowchart LR
    A((A)) -->|Tối đa 2| B((B)) -->|Tối đa 2| C((C))
    A -. Tối đa 4 .-> C
```

Trong mỗi weakly connected component $C$, chọn spanning tree $T_C$ và root $r$. Đặt:

$$B_C=\sum_{e\in T_C}b_e.$$

Cộng các cận dọc đường đi trên cây cho $|t_v-t_r|\le B_C$. Một node cô lập có $B_C=0$.

### 3.2. Dịch cả component mà không làm hỏng mapping

Giả sử $II=3$, root và hai node khác có thời điểm 20, 21, 22. Dịch cả component sang trái 15 cycle:

| | A | B | C |
|---|---:|---:|---:|
| Trước | 20 | 21 | 22 |
| Sau | 5 | 6 | 7 |
| Phase trước và sau | 2 | 0 | 1 |

```mermaid
flowchart LR
    A[20,21,22] -->|Trừ 5 lần II| B[5,6,7]
    B --> C[Giữ nguyên phase và delay]
    classDef good fill:#dcfce7,stroke:#15803d,color:#14532d
    class B,C good
```

Phép dịch theo bội số của II giữ nguyên modulo cycle, độ trễ trên từng edge, PE assignment và OR preservation. Vì không có edge giữa các weak component, có thể dịch từng component độc lập; tranh chấp resource giữa chúng cũng không đổi do phase giữ nguyên.

### 3.3. Chọn horizon có chứng minh

Chọn dịch sao cho root nằm trong $[B_C,B_C+II-1]$. Khoảng này có đúng II số nguyên liên tiếp, nên luôn chứa một đại diện của phase root. Mọi node của component cách root tối đa $B_C$, do đó:

$$0\le t'_v\le2B_C+II-1.$$

Suy ra một horizon đủ lớn:

$$\boxed{H^*=\max_C(2B_C+II).}$$

Ví dụ DFG A → B,C,D,E có bốn cạnh trên spanning tree, mỗi $b_e=2$, nên $B_C=8$ và $H^*=18$. Đây là **cận đủ**, không phải horizon tối ưu. Ví dụ thực tế chỉ cần H=3.

Implementation mới cấp cho mỗi node mọi thời điểm nguyên từ 0 đến $H^*-1$ trên mọi PE hợp lệ, fold bằng convention nhất quán, rồi áp dụng C1/C2/C3 verified. Không dùng lại deadline ASAP/ALAP để cắt bỏ những thời điểm có thể chứa nghiệm.

## 4. Kết quả đối chiếu

| Phương pháp | Phản ví dụ ở II=2 |
|---|---|
| Original reproduction / Stage 1 với H=2 | UNSAT |
| Official tự sinh MS/KMS | UNSAT |
| Official constraints với miền mở rộng thủ công | SAT |
| Independent oracle ở H=3 | SAT, có witness |
| Stage 2 verified mapper ở H*=18 | SAT, có witness |

```mermaid
flowchart TD
    A[Stage 1: Ràng buộc đúng] --> C[Verified fixed-II mapper]
    B[Stage 2: Miền ứng viên đủ] --> C
    C --> D[SAT iff tồn tại mapping trong stated model]
    D --> E[Stage 3: Kiểm tra finite registers]
```

Trong phạm vi mô hình, nếu SAT thì decode ra mapping hợp lệ; nếu có mapping hợp lệ thì phép dịch trên cho một đại diện nằm trong miền ứng viên, nên solver tìm được nghiệm. Đây là soundness và existence completeness tại II cố định, chưa phải minimum-II correctness.

Audit đã tái hiện Table 1/2 của running example và xác nhận mapping tác giả công bố. Điều đó không bác bỏ phản ví dụ ở trên: một ví dụ chạy đúng không đảm bảo mọi DFG đều đúng.

## 5. Bằng chứng và giới hạn

- Closure: 149 PASS, 0 FAIL, 0 SKIP; 216 fixed assignments Stage 2, ngoài 130 của Stage 1.
- Verified mapper được đối chiếu bằng absolute-time reference độc lập (`fixed_ii_reference.py`).
- $H^*$ bảo thủ, có thể tăng số biến SAT; chưa tối ưu cận hoặc runtime. Empty DFG dùng horizon 0.
- Mô hình vẫn giới hạn unit latency, $1\le\Delta\le II$, PE đồng nhất, kết nối trực tiếp; chưa có finite register feasibility hoặc tính đúng của toàn bộ compiler.

**Nguồn đọc sâu:** [Paper §4.1–4.2](https://doi.org/10.1145/3663675) · [Verified mapping](VERIFIED_MAPPING.md) · [Closure report](CLOSURE_REPORT.md) · [Audit](audit/) · [Verified mapper](https://github.com/PhamPhuongg13/SAT-MapIt-Research/blob/391f2b5035851aff6d76dfafb0a6c8d1400c2b7b/src/cgra_fixed_ii_verified.py).

Các sơ đồ, bảng timeline là minh họa được dựng từ phản ví dụ audit. Số liệu là evidence đã nghiệm thu, không phải lần chạy mới.

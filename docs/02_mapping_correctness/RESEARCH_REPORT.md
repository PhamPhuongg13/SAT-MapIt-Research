# SAT-MapIt — Fixed-II Mapping Correctness Research Report

## 1. Mục tiêu và kết luận

Stage 2 kiểm tra bài toán feasibility tại một `II` cố định, từ candidate-domain construction đến SAT solving, model decoding và independent validation. Phạm vi được khóa ở:

- unit-latency operations;
- homogeneous unit-capacity PEs;
- non-negative integer iteration distances;
- true dependency delay trong `[1,II]`;
- direct directed PE connectivity hoặc same-PE storage;
- register-oblivious formulation.

Kết luận chính:

1. Critical-path MS/KMS của paper và official implementation không globally existence-complete.
2. Có một phản ví dụ 5 nodes, 3 PEs, `II=2`: restricted KMS trả false UNSAT dù mapping hợp lệ tồn tại.
3. Một sufficient finite horizon

   $$H^*=\max_C(2B_C+II)$$

   bảo đảm chứa ít nhất một representative của mọi feasible fixed-II mapping trong stated model.
4. Corrected fixed-II mapper là sound và existence-complete trong đúng phạm vi trên.

Không có claim về finite register allocation, routing, minimum-II search, multi-cycle latency hoặc performance.

## 2. Pipeline được kiểm định

```mermaid
flowchart LR
    G[DFG + CGRA + fixed II] --> D[Candidate domain]
    D --> L[Mapping literals]
    L --> C[C1 + C2 + C3]
    C --> S[SAT solver]
    S --> X[Decode mapping variables]
    X --> V[Independent validator]
```

Stage 1 đã chứng minh fixed-domain formulation. Stage 2 tập trung vào bốn câu hỏi:

- Candidate domain có bỏ sót nghiệm không?
- SAT/UNSAT có khớp fixed-II feasibility không?
- Decoder có chỉ lấy mapping literals và inverse-fold đúng không?
- Witness SAT có vượt qua independent absolute-time semantics không?

## 3. Phương pháp MS/KMS gốc

### 3.1. ASAP, ALAP và MS

Paper xây ASAP và ALAP trên zero-distance DAG. Với unit latency:

$$ASAP(v)=\max_{(u,v)\in E_0}(ASAP(u)+1),$$

và với common deadline `T`:

$$ALAP(u)=\min_{(u,v)\in E_0}(ALAP(v)-1).$$

Mobility Schedule:

$$MS(n)=[ASAP(n),ALAP(n)]\cap\mathbb Z.$$

Topological induction chứng minh ASAP là earliest start; reverse induction chứng minh ALAP là latest start đối với deadline đã cho. Vì vậy MS complete đối với precedence constraints và deadline đó. Điều này không chứng minh deadline đủ cho resource/connectivity-constrained mapping.

### 3.2. KMS folding

Paper running example dùng reverse folding:

$$c=(t-H)\bmod II,$$

$$it=\left\lfloor\frac{H-1-t}{II}\right\rfloor,$$

$$t=H-(it+1)II+c.$$

Stage 2 thực thi toàn bộ running example và tái hiện Tables 1–2. Paper assignment thuộc generated domain và mapping trong Figure 3(b) hợp lệ. Tuy nhiên printed Eq. (18) có dạng forward và từ chối back edge `7→3` dưới reverse labels của chính example; đính chính này được lưu ở Stage 1 report.

### 3.3. Critical-path horizon

Paper và official code chọn horizon theo critical-path schedule length. Horizon này đủ cho precedence-only schedule nhưng có thể quá ngắn khi resource conflicts buộc operations dời sang absolute time muộn hơn mà vẫn giữ nguyên `II`.

Phải phân biệt:

| Tính chất | Kết quả |
|---|---|
| Folding invertible | Đúng |
| KMS chứa mọi point của MS đã cho | Đúng |
| MS complete đối với deadline đã cho | Đúng |
| Critical-path deadline complete cho fixed-II mapping | Sai; có counterexample |

## 4. Phản ví dụ bắt buộc

DFG:

```mermaid
flowchart LR
    A --> B
    A --> C
    A --> D
    A --> E
```

- 3 PEs.
- PE0 kết nối trực tiếp PE1 và PE2.
- Mọi edge có distance 0.
- Unit latency, `II=2`.
- Critical-path horizon `H=2`.

Original MS:

$$MS(A)=\{0\},$$

$$MS(B)=MS(C)=MS(D)=MS(E)=\{1\}.$$

KMS bắt bốn consumers dùng modulo cycle 1. Cycle này chỉ có ba PE slots, nên C2 làm restricted domain UNSAT.

Một witness ngoài critical-path MS:

| Node | PE | Absolute time | Modulo cycle |
|---|---:|---:|---:|
| A | 0 | 0 | 0 |
| B | 1 | 1 | 1 |
| C | 2 | 1 | 1 |
| D | 1 | 2 | 0 |
| E | 2 | 2 | 0 |

True delays là `{1,1,2,2}` và đều thuộc `[1,II]`. Resource slots khác nhau, connectivity hợp lệ và source output không bị overwrite ở protected cycles.

```mermaid
sequenceDiagram
    participant C0 as Modulo cycle 0
    participant C1 as Modulo cycle 1
    Note over C0: t=0: A@PE0
    Note over C1: t=1: B@PE1, C@PE2
    Note over C0: t=2: D@PE1, E@PE2
```

Observed results:

| System | Domain | Result | Classification |
|---|---|---|---|
| Original reproduction | Critical `H=2` | UNSAT | FALSE_UNSAT |
| Stage 1 verified reproduction | Critical `H=2` | UNSAT | FALSE_UNSAT |
| Official pinned schedule-to-constraints pipeline | Self-generated `H=2` | UNSAT | FALSE_UNSAT |
| Independent oracle | Bounded `H=3` | SAT + witness | TRUE_SAT |
| Corrected Stage 2 mapper | Proven finite domain | SAT + validated witness | TRUE_SAT |
| Lite pinned code | Supplied-MS KMS construction only | Restricted domain reproduced | Component evidence only |

False UNSAT bắt nguồn từ candidate generation, không phải C1/C2/C3 trên một domain đầy đủ.

## 5. Sufficient finite horizon

### 5.1. Edge-relative bound

Với edge `e=(s,d,δ)`, stated model yêu cầu:

$$1\le t_d+\delta II-t_s\le II.$$

Suy ra:

$$1-\delta II\le t_d-t_s\le (1-\delta)II.$$

Đặt:

$$b_e=\max\left(|1-\delta II|,|(1-\delta)II|\right).$$

Mọi valid mapping thỏa:

$$|t_d-t_s|\le b_e.$$

### 5.2. Weak component bound

Chọn một spanning tree `T_C` cho mỗi weakly connected component `C` và đặt:

$$B_C=\sum_{e\in T_C}b_e.$$

Theo triangle inequality trên tree path, mọi node `v∈C` cách root không quá `B_C`:

$$|t_v-t_{root}|\le B_C.$$

Self-loop không nối thêm node nên không thuộc spanning tree; nó vẫn được C3 kiểm tra feasibility. Isolated component có `B_C=0`.

### 5.3. Componentwise translation

Định nghĩa equivalence relation:

$$t'_v=t_v+k_CII,\qquad v\in C,$$

với integer `k_C` có thể khác nhau giữa các weak components.

Phép dịch bảo toàn:

1. **Dependency timing:** hai endpoint của mỗi edge cùng component, nên cùng tăng `k_CII` và `Δ` không đổi.
2. **Resource slots:** `t'_v mod II = t_v mod II`; kể cả conflicts giữa hai component cũng không đổi.
3. **Connectivity:** PE assignment không đổi.
4. **Data preservation:** protected modulo cycles và occupancy trên source PE không đổi.

### 5.4. Normalize vào finite interval

Với mọi residue của root, tồn tại `k_C` sao cho:

$$B_C\le t'_{root}\le B_C+II-1.$$

Kết hợp path bound:

$$0\le t'_v\le 2B_C+II-1.$$

Do đó đặt:

$$\boxed{H^*=\max_C(2B_C+II)}.$$

Mọi feasible mapping có một equivalent representative trong:

$$t\in[0,H^*-1].$$

Chiều ngược lại hiển nhiên vì mọi witness trong finite domain cũng là full-model witness. Vì vậy:

$$\boxed{F_{full}(II)\ne\varnothing\iff F_{H^*}(II)\ne\varnothing.}$$

Đây là existence completeness, không yêu cầu mọi absolute schedule xuất hiện nguyên văn.

## 6. Verified fixed-II implementation

`src/cgra_fixed_ii_verified.py` thực hiện trực tiếp proof construction:

```mermaid
flowchart LR
    E[Edges + II] --> B[Compute b_e]
    B --> T[Spanning-tree B_C]
    T --> H[H*]
    H --> A[All times 0..H*-1]
    A --> F[Reverse fold]
    F --> CNF[Verified C1/C2/C3]
    CNF --> SAT[Glucose]
    SAT --> DEC[Decode mapping literals only]
    DEC --> ORA[Independent validator]
```

Implementation hiện sinh mọi time point trong `[0,H^*-1]` cho mỗi node. Nó không dùng ASAP/ALAP để thu hẹp domain. Dùng ASAP/ALAP với deadline mới có thể là hướng nghiên cứu sau, nhưng chưa có proof/implementation trong Stage 2.

Independent oracle trong `src/fixed_ii_reference.py` không gọi KMS hoặc SAT helpers. Nó kiểm tra placement, resource slots, true delays, directed connectivity, same-PE semantics và periodic output preservation bằng absolute time.

## 7. Paper, official code và reproduction

| Component | Paper | Official code | Reproduction | Verified Stage 2 |
|---|---|---|---|---|
| Indexing | Reverse trong Table 2 | Forward | Reverse | Reverse |
| ASAP/ALAP | Mô tả high level | LLVM-phi-specific traversal | Zero-distance DAG topo | Không dùng để giới hạn complete domain |
| Horizon | Critical path | Critical path | Caller/critical path | Proven `H*` |
| KMS claim | “Superset of all possible mappings” | Restricted by generated MS | Restricted | Existence-complete finite domain |
| Eq. (18) | Forward-shaped, inconsistent with example | Forward branch consistent | Forward condition copied into reverse labels | General reverse true-delay rule |
| Back-edge preservation | Linear/cyclic issue | Confirmed false UNSAT branch | Stage 1 corrected | Verified cyclic steps |
| Decoder | Literal assignment | Integrated with tool | Component-level | Projects only `var_info`, inverse-folds, validates |

Official evidence gọi actual `DFG` objects và trực tiếp chạy `generateASAP`, `generateALAP`, `generateMS`, `generateKMS`, C1, C2 và C3 tại fixed `II`. Nó không bao gồm LLVM parser, automatic II progression, assembly generation hoặc RA. Lite evidence chỉ bao phủ KMS construction.

## 8. Verification results

- Full closure suite: **149 PASS, 0 FAIL, 0 SKIP**.
- Clean-checkout verification: **149 PASS**.
- Stage 1 fixed-domain assignments: **130**.
- Stage 2 absolute-time fixed assignments: **216**.
- Coverage gồm `II=1`, multiple iterations, ordinary/back dependencies, wrap-around, full-period delay, self-loop, fan-in/fan-out, directed connectivity, disconnected components, isolated nodes, large iteration distance và empty DFG.

Execution evidence được giữ nguyên tại `../../results/mapping_test_execution.log`; machine-readable results tại `../../results/mapping_audit_results.json` và `../../results/mapping_counterexamples.json`.

## 9. Correctness guarantee và limitations

Corrected mapper là sound và existence-complete cho fixed `II` trong stated model. Cụ thể:

$$SAT\Rightarrow\text{independently valid mapping},$$

$$\text{feasible full-model mapping exists}\Rightarrow SAT.$$

Không suy rộng kết luận sang:

- finite register capacity hoặc register assignment;
- multi-hop routing;
- operation latency lớn hơn 1;
- dependency delay ngoài `[1,II]`;
- heterogeneous/specialized PEs và operation support;
- branch-placement restrictions của full official toolchain;
- minimum-II search, optimization hoặc performance.

## 10. Provenance và tài liệu liên quan

- Reviewed Stage 2 checkpoint: `1fb3df5016a3b3ffd165d94c1c941fdcb3c38a04`.
- Final closure commit trước restructuring: `391f2b5035851aff6d76dfafb0a6c8d1400c2b7b`.
- Official SAT-MapIt: `82c30993b087fb1b836f7e5d485bcc6db04b6fe7`.
- SAT-MapIt-Lite: `65f042e4f1e8cf488b366cbc58a5daeea9a308f4`.
- [Verified mapping specification](VERIFIED_MAPPING.md)
- [Closure report](CLOSURE_REPORT.md)
- [Detailed audit evidence](audit/)

Stage 2 đã đóng và không tự động chuyển sang Stage 3.

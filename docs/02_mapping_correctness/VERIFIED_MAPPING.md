# Verified Fixed-II Mapping Specification

## 1. Scope

Specification này định nghĩa correctness guarantee của `src/cgra_fixed_ii_verified.py` cho một `II` cố định. Assumptions:

- unit-latency operations;
- homogeneous unit-capacity PEs;
- non-negative integer edge distance `δ`;
- true dependency delay trong `[1,II]`;
- direct directed connectivity hoặc same-PE internal storage;
- register-oblivious semantics.

## 2. Inputs và placement

Input gồm DFG `G=(N,E)`, directed PE topology `A`, và positive integer `II`.

Một placement là:

$$M(n)=(p_n,t_n),\qquad n\in N,$$

trong đó `p_n` là PE và `t_n∈ℤ` là absolute reference time. Modulo resource slot:

$$slot(n)=(p_n,t_n\bmod II).$$

## 3. Reference validity predicate

`P(M)` đúng khi và chỉ khi:

### Placement completeness

Mỗi node có đúng một placement và không có placement cho unknown node.

### Resource capacity

$$n\ne m\Rightarrow slot(n)\ne slot(m).$$

### Dependency timing

Với edge `e=(s,d,δ)`:

$$\Delta_e=t_d+\delta II-t_s,$$

$$1\le\Delta_e\le II.$$

### Connectivity

$$p_s=p_d\quad\lor\quad p_d\in connections[p_s].$$

Adjacency có hướng source→destination. Same PE không phụ thuộc topology có self-loop hay không.

### Periodic data preservation

Nếu `p_s≠p_d`, source PE phải không có instruction khác tại strict intermediate phases:

$$Q_e=\{(t_s+k)\bmod II:1\le k<\Delta_e\}.$$

Không tồn tại selected node `z∉{s,d}` sao cho:

$$p_z=p_s\land(t_z\bmod II)\in Q_e.$$

Nếu source và destination cùng PE, value có thể dùng abstract internal register; finite register capacity nằm ngoài specification.

## 4. Complete finite candidate domain

Từ timing inequality của edge:

$$b_e=\max(|1-\delta II|,|(1-\delta)II|).$$

Với spanning tree `T_C` của weak component `C`:

$$B_C=\sum_{e\in T_C}b_e.$$

Sufficient horizon:

$$H^*=\max_C(2B_C+II),$$

và `H*=0` cho empty DFG.

Mapper tạo domain:

$$D(n)=\{0,1,\ldots,H^*-1\},\qquad n\in N.$$

Không có ASAP/ALAP pruning trong implementation đã verified.

## 5. Equivalence relation và completeness proof

Hai schedules equivalent nếu tồn tại integer `k_C` cho từng weak component sao cho:

$$t'_v=t_v+k_CII\quad\forall v\in C,$$

và PE assignments không đổi.

Phép dịch bảo toàn dependency delays, modulo resource slots, connectivity và periodic preservation. Mỗi component có thể được dịch để root nằm trong `[B_C,B_C+II-1]`; mọi node khi đó nằm trong `[0,2B_C+II-1]`. Vì vậy mọi feasible mapping có một equivalent representative trong `D`.

## 6. SAT encoding

Absolute candidates được reverse-fold:

$$c=(t-H^*)\bmod II,$$

$$it=\left\lfloor\frac{H^*-1-t}{II}\right\rfloor.$$

Mapping literals `x_{n,p,c,it}` được encode bằng verified Stage 1 constraints:

- C1: exactly one literal cho mỗi node;
- C2: at most one literal cho mỗi `(PE,cycle)`;
- C3: true-delay timing, directed connectivity, same-PE alternative và cyclic preservation.

Tseitin auxiliaries chỉ phục vụ CNF; decoder chiếu model lên mapping variable IDs trong `var_info`.

## 7. Correctness theorem

Gọi `F(M,a)` là CNF với mapping assignment `M` và auxiliaries `a`.

Fixed-domain Stage 1 proof cho:

$$\exists a:F(M,a)\iff P(M).$$

Finite-horizon theorem cho:

$$F_{full}(II)\ne\varnothing\iff F_{H^*}(II)\ne\varnothing.$$

Kết hợp hai kết quả:

$$\boxed{SAT\iff\text{một valid fixed-II mapping tồn tại trong stated model}.}$$

Sau SAT, decoded mapping còn được kiểm tra lại bởi independent absolute-time validator. Decoder thiếu node, lặp node hoặc witness vi phạm semantics không được trả như kết quả hợp lệ.

## 8. Boundary behavior

- Empty DFG: `H*=0`, empty mapping SAT.
- Isolated nodes: component bound 0; phases vẫn được biểu diễn trong interval dài `II`.
- Self-loop: không thêm tree edge nhưng timing/C3 vẫn quyết định feasibility.
- Multiple/parallel recurrence edges: tree edge đủ để bound relative time; mọi edge còn lại vẫn được C3 kiểm tra.
- Disconnected components: dịch độc lập theo bội `II` giữ nguyên cả cross-component resource conflicts.
- Iteration distance lớn hơn 1: đi vào `b_e` và true-delay equation; không bị giới hạn ở distance 0/1.

## 9. Non-guarantees

Specification không bảo đảm:

- finite-register executability;
- routed multi-hop communication;
- arbitrary operation latency hoặc delay lớn hơn `II`;
- support constraints của heterogeneous PEs;
- branch/SEL restrictions trong full official toolchain;
- minimum `II`, optimal mapping, runtime hoặc CNF efficiency.

Status: **CORRECTED_AND_PROVEN** trong stated fixed-II model.

# KMS global existence completeness

## Ba cấp độ

1. Folding correctness: bijection giữa absolute time và `(cycle,iteration)` khi `H,II` cố định.
2. Domain completeness đối với MS: mọi point trong MS được fold.
3. Global existence completeness: nếu full fixed-II model có witness thì KMS phải biểu diễn ít nhất một equivalent witness.

Stage 1 đã chứng minh (1), (2), kể cả correction `II>H`. Stage 2 bác bỏ (3) cho critical-path MS/KMS gốc.

## Mandatory counterexample

DFG `A→B,C,D,E`, mọi distance 0; `II=2`; topology có PE0 kết nối PE1, PE2. Critical path cho `H=2`:

```text
MS(A)={0}; MS(B)=MS(C)=MS(D)=MS(E)={1}
```

Bốn consumers phải chiếm bốn `(PE,cycle=1)` slots nhưng chỉ có ba PEs, nên restricted KMS UNSAT. Witness ngoài domain:

| Node | PE | t | modulo cycle |
|---|---:|---:|---:|
| A | 0 | 0 | 0 |
| B | 1 | 1 | 1 |
| C | 2 | 1 | 1 |
| D | 1 | 2 | 0 |
| E | 2 | 2 | 0 |

Delays là 1,1,2,2; mọi delay thuộc `[1,II]`; C2, connectivity và preservation đều valid. Exhaustive oracle: horizon 2 UNSAT, horizon 3 SAT.

Observed execution:

| System/domain | Result | Classification |
|---|---|---|
| Original reproduction, `H=2` | UNSAT | FALSE_UNSAT |
| Stage 1 verified, `H=2` | UNSAT | FALSE_UNSAT |
| Official pinned, generated `H=2` KMS | UNSAT | FALSE_UNSAT |
| Official constraints, extended `H=3` domain | SAT | TRUE_SAT |
| Lite pinned KMS | same restricted domain | FALSE_UNSAT candidate-domain |
| Independent oracle, `H=3` | SAT + witness | TRUE_SAT |
| Stage 2 mapper | SAT + validated witness | TRUE_SAT |

Official reproduction dùng supported `3×1` torus-like neighbor function; topology có thêm links nhưng không làm restricted resource contradiction biến mất.

## Sufficient finite horizon theorem

Với edge `e=(s,d,δ)` và valid timing:

$$1\le t_d+δII-t_s\le II,$$

suy ra:

$$1-δII\le t_d-t_s\le (1-δ)II.$$

Đặt:

$$b_e=\max(|1-δII|, |(1-δ)II|).$$

Chọn một spanning tree cho mỗi weakly connected component `C` và đặt `B_C` bằng tổng `b_e` trên tree. Mọi node cách root không quá `B_C` theo absolute time.

Định nghĩa equivalence:

$$t'_v=t_v+k_CII\quad(v\in C),$$

với integer `k_C` độc lập cho mỗi component. Phép dịch này giữ nguyên:

- `(PE,t mod II)` và mọi cross-component resource conflict;
- dependency delay vì hai đầu edge cùng component;
- connectivity;
- periodic preservation cycles.

Chọn `k_C` để root nằm trong `[B_C,B_C+II-1]`. Khi đó mọi node thuộc:

$$0\le t'_v\le 2B_C+II-1.$$

Do đó sufficient horizon:

$$H^*=\max_C(2B_C+II).$$

Candidate domain cho mỗi node là mọi integer `t∈[0,H^*-1]`. Mọi full-model witness có một equivalent representative trong domain này; chiều ngược lại hiển nhiên vì domain dùng cùng constraints. Vì vậy:

$$F_{full}(II)\ne\varnothing\iff F_{H^*}(II)\ne\varnothing.$$

Proof áp dụng cho stated unit-latency model, không phụ thuộc critical-path horizon. Bound bảo thủ và không có tightness claim.

Implementation `build_complete_time_domain` sinh trực tiếp **mọi** thời điểm `0..H*-1` cho từng node. Nó không gọi ASAP/ALAP để thu hẹp miền. Closure regression đối chiếu proof và code cho disconnected components, isolated nodes, distance lớn hơn 1, multiple parallel/recurrence edges, self-loops, cross-component resource slots và empty DFG. Dùng ASAP/ALAP với deadline mới có thể giảm domain nhưng chưa được chứng minh/triển khai ở closure này.

## Status

- Paper prose “KMS … superset of all possible mappings” nếu hiểu global: **PAPER_UNPROVEN_CLAIM / COUNTEREXAMPLE_FOUND**.
- Original/official critical-path candidate domain: **COUNTEREXAMPLE_FOUND**.
- Stage 2 sufficient-domain construction: **CORRECTED_AND_PROVEN** trong stated model.
- Không claim completeness khi thêm finite registers, routing, multi-cycle latency hoặc restrictions khác.

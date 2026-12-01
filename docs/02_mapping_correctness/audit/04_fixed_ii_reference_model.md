# Independent fixed-II reference model

## Interface và semantics

`src/fixed_ii_reference.py` nhận nodes, edges `(s,d,δ)`, directed PE adjacency, fixed `II`, và mapping `node → (PE,absolute_time)`.

Nó kiểm tra trực tiếp:

1. key set đúng bằng node set;
2. uniqueness của `(PE,t mod II)`;
3. `1 ≤ t_d+δII-t_s ≤ II`;
4. same PE hoặc direct directed edge `PE_s→PE_d`;
5. cross-PE output không bị instruction khác ghi đè tại strict intermediate periodic steps.

Same-PE delivery là register-oblivious. Validator không import MS, KMS, literal generation hay SAT encoders.

`exhaustive_witness` enumerates bounded absolute-time placements và trả witness đầu tiên. `None` chỉ có nghĩa bounded UNSAT trừ khi caller dùng horizon đã được chứng minh sufficient.

## Corrected mapper pipeline

`src/cgra_fixed_ii_verified.py` thực hiện:

```mermaid
flowchart LR
  G[DFG + CGRA + fixed II] --> H[Sufficient horizon]
  H --> D[Complete absolute-time domain]
  D --> F[Reverse fold + literals]
  F --> C[C1 + C2 + verified C3]
  C --> S[Glucose]
  S --> P[Project mapping variables]
  P --> I[Inverse fold]
  I --> V[Independent validator]
```

Decoder chỉ xét variable IDs có trong `var_info`; auxiliary variables bị loại. Exactly-one được kiểm tra bởi CNF và duplicate node còn được decoder reject phòng vệ.

## Soundness và completeness

- CNF equivalence trong mỗi fixed domain kế thừa Stage 1 proofs và 130 differential mappings.
- Stage 2 thêm 216 fixed absolute mappings được fix bằng assumptions và so hai chiều với independent validator.
- Sufficient-horizon theorem nâng domain completeness thành existence completeness cho stated model.
- `build_complete_time_domain` dùng nguyên interval `[0,H^*-1]`; không có ASAP/ALAP pruning.
- Mỗi SAT model được decode rồi validate độc lập; invalid decode gây assertion thay vì được trả cho caller.

## Limitations

Không finite register assignment, multi-hop routing, supported-op restrictions, branch placement restriction, multi-cycle operations, minimum-II search hay performance claim. Exhaustive oracle chỉ dùng trong tests.

Status: **CORRECTED_AND_PROVEN** trong fixed-II, unit-latency, direct-connectivity, register-oblivious model.

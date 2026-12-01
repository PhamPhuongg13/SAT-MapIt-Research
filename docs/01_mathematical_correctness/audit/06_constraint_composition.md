# Stage F - Constraint Composition

## Eq. (8) và full formula

Paper viết:

$$
\xi=\bigvee_{(n_s,n_d)\in KMS}D(n_s,n_d).\tag{8}
$$

Notation không type-correct: KMS chứa node occurrences, còn pair phải thuộc một DFG edge và candidate literals. Intended correction:

$$
C3=\bigwedge_{e\in E}\bigvee_{(x_s,x_d)\in P_e}validPair_e(x_s,x_d),
$$

$$F=C1\land C2\land C3.$$

**Eq. (8) status:** displayed `AMBIGUOUS_SPECIFICATION`; explicit edge-indexed form `CORRECTED_AND_PROVEN` dưới component assumptions.

## Composition proof

C1 chọn duy nhất literal $x_n$ cho mỗi node. C2 đúng iff không hai selected literals chia sẻ `(PE,cycle)`. Với mỗi edge, mỗi Tseitin term tương đương conjunction của chosen pair và preservation literals; vì source/destination unique, edge OR true iff chosen pair thỏa temporal, connectivity và gamma/zeta. `encode_C3` concatenate CNF theo edge, tức conjunction.

Do đó, trên fixed KMS domain và assumptions:

$$F(M)\iff P(M).$$

Kết luận này không chứng minh KMS global completeness.

## Computational verification

`tests/test_constraint_composition.py` tạo DFG 3 node, 2 PEs, 2 cycles, enumerate toàn bộ $4^3=64$ fixed mappings. Mỗi mapping được so giữa independent real-time/resource/connectivity/preservation oracle và CNF với mapping variables fixed bằng SAT assumptions.

Kết quả: 64/64 equivalence PASS. Full suite: 98 tests PASS.

## False SAT/UNSAT findings

| Layer | Finding | Classification |
|---|---|---|
| Paper Eq. (4) | Thiếu AMO pairs | False SAT |
| Paper Eq. (5) | Cấm cả khác resource slot | False UNSAT |
| Eq. (6) original | Sai chiều iteration | False SAT |
| Reproduction Eq. (18) | Không đổi convention | False SAT và false UNSAT |
| Eq. (17) original | Bỏ wrap overwrite | False SAT |
| Reproduction KMS, `II>H` | Miền thiếu resource slot | False UNSAT |
| Official D=0 same-PE | Bỏ internal-register alternative | Potential false UNSAT |

## Remaining limitations

Exhaustive small domain không thay proof. KMS completeness, finite registers, routing và multi-cycle latency không suy ra từ fixed-domain equivalence. Official BR/SEL restrictions có thể giảm solution domain và nằm ngoài mathematical core.

# Stage B - Boolean and Resource Constraints

## Eq. (4) - C1

Section 4.2, PDF p. 10:

$$
\phi(n)=\bigvee_{v_i\in L(n)}v_i,
\quad
\alpha(n)=\bigwedge_{(v_i,v_j)\in M(n)}\neg(v_i\land v_j),
\quad
\beta(n)=\phi(n)\land\alpha(n). \tag{4}
$$

Paper định nghĩa $M(n)$ chỉ cho cặp có đồng thời $p_1\ne p_2$, $c_1\ne c_2$, $it_1\ne it_2$. Hai literal cùng node và PE nhưng khác cycle có thể cùng true mà không bị cấm: **false acceptance**.

Correction tối thiểu:

$$M'(n)=\{(v_i,v_j):i<j,\ v_i,v_j\in L(n)\}.$$

Official xét mọi `i<j`. Reproduction dùng sequential counter. Projection proof: positive clause loại zero true; counter state cấm true literal thứ hai; mọi exactly-one assignment có extension auxiliary. Empty domain sinh empty clause. Tests exhaustive cho 0, 1, 4 literals và auxiliary freshness.

**Status:** paper `COUNTEREXAMPLE_FOUND`; correction/official/reproduction `CORRECTED_AND_PROVEN`.

## Eq. (5) - C2

$$
M(n,m)=\bigwedge_{(v_i,w_j)\in V(n,m)}\neg(v_i\land w_j),
\qquad
\xi=\bigwedge_n\bigwedge_{m>n}M(n,m). \tag{5}
$$

Displayed $V(n,m)$ chỉ yêu cầu lexicographic order, thiếu same PE/same cycle. Do đó literal reading cấm cả hai mappings ở khác resource slots: **false rejection**.

Correction:

$$V'(n,m)=\{(v_i,w_j):p(v_i)=p(w_j),\ c(v_i)=c(w_j)\}.$$

Iteration label không thuộc resource key. Official nhóm `(cycle,PE)`; reproduction kiểm tra `pe1 == pe2 and cycle1 == cycle2`. **Status:** paper `COUNTEREXAMPLE_FOUND`; intended/official/reproduction `CORRECTED_AND_PROVEN`.

## Tseitin conjunction

Với $a\leftrightarrow\bigwedge_i l_i$, reproduction sinh $(\neg a\lor l_i)$ và $(a\lor\neg l_1\lor\cdots\lor\neg l_k)$. Hai chiều implication chứng minh logical equivalence. Truth table 8 assignments PASS.

**Status: `PROVEN_CORRECT` dưới invariant auxiliary IDs fresh.**

## Test evidence và limitations

`tests/test_boolean_constraints.py` bao phủ empty/single/multiple C1, same-slot C2 qua khác KMS iteration, Tseitin, Eq. (4)/(5) counterexamples. API không tự validate `next_var`; proof giả định caller truyền ID fresh. Duplicate integer variable ID là malformed input.

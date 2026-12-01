# Stage E - Data Preservation

## Scope và independent oracle

Eq. (11), (13), (14), (16), (17), Section 4.2, PDF p. 12. Formulation là **register-oblivious**; finite register allocation nằm ngoài scope.

Oracle không dùng modulo formula hay `build_V`. Với source cycle $c_s$ và true delay $\Delta t$, nó mô phỏng:

$$c(k)=(c_s+k)\bmod II,\qquad k=1,\ldots,\Delta t-1.$$

Output preserved iff không selected literal nào dùng source PE ở các cycle đó. Implementation: `tests/reference_oracle.py`.

## Eq. (11) - Gamma

$$
\gamma=\bigvee_{(v_i,w_j)\in A(n_s,n_d)}(v_i\land w_j).\tag{11}
$$

Outer Eq. (9) chọn gamma khi distance 1, nên open interval giữa endpoints rỗng. Dưới C1, chosen pair duy nhất; disjunction đúng iff pair thuộc $A$. **Status: `PROVEN_CORRECT` với temporal-filtered A.**

## Eq. (13) và Eq. (14)

$$\zeta=\zeta_1\lor\zeta_2.\tag{13}$$

$$
\zeta_1=\bigvee_{(v_i,w_j)\in B(n_s,n_d)}(v_i\land w_j).\tag{14}
$$

OR đúng vì chỉ cần internal-register hoặc output-register mechanism. Eq. (14) cho same-PE internal storage, đúng ở register-oblivious level. Official lại bỏ same-PE khi modulo distance 0 (`continue`), khác Eq. (14) và có potential false rejection. Reproduction cho zeta1 với mọi `distance != 1`.

**Status:** Eq. (13)/(14) paper/reproduction `PROVEN_CORRECT`; official zero-residue same-PE `COUNTEREXAMPLE_FOUND` bằng source inspection/minimal assignment.

## Eq. (16) - Zeta2

$$
\zeta_2=\bigvee_{(v_i,w_j)\in A}
\left(v_i\land w_j\land\neg\left(\bigvee_{z_k\in V}z_k\right)\right).\tag{16}
$$

De Morgan cho $\neg\bigvee z_k\iff\bigwedge\neg z_k$. Reproduction Tseitin-encode `[x,y,-z1,...]` rồi OR terms, đúng logical structure. **Status: `PROVEN_CORRECT` nếu V đúng.**

## Eq. (17) - Protected set

Paper:

$$
V(n_s,n_d)=\{z_k:f_c(v_i)<f_c(z_k)<f_c(w_j),\ z_k\in L\}.\tag{17}
$$

Prose yêu cầu same source PE nhưng displayed set không ghi. Counterexample nhỏ: $II=3$, $c_s=2$, $c_d=1$. Real path $2\to0\to1$ nên cycle 0 phải protected; linear inequality cho empty set: **false acceptance**.

Correction:

$$
D=(c_d-c_s)\bmod II;\quad D:=II\text{ nếu }D=0,
$$

$$D_k=(c_k-c_s)\bmod II,$$

$$V'=\{z_k:p_k=p_s,\ 0<D_k<D\}.$$

Clock step $k$ đến $(c_s+k)\bmod II$. Với $1\le k<D$, modulo distance là $k$; ngược lại mọi $0<D_k<D$ đạt được ở real step $D_k$. Vì $D\le II$, correspondence một-một. Exhaustive test kiểm tra mọi cycle pair với $II=1..6$, gồm zero residue và other PE.

Official duyệt hai ranges khi wrap và mọi cycle trừ source khi residue 0. Original reproduction dùng linear interval; corrected/verified dùng modulo interval.

**Status:** paper/original `COUNTEREXAMPLE_FOUND`; official cross-PE và corrected reproduction `CORRECTED_AND_PROVEN`.

## Boundaries và limitations

Multiple consumers tạo conjunction obligations theo edge. Endpoints không tính là overwrite. `II=1` cho empty intermediate set; same source/destination cycle delay $II$ bảo vệ mọi cycle khác source. Sub-cycle read/write semantics, finite registers và multi-hop routing ngoài scope.

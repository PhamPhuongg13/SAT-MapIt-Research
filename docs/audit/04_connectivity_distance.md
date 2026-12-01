# Stage D - Connectivity and Distance

## Eq. (7) - Neighborhood function

Section 4.2, PDF p. 11:

$$
f_n(v_1,v_2)=
\begin{cases}
2,&\text{neighbor PEs and }p_1\ne p_2,\\
1,&\text{same PE},\\
0,&\text{otherwise}.
\end{cases}\tag{7}
$$

Ba trường hợp rời nhau và phủ toàn PE pair domain. Nhánh 2 là direct inter-PE transfer; nhánh 1 là internal-register path. Với directed topology, kiểm tra phải theo source-to-destination.

Reproduction dùng `p_d in connections[p_s]`, nên yêu cầu caller chứa self-loop cho same PE. Official luôn nhận same PE và dùng wrap-around 2D torus dù comment gọi là mesh. Tests xác nhận same PE, neighbor, non-neighbor và asymmetric direction.

**Status:** classification `PROVEN_CORRECT`; paper wording/reflexivity `AMBIGUOUS_SPECIFICATION`.

## Eq. (12) - Set A

$$
A(n_s,n_d)=\{(v_i,w_j):f_n(v_i,w_j)>0,\ v_i\in L(n_s),\ w_j\in L(n_d)\}.\tag{12}
$$

Connectivity filter đúng, nhưng displayed formula không ghi temporal filter dù prose trước Eq. (6) yêu cầu. Official và reproduction lọc timing trước connectivity. **Status:** `PROVEN_CORRECT` nếu input đã temporal-filtered; standalone `AMBIGUOUS_SPECIFICATION`.

## Eq. (15) - Set B

$$
B(n_s,n_d)=\{(v_i,w_j):f_n(v_i,w_j)=1,\ v_i\in L(n_s),\ w_j\in L(n_d)\}.\tag{15}
$$

$f_n=1$ chính xác cho same PE, nên $B\subseteq A$ là internal-register alternative. **Status: `PROVEN_CORRECT` dưới temporal-filter assumption.**

## Eq. (9) - Gamma/Zeta classification

$$
D(n_s,n_d)=
\begin{cases}
\gamma,&distance=1,\\
\zeta,&distance\ne1.
\end{cases}\tag{9}
$$

Đây là partition đầy đủ. Distance 1 không có intermediate cycle; nhánh khác cho storage/preservation. **Status: `PROVEN_CORRECT` như case partition.**

## Eq. (10) - Modulo distance

$$D_{mod}=(c_d-c_s+II)\bmod II.\tag{10}$$

Đây là forward cyclic residue trong $\{0,\ldots,II-1\}$. Nhưng mệnh đề paper rằng nó luôn bằng số cycle chờ sai khi residue 0 và true delay là full period.

Counterexample: $II=4$, $c_s=c_d=2$, adjacent valid instances. Eq. (10) trả 0, delay thật là 4. Sau temporal validation:

$$
D=\begin{cases}
II,&D_{mod}=0,\\
D_{mod},&\text{otherwise}.
\end{cases}
$$

Official có explicit zero branch; corrected reproduction đặt $D=II$ trong `build_V`. **Status:** residue `PROVEN_CORRECT`; “true wait” claim `COUNTEREXAMPLE_FOUND`; piecewise interpretation `CORRECTED_AND_PROVEN`.

## Remaining limitations

`connections` phải cung cấp topology direction/latency; audit không kiểm chứng multi-hop routing. Official torus là architecture choice, không phải theorem tổng quát.

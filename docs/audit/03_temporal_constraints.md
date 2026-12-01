# Stage C - Temporal Constraints

## Source và conventions

- Eq. (6): Section 4.2, PDF p. 10.
- Eq. (18): Section 4.2, PDF p. 12.
- Table 2, Eq. (3), Figure 3 và satisfying literals của paper dùng reverse folding.
- Printed Eq. (18) có dạng đúng cho forward labels; official dùng forward folding.
- Reproduction dùng reverse folding.

Với reproduction:

$$
\Delta t=t_d+dII-t_s=(it_s-it_d+d)II+c_d-c_s.
$$

Audit dùng unit-latency window $1\le\Delta t\le II$. Đây là formulation restriction, không phải physical requirement tổng quát.

## Derivation tổng quát

Vì $-(II-1)\le c_d-c_s\le II-1$:

$$
1\le\Delta t\le II
\iff
\begin{cases}
it_s=it_d-d,&c_d>c_s,\\
it_s=it_d+1-d,&c_d\le c_s.
\end{cases}
$$

Hai nhánh là cần và đủ vì hệ số của $II$ lần lượt phải bằng 0 hoặc 1. `src/cgra_verified.py` hiện thực công thức này; exhaustive oracle test dùng $II=1..6$, $d=0..3$.

## Eq. (6) - Ordinary dependency

Paper:

$$
\begin{cases}
c_d\le c_s,&it_s\ne it_d,\\
c_d>c_s,&it_s=it_d.
\end{cases}\tag{6}
$$

Counterexample reverse convention: $II=3$, source $(c_s,it_s)=(2,0)$, destination $(0,1)$. Eq. (6) nhận nhưng $\Delta t=-5$: **false acceptance**.

Correction reverse convention:

$$
\begin{cases}
c_d\le c_s,&it_s=it_d+1,\\
c_d>c_s,&it_s=it_d.
\end{cases}
$$

Official dùng điều kiện tương đương `it_s < it_d` với chênh một trong forward convention. **Status:** original `COUNTEREXAMPLE_FOUND`; corrected/verified `CORRECTED_AND_PROVEN`.

## Eq. (18) - Back dependency

Printed paper equation, $d=1$:

$$
\begin{cases}
c_d\le c_s,&it_s=it_d,\\
c_d>c_s,&it_s>it_d.
\end{cases}\tag{18}
$$

Với “at most one iteration apart”, công thức này đúng trong **forward convention**. Tuy nhiên paper running example dùng reverse labels. Back edge $7\to3$ trong satisfying assignment có:

$$II=3,\quad(c_s,it_s)=(0,0),\quad(c_d,it_d)=(1,1),\quad d=1.$$

Reverse true delay là:

$$\Delta=(it_s-it_d+d)II+c_d-c_s=1.$$

Mapping hợp lệ, nhưng nhánh $c_d>c_s$ của printed Eq. (18) đòi $it_s>it_d$, tức $0>1$, nên từ chối. Đây là **false rejection từ chính running example** và chứng minh printed paper formulation không nhất quán với convention mà Table 2/Eq. (3) sử dụng.

Reproduction cũng copy nguyên printed equation trong reverse convention:

- False acceptance: $II=3$, source `(0,1)`, destination `(1,0)`, $\Delta t=7>II$.
- False rejection: source `(0,0)`, destination `(1,1)`, $\Delta t=1$.

Correction reverse convention cho $d=1$:

$$
\begin{cases}
it_s=it_d,&c_d\le c_s,\\
it_s=it_d-1,&c_d>c_s.
\end{cases}
$$

Forward formula tổng quát là:

$$
\begin{cases}
it_s=it_d+d,&c_d>c_s,\\
it_s=it_d+d-1,&c_d\le c_s.
\end{cases}
$$

Reverse formula tổng quát là:

$$
\begin{cases}
it_s=it_d-d,&c_d>c_s,\\
it_s=it_d+1-d,&c_d\le c_s.
\end{cases}
$$

Verified implementation dùng reverse general rule cho mọi $d\ge0$ và override toàn `encode_C3`. **Status:** printed paper `COUNTEREXAMPLE_FOUND`; official forward implementation `PROVEN_CORRECT` cho temporal subset; reproduction original/corrected `COUNTEREXAMPLE_FOUND`; verified `CORRECTED_AND_PROVEN`.

## Boundaries và limitations

Same-cycle ordinary dependency cần adjacent reverse iterations, delay $II$; distance-1 same-cycle dùng same reverse iteration; `II=1` cho delay 1. Multi-cycle source latency chưa được C3 tham số hóa; upper bound $II$ vẫn là modeling restriction.

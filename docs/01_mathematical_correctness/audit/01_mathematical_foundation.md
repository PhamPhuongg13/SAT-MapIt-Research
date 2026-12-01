# Stage A - Mathematical Foundation

## Source extraction

- Eq. (1): Section 3.4, PDF p. 7.
- ASAP, ALAP, MS, KMS và Eq. (2): Section 4.1, PDF pp. 8-9.
- Eq. (3): Section 4.2, PDF p. 9.

## Eq. (1) - Boolean/CNF example

$$
(a\lor b)\land b\land(c\land a). \tag{1}
$$

Flattening cho $(a\lor b)\land b\land c\land a$, là CNF. Assignment $a=b=c=true$ thỏa công thức; ba unit conjunct cũng buộc model này. **Status: `PROVEN_CORRECT`.**

## Eq. (2) - Mathematical lower bound

$$
mII=\max(ResII,RecII),
$$

$$
ResII=\left\lceil\frac{|N|}{|PE|}\right\rceil,
\qquad
RecII=\max_l\left\lceil\frac{latency(l)}{distance(l)}\right\rceil. \tag{2}
$$

Assumptions: homogeneous unit-capacity PEs; mỗi recurrence có tổng distance dương. Resource counting cho $|N|\le|PE|II$. Mỗi recurrence phải thỏa $latency(l)\le distance(l)II$. Hai bất đẳng thức chứng minh Eq. (2) là lower bound.

`src/cgra_verified.py` hiện thực helper tương ứng. Official `computeResII` đúng, nhưng `computeRecII/getPathDelay` không chia tổng distance và bỏ singleton SCC; do đó không tổng quát. Reproduction cũ không triển khai Eq. (2).

Test input 11 nodes, 4 PEs, recurrences `(2,1)` và `(5,2)` cho output 3. **Status paper: `PROVEN_CORRECT`; official general implementation: `COUNTEREXAMPLE_FOUND`.**

## Eq. (3) - Mapping literals

$$
L(n_3)=\{x_{3,0,1,1},x_{3,1,1,1},x_{3,2,1,1},x_{3,3,1,1}\}. \tag{3}
$$

$x_{n,p,c,it}$ có semantics node $n$ được map lên PE $p$, cycle $c$, KMS iteration $it$. Official và reproduction đều sinh Cartesian product KMS occurrence × PE. **Status: `PROVEN_CORRECT` như định nghĩa.**

## ASAP, ALAP và MS

Với zero-distance DAG:

$$s_v\ge s_u+latency(u).$$

Forward longest-path relaxation cho earliest start (ASAP); reverse relaxation từ deadline cho latest start (ALAP); $MS(u)=[ASAP(u),ALAP(u)]\cap\mathbb Z$. Reproduction đúng với positive integer latency; official dùng increment 1 và có `phi` handling riêng.

Boundary tests bao gồm latency 2, mobility rỗng và DAG validation. **Status: `PROVEN_CORRECT` trong DAG/deadline assumptions; global schedule completeness `NOT_VERIFIED`.**

## Folding và inverse folding

$$
c=(t-H)\bmod II,
\quad
it=\left\lfloor\frac{H-1-t}{II}\right\rfloor,
\quad
t=H-(it+1)II+c.
$$

Đặt $H-1-t=qII+r$, $0\le r<II$. Khi đó $it=q$, $c=II-1-r$, và inverse trả đúng $t$. Euclidean division bảo đảm uniqueness. Exhaustive test dùng $II=1..6$, $H=1..7$, gồm $H$ không chia hết cho $II$.

Official dùng forward convention $c=t\bmod II$, $it=\lfloor t/II\rfloor$. Hai convention tương đương nếu temporal relations được đổi nhất quán. **Status: `PROVEN_CORRECT`.**

## KMS completeness counterexample

Hai node độc lập, một PE, `MS(a)=MS(b)={0}`, `H=1`, `II=2`. Reproduction chỉ expose cycle 1 cho cả hai nên C2 cho UNSAT; mapping hợp lệ đặt hai node ở cycles 0 và 1. Official có padding branch khi `II > scheduleLen+1`; reproduction không có.

**Status:** folding transform `PROVEN_CORRECT`; reproduction scheduling-domain completeness `COUNTEREXAMPLE_FOUND`; official completeness chưa có proof tổng quát.

## Remaining limitations

MS/KMS completeness chưa được chứng minh với multi-cycle operations, fixed I/O timing hoặc architecture không time-homogeneous. Eq. (2) không bao phủ heterogeneous resource classes.

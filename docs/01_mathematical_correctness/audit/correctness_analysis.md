# SAT-MapIt — Correctness Issues

> Historical Stage 1 working analysis. Các issue dưới đây được giữ nguyên làm
> evidence trail; trạng thái cuối cùng và đính chính Eq. (18) nằm trong
> [Stage 1 research report](../RESEARCH_REPORT.md) và
> [verified formulation](../VERIFIED_FORMULATION.md).

## 1. Equation (6) — Temporal Ordering

### Công thức gốc

$$
\begin{cases}
c_d\leq c_s & \text{if } it_s\neq it_d\\
c_d>c_s & \text{if } it_s=it_d
\end{cases}
$$

### Vấn đề

Điều kiện $it_s\neq it_d$ chỉ đảm bảo hai KMS iteration khác nhau, không đảm bảo chiều thời gian.

Destination có thể thực thi trước source nhưng vẫn thỏa mãn Eq. (6).

### Minh họa

Giả sử $II=3$:

$$
\begin{array}{c|ccc|ccc}
\text{Real time}&0&1&2&3&4&5\\
\hline
c&0&1&2&0&1&2\\
it&1&1&1&0&0&0\\
\hline
PE_0&-&-&-&-&-&\boxed{S}\\
PE_1&\boxed{D}&-&-&-&-&-
\end{array}
$$

$$
c_d=0\leq c_s=2,\qquad it_s=0\neq it_d=1
$$

Thỏa mãn Eq. (6), nhưng:

$$
t_d-t_s=(it_s-it_d)II+c_d-c_s=-5
$$

Destination thực thi trước source 5 cycle.

### Proposed Correction

$$
it_s\neq it_d
\quad\Longrightarrow\quad
it_s=it_d+1
$$

$$
\boxed{
\begin{cases}
c_d\leq c_s & \text{if } it_s=it_d+1\\
c_d>c_s & \text{if } it_s=it_d
\end{cases}
}
$$

Đảm bảo source nằm đúng KMS iteration liền trước destination khi hai iteration khác nhau.

### Code

```python
# Ordinary dependency (d = 0)
return (
    (cd <= cs and its == itd + 1)
    or
    (cd > cs and its == itd)
)
```

---

## 2. Equation (17) — Cyclic Data Preservation

### Công thức gốc

$$
V=\left\{z_k\in L:f_c(v_i)<f_c(z_k)<f_c(w_j)\right\}
$$

Trong đó:

$$
f_c(x_{n,p,c,it})=c
$$

Các literal thuộc $V$ phải nằm trên cùng PE với source.

### Vấn đề

$f_c$ trả về cycle trong KMS. Tuy nhiên, cycle có tính tuần hoàn, còn Eq. (17) sử dụng phép so sánh tuyến tính.

Do đó, công thức bỏ sót các cycle có khả năng gây overwrite khi xảy ra wrap-around.

### Minh họa

Giả sử:

$$
II=5,\quad c_s=3,\quad c_d=1
$$

$$
\begin{array}{c|cccc}
\text{Real time}&3&4&5&6\\
\hline
\text{KMS cycle}&3&4&0&1\\
\hline
PE_0&\boxed{S}&Z_1&Z_2&-\\
PE_1&-&-&-&\boxed{D}
\end{array}
$$

$$
\boxed{3}
\rightarrow
\underbrace{4\rightarrow0}_{\text{Need protection}}
\rightarrow
\boxed{1}
$$

Cycle 4 và cycle 0 trên source PE cần được bảo vệ.

Tuy nhiên, Eq. (17) yêu cầu:

$$
3<c_k<1
$$

Do đó:

$$
V_{\text{original}}=\varnothing
$$

Thay vì:

$$
V_{\text{expected}}=\{Z_1,Z_2\}
$$

### Proposed Correction — Modulo Distance

Lấy source làm mốc 0, tính khoảng cách theo chiều thực thi tuần hoàn.

$$
D=(c_d-c_s+II)\bmod II
$$

Nếu $D=0$, đặt $D=II$ đối với candidate pair hợp lệ có thời gian chờ bằng II.

$$
D_k=(c_k-c_s+II)\bmod II
$$

Công thức hiệu chỉnh:

$$
\boxed{
V'=\left\{z_k\in L:p_k=p_s,\ 0<D_k<D\right\}
}
$$

### Minh họa cách sửa

$$
D=(1-3+5)\bmod5=3
$$

$$
\begin{array}{ccccc}
\boxed{3}&\boxed{4}&\boxed{0}&\boxed{1}&\boxed{2}\\
\downarrow&\downarrow&\downarrow&\downarrow&\downarrow\\
0&1&2&3&4\\
\text{Source}&\text{Protect}&\text{Protect}&\text{Dest}&-
\end{array}
$$

$$
0<D_k<3
\Rightarrow D_k\in\{1,2\}
$$

$$
\boxed{c_k\in\{4,0\}}
$$

Như vậy, các cycle có khả năng gây overwrite được xác định chính xác.

### Code

```python
def build_V(var1, var2, var_info, II):
    _, pes, cs, _ = var_info[var1]
    _, _, cd, _ = var_info[var2]

    D = (cd - cs) % II

    if D == 0:
        D = II

    V = []

    for zk in var_info:
        _, pek, ck, _ = var_info[zk]

        Dk = (ck - cs) % II

        if pek == pes and 0 < Dk < D:
            V.append(zk)

    return V
```

Độ phức tạp vẫn là $O(|L|)$.

Không cần sinh thêm SAT variables.

---

## 3. Summary

| Equation | Original | Proposed |
|---|---|---|
| Eq. (6) | $it_s\neq it_d$ | $it_s=it_d+1$ |
| Eq. (17) | $c_s<c_k<c_d$ | $0<D_k<D$ |

Cả hai đề xuất đều là minimal corrections, giữ nguyên cấu trúc SAT encoding.

**Scope:** Eq. (6) xét ordinary dependency; Eq. (17) xét candidate pair hợp lệ có thời gian chờ từ 1 đến II cycle.

**Research status:** Potential correctness issues. Cần kiểm chứng toàn bộ thuật toán và implementation gốc trước khi kết luận.

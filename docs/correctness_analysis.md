# SAT-MapIt — Correctness Issues

This document records two potential correctness issues under investigation. Both proposed corrections are research hypotheses; neither is confirmed as a defect in the official SAT-MapIt implementation. The full algorithm and original implementation must be checked before drawing a conclusion.

## 1. Equation (6) — Temporal Ordering

### Original formula

$$
\begin{cases}
c_d \leq c_s & \text{if } it_s \neq it_d \\
c_d > c_s & \text{if } it_s = it_d
\end{cases}
$$

### Potential issue

The condition $it_s \neq it_d$ establishes only that the KMS iterations differ; it does not establish their temporal direction. A destination can execute before its source and still satisfy Eq. (6).

### Illustration

Assume $II=3$:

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

This satisfies Eq. (6), but:

$$
t_d-t_s=(it_s-it_d)II+c_d-c_s=-5
$$

The destination executes five cycles before the source.

### Proposed correction

For an ordinary dependency ($d=0$), require the source to be in the immediately preceding KMS iteration when the cycles wrap:

$$
it_s\neq it_d \quad\Longrightarrow\quad it_s=it_d+1
$$

$$
\boxed{
\begin{cases}
c_d\leq c_s & \text{if } it_s=it_d+1\\
c_d>c_s & \text{if } it_s=it_d
\end{cases}
}
$$

Equivalent pseudocode:

```python
# Ordinary dependency (d = 0)
return (
    (cd <= cs and its == itd + 1)
    or
    (cd > cs and its == itd)
)
```

This is a proposed restriction for ordinary dependencies and must be checked against the paper's variable conventions and timing semantics.

## 2. Equation (17) — Cyclic Data Preservation

### Original formula

$$
V=\{z_k\in L:f_c(v_i)<f_c(z_k)<f_c(w_j)\}
$$

where:

$$
f_c(x_{n,p,c,it})=c
$$

The literals in $V$ are required to be on the same PE as the source.

### Potential issue

$f_c$ returns a cycle within the KMS. Cycles are periodic, while Eq. (17) uses a linear comparison. The formula may therefore omit cycles that can cause an overwrite across wrap-around.

### Illustration

Assume:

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
\boxed{3}\rightarrow\underbrace{4\rightarrow0}_{\text{Need protection}}\rightarrow\boxed{1}
$$

Cycles 4 and 0 on the source PE need protection. However, the original condition requires:

$$
3<c_k<1
$$

Thus $V_{\text{original}}=\varnothing$, while the expected set is $V_{\text{expected}}=\{Z_1,Z_2\}$.

### Proposed correction — modulo distance

Take the source cycle as distance zero and measure forward in execution order around the KMS:

$$
D=(c_d-c_s+II)\bmod II
$$

For a valid candidate pair whose wait is exactly $II$ cycles, set $D=II$ when the modulo result is zero. Define:

$$
D_k=(c_k-c_s+II)\bmod II
$$

Then use:

$$
\boxed{V'=\{z_k\in L:p_k=p_s,\ 0<D_k<D\}}
$$

For the example:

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

Since $0<D_k<3$ implies $D_k\in\{1,2\}$, the protected cycles are $c_k\in\{4,0\}$.

One implementation sketch is:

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

This scan remains $O(|L|)$ and introduces no additional SAT variables. The proposal assumes the candidate pair is valid and has a wait from 1 through $II$ cycles; those assumptions and cycle-boundary behavior require further analysis.

## 3. Summary

| Equation | Original condition | Proposed condition |
|---|---|---|
| Eq. (6) | $it_s\neq it_d$ across different iterations | $it_s=it_d+1$ |
| Eq. (17) | $c_s<c_k<c_d$ | $0<D_k<D$ |

Both are minimal proposed changes that preserve the general SAT-encoding structure. They remain potential correctness issues, not confirmed defects.

**Scope:** Eq. (6) concerns ordinary dependencies; Eq. (17) concerns a valid candidate pair whose wait is between 1 and $II$ cycles.

**Research status:** The full algorithm and original implementation must be verified before reaching a conclusion.

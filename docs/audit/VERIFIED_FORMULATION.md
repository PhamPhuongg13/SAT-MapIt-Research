# Verified Formulation - Mathematical Correctness Audit Round 2

## 1. Scope và assumptions

Formulation này mô tả fixed-domain SAT mapping cho:

- unit-latency operations;
- non-negative DFG iteration distances;
- dependency delay giới hạn trong một initiation interval;
- direct directed PE connectivity hoặc same-PE internal storage;
- register-oblivious same-PE alternative.

Finite register allocation, multi-hop routing, search strategy và global scheduling completeness nằm ngoài scope.

## 2. Mobility domain và KMS

Cho zero-distance DAG, ASAP/ALAP xác định integer mobility interval:

$$MS(n)=[ASAP(n),ALAP(n)]\cap\mathbb Z.$$

Đặt $H=1+\max_n ALAP(n)$. Nếu $II\le H$, giữ nguyên MS. Nếu $II>H$, đặt slack $S=II-H$ và:

$$MS_{II}(n)=\{t+s:t\in MS(n),\ 0\le s\le S\}.$$

Vì MS interval liên tục, nếu $MS(n)=[a,b]$ thì:

$$MS_{II}(n)=[a,b+S]\cap\mathbb Z,$$

chính là mobility interval khi common deadline được tăng từ $H$ lên $II$. Fold mỗi $t\in MS_{II}(n)$ bằng reproduction convention:

$$c=(t-H)\bmod II,$$

$$it=\left\lfloor\frac{H-1-t}{II}\right\rfloor,$$

$$t=H-(it+1)II+c.$$

Correction này chứng minh completeness của **KMS construction đối với extended mobility interval trên**. Nó không chứng minh global scheduling completeness cho arbitrary architecture, routing, latency hoặc domain restriction khác.

## 3. Mapping literals, C1 và C2

Literal $x_{n,p,c,it}$ chọn node $n$ tại PE $p$, modulo cycle $c$, folded iteration $it$.

$$C1(n):\sum_{x\in L(n)}x=1.$$

$$C2(p,c):\sum_{\substack{x\in L\\p(x)=p\\c(x)=c}}x\le1.$$

Iteration không thuộc resource key. C2 áp dụng cho distinct nodes; một self-loop dùng cùng một selected literal và không tự tạo resource conflict.

## 4. True dependency delay và temporal candidates

Với edge $e=(s,d,\delta)$:

$$
\Delta_e(x_s,x_d)
=(it_s-it_d+\delta)II+c_d-c_s.
$$

Temporal candidate set:

$$
P_e=\{(x_s,x_d)\in L(s)\times L(d):1\le\Delta_e(x_s,x_d)\le II\}.
$$

Equivalent branch form:

$$
\begin{cases}
it_s=it_d-\delta,&c_d>c_s,\\
it_s=it_d+1-\delta,&c_d\le c_s.
\end{cases}
$$

Modulo residue được giữ riêng:

$$D_{mod}=(c_d-c_s)\bmod II.$$

$D_{mod}=0$ có thể biểu diễn true delay $II$; không được đồng nhất residue với true wait.

## 5. Connectivity, A và B

Định nghĩa source-directed classification:

$$
N(p_s,p_d)=
\begin{cases}
1,&p_s=p_d,\\
2,&p_s\ne p_d\land p_d\in connections[p_s],\\
0,&\text{otherwise}.
\end{cases}
$$

Same-PE không phụ thuộc caller có khai báo topology self-loop hay không.

$$A_e=\{(x_s,x_d)\in P_e:N(p_s,p_d)>0\},$$

$$B_e=\{(x_s,x_d)\in P_e:N(p_s,p_d)=1\}.$$

Như vậy temporal candidates, A và B không còn dựa vào implicit prose context.

## 6. Gamma, Zeta và II = 1

Classification dùng true delay:

$$
class(\Delta)=
\begin{cases}
\gamma,&\Delta=1,\\
\zeta,&\Delta>1.
\end{cases}
$$

Tại $II=1$, valid dependency có $\Delta=1$ dù $D_{mod}=0$, nên được phân loại gamma. Đây là correction notation/semantics cho Eq. (9)-(10); modulo residue vẫn dùng cho phase identity, không dùng làm wait time.

## 7. Data preservation

Với source pair có true delay $\Delta$, protected cycles được định nghĩa bằng real-time simulation:

$$
Q(x_s,\Delta)=\{(c_s+k)\bmod II:1\le k<\Delta\}.
$$

Protected literals:

$$
V_e(x_s,x_d)=\{z:p(z)=p_s,\ c(z)\in Q(x_s,\Delta_e)\}.
$$

Gamma term cho $\Delta=1$:

$$G_e(x_s,x_d)=x_s\land x_d.$$

Zeta1 same-PE term cho $\Delta>1$:

$$Z^1_e(x_s,x_d)=x_s\land x_d,\qquad (x_s,x_d)\in B_e.$$

Zeta2 output-preservation term:

$$
Z^2_e(x_s,x_d)=x_s\land x_d\land\bigwedge_{z\in V_e}\neg z.
$$

Same-PE zeta1 là register-oblivious. Distinct nodes ở cùng PE/cycle vẫn bị C2 loại; không dùng trường hợp đó làm evidence cho Eq. (14). Self-loop recurrence tại $II=1$ dùng cùng literal, gamma, và hợp lệ trong fixed-domain model.

## 8. C3 và full formula

$$
C3(e)=\bigvee_{(x_s,x_d)\in A_e}
\begin{cases}
G_e(x_s,x_d),&\Delta_e=1,\\
Z^1_e(x_s,x_d)\lor Z^2_e(x_s,x_d),&\Delta_e>1.
\end{cases}
$$

$$F=C1\land C2\land\bigwedge_{e\in E}C3(e).$$

Tseitin conjunction auxiliaries preserve equivalence under projection. Extended differential verification checks both soundness and completeness of $F(M)\iff P(M)$ trong fixed-domain assumptions.

## 9. Eq. (2) recurrence bound

Recurrence bound được tính trên **whole directed recurrence cycle** $l$:

$$
RecII=\max_l\left\lceil
\frac{\sum_{n\in l}latency(n)}{\sum_{e\in l}distance(e)}
\right\rceil.
$$

Denominator phải dương; zero-distance recurrence không có finite II trong model. Simple-cycle enumeration gồm cả self-loop. Không được thay whole-cycle ratio bằng maximum của individual edge ratios.

## 10. Equation status matrix

| Equation | Verified interpretation | Round 2 status |
|---|---|---|
| (2) | Resource bound + whole recurrence-cycle bound | CORRECTED_AND_PROVEN |
| (4) | Exactly-one over full literal domain | CORRECTED_AND_PROVEN |
| (5) | At-most-one per `(PE,cycle)` | CORRECTED_AND_PROVEN |
| (6) | True-delay temporal candidate, convention-specific indexing | CORRECTED_AND_PROVEN |
| (8) | One admissible-pair OR per DFG edge; conjunction across edges | CORRECTED_AND_PROVEN |
| (9) | Gamma/Zeta classified by true delay | CORRECTED_AND_PROVEN |
| (10) | Modulo residue distinct from true delay | CORRECTED_AND_PROVEN |
| (12) | A explicitly restricted to temporal candidates and connectivity | CORRECTED_AND_PROVEN |
| (14) | Same-PE internal storage, subject to C2 and later RA | PROVEN_CORRECT |
| (17) | Protected real-time steps, cyclic by construction | CORRECTED_AND_PROVEN |
| (18) | General distance relation under reverse convention; printed paper equation rejects running edge 7→3 | CORRECTED_AND_PROVEN |

## 11. Source references

- Verified implementation: `src/cgra_verified.py`.
- Independent oracle: `tests/reference_oracle.py`.
- Extended differential: `tests/test_extended_differential.py`.
- Official integration: `tests/test_official_backedge_integration.py`.

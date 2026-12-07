# RA-05 — Interference Graph Correctness

## 1. Formal Definition

For each Processing Element $p \in P$, define the undirected interference graph $G_p = (V_p, E_p)$ where:
- **Vertices $V_p$:** The set of producer nodes $u \in N$ scheduled on PE $p$ that have at least one same-PE IR-requiring consumer edge $(u, v, \delta)$ (`need_register == True`). Each vertex $u \in V_p$ represents the single static internal-register allocation unit for $u$'s periodic live range $L(u) = [c_u, c_u + \max_i \Delta_i)$.
- **Edges $E_p$:**
  - Under `read_before_write`: $\{u, v\} \in E_p$ for $u \ne v \in V_p$ iff `is_overlap(L(u), L(v), II, "read_before_write")` is `True` (no self-loops since $\Delta_e \le II$).
  - Under `write_before_read`: includes self-loop $(u, u) \in E_p$ whenever $\text{len}(L(u)) \ge II$ (because $u(k+1)$ writes `IR[r_u]` before reading $u(k)$).

---

## 2. Equivalence Theorem (Bounded Scope)

**Theorem 5 (Interference-Graph Coloring Equivalence under `Model M_abstract`):**
Given a valid Stage-2 mapping $(N, E, \mathcal{A}, II, M)$ with $\Delta_e \in [1, II]$ and hardware model `M_abstract` (`read_before_write`, `always_write_or`, `nop_preserves_or`), a valid steady-state register allocation using $\le R$ IRs per PE exists **if and only if** for every PE $p \in P$, $G_p$ admits a proper $R$-coloring $\phi_p: V_p \to \{0, \dots, R - 1\}$.

*Proof:*
- ($\Rightarrow$) Suppose a valid steady-state register allocation exists. Every $u \in V_p$ must be assigned some $r_u \in \{0, \dots, R-1\}$ because at least one consumer $v$ of $u$ on PE $p$ cannot read `ROUT` (Theorem 2). If $\{u, v\} \in E_p$, then by Theorem 4 there exist dynamic iterations $k_u, k_v$ and an intermediate cycle $T$ where both $(u, k_u)$ and $(v, k_v)$ hold their IRs simultaneously; if $r_u = r_v$, the later writer overwrites the earlier value before its consumer reads it, violating data preservation. Hence $\phi_p(u) = r_u$ is a proper $R$-coloring of $G_p$.
- ($\Leftarrow$) Suppose every $G_p$ has a proper $R$-coloring $\phi_p$. Assign `outregs[u] = phi_p[u]` for $u \in V_p$ and `-1` otherwise; assign `"IR"` with register $\phi_p[u]$ to every same-PE IR edge out of $u$, and `"OR"` to all other edges. Cross-PE edges and same-PE non-IR edges read `ROUT`, which is preserved by C3 (`Z^2`) and Theorem 2 (`need_register == False`) and always written by `always_write_or`. For any IR edge $(u, v, \delta)$ on PE $p$, any distinct $w \in V_p$ assigned $\phi_p(w) = \phi_p(u)$ satisfies $\{u, w\} \notin E_p$, so by Theorem 4 no dynamic execution of $w$ falls in $(T_u, T_v)$. And since $\Delta_e \le II$ and `read_before_write` holds, $(u, k+1)$ only writes at the end of $T_u + II \ge T_v$ after $v(k+\delta)$ reads at the start of $T_v$. Thus every steady-state consumer reads the exact expected token. $\square$

### Scope Boundary (`Model M_isa`)
Under `Model M_isa` (`single_destination`), graph coloring of $G_p$ alone is **insufficient** to capture hardware constraints because:
1. A producer $u \in V_p$ cannot also feed a cross-PE OR edge (`RA-CE-006`).
2. Under non-clobbering IR writes, an intervening op $w$ might avoid clobbering `ROUT` by writing a dummy IR (an optimization outside SAT-MapIt's C3 `need_register` contract, observed in 534/7,770 cases in Domain 2).

---

## 3. Official Implementation Defects Confirmed

1. **Per-edge vertices instead of per-producer (`RA-CE-002`):** Creates multiple intervals for the same producer with spurious self-interference edges (`test_interference_graph.py`).
2. **Asymmetric / false edges (`RA-CE-004`):** `generateOverlaps` adds false edges depending on edge list order.
3. **PE independence verified in `register_allocator_verified.py`:** Separate PEs build disjoint graphs with zero cross-PE interference.

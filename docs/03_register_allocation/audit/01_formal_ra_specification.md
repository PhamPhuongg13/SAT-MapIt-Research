# RA-01 — Formal Mathematical Specification of Register Allocation

## 1. Input Model

Given:
- **DFG** $G = (N, E)$: finite operation set $N$ and directed dependency multiset/list $E \subseteq N \times N \times \mathbb{Z}_{\ge 0}$, where each edge $e = (u, v, \delta)$ specifies producer $u$, consumer $v$, and non-negative iteration distance $\delta$.
- **Architecture** $\mathcal{A} = (P, \text{conn}, R)$:
  - $P$: finite set of Processing Elements (`int` IDs).
  - $\text{conn}: P \to 2^P$: directed neighbor connectivity (`pe_d in conn[pe_s]`); same-PE communication ($p_s = p_d$) is always allowed independently of $\text{conn}$.
  - $R \in \mathbb{Z}_{\ge 0}$: internal register file capacity per PE (`R0..R_{R-1}`), plus 1 Output Register (`ROUT`) per PE.
- **Schedule / Mapping** $(II, M)$:
  - $II \in \mathbb{Z}_{>0}$: Initiation Interval.
  - Folded mapping $M_{\text{fold}}: N \to P \times \{0, \dots, II-1\} \times \mathbb{Z}$, $M_{\text{fold}}(u) = (p_u, c_u, it_u)$, or absolute-time mapping $M_{\text{abs}}(u) = (p_u, t_u)$ with $c_u = t_u \bmod II$.

---

## 2. Absolute Execution Time & Iteration Conventions

For a dynamic loop iteration $k \in \mathbb{Z}_{\ge 0}$, node $u$ executes at absolute cycle:
$$T(u, k) = t_u + k \cdot II.$$

An edge $e = (u, v, \delta)$ means dynamic firing $v(k + \delta)$ consumes the output produced by dynamic firing $u(k)$, so the real-time **dependency delay** is:
$$\Delta_e = T(v, k + \delta) - T(u, k) = t_v + \delta \cdot II - t_u.$$

### Equivalence of Folded Conventions
1. **Reverse folding** (Paper Table 2 / Eq. (3), `cgra_verified.py`, `register_allocator.py`):
   $$t_u = H - (it_u + 1)II + c_u \implies \Delta_e = (it_u - it_v + \delta)II + c_v - c_u.$$
   Horizon $H$ cancels out identically.
2. **Forward folding** (Official `mapper/mapper.py:686`, printed Eq. (18) text):
   $$t_u = it_u \cdot II + c_u \implies \Delta_e = (it_v - it_u + \delta)II + c_v - c_u.$$

**Theorem 1 (Convention-Specific Equivalence):** Under the Stage 1/2 timing contract $1 \le \Delta_e \le II$, regardless of whether $t_u$ is folded via reverse or forward convention, $\Delta_e$ satisfies:
$$\Delta_e \equiv c_v - c_u \pmod{II}, \qquad \Delta_e = \begin{cases} c_v - c_u, & c_v > c_u, \\ c_v - c_u + II, & c_v \le c_u. \end{cases}$$
*Proof:* $\Delta_e \in \{1, \dots, II\}$ and $\Delta_e - (c_v - c_u)$ is an integer multiple of $II$. Since $-(II - 1) \le c_v - c_u \le II - 1$, the unique value in $[1, II]$ congruent to $c_v - c_u \pmod{II}$ is $c_v - c_u$ when $c_v > c_u$ and $c_v - c_u + II$ when $c_v \le c_u$. $\square$

*Caution:* Reconstructing $\Delta_e$ solely from $(c_u, c_v, II)$ is **sound only after verifying** $1 \le \Delta_e \le II$ using the active iteration convention. Applying the reverse formula to forward-labeled inputs (or omitting the delay check on cross-PE/non-IR edges, as in `src/register_allocator.py` / `RA-CE-008`) silently miscomputes $\Delta_e$.

---

## 3. Valid Input Contract (Preconditions)

An RA instance $(N, E, \mathcal{A}, II, M)$ is valid iff all of the following hold:
1. $II \in \mathbb{Z}_{>0}$, $R \in \mathbb{Z}_{\ge 0}$ (strict integers, non-boolean).
2. **Completeness (C1):** $\text{dom}(M) = N$; every $u \in N$ has $p_u \in P$ and $0 \le c_u < II$.
3. **Resource Capacity (C2):** $\forall u \ne v \in N,\ (p_u, c_u) \ne (p_v, c_v)$.
4. **Edge Validity:** For every $(u, v, \delta) \in E$, $u, v \in N$, $\delta \in \mathbb{Z}_{\ge 0}$, and $1 \le \Delta_e \le II$.
5. **Topology Connectivity (C3):** $p_u = p_v \lor p_v \in \text{conn}(p_u)$.
6. **Cross-PE OR Preservation (C3 $\zeta_2$):** If $p_u \ne p_v$, no $z \in N$ has $p_z = p_u$ and $c_z \in Q(c_u, \Delta_e) = \{(c_u + m) \bmod II : 1 \le m < \Delta_e\}$. (And if $\text{nop\_preserves\_or} = \text{False}$, $\Delta_e = 1$.)

Violations of (1)–(6) are **invalid inputs** (`ValueError`), strictly distinct from **insufficient registers** (`success=False`, `status="INFEASIBLE"`).

---

## 4. Output Contract & Four-Level Validity Hierarchy

We explicitly separate four distinct notions of validity:
1. **Valid SAT Mapping:** Satisfies (1)–(6) above (register-oblivious; verified in Stage 2).
2. **Valid Register Allocation (`allocation`, `outregs`, `assignments`):**
   - For every producer $u \in N$, $\text{outregs}[u] \in \{-1, 0, \dots, R-1\}$.
   - Every edge $e = (u, v, \delta)$ is assigned channel `"OR"` (on $p_u$) or `"IR"` (on $p_u$, register $r = \text{outregs}[u] \in [0, R-1]$).
   - Under `Model M_abstract` (`RBW + always_write_or + nop_preserves_or`), steady-state dynamic execution delivers token $(u, k)$ to every firing $v(k + \delta)$.
   - Under `Model M_isa` (`RBW + single_destination + nop_preserves_or`), every producer writes at most one destination (`ROUT` if $\text{outregs}[u] = -1$, or `IR[r]` if $\text{outregs}[u] \ge 0$), and every consumer reads from that valid destination.
3. **Valid Instruction Assignment:** Maps edges to ISA operand slots (`opA`, `opB`, `muxflag` $\in \{\text{RCL}, \text{RCR}, \text{RCT}, \text{RCB}, \text{ROUT}, R_0..R_{R-1}, \text{CONST}, \text{ZERO}\}$), respecting `LOp == ROp`, constants, and predicate restrictions (`instruction.py:93-106` forbids IR in `muxflag`).
4. **Executable Assembly:** Full `Init + Prolog + Kernel + Epilog + Fini + EXIT` program preserving live-in/live-out values and branch targets across phase transitions (out of steady-state RA scope; flagged as unsupported/unverified end-to-end in Official `mapper.py`, see `RA-00` Q13).

# RA-03 — Live Range Construction Correctness

## 1. Exact Timing and Boundary Semantics

For a producer $u$ mapped to $(p_u, t_u)$ and a same-PE IR consumer $v$ mapped to $(p_u, t_v)$ along edge $e = (u, v, \delta)$ with $1 \le \Delta_e = t_v + \delta II - t_u \le II$:
- **Producer execution & writeback:** $u(k)$ executes during cycle $T_u = t_u + k \cdot II$ and commits its output to its assigned register (`IR[r_u]`) at the end of cycle $T_u$.
- **Consumer operand read:** $v(k + \delta)$ executes during cycle $T_v = T_u + \Delta_e$ and reads `IR[r_u]` at the start of cycle $T_v$ (under `read_before_write`).
- **Storage occupancy interval:** The value $(u, k)$ occupies `IR[r_u]` across the $\Delta_e$ cycle-boundary transitions $[T_u, T_v) = \{T_u, T_u + 1, \dots, T_v - 1\}$ (half-open on the right under `read_before_write`, closed $[T_u, T_v]$ under `write_before_read`).

---

## 2. Multiple Consumers & Live-Range Merging Proof

**Theorem 3 (Soundness & Completeness of Per-Producer Merging under $\Delta_e \in [1, II]$):**
Let $E_u^{\text{IR}} = \{e_1, \dots, e_m\}$ be all same-PE IR-requiring edges out of producer $u$ on PE $p_u$, with delays $\Delta_1, \dots, \Delta_m \in [1, II]$. Because $u(k)$ produces a **single dynamic value** per iteration $k$ and writes it once per execution of $u(k)$:
1. All consumers $v_i(k + \delta_i)$ ($i = 1, \dots, m$) read the **exact same dynamic token** $(u, k)$ (since $T(v_i, k + \delta_i) - T(u, k) = \Delta_i$ means $v_i$ at iteration $k' = k + \delta_i$ reads $u$ from iteration $k' - \delta_i = k$).
2. Under static register assignment (one `outreg` per instruction $u$), all $e_i \in E_u^{\text{IR}}$ MUST read from the same physical register `IR[r_u]`.
3. The union of storage intervals for token $(u, k)$ is:
   $$\bigcup_{i=1}^m [T_u, T_u + \Delta_i) = [T_u, T_u + \max_{1 \le i \le m} \Delta_i).$$
   Modulo $II$, its canonical periodic representative is $[c_u,\ c_u + \max_i \Delta_i)$.

*Caveat on $\Delta_e > II$:* If the model were extended to $\Delta_e > II$, consecutive dynamic instances $(u, k)$ and $(u, k+1)$ would overlap in time ($T_u + \Delta_e > T_u + II$), making static single-register assignment impossible without register renaming / rotating register files. Within the Stage 1/2/3 contract $1 \le \Delta_e \le II$, under `read_before_write`, instance $(u, k)$ is always released by or at $T_u + II$, before $(u, k+1)$ commits at end of $T_u + II$ — so static register assignment is sufficient!

### Mixed Same-PE OR + IR Consumers
Suppose $u$ has a same-PE OR consumer $v_1$ (`need_register == False`, delay $\Delta_1$) AND a same-PE IR consumer $v_2$ (`need_register == True`, delay $\Delta_2$). Because $v_1$ has no intervening PE-$p_u$ op in $Q(c_u, \Delta_1)$ while $v_2$ has at least one in $Q(c_u, \Delta_2)$, necessarily $\Delta_1 < \Delta_2$:
- Under `always_write_or`, $v_1$ can read `ROUT` and $v_2$ reads `IR[r_u]`.
- Under `single_destination`, $u$ writes only `IR[r_u]`, and $v_1$ can validly read `IR[r_u]` since $[T_u, T_u + \Delta_1) \subset [T_u, T_u + \Delta_2)$.

---

## 3. Official Implementation Defect (`RA-CE-002`)

In Official `RegisterAllocator.py:454-468` (and `src/register_allocator_original.py:550-564`), `addNodes` creates **one interval per edge**, and `g.removeOverlappingIntervals()` is commented out at line `381` (and itself contains an `.id` vs `.nodeid` `AttributeError` at `interference.py:67`). As proven in `RA-CE-002` (`mapping = {0:(0,0,0), 1:(0,1,0), 2:(0,2,0), 3:(0,3,0)}`, `edges = [(0,3,0), (0,2,0), (2,0,1)]`):
- At `R=2`, Official creates an interference triangle `{0->3, 0->2, 2->0}` and exits (`FALSE NEGATIVE`).
- At `R=3`, Official colors `0->3` with `1`, `0->2` with `0`, `2->0` with `0`, and `setOutputRegisters()` (`interference.py:86`) overwrites `0.outreg = 0` (`== 2.outreg`), causing **silent data corruption** when node `2` overwrites `R0` before node `3` reads `0`'s value.

---

## 4. Independent Oracle & Verified Implementation

- `src/register_allocator_verified.py:build_live_ranges` builds per-`(pe, producer)` merged intervals `[c_s, c_s + max_delta)` and agrees 100% with the Z3 physical-constraint oracle across all 5,257 + 2,590 exhaustive mappings and 5,000 randomized mappings.

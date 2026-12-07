# RA-02 — OR Preservation and `need_register()` Correctness

## 1. Mathematical Proof of Intermediate Cycle Set $Q$

Let $e = (u, v, \delta)$ be a valid dependency with $p_u = p_v = p$, true delay $1 \le \Delta \le II$, and source modulo cycle $c_s \in \{0, \dots, II - 1\}$.

At dynamic iteration $k$, $u(k)$ executes on PE $p$ at absolute cycle $T_0 = t_u + k \cdot II$ ($T_0 \bmod II = c_s$) and $v(k + \delta)$ executes on PE $p$ at absolute cycle $T_1 = T_0 + \Delta$.

**Theorem 2 (Exact OR Preservation Criterion under `Model M_abstract`):**
Assume `read_before_write`, `always_write_or`, and `nop_preserves_or`. Define:
$$Q(c_s, \Delta) = \{(c_s + m) \bmod II : 1 \le m < \Delta\}.$$
Then the Output Register (`ROUT`) of PE $p$ preserves token $(u, k)$ from $T_0$ to $T_1$ **if and only if**:
$$\forall c \in Q(c_s, \Delta),\quad p \notin \text{kernel}[c].$$

*Proof:*
1. ($\Delta = 1$): $Q(c_s, 1) = \varnothing$. $T_1 = T_0 + 1$. By `always_write_or`, $u(k)$ writes `ROUT` at the end of cycle $T_0$. At cycle $T_0 + 1$, by `read_before_write`, $v(k+\delta)$ reads `ROUT` *before* writing its own result at the end of $T_0 + 1$. No intervening cycle exists, so `ROUT` holds $(u, k)$ unconditionally (`need_register = False`).
2. ($\Delta > 1$): The strict intermediate absolute cycles are $T_0 + m$ for $1 \le m \le \Delta - 1$. Because $1 \le m < \Delta \le II$, all $\Delta - 1$ residues $(c_s + m) \bmod II$ are pairwise distinct and distinct from $c_s \equiv T_0 \pmod{II}$ and $c_d \equiv T_1 \pmod{II}$ (even when $\Delta = II$ so $c_d = c_s$).
   - If some $c \in Q(c_s, \Delta)$ has $w \in \text{kernel}[c][p]$, then at absolute cycle $T_0 + m$ (for the $m$ with $(c_s + m) \bmod II = c$), operation $w$ executes on PE $p$ and overwrites `ROUT` under `always_write_or`, corrupting $(u, k)$ before $T_1$ (`need_register = True`).
   - Conversely, if $\forall c \in Q(c_s, \Delta),\ p \notin \text{kernel}[c]$, then during every strict intermediate cycle $T_0 + 1, \dots, T_1 - 1$, PE $p$ executes `NOP`, which by `nop_preserves_or` leaves `ROUT` untouched until $v(k+\delta)$ reads it at the start of $T_1$ (`need_register = False`). $\square$

### Architecture Sensitivity
- Under **`write_before_read`**: Even when $\Delta = 1$ and $Q = \varnothing$, $v(k+\delta)$ writes `ROUT` *before* reading operands at $T_1$, so OR can **never** survive on the same PE (`need_register = True` always).
- Under **`nop_preserves_or = False`**: Idle intermediate cycles clobber `ROUT`, so any $\Delta > 1$ requires an IR (`need_register = True`).
- Under **`Model M_isa` (`single_destination`)**: If an intermediate op $w$ writes an IR `R_k` instead of `ROUT`, hardware might leave `ROUT` intact (`RA-09` Z3 oracle captures this), but SAT-MapIt's C3 and `need_register` conservatively treat every scheduled op as clobbering `ROUT`.

---

## 2. Differential & Exhaustive Verification Results

Using the independent unrolled timeline oracle (`tests/register_allocation/oracles.py:or_preserved_unrolled`), we exhaustively checked **all $II \in \{1, \dots, 6\}$**, all pairs $(c_s, c_d) \in [0, II-1]^2$, and all $2^{II}$ PE occupancy masks where $c_s$ and $c_d$ are occupied:
- **Verified (`src/register_allocator_verified.py:need_register`):** **0 mismatches** across all cases (including $\Delta = 1$, $\Delta = II$, wrap-around $c_s > c_d$, $II=1$, $II=2$, and self-loops $c_s = c_d$).
- **Learning (`src/register_allocator.py:need_register`):** **0 mismatches** on valid modulo inputs (note: does not take explicit `delta` or validate $0 \le c_s, c_d < II$).
- **Official (`interference.py:108-132`) & Original (`src/register_allocator_original.py:75-97`):**
  - Matches oracle whenever $c_s \ne c_d$.
  - **CONFIRMED BUG (`RA-CE-003`):** Whenever $c_s = c_d$ (valid self-loop at $II=1$ or $II \ge 2$, or full-period $\Delta = II$), calls `exit(0)` (`"Need Register: Error 1"`).

### Invalid Input Behavior
- `II <= 0`, out-of-range `cycle_s`, or `delta not in [1, II]`:
  - `register_allocator_verified.py`: raises `ValueError`.
  - `register_allocator.py`: no validation (silently wraps or raises `KeyError`).
  - `register_allocator_original.py`: raises `KeyError` or exits.

# RA-04 — Periodic Overlap Detection Correctness

## 1. Formal Definition

Let periodic intervals $A = [s_a, e_a)$ and $B = [s_b, e_b)$ repeat every $II > 0$ cycles, with $s_a, s_b \in \mathbb{Z}$, $1 \le e_a - s_a \le II$, and $1 \le e_b - s_b \le II$.

Under `read_before_write`, dynamic instance $k_a \in \mathbb{Z}$ of $A$ occupies cycle-boundary slots $\{s_a + k_a II, \dots, e_a - 1 + k_a II\}$, and instance $k_b \in \mathbb{Z}$ of $B$ occupies $\{s_b + k_b II, \dots, e_b - 1 + k_b II\}$. They conflict iff there exist $k_a, k_b \in \mathbb{Z}$ such that:
$$[s_a + k_a II,\ e_a + k_a II) \cap [s_b + k_b II,\ e_b + k_b II) \ne \varnothing.$$
By setting $k = k_b - k_a$, this holds iff $\exists k \in \mathbb{Z}$ such that:
$$s_a < e_b + k \cdot II \quad\land\quad s_b + k \cdot II < e_a.$$
(Under `write_before_read`, strict `<` becomes `<=`.)

---

## 2. Sufficiency & Necessity of the 3-Shift Theorem ($k \in \{-1, 0, 1\}$)

**Theorem 4 (Normalized 3-Shift Completeness):**
If $s_a, s_b \in [0, II - 1]$ (obtained by normalizing $s' = s \bmod II$, $e' = s' + (e - s)$) and $1 \le e_a - s_a \le II$, $1 \le e_b - s_b \le II$, then overlap holds over all $k \in \mathbb{Z}$ **if and only if** it holds for some $k \in \{-1, 0, 1\}$.

*Proof:*
- Suppose $k \ge 2$. Since $s_b \ge 0$ and $e_a \le s_a + II \le 2II - 1$, we have $s_b + k \cdot II \ge 2II > e_a$ (and even under `<=`, $s_b + 2II \ge 2II > 2II - 1 \ge e_a$). No overlap is possible.
- Suppose $k \le -2$. Since $e_b \le s_b + II \le 2II - 1$ and $s_a \ge 0$, we have $e_b + k \cdot II \le 2II - 1 - 2II = -1 < 0 \le s_a$. No overlap is possible.
Therefore, only $k \in \{-1, 0, 1\}$ can ever produce an intersection. $\square$

### Catch in `src/register_allocator.py` (`RA-CE-008`)
`src/register_allocator.py:75-88` checks `shift in (-II, 0, II)` **without** normalizing $s_a \bmod II$ or $s_b \bmod II$. While its internal `build_live_ranges` happens to supply $s \in [0, II-1]$, any direct call with periodic-shifted inputs such as `is_overlap((0, 1), (3, 5), II=2)` violates periodic translation invariance (`False` instead of `True`). `src/register_allocator_verified.py:is_overlap` normalizes $s \bmod II$ first, making it invariant under arbitrary $k \cdot II$ translations.

---

## 3. Official Implementation Defect (`RA-CE-004`)

In Official `RegisterAllocator.py:390-445` (`register_allocator_original.py:486-540`), the first wrap-around branch (`i.start > i.end` and `j.start <= j.end`, line `406`) uses non-strict inequalities:
```python
elif intervals[j].start <= intervals[i].end or intervals[j].start >= intervals[i].start or intervals[j].end >= intervals[i].start:
```
whereas the symmetric branch (`i` non-wrap, `j` wrap, lines `419-425`) uses strict `<`.

**Exhaustive check (`II = 2..8`, all pairs with `s != d`):**
- `src/register_allocator_original.py`: **0 false negatives**, **336 false-positive overlaps**, and **672 asymmetric (order-dependent) pairs**.
- Minimal reachable counterexample (`RA-CE-004`): `II=4, R=1`, `edges=[(2,0,1), (0,2,0)]` (`[2,4)` and `[0,2)`). Edge order `(2,0,1)` before `(0,2,0)` falsely adds an overlap edge and exits (`EXIT_0`), while reversed order succeeds.

---

## 4. Exhaustive & Algebraic Verification

- **Exhaustive (`II = 1..7`, 4,676 interval pairs $\times$ 2 RW modes):** `vra.is_overlap` has **0 mismatches** with the independent discrete unfolded oracle `periodic_intervals_overlap_unfolded`.
- **Randomized fuzzing (`10,000` cases, `seed=20260301`, `II=1..12`, arbitrary $k \cdot II$ shifts):** **0 mismatches**.
- **Algebraic properties:** Symmetry, periodic translation invariance, global time-shift invariance, containment, and disjointness all verified (`test_periodic_overlap.py`).

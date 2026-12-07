# RA-06 — Graph Coloring Correctness

## 1. Official Algorithm Audit (`RegisterAllocator.py:42-112`)

Direct code inspection and execution of `/tmp/sat-mapit-official/mapper/RegisterAllocator.py:42-112` (and `src/register_allocator_original.py:138-207`) confirms **five distinct defects**:

1. **Un-reset `tmp_max` drops vertices silently (`RA-CE-001`, CRITICAL):**
   - `tmp_max = -1` is initialized outside `while (len(intervals_g) > 0 and max_i < 1000):` (`RegisterAllocator.py:50, 59-64`).
   - Whenever an interval's neighbor weight increments `tmp_max` (e.g. to `1`), any remaining disconnected/low-weight interval with `weigth < tmp_max` fails `interval.weigth >= tmp_max`, causing `max_v` to stall on the previously removed vertex, appending it to `peo` up to 1,000 times, leaving remaining vertices **unvisited and uncolored (`color = -1`)**, and returning success without error!
   - Reachable minimal counterexample: 5-node 1-PE mapping at `II=5, R=2` (`RA-CE-001`) causes silent data corruption.
2. **Uses $\Delta(G) + 1 > \text{rf\_size}$ as exact infeasibility criterion (`RA-CE-005`, HIGH):**
   - Lines `73-80` compute `colors_needed = max(len(v.neighbors) + 1)` and call `exit(0)` if `colors_needed > g.rf_size`.
   - $\Delta(G) + 1$ is a greedy *upper bound* (Brooks' theorem), not the chromatic number $\chi(G)$.
   - Reachable minimal counterexamples: path $P_3$ (5 nodes, `II=5, R=2`, $\Delta+1=3 > 2 = \chi$) and star $K_{1,4}$ (9 nodes, `II=9, R=4`, $\Delta+1=5 > 4 = \chi$) — Official calls `exit(0)` on valid mappings.
   - Note also line `79` prints `colors_needed + 1` instead of `colors_needed`.
3. **Off-by-one color range `range(g.rf_size, -1, -1)` (`RA-CE-007`, MEDIUM):**
   - Line `87` generates `rf_size + 1` candidate colors `{0, ..., rf_size}` (including out-of-bounds register index `rf_size`). Combined with lack of `break` at lines `97-99`, it normally picks `0` first, but the candidate list itself violates `[0, rf_size - 1]`.
4. **Shared class-level mutable `interference_graphs = {}` (`RA-CE-007`, MEDIUM):**
   - Line `8` defines `interference_graphs` on the class, leaking intervals across sequential `RegisterAllocator` instances.
5. **No validation of uncolored vertices (`color == -1`):**
   - `setOutputRegisters()` (`interference.py:83-86`) skips `color == -1`, silently leaving `outreg = -1` (`ROUT`).

---

## 2. Exhaustive & Independent Oracle Verification

We implemented two independent exact coloring oracles in `tests/register_allocation/oracles.py`:
1. **`coloring_bruteforce_oracle`**: Exhaustive assignment enumeration over $\{0, \dots, R-1\}^{|V|}$ (with 1st-vertex color fixed to `0`).
2. **`coloring_sat_oracle`**: PySAT (`Glucose3`) direct CNF encoding of proper $R$-coloring.

### Exhaustive Enumeration ($n = 0..6$)
All **33,868** labeled simple undirected graphs ($2^{\binom{n}{2}}$ for $n = 0..6$) across every budget $R \in \{0, \dots, n\}$ (**235,881 graph-budget checks**, `evidence/exhaustive_coloring_n0_to_n6.json`):
- **Verified DSATUR (`src/register_allocator_verified.py:color_interference_graph`):** **0 mismatches** vs SAT oracle (and vs Brute-Force on $n=0..4$); every SAT witness verified by `is_valid_coloring`.
- **Learning (`src/register_allocator.py:allocate_registers`):** **0 mismatches** vs SAT oracle on all 235,881 simple-graph checks.

### Randomized & Adversarial Tests
- **10,000 randomized graphs** ($n \in [0, 8]$, `seed=20260302`): **0 mismatches** between Verified, Learning, and SAT oracle.
- **Adversarial graphs:** Empty, isolated (`R=0` UNSAT / `R=1` SAT), $K_3, K_4$, even/odd cycles $C_4, C_5$, stars $K_{1,5}$, complete bipartite $K_{3,3}$, crown graph, self-loop (`{0: {0}}` UNSAT), DSATUR 8-vertex backtracking trap (`test_mutation_targets.py`), and `TIMEOUT` (`status="TIMEOUT"`, never misreported as `UNSAT`).

---

## 3. Formal Soundness & Completeness Proof of DSATUR + Canonical Symmetry-Breaking

**Theorem 6 (Soundness & Completeness of `color_interference_graph`):**
For any simple undirected graph $G = (V, E)$, budget $R \ge 0$, and without timeout expiration:
1. *(Soundness)* Whenever `color_interference_graph(G, R)` returns `status="SAT"`, `coloring` is a proper $R$-coloring of $G$ (`verify_coloring` postcondition).
2. *(Completeness)* If a proper $R$-coloring of $G$ exists, `color_interference_graph(G, R)` returns `status="SAT"`.

*Proof:* At any search state with partial coloring $\phi: S \to \{0, \dots, R-1\}$ and $m = \max(\{-1\} \cup \phi(S))$, DSATUR picks an uncolored vertex $u \notin S$ and branches over $c \in \{0, \dots, \min(R-1, m+1)\} \setminus \{\phi(v) : v \in N(u) \cap S\}$. If any proper $R$-coloring $\psi$ extending $\phi$ assigns $\psi(u) = c' > m + 1$, the color-permutation $\pi = (c'\ \ m+1)$ fixes $\{0, \dots, m\} \supseteq \phi(S)$, so $\pi \circ \psi$ is also a valid $R$-coloring extending $\phi$ with $(\pi \circ \psi)(u) = m + 1$. Thus pruning $c > m + 1$ preserves existence of a solution across all dynamic vertex selection orders. Since the search tree is finite ($|V|$ levels, $\le R$ branches), backtracking terminates with `SAT` iff an $R$-coloring exists (and self-loops $u \in N(u)$ are rejected upfront). $\square$

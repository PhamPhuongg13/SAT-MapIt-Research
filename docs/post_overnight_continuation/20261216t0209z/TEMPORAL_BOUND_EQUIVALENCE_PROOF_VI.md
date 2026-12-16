# Temporal bound equivalence (CONT-WP02)

## Defect

The old reducer tested each candidate bound against alternate paths in the full
original arc set. Several bounds can each be implied by the others while none
is implied after all of them are removed. The three-node case with all ordered
pairs at distance 1 and II=2 is such a system: its zero-weight arcs require
`a=b=c`, but simultaneous removal admits `a=0, b=1, c=0`.

## Sequential reduction

For each unique input edge `(u,v,d)`, the temporal master receives the
difference bounds

```
t[v] - t[u] <= (1-d) * II
t[u] - t[v] <= d * II - 1
```

The reducer starts with the complete deduplicated arc set and visits arcs in
deterministic node-input order, then weight order. To consider removing
`(u,v,w)`, it computes a shortest path from `u` to `v` using only the other
arcs currently retained. If the finite shortest-path weight is at most `w`,
the retained constraints imply the candidate, so it can be removed. Each
removal therefore preserves the exact integer-time solution set. Later checks
use the already reduced set, whose equivalence to the prior set follows by
induction.

Bellman-Ford is bounded to `|V|-1` passes. If a negative cycle is reachable
from the candidate source in the remaining graph, the reducer conservatively
keeps the candidate. This avoids relying on shortest-path values that are
undefined in that case. Zero-weight cycles are handled normally. Identical
arcs are deduplicated before traversal; a weaker parallel bound can be removed
when a stronger retained bound proves it.

Thus every retained or removed arc set has the same projection onto the time
variables as the original set. The master uses only these difference
constraints, so this projection equivalence preserves its temporal
assignments; spatial checking and temporal no-good logic are unaffected.

## Regression evidence

`tests/minimum_ii/test_cont_wp02_temporal_bounds.py` checks the three-node
counterexample, the extended `d -> e -> f -> g` chain, duplicate edges,
zero-weight cycles, and a negative-cycle system. It exhaustively compares
original and reduced predicates over bounded integer assignments for all
generated small valid systems. The existing weighted-path test also remains
in the requested regression run. The requested four-file pytest command
passed: **22 passed**.

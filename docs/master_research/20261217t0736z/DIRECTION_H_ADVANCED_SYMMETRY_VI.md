# WP18 — Direction H: Advanced Symmetry Quotient

## Result

This was a bounded exploratory pass. It adds a pairwise twin-order encoding as an ablation and validates the existing exact twin pruning against 20 bounded-oracle cases. It does **not** establish a solver-performance win: the four requested full benchmarks and SAT conflict/propagation counts were not run. See the machine-readable [results](results_wp18_dir_h.json).

## H1 — Twin ordering

For `k` twins whose identical one-hot domains contain `m` coordinates, the ladder uses `O(km)` auxiliaries and clauses. The pairwise encoding adds `¬x(i,a) ∨ ¬x(i+1,b)` for every coordinate pair `a >= b`, directly forbidding inversions. With exactly one selected coordinate per node, this imposes the same strict increasing order. It has no auxiliaries and `O(km²)` clauses.

The recorded twin-only count for `k=4, m=12` is:

| Encoding | Primary placement vars | Aux vars | Clauses | Literal occurrences |
|---|---:|---:|---:|---:|
| Prefix ladder | 48 | 30 | 120 | 240 |
| Pairwise inversion | 48 | 0 | 234 | 468 |

The pairwise count is already larger at this size, so it is not a promising general replacement. Counts exclude the common O6 C3 clauses. No runtime inference is made from clause counts.

## H2 — Anonymous occupancy groups

Not implemented. A multiplicity vector forgets which operation selected each coordinate. Reconstruction must restore each operation’s dependency incidences, folded-time value lifetimes and register assignment. The current structural-twin test is sufficient to justify permutation of twins in the existing full model, but it does not by itself establish a reconstruction map for a new occupancy-only C3/RA model. Claiming soundness or completeness without that map would be unjustified.

## H3 — Repeated chains and motifs

Not implemented. A useful hard-pruning rule needs an exact graph isomorphism certificate and a verified action on placements. This pass did not add either. WL or similarity signatures would not meet the proof requirement.

## H4 — Joint spatial and temporal symmetry

Not implemented. A time-translation action must preserve iteration anchors, register wrap and live-in/live-out conditions as well as spatial connectivity. No such stabilizer was proved, so the idea was stopped before encoding.

## Checks and limits

`python3 -m pytest -q tests/minimum_ii/test_mr_wp18_direction_h.py` passed: 2 tests, including 20 oracle comparisons and an edge-distance near-twin control. The official runner and independent stage6 validator passed on `near_star-24` at II 5 (about 0.43 s wall time; process-tree peak about 57 MiB). The full four-fixture benchmark suite remains outstanding. This is therefore an honest partial negative result, not evidence that Direction H is inferior on SAT runtime or conflicts.

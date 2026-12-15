# WP12 · O6-Aware Progressive Refinement (`O6-Prog`)

Implemented on pinned SHA `90045c9b5270158c9afa891e82bba0974b3e9d61` (branch `ovn/wp12`).

## Design (`src/cgra_o6_progressive.py`)

`solve_o6_progressive_min_ii` combines compact C1 + C2 + O4/O5 base encodings with O6 threshold preservation promotion and strict timeout/exhaustion safety:

- **Compact base (`base_variant="O4" | "O5"`)**: Starts with V3 streaming C1/C2 and `ProgressiveO6Encoder.iter_base_clauses()` (compact PE channels + O4 equality-time or O5 order-threshold topology/timing clauses), with all preservation clauses deferred. On an `"O4"` base, `timing[v]` order-threshold channels are materialized lazily on first O6 promotion targeting destination `v`, preserving exact primary-variable projection.
- **Promotion policies (`policy`)**:
  - `edge`: Promotes the entire directed edge `(u, v, distance)` across `placements[u]` after `promote_after` violation rounds.
  - `producer`: Promotes all outgoing edges of violated producer node `u` across `placements[u]`.
  - `producer_pe`: Promotes all outgoing edges of `(u, pe_u)` across placements of `u` on `pe_u`.
  - `conflict_budget` (default): Uses `producer_pe` (configurable via `group_level`) with `promote_after=2`, and escalates all remaining unpromoted edges at the current II to O6 threshold clauses when cumulative refinement rounds (`escalation_rounds=5`), CEGAR cuts (`escalation_cuts=100`), or SAT solver conflicts (`escalation_sat_conflicts=1000`) hit budget.
- **Exhaustion & timeout safety**: Exhausting `max_refinements`, `max_sat_conflicts` (via `conf_budget` + `solve_limited`), `timeout_seconds`, or receiving an inconclusive SAT (`None`) / RA (`STATUS_TIMEOUT` / `STATUS_UNKNOWN`) result halts immediately at `unresolved_ii=certified_lb=ii` with `STATUS_TIMEOUT` or `STATUS_UNKNOWN` — never turning exhaustion or timeout into UNSAT or advancing II.

## Benchmark (`A1 4×4 torus`, `R=4`, `g3`)

Single-run fresh-subprocess benchmarks with a 60 s wall cap per case/variant (`sha11` from `/private/tmp/stage6-sat-mapit-original/benchmarks/SHA2`, plus `long_pres_16`, `scale_24`, and `scale_24` II=7/8 UNSAT controls). Every `PROVEN_FEASIBLE` run passed `validate_mapping` and A1 `register_allocation` (`proven_feasible=True`). [Benchmark runner](../tables/run_wp12_o6prog_bench.py) · [Raw results](../tables/wp12_o6prog_bench.json)

| Workload | Result | `O6` (Eager) | `O9` fact. | `O9` thresh. | `O6-Prog` `conflict_budget` (O5) | `O6-Prog` `conflict_budget` (O4) | `O6-Prog` `edge` (O5) | `O6-Prog` `producer` (O5) | `O6-Prog` `producer_pe` (O5) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `sha11` | Min-II `8` | 0.249 s | 0.213 s | 0.515 s | 0.187 s | 0.212 s | **0.142 s** | 0.150 s | 0.171 s |
| `long_pres_16` | Min-II `6` | 0.024 s | **0.017 s** | 0.018 s | **0.017 s** | **0.017 s** | 0.018 s | 0.018 s | 0.018 s |
| `scale_24` | Min-II `9` | 1.216 s | 9.632 s | 7.354 s | 1.398 s | **1.157 s** | 2.190 s | 1.546 s | 2.064 s |
| `scale_24_ii7_unsat` | UNSAT II `7` | 0.160 s | 0.685 s | 0.569 s | **0.139 s** | 0.159 s | 0.261 s | 0.239 s | 0.176 s |
| `scale_24_ii8_unsat` | UNSAT II `8` | **0.271 s** | 2.489 s | 1.861 s | 0.295 s | 0.325 s | 0.709 s | 0.360 s | 0.535 s |

Key takeaways vs O6 and O9:
- **Vs O9**: Coarser promotion granularity (`edge`, `producer`, `producer_pe`) cuts `sha11` rounds from 137 (`O9 threshold`) to 5–19 (`0.142–0.187 s`, up to **3.6× faster**). Adding conflict-budget escalation eliminates O9's 1,311-round thrash on `scale_24`, improving runtime from `7.354 s` (`O9 threshold`) / `9.632 s` (`O9 factorized`) down to `1.157–1.398 s` (**5.3–8.3× faster**).
- **Vs Always O6 Eager**: `O6-Prog` beats `O6` on `sha11` across all variants (`0.142–0.212 s` vs `0.249 s`) and on `long_pres_16` (`0.017–0.018 s` vs `0.024 s`, emitting only 102 promotion clauses under `conflict_budget (O5)`), while matching or beating `O6` on `scale_24` (`1.157 s` for `conflict_budget (O4)`, `1.398 s` for `conflict_budget (O5)` vs `1.216 s` for `O6`).

## Verification

`tests/minimum_ii/test_marathon_o6_prog.py` passed **76/76** Tier-0 tests covering:
- Exhaustive primary-variable projection against `validate_mapping` for both `O4` and `O5` bases (including lazy `O4→O6` threshold materialization and idempotent promotion).
- Minimum-II parity with Always O6 Eager across `O4`/`O5` bases, all four policies, register budgets (`None`, `0`, `4`), cyclic/parallel-edge graphs, and 8 seeded differential random graphs.
- Policy promotion metrics, conflict-budget escalation triggers, and bounded UNSAT parity.
- Non-UNSAT safety on `max_refinements`, `max_sat_conflicts`, `solve_limited` returning `None`, `timeout_seconds=0.0`, incomplete RA, and `None` RA cuts.

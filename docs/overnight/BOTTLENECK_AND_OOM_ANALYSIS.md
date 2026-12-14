# Quantitative Bottleneck & OOM Analysis (`SAT-MapIt-Research` Stage 2 & Stage 4)

All measurements below were observed directly on VM `cgra` (8 GiB cgroup v2 `memory.max`, `memory.swap.max=0`, `cpu_id=0`) or deterministically computed from `src/cgra_fixed_ii_verified.py`, `src/minimum_ii_domain.py`, and `src/cgra_min_ii_verified.py` at accepted Stage 4 commit `120fe154d80eab7caf987bde697bdff957aae1ff` (source unmodified).

---

## 1. Exact Scaling Table Across the 6 Official Public DFGs

*(Note: `off_H(MII)`, `sum_dom(MII)`, `pvars(MII)`, and `clauses(MII)` for `bit-count1` through `gsm1` come from `raw_trials.jsonl` and `src/minimum_ii_domain.py`; for `sha11`, `off_H`, `sum_dom`, and `pvars` are computed from `src/minimum_ii_domain.py` at `II=8`, while clause construction terminated in an 8 GiB cgroup OOM kill before emitting an adapter count.)*

| Benchmark | N / E | ResMII | RecMII | MII | Stage 2 `leg_H(MII)` | Stage 4 `off_H(MII)` | Stage 4 `sum_dom(MII)` | Stage 4 `pvars(MII)` | Stage 4 `clauses(MII)` | Observed VM Outcome (8 GiB Cap) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `bit-count1` | 6 / 7 | 1 | 3 | 3 | 21 | 9 | 28 | 448 | 67,477 | **MAPPED II=3** (Pre-RA 10/10, `0.210s` med; Full-RA R=4,10: 3/3 each, `3.070s`/`3.114s`) |
| `reverse-bits1` | 9 / 10 | 1 | 3 | 3 | 31 | 12 | 55 | 880 | 255,471 | **MAPPED II=3** (Pre-RA 10/10, `0.562s` med; Full-RA R=4,10: 3/3 each, `14.388s`/`14.347s`) |
| `stringsearch1` | 15 / 17 | 1 | 2 | 2 | 58 | 16 | 107 | 1,712 | 580,212 | **Stage 2 / full-RA fallback: OOM (`78.757s` / `70.937s` R=4 / `71.499s` R=10, 8 GiB)** · **Stage 4 pre-RA (`offset`): MAPPED II=2 (`1.213s` med, `142.76 MiB` pilot)** |
| `sha-transform1` | 25 / 29 | 2 | 2 | 2 | 98 | 14 | 113 | 1,808 | 529,410 | **MAPPED II=3** (Pre-RA 10/10 exec [10/20 queued]: `11.029s` med; Full-RA R=4,10: 3/3 exec [3/4 queued] each `10.487s`/`10.535s`) |
| `gsm1` | 14 / 20 | 1 | 3 | 3 | 81 | 18 | 134 | 2,144 | 1,961,450 | **Pre-RA MAPPED II=4** (6/6 exec [6/19 queued]: `II=3` UNSAT -> `II=4` SAT, 6,016,634 clauses, **896.543s med**) · Full-RA `NOT_RUN` |
| `sha11` | 25 / 33 | 2 | 8 | 8 | 384 | 88 | 1,131 | 18,096 | **Unobserved (`>8 GiB OOM`)** | **Stage 4 Pre-RA & Full-RA (`R=4, 10`): OOM (`exit=-9, oom_kill=1, 8,589,934,592 B` at `76.857s`, `76.501s`, `76.586s`)** |

---

## 2. Root Causes

*(Note: For OOM kills, cgroup telemetry directly establishes `exit_code = -9`, `memory.events.oom_kill = 1`, and `memory.peak = 8,589,934,592` bytes, with `adapter-result.json` absent; the per-function mechanisms below on `sha11` and `stringsearch1` are source-code inferences from `src/` rather than post-crash runtime telemetry.)*

### A. Stage 2 & Full-RA Fallback `OOM` on `stringsearch1` (`78.757s`, `70.937s`, `71.499s`, `8 GiB`)
- `src/cgra_fixed_ii_verified.py:sufficient_horizon` sets `horizon = max(2 * bound + II for _, bound in bounds)` across connected components. Even for `stringsearch1` (15 nodes), at `II=1` `leg_H=29` and at `II=2` `leg_H=58`.
- `encode_C3` (`src/cgra_corrected.py`) enumerates cross-PE neighbor pairs across time slots in `[0, H) × [0, H)`, generating high memory growth under `leg_H=58`.
- Stage 4's `offset_time_domains` (`src/minimum_ii_domain.py`) reduces `H` from `58` to `16` and per-node domain widths to `107` total domain slots (`1,712` placement vars, `580,212` clauses, `142.76 MiB` pilot peak, `1.213s` production median).
- **Source threshold in `cgra_min_ii_verified.py:23,145`:** `solve_fixed_ii_with_ra` only switches from `build_fixed_ii_problem` to `offset_time_domains` when `legacy_horizon * len(nodes) * len(connections) > LEGACY_DOMAIN_PLACEMENTS (20_000)`. For `stringsearch1` at `II=2`, `58 * 15 * 16 = 13,920 <= 20,000`, so `solve_fixed_ii_with_ra` takes the `build_fixed_ii_problem` branch, consistent with `prod_ra2r-stringsearch1-research-R4-r01` (`70.937s`, `8 GiB` OOM) and `prod_ra2r_ss10-stringsearch1-research-R10-r01` (`71.499s`, `8 GiB` OOM) hitting cgroup kill, whereas `sha-transform1` (`98 * 25 * 16 = 39,200 > 20,000`) takes the offset branch and succeeds in `10.487s` (`R=4`) / `10.535s` (`R=10`). Lowering `LEGACY_DOMAIN_PLACEMENTS` is an untested hypothesis for a future versioned variant (`src/` untouched here).

### B. `gsm1` `896.543s` Median Bottleneck (`6.02M` clauses)
- Even though `gsm1` has 14 nodes (`N=14 < 15` in `stringsearch1`), its `RecMII = 3` (`II=3`) and dense 20 edges widen `offset_time_domains` (`sum_dom = 134` at `II=3`, `sum_dom = 194` at `II=4`).
- In `prod2-gsm1-research-r01` (`898.363s`), `II=3` generates **1,961,450** clauses and requires an **UNSAT proof** across `M_abstract` (`sat_calls=2, unsat_calls=1`), followed by constructing **6,016,634** clause lists at `II=4` (`pvars=3,104`); across 6 executed/validated `gsm1` trials (`6/19` queued), median wall time is **`896.543s`** (`IQR = 5.71s`), whereas `SAT-MapIt-Lite` Z3/KMS reaches `II=4` in `4.368s` median.

### C. `sha11` `OOM` (`76.857s` Pre-RA, `76.501s` R=4, `76.586s` R=10, `8 GiB` cgroup kill)
- `sha11` (`N=25, E=33`) has `RecMII = 8` (`MII = 8`).
- At `II=8`, `offset_time_domains` produces `off_H = 88` and `sum_dom = 1,131` (`18,096` placement vars). By code inspection (`src/cgra_corrected.py`), `encode_C3` enumerates candidate `(t_u, t_v)` combinations across 33 edges and large per-node domains, which is inferred as exhausting the 8 GiB cgroup limit (`oom_kill = 1` at `76.501–76.857s`) before `adapter-result.json` can be written.

---

## 3. Separately Versioned Future Optimization Hypotheses (Accepted Stage 4 Untouched)

Per owner policy, `120fe154` Stage 4 `src/` was NOT modified. Future isolated, separately-reviewed research variants (`v2`) could investigate:
1. Unconditional `offset_time_domains` (lowering `LEGACY_DOMAIN_PLACEMENTS = 20_000 -> 0`) plus tighter ASAP/ALAP / recurrence bounds $[L_v, U_v]$ to shrink `sum_dom` on high-II graphs like `sha11`.
2. Direct auxiliary-variable or Tseitin/ladder encoding for `C3` preservation (`busy(pe, c)` / `occupied(pe, c)`) instead of explicit $O(H_u \cdot H_v \cdot \text{delay})$ clause-list materialization in Python.
3. Streaming `add_clause` into PySAT without materializing multi-million-element Python list objects in RAM.

# RA-12 — Adversarial Testing and Fuzzing

## 1. Targeted Adversarial Cases (`test_counterexamples.py`, `test_graph_coloring.py`, `test_input_contract.py`)

Targeted adversarial suites directly exercised:
- Wrap-around boundaries (`RA-CE-004`)
- Same-cycle / self-loop dependencies (`RA-CE-003`)
- High fan-out on same PE (`test_differential.py:fanout_3_same_pe_r1`, `test_live_ranges.py`)
- Simultaneous cross-PE OR + same-PE IR (`RA-CE-006`)
- `register_count = 0` and `register_count = 1`
- Exactly full register file & one register short
- Source iteration $\ne$ destination iteration & reverse/forward/absolute conventions (`test_kernel.py`)
- Identical degree & high max-degree traps ($P_3$, $K_{1,4}$, `crown8`, 8-vertex DSATUR backtracking trap)
- Repeated calls & class-state contamination (`RA-CE-007`)
- Invalid physical register indices, C2 resource collisions, and out-of-range delays (`RA-CE-008`, `test_input_contract.py`)

---

## 2. Seeded Fuzzing Campaigns (`evidence/fuzz_campaigns.json`)

| Campaign | Seed | Cases Executed | Domain | Verified vs Oracle Mismatches | Verified Sim Failures | Original RA Anomalies |
|---|---|---|---|---|---|---|
| **OR / Lifetime / Periodic Overlap** | `20260301` | **10,000** ($\times 2$ RW modes) | $II \in [1, 12]$, random $k \cdot II$ shifts, lengths $[1, II]$ | **0** | N/A | N/A |
| **Graph Coloring** | `20260302` | **10,000** | $n \in [0, 8]$, $p \in [0.1, 0.85]$, $R \in [0, n]$ | **0** (vs SAT & Learning) | N/A | N/A |
| **End-to-End Valid Mappings** | `20260303` | **5,000** (4,083 SAT / 917 UNSAT) | Grids `1x1, 1x2, 2x2, 3x3`, $II \in [1, 8]$, $R \in [0, 4]$ | **0** | **0** | **3 False Positives** (`TOKEN_MISMATCH`), **12 False Negatives** (`EXIT_0`) |

All campaigns ran deterministically in `18.768s` (`tests/register_allocation/run_campaigns.py`).

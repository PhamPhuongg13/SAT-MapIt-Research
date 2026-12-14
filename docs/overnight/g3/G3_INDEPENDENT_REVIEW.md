# Independent Scientific & Technical Review — G3 Pre-RA Comparison Contract

- **Reviewed branch / commit:** `agy/overnight-20261214` (`6a50e8a`, merging `origin/codex/g1-g3-comparison` `2ff14ea`)
- **Reviewer:** Independent AGY Research Subagent (`research` / read-only)
- **Pinned Lite reference checked:** `SAT-MapIt-Lite` at `65f042e4f1e8cf488b366cbc58a5daeea9a308f4`
- **Score:** **93 / 100**
- **Verdict:** **APPROVED** (G3 pre-RA comparison contract scope only; pilot dispatch remains gated on G4 external witness validation integration, delegated cgroup verification, and G5 pilot)

---

## 1. Summary of Independent Verification

### A. Graph & Input Invariants (`docs/overnight/g3/check_contract.py`) — PASS
- `load_problem` pins `architecture.json`, `_nodes`, and `_edges` by exact SHA-256 (`pinned_bytes`).
- Preserves edge order from `_edges` without dropping or altering records (`records = [tuple(map(int, line.split(b" "))) for line in raw_edges]`).
- Validates exact schema (`len(edge) == 4 and edge[2] in (0, 1) and edge[3] == 1`), enforces no duplicate ordered `(u, v)` pairs (`len({edge[:2] for edge in records}) == len(records)`), verifies node inventory count/uniqueness, and preserves Lite's exact first-appearance node ordering (`list(dict.fromkeys(node for edge in records for node in edge[:2]))`), checking `set(nodes) == set(inventory)`.
- Independently verified all SHA-256 digests against `SAT-MapIt-Lite` (`65f042e4`) and `docs/overnight/results/benchmark_provenance.csv`.
- Verified `test_contract.py` (`1/1 OK`) and `check_contract.py` under `python3 -I -S -B` on all three rows (`stringsearch1` with archived witness -> `{"status": "VALID_PRE_RA_WITNESS", "ii": 2}`; `bit-count1` -> `{"status": "VALID_INPUT", "nodes": 6, "edges": 7}`; `reverse-bits1` -> `{"status": "VALID_INPUT", "nodes": 9, "edges": 10}`).

### B. Architecture Alignment (`docs/overnight/g3/architecture.json`) — PASS
`architecture.json` (SHA-256 `38e797e08fa6d788639c4ab342cd15871912d4a75807f49c40a514c5c4158ffc`) matches both `SAT-MapIt-Lite` (`65f042e4`) and Research Stage 2 (`src/cgra_fixed_ii_verified.py` + `src/fixed_ii_reference.py`):
- **4x4 row-major zero-based torus (`0..15`):** Matches Lite (`Mapper/main.py`, `Mapper/Mapper.py`) and Stage 2 (`src/fixed_ii_reference.py`).
- **1 slot/PE/cycle, 1-cycle edge latency & timing `[1, II]`:** Matches both implementations under `edge[3] == 1`.
- **Abstract unbounded same-PE storage, pre-RA, read-before-write (`true`):** Matches Lite `Mapper.py` (`self.ra = None`, strictly intermediate cycle preservation) and Stage 2 `src/cgra_verified.py` / `src/fixed_ii_reference.py`. *(Lite's known C3 under-approximation bugs can only cause Lite to miss valid mappings or return higher II, never emit an invalid witness undetected, and are properly covered by the contract's non-completeness/non-optimality framing.)*

### C. Extraction & Independent Validation (`map_candidate.py` & `check_contract.py`) — PASS
- `lite_mapping` correctly reads `mapper.II`, extracts `node -> time` from `mapper.schedule` (rejecting duplicates), builds `{node, pe, cycle, time}` from `mapper.kernel`, and enforces `len(placements) == len(times)`.
- `research_mapping` scans `ii in range(1, max_ii + 1)` calling `solve_fixed_ii(*problem, ii, solver_name=solver)` and computes `cycle = time % ii`.
- `check_witness` rejects `bool` fields, non-integer fields, duplicate nodes, `time < 0`, `cycle != time % ii`, and calls `src.fixed_ii_reference.validate_mapping(*problem, ii, placements)`.

### D. Scientific Claims & Anti-Overclaiming — PASS
- `paper_input_verified: false`, `date_eligibility: "BLOCKED"`, `pathseeker_eligibility: "BLOCKED"`, `cohort: "INDEPENDENT_EVALUATION"`, `runtime_comparable: false`, `reviewable_metric: "validated achieved II on dual-success pairs"`.

---

## 2. Findings

- **CRITICAL:** 0
- **HIGH:** 0
- **MEDIUM:** 1
  - **MEDIUM-01 — Untested `map_candidate.py` execution paths and minor defensive-validation gaps in `check_contract.py`:** `test_contract.py` does not yet test `map_candidate.py` (mock/smoke) or negative `check_witness` boundary inputs (`time < 0`, `cycle != time % ii`, `bool` values, `ii=0`/`51`, missing node, malformed JSON structure), and `check_contract.py` raises raw `TypeError`/`KeyError`/`ValueError` on malformed witness structures or unknown `row_id` rather than normalizing through `require(...)`. *(Scheduled for hardening alongside G4 witness-validator integration.)*
- **LOW:** 3
  - **LOW-01 — `supervisor.py` schema incompatibility:** `supervisor.py` requires an ELF `mapper_binary` and rejects directory paths in `argv` (`--mapper-root`, `--dependency-root`), which is addressed in G4 remediation.
  - **LOW-02 — Upstream `SAT-MapIt-Lite` sparse-key `KeyError` and Z3 `unknown` handling:** Properly scoped as upstream executable failures/timeouts, never UNSAT or optimality certificates.
  - **LOW-03 — Revision split between `research.revision` (`120fe154`) and G3 files (`2ff14ea`):** Verified `git diff 120fe154d80e..HEAD -- src/` is empty, so `120fe154` is exact for `src/`.

---

## 3. Per-Row Eligibility Table (`INDEPENDENT_EVALUATION` Cohort Only)

| Row ID | Lite Fixture Paths (`65f042e4`) | Nodes / Edges | SHA-256 Verified | DATE Eligibility (`paper_input_verified`) | Pre-RA G3 Contract Eligibility | Permitted Metric |
| --- | --- | ---: | --- | --- | --- | --- |
| `stringsearch1` | `benchmarks/StringSearch/stringsearch1_{nodes,edges}` | 15 / 17 | Yes | **BLOCKED** (`false`) | **ELIGIBLE (First Pilot Row)** | Validated achieved II on dual-success pairs (`runtime_comparable=false`) |
| `bit-count1` | `benchmarks/BitCount/bit_count1_{nodes,edges}` | 6 / 7 | Yes | **BLOCKED** (`false`) | **ELIGIBLE (Post-Pilot)** | Validated achieved II on dual-success pairs (`runtime_comparable=false`) |
| `reverse-bits1` | `benchmarks/ReverseBits/ReverseBits1_{nodes,edges}` | 9 / 10 | Yes | **BLOCKED** (`false`) | **ELIGIBLE (Post-Pilot)** | Validated achieved II on dual-success pairs (`runtime_comparable=false`) |

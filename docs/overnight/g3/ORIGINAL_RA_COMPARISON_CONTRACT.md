# G3 Full-RA Contract · `SAT-MapIt Original` (`4c2b0945`) vs `Research Stage 4` (`solve_minimum_ii`)

**Decision: PENDING_INDEPENDENT_REVIEW.**
**Cohort:** `INDEPENDENT_EVALUATION` (Controlled Comparative Evaluation on VM `cgra`, separate from pre-RA `Lite` runs and separate from `BLOCKED` DATE 2023 historical reproduction).

## 1. Authoritative Artifacts & Provenance

- **Author baseline:** `SAT-MapIt` historical March 2023 snapshot (`https://github.com/CristianTirelli/SAT-MapIt`, pinned commit `4c2b09452f6cfccd708449da9a2630a39fd32833`), using all 7 legacy DFG files (`_nodes`, `_edges`, `_liveinnodes`, `_liveoutnodes`, `_livein_edges`, `_liveout_edges`, `_constants`).
- **Research implementation:** `SAT-MapIt-Research` accepted Stage 4 baseline (`120fe154d80eab7caf987bde697bdff957aae1ff`, unmodified `src/cgra_min_ii_verified.py:solve_minimum_ii`).
- **Authoritative public DFGs:** Pinned files from `https://github.com/CristianTirelli/SAT-MapIt-Lite` (`65f042e4f1e8cf488b366cbc58a5daeea9a308f4`) for `bit-count1`, `reverse-bits1`, `stringsearch1`, `gsm1`, `sha-transform1`, and `sha11`. (`isqrt321` remains excluded due to duplicate ordered edge `dup=1`.) All 42 legacy files (7 files × 6 benchmarks) are SHA-256 pinned in `original_ra_candidate.json`.
- **DATE & PathSeeker status:** `paper_input_verified=false`, `date_eligibility="BLOCKED"`, `pathseeker_eligibility="BLOCKED"`.

## 2. Architecture, Register Counts, and Explicit Model-Scope Differences

- **Architecture:** 4×4 2D torus (`architecture.json`), 1 operation slot/PE/cycle, 1-cycle edge latency, direct neighbor or same-PE communication, read-before-write (`M_abstract`).
- **Register counts evaluated:** `R = 4` (DATE §V register count) and `R = 10` (`Original` default).
- **Explicit Full-RA vs `M_abstract`-RA Differences (Disclosed, Never Hidden):**
  1. **`SAT-MapIt Original` (`4c2b0945`):** Parses all 7 legacy files (`nodes`, `edges`, `livein`, `liveout`, `constants`), uses Z3 + KMS (`Mapper.findMapping()`), stops at the **first SAT placement** at an `II`, generates instructions (`generateInstructions`), and runs `RegisterAllocator` (`generateMapping`) + `printAssembly`. On RA failure, `Original` may call `exit(0)` without emitting a witness (`UNKNOWN` / RA-failure outcome; never relabeled as `UNSAT`). Witness validation (`check_ra_witness.py`) verifies:
     - exact `M_abstract` placement validity (`src/fixed_ii_reference.py:validate_mapping`) over the core nodes/edges, AND
     - `register_allocation_returned=True`, `assembly_returned=True`, exact 1-to-1 `(node, pe, cycle)` match with `instructions`, and valid register slot types (`str` or integer `< R`). Physical register liveness/interference across live-in/out/constants and textual assembly correspondence remain **partially validated** (`ra_scope="original_partial_ra_and_assembly"`), matching `docs/cgra_environment_setup/scripts/witness.py`.
  2. **`Research Stage 4` (`solve_minimum_ii`):** Operates on core `(nodes, edges)` under `M_abstract` (`R` internal registers + read-before-write `OR`), enumerating placements at each `II >= compute_mii` with sound blocking clauses on `STATUS_PROVEN_INFEASIBLE` RA failures until `STATUS_PROVEN_FEASIBLE` (`ra_scope="M_abstract_full_ra_proven_feasible"`). Witness validation independently re-verifies both `validate_mapping` AND `register_allocation` (`PROVEN_FEASIBLE`).
  3. **Comparability rules:**
     - `ii_comparable=true` for dual-validated achieved post-RA `II` at matched `(benchmark, R)` **with explicit disclosure** of the RA model boundary (`Original` physical/live-in/out RA without same-II retry vs `Research` `M_abstract` RA with same-II retry).
     - `runtime_comparable=false` (different solvers Z3 KMS vs PySAT g3, different post-SAT instruction/assembly emission vs exact blocking loop).

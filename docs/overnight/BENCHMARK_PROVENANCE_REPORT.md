# Benchmark Provenance Report (`2026-12-14`)

- **Approved Stage 5A Closure (`c8343553d1029b19d668d798c1c1b8c3abd0776c`):** `94/100 APPROVED` (research provenance only; establishes zero verified DATE 2023 input identity).
- **Controlled Evaluation Scope:** Following the owner scope clarification, comparative runs on `cgra` use authoritative public DFGs pinned from `SAT-MapIt-Lite` (`65f042e4f1e8cf488b366cbc58a5daeea9a308f4`) and `SAT-MapIt Original` (`4c2b09452f6cfccd708449da9a2630a39fd32833`) strictly under cohort `INDEPENDENT_EVALUATION`.

| Evidence Group | Count | Decision / Status |
|---|---:|---|
| Published DATE 2023 rows transcribed | 44 | Preserved untouched in `02_Published_DATE_2023` (`PUBLISHED_DATE_2023`) |
| DATE-specific rerun blockers | 44 | `BLOCKED` (unresolved historical loop/IR extraction and hardware/protocol metadata) |
| Unresolved historical paper input records | 11 | `UNVERIFIED`; zero substitution into `PUBLISHED_DATE_2023` |
| Public graph candidates reviewed | 24 | Documented in `01_Benchmark_Provenance` / `benchmark_provenance.csv` |
| Authoritative public legacy DFGs executed (`4x4` torus) | 6 | `bit-count1`, `reverse-bits1`, `stringsearch1`, `sha-transform1`, `gsm1`, `sha11` (all 42 role files verified by exact SHA-256) |
| Excluded legacy DFG | 1 | `isqrt321` (`EXCLUDED` in `14_Blockers`: contains duplicate ordered edge pair `dup=1`) |
| Executed / validated trials on `cgra` | 145 / 139 | 16 executed queues (`215` raw ledger rows including `6 OOM`, `70 NOT_RUN`) |
| Eligible matched II comparison groups (production) | 11 | 5 pre-RA (`Lite` vs `Research Stage 4`) + 6 full-RA (`Original` vs `Research Stage 4`, `R in {4, 10}`): **2 wins, 9 ties, 0 losses** |
| Eligible matched runtime speedup groups | 0 | `runtime_comparable = false` across both contracts (distinct search/RA algorithms) |
| PathSeeker | 1 | `BLOCKED` (no authenticated runnable author revision or entrypoint) |

Full hashes (`SHA256SUMS`), 19-sheet ledger (`SAT_MapIt_Benchmark_Results.xlsx`), raw trial JSONL (`raw_trials.jsonl`), and contracts (`docs/overnight/g3/`) maintain complete separation between `PUBLISHED_DATE_2023`, `INDEPENDENT_EVALUATION (pilot)`, `INDEPENDENT_EVALUATION (production)` pre-RA, and `INDEPENDENT_EVALUATION (production, full-RA)`.

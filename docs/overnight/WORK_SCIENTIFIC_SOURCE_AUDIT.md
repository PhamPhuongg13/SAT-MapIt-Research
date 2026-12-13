# Independent scientific source audit — 2026-12-14

**Role:** Research lead / scientific source auditor  
**Base:** `c8343553d1029b19d668d798c1c1b8c3abd0776c` (approved Stage 5A closure)  
**Scope:** Cross-publication numeric-source check and overnight handoff readiness  
**Decision:** `PARTIAL_SOURCE_AUDIT`; no benchmark or comparison gate is released.

## Checks performed

1. Read the Stage 5A closure, source-evidence report, provenance matrix, recovery strategy, protocol, compatibility analysis, baseline audit, and the reference workbook read-only.
2. Compared the available DATE arXiv v1 and JETC arXiv v2 source-archive SHA-256 values with the approved manifest:
   - DATE v1: `cd7e79a963202cf4a2115c869e6329d23cbb56757ae8f19d806afd4adeffa46c` — matches.
   - JETC v2: `2ad02b024a137505698f8f72bed2035bfc5eca6d0742aa98a92dc2d32f47cbc5` — matches.
3. Parsed the full precision values from the JETC source tables and compared the three DATE-published mapping-time fields (SoA, SAT-MapIt, delta) against all 44 DATE configurations in `PAPER_REFERENCE_RESULTS.csv`. Exact source values match in **132/132 fields across 44/44 configurations**.
4. Separately parsed the combined, typeset JETC Table 4 in `tabletime.tex`. Its 132/132 values match the CSV's JETC columns. Compared with DATE's printed tables, **124/132 fields match**; **8 printed-precision differences** occur in six configurations: patricia 2×2 (two fields), backprop 2×2 (two), sha2 2×2 (one), hotspot 4×4 (one), patricia 5×5 (one), and hotspot 5×5 (one).
5. Confirmed the CSV and manifest each contain 44 DATE configurations, with 44 unique benchmark/architecture keys and no duplicate published rows.
6. Confirmed the reference Google Sheet can be read and its two-level grouped method headers and per-instance result rows are present. No cells were edited.

## Scientific interpretation

The source check confirms reuse of the **reported numeric table values** at source level. It does not identify a DATE run, executable, DFG, random seed, or machine measurement. It therefore supplies no new evidence that a public graph candidate is the exact DATE input, and it does not make historical runtime directly comparable to a new run.

The Stage 5A classifications remain appropriate: all **44 DATE configurations remain BLOCKED** for reproduction; **PathSeeker remains BLOCKED** without an authenticated runnable revision and entry point; public graph candidates remain unverified for DATE. No eligible DATE row or matched author–Research comparison was established by this audit.

## Limits and next action

This is a scoped numerical-source audit, not a re-review of the full Stage 5A rubric or the environment runner. It did not independently verify graph semantics, the entire thesis or every source-archive claim, VM execution, runner safety, witness validity, or pilot results. The source archive hashes were checked against the approved manifest; the archives were not re-downloaded during this audit. The report does not change the prior Stage 5A review score or approve G1, G2, G3, G4, G5, or G6.

Continue with the engineering branch’s frozen candidate and independent reviewer. Keep production stopped unless the required gates and row-specific comparison contract receive independent approval. Preserve all DATE rows and PathSeeker as blocked until run-linked provenance and implementation evidence are available.

# Benchmark provenance status

The accepted Stage 5A audit closure (`c8343553d1029b19d668d798c1c1b8c3abd0776c`) reports 94/100 for its declared research-audit scope. It is not an execution authorization and does not establish the identity of any graph used in DATE 2023.

| Evidence group | Count | Status |
|---|---:|---|
| Published DATE 2023 rows transcribed | 44 | Reference values retained in a separate published cohort. |
| DATE-specific rerun blockers | 44 | BLOCKED; no row-linked source graph/loop and full run provenance. |
| Unresolved paper input records | 11 | UNVERIFIED; no substituted graph. |
| Public graph candidates reviewed | 24 | Candidate evidence only; none confirmed as a DATE run input. |
| Eligible comparison rows | 0 | No independent same-graph, architecture, revision, and output-contract approval. |
| New measured trials / matched pairs | 0 / 0 | No performance result is reported. |
| PathSeeker | 1 implementation identity | BLOCKED pending official implementation and revision evidence. |

Authoritative source URLs, revisions, original file paths, checksums, loop/extraction evidence where known, architecture compatibility, publication identity and blockers are in `results/benchmark_provenance.csv` and `results/blocked_rows.csv`. Published values stay in `results/published_date_2023.csv`. The distinction between `PUBLISHED_DATE_2023`, common-VM evaluation cohorts and unresolved input candidates is maintained in the workbook and CSVs.

No DFG was invented or converted for a comparison. The overnight smoke tests use only pinned upstream smoke fixtures and are not DATE reproduction. Timeout is not classified as UNSAT. No mapper is called optimal without a proof of the required scope.

See `results/RESULT_ANALYSIS.md` and `results/SHA256SUMS` for workbook/export integrity checks. The 19-sheet workbook follows the provided reference structure; new trial and comparison result tables remain empty.

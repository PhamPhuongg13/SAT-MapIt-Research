# Result analysis for the overnight checkpoint

Workbook gate data was regenerated at `2026-12-14T02:20:56Z` (09:20:56 ICT). It shows G0 access preflight PASS, G2 `PASS_G2_SCOPE` after the 92/100 independent static recommendation, and G4 `CHANGES_REQUIRED / 81` for reviewed commit `7a28625`. A fixed G4 candidate passes 36/36 schema/checkpoint tests on `cgra` and awaits independent review; it is not represented as approved. The workbook contains zero measured trials and zero matched pairs.

The workbook reports 44 published DATE 2023 configurations and 44 DATE-specific rerun blockers. It lists 11 unresolved paper input records and 24 public graph candidates. No candidate is verified as the graph used in a DATE run. The 24 candidates are the eight SAT-MapIt-Lite records, the 12 CCF v1.00 historical pairs, and four additional CCF pairs in the reviewed manifest. Their search and review scope is recorded with the pinned evidence. [Stage 5A closure](https://github.com/PhamPhuongg13/SAT-MapIt-Research/blob/c8343553d1029b19d668d798c1c1b8c3abd0776c/docs/05_paper_reproduction/STAGE5A_CLOSURE_REPORT.md)

No approved benchmark trials or matched comparison pairs enter this reporting checkpoint. Historical VM setup smoke logs inform the environment tab. Separate remediation diagnostics and regression tests stay in their engineering evidence, outside the measured-trial denominator. II deltas, runtime ratios, optimality bounds, SAT counters and validation outcomes are blank when unobserved. The workbook preserves the combined published RAMP/PathSeeker series and its reported statuses. PathSeeker remains blocked while the author executable and revision are unverified.

## Files and verification

- `SAT_MapIt_Benchmark_Results.xlsx` contains 19 worksheets, with two-tier Author and Research groups on both comparison tabs. The supplied workbook was read for layout. [Reference workbook](https://docs.google.com/spreadsheets/d/1kjYyijnKWSyOoYZlb2Vy-v7TptAxPYqY6DvuhjEoXcA/edit)
- `published_date_2023.csv` is a byte-for-byte copy from the approved Stage 5A closure commit. `benchmark_provenance.csv` and `blocked_rows.csv` carry the corresponding workbook data. The blocker CSV also includes two shared common-VM blockers.
- `comparison_ii.csv`, `comparison_runtime.csv`, `raw_trials.csv` and `witness_validation.csv` contain field headers for data that is still unavailable. `raw_trials.jsonl` has zero records.
- `SHA256SUMS` covers the workbook and eight data exports. The saved-workbook check reads every staged cell, including explicit blanks, and the workbook verifies against the source model. Finishing checks cover XLSX part order, formula error caches and ZIP integrity. The update retains 44 published rows, 44 DATE blockers, zero measured trials and zero matched pairs. Workbook gates show G2 as a scope-limited PASS and G3/G4/G5 unresolved.

## Regeneration

Run `./generate_results.sh <repo-containing-Stage-5A-closure> <output-directory> <as-of-UTC>` from this folder. For a byte-stable CSV and identical workbook data, supply the same timestamp. This builder reads source files by Git SHA and creates the partial evidence snapshot without invoking any mapper. The XLSX exporter may assign different internal relationship IDs between exports.

Use `CGRA_WORKBOOK_RUNTIME` and `CGRA_SPREADSHEET_SKILL` to point to the installed Codex spreadsheet dependencies if their locations differ. Optionally set `CGRA_WORKBOOK_PREVIEWS` to a local output folder for rendered previews.

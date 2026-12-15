# Final Campaign Checkpoint — CLOSURE

- Campaign: `20261215t165621z`
- Branch: `agy/overnight-opt-20261215`
- Baseline experimental checkout: `4b5c97774bc0a794ab2da6b1d12e24c8e00ca6d3`
- Status: `MARATHON_CLOSURE_READY`
- cgra VM lifecycle recorded by campaign: `TERMINATED`
- Codex routing: `gpt-6-luna`, effort `high`
- Evidence limitations: the campaign JSON records VM termination, but `VM_SHUTDOWN_REPORT.md` says the Linux result artifacts contain no shutdown event/time and no direct cloud confirmation. `AGENT_LEDGER.csv` has no worker rows. Campaign routing records `hydrogen_medium`; no evidence in this repository supports a “Hydrogen flash” designation.

## Closure artifacts

- `O6_COMPLEXITY_ANALYSIS_VI.md` — mathematical and empirical comparison of O0, O6 and variants.
- `PARETO_FRONTIER_VI.md` — runtime, peak RSS, validator status and workload-specific comparisons.
- `AGENT_UTILIZATION_REPORT.md` — routing metadata and utilization evidence limits.
- `MORNING_RESEARCH_REPORT_0600_VI.md` — 20-section scientific summary and recommendations.
- `SHA256SUMS` — regenerated for every file in this directory except the manifest itself; verified with `shasum -a 256 -c SHA256SUMS`.

The benchmark dossiers retain their original cohort provenance and outcomes. In particular, the A1/R4 `o19_o6prog` Linux row remains a `WORKER_ERROR` because the independent Stage 6 validator rejected the allocation evidence; it is not reported as a successful RA witness.

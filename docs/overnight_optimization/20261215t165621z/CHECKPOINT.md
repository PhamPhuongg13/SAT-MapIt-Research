# Overnight Campaign Checkpoint

- Campaign `20261215t165621z`, branch `agy/overnight-opt-20261215`, parent `8f6b67ea21f5126822092db3d26e23dd75e0a5ec`.
- State `COMPLETED_READY_FOR_MORNING_REVIEW`. CORR-01 closed with 0/270 archived V2 trials affected.
- Extended Linux cgra confirmation: 20/20 `PROVEN_FEASIBLE`, 20/20 `validator_ok=true`, including A1 register allocation. On scale_24 A1/R4, O0=16.393 s and O6=1.713 s at the same minimum II=9.
- O6 remains the strongest overall measured reference; O9 leads long_pres_16 Linux. Keep the decision open across workload and Pareto objectives. The O28 artifact has zero recorded counterexamples, but its pytest run is blocked by missing dependencies.
- Extended deliverables: [formulation comparison](FORMULATION_COMPARISON_VI.md), [certified search study](CERTIFIED_SEARCH_STUDY_VI.md), and [scientific discoveries](SCIENTIFIC_DISCOVERIES_VI.md).
- The campaign state records cgra as `TERMINATED`; the shutdown report documents the earlier evidence limit. See the [Vietnamese handoff](OVERNIGHT_START_HERE_VI.md) and [Linux confirmation JSON](raw/extended_cgra_confirm.json).
- The `sha` column in [RAW_EVIDENCE_INDEX.csv](RAW_EVIDENCE_INDEX.csv) stores file SHA-256 digests.

# Dàn ý bài báo nghiên cứu

1. **Tóm tắt:** câu hỏi, cohort 187 trial, kết quả feasibility/validation và hạn chế holdout.
2. **Động cơ:** kiểm tra tác động temporal prepass, dispatch và các portfolio skip-aware/adaptive so với O6.
3. **Phương pháp:** commit pin, input hashes, phase, variant, seed, repetition, budget và timeout; phân biệt five phases.
4. **Oracle và witness:** điều kiện `PROVEN_FEASIBLE`, independent validator, witness/validator SHA; status không kết luận là UNKNOWN/SEARCH_LIMIT.
5. **Đo lường:** wall time, PAR-2 cutoff 30s, censoring, four independent memory metrics.
6. **Kết quả thống kê:** phase/variant counts, matched groups, dispersion, completion và validation rate.
7. **Ablation:** temporal-only, temporal+O6, temporal+O6-Prog; bàn riêng về prepass và dispatch/fallback, giới hạn một lượt/cell.
8. **Portfolio:** so skip_aware/adaptive/O6 trên ablation và holdout; nêu cả kết quả âm/censored.
9. **Scalability:** chỉ hai workload 24-node và số lượng timeout.
10. **Provenance:** Original commit `82c30993b087fb1b836f7e5d485bcc6db04b6fe7`, VM manifest, execution and validator SHA.
11. **Threats to validity:** single-run cells, differing phases, timeout/censoring, 54 deferred rows, cgroup omission on holdout, failed regression suite.
12. **Tái lập và dữ liệu:** raw JSONL, CSV ledgers, generator script, SVG figures, SHA256SUMS.

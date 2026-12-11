# Research Documentation

Tài liệu theo dõi các bước kiểm chứng từ SAT formulation đến minimum II với finite registers.

## Stage 1 — Mathematical Correctness

- [Research report](01_mathematical_correctness/RESEARCH_REPORT.md)
- [Verified formulation](01_mathematical_correctness/VERIFIED_FORMULATION.md)
- [Closure report](01_mathematical_correctness/CLOSURE_REPORT.md)
- [Detailed audit evidence](01_mathematical_correctness/audit/)

Stage 1 kiểm định 18 numbered equations, ASAP/ALAP/MS/KMS construction trong fixed domain, Boolean encodings, temporal relations, connectivity và data preservation. Đính chính cuối cùng về Eq. (18) được bảo toàn trong research report và temporal audit.

## Stage 2 — Fixed-II Mapping Correctness

- [Research report](02_mapping_correctness/RESEARCH_REPORT.md)
- [Verified mapping specification](02_mapping_correctness/VERIFIED_MAPPING.md)
- [Closure report](02_mapping_correctness/CLOSURE_REPORT.md)
- [Detailed audit evidence](02_mapping_correctness/audit/)

Stage 2 kiểm định candidate-domain correctness, fixed-II existence completeness, SAT-to-mapping pipeline, decoding và independent validation. Full closure suite: 149/149 tests PASS.

## Stage 3 — Register Allocation

- [Research report](03_register_allocation/RESEARCH_REPORT.md)
- [Verified register allocation](03_register_allocation/VERIFIED_REGISTER_ALLOCATION.md)
- [Closure report](03_register_allocation/CLOSURE_REPORT.md)

## Stage 4 — Minimum II Correctness

**APPROVED** tại implementation checkpoint `004336d2bdc4ef18011577fa86837024e236ab54`. Independent Re-review chấm Research Report 92/100.

- [Research report](04_minimum_ii_correctness/RESEARCH_REPORT.md)
- [Verified specification](04_minimum_ii_correctness/VERIFIED_MINIMUM_II.md)
- [Code walkthrough](04_minimum_ii_correctness/CODE_WALKTHROUGH.md)
- [Final audit and evidence](04_minimum_ii_correctness/FINAL_AUDIT_REPORT.md)
- [Closure report](04_minimum_ii_correctness/CLOSURE_REPORT.md)
- [Supervisor Approval và kết quả Independent Re-review](04_minimum_ii_correctness/SUPERVISOR_APPROVAL.md)
- [Independent review response](04_minimum_ii_correctness/INDEPENDENT_REVIEW_RESPONSE.md)

## Shared documents

- [Paper notes](paper_notes.md)
- [Research roadmap](research_roadmap.md)

Execution logs và machine-readable results tiếp tục nằm trong `../results/`; source và tests không được nhân bản vào documentation tree.

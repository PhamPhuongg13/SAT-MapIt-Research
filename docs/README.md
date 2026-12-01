# Research Documentation

Tài liệu được tổ chức theo hai research stages đã nghiệm thu.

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

## Shared documents

- [Paper notes](paper_notes.md)
- [Research roadmap](research_roadmap.md)

Execution logs và machine-readable results tiếp tục nằm trong `../results/`; source và tests không được nhân bản vào documentation tree.

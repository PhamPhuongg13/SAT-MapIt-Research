# SAT-MapIt Mathematical Correctness Audit - Final Report

> Round 2 closure bổ sung và thay thế các open conclusions của Round 1 tại
> [`../CLOSURE_REPORT.md`](../CLOSURE_REPORT.md) và
> [`../VERIFIED_FORMULATION.md`](../VERIFIED_FORMULATION.md).

## Kết luận

Audit đã phân loại toàn bộ 18 numbered equations và ASAP/ALAP/MS/KMS, CNF encoders, temporal relation, connectivity, data preservation, constraint composition. Literal reading của paper không hoàn toàn đúng: Eq. (4), (5), (6), diễn giải Eq. (10), Eq. (17), và Eq. (18) có counterexample. Eq. (18) in ra có dạng forward nhưng Table 2/Eq. (3) dùng reverse labels. Official code tránh phần lớn lỗi hiển thị nhưng có divergence ở recurrence lower bound tổng quát và same-PE/full-period preservation. Reproduction cũng copy sai Eq. (18) vào reverse convention, và KMS domain không complete khi `II > schedule length`.

`src/cgra_verified.py` chứa các correction đã có proof; `src/cgra_original.py` và `src/cgra_corrected.py` được giữ nguyên.

## Equation audit matrix

| Equation | Paper | Official Code | Reproduction | Evidence | Correction | Status |
|---|---|---|---|---|---|---|
| (1) | SAT example; flattenable CNF | N/A | N/A | Boolean proof | None | PROVEN_CORRECT |
| (2) | Correct lower bound dưới assumptions | `ResII` đúng; `RecII` không tổng quát | Whole-cycle implementation added | Whole recurrence-cycle proof + self-loop tests | Sum latency/distance over each recurrence cycle | CORRECTED_AND_PROVEN |
| (3) | Correct literal definition | KMS occurrence × PE | Same tuple domain | Definition cross-check | None | PROVEN_CORRECT |
| (4) | `M(n)` bỏ nhiều AMO pairs | All `i<j` | Sequential counter | Two-true counterexample; projection tests | All unordered pairs/equivalent AMO | CORRECTED_AND_PROVEN |
| (5) | `V(n,m)` thiếu same-slot predicate | Groups `(cycle,PE)` | Same PE/cycle | Different-slot false rejection | Add same PE/cycle | CORRECTED_AND_PROVEN |
| (6) | `it_s != it_d` thiếu direction | Adjacent forward iterations | Original wrong; first correction đúng | Negative-delay counterexample; oracle | Reverse wrap: `it_s=it_d+1` | CORRECTED_AND_PROVEN |
| (7) | Correct 0/1/2 split; reflexivity unclear | Same PE + torus | Directed adjacency | Case tests | State same PE explicitly | PROVEN_CORRECT |
| (8) | KMS notation ambiguous | One OR per edge | One OR per edge | Composition proof + 64 mappings | Edge-indexed admissible pairs | CORRECTED_AND_PROVEN |
| (9) | Modulo-distance classification ambiguous at `II=1` | Uses modulo residue | Uses true delay in verified module | `II=1` gamma/self-loop tests | Classify by true delay | CORRECTED_AND_PROVEN |
| (10) | Correct residue, not always true wait | Explicit zero branch | Corrected V maps 0 to II | Same-cycle delay-II counterexample | Interpret 0 as II after temporal validation | CORRECTED_AND_PROVEN |
| (11) | Gamma pair OR | Inline | Tseitin terms | C1 uniqueness proof | None | PROVEN_CORRECT |
| (12) | Connectivity set; timing implicit | Timing filtered | Explicit temporal candidates/A/B | Oracle set equivalence | Define A/B over temporal candidate set | CORRECTED_AND_PROVEN |
| (13) | Correct alternatives OR | Inline | Term OR | Boolean proof | None | PROVEN_CORRECT |
| (14) | Correct register-oblivious same-PE | Omits same-PE at residue 0 | Allows distance !=1 | Source/semantic assignment | Keep same-PE; RA later | PROVEN_CORRECT |
| (15) | Correct same-PE subset | Inline | `f_n == 1` | Set equivalence | None | PROVEN_CORRECT |
| (16) | Correct no-overwriter formula | Empty-slot conditions | Tseitin negatives | De Morgan + Tseitin proof | None | PROVEN_CORRECT |
| (17) | Linear interval fails wrap | Wrap handled cross-PE | Original wrong; corrected modulo | Real-clock oracle, `II=1..6` | Modulo open interval; zero→II | CORRECTED_AND_PROVEN |
| (18) | Forward-shaped equation conflicts with reverse Table 2 labels | Correct forward temporal branch | Wrong in reverse reproduction | Running edge 7→3 + false accept/reject + oracle | Convention-specific general relation by d | CORRECTED_AND_PROVEN |

## Quantitative summary

- Numbered equations audited: **18**.
- Directly proven: **8**.
- Corrected and proven: **10**.
- Ambiguous displayed specification remaining in verified formulation: **0**.
- Paper formula/semantic statements with counterexample: **6**.
- Additional reproduction formula bug: **1** (Eq. (18)).
- Additional reproduction domain counterexample: **1** (KMS when `II > H`).
- Official code divergences: **2**.
- Tests executed: **114**; **114 PASS, 0 FAIL**.
- Fixed mappings differential-checked: **130**.

Không formula nào được đánh dấu `PROVEN_CORRECT` chỉ dựa trên tests.

## Reproducibility

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-audit.txt
.venv/bin/python -m pytest -vv
```

Evidence: `results/test_execution.log`, `results/audit_results.json`, `results/counterexamples.json`.

Paper audit copy là arXiv `2402.12834`; temporary PDF/PNG extraction không được commit.

## Git provenance

- Research base: `523978670e379bac5c2d11c19b45baa59aee53a8`.
- SAT-MapIt official: `82c30993b087fb1b836f7e5d485bcc6db04b6fe7`.
- SAT-MapIt-Lite: `65f042e4f1e8cf488b366cbc58a5daeea9a308f4`.
- Branch: `research/mathematical-correctness-audit`.
- Không merge vào `main`.

## Assumptions và limitations

- Verified core là unit-latency và dùng dependency delay trong `[1,II]`.
- MS/KMS global completeness chưa được chứng minh; reproduction có counterexample.
- Zeta1 là register-oblivious; finite register allocation ngoài scope.
- Routing multi-hop, heterogeneous PEs, branch restrictions, SAT performance và minimum-II search ngoài scope.
- Exhaustive finite tests bổ trợ, không thay proof.

## Checkpoints

Round 1 commit gồm 19 files. Round 2 bổ sung closure/formulation documents, reproducibility requirements và extended tests. `.venv`, caches, credentials, official checkout và paper PDF không thuộc repository checkpoint.

## Final status

**Mathematical Correctness Audit Round 2 closure hoàn thành trong phạm vi đã nêu.** Mọi numbered equation đã được phân loại; unresolved modeling limitations được ghi rõ. Không chuyển sang Optimization.

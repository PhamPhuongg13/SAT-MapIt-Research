# SAT-MapIt Stage 2 — Fixed-II Mapping Correctness Audit

> Audit snapshot tại thời điểm Stage 2 implementation hoàn tất. Bản tổng hợp
> đã nghiệm thu nằm trong [Stage 2 research report](../RESEARCH_REPORT.md) và
> [closure report](../CLOSURE_REPORT.md).

## Executive conclusion

Fixed-domain Boolean formulation của Stage 1 vẫn sound và complete trong scope đã khóa. Tuy nhiên, critical-path MS/KMS không globally existence-complete: có fixed `II` feasible mapping nhưng original, verified Stage 1 và official KMS đều trả UNSAT vì không sinh đủ time candidates. Counterexample 5 nodes/3 PEs/`II=2` đã được chạy thực tế.

Stage 2 sửa candidate-domain bằng một sufficient finite horizon có proof. Mapper mới build CNF tại đúng một `II`, decode chỉ mapping literals và validate witness bằng absolute-time oracle độc lập. Trong model unit-latency, direct-connectivity, true-delay `[1,II]`, register-oblivious, corrected mapper được chứng minh sound và existence-complete.

## Component audit matrix

| Component | Paper | Official Code | Reproduction | Counterexample | Correction | Status |
|---|---|---|---|---|---|---|
| Paper folding/Table 2 | Reverse, phase `H` | Forward indexing | Reverse indexing | Không | Convention-specific inverse fold | PROVEN_CORRECT |
| Eq. (18) | Forward-shaped equation conflicts with reverse example | Forward temporal branch consistent | Old reverse branch wrong | Running edge 7→3 | General convention-specific relation | CORRECTED_AND_PROVEN |
| ASAP | Described informally | LLVM-phi traversal | Zero-distance DAG topo | Zero-distance cycles outside domain | Explicit DAG semantics | PROVEN_CORRECT |
| ALAP/MS | Critical-path deadline | Critical-path deadline | Caller deadline | Infeasible/too-short deadline | Separate deadline completeness from global completeness | PROVEN_CORRECT within deadline |
| `II>H` KMS | Not explicit | Slack duplication present | Stage 1 corrected | Stage 1 issue closed | Extended MS interval | CORRECTED_AND_PROVEN |
| KMS global existence | “superset” prose | Critical-path domain | Critical-path domain | 5-node star | Proven sufficient horizon | CORRECTED_AND_PROVEN only in Stage 2 |
| Mapping literals/C1/C2/C3 | Stage 1 issues documented | Back-edge preservation issue retained | Stage 1 verified | Prior official false UNSAT | Reuse verified formulation | PROVEN_CORRECT in fixed domain |
| Fixed-II solve | Method embedded in II loop | No public isolated API | Component encoders | Adapter required | `solve_fixed_ii` | CORRECTED_AND_PROVEN |
| Decode | Forward `it·II+c` | Parses every true named mapping literal | No complete mapper | Aux/duplicate risk tested | Project by `var_info`, inverse fold | PROVEN_CORRECT |
| Independent validation | Không có | RA is separate, out of scope | Stage 1 fixed-domain oracle | — | Absolute-time validator | TESTED_ONLY as executable oracle |
| Finite registers/RA | Separate phase | Implemented separately | Không | — | Không sửa | OUT_OF_SCOPE |

## Direct answers

1. **Paper sai/thiếu ở đâu?** Claim KMS là superset của all possible mappings không có horizon condition và sai nếu dùng critical-path MS cho global fixed-II existence. Printed Eq. (18) cũng không nhất quán với reverse labels của Table 2/running example.
2. **Official code sai ở đâu?** Ngoài back-edge issue Stage 1, Stage 2 xác nhận schedule construction dùng critical-path horizon nên false UNSAT trên counterexample. Direct official pipeline adapter gọi schedule construction và constraints, không thay logic tác giả. Constraint engine nhận extended domain, vì vậy divergence nằm ở candidate generation. Generic cyclic ASAP/ALAP còn phụ thuộc LLVM-phi assumptions.
3. **Reproduction sai ở đâu?** Original và Stage 1 verified cùng giới hạn critical-path horizon khi `II≤H`; correction `II>H` không giải quyết resource-induced extension ở `II=H`.
4. **Đã sửa gì?** Sufficient finite horizon, complete time domain, fixed-II solver, safe decoder và independent validator.
5. **Chưa đủ bằng chứng gì?** Correctness khi bỏ delay upper bound, multi-cycle latency, finite registers, routing, operation restrictions và arbitrary official input conventions.
6. **Mapper sound/complete ở đâu?** Sound và existence-complete trong fixed-II, unit-latency, homogeneous unit-capacity, direct directed connectivity/same-PE storage, delay `[1,II]`, register-oblivious model.
7. **KMS global completeness đã chứng minh chưa?** Original/paper critical-path KMS: không, đã có counterexample. Corrected Stage 2 finite domain: có, theo componentwise-translation theorem.

## Counterexample summary

`A→B,C,D,E`, 3 PEs, `II=2`. `H=2` đặt cả bốn consumers ở cycle 1 và thiếu resource slot. Horizon 3 có witness `{A:(0,0), B:(1,1), C:(2,1), D:(1,2), E:(2,2)}`. Expected TRUE_SAT; original/verified/official restricted result UNSAT → **FALSE_UNSAT**, classification: `PAPER_UNPROVEN_CLAIM`, `OFFICIAL_IMPLEMENTATION_ISSUE` (candidate construction), `REPRODUCTION_ISSUE`.

## Execution results

- Tests: **149 PASS, 0 FAIL, 0 SKIP** với pinned official và Lite checkouts.
- Stage 1 regression: **114/114 PASS**.
- Stage 2 + closure additions: **35/35 PASS** ngoài 114-test checkpoint.
- Fixed mappings: 130 prior + 216 new fixed assignments.
- Result files: `results/mapping_audit_results.json`, `results/mapping_counterexamples.json`, `results/mapping_test_execution.log`.

## Reproduce from clean checkout

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-audit.txt
git clone https://github.com/CristianTirelli/SAT-MapIt.git /tmp/sat-mapit-official
git -C /tmp/sat-mapit-official checkout --detach 82c30993b087fb1b836f7e5d485bcc6db04b6fe7
git clone https://github.com/CristianTirelli/SAT-MapIt-Lite.git /tmp/sat-mapit-lite
git -C /tmp/sat-mapit-lite checkout --detach 65f042e4f1e8cf488b366cbc58a5daeea9a308f4
SAT_MAPIT_OFFICIAL_DIR=/tmp/sat-mapit-official \
SAT_MAPIT_LITE_DIR=/tmp/sat-mapit-lite \
.venv/bin/python -m pytest -q
```

## Files created

- `src/cgra_fixed_ii_verified.py`
- `src/fixed_ii_reference.py`
- 5 requested Stage 2 test modules
- 7 detailed documents trong `docs/02_mapping_correctness/audit/`
- 3 result artifacts trong `results/`

Baselines `cgra_original.py`, `cgra_corrected.py`, `cgra_verified.py` không thay đổi. Không merge main, không RA/minimum-II/optimization.

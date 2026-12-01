# Fixed-II Mapping Correctness Audit — Kế hoạch và checkpoint

## Provenance

- Checkpoint khởi đầu: `aadebbaf61fdd4b3af3cb1aab255a6eb746619cf`.
- Stage 1 reviewed audit: `5b83356943e2c19197e21fa1a59499b9ea36d81f`.
- Official SAT-MapIt: `82c30993b087fb1b836f7e5d485bcc6db04b6fe7`.
- Official SAT-MapIt-Lite: `65f042e4f1e8cf488b366cbc58a5daeea9a308f4`.
- Branch: `research/fixed-ii-mapping-correctness`.
- Paper: Tirelli et al., JETC 20(3), Article 8, DOI `10.1145/3663675`.

## Scope khóa

Fixed `II`, unit latency, homogeneous unit-capacity PEs, non-negative iteration distance, true delay trong `[1, II]`, direct directed connectivity hoặc same-PE storage, register-oblivious. Không minimum-II search, RA, routing, pruning, symmetry breaking hay optimization.

## Quy trình đã thực hiện

1. Đọc trực quan PDF pages 6–12 (printed pages 8:6–8:12), gồm Figures 2–4 và Tables 1–2.
2. Đối chiếu official/Lite source tại pinned commits.
3. Reproduce running example và paper assignment.
4. Audit ASAP, ALAP, MS và critical-path horizon.
5. Xây independent absolute-time validator/oracle.
6. Reproduce mandatory horizon counterexample trên original, verified, official và oracle.
7. Chứng minh sufficient finite horizon và triển khai fixed-II mapper mới.
8. Differential-check fixed assignments, SAT/UNSAT pipeline và decoding.
9. Chạy Stage 1 regression cùng toàn bộ Stage 2 tests.

## Checkpoint cuối

| Hạng mục | Trạng thái |
|---|---|
| Task A — paper mapping example | PROVEN_CORRECT trong extracted model |
| Printed Eq. (18) với Table 2 labels | COUNTEREXAMPLE_FOUND |
| Task B — ASAP/ALAP/MS | PROVEN_CORRECT cho zero-distance DAG và deadline đã cho |
| Original critical-path horizon | COUNTEREXAMPLE_FOUND |
| Paper KMS global-superset claim | PAPER_UNPROVEN_CLAIM + counterexample theo formalized semantics |
| Corrected finite candidate domain | CORRECTED_AND_PROVEN |
| Independent validator/oracle | IMPLEMENTED_AND_TESTED |
| Fixed-II CNF → solve → decode → validate | CORRECTED_AND_PROVEN trong stated scope |
| Official fixed-II restricted-domain reproduction | FALSE_UNSAT reproduced |
| Full closure regression | 149/149 PASS |

Không thay đổi `src/cgra_original.py`, `src/cgra_corrected.py`, `src/cgra_verified.py`.

# Mapping differential verification

## Assumption normalization

| Dimension | Audit value |
|---|---|
| II | fixed per test |
| Latency | unit |
| PE capacity | one op per `(PE,cycle)` |
| Connectivity | directed; same PE always admissible |
| Dependency distance | non-negative integer |
| True delay | `[1,II]` |
| Storage | register-oblivious same-PE; preserved cross-PE output |
| Routing | direct only |
| Horizon | reported per system |

Official `3×1` adapter uses official topology and calls generation/constraints for exactly one `II`; it does not call the automatic II loop. Extra official topology links are recorded, so only resource-domain divergence is compared.

## Results matrix

| Case | Paper | Official | Lite | Original | Stage 1 verified | Stage 2 | Oracle |
|---|---|---|---|---|---|---|---|
| Running example | valid | convention differs | convention differs | valid reverse fold | valid | valid | TRUE_SAT |
| Star, critical `H=2` | KMS prose suggests coverage | FALSE_UNSAT | same restricted KMS | FALSE_UNSAT | FALSE_UNSAT | TRUE_SAT | TRUE_SAT at `H=3` |
| Official back-edge case | Eq. (17) cyclic issue | FALSE_UNSAT | not rerun | fixed-domain paper issue | corrected | corrected | TRUE_SAT |
| Resource impossible: 3 nodes, 1 PE, `II=2` | UNSAT | comparable constraints | comparable constraints | UNSAT | UNSAT | TRUE_UNSAT | TRUE_UNSAT |
| Directed invalid fixed mapping | requires direction assumption | mesh differs | mesh differs | rejected | rejected | rejected | TRUE_UNSAT |

`INCOMPARABLE_ASSUMPTIONS` được dùng khi official branch/SEL restrictions, operation support hoặc topology khác làm input không còn giống nhau. Không yêu cầu SAT mappings giống nhau; mỗi witness được validate riêng.

## Coverage thực thi

- 114 Stage 1 tests được giữ nguyên.
- 29 Stage 2 tests mới.
- 130 Stage 1 fixed-domain assignments.
- 216 Stage 2 absolute-time fixed assignments, CNF-vs-oracle hai chiều.
- II=1, multiple folded iterations, ordinary/back edges, wrap-around, full-period delay, self-loop, fan-in/fan-out, directed connectivity, valid/invalid mappings.
- Official pinned fixed-II adapter: restricted UNSAT, extended SAT.
- Lite pinned KMS construction: restricted domain reproduced.

Tổng: **143/143 PASS**, không skip khi cả hai pinned checkout environment variables được đặt.

## Source provenance

- Official `mapper/mapper.py:84-224`, `229-523`, `528-707`, `752-780`.
- Lite `Mapper/Mapper.py:82-241`, `245-461`, `463+`.
- Reproduction baselines giữ nguyên.
- Stage 2: `src/cgra_fixed_ii_verified.py`, `src/fixed_ii_reference.py`.

Không có runtime benchmark; test duration chỉ là execution evidence, không là performance result.

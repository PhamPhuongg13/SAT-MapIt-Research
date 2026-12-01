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

Official `3×1` adapter chỉ cung cấp DFG objects theo interface của tác giả. Test gọi trực tiếp official `generateASAP → generateALAP → generateMS → generateKMS → addConstraint1/2/3` tại đúng `II=2`; nó không gọi automatic II loop. Extra official topology links được ghi nhận, nên resource-domain divergence vẫn comparable.

## Results matrix

| Case | Paper | Official | Lite | Original | Stage 1 verified | Stage 2 | Oracle |
|---|---|---|---|---|---|---|---|
| Running example | valid | convention differs | convention differs | valid reverse fold | valid | valid | TRUE_SAT |
| Star, critical `H=2` | KMS prose suggests coverage | Full schedule-to-constraints adapter: FALSE_UNSAT | KMS construction only: restricted domain | FALSE_UNSAT | FALSE_UNSAT | TRUE_SAT | TRUE_SAT at `H=3` |
| Official back-edge case | Eq. (17) cyclic issue | FALSE_UNSAT | not rerun | fixed-domain paper issue | corrected | corrected | TRUE_SAT |
| Resource impossible: 3 nodes, 1 PE, `II=2` | UNSAT | comparable constraints | comparable constraints | UNSAT | UNSAT | TRUE_UNSAT | TRUE_UNSAT |
| Directed invalid fixed mapping | requires direction assumption | mesh differs | mesh differs | rejected | rejected | rejected | TRUE_UNSAT |

`INCOMPARABLE_ASSUMPTIONS` được dùng khi official branch/SEL restrictions, operation support hoặc topology khác làm input không còn giống nhau. Không yêu cầu SAT mappings giống nhau; mỗi witness được validate riêng.

## Coverage thực thi

- 114 Stage 1 tests được giữ nguyên.
- 35 Stage 2/closure tests ngoài 114-test formula checkpoint.
- 130 Stage 1 fixed-domain assignments.
- 216 Stage 2 absolute-time fixed assignments, CNF-vs-oracle hai chiều.
- II=1, multiple folded iterations, ordinary/back edges, wrap-around, full-period delay, self-loop, fan-in/fan-out, directed connectivity, valid/invalid mappings.
- Official pinned fixed-II adapter: official schedule construction tự sinh `H=2`, restricted MS/KMS và constraints trả UNSAT; oracle `H=3` và corrected mapper trả SAT.
- Lite pinned evidence chỉ chạy `generateKMS` trên supplied MS; không phải full Lite SAT pipeline.

Tổng closure: **149/149 PASS**, không skip khi cả hai pinned checkout environment variables được đặt.

## Source provenance

- Official `mapper/mapper.py:84-224`, `229-523`, `528-707`, `752-780`.
- Lite `Mapper/Mapper.py:82-241`, `245-461`, `463+`.
- Reproduction baselines giữ nguyên.
- Stage 2: `src/cgra_fixed_ii_verified.py`, `src/fixed_ii_reference.py`.

Không có runtime benchmark; test duration chỉ là execution evidence, không là performance result.

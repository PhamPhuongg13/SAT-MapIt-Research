# Independent scientific review — Stage 5 (Controlled Comparative Evaluation)

**Ngày:** 2026-12-14. **Reviewer:** ChatGPT, independent artifact review (không phải AGY/Codex author).  
**Commit được kiểm tra:** `8a6b2ea3bb84e8cd7945b83a0b535feeadadfa83`. **Stage 4 baseline:** `120fe154d80eab7caf987bde697bdff957aae1ff`.  
**Verdict: CHANGES_REQUIRED — chưa nghiệm thu claim Full-RA superiority để công bố.** Điểm kiểm toán tạm thời **67/100** theo rubric R1–R8, 2 HIGH, 3 MEDIUM, 0 CRITICAL đã xác định; không phải điểm đánh giá cuối sau kiểm thử VM. Các dữ liệu thực nghiệm gốc được giữ nguyên.

## 1. Tóm tắt dành cho Research Owner

Dữ liệu benchmark không bị bác bỏ. Cả 6 bộ dữ liệu thực sự xuất hiện ở hai repository chính chủ. 145 lượt được ghi nhận chạy, 139 MAPPED, 6 OOM, 70 lượt chưa chạy. Toàn bộ 9 checksum của bộ sản phẩm khớp khi tính lại từ bytes lấy trực tiếp từ GitHub.

Phát hiện quan trọng nhất: Research đạt II=3 và Original đạt II=4 trên bit-count1 là số liệu thực tế được lưu. Nhưng Research giải mô hình trừu tượng không áp đầy đủ các ràng buộc điều khiển/ISA của Original. Original bỏ II=3 vì không mã hóa được cạnh 4→5 trong KMS/C3, **trước khi gọi SAT solver**, không phải do register allocation. Cả 6 nghiệm Research của bit-count1 đặt lệnh branch ở cycle 1, trong khi Original yêu cầu cycle II−1=2. Vì vậy chưa đủ chứng cứ kết luận cải thiện 25% II trên cùng kiến trúc vật lý hoặc do cơ chế retry RA. Cần giữ observation, thu hẹp claim và kiểm thử đối chứng.

## 2. Phạm vi và phương pháp

- Đọc qua GitHub API tại SHA cố định; không sử dụng điểm APPROVED cũ thay cho tự kiểm tra.
- So sánh 42 cặp role files ở upstream Original và Lite bằng Git blob SHA, nội dung UTF-8 và số bản ghi; tính lại SHA-256 riêng cho đủ 7 file bit-count1.
- Tự tính SHA-256 bằng implementation JS với test vector abc và giải mã base64 của 9 sản phẩm đã commit; không chỉ đọc checksum được công bố.
- Parse toàn bộ 215 JSONL records, đếm trạng thái, unique run/manifest, kiểm tra khoảng thời gian thực thi và VM/dependency environment hash.
- Đọc cả 12 witness bit-count1 Full-RA; checker JS độc lập kiểm tra node coverage, PE/cycle bounds, modulo slot collision, mọi edge delay, torus adjacency, output-preservation, và folded mapping nếu có. Không gọi validator của AGY cho phép kiểm tra này.
- Đọc code upstream, adapter, validator, core Research và các log gốc trọng tâm. Kiểm tra blob identity của 6 source modules với Stage 4.
- **Chưa làm:** SSH/VM rerun, đầy đủ 139 witness replay, thực thi validator Python với adversarial fixtures, chạy pytest, hardware/ISA simulation, render và kiểm tra từng sheet Excel, độc lập xác minh cgroup telemetry từng trial hoặc tất cả 42 SHA-256. Các yêu cầu đó được ghi riêng, không gán PASS. Không có quyền thực thi VM qua connector GitHub; đây là audit dựa trên artifact, không phải measurement mới.

## 3. R1 — Provenance (13/15)

Original commit [4c2b0945](https://github.com/CristianTirelli/SAT-MapIt/tree/4c2b09452f6cfccd708449da9a2630a39fd32833), Lite commit [65f042e4](https://github.com/CristianTirelli/SAT-MapIt-Lite/tree/65f042e4f1e8cf488b366cbc58a5daeea9a308f4). Role order: nodes, edges, liveinnodes, liveoutnodes, livein_edges, liveout_edges, constants. Candidate [manifest](https://github.com/PhamPhuongg13/SAT-MapIt-Research/blob/8a6b2ea3bb84e8cd7945b83a0b535feeadadfa83/docs/overnight/g3/original_ra_candidate.json).

| DFG | N/E | role record counts | matching content/blob pairs | independently recomputed SHA256 on both |
|---|---:|---|---:|---:|
| bit-count1 | 6/7 | 6,7,2,1,2,1,3 | 7/7 | 7/7 |
| reverse-bits1 | 9/10 | 9,10,2,1,2,1,6 | 7/7 | not independently rehashed |
| stringsearch1 | 15/17 | 15,17,6,1,6,1,6 | 7/7 | not independently rehashed |
| gsm1 | 14/20 | 14,20,4,1,4,1,6 | 7/7 | not independently rehashed |
| sha-transform1 | 25/29 | 25,29,2,0,6,0,11 | 7/7 | not independently rehashed |
| sha11 | 25/33 | 25,33,2,5,2,5,14 | 7/7 | not independently rehashed |

Independent SHA-256 values bit-count1: nodes `49517485a09f76314dcaf04f3cc1f9e610b577d51a8f91d08a1fc66c70e81052`, edges `932b77df6737c578af8065837a2fa251fdae5bae75ed4aa44cc6db36a20a5389`, liveinnodes `fb8fb6e085176b1ea1582f5bfec5f37db665a13c165e5683d07ed3d9e1b85db4`, liveoutnodes `084c799cd551dd1d8d5c5f9a5d593b2e931f5e36122ee5c793c1d08a19839cc0`, livein_edges `8eac64a97c2600e9814c3599455470ecb1effcd80fca418ea622e59d86967e1f`, liveout_edges `22e41b851ff9f34845b919679482c80d531c038d1fdcbc7688861cc1efe96c65`, constants `ef3b43ed55f0635f29229eb6925e827f0b42e240dcda69b4f903eea7022b916d`. All matched candidate pins on both upstream commits. Example exact sources: [nodes](https://github.com/CristianTirelli/SAT-MapIt/blob/4c2b09452f6cfccd708449da9a2630a39fd32833/benchmarks/BitCount/bit_count1_nodes), [edges](https://github.com/CristianTirelli/SAT-MapIt/blob/4c2b09452f6cfccd708449da9a2630a39fd32833/benchmarks/BitCount/bit_count1_edges), [livein](https://github.com/CristianTirelli/SAT-MapIt/blob/4c2b09452f6cfccd708449da9a2630a39fd32833/benchmarks/BitCount/bit_count1_livein_edges), [liveout](https://github.com/CristianTirelli/SAT-MapIt/blob/4c2b09452f6cfccd708449da9a2630a39fd32833/benchmarks/BitCount/bit_count1_liveout_edges), [constants](https://github.com/CristianTirelli/SAT-MapIt/blob/4c2b09452f6cfccd708449da9a2630a39fd32833/benchmarks/BitCount/bit_count1_constants).

Remaining provenance: independent artifact identity supports public official DFG evaluation; **not** exact historical DATE input. Exclusion isqrt321 duplicate edge is documented but not independently rechecked. Preserve DATE BLOCKED and PathSeeker/RAMP limitations.

## 4. R2 — Authentic baseline (12/15)

[Original main.py L5–27, L57–86](https://github.com/CristianTirelli/SAT-MapIt/blob/4c2b09452f6cfccd708449da9a2630a39fd32833/Mapper/main.py#L57-L86) calls parse 7 roles, findMapping, generateInstructions, generateMapping, printAssembly. [Adapter L12–80](https://github.com/PhamPhuongg13/SAT-MapIt-Research/blob/8a6b2ea3bb84e8cd7945b83a0b535feeadadfa83/docs/overnight/g3/map_original_ra.py#L12-L80) follows that order with 4×4 and explicit registers, and writes UNKNOWN before RA/assembly to prevent silent exit(0) being counted as mapped. Good. [Original generateMapping L1107–1135](https://github.com/CristianTirelli/SAT-MapIt/blob/4c2b09452f6cfccd708449da9a2630a39fd32833/Mapper/mapper.py#L1107-L1135) runs author allocator and init/fini.

**M-01 (MEDIUM): upstream solver state leakage on C3 construction failure.** [mapper.py L568–571](https://github.com/CristianTirelli/SAT-MapIt/blob/4c2b09452f6cfccd708449da9a2630a39fd32833/Mapper/mapper.py#L568-L571) increments II and continues without reset; [L612–614](https://github.com/CristianTirelli/SAT-MapIt/blob/4c2b09452f6cfccd708449da9a2630a39fd32833/Mapper/mapper.py#L612-L614) resets only after solver non-SAT; [L346–351](https://github.com/CristianTirelli/SAT-MapIt/blob/4c2b09452f6cfccd708449da9a2630a39fd32833/Mapper/mapper.py#L346-L351) adds clauses before a later dependency can fail. Thus stale constraints can survive across II. This is source-confirmed control flow, not an observed wrong returned witness. Keep native baseline unmodified; record defect, instrument clean per-II reset diagnostic on a separately labelled version; check whether returned results change. Never silently patch historical baseline or discard its results.

## 5. R3 — Fairness and root cause (8/20)

### H-01 (HIGH): Full-RA comparison is not equivalent on the headline result

**Direct code evidence:**

1. [Original addConstraint3 L285–290](https://github.com/CristianTirelli/SAT-MapIt/blob/4c2b09452f6cfccd708449da9a2630a39fd32833/Mapper/mapper.py#L285-L290): if destination name in BRs and cd != II−1, continue. The branch is explicitly required at the last kernel cycle.
2. [Original bit-count1 node list](https://github.com/CristianTirelli/SAT-MapIt/blob/4c2b09452f6cfccd708449da9a2630a39fd32833/benchmarks/BitCount/bit_count1_nodes) identifies node 5 as beq. [Core edges](https://github.com/CristianTirelli/SAT-MapIt/blob/4c2b09452f6cfccd708449da9a2630a39fd32833/benchmarks/BitCount/bit_count1_edges) include 4→5. [Live-in edges](https://github.com/CristianTirelli/SAT-MapIt/blob/4c2b09452f6cfccd708449da9a2630a39fd32833/benchmarks/BitCount/bit_count1_livein_edges) include 20→5, [live-out edges](https://github.com/CristianTirelli/SAT-MapIt/blob/4c2b09452f6cfccd708449da9a2630a39fd32833/benchmarks/BitCount/bit_count1_liveout_edges) include 2→42.
3. [Research adapter L95–124](https://github.com/PhamPhuongg13/SAT-MapIt-Research/blob/8a6b2ea3bb84e8cd7945b83a0b535feeadadfa83/docs/overnight/g3/map_original_ra.py#L95-L124) calls solve_minimum_ii on nodes, edges, connections, register count. [load_ra_problem L52–78](https://github.com/PhamPhuongg13/SAT-MapIt-Research/blob/8a6b2ea3bb84e8cd7945b83a0b535feeadadfa83/docs/overnight/g3/check_ra_witness.py#L52-L78) authenticates all role files but returns only core node IDs and (u,v,d) edges; no opcode, control-flow or live-in/out/constant semantics passed. [Research HardwareSpec L3–12](https://github.com/PhamPhuongg13/SAT-MapIt-Research/blob/8a6b2ea3bb84e8cd7945b83a0b535feeadadfa83/src/register_allocator_verified.py#L3-L12) explicitly separates M_abstract (always writes ROUT and optionally IR) from physical single-destination ISA. Matching R does not bridge these semantics. The contract itself [L15–24](https://github.com/PhamPhuongg13/SAT-MapIt-Research/blob/8a6b2ea3bb84e8cd7945b83a0b535feeadadfa83/docs/overnight/g3/ORIGINAL_RA_COMPARISON_CONTRACT.md#L15-L24) discloses scope differences; disclosure does not establish model equivalence.
4. [Original R4 r01 stdout](https://github.com/PhamPhuongg13/SAT-MapIt-Research/blob/8a6b2ea3bb84e8cd7945b83a0b535feeadadfa83/docs/overnight/results/raw/q-034a13a78cd6af8397bd58961f84143eef4c9163679caf2d657ee43fd3d561f3/prod_ra1-bit-count1-original-R4-r01/stdout.log): REC 3; RES 1; II: 3; KMS cycle 2 contains node 4 but not node 5; C3 prints “No constraint for this dep. Need to check”, “4 5”, “Can't encode all the dependency - II too small”; then II: 4 and SAT. The branch occurs in cycle 0 at II=3 in KMS candidate list, not last cycle 2. **There was no solver UNSAT proof at II=3 and no RA failure at II=3.** [findMapping L459–623](https://github.com/CristianTirelli/SAT-MapIt/blob/4c2b09452f6cfccd708449da9a2630a39fd32833/Mapper/mapper.py#L459-L623) proves the early transition precedes solver check.
5. [Research R4 r01 witness](https://github.com/PhamPhuongg13/SAT-MapIt-Research/blob/8a6b2ea3bb84e8cd7945b83a0b535feeadadfa83/docs/overnight/results/raw/q-034a13a78cd6af8397bd58961f84143eef4c9163679caf2d657ee43fd3d561f3/prod_ra1-bit-count1-research-R4-r01/placement-witness.json): node 5 at PE0, t=4, cycle=1 (II=3). All 6 Research Full-RA witnesses are similarly cycle=1, while all 6 Original witnesses are cycle=3 at II=4. **As recorded, Research does not satisfy Original's branch-last condition.** A global phase shift may satisfy branch-last alone; it is NOT proof of end-to-end equivalence, and absence of current validation is not proof that no physical II=3 mapping exists.
6. [JSONL](https://github.com/PhamPhuongg13/SAT-MapIt-Research/blob/8a6b2ea3bb84e8cd7945b83a0b535feeadadfa83/docs/overnight/results/raw_trials.jsonl): all 6 Research trials have examined_ii=[3], mappings_tested=1, mappings_blocked=0; no retry evidence. Thus the 25% observed difference cannot be attributed to retry after RA failure.

### Independent calculation: why II≥3 in the abstract model

Directed recurrence 0→3→4→0 has three unit-latency edges and total iteration distance 1. Adding t3−t0≥1, t4−t3≥1, t0+II−t4≥1 gives II≥3. Research's recorded II=3 placement passes the independent abstract checks (below). This is a tight lower bound **for that model**, not proof for full physical ISA. Neither Research nor Original has an independently established common physical II=3 witness in this review.

**Required resolution:** split labels into “abstract II with RA” vs “original native post-RA II”; retain numerical observation but mark cross-model superiority provisional. Build shared physical model, prove or independently validate equivalence (branch/control-flow, operand selection, ROUT and internal register writes, routing, live-in/out, constants, prologue/epilogue, executable assembly semantics). Run constrained Research II=3 and validate/replay it under native author constraints, or compare common abstract formulation for both. If no physical proof, publish observation only. Do not invent proof from equal DFG bytes.

## 6. R4 — Witness and correctness (9/15)

I implemented an independent JS checker and evaluated every Full-RA bit-count1 witness. It checks exact 6 node inventory, no duplicate nodes, 0≤PE<16, t≥0, cycle=t mod II, unique (PE,cycle), 7 unit-latency edges with delay=t_v+d·II−t_u in [1,II], toroidal Manhattan adjacency/same PE, no overwrite of source output during strict intermediate cycles on cross-PE edges, and consistency of folded Research mapping with horizon. See the companion replay script for reproducibility on local Git checkout.

| Method | R | checked | abstract placement PASS | branch-last PASS | folded PASS |
|---|---:|---:|---:|---:|---:|
| Original | 4 | 3 | 3 | 3 | n/a |
| Original | 10 | 3 | 3 | 3 | n/a |
| Research | 4 | 3 | 3 | 0 | 3 |
| Research | 10 | 3 | 3 | 0 | 3 |

First Research witness at R4 (same as R10 r01): n0=(PE0,t0), n1=(PE9,t9), n2=(PE13,t11), n3=(PE1,t1), n4=(PE0,t2), n5=(PE0,t4). For edges in upstream file order, delays are [2,1,2,1,1,2,1]. These values are independently computable, not raw solver assertions. **No independent physical register allocation or executable-code replay performed.**

**H-02 (HIGH): witness acceptance is weaker than executable Full-RA validation.** [check_ra_witness.py L106–133](https://github.com/PhamPhuongg13/SAT-MapIt-Research/blob/8a6b2ea3bb84e8cd7945b83a0b535feeadadfa83/docs/overnight/g3/check_ra_witness.py#L106-L133) only checks success flags, instruction coordinates, register type, ranges of integers and strings matching R followed by digits. An arbitrary string such as INVALID_REGISTER_TOKEN is accepted by the string branch; it also does not validate operand producers, live intervals, physical interference or textual assembly. On Research [L134–162](https://github.com/PhamPhuongg13/SAT-MapIt-Research/blob/8a6b2ea3bb84e8cd7945b83a0b535feeadadfa83/docs/overnight/g3/check_ra_witness.py#L134-L162) reuses register_allocation from Research core, not a distinct physical oracle; final status is VALID_PRE_RA_WITNESS in both branches. This is an explicit source-level counterexample to claiming a full physical validator, not proof the original output is incorrect. Proposed executable adversarial fixture: load genuine Original bit-count1 witness, replace all 4 register entries of every instruction with INVALID_REGISTER_TOKEN (coordinates unchanged), call check_ra_witness(problem, bad, 50, 4, "original", root). Current code should accept; VM/local execution needed to confirm. Add fail-closed whitelist, opcode-aware roles, liveness/interference checker, assembly/witness agreement, separate validation scope. Research allocator correctness should be evaluated with an independent tiny exhaustive physical oracle.

## 7. R5 — Execution environment (8/10)

Independent JSONL check: 215 unique run IDs, 145 unique executed manifest paths; sort 145 records by started_utc and compare adjacent intervals: zero timestamp overlaps. VM identity exactly cgra and environment hash exactly badbe6a9bedb0a7c3ac0effa50119a7b55c20437fb921c67f871052f5d6467b9 across executed records. Timeouts present: 4000, 600, 300 seconds. This supports serial execution and one recorded environment, not independent live VM inspection. Do not pool timeouts for completion rates without showing protocol differences.

Six important source modules have identical Git blob SHA at Stage 4 and reviewed SHA:

| File | blob |
|---|---|
| cgra_min_ii_verified.py | 9b4f7241b846fa0636decaff9342cf61669aa003 |
| fixed_ii_reference.py | 333c6fe8e203383342bbdfeddbb483e475933591 |
| cgra_corrected.py | f258109239a8373038a88f7b6673ed58e3df873b |
| register_allocator_verified.py | 3fcad52628bb975253bde7eaf181a3cb273da82f |
| minimum_ii_domain.py | 860c07b77ec83d2b8c56a44533e37e8be3a1bfd3 |
| cgra_fixed_ii_verified.py | c8dcd9987090390eb7ffefc4627236dbda403896 |

Full compare endpoint limited to 300 returned paths; do not claim entire src/tests tree independently certified from this alone. Need git diff --exit-code on actual checkout, pytest, exact cgroup manifests including OOM records and validation exits, run isolation proof.

## 8. R6 — Data and workbook integrity (8/10)

[Ledger](https://github.com/PhamPhuongg13/SAT-MapIt-Research/blob/8a6b2ea3bb84e8cd7945b83a0b535feeadadfa83/docs/overnight/results/raw_trials.jsonl) independently parsed:

| Cohort / tool | MAPPED | OOM | NOT_RUN |
|---|---:|---:|---:|
| pilot Lite | 2 | 0 | 0 |
| pilot Research | 1 | 1 | 0 |
| production pre-RA Lite | 48 | 0 | 31 |
| production pre-RA Research | 46 | 1 | 32 |
| production full-RA Original | 24 | 0 | 0 |
| production full-RA Research | 18 | 4 | 7 |
| Total | 139 | 6 | 70 |

215 ledger rows, 145 executions, 139 MAPPED (95.86% of executed pooled, **not** an algorithm success-rate comparison); 0 runtime_eligible. 18 production groups, of which 11 dual-success according to existing contracts, 7 missing dual-success. Two wins are one benchmark at two R values, and currently scope-limited (H-01). Six physical Full-RA Original/Research configurations have dual success, 4 OOM and 2 NOT_RUN for Research. Counts are planned/executed queue slots rather than independent unique benchmark instances; explain recovery queue denominators and repeats. [Comparison II](https://github.com/PhamPhuongg13/SAT-MapIt-Research/blob/8a6b2ea3bb84e8cd7945b83a0b535feeadadfa83/docs/overnight/results/comparison_ii.csv).

Independent SHA-256 calculation from base64-decoded GitHub bytes matched all nine entries in [SHA256SUMS](https://github.com/PhamPhuongg13/SAT-MapIt-Research/blob/8a6b2ea3bb84e8cd7945b83a0b535feeadadfa83/docs/overnight/results/SHA256SUMS). Recorded byte lengths: xlsx 184588, provenance.csv 44708, blocked_rows.csv 22469, comparison_ii.csv 5417, comparison_runtime.csv 6134, published_date_2023.csv 11554, raw_trials.csv 487762, raw_trials.jsonl 758061, witness_validation.csv 49836. Workbook SHA256 388b26b6edff583d54ad7501f098a4c3ed7f2e05cfb8ea49720df4f509905a40. This establishes integrity relative to checksum file; not statistical correctness of every cell or visual layout.

**M-02 (MEDIUM): broken artifact links in raw CSV.** [raw_trials.csv first data row](https://github.com/PhamPhuongg13/SAT-MapIt-Research/blob/8a6b2ea3bb84e8cd7945b83a0b535feeadadfa83/docs/overnight/results/raw_trials.csv) refers to `raw/pilot_stage4/pilot-stringsearch1-lite-1/stdout.log`. Direct GitHub API fetch returned HTTP 404. Actual [stdout](https://github.com/PhamPhuongg13/SAT-MapIt-Research/blob/8a6b2ea3bb84e8cd7945b83a0b535feeadadfa83/docs/overnight/results/raw/q-00b6aa3e7bda916e599a16123289acbd1565420eb30c351a7ac0afa53b76a2d9/pilot-stringsearch1-lite-1/stdout.log) exists and manifest_rel points to correct q-hash directory. Fix ingestion paths by deriving stdout/stderr/witness relative to manifest parent; test every nonempty artifact URL from CSV/workbook, verify hashes, regenerate SHA256SUMS without rewriting raw observations. Do not count this as lost raw data.

## 9. R7 — Conclusions and paper readiness (5/10)

Safe: six official public DFGs, 4×4 torus, two scopes, observed II difference and recorded failures; five pre-RA ties as core-mapping observations; 139 MAPPED across the recorded contracts; same-VM descriptive wall times. Do not claim Research is universally better, physically optimal, speedup, throughput measured in hardware, or a proven same-model 25% win. The result is an observation under distinct implementation contracts pending H-01/H-02. Report 18 production groups including 5 OOM and 2 unrun rather than selectively saying 2 wins, 9 ties, 0 losses. Original native RA output and abstract RA are not interchangeable.

Paper readiness: **not yet**, but suitable for a preliminary experimental appendix with explicit scope and exclusions. Exact DATE reproduction optional, not the acceptance blocker. No RAMP/PathSeeker production result, no other array dimensions. Need independently validated common semantic comparison plus complete audit.

## 10. R8 — Bottleneck analysis (4/5)

[Final report](https://github.com/PhamPhuongg13/SAT-MapIt-Research/blob/8a6b2ea3bb84e8cd7945b83a0b535feeadadfa83/docs/overnight/FINAL_4H30_REPORT.md), [Bottleneck analysis](https://github.com/PhamPhuongg13/SAT-MapIt-Research/blob/8a6b2ea3bb84e8cd7945b83a0b535feeadadfa83/docs/overnight/BOTTLENECK_AND_OOM_ANALYSIS.md), [Stage 4 source L23/L145](https://github.com/PhamPhuongg13/SAT-MapIt-Research/blob/8a6b2ea3bb84e8cd7945b83a0b535feeadadfa83/src/cgra_min_ii_verified.py#L118-L158) and [final Codex audit](https://github.com/PhamPhuongg13/SAT-MapIt-Research/blob/8a6b2ea3bb84e8cd7945b83a0b535feeadadfa83/docs/overnight/evidence/codex-g7-final-audit-v2.md). Reported gsm1 896.543s median and 6,016,634 clauses, sha11 8 GiB kill, stringsearch1 full-RA OOM are diagnostic observations. Legacy fallback threshold is source-confirmed; exact failure phase and causal attribution are **inferences** without runtime profiling.

**M-03 (MEDIUM): unresolved causal evidence / remediation validation.** The old final audit noted causal wording; current report now uses source-inferred language in many places. Do not convert these into established causes or guarantees of threshold fix. Collect phase-by-phase time/memory/clauses, log actual domain branch and C3 entry/exit; A/B separately versioned encoding changes. Validate equivalence and minimum-II proofs on exhaustive small instances before rerunning existing DFGs. No need to resize VM just to obscure OOM.

## 11. Required executable follow-up (VM/Codex; not yet run)

1. Checkout reviewed SHA separately; record git diff --exit-code 120fe154 -- src tests, all dependency pins, rerun full regression suite and 42 file SHA256 verification from both upstream revisions. 
2. Run companion check script. It checks 12 bit-count1 witnesses and reconstructs headline evidence from exact raw paths. Revalidate all 139 witnesses and independently check file hashes for all executed manifests and raw telemetry; preserve every failure. Run malformed register token fixture against actual Python function; fix validation, run negative tests for wrong register producer, overlapping live ranges, incorrect branch cycle, missing live-ins, bad constants, bogus assembly, duplicate nodes.
3. Replay native Original bit-count1 at R4/R10 with unmodified revision. Instrument C3 failure and solver invocation counters, save actual C3/KMS node-domain evidence for II=3. Run separate reset-only diagnostic variant, never merge with author baseline results.
4. Evaluate Research with a shared branch/control-flow and physical ISA constraint model; test global phase shift of existing witness as diagnostic, not automatic acceptance. Require independent physical validation/assembly simulation before labeling same-model lower II or throughput improvement. If unsupported, relabel comparison descriptive.
5. Regenerate reader-facing workbook only after classifying full-RA eligibility and fixing artifact paths. Compare all cell-level statistics to raw JSONL; show denominator distinction, all failed/unrun groups, no numeric speedup unless contract approved.
6. Re-review pinned remediation commit, include stdout, SHA256, machine-readable outcomes and actual tests. No modifications to Stage 4 baseline; new variants in separate branches.

## 12. Rubric and decision

| R | score | max | status |
|---|---:|---:|---|
| R1 Provenance | 13 | 15 | strong, remaining checks |
| R2 Baseline fidelity | 12 | 15 | native flow, state leak diagnostic |
| R3 Fairness | 8 | 20 | HIGH model gap |
| R4 Witness correctness | 9 | 15 | HIGH physical validation |
| R5 Execution | 8 | 10 | ledger checked; VM replay pending |
| R6 Integrity | 8 | 10 | 9/9 checksums; artifact links |
| R7 Scientific claims | 5 | 10 | restrict headline |
| R8 Bottlenecks | 4 | 5 | hypotheses, profile pending |
| **Total provisional** | **67** | **100** | **CHANGES_REQUIRED** |

The score is a conservative scope-limited assessment, not a claim that all items were executed. HIGH findings independently preclude approval. This report is intentionally separate from documentation UX improvements. Do not erase or modify the accepted historical observations. 

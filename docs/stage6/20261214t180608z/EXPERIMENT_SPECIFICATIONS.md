# Đặc tả 115 hướng S/A


**How to read each item:** `Thiết kế` = initial concrete implementation direction, not mandatory unsafe shortcut. `Kiểm` = experiment-specific minimum verification plus common gates §4. `Đo` = applicable core matrix + focused adversarial suite §5; compare isolated factor vs correct baseline. A code may use same shared module as related code, but report separate hypothesis and conditional ablation. P6/R12/ALL18 refer to abstract contract unless explicitly P physical; R12 physical requires aligned oracle. For new models compare matched variant-disabled baseline inside same extended contract. Measure common metrics §5; listed measures are additional priorities. Any scope restriction must be justified. For each direction explain actual outcome including slower/worse, not just pass/fail. A proposal may be refuted: record proof counterexample and stop unsafe candidate, not pretend successful benchmark.

### A05 [S] — SCC analysis
- **Thiết kế:** inspect Stage4 iterative SCC and recurrence enumeration; separate existing Tarjan/Kosaraju-like implementation from experiment: cache SCC condensation graph, restrict recurrence analysis to cyclic SCCs, propagate constraints along DAG of SCCs, avoid repeated traversals per II when safe. Compare current implementation vs reused decomposition; don't split SCCs independently without interface constraints.
- **Kiểm:** same SCC partition, self-loops/disconnected graph, deep chain avoids recursion overflow, compare RecMII and SAT/UNSAT on TINY, cycle witness. No change to feasible set.
- **Đo:** ALL18 + TIME/MEM with SCC sizes and edge density varied; SCC time, recurrence time, memory, candidate sizes, overall II. If no new factor, ALREADY_IMPLEMENTED with measured current behavior.

### A01 [A] — Redundant dependency elimination
- **Thiết kế:** distinguish semantic operand/dataflow edges from implied timing inequalities. Start by removing only redundant timing clauses (difference-constraint implication via alternate paths with latency/distance weights at fixed II); preserve direct data availability, operands and adjacency obligations. For actual DFG edge elimination require semantic proof (e.g., genuinely duplicated constraint, not merely transitive reachability).
- **Kiểm:** fork/join, direct+transitive edge with different distance or retention, multiple operands; independent oracle on original graph, equivalence proof. Reject deletion if direct consumer no longer receives value.
- **Đo:** ALL18 + TIME dense transitive DAG; constraints removed, check cost, C3 size, wall/RAM; graph transform separate T cohort.

### A04 [A] — Critical-path analysis
- **Thiết kế:** compute longest path/slack for d=0 DAG and fixed-II weighted constraints (cycles handled via valid difference-constraint algorithm), use low-slack/high-dependency nodes for branching, anchor selection or propagation priority. Test pure ordering independently of any new bound.
- **Kiểm:** d>0 loops, positive/zero cycles, incomparable paths; verify critical path not falsely used as II LB for arbitrary loop chain. Feasible set unchanged.
- **Đo:** ALL18 + TIME chain/fork; preprocessing cost, decisions/conflicts, time to first/proof; compare neutral vs critical order.

### A06 [A] — DFG decomposition
- **Thiết kế:** split weakly connected components/SCC separators; solve subproblems conditioned on interface offsets/PEs and shared modulo resources; combine with exact master enforcing cross-component occupancy/RA. Start with small cutsets, cache subproblem feasibility, enumerate interface states if claiming exact. Heuristic independent partition labeled Q.
- **Kiểm:** disconnected components still compete for PEs, cross-boundary dependency, register/routing conflict. Recombined full witness valid, TINY equivalence.
- **Đo:** ALL18 + MEM sparse/separator vs dense; separator size, subcalls, interface overhead, speedup and loss cases.

### A07 [A] — Graph clustering
- **Thiết kế:** rank clusters via dependency weight, SCC, locality; soft placement hints or cluster-first heuristic with backtracking. Hard same/near-PE cluster restriction only with proof; otherwise Q and retain exact verification fallback. Compare cluster heuristics (degree vs cut) preregistered.
- **Kiểm:** dense cluster impossible on limited PEs, intercluster critical cycle, cluster must be split for optimal II. Validate full graph.
- **Đo:** ALL18 + SPACE/MEM modular graphs; cut size, placements explored, feasible II/gap, runtime overhead.

### A09 [A] — Loop retiming
- **Thiết kế:** integer retiming labels r(v), transform distance consistently e.g. d'(u,v)=d(u,v)+r(v)−r(u), with t'(v)=t(v)−r(v)II under verified convention; nonnegative legal distances, preserve dependence delay/cycle sums. Derive transformation including initial tokens, live-in/out and branch semantics; abstract-only first, actual program semantics separate T.
- **Kiểm:** check inverse mapping, cycle sum invariant, zero-distance cycles, negative transformed distances, boundary behavior; no claim hardware equivalence from core alone.
- **Đo:** ALL18 under abstract equivalent transform or T matched suite + TIME; compare offset spans, KMS count, II, wall/RAM.

### B02 [S] — Connectivity-aware MII
- **Thiết kế:** build a necessary relaxation of placement/adjacency at candidate II: domains per node, resource slots, support constraints for mandatory edge timing/topology; try Hall matching and small neighborhood/clique obstruction certificates. If relaxation UNSAT certify that specific II impossible; extend contiguous LB only when every smaller candidate proven infeasible. Never use graph diameter alone as lower bound without valid argument.
- **Kiểm:** same-PE edges, torus wrap, fully connected vs sparse graph, route-enabled different feasible set, compare tiny exact. Construct false-bound counterexample if heuristic assumption unsafe.
- **Đo:** ALL18 + SPACE/TIME (gsm1 II3, sha-transform II2 diagnostics); skipped certified II, bound cost vs saved encoding/solve, correctness of certificates.

### B05 [S] — Efficient RecMII
- **Thiết kế:** replace full simple-cycle enumeration candidate with fixed-II positive-cycle detection on weighted graph `w_e=latency(u)−II*d_e` (verify latency convention); Bellman-Ford-style longest-path relaxation or cycle-ratio algorithm, SCC restricted. For nonnegative distances, feasibility of recurrence inequalities is monotone in II even if whole mapping isn't; derive finite bound/search for recurrence only and extract positive-cycle certificate. Preserve zero-distance cycle behavior.
- **Kiểm:** compare exact cycle enumeration on small weighted directed graphs, self-loop, d>1, multiple SCC, zero distance; rational ceiling and overflow cases, verify certificate edge sum. No extrapolate recurrence feasibility to full mapping.
- **Đo:** ALL18 + TIME/MEM overlapping cycles increasing density; bound exactness, recurrence enumeration avoided, time/RAM, impact end-to-end.

### B01 [A] — Resource-aware MII
- **Thiết kế:** generalize ResMII to per-resource work/capacity lower bounds (operation types, PE eligibility, multi-cycle occupancy when modeled); use Hall-type subsets or flow relaxation for overlapping eligible sets, avoid double-counting shared capacity. In homogeneous unit model must reduce to existing bound or justified stronger necessary condition.
- **Kiểm:** heterogeneous restricted ops, flexible ops using same capacity, multi-cycle pipeline vs nonpipelined occupancy; TINY exact lower-bound soundness.
- **Đo:** ALL18 where meaningful + H extension SPACE; LB tightness, bound calculation overhead, skipped II, throughput.

### B03 [A] — Register-aware MII
- **Thiết kế:** derive necessary register demand from unavoidable live intervals, forced placement/time or aggregate storage capacity; avoid assuming all values must use local RF if ROUT/forwarding legal. Use relaxation to prove impossibility for fixed II, not count total edges as RF demand. Couple only to proven RA contract.
- **Kiểm:** wrap live intervals, duplicate fanout same value, zero storage direct edge, R0/1, interference beyond clique; check bound <= tiny exact min-II.
- **Đo:** R12 + RA/OPT; certificates, rejected II, lower-bound overhead and reduced RA trials; P only after L01–03.

### B06 [A] — Clique lower bounds
- **Thiết kế:** construct conflict graph of forced simultaneous resource demands or mandatory register interference; find verified cliques (exact small/maximal heuristic large). Convert clique to capacity lower bound only with temporal/resource assumptions; distinction clique number ≤ chromatic number, not equality generally.
- **Kiểm:** odd cycle not clique, conflict graph depends on mapping, false unconditional edges, certificate verification. Check TINY/RA.
- **Đo:** ALL18 where valid + SPACE/RA; clique bound size/tightness, calculation cost, avoided UNSAT attempts.

### B07 [A] — Relaxation lower bounds
- **Thiết kế:** LP/flow/CP relaxation of fixed-II model (drop integrality, some dependencies, RA or routing appropriately); if infeasible with trustworthy certificate, original infeasible. Explore resource-time bipartite matching first, then stronger LP. SAT relaxation only guides search.
- **Kiểm:** formal subset relation, numerical tolerances/certification, fractional solution without integer solution, unknown/timeouts. Cross-check exact tiny.
- **Đo:** ALL18 + TIME/SPACE; fraction of II rejected, certificate generation/verification cost, total time saved.

### B08 [A] — Local bottleneck analysis
- **Thiết kế:** identify subsets of nodes with limited common feasible time/PE slots; Hall violation or interval energetic bound as necessary condition, use support density to choose promising subsets. Report diagnostic heatmap if no sound bound. No heuristic pruning under exact claim.
- **Kiểm:** flexible placements outside local subset, overlap counts, wrap slots, heterogeneous capacities. Verify each claimed obstruction.
- **Đo:** ALL18 + MEM/SPACE; hotspot distribution, candidate subsets examined, rejection power and overhead.

### C01 [S] — Tighter ASAP/ALAP
- **Thiết kế:** recompute fixed-II time windows from full precedence difference constraints and safe horizon/anchors, iteratively propagate lower/upper bounds until fixpoint; compare original ASAP/ALAP d=0-only behavior vs valid recurrence-aware tightening. No arbitrary schedule length cap.
- **Kiểm:** d>0, negative w, cycle inconsistency, equality boundaries, global shift, tiny exhaustive retained witnesses; proof that excluded times cannot occur in normalized solution.
- **Đo:** ALL18 + TIME; window widths, placements removed, preprocessing, clauses/RAM and II.

### C02 [S] — Recurrence-aware scheduling
- **Thiết kế:** use SCC-specific fixed-II cycle slack and distances to tighten offsets; saturated recurrence (cycle total slack zero) forces edge-delay equalities under verified model, propagate these; compute feasible difference intervals using path closure selectively. Separate effect from C01 generic bounds.
- **Kiểm:** saturated vs unsaturated cycles, overlapping loops, d>1, inconsistency certificates, branch with non-unit latency; ensure no arbitrary iteration restrictions.
- **Đo:** ALL18 + TIME recurrence grid; number of forced equalities, domain reduction, CNF and proof cost.

### C03 [S] — Node-specific domain
- **Thiết kế:** audit existing Stage4 offset-domain proof and dispatch; run V1 vs forced-offset-only as isolated variant (preserve II=1 special case), forced-legacy only safe diagnostic. Explore per-node sparse feasible offset sets after propagation; no new novelty for existing domain. Compare domain generation and decoding.
- **Kiểm:** threshold 20,000 boundary, normalized witness mapping both directions, disparate offsets, disconnected components, II1, time wraps; tiny equivalence and independent witness.
- **Đo:** ALL18 + TIME/MEM, especially gsm1, sha11, fullRA stringsearch; selected path, H per node, candidate count, group clauses, time/RAM.

### C04 [S] — Horizon optimization
- **Thiết kế:** derive tighter finite complete horizon from actual Stage4 normalization/path proof and per-edge delay bounds, component-wise span bounds, anchors; compare exact old horizon vs provably tighter horizon. For horizon cap without proof label bounded/heuristic, not exact. Investigate threshold interaction with C03 separately.
- **Kiểm:** counterexamples at maximal relative offset, chains/cycles, large d, disconnected, translation; exhaustive tiny, proof of lift/normalize. Never discard solution based on observed horizon alone.
- **Đo:** ALL18 + TIME/MEM; horizon distributions, candidate products, encoding/solve/RAM, exact outcomes; profile original branch selection.

### C06 [S] — Constraint propagation
- **Thiết kế:** worklist propagation of necessary bounds, unary PE eligibility, exactly-one forced placements, C2 occupancy removals and binary timing/connectivity support until fixpoint. Keep reason for deletions; distinguish global slot capacity propagation vs C07 binary AC. Precompute cheap propagation first, cap costly rules without changing correctness.
- **Kiểm:** order independence (closure), singleton cascades, contradictions, no deletions from conditional constraints absent antecedent; compare tiny projections.
- **Đo:** ALL18 + TIME/SPACE; deletion reasons/count per pass, propagation time, reduced SAT effort and memory.

### C07 [S] — Arc consistency
- **Thiết kế:** AC-3/AC-2001 style revise `(u,v)` domains of placements; support must satisfy necessary pair timing, PE adjacency, and only unconditional preservation constraints; remove x if no y, propagate. Use indexed compatible supports, cached last support/bitset variant. Compare none vs one pass vs fixpoint.
- **Kiểm:** pair with feasible support but global C2/C3 conflict (AC not sufficient); support lost after another deletion; direction/distance, empty domain => UNSAT certificate. Verify tiny exact.
- **Đo:** ALL18 + MEM/TIME; support density, removed candidates, AC work/time vs clauses saved, difficult and dense cases.

### C10 [S] — Symmetry breaking
- **Thiết kế:** first exploit translation automorphism on homogeneous torus: choose fixed node anchor PE0; prove every valid placement orbit has representative and RA/control constraints invariant. Then test valid rotations/reflections, lex-leader on selected variables and time shift only when contract invariant. Do not apply to asymmetric ports/PE/branch constraints without proof.
- **Kiểm:** tiny enumerate orbit representatives, 1×N/2×2 duplicate neighbors, mesh not translation invariant, fixed PE, physical column ports, time anchor conflicts. Check not removing all witnesses.
- **Đo:** ALL18 + SPACE; domain/clauses/conflicts, symmetry overhead, II/time/RAM; isolate spatial vs temporal breaking.

### C12 [S] — Sparse KMS
- **Thiết kế:** represent existing legal placements as sparse node→offset/PE lists/maps and slot reverse index; do not materialize dense time×node×PE×iteration tensor or invalid combinations. Preserve deterministic variable IDs and witness decoder; reuse immutable iterables and index structures.
- **Kiểm:** exact equality of candidate set and generated constraints vs baseline, sparse holes, zero/one candidate, index wrap, no accidental duplication.
- **Đo:** ALL18 + MEM; construction time, actual Python object bytes/peak, solver counters identical if encoding unchanged, end-to-end memory.

### C05 [A] — Adaptive horizon
- **Thiết kế:** solve smaller normalized domain first, widen by predeclared increments/doubling until complete horizon from C04. SAT gives valid witness early; UNSAT in small domain only bounded UNSAT. Use incremental domain activation only with correct exactly-one constraints and guards; final complete search for proof.
- **Kiểm:** feasible only at large horizon, prior UNSAT not reused globally, timeouts, expansion and variable reindex; preserve final result.
- **Đo:** ALL18 + TIME; first solution/proof time, rebuild overhead, max horizon reached/RAM.

### C08 [A] — Path consistency
- **Thiết kế:** selectively enforce support of pair `(a,b)` through third domain c on dependency triangles or high-degree subgraph; derive pair incompatibilities only if required relations hold. Compare local PC vs AC-3, cap expensive triples, cache by indices.
- **Kiểm:** path consistent but globally UNSAT, pair relations conditional/ternary preservation, disconnected path; TINY projection.
- **Đo:** ALL18 + MEM triangles/clusters; removed pairs/clauses, triple checks, memory/time tradeoff.

### C09 [A] — PE candidate pruning
- **Thiết kế:** derive unary allowed PE sets from ISA, type, port, fixed I/O, topology and arc support; homogeneous torus unary pruning may be only symmetry. Do not hard-prune because a PE is heuristically “far”. Compare eligible-set filters before domain generation.
- **Kiểm:** heterogeneous capacities, allowed route exceptions, wrap, asymmetric fixed anchors; verify missing types produce correct infeasibility.
- **Đo:** ALL18 if nontrivial + H/P SPACE/ISA; eliminated PE candidates and clauses, proof and overhead.

### C11 [A] — Dominance pruning
- **Thiết kế:** identify placements with identical relevant supports, resource footprint, storage, outgoing/incoming conditions and objective; use proven dominance/witness substitution or canonical equivalence. Mere equal local timing support insufficient due occupancy/RA. Start duplicate true semantic placements and orbit-equivalent candidates, not aggressive heuristic.
- **Kiểm:** two candidates same neighbors but different occupied slot, RF pressure, global objective; explicit substitution proof and tiny enumeration.
- **Đo:** ALL18 + SPACE/RA; dominance checks, removed placements, cost, exact outcomes.

### D01 [S] — Pairwise AMO baseline
- **Thiết kế:** configurable pairwise at-most-one `¬x_i∨¬x_j`, C1 includes at-least-one, C2 uses AMO only; count n(n−1)/2 and actual clauses. Separate C1/C2 toggles. Use safe preallocation estimate, don't intentionally exceed cap. Reference for D02–09.
- **Kiểm:** n=0/1/2/large groups; empty C1 UNSAT vs empty C2 trivial; projected models and witnesses equal, duplicate IDs rejected.
- **Đo:** ALL18 + MEM cardinality size sweep; actual main/aux variables, clauses/literals, build/solve, RAM; control not new contribution.

### D02 [S] — Sequential counter
- **Thiết kế:** verify existing AMO encoder; use Sinz-style sequential AMO for n≥2 (3n−4 clauses, n−1 auxiliaries for standard form), exact-one adds ALO. Allocate collision-free aux IDs; compare independently against D01 for C1/C2 and existing default. Small n optimized separately.
- **Kiểm:** exhaustive primary assignments, aux satisfiability projection, n0/n1, mixed groups, no aux collision. Existing implementation may be ALREADY_IMPLEMENTED.
- **Đo:** ALL18 + MEM; counts per group, propagation, solve/RAM, crossover vs pairwise.

### D09 [S] — Hybrid AMO encoding
- **Thiết kế:** predeclare thresholds per group size and type (e.g. pairwise small, sequential large), based on measured clause/literal/propagation tradeoffs; separate C1 and C2 thresholds; compare uniform D01/D02 and mixed. Later A encoders add candidates; holdout tuning.
- **Kiểm:** exact projection each group, deterministic threshold and aux allocator, no train/test leakage for claimed adaptive gains.
- **Đo:** ALL18 + MEM varying group distributions; total literals, conflicts, crossover, time/RAM vs best uniform.

### D10 [S] — Compatibility indexing
- **Thiết kế:** avoid nested all-pairs scans; index placements by node, offset, modulo slot and PE; use delay bounds and adjacency offsets to enumerate candidate supports; precompute preservation interval/occupancy metadata; optionally compressed cache. Compare same emitted CNF against naïve scans, not claim index alone reduces logical clauses.
- **Kiểm:** exact compatible pair/conditional obligation equality, wrap, same-PE, d>1, multiple edges, directed adjacency. Random differential against naïve pair checker.
- **Đo:** ALL18 + MEM; number scanned vs supports, generation time and cache memory, identical solver semantics.

### D11 [S] — Forbidden-pair C3
- **Thiết kế:** under exactly-one placements, emit `¬x_a∨¬x_b` for incompatible endpoint pair. Preserve conditional data retention for compatible pairs (may require `¬x_a∨¬x_b∨...` with blockers/aux); never treat pairwise compatibility alone as full C3. Isolate baseline relation plus ternary obligations.
- **Kiểm:** exhaustive pair/triple preservation, same PE/wrap, no support, directed neighbor, d>1; independent witness; projection equivalence.
- **Đo:** ALL18 + MEM sparse/dense compatibility; counts and total literals, build/solve/RAM; compare D12 under identical semantics.

### D12 [S] — Support encoding
- **Thiết kế:** for every candidate a of source node, `¬x_a∨(∨ compatible b)` given exactly-one of dest; test reverse supports too for propagation. Empty support ⇒ ¬x_a. Keep pair-conditional storage constraints or encode support objects representing witness-compatible obligations; not merely neighbor lists.
- **Kiểm:** relation equivalence under C1, empty/one/many supports, triples causing preservation violation, independent exhaustive check. Don't count clause reduction while exploding total literals.
- **Đo:** ALL18 + MEM density sweep; clauses/literals, aux, propagation, build/solve and peak RAM; paired D11.

### D13 [S] — Adaptive C3 encoding
- **Thiết kế:** choose per-edge forbidden-pair vs support (one/bidirectional) using exact pair count, total literal estimate and preservation common cost. Freeze simple policy before test, later compare learned thresholds on holdout. Same obligations included in both; no hidden simplification.
- **Kiểm:** mix encoders on shared node, common aux IDs, density extremes, equal projections; explain decision per edge.
- **Đo:** ALL18 + MEM; choice distribution, time/memory vs uniform D11/D12, tuning overhead and robustness; prime candidate for paper if domain-specific novelty established.

### D14 [S] — Factorized C3 encoding
- **Thiết kế:** factor shared timing class, compatible PE class, same source/delay interval predicates and repeated preservation blockers using Tseitin equivalences; compare actual literal count vs expanded CNF. Reuse only genuinely identical subexpressions and correct polarity. Start C3 repeated predicates before full variable redesign D15.
- **Kiểm:** exact projection and aux definitions, different edges with similar but not identical intervals, wrap and negative literals; proof no omitted dependency.
- **Đo:** ALL18 + MEM high reuse; unique predicates/reuse, aux/clauses/literals, build time, SAT propagation/RAM.

### D17 [S] — Lazy C3
- **Thiết kế:** master SAT starts C1/C2 + cheap C3 subset; independent oracle checks full candidate including retention. For each violated necessary constraint add sound clause/cut (start exact violated pair/triple, not entire model if stronger cut proven); reuse solver, loop at same II. SAT accepted only after all constraints pass. UNSAT of relaxation implies full UNSAT; finite cuts/finite domain for exact termination.
- **Kiểm:** oracle finds violations and cut excludes current invalid assignment but no valid one; multi-edge, ternary storage, wrap, all-invalid instances, timeout no proof. Compare eager exhaustive tiny.
- **Đo:** ALL18 + MEM; initial/final clauses/literals, iterations/cuts, rejected maps, loading/solve/time/RAM; cases lazy worse due many rounds.

### D21 [S] — Data preservation encoding
- **Thiết kế:** derive exact retention rules from paper Fig.6 and V1 contract; represent interval occupancy on producer PE and ROUT/register availability using shared interval/slot variables, implications or compact occupancy OR. Compare explicit blocker clauses vs interval factoring; avoid assume free slot => data retained if model says otherwise. Preserve multi-period overlap semantics.
- **Kiểm:** producer/consumer same PE vs neighbor, intervening write, exact cycle boundaries, wrap, d>1, fanout, same value multiple consumers, physical single-destination separate. Independent oracle and tiny exhaustive.
- **Đo:** ALL18 + TIME/MEM/RA; clause distribution by retention, average/max interval, build/solve, RF effects; hotspot target.

### D03 [A] — Commander AMO
- **Thiết kế:** partition AMO groups into size k (predeclare 3/4/8 pilot), enforce local AMO and implication to commander, AMO on commanders recursively; exact-one via original ALO or properly equivalent commander ALO. Compare k and C1/C2 separately.
- **Kiểm:** projection all small groups, partial last group, unused commanders, no aux collisions; count actual clauses.
- **Đo:** ALL18 + MEM cardinality sweep; propagation/conflicts/aux/clauses and runtime vs D01/D02/D09.

### D04 [A] — Binary AMO
- **Thiết kế:** assign each candidate unique binary code of ceil(log2 n) bits; candidate→bit polarity clauses ensure AMO, C1 ALO separately. Test alternative binary encodings if source-supported; invalid unused codes cannot create a selected candidate. Keep primary placement variables for witnesses.
- **Kiểm:** nonpower-of-two n, n1, all false AMO allowed, ALO exact-one, aux projection.
- **Đo:** ALL18 + MEM; aux count/literals vs sequential, solver propagation weakness, build/solve/RAM.

### D05 [A] — Product AMO
- **Thiết kế:** map n candidates to rows/columns of near-square grid; each x→row and col indicator, AMO per row-indicator/col-indicator sets, C1 ALO; no two distinct cells share both. Compare product vs sequential/commander.
- **Kiểm:** incomplete grid, unique coordinate, empty slots, all false, exact projection and aux collision.
- **Đo:** ALL18 + MEM; clause/literal count, auxiliary tradeoff, build/solve.

### D08 [A] — Native cardinality
- **Thiết kế:** use backend with documented native at-most-k/Boolean cardinality interface if installed; keep C3 semantics same. Compare backend's native vs its CNF path and separate solver change from encoding change. Never fake clause counts for native constraints.
- **Kiểm:** actual API support, semantics of AMO/ALO, model extraction/proof support, incremental restrictions; tiny equivalence.
- **Đo:** ALL18 + MEM; native constraints, solver stats, time/RAM, unsupported backend reason.

### D15 [A] — Factored primary variables
- **Thiết kế:** alternative variables for PE, cycle and offset/iteration with channeling constraints; exact allowed tuple membership and C2 combined occupancy, C3 timing/topology/retention, not independent choices permitting impossible combinations. Compare one-hot factored vs mixed integer/binary time; reconstruct primary witness. More ambitious than D14 auxiliaries.
- **Kiểm:** sparse tuple holes, arbitrary cycle/iteration convention, cross products, simultaneous slots, conditional preservation, projection/lift proof.
- **Đo:** ALL18 + MEM/TIME; primary+aux size, channeling cost, solve/RAM, proof scope.

### D16 [A] — Edge-specific encoding
- **Thiết kế:** specialize d=0 vs carried, latency/distance, same-PE-only vs neighbor support, direct forwarding vs preservation; derive reduced constraints for cases provably redundant. Build dispatch per edge, log chosen case. Distinct from D13 choice by density; ablate structural specialization.
- **Kiểm:** boundary overlap of classes, d>1, zero delay unsupported, wrap, same node/self edge, all C3 obligations retained.
- **Đo:** ALL18 + TIME/MEM edge mix; per-class clause/time savings, coverage and fallback frequency.

### D18 [A] — Shared auxiliary variables
- **Thiết kế:** canonical immutable key for semantically identical predicates (e.g. occupancy(PE,slot), OR support set, interval blockers), interning auxiliary IDs and emitting definition once; separate D14 factorization from actual sharing. Guard by model/II/context.
- **Kiểm:** identical syntactic keys vs different semantics, guards across II, polarity and variable namespace, deterministic model decode.
- **Đo:** ALL18 + MEM; reused aux, definitions removed, hashing overhead, solver memory/propagation.

### D19 [A] — Redundant clause elimination
- **Thiết kế:** remove duplicate literals/tautologies/exact duplicate clauses; optionally subsumption bounded by indexing and proof-preserving SAT preprocessing. Count before/after; retain witness reconstruction if elimination changes variables. Don't remove logical clauses merely from failed sampling.
- **Kiểm:** empty clause must not be discarded; tautology, subsumed clauses, unit propagation, proof/model reconstruction, tiny projection.
- **Đo:** ALL18 + MEM; duplicates/subsumed counts, dedup memory/time vs reduction, total runtime.

### D20 [A] — Compressed connectivity
- **Thiết kế:** exploit homogeneous torus relative displacement/neighbor masks to share compatibility patterns, compute admissible PE sets without dense adjacency×time table; optional auxiliary neighbor predicates. Fallback exact arbitrary topology. Distinct from D10 indexing all relation dimensions.
- **Kiểm:** 1/2-width wrap duplicate neighbors, same PE condition, directed/asymmetric graph, physical ports; compare explicit adjacency.
- **Đo:** ALL18 + SPACE size sweep; representation bytes, generation, clauses/literals and runtime.

### E01 [S] — SAT solver comparison
- **Thiết kế:** cùng CNF/variable ordering, thử backend thực sự khả dụng (CaDiCaL, Kissat, Glucose, MiniSat, Z3; verify phiên bản/API/license, không bắt cài hết nếu bị chặn). Tách fixed-II SAT/UNSAT trials và end-to-end search; không đổi encoding cùng lúc. Ghi seed/thread/proof support và capability, dùng DIMACS hash khi phù hợp.
- **Kiểm:** SAT witness decoder, UNSAT cross-check hoặc proof verifier nếu backend hỗ trợ, UNKNOWN đúng status; compare small known cases, backend timeout cleanup.
- **Đo:** ALL18 + MEM/TIME; build/load/solve, conflicts/decisions, peak RAM, solved counts, matched runtime; solver swap không tự là novelty.

### E02 [S] — Incremental SAT within same II
- **Thiết kế:** audit same-II Stage4 solver reuse; giữ solver tại fixed II, add lazy C3 cuts/RA no-goods hoặc blocking clauses, tận dụng learned clauses. Compare fresh rebuild after each valid cut vs incremental append; guard constraints if assumptions change.
- **Kiểm:** sequence SAT→reject→SAT/UNSAT, identical final constraints, no stale assignment; allocator UNKNOWN không block; check same-II completeness.
- **Đo:** ALL18 where iterative + RA/MEM adversarial many cuts; number calls, rebuild/load/solve time, retained memory; G01/D17 shared evidence only with ablation.

### E13 [S] — SAT preprocessing
- **Thiết kế:** compare backend default vs documented preprocessor or bounded unit propagation, pure literal/subsumption/variable elimination; preserve model reconstruction and proof validity. Don't change default flags without recording. Reconstruct all primary placements even eliminated vars.
- **Kiểm:** empty clause, unit contradiction, variables eliminated including primary, reconstruction under assumptions/incremental use, proof check.
- **Đo:** ALL18 + MEM; before/after vars/clauses/literals, preprocess vs solve time, RAM and proof outcome.

### E03 [A] — Incremental SAT across II
- **Thiết kế:** derive common invariant submodel, use per-II guarded clauses and separate variable namespaces or justified common offset variables with activation literals. Explicitly model changes in modulo collisions, bounds, preservation, horizons. Compare rebuilding vs safely reusing guarded solver; monitor retained clauses.
- **Kiểm:** small cases where same slot relationship changes across II, guard every II-specific clause, switch 2→3→2, no stale learned facts outside valid assumptions. No unsafe monotonicity assumption.
- **Đo:** ALL18 + TIME multiple infeasible II; cumulative build/solve/RAM, memory retention and guard cost.

### E04 [A] — Assumption-based solving
- **Thiết kế:** use activation variables for optional constraint groups, partial placements or conditional model slices (not changing objective silently); enable exactly desired assumptions each query, extract core where supported. Benchmark against rebuild with identical active constraints. Common primitive for E03/E10/I08.
- **Kiểm:** switching assumptions both directions, inactive clauses impose no constraints, core scope, UNSAT under assumptions not globally UNSAT, auxiliary IDs.
- **Đo:** ALL18 relevant repeated queries + TINY/MEM; load/call time, guard count, core size, RAM.

### E05 [A] — Warm start
- **Thiết kế:** generate candidate phase/hint from heuristic mapping, previous II or related instance; translate to new domain and use supported soft hints/initial phases, never fix as hard assignment unless exact branch exploration. Compare neutral vs hint with same solver and seed policy.
- **Kiểm:** incompatible/stale hint, nonexisting variable, prior II not feasible, hint cannot exclude solution; same proof outcomes.
- **Đo:** ALL18 + OPT/TIME; time to first valid, proof time, hint generation cost and regressions.

### E06 [A] — Variable ordering
- **Thiết kế:** test deterministic primary variable order by criticality/slack, domain size, SCC degree, PE/time grouping, versus baseline; aux order fixed or separately varied. Some backends ignore insertion order; verify actual API. Do not confuse variable renumbering with stronger constraints.
- **Kiểm:** variable bijection, decoded witness and clause equivalence, reproducibility and seed effects.
- **Đo:** ALL18 + TIME/MEM; decisions/conflicts/propagations, runtime distributions and worst cases.

### E09 [A] — Clause learning strategy
- **Thiết kế:** study built-in CDCL learning already present; compare supported retention/reduction parameters or application-level logically implied cuts (label separately). Learned clauses may be reused only in valid context; no unsupported modification of solver internals. Profile clauses learned/deleted if counters accessible.
- **Kiểm:** scope of learned clause under assumptions, proof and model correctness, no arbitrary no-good from timeout. Existing default CDCL not novel.
- **Đo:** ALL18 + MEM hard UNSAT/cut-heavy; conflicts, learned size, solve/RAM, sensitivity; distinguish E02/G05.

### E10 [A] — UNSAT core analysis
- **Thiết kế:** group assumptions by DFG edge, occupancy, resource, RA or domain restriction; use backend core extraction/minimize small cores where practical. Core used for explanation, valid pruning only if logical implication proved; map back to graph. Separate extra diagnostic cost.
- **Kiểm:** replay core alone UNSAT with base constraints, nonminimal core label, SAT/UNKNOWN no core, group mapping; do not infer causal single constraint.
- **Đo:** ALL18 relevant fixed-II UNSAT + TIME/RA; core sizes, time to explain/prove, reused sound cuts and overhead.

### F01 [S] — Improved lower-bound search
- **Thiết kế:** orchestrate B02/B05 and other approved necessary bounds, start at maximum certified LB, record per-II certificates, use cheap bound cascade before costly encoding. Compare V1 initial MII vs improved cascade; ablate each bound. No heuristic jump.
- **Kiểm:** valid LB on tiny exact, missing certificate prevents skip, disjoint infeasible II not sufficient to raise contiguous lower bound, zero-distance infeasible handling.
- **Đo:** ALL18 + TIME/SPACE; skipped certified II, phase savings, total proof time; report shared B results without double-count.

### F08 [S] — Exact + heuristic
- **Thiết kế:** obtain validated incumbent with fast greedy/local solver, use UB to cap candidate range; exact search proves all lower II impossible or finds better. Keep heuristic and exact proof time separately; use incumbent hints optionally isolated E05. Never accept heuristic failure as UNSAT.
- **Kiểm:** heuristic wrong/timeout, valid incumbent above optimum, nonmonotone feasible II, exact proof remains complete; oracle validates incumbent.
- **Đo:** ALL18 + OPT/TIME; first valid/best/proof time, LB/UB gap vs pure V1, total budget and worst-case overhead.

### F09 [S] — Bound-gap reporting
- **Thiết kế:** measurement infrastructure, record valid LB from proofs and UB from validated witness after each event, compute gap and timeline. For UNKNOWN/OOM maintain last certified LB/UB, no fabricate UB. Use this metric for exact/anytime comparison, not a new mapper.
- **Kiểm:** replay event sequence, LB≤UB invariant, timeout/unknown, gaps with no UB, equality only when proof valid. Cross-check against tiny known optimum.
- **Đo:** ALL18 using shared existing runs where events complete; time-to-bound, proof rate, gap at matched checkpoints; measure instrumentation overhead; rank measurement-only separately.

### F02 [A] — Heuristic upper bound
- **Thiết kế:** use J01 or validated author/previous map only if same contract, get feasible II quickly (search limited higher IIs/constructive scheduling). Bound only after validation, compare cost of heuristic vs saved search. No unverified UB from predicted II.
- **Kiểm:** candidate wrong contract, failed RA, missing incumbent, cap, nonmonotonicity, ensure exact search still checks lower candidates.
- **Đo:** ALL18 + OPT; UB quality/gap/time, number of trials, benefit vs no UB, conditional ablation with F08.

### F03 [A] — Bidirectional II search
- **Thiết kế:** maintain certified contiguous LB and valid UB, try lower and upper candidate schedule (e.g. alternating low II proof and high II feasible) under one VM lease; if feasible update UB, if UNSAT mark individual II, only raise LB after contiguous proof. No binary search assumption. Freeze selection policy.
- **Kiểm:** nonmonotone feasible-set toy, out-of-order UNSAT, timeout cannot close gap, final exact certificate.
- **Đo:** ALL18 + TIME/OPT; order of trials, time to incumbent/proof, gap timeline, vs ascending exact and F08.

### F05 [A] — Adaptive timeout
- **Thiết kế:** predeclare per-II budgets based on domain size/solver progress, bounded restart/continuation and global budget; for exact claim unresolved lower IIs must eventually be proven UNSAT or output gap, never skip as infeasible. Compare uniform budget at same total wall cap.
- **Kiểm:** hard lower II timeout with feasible higher, unknown retention, cumulative elapsed accounting, resume same candidate safely.
- **Đo:** ALL18 + TIME/MEM; feasible/proof completion rate, timeout distribution, incumbent/gap at equal budget.

### F06 [A] — Anytime mapping
- **Thiết kế:** maintain persistent validated incumbent and certified LB, checkpoint after each improvement; interleave heuristic and exact lower-II work under budget. At deadline output best witness+proof scope/gap. Validate every incumbent before publishing.
- **Kiểm:** interruption mid-solve, corrupted checkpoint, no incumbent, nonmonotone II, replay monotonic UB improvements and valid LB.
- **Đo:** ALL18 + OPT/MEM; quality-vs-time curves at fixed milestones, recovery, time first/best/proof; compare pure exact and heuristic cohorts.

### F07 [A] — UNSAT-driven search
- **Thiết kế:** use proven recurrence/resource/connectivity certificates and cores to identify necessary impossibility at candidate II, reuse structural lemmas only when valid for next II. Try targeted strengthening of relaxation and explain why; no extrapolate one UNSAT to range without proof.
- **Kiểm:** change modulo relation at larger II, assumptions core, lemma certificate, nonmonotone examples, invalid proof rejection.
- **Đo:** ALL18 + TIME/SPACE; certified skipped II, lemma reuse, core/cut cost, total proof time.

### G01 [S] — Same-II retry
- **Thiết kế:** audit Stage4 same-II retry and compare policy ablation `increase-on-proved-RA-failure` (author-like control, label not actual author code) vs exhaustive same-II sound block; include bounded retry as heuristic comparator. Check actual paper/thesis behavior. Complete RA infeasibility required for blocking; retain UNKNOWN.
- **Kiểm:** construct RA case first mapping fails then another valid same II, all fail, allocator unknown, verify exact no-good excludes only failed mapping(s). Independent oracle for RA.
- **Đo:** R12 + RA with enough real retry events; II, mappings blocked, retries, time/RAM; if no event report zero observed benefit not invented win.

### G04 [S] — Lazy RA constraints
- **Thiết kế:** defer expensive RA constraints, solve placements then validate allocation; add exact placement no-good or verified conditional register-capacity cuts at same II, incremental solver. Compare full-block baseline with specific cuts; integrate with G05 only after proof of stronger cuts.
- **Kiểm:** wrap live ranges, optional ROUT/register decisions, proved failure vs heuristic failure, cut validity for all affected mappings, termination finite.
- **Đo:** R12 + RA/ISA matched contract; initial/final clauses, RA rounds, rejected maps, II, RAM/time; scope abstract vs physical separately.

### G05 [S] — RA conflict learning
- **Thiết kế:** derive unsatisfiable subset of register demands/placement conditions from exact allocator (verified interference clique >R, exact coloring UNSAT core, mandatory lifetime overlap). Learn clause blocking only sufficient cause, not unrelated placements. For core include all conditions determining lifetime/destination choices; if proof weak fallback full-map no-good. Compare G01/G04.
- **Kiểm:** same graph different destination/routing can relieve pressure, non-clique coloring infeasible, minimal core not required, independent recheck cut under small enumeration. No global block on RA UNKNOWN.
- **Đo:** R12 + RA high-pressure designed cases; core/cut sizes, eliminated mapping count where enumerable, calls/II/proof time, memory; novelty prior-art check (Benders/lazy SMT/RA literature).

### G02 [A] — Register-aware scheduling
- **Thiết kế:** add sound pressure bounds or prefer shorter mandatory local lifetimes during placement; hard restrictions only if necessary and proved. Test soft ordering vs hard safe constraints separately, compare register-oblivious same-II baseline.
- **Kiểm:** RF vs ROUT alternatives, multi-consumer lifetime, wrap and R0/1, pressure estimate not exact coloring. Same feasible set for exact.
- **Đo:** R12 + RA; pressure, RA success first map, failures, II, wall/RAM.

### G03 [A] — Integrated SAT + RA
- **Thiết kế:** joint placement, storage mode, register assignment variables and live intervals; enforce per-PE RF capacity, conflicts including iterations, source/destination semantics. Start M_abstract with exact small oracle; physical variant only aligned L01–03. Compare joint eager vs separated retry vs lazy RA.
- **Kiểm:** same value fanout, overlapping wraps, multi-period liveness, zero registers, alternative storage, sound+complete projection to independent allocator. No fake ISA equivalence.
- **Đo:** R12 + RA/OPT; vars/clauses added, RA rounds avoided, II/proof time/RAM and scale; model boundary explicit.

### G06 [A] — Lifetime minimization
- **Thiết kế:** at fixed feasible II minimize total/maximum storage lifetime (or prefer short intervals with solver hints), exact secondary objective via PB/iterative bounds if available. Distinguish lifetime proxy vs true RF demand and time objective.
- **Kiểm:** wrap, multi-use max consumption, iteration distance, equal II but different RF allocation; independently compute objective, prove optimum if claimed.
- **Đo:** R12 + OPT/RA; lifetime distribution, peak RF, RA success, II unchanged, extra optimization time.

### G07 [A] — Register reuse
- **Thiết kế:** audit allocator's existing reuse; implement interval/periodic conflict-aware reuse of a physical register for noninterfering values, with exact coloring fallback. Avoid reuse solely because source operations in distinct modulo slots. Compare allocation policy, not changed semantics.
- **Kiểm:** cyclic live ranges, boundary read/write semantics, same value reused, two values overlap different iterations; exact RA oracle.
- **Đo:** R12 + RA; RF count and pressure, feasible allocation rate, RA time, actual output validity; ALREADY_IMPLEMENTED if no new factor.

### G11 [A] — Alternative graph coloring
- **Thiết kế:** compare current allocator with greedy order, DSATUR, exact backtracking/branch-and-bound; heuristic coloring failure UNKNOWN, exact method required before infeasibility block. Use identical independently derived interference graph and validate color assignment. Consider periodic model if graph abstraction incomplete.
- **Kiểm:** triangle, odd cycle, clique, graph colorable despite greedy failure, empty graph, R=0, exact small brute force; compare full witness.
- **Đo:** R12 + RA; allocator time, colors, success, exact UNSAT proof; end-to-end II and retry overhead.

### G12 [A] — SAT-based RA
- **Thiết kế:** per value/register Boolean assignment exactly-one, conflict edge forbids equal color, RF per PE; use symmetry color anchor if safe, incremental R queries only with proven guard; derive proof/cert for infeasible instance. Compare same conflict graph to G11 exact allocator.
- **Kiểm:** all tiny graph colorings, R bounds, multi-period interference, color decoder; graph extraction separately validated.
- **Đo:** R12 + RA; RA vars/clauses, proof cost, total mapping time and success; not call full joint SAT G03.

### G13 [A] — Register pressure bounds
- **Thiết kế:** compute live value pressure over cyclic time and PE conditional on mapping, use interval event sweep or necessary max overlap; for partial mappings only unavoidable demands. Use as quick RA reject if >R with exact interference semantics, otherwise no claim colorable. Compare pressure filter on/off.
- **Kiểm:** half-open intervals/read-write order, period wrap and multiple overlapping instances, non-clique graph coloring, ROUT alternative; proof certificate.
- **Đo:** R12 + RA; prefilter rejection rate, time saved, bound tightness vs actual colors, cost.

### G14 [A] — Routing-register tradeoff
- **Thiết kế:** explicit storage/forwarding choices within compatible contract; joint constraints ensure a value takes a legal path and legal destination, storage cost vs route occupancy. At fixed II compare routing-only/RA-only/joint choices; avoid allowing hardware impossible ROUT+IR.
- **Kiểm:** multi-hop with waiting, fanout, output destination, RF capacity and link conflicts; independent physical oracle if claiming P.
- **Đo:** R12 only if same abstract alternatives + R/ROUTE/RA matched control; II, RF pressure, route hops/slots, runtime and energy proxy not actual energy.

### H01 [A] — Routing nodes
- **Thiết kế:** introduce explicit virtual route nodes or optional edge subdivisions with correct latency, iteration distance, PE occupancy and value identity; bound route count/length for claimed scope; preserve original operation graph and map route nodes separately. Compare routing-enabled vs disabled under same hardware and input workload.
- **Kiểm:** path reconstruction, consumer correct value and timing, route node resource, distance sum, no cycles causing phantom data. Tiny path oracle.
- **Đo:** R model core 6 graphs at 4×4 plus ROUT (2–5 grids), R4/10 if RF applies; II, hops, extra nodes/slots, time/RAM, scope vs original no-routing. Paper p16 motivation.

### H02 [A] — Multi-hop routing
- **Thiết kế:** time-expanded space-time graph (PE, slot/absolute offset), directed neighbor hops and legal hold/storage; path per dependency with causality and capacities; use bounded path enumeration first or flow formulation. Explicitly model forwarding latency and wrap, no teleportation.
- **Kiểm:** 2+ hops, impossible deadline, repeated resource slot across iterations, link/PE collisions, source/dest data identity, independent path validator.
- **Đo:** R matched suite + ROUT distances/topology; feasible II/gap, path lengths, congestion, mapping time/RAM.

### H03 [A] — SAT-based routing
- **Thiết kế:** Boolean route edge/time or route-path choices, flow conservation/connectivity and source/sink gating by placement, temporal ordering eliminates invalid cycles, capacity per link/PE/time. Start tiny bounded route model; prove mapping projection within declared bound. Compare H01/H02 alternative representation.
- **Kiểm:** disconnected flow cycles, split flow without support, two nets sharing exclusive slot, fanout policy, witness reconstruct full routes.
- **Đo:** R suite + ROUT; routing vars/clauses, solved count, II, route validity, memory/time.

### H05 [A] — Congestion-aware routing
- **Thiết kế:** model link/PE route capacity as hard constraint, estimate congestion to guide path/placement choices or minimize peak utilization at fixed II. Compare neutral valid router vs congestion hints/cost; don't silently drop capacity to gain speed.
- **Kiểm:** two values conflicting at same link/time, permitted multicast vs distinct net, wrap, bottleneck, objective independently recomputed.
- **Đo:** R suite + ROUT dense traffic; conflict counts, max/mean link load, II/gap, time and routes.

### H07 [A] — Joint placement-routing
- **Thiết kế:** integrate operation placements and route choices in one solver, compare sequential place-then-route (with sound retry) vs joint; optional decomposition with route feasibility subproblem and valid cuts. Ensure same routing bound/contract for comparisons.
- **Kiểm:** mapping locally valid but impossible route, rerouting makes alternate mapping feasible, route/operation occupancy conflict, exact completeness within bounded model.
- **Đo:** R suite + ROUT/RA; placement retries, route calls, II/proof, build/solve/RAM.

### H08 [A] — Adaptive routing
- **Thiết kế:** start direct mapping as relaxation? Direct-only is restriction, so direct UNSAT does NOT prove route-enabled UNSAT. Use direct solution for incumbent, then selectively activate route possibilities or widen complete route bound; exhaustive final model for exact claim. Compare always-on routing.
- **Kiểm:** route-only feasible instance, direct success but better II with routes, activation guard, bound-completeness, shared resource effects.
- **Đo:** R suite + ROUT mixed direct/remote; route activations, first/best/proof time, memory, II and route cost.

### H09 [A] — Register-assisted routing
- **Thiết kế:** explicit wait/store/forward transitions supported by architecture, allocate RF for held route values with correct lifetime; model ROUT vs local register output constraints. Compare no-wait vs legal buffered routing within declared scopes.
- **Kiểm:** delayed consumer, wait conflict, R0, overlapping periods, read/write order, physical output restrictions; independent path+RF validation.
- **Đo:** R/P-aligned suite + ROUT/RA; buffered path feasibility, RF pressure, II, hops and time/RAM.

### H10 [A] — Topology-aware placement
- **Thiết kế:** score placement candidates by actual topology distance/degree/ports and dependency weight; use hints or soft objective, safe eligibility only if proved. Compare neutral placement on torus, mesh, asymmetric topology in separate matched cohorts.
- **Kiểm:** shortest distance not sufficient for contention/timing, wrap, fixed IO, obstacles, no hard heuristic pruning in exact mode.
- **Đo:** ALL18 if same topology + R/H SPACE; placement locality, route feasibility, solver effort, II/gap, cross-topology descriptive.

### I08 [S] — CEGAR
- **Thiết kế:** general abstraction-refinement framework: choose a formally relaxed master (e.g. omit C3 retention/RA), independent full-model oracle, refine with valid counterexample clauses, repeat. Define abstraction map and finite progress. D17/G04 can be instances; compare multiple refinement strategies (pair cut vs stronger verified core) not count identical run as novel CEGAR.
- **Kiểm:** spurious SAT, complete relaxation UNSAT, oracle UNKNOWN, each refinement sound, finite domain termination, final full validation.
- **Đo:** ALL18 + MEM/RA; iterations, cut count, initial/final size, SAT/UNSAT proof time, RAM; compare eager and lazy variants.

### I01 [A] — SMT formulation
- **Thiết kế:** integer PE/offset/modulo variables in Z3 or verified backend, finite domains, all-different/occupancy and implication constraints for timing/connectivity/retention; use exact arithmetic. Compare fixed-II semantics to CNF reference before min-II. No CNF counts from SMT assertions.
- **Kiểm:** decode modulo and negative offsets, non-unit latency/distance, preservation and RA when modeled, tiny projection, solver UNKNOWN separate.
- **Đo:** ALL18 relevant scope + TIME/MEM; assertion/AST counts, build/solve/RAM, II/proof, separate solver environment.

### I02 [A] — ILP/MILP formulation
- **Thiết kế:** binary placement variables and linear capacity, pairwise conflict or linearized support/retention; if integer time variables use valid finite big-M or indicators. Choose available no-extra-cost solver (verify license/API), minimize II by fixed-II sequence or proven joint formulation. Record MIP gap/status.
- **Kiểm:** integrality/feasibility tolerances, reconstruct exact integer witness, big-M sound bounds, tiny exact comparison, solver infeasible vs time-limited.
- **Đo:** ALL18 scope + MEM; binary/continuous vars, rows/nonzeros, build/solve/RAM, proof and success.

### I03 [A] — Constraint Programming
- **Thiết kế:** finite-domain placement tuple or PE/time variables, table constraints for allowed pairs, all-different/resource capacity, retention implications; use available CP engine with actual propagation. Compare table vs derived propagators; fixed-II exact search first.
- **Kiểm:** domain tuples, occupancy wrap, incomplete solver status, independent oracle, exact tiny. No claiming CP implementation if only pseudocode.
- **Đo:** ALL18 + TIME/SPACE; domain reductions, propagations/nodes, time/RAM, SAT/UNSAT outcomes.

### I04 [A] — CP-SAT
- **Thiết kế:** use OR-Tools CP-SAT or available documented equivalent; integer time + Boolean reification, modulo via supported equality/channeling, exactly-one/at-most-one, table or forbidden assignments, retention. Pin solver workers/seed; fixed II and explicit optimization modes separate.
- **Kiểm:** reified constraints both directions as needed, model decode, solver status OPTIMAL/FEASIBLE/INFEASIBLE/UNKNOWN mapping, no wrong objective proof; tiny exact.
- **Đo:** ALL18 + MEM/OPT; model constraints/vars, build, search stats/time/RAM, proof rate.

### I05 [A] — Pseudo-Boolean
- **Thiết kế:** express cardinality, resource capacities and weighted demands as PB inequalities; compare native PB solver or documented PB→CNF encodings with C1/C2/C3 fixed. Extend to secondary objectives only separately. Record actual API and encoding count.
- **Kiểm:** coefficients, ≤/≥ direction, negative literals, bounds, projected models, UNSAT proof scope; no fake native support.
- **Đo:** ALL18 + MEM/OPT; PB constraints, actual CNF if encoded, solve/time/RAM, objective exactness.

### I07 [A] — Benders decomposition
- **Thiết kế:** master chooses schedule/placement subset; subproblem checks spatial, routing or RA feasibility; derive logic-based Benders cuts from sufficient conflict conditions. Start full-map no-good as safe baseline; stronger cut proof mandatory, compare G05/I08. Finite master space for exact termination.
- **Kiểm:** subproblem UNSAT vs UNKNOWN, interface consistency, cut valid for all master assignments satisfying cause, objective/bounds correctness.
- **Đo:** ALL18 depending decomposition + RA/ROUTE/MEM; master/subproblem iterations, cut strength/cost, time/RAM; report shared technique rather than duplicate novelty.

### I09 [A] — Graph matching
- **Thiết kế:** given candidate schedule, map time-expanded DFG to allowed PE/time graph with subgraph monomorphism/CSP and occupancy, retention constraints; matching alone may not model all semantics. Use exact matcher as spatial subproblem with proof or relaxation, handle nonedge vs edge requirements correctly.
- **Kiểm:** non-induced vs induced matching, directed edges, repeated slot, compatible graph but invalid retention, disconnected graph; independent full validator.
- **Đo:** ALL18 relevant + SPACE/MEM; matches checked, spatial time, memory, schedule retries; compare CNF same contract.

### I10 [A] — Space-time decoupling
- **Thiết kế:** temporal master solves offsets/II with necessary resource constraints, spatial subproblem maps PEs and retention; feedback valid cuts when impossible, avoid enumerate all equivalent temporal solutions. Read and reproduce only relevant MonoMap concepts with citation, not claim novelty of separation itself. Compare joint CNF and conditional ablations of temporal/spatial encoding.
- **Kiểm:** temporally feasible but spatial UNSAT, multiple schedule alternatives, correct feedback, preserve full domain; compare tiny exact projection.
- **Đo:** ALL18 + TIME/SPACE/MEM; temporal/spatial time, iterations, proof completeness, RAM, II; compare actual MonoMap only if compatible pinned artifact.

### J12 [S] — Hybrid heuristic-exact
- **Thiết kế:** reusable heuristic module (greedy + bounded local improvements if available) provides valid incumbent and soft variable hints; exact solver remains proof authority. Distinguish F08 orchestration from heuristic design quality; evaluate same heuristic standalone Q and hybrid exact. No duplicate identical F08 run counted as separate gain.
- **Kiểm:** heuristic invalid/failure, lift to exact domain, validation before use, no hard prune without proof; compare exact output.
- **Đo:** ALL18 + OPT/SPACE; first/best/proof time, gap, heuristic overhead, conditional effect of hints vs UB only.

### J01 [A] — Greedy mapping
- **Thiết kế:** order by criticality/domain size/degree; select legal candidate minimizing conflict/pressure/locality, bounded backtracking or restart with deterministic seed. Check all constraints at final, label Q unless exhaustive. Use as J12/F02 primitive.
- **Kiểm:** greedy dead end despite feasible mapping, conflict and retention, all-valid witness, seeded repeatability; fail UNKNOWN not UNSAT.
- **Đo:** ALL18 scope + SPACE/OPT; valid success, II/gap, time to first map, compare exact same budget as separate Q table.

### J02 [A] — Local search
- **Thiết kế:** start validated or partial placement, neighbors move/swap PE/time, penalty for violations and objective; bounded iterations/restarts, keep only validated best witness. Incremental cost updates verified against full recomputation; optional repair RA.
- **Kiểm:** local minimum, move changes wrap/lifetime, penalty zero iff modeled constraints valid, no invalid incumbent. Seed and budget pinned.
- **Đo:** ALL18 + OPT/RA; improvement curve, accepted moves, success/gap, cost per move, memory.

### J03 [A] — Large neighborhood search
- **Thiết kế:** from incumbent, freeze subset of nodes and release critical/conflicting region; exact subsolver repairs/optimizes within neighborhood under time budget; adapt size predeclared. Neighborhood UNSAT means only restricted subproblem infeasible. If no incumbent use J01 or bounded exact initial.
- **Kiểm:** fixed assignments/assumptions, release correct variables including dependent storage, restricted proof not global, validate every solution.
- **Đo:** ALL18 + OPT/MEM; neighborhood size, calls, quality/time curve and gaps, compare J02 and pure exact.

### K01 [S] — Streaming CNF
- **Thiết kế:** generator yields clauses directly to supported solver add/append API in bounded chunks; avoid simultaneously retaining full Python list and solver copy. Preserve clause hash/order where possible, count incrementally and optionally spool DIMACS to disk for reproducibility within cap. Compare V1 eager storage vs streaming identical logical CNF.
- **Kiểm:** empty clause, generator exception midway, chunk boundaries, counts/hash, deterministic replay, solver finalization and cancellation; identical fixed-II outcomes.
- **Đo:** ALL18 + MEM (sha11, gsm1, FullRA stringsearch); phase peak RAM, loading overhead, disk usage, solve time; don't claim smaller CNF if unchanged.

### K02 [S] — Compact clause storage
- **Thiết kế:** use packed int arrays/flat buffer+offsets or DIMACS spool instead of nested Python objects where backend allows; compare memory layout with same formula and loading strategy. Estimate memory before allocating, respect disk cap. No lossy compression of literal sign/ID.
- **Kiểm:** int width/overflow, negative literals, empty clause, random serialize/deserialize, identical order/hash/counters, actual backend support.
- **Đo:** ALL18 + MEM; bytes per literal, Python vs solver peak, conversion cost, runtime; separate K01 streaming effect.

### K03 [S] — Remove duplicate structures
- **Thiết kế:** inspect object lifetime/profile; eliminate redundant candidate copies, duplicated relation/occupancy caches, retained CNF after solver load, duplicate maps; use shared immutable refs and release phase-local memory. Distinguish logical duplicate clauses D19 from storage duplication.
- **Kiểm:** no mutable alias corrupting index, references needed for witness decode preserved, garbage collection/peak measurement, exact same semantics and outputs.
- **Đo:** ALL18 + MEM; object counts, retained memory at phase boundaries, peak/RAM and time, source of savings measured.

### K10 [S] — Adaptive encoder selection
- **Thiết kế:** dispatch domain path/AMO/C3/streaming based on precomputed structural features (domain size, support density, estimated literal count, memory budget). Start transparent rule table derived from pilot, freeze before holdout; compare best fixed alternatives and oracle upper envelope only descriptive. Do not overfit six graphs.
- **Kiểm:** every chosen encoder approved and equivalent, fallback on unsupported model, deterministic decisions, no hidden contract change; holdout synthetic/real config separation.
- **Đo:** ALL18 + MEM varied structure; selection accuracy/regret vs fixed, overhead, memory budget success, robustness; combine D09/D13/C03 only after isolated tests.

### K04 [A] — Cache intermediate results
- **Thiết kế:** cache SCC, timing/adjacency support, normalized domains or retention patterns using keys including graph/model/topology/II/horizon/R/features; bounded LRU or immutable shared cache, distinguish cold/warm runs. Reuse across iterations only if invariant.
- **Kiểm:** changed II/R/graph invalidates key, hash collision handling, cache eviction, no stale compatibility; compare cold no-cache result.
- **Đo:** ALL18 + repeated fixed-II/related queries; hit rate, cache size, cold/warm wall, memory overhead; do not compare warm vs cold as fair speedup.

### K05 [A] — Bitset representation
- **Thiết kế:** represent placement domains/compatibility/neighbors as Python int bitsets or packed vectors, use AND/intersection and popcount for AC/support enumeration; sparse alternative for low density. Map stable indices to candidates; compare same AC/encoder logic.
- **Kiểm:** empty bitset, highest bit, sparse holes, wrap, index remap after pruning, relation equality vs sets.
- **Đo:** ALL18 + MEM density sweep; memory, operation counts/time, domain pruning and generation cost.

### K06 [A] — Efficient graph structures
- **Thiết kế:** use compact adjacency CSR/indexed arrays or tuple lists, topological/SCC caches, avoid repeated dict traversal; preserve edge multiplicity and metadata. Profile before selecting changes. Compare graph parsing/traversal only vs end-to-end separately.
- **Kiểm:** ordered operands, directed multiedges, self-loop, disconnected graph, latency/distance preservation, canonical digest unchanged.
- **Đo:** ALL18 + MEM large sparse/dense; parse/traversal time, bytes/node/edge, total runtime and RAM.

### K09 [A] — Memory-budget-aware solving
- **Thiết kế:** estimate clause/literal/solver footprint from actual pilot; select compact/lazy/streaming encoding before risky allocation; if exceeding budget safely return UNKNOWN_RESOURCE or switch equivalent approved strategy, never claim UNSAT. Adaptive abort with persisted state and exact fallback where possible.
- **Kiểm:** underestimated RAM, cap signal, fallback equivalent, no half-loaded solver acceptance, no infinite retries, manifest and cleanup.
- **Đo:** ALL18 + MEM separate 2/4/8GiB sensitivity; OOM prevention, valid success at equal cap, estimator error, overhead, deadline behavior.

### L01 [S] — ISA-aware mapping
- **Thiết kế:** construct explicit contract from owner paper p18–19 Fig9/Table5 and pinned Original implementation/actual hardware source; preserve opcode, ordered operands, constants, live-in/out, memory semantics, legal destination and prologue/kernel/epilogue; add only validated restrictions. Build native witness checker or interpreter for supported subset independent of emitter. Start with bit-count1 and simple arithmetic fixtures, then all supported graphs.
- **Kiểm:** execute 5 assembly mutations in §3, missing init/fini, wrong immediate/operand/order/branch, register bounds and dataflow. Check actual outputs on small inputs against reference semantics if interpreter available. Partial coverage label, not complete ISA certification.
- **Đo:** P aligned or PHYSICAL_PARTIAL R12 + ISA; compatibility coverage, II and mapping success, validation scope, compare Original only when same semantics; abstract results separate. Mandatory prerequisites for physical claims, not automatically a speed improvement.

### L02 [S] — Branch-aware mapping
- **Thiết kế:** inspect Original branch-at-cycle-II−1 rule (reported Mapper/mapper.py lines285–290, verify) and actual control semantics. Add explicit branch timing constraint in physical/author-compatible model, test whether global phase rotation suffices under abstract model vs real constraints. Compare V1 abstract, branch-only extension and full P as separate contracts.
- **Kiểm:** bit-count1 at II3/4, native C3 failure before solver vs RA, phase shift and branch conditional polarity/target, multiple branches/livein/out. Do not infer physical equivalence from one branch condition.
- **Đo:** R12 applicable branch graphs + ISA, original diagnostic; branch cycle, solver calls/II outcomes, cause of mismatch; no direct cross-contract rank.

### L03 [S] — Physical register model
- **Thiết kế:** define RF count, ROUT/IR/output semantics, read/write order, live ranges across periodic schedule, single destination and fanout legality; implement exact RA checker/allocator or independent simulation for supported physical subset. Align with actual hardware and Original constraints; differentiate M_abstract, M_isa_conservative/general if existing. Don't silently strengthen/narrow V1.
- **Kiểm:** invalid register tokens including R999, init missing, wrong source vs ROUT, multi-use, wrap, branch and live-out, exact small oracle; prove physical checker limitations explicitly. Validate emitted assembly not only abstract witness.
- **Đo:** P aligned R12 + ISA/RA; II, RF pressure, actual validation scope, failures vs Original; if cannot align, report blocked for fair fullRA comparison.

### L04 [A] — Heterogeneous PE
- **Thiết kế:** architecture descriptor with PE-specific supported ops/latency/resource types, allowed placement filters, C2 capacity and adjacency; homogeneous configuration recovers reference. Compare pruning and resource bounds within identical heterogeneous contract. Synthetic only unless actual hardware verified.
- **Kiểm:** unsupported opcode, heterogeneous eligibility overlaps, sparse type, symmetry broken by PE types, tiny exact.
- **Đo:** H extension SPACE + core graphs with declared operation metadata; success/II and bounds under different resources, separate model comparison.

### L05 [A] — Multi-cycle operations
- **Thiết kế:** distinguish latency from initiation/occupancy duration (pipelined vs nonpipelined), model slot footprints across modulo boundary and dependence latency, adjust ResMII. Preserve unit baseline case. No assume latency alone equals PE busy cycles.
- **Kiểm:** duration>II, pipeline capacity, wrap overlapping iterations, latency/distance edge, tiny exact and valid witness.
- **Đo:** H/TIME extension + core graphs only with known or declared synthetic latencies; II/throughput, occupancy, clause count/time.

### L06 [A] — Memory-port constraints
- **Thiết kế:** model per-column/PE/global read/write ports, capacities per modulo slot, legal load/store placement, ordered memory dependencies; derive necessary port lower bound. Use actual architecture evidence for physical claim, synthetic capacity variants otherwise. Don't drop memory semantics from graph.
- **Kiểm:** two loads same exclusive port, separate read/write vs shared port, dependence order/alias assumption, wrap, missing operation metadata.
- **Đo:** H/P extension ISA+SPACE memory-intensive fixtures, core eligible graphs; II, port usage/bottleneck, resource bounds/time; no physical claim if synthetic.

### L07 [A] — Interconnect bandwidth
- **Thiết kế:** define directed link/PE output capacity per cycle and multicast rules, add reservations for direct transfers and multi-hop when enabled. Separate capacity model from routing algorithm; compare same hardware with exact vs heuristic encoding, vary capacity in separate H cohort.
- **Kiểm:** simultaneous distinct values on link, shared same value, broadcast legal/illegal, wrap, bidirectional independence, path occupancy. Independent oracle.
- **Đo:** H/R ROUT/SPACE + eligible core graphs; II, max link demand, feasibility and runtime/RAM; scope separate.

### M01 [S] — Minimize II
- **Thiết kế:** audit exact minimum-II search of V1 and baseline author behavior; establish regression control for proof status, compare approved improved search/encodings under same objective. Use certified LB and validated UB, enumerate all lower II unless sound skip certificate. Existing objective not a new contribution.
- **Kiểm:** II=1 direct path, nonmonotone model, cap, timeout/OOM, valid higher incumbent, all lower proof evidence; exact TINY reference. If unchanged ALREADY_IMPLEMENTED with benchmark evidence.
- **Đo:** ALL18 + TINY/TIME; min-II, proof gap, time to proof, success, report distinction feasible vs proven. Any claimed lower optimum than exact V1 must be investigated.

### M02 [A] — Minimize latency
- **Thiết kế:** define latency for fixed loop trip count, prologue/kernel/epilogue and hardware timing assumptions; distinguish compiler schedule span from measured hardware runtime. At fixed II optimize verified schedule latency model (lexicographic), or separate objective tradeoff. Only actual simulator measurements called hardware latency.
- **Kiểm:** trip count 1/many, wrap, branch/prologue, independently compute latency from witness, known tiny optimum. No fake cycle time or energy.
- **Đo:** ALL18 applicable abstract proxy + OPT/P validated simulations; II, latency objective, optimization time and tradeoffs, same trip count/control.

### M03 [A] — Minimize makespan
- **Thiết kế:** define absolute normalized schedule span (e.g. max finish−min start using declared latency), fix II and optimize span with additional bound/SMT/PB. Prove normalization and objective invariant; compare arbitrary first feasible mapping vs exact secondary search. Distinguish actual kernel latency.
- **Kiểm:** disconnected shifts, negative offsets, recurrence and wrap, max/min finish off-by-one, exhaustive tiny objective.
- **Đo:** ALL18 + OPT/TIME; makespan at equal II, time to optimum, candidate domain effects, proof.

### M04 [A] — Minimize registers
- **Thiết kế:** at fixed II minimize max R per PE or total RF use (explicitly separate metrics), search R bounds or optimize assignment; monotone in R only if architecture truly nested. Compare exact RA and secondary solver; never change hardware RF capacity in same comparison unknowingly.
- **Kiểm:** physical vs abstract storage, max vs sum distinction, zero registers, cyclic overlap, tiny exact R optimum; valid witness for each R.
- **Đo:** R12 + RA/OPT with R sweep; minimal register demand, II, proof time, energy proxy only if defined.

### M05 [A] — Minimize routing
- **Thiết kế:** fixed II routing model minimize total route nodes/hops or max congestion, define separate costs (distinct value reuse policy); exact secondary objective with PB/ILP or bounded heuristic. Compare route feasible mapping without cost optimization under same R contract.
- **Kiểm:** cost reconstructed from paths, shared routes not double-counted, zero-hop/local transfers, tiny known optimum, capacity validity.
- **Đo:** R + ROUT/OPT; hops/slots/link load, II, extra runtime, tradeoff with register use.

### M09 [A] — Multi-objective optimization
- **Thiết kế:** lexicographic II→RF→makespan→routing (or preregister alternatives), compare weighted scalar objective only with explicit units/normalization; ensure priority II preserved when claimed. Fix prior optimum before secondary objective. Model-specific objectives only when meaningful.
- **Kiểm:** conflicting objectives, units/weights, tiny exact lex optimum, unknown primary optimum cannot claim full lex optimum; validate each witness/objective.
- **Đo:** ALL18 relevant + R/OPT; quality vector, proof status, runtime, tradeoffs, sensitivity; separate ranks by objective.

### M10 [A] — Pareto frontier
- **Thiết kế:** enumerate nondominated solutions for selected objectives (II, RF, makespan, route cost) via epsilon constraints or dominance cuts under finite declared bounds; keep validated objective vectors/witnesses; if timeout output partial frontier, not complete. Compare lex/weighted methods, avoid unbounded enumeration.
- **Kiểm:** tiny known Pareto set, duplicate vectors, dominated points, dominance cut soundness, completeness proof if all explored, partial gap labels.
- **Đo:** ALL18 relevant + OPT/R; frontier size/coverage, time/RAM, nondominated tradeoffs, output useful examples; do not combine incomparable models.

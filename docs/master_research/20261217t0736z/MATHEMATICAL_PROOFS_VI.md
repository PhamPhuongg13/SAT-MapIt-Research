# Mathematical Proofs — WP25

## 1. Model and notation

Let a DFG be a finite directed edge-labelled multigraph `G=(V,E)`. An edge is `(u,v,d)`, where `d` is its nonnegative iteration distance. Let a fixed-`II` placement be a function `P: V -> Q`, where each coordinate `q=(pe,cycle,iteration)` is one of the currently legal folded placement choices. The O6 formulation enforces the repository's C1–C4 constraints: (C1) exactly one placement for each operation; (C2) operation/resource occupancy; (C3) edge routing and folded-time/dependency legality; (C4) the model's remaining architecture/resource consistency constraints. The proof below treats C2–C4 by their semantic invariance under renaming operations and architecture nodes; the exact formulas remain those in `iter_compact_c3_clauses` and the surrounding O6 encoding.

For A1, let `RA(P)` denote the verified register-allocation predicate produced from the placement, the labelled dependency multigraph, hardware write semantics, value live ranges, per-PE interference graphs, and the configured register count. The result is not inferred from SAT alone: accepted witnesses pass the verified RA stage.

## 2. SB-Twin soundness

### Definition (structural twins)

Two distinct vertices `u,v` are twins when their incoming and outgoing multisets of `(other endpoint, distance)` incidences are equal, including self-loop distance labels, and there is no edge between `u` and `v`. A detected group is an independent subset of one such signature bucket. Thus, for every pair `u,v` in a group and every `w` outside the group, the edge multiplicity and distance-labelled incidences `u->w`, `w->u`, `v->w`, and `w->v` agree. This is exactly what the signature and independence check in `detect_structural_twin_groups` establish.

### Lemma 1 (twin permutations are labelled DFG automorphisms)

Every permutation `π` of one detected twin group, fixing all vertices outside it, preserves the edge multiset and every distance label.

**Proof.** Edges with both endpoints outside the group are fixed. By independence there are no edges between distinct group members. The loops at group members have the same labelled multiplicities by signature equality. For each outside vertex, the incoming and outgoing incidences to every group member are equal by the same signature. Therefore replacing a group endpoint by another member preserves each edge and distance with multiplicity. ∎

### Lemma 2 (C1–C4 placement feasibility is invariant)

Assume all members of a group have the same current set of legal coordinates `Q`, and C1 gives each operation exactly one selected coordinate. If `P` satisfies C1–C4, then `Pπ(x)=P(π(x))` (equivalently, exchange the selected coordinates of vertices under `π`) also satisfies C1–C4.

**Proof.** C1 is preserved because a permutation only reassigns the selected legal coordinate among vertices with the same coordinate set. C2 depends on the multiset of occupied coordinates/resources; the exchange leaves that multiset unchanged. C3 checks dependencies by labelled incidences. Lemma 1 preserves those incidences and distances, so every dependency check after exchange is the image of an existing check. C4 is likewise unchanged because it is a constraint on resource/architecture use of the selected coordinates and operation types are identical for exact structural twins under the repository model. In this code path no additional per-node type label participates in the twin signature; if the model is extended with operation-specific resource classes or side constraints, those labels must be added to the signature before this lemma applies. ∎

### Lemma 3 (A1 register-allocation feasibility is invariant)

Under the repository's A1 semantics, exchanging the placement coordinates of exact twins preserves RA feasibility.

**Proof.** By Lemma 1, each twin's dependency incidences, including producer/consumer identity outside the group and iteration distance, are identical. Under the exchange, every value associated with a twin is moved with its defining operation's placement. Its lifetime endpoints are induced by the same labelled incidence pattern and the same exchanged schedule coordinates. The per-PE live-range multiset is therefore permuted, and each interference edge is carried to an edge with the same endpoint relation on the correspondingly renamed values. Per-PE graph colorability with `R` registers is invariant under graph isomorphism: transport any proper coloring along the bijection. The repository's output-write rule is applied to the same multiset of write events after permutation and is also preserved. Therefore a feasible allocation exists before the exchange iff one exists after it. This is a feasibility argument; it does not claim that register numbers or concrete allocation dictionaries remain byte-identical. ∎

### Theorem 1 (SB-Twin preserves existence of a complete mapping)

Let `S` be the set of fixed-`II` placements satisfying C1–C4 and, in A1, `RA(P)`. If all groups passed to SB-Twin satisfy the detected structural-twin definition and common-coordinate-set guard, then adding the strict coordinate-order constraint for each group leaves the formula satisfiable iff `S` is nonempty.

**Proof.** Every satisfying assignment is still a valid placement after adding constraints, so the constrained set is a subset of `S`. Conversely, take any `P in S`. For one group of size `k`, sort the selected coordinates by the total order used in the code, and permute the group members so member `i` receives the `i`th coordinate. Lemmas 1–3 show this remains in `S`. Repeat independently for every disjoint detected group; disjoint permutations commute and preserve feasibility. The result has strictly increasing selected coordinate indices. Hence at least one representative of every feasible orbit satisfies the order. ∎

### Lemma 4 (ladder encoding is exact)

For a group of `k` one-hot variables over sorted coordinates `0..m-1`, the prefix ladder emitted by `iter_compact_c3_with_twin_sb` is satisfiable exactly when selected coordinate indices are strictly increasing; its size is `O(km)`.

**Proof.** The emitted prefix variables `p_i[j]` encode whether row `i` selected a coordinate at or before threshold `j` over its feasible interval. Implications `x_i[j] -> p_i[j]`, monotonicity `p_i[j] -> p_i[j+1]`, exclusion `x_i[j] -> not p_i[j-1]`, and links `x_(i+1)[j] -> p_i[j-1]` enforce that row `i+1` can select only after row `i`'s selected index. The one-hot C1 constraint makes the selected index unique, so these implications are both sound and complete for `index_i < index_(i+1)`. Prefix/suffix unit clauses restrict row `i` to indices `[i,m-k+i]`, which is implied by existence of room for `k` strictly increasing choices and does not remove any such tuple. There are at most `m` primary placement literals per row, at most `m` ladder variables per adjacent pair, and a constant number of clauses per literal/adjacent threshold, yielding `O(km)` variables and clauses. If `m<k`, the emitted empty clause correctly makes the group impossible to place injectively. ∎

## 3. SB-Stab orthogonality and soundness

Let `A` be the directed PE connectivity graph, `a` the unique PE to which exactly one DFG vertex `r` is pinned, and `Stab(a)` the subgroup of directed graph automorphisms fixing `a`. For any neighbor candidate `x` of `r`, the filter computes its orbit under `Stab(a)` and keeps a canonical representative. It runs only if every non-anchor vertex has identical cycle/iteration coordinates available on every PE; the target is selected outside twin groups.

### Lemma 5 (computed orbit classes are sound)

Every union performed by `compute_stabilizer_neighbor_orbits` is witnessed by an actual directed graph automorphism fixing `a`.

**Proof.** Backtracking constructs a bijection over all PEs, fixes `a`, and checks both outgoing and incoming adjacency equivalence against every already mapped vertex. On completion this is precisely preservation of the full directed adjacency relation. The union of `c` with its image is made only for a completed mapping. If the visit budget aborts search, the implementation returns all candidates, so no unproven equivalence is used. ∎

### Lemma 6 (an automorphism preserves a feasible placement under the uniform-domain guard)

For any `σ in Stab(a)`, applying `σ` to every PE coordinate of a feasible placement fixes the anchor and preserves placement feasibility and A1 RA feasibility, provided all non-anchor nodes have PE-uniform cycle/iteration domains and architecture constraints are exactly the directed connectivity constraints represented in `A`.

**Proof.** The anchor remains at `a`. By uniformity, every transformed non-anchor coordinate exists in that node's domain. Injectivity/occupancy is preserved by a PE bijection, and routing is preserved by adjacency automorphism. The complete per-PE schedule/value structure is merely renamed among PEs, so each interference graph and its coloring obligations are carried bijectively to a renamed graph. The A1 allocation result therefore has the same feasibility. ∎

### Theorem 2 (SB-Stab does not combine unsafely with SB-Twin)

Under Lemma 6's conditions, fixing the non-twin target `x` to the retained representative in its `Stab(a)` orbit preserves existence even when SB-Twin constraints are also active.

**Proof.** Given a solution where `x` occupies any orbit member `b`, choose a certified automorphism `σ` mapping `b` to the retained representative and apply it globally. This preserves feasibility by Lemma 6 and leaves `x` outside all twin groups. The transformed twin groups may no longer satisfy their canonical order because PE labels have changed. For each twin group, independently permute its member placements into the sorted coordinate order. Theorem 1 and Lemma 3 show this restores all SB-Twin constraints without changing the placement of `x`. Thus a solution satisfying both reductions exists whenever one did before. ∎

**Boundary.** The architecture automorphism test currently colors only directed connectivity, not PE type, latency, register-file capacity, or other heterogeneous labels. The theorem is conditional on those dimensions being uniform or added to the automorphism test. The uniform-domain condition is a runtime guard, not a theorem for arbitrary filtered domains.

## 4. Direction G selective soundness

### Theorem 3 (selection and fallback preserve exactness)

For inputs accepted by `_checked_graph` and `_checked_connections`, Direction G's structural feature dispatch does not alter the exact result of the selected backend, assuming the backend's documented exactness and the verified feasibility checker. If its pure-star constructive backend returns a validated feasible witness, that witness is feasible; if it returns unresolved, the wrapper falls back to O6+SB unless a valid lower bound already exceeds `max_ii`.

**Proof.** The dispatch features (`pure_star`, degree, density, and PE degree) determine which backend/propagation is invoked but do not themselves remove candidate placements. Selective B2 is a sound domain filter by its arc-consistency implications and the implementation invokes exact O6 on the remaining domains for each II. The no-B2 route invokes O6+SB, whose symmetry reductions are covered above and whose exact solver searches the requested II range. For a pure star, the constructor output is returned as feasible only after its mapper's validation path certifies it; an unresolved result does not imply infeasibility and triggers exact fallback. The fanout lower bound is used to start search at a certified lower bound; if it lies past the caller's range, the result is search-limit/range-exhausted, not a feasible mapping claim. ∎

This theorem is about preservation of solver correctness, not a proof that any dispatch feature improves runtime on unseen workloads. It also assumes the B2 propagator remains sound for all supported resource/register semantics.

## 5. Direction I single-cycle recurrence lower bound

### Theorem 4 (`ceil(L/D)` lower bound)

Consider a directed simple recurrence cycle containing `L` operation nodes, each with unit execution latency. Let its total iteration distance be `D>0`. In a legal modulo schedule with initiation interval `II`, let `t_i` be the integer start time of operation `i`; each cycle edge with distance `d_i` imposes `t_{i+1} - t_i >= 1 - d_i II`. Summing the `L` inequalities around the cycle cancels all start times and gives `0 >= L - D II`. Therefore `II >= ceil(L/D)`.

**Proof.** Sum `t_(i+1)-t_i >= 1-d_i II` over all edges. The left side telescopes to zero. The right side is `L - II Σd_i = L-D II`. Thus `D II >= L`; since II is integral and positive, `II >= ceil(L/D)`. ∎

### Theorem 5 (Direction I's skip is safe within its recognized class)

When `_single_directed_cycle` recognizes one cycle, summing its edge distances gives `D`; if `D>0`, beginning the II loop at `max(min_ii,ceil(L/D))` cannot skip a feasible II below that value. If `D=0`, the cycle is infeasible under positive unit latency.

**Proof.** The recognized graph has exactly one outgoing and one incoming edge at each vertex and the traversal visits every vertex before returning to the start, so the cycle contains all `L=len(nodes)` operations and all edges. Apply Theorem 4. If `D=0`, summed timing inequalities would give `0>=L`, impossible because `L>0`. For non-recognized structures the implementation uses `min_ii` and does not apply this bound. At each candidate, a failed/budget-exhausted constructive probe is followed by exact O6; a probe failure is therefore not treated as an infeasibility proof. ∎

**Scope note.** This proof assumes unit node latency and the stated modulo timing inequality. It does not prove a closed-form placement, route, or RA allocation. Those remain subject to the constructive search and exact verification. For non-unit latencies, use `sum(latency_i)` in the numerator; for multiple cycles, apply a valid bound per cycle and take the maximum only after proving all modeled timing semantics.

## 6. Proof status and verification boundary

These are paper proofs of the stated model-level claims, not machine-checked proofs. The source-level guards and validators are part of the proof assumptions. In particular, before publication, the final manuscript should quote the precise C1–C4 and A1 hardware semantics from the implementation, verify that no node-specific labels are omitted from twin signatures, and state that graph inputs with duplicate ordered edges such as `sqrt/isqrt321` are outside the strict input contract until normalized or explicitly supported. Historical differential oracle and validator results are reported in the WP15–WP23 records; this task did not rerun them.


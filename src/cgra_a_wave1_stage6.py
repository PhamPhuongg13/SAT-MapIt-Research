"""Stage 6 Wave 1 algorithms: DFG transforms, bounds, propagation, and compact structures.

Implements 18 experiment IDs:
A01, A04, A06, A07, A09, B01, B03, B06, B07, B08,
C05, C08, C09, C11, K04, K05, K06, K09.
"""

from collections import OrderedDict, defaultdict, deque
import copy
import hashlib
import heapq
from itertools import product
from math import ceil
from time import perf_counter

from pysat.solvers import Solver

from src.cgra_c3_stage6 import encode_c3_relation
from src.cgra_domain_stage6 import (
    _component_bounds,
    _weak_components,
    build_sparse_placements,
    tight_offset_time_domains,
)
from src.cgra_encoding_stage6 import (
    iter_amo_clauses,
    iter_factorized_c3_clauses,
    stream_solve_fixed_ii,
)
from src.cgra_fixed_ii_verified import decode_mapping
from src.cgra_min_ii_verified import (
    _check_int,
    _checked_connections,
    _checked_graph,
    compute_mii,
)
from src.cgra_propagation_stage6 import prune_placements
from src.cgra_verified import (
    build_L, encode_C1, encode_C2, folded_dependency_delay, inverse_fold, neighborhood_function,
)
from src.fixed_ii_reference import validate_mapping
from src.minimum_ii_domain import build_offset_problem
from src.register_allocator_verified import STATUS_PROVEN_FEASIBLE, STATUS_PROVEN_INFEASIBLE, STATUS_UNKNOWN


# =====================================================================
# A01: Redundant timing-edge detection in difference-constraint graph
# =====================================================================


def detect_redundant_timing_edges(nodes, edges, II):
    """Identify edges whose timing inequality is implied by alternate paths at ``II``.

    Operand, connectivity, and preservation semantics are retained separately for
    all edges; only timing-inequality redundancy is reported.
    """
    _check_int(II, 1, "II")
    nodes, edges = _checked_graph(nodes, edges)
    if not nodes:
        return {
            "infeasible": False,
            "certificate": (),
            "redundant_upper_edges": (),
            "redundant_lower_edges": (),
            "redundant_timing_only": (),
            "retained_adjacency_edges": (),
        }

    # Build indexed difference-constraint arcs per weak component.
    # For edge e_idx = (u, v, d):
    #   upper arc ('u', e_idx): u -> v with weight (1 - d) * II  (t_v - t_u <= (1-d)*II)
    #   lower arc ('l', e_idx): v -> u with weight d * II - 1    (t_u - t_v <= d*II - 1)
    diff_arcs = []
    for idx, (u, v, d) in enumerate(edges):
        diff_arcs.append((u, v, (1 - d) * II, ("u", idx)))
        diff_arcs.append((v, u, d * II - 1, ("l", idx)))

    potentials = dict.fromkeys(nodes, 0)
    pred = {}
    n = len(nodes)
    for step in range(n):
        updated = None
        for src, dst, w, tag in diff_arcs:
            cand = potentials[src] + w
            if cand < potentials[dst]:
                potentials[dst] = cand
                pred[dst] = (src, dst, w, tag)
                updated = dst
        if updated is None:
            break
        if step == n - 1:
            cur = updated
            for _ in range(n):
                cur = pred[cur][0]
            anchor = cur
            seen = set()
            cert = []
            while cur not in seen:
                seen.add(cur)
                s, d_node, _, tag = pred[cur]
                cert.append(edges[tag[1]])
                cur = s
            return {
                "infeasible": True,
                "certificate": tuple(reversed(cert)),
                "redundant_upper_edges": (),
                "redundant_lower_edges": (),
                "redundant_timing_only": (),
                "retained_adjacency_edges": edges,
            }

    adj = {node: [] for node in nodes}
    for src, dst, w, tag in diff_arcs:
        adj[src].append((dst, w + potentials[src] - potentials[dst], tag))

    def _alt_shortest(start, target, excluded_tag):
        if start == target:
            # Check non-empty alternate walk or trivial 0-length identity t_u - t_u = 0
            return 0
        dist = {start: 0}
        heap = [(0, 0, start)]
        seq = 0
        h_s = potentials[start]
        while heap:
            cur_d, _, u = heapq.heappop(heap)
            if cur_d != dist.get(u):
                continue
            if u == target:
                return cur_d - h_s + potentials[target]
            for v, red_w, tag in adj[u]:
                if tag == excluded_tag:
                    continue
                cand = cur_d + red_w
                if v not in dist or cand < dist[v]:
                    dist[v] = cand
                    seq += 1
                    heapq.heappush(heap, (cand, seq, v))
        return None

    redundant_upper = []
    redundant_lower = []
    redundant_both = []
    for idx, edge in enumerate(edges):
        u, v, d = edge
        upper_bound = (1 - d) * II
        lower_bound = d * II - 1
        alt_u = _alt_shortest(u, v, ("u", idx))
        alt_l = _alt_shortest(v, u, ("l", idx))
        is_u = alt_u is not None and alt_u <= upper_bound
        is_l = alt_l is not None and alt_l <= lower_bound
        if is_u:
            redundant_upper.append(edge)
        if is_l:
            redundant_lower.append(edge)
        if is_u and is_l:
            redundant_both.append(edge)

    return {
        "infeasible": False,
        "certificate": (),
        "redundant_upper_edges": tuple(redundant_upper),
        "redundant_lower_edges": tuple(redundant_lower),
        "redundant_timing_only": tuple(redundant_both),
        "retained_adjacency_edges": edges,
    }


# =====================================================================
# A04: Critical-path + fixed-II slack node ordering
# =====================================================================


def critical_path_node_order(nodes, edges, II):
    """Return a ``d=0`` topological ordering prioritized by critical path and fixed-II slack."""
    _check_int(II, 1, "II")
    nodes, edges = _checked_graph(nodes, edges)
    if not nodes:
        return []

    succ0 = {u: [] for u in nodes}
    pred0 = {u: [] for u in nodes}
    indeg0 = dict.fromkeys(nodes, 0)
    for u, v, d in edges:
        if d == 0:
            succ0[u].append(v)
            pred0[v].append(u)
            indeg0[v] += 1

    # Topological order to compute longest d=0 path height (downstream) and depth (upstream)
    q = deque(u for u in nodes if indeg0[u] == 0)
    topo = []
    rem_deg = dict(indeg0)
    while q:
        u = q.popleft()
        topo.append(u)
        for v in succ0[u]:
            rem_deg[v] -= 1
            if rem_deg[v] == 0:
                q.append(v)

    depth0 = dict.fromkeys(nodes, 0)
    for u in topo:
        for v in succ0[u]:
            if depth0[u] + 1 > depth0[v]:
                depth0[v] = depth0[u] + 1

    height0 = dict.fromkeys(nodes, 0)
    for u in reversed(topo):
        for v in succ0[u]:
            if height0[v] + 1 > height0[u]:
                height0[u] = height0[v] + 1

    domains, _, _ = tight_offset_time_domains(nodes, edges, II)
    slack = (
        {u: len(domains[u]) for u in nodes}
        if domains is not None
        else {u: 0 for u in nodes}
    )

    orig_idx = {u: i for i, u in enumerate(nodes)}
    heap = []
    for u in nodes:
        if indeg0[u] == 0:
            crit = depth0[u] + height0[u]
            heapq.heappush(heap, (-height0[u], -crit, slack[u], orig_idx[u], u))

    ordered = []
    while heap:
        _, _, _, _, u = heapq.heappop(heap)
        ordered.append(u)
        for v in succ0[u]:
            indeg0[v] -= 1
            if indeg0[v] == 0:
                crit = depth0[v] + height0[v]
                heapq.heappush(heap, (-height0[v], -crit, slack[v], orig_idx[v], v))
    return ordered


# =====================================================================
# A06: Exact DFG decomposition (weak components + 1-node separators)
# =====================================================================


def _find_articulation_points(comp, comp_edges):
    """Return 1-node separators splitting ``comp`` into edge-disjoint biconnected parts."""
    adj = {u: [] for u in comp}
    for eid, (u, v, _) in enumerate(comp_edges):
        if u != v:
            adj[u].append((v, eid))
            adj[v].append((u, eid))

    disc = {}
    low = {}
    time_counter = [0]
    edge_stack = []
    biconnected_edge_sets = []
    articulations = set()

    def dfs(u, parent_eid):
        disc[u] = low[u] = time_counter[0]
        time_counter[0] += 1
        child_count = 0
        for v, eid in adj[u]:
            if eid == parent_eid:
                continue
            if v not in disc:
                child_count += 1
                edge_stack.append(eid)
                dfs(v, eid)
                low[u] = min(low[u], low[v])
                if (parent_eid is None and child_count > 1) or (
                    parent_eid is not None and low[v] >= disc[u]
                ):
                    articulations.add(u)
                if low[v] >= disc[u]:
                    block = []
                    while True:
                        popped = edge_stack.pop()
                        block.append(popped)
                        if popped == eid:
                            break
                    biconnected_edge_sets.append(block)
            elif disc[v] < disc[u]:
                edge_stack.append(eid)
                low[u] = min(low[u], disc[v])

    for root in comp:
        if root not in disc:
            dfs(root, None)
            if edge_stack:
                biconnected_edge_sets.append(edge_stack[:])
                edge_stack.clear()

    return sorted(articulations, key=str), biconnected_edge_sets


def _mapping_interface(sub_nodes, sub_edges, mapping, II, exclude_nodes=()):
    """Compute occupied modulo slots and cross-PE protected slots for a sub-mapping."""
    excl = set(exclude_nodes)
    occupied = {
        (mapping[u][0], mapping[u][1] % II)
        for u in sub_nodes
        if u not in excl
    }
    protected = set()
    for u, v, d in sub_edges:
        pe_u, t_u = mapping[u]
        pe_v, t_v = mapping[v]
        if pe_u == pe_v:
            continue
        delay = t_v + d * II - t_u
        for step in range(1, delay):
            protected.add((pe_u, (t_u + step) % II))
    return occupied, protected


def _solve_piece_cnf(sub_nodes, sub_edges, connections, II, domains, horizon):
    """Build SAT solver and metadata for one subproblem."""
    sparse = build_sparse_placements(sub_nodes, domains, connections, II, horizon)
    var_info = sparse["var_info"]
    placements = sparse["placements"]
    next_var = sparse["next_var"]
    clauses, next_var = encode_C1(placements, next_var)
    clauses += encode_C2(placements, var_info, II, sub_nodes)
    c3_clauses, next_var = encode_c3_relation(
        placements, var_info, sub_edges, connections, II, next_var, mode="support",
    )
    clauses += c3_clauses
    slot_lits = defaultdict(list)
    for lit, (_, pe, cycle, iteration) in var_info.items():
        abs_t = inverse_fold(cycle, iteration, II, horizon)
        slot_lits[pe, abs_t % II].append(lit)
    return {
        "var_info": var_info,
        "placements": placements,
        "clauses": clauses,
        "next_var": next_var,
        "slot_lits": slot_lits,
        "horizon": horizon,
    }


def _iter_component_with_separator(
    comp, comp_edges, connections, II, domains, horizon, used_slots, used_protected, solver_name
):
    """Yield exact mappings for one component via 1-node separator split, or nothing if no split."""
    articulations, blocks = _find_articulation_points(comp, comp_edges)
    if len(comp) < 4 or len(blocks) < 2 or not articulations:
        return

    best_sep = None
    best_split = None
    best_imbalance = len(comp) + 1
    comp_set = set(comp)
    for sep in articulations:
        rem_adj = {u: [] for u in comp if u != sep}
        for u, v, _ in comp_edges:
            if u != sep and v != sep and u != v:
                rem_adj[u].append(v)
                rem_adj[v].append(u)
        seen = set()
        sides = []
        for u in rem_adj:
            if u in seen:
                continue
            q = deque([u])
            seen.add(u)
            part = []
            while q:
                x = q.popleft()
                part.append(x)
                for y in rem_adj[x]:
                    if y not in seen:
                        seen.add(y)
                        q.append(y)
            sides.append(part)
        if len(sides) >= 2:
            side_a = set(sides[0])
            side_b = comp_set - {sep} - side_a
            imb = abs(len(side_a) - len(side_b))
            if imb < best_imbalance:
                best_imbalance = imb
                best_sep = sep
                best_split = (sorted(side_a, key=str), sorted(side_b, key=str))

    if best_sep is None:
        return

    side_a, side_b = best_split
    nodes_a = [best_sep] + side_a
    nodes_b = [best_sep] + side_b
    set_a = set(nodes_a)
    edges_a = [e for e in comp_edges if e[0] in set_a and e[1] in set_a]
    edges_b = [e for e in comp_edges if e not in edges_a]

    prob_a = _solve_piece_cnf(nodes_a, edges_a, connections, II, domains, horizon)
    prob_b = _solve_piece_cnf(nodes_b, edges_b, connections, II, domains, horizon)
    sep_lits_a = prob_a["placements"][best_sep]
    sep_map_b = {
        prob_b["var_info"][lit][1:]: lit for lit in prob_b["placements"][best_sep]
    }

    yielded_any = False
    with Solver(name=solver_name, bootstrap_with=prob_a["clauses"]) as sa, Solver(
        name=solver_name, bootstrap_with=prob_b["clauses"]
    ) as sb:
        act_a = prob_a["next_var"]
        act_b = prob_b["next_var"]
        for sep_lit_a in sep_lits_a:
            sep_info = prob_a["var_info"][sep_lit_a]
            sep_pe, sep_cyc, sep_it = sep_info[1:]
            sep_abs_cyc = inverse_fold(sep_cyc, sep_it, II, horizon) % II
            sep_slot = (sep_pe, sep_abs_cyc)
            if sep_slot in used_slots or sep_slot in used_protected:
                continue
            sep_lit_b = sep_map_b.get((sep_pe, sep_cyc, sep_it))
            if sep_lit_b is None:
                continue

            act_a += 1
            cur_act_a = act_a
            base_assump_a = [cur_act_a, sep_lit_a]
            for s in used_slots | used_protected:
                for lit in prob_a["slot_lits"].get(s, ()):
                    if lit != sep_lit_a:
                        sa.add_clause([-cur_act_a, -lit])

            while sa.solve(assumptions=base_assump_a):
                model_a = sa.get_model()
                map_a = decode_mapping(model_a, prob_a["var_info"], II, horizon)
                occ_a, prot_a = _mapping_interface(nodes_a, edges_a, map_a, II, exclude_nodes=(best_sep,))
                occ_a_all, _ = _mapping_interface(nodes_a, edges_a, map_a, II)
                if prot_a & used_slots:
                    sel_a = [l for l in model_a if l > 0 and l in prob_a["var_info"]]
                    sa.add_clause([-cur_act_a] + [-l for l in sel_a])
                    continue

                forb_b_slots = used_slots | used_protected | occ_a_all | prot_a
                act_b += 1
                cur_act_b = act_b
                for s in forb_b_slots:
                    for lit in prob_b["slot_lits"].get(s, ()):
                        if lit != sep_lit_b:
                            sb.add_clause([-cur_act_b, -lit])
                while sb.solve(assumptions=[cur_act_b, sep_lit_b]):
                    model_b = sb.get_model()
                    map_b = decode_mapping(model_b, prob_b["var_info"], II, horizon)
                    _, prot_b = _mapping_interface(nodes_b, edges_b, map_b, II, exclude_nodes=(best_sep,))
                    if not (prot_b & (used_slots | occ_a)):
                        yielded_any = True
                        yield {**map_a, **map_b}, best_sep
                    sel_b = [l for l in model_b if l > 0 and l in prob_b["var_info"]]
                    sb.add_clause([-cur_act_b] + [-l for l in sel_b])
                sb.add_clause([-cur_act_b])
                sel_a = [l for l in model_a if l > 0 and l in prob_a["var_info"]]
                sa.add_clause([-cur_act_a] + [-l for l in sel_a])
            sa.add_clause([-cur_act_a])
    if not yielded_any:
        yield None, best_sep


def decompose_dfg_exact(nodes, edges, connections, II, *, solver_name="g3", use_separators=True):
    """Exact weak-component + 1-node-separator solver preserving global C2 and preservation."""
    _check_int(II, 1, "II")
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)
    if not nodes:
        return {"sat": True, "mapping": {}, "components": [], "separators": []}

    domains, horizon, neg_cert = tight_offset_time_domains(nodes, edges, II)
    if domains is None:
        return {"sat": False, "mapping": None, "components": [], "separators": [], "certificate": neg_cert}

    components = _weak_components(nodes, edges)
    node_to_comp = {u: idx for idx, c in enumerate(components) for u in c}
    comp_edges = [[] for _ in components]
    for e in edges:
        comp_edges[node_to_comp[e[0]]].append(e)

    comp_probs = [
        _solve_piece_cnf(comp, comp_edges[idx], connections, II, domains, horizon)
        for idx, comp in enumerate(components)
    ]

    separators_used = []

    def backtrack(idx, used_slots, used_protected, acc_mapping):
        if idx == len(components):
            return dict(acc_mapping)

        comp = components[idx]
        c_edges = comp_edges[idx]
        if use_separators:
            used_sep_path = False
            for sep_map, sep_node in _iter_component_with_separator(
                comp, c_edges, connections, II, domains, horizon,
                used_slots, used_protected, solver_name,
            ):
                used_sep_path = True
                if sep_node not in separators_used:
                    separators_used.append(sep_node)
                if sep_map is None:
                    return None
                occ, prot = _mapping_interface(comp, c_edges, sep_map, II)
                if not (occ & (used_slots | used_protected)) and not (prot & used_slots):
                    res = backtrack(
                        idx + 1,
                        used_slots | occ,
                        used_protected | prot,
                        {**acc_mapping, **sep_map},
                    )
                    if res is not None:
                        return res
            if used_sep_path:
                return None

        prob = comp_probs[idx]
        with Solver(name=solver_name, bootstrap_with=prob["clauses"]) as solver:
            for s in used_slots | used_protected:
                for lit in prob["slot_lits"].get(s, ()):
                    solver.add_clause([-lit])
            while solver.solve():
                model = solver.get_model()
                c_map = decode_mapping(model, prob["var_info"], II, horizon)
                occ, prot = _mapping_interface(comp, c_edges, c_map, II)
                if not (prot & used_slots):
                    res = backtrack(
                        idx + 1,
                        used_slots | occ,
                        used_protected | prot,
                        {**acc_mapping, **c_map},
                    )
                    if res is not None:
                        return res
                sel = [l for l in model if l > 0 and l in prob["var_info"]]
                solver.add_clause([-l for l in sel])
        return None

    mapping = backtrack(0, frozenset(), frozenset(), {})
    if mapping is not None:
        valid, reasons = validate_mapping(nodes, edges, connections, II, mapping)
        if not valid:
            raise AssertionError(f"Decomposed mapping invalid: {reasons}")
    return {
        "sat": mapping is not None,
        "mapping": mapping,
        "components": [tuple(c) for c in components],
        "separators": separators_used,
    }


# =====================================================================
# A07: Dependency-weight clustering + cluster-first heuristic mapper
# =====================================================================


def cluster_dfg_heuristic(nodes, edges, connections, II):
    """Dependency-weight agglomerative clustering + cluster-first heuristic mapper (never claims UNSAT)."""
    _check_int(II, 1, "II")
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)
    if not nodes:
        return {"found": True, "status": STATUS_PROVEN_FEASIBLE, "mapping": {}, "clusters": [], "II": II}

    # Build edge weights: d=0 gets weight 2, d>=1 gets weight 1
    pair_weight = defaultdict(int)
    for u, v, d in edges:
        if u != v:
            key = (u, v) if str(u) <= str(v) else (v, u)
            pair_weight[key] += 2 if d == 0 else 1

    max_cluster_size = max(2, min(len(nodes), max(2, len(connections))))
    clusters = [[u] for u in critical_path_node_order(nodes, edges, II)]
    node_cluster = {u: idx for idx, u in enumerate(c[0] for c in clusters)}

    # Greedy heavy-edge merge respecting cluster size bound
    for (u, v), _ in sorted(pair_weight.items(), key=lambda kv: (-kv[1], str(kv[0]))):
        cu = node_cluster[u]
        cv = node_cluster[v]
        if cu == cv:
            continue
        if len(clusters[cu]) + len(clusters[cv]) <= max_cluster_size:
            merged = clusters[cu] + clusters[cv]
            clusters[cu] = merged
            for w in clusters[cv]:
                node_cluster[w] = cu
            clusters[cv] = []
    clusters = [tuple(c) for c in clusters if c]

    # Cluster-first greedy backtracking placement
    domains, _, _ = tight_offset_time_domains(nodes, edges, II)
    if domains is None:
        return {"found": False, "status": STATUS_UNKNOWN, "mapping": None, "clusters": clusters, "II": II}

    order = [u for c in clusters for u in c]
    inc_edges = {u: [] for u in nodes}
    for u, v, d in edges:
        inc_edges[u].append((u, v, d))
        if u != v:
            inc_edges[v].append((u, v, d))

    pes_sorted = sorted(connections, key=lambda p: (-len(connections[p]), p))
    mapping = {}
    used_slots = set()
    budget = [3000]

    def partial_ok(node):
        pe_n, t_n = mapping[node]
        for u, v, d in inc_edges[node]:
            if u not in mapping or v not in mapping:
                continue
            pe_u, t_u = mapping[u]
            pe_v, t_v = mapping[v]
            delay = t_v + d * II - t_u
            if not 1 <= delay <= II:
                return False
            if pe_u != pe_v and pe_v not in connections[pe_u]:
                return False
            if pe_u != pe_v and delay > 1:
                prot = {(t_u + step) % II for step in range(1, delay)}
                for w, (pe_w, t_w) in mapping.items():
                    if w not in (u, v) and pe_w == pe_u and (t_w % II) in prot:
                        return False
        # Also verify new node does not clobber any already-placed cross-PE edge
        for (uu, vv, dd) in edges:
            if uu in mapping and vv in mapping and uu != node and vv != node:
                pe_u, t_u = mapping[uu]
                pe_v, t_v = mapping[vv]
                if pe_u != pe_v and pe_u == pe_n:
                    delay = t_v + dd * II - t_u
                    if delay > 1 and (t_n % II) in {(t_u + s) % II for s in range(1, delay)}:
                        return False
        return True

    def search(idx):
        if idx == len(order):
            return True
        if budget[0] <= 0:
            return False
        budget[0] -= 1
        u = order[idx]
        # Prefer PEs adjacent to already placed neighbors of u
        preferred = []
        others = []
        nbr_pes = [mapping[w][0] for uu, vv, _ in inc_edges[u] for w in (uu, vv) if w != u and w in mapping]
        for pe in pes_sorted:
            if any(pe == np or pe in connections[np] or np in connections[pe] for np in nbr_pes):
                preferred.append(pe)
            else:
                others.append(pe)
        for pe in preferred + others:
            for t in domains[u]:
                slot = (pe, t % II)
                if slot in used_slots:
                    continue
                mapping[u] = (pe, t)
                used_slots.add(slot)
                if partial_ok(u) and search(idx + 1):
                    return True
                used_slots.remove(slot)
                del mapping[u]
        return False

    if search(0):
        valid, _ = validate_mapping(nodes, edges, connections, II, mapping)
        if valid:
            return {"found": True, "status": STATUS_PROVEN_FEASIBLE, "mapping": dict(mapping), "clusters": clusters, "II": II}
    return {"found": False, "status": STATUS_UNKNOWN, "mapping": None, "clusters": clusters, "II": II}


# =====================================================================
# A09: Legal DFG retiming & exact inverse witness lifting
# =====================================================================


def retime_dfg_abstract(nodes, edges, r_labels):
    """Apply legal retiming ``d'(u,v) = d(u,v) + r(v) - r(u) >= 0`` preserving cycle sums."""
    nodes, edges = _checked_graph(nodes, edges)
    for node in nodes:
        if node not in r_labels:
            raise ValueError(f"missing retiming label for {node}")
        if isinstance(r_labels[node], bool) or not isinstance(r_labels[node], int):
            raise ValueError(f"retiming label for {node} must be an integer")

    retimed = []
    for u, v, d in edges:
        d_new = d + r_labels[v] - r_labels[u]
        if d_new < 0:
            raise ValueError(f"illegal retiming produces negative distance {d_new} on {(u, v, d)}")
        retimed.append((u, v, d_new))
    retimed_tuple = tuple(retimed)
    _checked_graph(nodes, retimed_tuple)
    return retimed_tuple


def lift_retimed_mapping(mapping, r_labels, II):
    """Lift a retimed mapping ``t'`` back to original times ``t_v = t'_v + r(v)*II``."""
    _check_int(II, 1, "II")
    lifted = {}
    for node, (pe, t_prime) in mapping.items():
        if node not in r_labels:
            raise ValueError(f"missing retiming label for {node}")
        lifted[node] = (pe, t_prime + r_labels[node] * II)
    if lifted:
        min_t = min(t for _, t in lifted.values())
        if min_t < 0:
            shift = ((-min_t + II - 1) // II) * II
            lifted = {node: (pe, t + shift) for node, (pe, t) in lifted.items()}
    return lifted


# =====================================================================
# B01 / B03 / B06 / B07 / B08: Lower bounds & bottleneck diagnostics
# =====================================================================


def _bipartite_max_matching(left_nodes, adj):
    """Exact Hopcroft-Karp / augmenting-path bipartite matching on ``left_nodes -> adj[u]``."""
    match_r = {}
    match_l = {}

    def dfs(u, visited):
        for v in adj[u]:
            if v in visited:
                continue
            visited.add(v)
            if v not in match_r or dfs(match_r[v], visited):
                match_r[v] = u
                match_l[u] = v
                return True
        return False

    for u in left_nodes:
        dfs(u, set())
    return match_l, match_r


def resource_aware_mii(nodes, op_types, pe_caps):
    """Exact Hall-subset / bipartite flow capacity lower bound for heterogeneous PE classes."""
    nodes = tuple(nodes)
    if not nodes:
        return 1
    if not pe_caps:
        return None
    pes = list(pe_caps)
    eligible = {}
    for u in nodes:
        if u not in op_types:
            raise ValueError(f"missing op_type for node {u}")
        op = op_types[u]
        pool = [pe for pe in pes if op in pe_caps[pe]]
        if not pool:
            return None
        eligible[u] = pool

    # Edmonds-Karp max-flow: source -> node (cap 1) -> pe (cap 1) -> sink (cap II)
    n_nodes = len(nodes)
    n_pes = len(pes)
    pe_idx = {pe: i for i, pe in enumerate(pes)}
    src = 0
    sink = 1 + n_nodes + n_pes

    def can_fit(ii):
        total_v = sink + 1
        cap = [dict() for _ in range(total_v)]

        def add_edge(a, b, c):
            cap[a][b] = cap[a].get(b, 0) + c
            cap[b].setdefault(a, 0)

        for i, u in enumerate(nodes):
            u_v = 1 + i
            add_edge(src, u_v, 1)
            for pe in eligible[u]:
                add_edge(u_v, 1 + n_nodes + pe_idx[pe], 1)
        for j in range(n_pes):
            add_edge(1 + n_nodes + j, sink, ii)

        flow = 0
        while True:
            parent = [-1] * total_v
            parent[src] = src
            q = deque([src])
            while q and parent[sink] == -1:
                cur = q.popleft()
                for nxt, c in cap[cur].items():
                    if parent[nxt] == -1 and c > 0:
                        parent[nxt] = cur
                        q.append(nxt)
            if parent[sink] == -1:
                break
            aug = 10**9
            v = sink
            while v != src:
                u = parent[v]
                aug = min(aug, cap[u][v])
                v = u
            v = sink
            while v != src:
                u = parent[v]
                cap[u][v] -= aug
                cap[v][u] += aug
                v = u
            flow += aug
        return flow == n_nodes

    low = (n_nodes + n_pes - 1) // n_pes
    high = n_nodes
    while low < high:
        mid = (low + high) // 2
        if can_fit(mid):
            high = mid
        else:
            low = mid + 1
    return low


def register_aware_mii_bound(nodes, edges, connections, register_count, max_ii):
    """Sound lower bound accounting for unavoidable same-PE register / live-interval demand."""
    _check_int(register_count, 0, "register_count")
    _check_int(max_ii, 1, "max_ii")
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)
    if not nodes:
        return 1

    pe_count = len(connections)
    base_lb = compute_mii(nodes, edges, pe_count)

    # Self-loop (u, u, d): requires d == 1 (already checked in RecMII if d=0, d>1 infeasible)
    self_loop_nodes = set()
    for u, v, d in edges:
        if u == v:
            if d != 1:
                return max_ii + 1
            self_loop_nodes.add(u)

    s_count = len(self_loop_nodes)
    n_count = len(nodes)
    if register_count == 0:
        # With R=0, any self-loop node has live-range length II on its PE, so no other node
        # can execute on that PE (otherwise it writes ROUT mid-interval -> needs 1 register).
        if s_count > pe_count or (s_count == pe_count and n_count > s_count):
            return max_ii + 1
        if s_count > 0:
            rem_pes = pe_count - s_count
            rem_nodes = n_count - s_count
            if rem_nodes > 0:
                base_lb = max(base_lb, (rem_nodes + rem_pes - 1) // rem_pes)
    else:
        # With R>=1, each PE can host at most R self-loop nodes (each has length-II interval,
        # forming a clique in the interference graph).
        if s_count > pe_count * register_count:
            return max_ii + 1

    # Single-PE topology forces ALL nodes onto PE 0
    if pe_count == 1 and register_count == 0:
        # Compute longest d=0 path between every pair (u, v)
        d0_adj = {u: [] for u in nodes}
        for u, v, d in edges:
            if d == 0:
                d0_adj[u].append(v)
        # If there exists any edge (u, v, 0) with longest_d0_path(u, v) >= 2,
        # at II == n_count all II cycles are occupied, so an intermediate node lies between u and v.
        has_span2 = False
        for src in nodes:
            dist = {src: 0}
            q = deque([src])
            while q:
                cur = q.popleft()
                for nxt in d0_adj[cur]:
                    if dist.get(nxt, -1) < dist[cur] + 1:
                        dist[nxt] = dist[cur] + 1
                        q.append(nxt)
            for u, v, d in edges:
                if u == src and d == 0 and dist.get(v, 0) >= 2:
                    has_span2 = True
                    break
            if has_span2:
                break
        if has_span2 and base_lb == n_count:
            base_lb = max(base_lb, n_count + 1)
        if s_count > 0 and n_count >= 2:
            return max_ii + 1

    return min(base_lb, max_ii + 1)


def clique_lower_bound(conflict_graph):
    """Exact (small graphs) or greedy maximal clique lower bound on conflict graph."""
    adj = {}
    for u, nbrs in conflict_graph.items():
        adj.setdefault(u, set())
        for v in nbrs:
            if v != u:
                adj[u].add(v)
                adj.setdefault(v, set()).add(u)
    verts = list(adj)
    if not verts:
        return 0

    if len(verts) <= 24:
        best = [0]

        def bron_kerbosch(r_size, p_set, x_set):
            if not p_set and not x_set:
                if r_size > best[0]:
                    best[0] = r_size
                return
            if r_size + len(p_set) <= best[0]:
                return
            pivot = max(p_set | x_set, key=lambda u: len(adj[u] & p_set))
            for v in tuple(p_set - adj[pivot]):
                nbrs = adj[v]
                bron_kerbosch(r_size + 1, p_set & nbrs, x_set & nbrs)
                p_set.remove(v)
                x_set.add(v)

        bron_kerbosch(0, set(verts), set())
        return best[0]

    # Greedy maximal clique from top-degree seeds
    best_size = 1
    seeds = sorted(verts, key=lambda u: -len(adj[u]))[:min(len(verts), 32)]
    for start in seeds:
        clique = [start]
        cand = set(adj[start])
        while cand:
            nxt = max(cand, key=lambda u: len(adj[u] & cand))
            clique.append(nxt)
            cand &= adj[nxt]
        if len(clique) > best_size:
            best_size = len(clique)
    return best_size


def relaxation_matching_lb(nodes, edges, connections, min_ii, max_ii):
    """Bipartite time-slot + neighborhood-capacity matching relaxation lower bound."""
    _check_int(min_ii, 1, "min_ii")
    _check_int(max_ii, 1, "max_ii")
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)
    if not nodes:
        return min_ii

    rev_links = {pe: set() for pe in connections}
    for pe, nbrs in connections.items():
        for nbr in nbrs:
            rev_links[nbr].add(pe)
    out_nbrs = {u: set() for u in nodes}
    in_nbrs = {u: set() for u in nodes}
    for u, v, _ in edges:
        if u != v:
            out_nbrs[u].add(v)
            in_nbrs[v].add(u)
    pe_caps = {
        pe: (
            len({pe} | connections[pe]),
            len({pe} | rev_links[pe]),
            len({pe} | connections[pe] | rev_links[pe]),
        )
        for pe in connections
    }

    for ii in range(min_ii, max_ii + 1):
        allowed_pes = {}
        ok_deg = True
        for u in nodes:
            need_out = 1 + len(out_nbrs[u])
            need_in = 1 + len(in_nbrs[u])
            need_all = 1 + len(out_nbrs[u] | in_nbrs[u])
            pool = [
                pe for pe, (co, ci, ca) in pe_caps.items()
                if ii * co >= need_out and ii * ci >= need_in and ii * ca >= need_all
            ]
            if not pool:
                ok_deg = False
                break
            allowed_pes[u] = pool
        if not ok_deg:
            continue

        domains, horizon, _ = tight_offset_time_domains(nodes, edges, ii)
        if domains is None:
            continue

        sparse = build_sparse_placements(nodes, domains, connections, ii, horizon, allowed_pes=allowed_pes)
        kept, _ = prune_placements(sparse["placements"], sparse["var_info"], edges, connections, ii, "combined")
        node_slots = {u: set() for u in nodes}
        for _, (u, pe, cycle, _) in kept.items():
            node_slots[u].add((pe, cycle))
        if any(not node_slots[u] for u in nodes):
            continue

        match_l, _ = _bipartite_max_matching(nodes, {u: list(node_slots[u]) for u in nodes})
        if len(match_l) == len(nodes):
            return ii

    return max_ii + 1


def local_bottleneck_analysis(nodes, domains, connections, II):
    """Check bipartite slot matching for a Hall obstruction and rank slot-pressure hotspots."""
    _check_int(II, 1, "II")
    nodes = tuple(nodes)
    connections = _checked_connections(connections)
    node_slots = {}
    slot_contenders = defaultdict(list)
    for u in nodes:
        slots = sorted({(pe, t % II) for pe in connections for t in domains[u]})
        node_slots[u] = slots
        for s in slots:
            slot_contenders[s].append(u)

    match_l, match_r = _bipartite_max_matching(nodes, node_slots)
    hall = None
    if len(match_l) < len(nodes):
        # Constructive alternating BFS from all unmatched left nodes -> exact Hall witness W
        unmatched = [u for u in nodes if u not in match_l]
        visited_l = set(unmatched)
        visited_r = set()
        q = deque(unmatched)
        while q:
            u = q.popleft()
            for slot in node_slots[u]:
                if slot not in visited_r:
                    visited_r.add(slot)
                    partner = match_r.get(slot)
                    if partner is not None and partner not in visited_l:
                        visited_l.add(partner)
                        q.append(partner)
        hall = {
            "nodes": tuple(sorted(visited_l, key=str)),
            "slots": tuple(sorted(visited_r)),
        }

    pressure = defaultdict(float)
    for u, slots in node_slots.items():
        if not slots:
            continue
        share = 1.0 / len(slots)
        for s in slots:
            pressure[s] += share

    hotspots = sorted(
        (
            {
                "slot": slot,
                "pressure": round(pressure[slot], 6),
                "contenders": len(contenders),
            }
            for slot, contenders in slot_contenders.items()
        ),
        key=lambda item: (-item["pressure"], -item["contenders"], item["slot"]),
    )
    return {
        "feasible_matching": len(match_l) == len(nodes),
        "matching_size": len(match_l),
        "hall_obstruction": hall,
        "hotspots": hotspots,
        "max_slot_pressure": hotspots[0]["pressure"] if hotspots else 0.0,
    }


# =====================================================================
# C05 / C08 / C09 / C11: Horizon solving, consistency, pruning
# =====================================================================


def adaptive_horizon_solve(nodes, edges, connections, II, step=2, *, solver_name="g3"):
    """Iteratively solve bounded horizons up to complete tight horizon (UNSAT only at full horizon)."""
    _check_int(II, 1, "II")
    _check_int(step, 1, "step")
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)
    if not nodes:
        return {"sat": True, "mapping": {}, "horizon_used": 0, "complete_horizon": 0, "attempts": 0}

    domains, complete_horizon, neg_cert = tight_offset_time_domains(nodes, edges, II)
    if domains is None:
        return {
            "sat": False,
            "mapping": None,
            "horizon_used": 0,
            "complete_horizon": 0,
            "attempts": 0,
            "certificate": neg_cert,
        }

    min_valid_w = max((d.start + 1 for d in domains.values()), default=1)
    w = min(complete_horizon, max(II, min_valid_w))
    attempts = 0
    while True:
        bounded_domains = {u: (domains[u].start, min(domains[u].stop, w)) for u in nodes}
        if all(hi > lo for lo, hi in bounded_domains.values()):
            attempts += 1
            prob = build_offset_problem(
                nodes, edges, connections, II, bounded_domains, w,
                c3_encoding="adaptive", propagation="combined",
            )
            with Solver(name=solver_name, bootstrap_with=prob["clauses"]) as solver:
                if solver.solve():
                    mapping = decode_mapping(solver.get_model(), prob["var_info"], II, w)
                    valid, reasons = validate_mapping(nodes, edges, connections, II, mapping)
                    if not valid:
                        raise AssertionError(f"adaptive_horizon_solve produced invalid witness: {reasons}")
                    return {
                        "sat": True,
                        "mapping": mapping,
                        "horizon_used": w,
                        "complete_horizon": complete_horizon,
                        "attempts": attempts,
                    }
        if w >= complete_horizon:
            return {
                "sat": False,
                "mapping": None,
                "horizon_used": complete_horizon,
                "complete_horizon": complete_horizon,
                "attempts": attempts,
            }
        w = min(complete_horizon, w + step)


def path_consistency_triangles(placements, var_info, edges, connections, II):
    """Selective triangle path consistency ``(a, b, c)`` on dependency triangles."""
    _check_int(II, 1, "II")
    nodes = tuple(placements)
    live = {u: set(lits) for u, lits in placements.items()}
    pair_edges = defaultdict(list)
    undir = defaultdict(set)
    for u, v, d in edges:
        if u != v:
            pair_edges[u, v].append(d)
            undir[u].add(v)
            undir[v].add(u)

    # Enumerate undirected triangles (a, b, c) with a < b < c by index
    node_idx = {u: i for i, u in enumerate(nodes)}
    triangles = []
    for a in nodes:
        ia = node_idx[a]
        for b in undir[a]:
            ib = node_idx[b]
            if ib <= ia:
                continue
            for c in undir[a] & undir[b]:
                if node_idx[c] > ib:
                    triangles.append((a, b, c))

    if not triangles:
        return var_info, {"pruned": 0, "triangles_checked": 0, "rounds": 0}

    def pair_compatible(la, lb, a, b):
        _, pe_a, c_a, _ = var_info[la]
        _, pe_b, c_b, _ = var_info[lb]
        if (pe_a, c_a) == (pe_b, c_b):
            return False
        for d in pair_edges.get((a, b), ()):
            delay = folded_dependency_delay(la, lb, var_info, d, II)
            if not (1 <= delay <= II and neighborhood_function(la, lb, var_info, connections) > 0):
                return False
        for d in pair_edges.get((b, a), ()):
            delay = folded_dependency_delay(lb, la, var_info, d, II)
            if not (1 <= delay <= II and neighborhood_function(lb, la, var_info, connections) > 0):
                return False
        return True

    def triple_ok(la, lb, lc, a, b, c):
        # Check cross-PE preservation inside the triangle
        items = ((a, la), (b, lb), (c, lc))
        slots = {x: (var_info[lx][1], var_info[lx][2]) for x, lx in items}
        for x, lx in items:
            for y, ly in items:
                if x == y:
                    continue
                for d in pair_edges.get((x, y), ()):
                    pe_x, c_x = slots[x]
                    pe_y = slots[y][0]
                    if pe_x != pe_y:
                        delay = folded_dependency_delay(lx, ly, var_info, d, II)
                        if delay > 1:
                            prot = {(c_x + s) % II for s in range(1, delay)}
                            for z, _ in items:
                                if z not in (x, y) and slots[z][0] == pe_x and slots[z][1] in prot:
                                    return False
        return True

    pruned = 0
    rounds = 0
    checked = 0
    changed = True
    while changed:
        changed = False
        rounds += 1
        for a, b, c in triangles:
            checked += 1
            for anchor, p1, p2 in ((a, b, c), (b, a, c), (c, a, b)):
                lits1 = tuple(live[p1])
                lits2 = tuple(live[p2])
                to_remove = []
                for la in live[anchor]:
                    compat1 = [l1 for l1 in lits1 if pair_compatible(la, l1, anchor, p1)]
                    if not compat1:
                        to_remove.append(la)
                        continue
                    compat2 = [l2 for l2 in lits2 if pair_compatible(la, l2, anchor, p2)]
                    if not compat2:
                        to_remove.append(la)
                        continue
                    supported = any(
                        pair_compatible(l1, l2, p1, p2) and triple_ok(la, l1, l2, anchor, p1, p2)
                        for l1 in compat1
                        for l2 in compat2
                    )
                    if not supported:
                        to_remove.append(la)
                for la in to_remove:
                    live[anchor].remove(la)
                    pruned += 1
                    changed = True

    kept = {lit: info for lit, info in var_info.items() if lit in live[info[0]]}
    return kept, {"pruned": pruned, "triangles_checked": checked, "rounds": rounds}


def prune_pe_eligibility(nodes, pe_eligible, connections, edges, *, II=None):
    """Unary PE-eligibility arc-consistency pruning for heterogeneous / port constraints."""
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)
    rev_links = {pe: set() for pe in connections}
    for pe, nbrs in connections.items():
        for nbr in nbrs:
            rev_links[nbr].add(pe)

    live_pes = {
        u: set(connections if pe_eligible is None else pe_eligible[u]) & connections.keys()
        for u in nodes
    }

    if II is not None:
        _check_int(II, 1, "II")
        out_deg = {u: len({v for uu, v, _ in edges if uu == u and v != u}) for u in nodes}
        in_deg = {v: len({u for u, vv, _ in edges if vv == v and u != v}) for v in nodes}
        for u in nodes:
            live_pes[u] = {
                pe for pe in live_pes[u]
                if II * len({pe} | connections[pe]) >= 1 + out_deg[u]
                and II * len({pe} | rev_links[pe]) >= 1 + in_deg[u]
            }

    changed = True
    while changed:
        changed = False
        for u, v, d in edges:
            if u == v:
                if d != 1:
                    if live_pes[u]:
                        live_pes[u].clear()
                        changed = True
                continue
            bad_u = [pe for pe in live_pes[u] if not (({pe} | connections[pe]) & live_pes[v])]
            if bad_u:
                live_pes[u].difference_update(bad_u)
                changed = True
            bad_v = [pe for pe in live_pes[v] if not (({pe} | rev_links[pe]) & live_pes[u])]
            if bad_v:
                live_pes[v].difference_update(bad_v)
                changed = True

    return live_pes


def dominance_prune_candidates(placements, var_info, edges, connections, II):
    """Sound duplicate-iteration (isolated nodes) and PE-twin orbit-stabilizer pruning."""
    _check_int(II, 1, "II")
    nodes = tuple(placements)
    connections = _checked_connections(connections)

    # 1. Isolated nodes: multiple iterations sharing (pe, cycle) are semantically identical
    incident = set()
    for u, v, _ in edges:
        incident.add(u)
        incident.add(v)

    kept_lits = {u: set(placements[u]) for u in nodes}
    isolated_dedup = 0
    for u in nodes:
        if u in incident:
            continue
        seen_slots = {}
        for lit in sorted(kept_lits[u]):
            _, pe, cycle, it = var_info[lit]
            key = (pe, cycle)
            if key not in seen_slots:
                seen_slots[key] = (it, lit)
            else:
                if it < seen_slots[key][0]:
                    kept_lits[u].remove(seen_slots[key][1])
                    seen_slots[key] = (it, lit)
                else:
                    kept_lits[u].remove(lit)
                isolated_dedup += 1

    # 2. Structural PE twins in connections (automorphic PEs)
    rev_links = {pe: set() for pe in connections}
    for pe, nbrs in connections.items():
        for nbr in nbrs:
            rev_links[nbr].add(pe)

    def are_twins(p1, p2):
        if (p1 in connections[p1]) != (p2 in connections[p2]):
            return False
        if (p1 in connections[p2]) != (p2 in connections[p1]):
            return False
        if (connections[p1] - {p1, p2}) != (connections[p2] - {p1, p2}):
            return False
        if (rev_links[p1] - {p1, p2}) != (rev_links[p2] - {p1, p2}):
            return False
        return True

    # Partition PEs into twin equivalence classes
    pes = sorted(connections)
    twin_classes = []
    assigned_pe = set()
    for p in pes:
        if p in assigned_pe:
            continue
        cls = [q for q in pes if q == p or (q not in assigned_pe and are_twins(p, q))]
        assigned_pe.update(cls)
        if len(cls) >= 2:
            twin_classes.append(cls)

    orbit_pruned = 0
    for cls in twin_classes:
        # Check domain invariance across all nodes on this twin class
        invariant = True
        for u in nodes:
            by_pe = defaultdict(set)
            for lit in kept_lits[u]:
                _, pe, cycle, it = var_info[lit]
                if pe in cls:
                    by_pe[pe].add((cycle, it))
            if any(by_pe[pe] != by_pe[cls[0]] for pe in cls):
                invariant = False
                break
        if not invariant:
            continue

        # Orbit-stabilizer: fix node_i to first i+1 twins while remaining twins stay symmetric
        remaining = list(cls)
        for u in nodes:
            if len(remaining) < 2:
                break
            u_pes = {var_info[lit][1] for lit in kept_lits[u]}
            if not set(remaining).issubset(u_pes):
                continue
            keeper = remaining.pop(0)
            drop_pes = set(remaining)
            for lit in tuple(kept_lits[u]):
                if var_info[lit][1] in drop_pes:
                    kept_lits[u].remove(lit)
                    orbit_pruned += 1

    live_all = {lit for lits in kept_lits.values() for lit in lits}
    kept_var_info = {lit: info for lit, info in var_info.items() if lit in live_all}
    return kept_var_info, {
        "pruned": isolated_dedup + orbit_pruned,
        "isolated_dedup": isolated_dedup,
        "orbit_pruned": orbit_pruned,
    }


# =====================================================================
# K04 / K05 / K06 / K09: Cache, Bitset AC, CompactDFG, Memory Budget
# =====================================================================


class Stage6DomainCache:
    """Key-validated LRU cache keyed by ``(graph_digest, arch_digest, II, mode)``."""

    def __init__(self, maxsize=256):
        _check_int(maxsize, 1, "maxsize")
        self.maxsize = maxsize
        self._store = OrderedDict()
        self.hits = 0
        self.misses = 0
        self.evictions = 0

    @staticmethod
    def _canonical_inputs(nodes, edges, connections, II, mode):
        norm_nodes = tuple(nodes)
        norm_edges = tuple(edges)
        norm_conn = tuple((pe, tuple(sorted(nbrs))) for pe, nbrs in sorted(connections.items()))
        return norm_nodes, norm_edges, norm_conn, int(II), str(mode)

    @classmethod
    def make_key(cls, nodes, edges, connections, II, mode):
        norm_nodes, norm_edges, norm_conn, ii_val, mode_str = cls._canonical_inputs(
            nodes, edges, connections, II, mode
        )
        g_digest = hashlib.sha256(repr((norm_nodes, norm_edges)).encode("utf-8")).hexdigest()
        a_digest = hashlib.sha256(repr(norm_conn).encode("utf-8")).hexdigest()
        return (g_digest, a_digest, ii_val, mode_str), (norm_nodes, norm_edges, norm_conn)

    def get(self, nodes, edges, connections, II, mode):
        key, sig = self.make_key(nodes, edges, connections, II, mode)
        entry = self._store.get(key)
        if entry is None or entry[0] != sig:
            self.misses += 1
            return None
        self.hits += 1
        self._store.move_to_end(key)
        return copy.deepcopy(entry[1])

    def put(self, nodes, edges, connections, II, mode, value):
        key, sig = self.make_key(nodes, edges, connections, II, mode)
        if key in self._store:
            self._store.move_to_end(key)
        elif len(self._store) >= self.maxsize:
            self._store.popitem(last=False)
            self.evictions += 1
        self._store[key] = (sig, copy.deepcopy(value))

    def get_or_compute(self, nodes, edges, connections, II, mode, compute_fn):
        cached = self.get(nodes, edges, connections, II, mode)
        if cached is not None:
            return cached
        value = compute_fn()
        self.put(nodes, edges, connections, II, mode, value)
        return copy.deepcopy(value)

    def clear(self):
        self._store.clear()
        self.hits = 0
        self.misses = 0
        self.evictions = 0

    def stats(self):
        return {
            "size": len(self._store),
            "maxsize": self.maxsize,
            "hits": self.hits,
            "misses": self.misses,
            "evictions": self.evictions,
        }


def indices_to_bits(indices):
    """Convert iterable of non-negative integer indices into a Python ``int`` bitset."""
    mask = 0
    for idx in indices:
        mask |= 1 << idx
    return mask


def bits_to_indices(mask):
    """Extract sorted indices of set bits from a Python ``int`` bitset."""
    out = []
    while mask:
        lsb = mask & -mask
        out.append(lsb.bit_length() - 1)
        mask ^= lsb
    return out


def bitset_domain_intersection(domains_bits, compat_masks):
    """AC-3 bitset domain propagation over ``domains_bits`` and ``compat_masks``."""
    live = {u: int(mask) for u, mask in domains_bits.items()}
    dependents = defaultdict(list)
    queue = deque()
    in_queue = set()

    for arc in compat_masks:
        u, v = arc
        dependents[v].append(arc)
        queue.append(arc)
        in_queue.add(arc)

    removed = 0
    checks = 0
    while queue:
        arc = queue.popleft()
        in_queue.remove(arc)
        u, v = arc
        dom_u = live[u]
        dom_v = live[v]
        if dom_u == 0:
            continue
        masks_uv = compat_masks[arc]
        new_dom_u = 0
        rem = dom_u
        while rem:
            lsb = rem & -rem
            idx = lsb.bit_length() - 1
            rem ^= lsb
            checks += 1
            support = masks_uv[idx] if isinstance(masks_uv, (list, tuple)) else masks_uv.get(idx, 0)
            if support & dom_v:
                new_dom_u |= lsb
            else:
                removed += 1
        if new_dom_u != dom_u:
            live[u] = new_dom_u
            for dep_arc in dependents[u]:
                if dep_arc not in in_queue:
                    in_queue.add(dep_arc)
                    queue.append(dep_arc)

    return live, {
        "removed": removed,
        "checks": checks,
        "empty": any(mask == 0 for mask in live.values()),
    }


class CompactDFG:
    """CSR / CSC indexed tuple representation preserving ordered multiedges and self-loops."""

    def __init__(self, nodes, edges):
        nodes, edges = _checked_graph(nodes, edges)
        self.nodes = nodes
        self.node_to_idx = {u: i for i, u in enumerate(nodes)}
        self.num_nodes = len(nodes)
        self.num_edges = len(edges)

        idx_edges = []
        out_buckets = [[] for _ in range(self.num_nodes)]
        in_buckets = [[] for _ in range(self.num_nodes)]
        self_loops = []
        for eid, (u, v, d) in enumerate(edges):
            ui = self.node_to_idx[u]
            vi = self.node_to_idx[v]
            idx_edges.append((ui, vi, d))
            out_buckets[ui].append((vi, d, eid))
            in_buckets[vi].append((ui, d, eid))
            if ui == vi:
                self_loops.append((ui, d, eid))

        self.edges = tuple(idx_edges)
        self.self_loops = tuple(self_loops)

        out_off = [0]
        out_tgt, out_dist, out_eid = [], [], []
        for b in out_buckets:
            for vi, d, eid in b:
                out_tgt.append(vi)
                out_dist.append(d)
                out_eid.append(eid)
            out_off.append(len(out_tgt))

        in_off = [0]
        in_src, in_dist, in_eid = [], [], []
        for b in in_buckets:
            for ui, d, eid in b:
                in_src.append(ui)
                in_dist.append(d)
                in_eid.append(eid)
            in_off.append(len(in_src))

        self.out_offsets = tuple(out_off)
        self.out_targets = tuple(out_tgt)
        self.out_distances = tuple(out_dist)
        self.out_edge_ids = tuple(out_eid)

        self.in_offsets = tuple(in_off)
        self.in_sources = tuple(in_src)
        self.in_distances = tuple(in_dist)
        self.in_edge_ids = tuple(in_eid)

    def out_edges(self, u_idx):
        lo, hi = self.out_offsets[u_idx], self.out_offsets[u_idx + 1]
        return tuple(
            (self.out_targets[k], self.out_distances[k], self.out_edge_ids[k])
            for k in range(lo, hi)
        )

    def in_edges(self, v_idx):
        lo, hi = self.in_offsets[v_idx], self.in_offsets[v_idx + 1]
        return tuple(
            (self.in_sources[k], self.in_distances[k], self.in_edge_ids[k])
            for k in range(lo, hi)
        )

    def to_nodes_and_edges(self):
        return self.nodes, tuple(
            (self.nodes[ui], self.nodes[vi], d) for ui, vi, d in self.edges
        )


def estimate_memory_bytes(nodes, edges, connections, II):
    """Estimate CNF + var_info memory footprint in bytes without materializing clauses."""
    _check_int(II, 1, "II")
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)
    if not nodes:
        return {
            "estimated_bytes": 0,
            "primary_vars": 0,
            "estimated_clauses": 0,
            "estimated_literals": 0,
            "horizon": 0,
            "infeasible_domain": False,
        }

    domains, horizon, _ = tight_offset_time_domains(nodes, edges, II)
    if domains is None:
        return {
            "estimated_bytes": 0,
            "primary_vars": 0,
            "estimated_clauses": 0,
            "estimated_literals": 0,
            "horizon": 0,
            "infeasible_domain": True,
        }

    pe_count = len(connections)
    primary_vars = sum(len(domains[u]) * pe_count for u in nodes)

    # C1 clauses (exactly-one per node using hybrid threshold=6)
    c1_clauses = len(nodes)
    c1_lits = primary_vars
    for u in nodes:
        k = len(domains[u]) * pe_count
        if k <= 6:
            c1_clauses += k * (k - 1) // 2
            c1_lits += k * (k - 1)
        else:
            c1_clauses += 3 * (k - 2) + 2
            c1_lits += 6 * (k - 2) + 4

    # C2 clauses (per (pe, cycle) slot)
    slot_counts = defaultdict(int)
    for u in nodes:
        for t in domains[u]:
            cyc = (t - horizon) % II
            for pe in connections:
                slot_counts[pe, cyc] += 1
    c2_clauses = 0
    c2_lits = 0
    for k in slot_counts.values():
        if k > 1:
            if k <= 6:
                c2_clauses += k * (k - 1) // 2
                c2_lits += k * (k - 1)
            else:
                c2_clauses += 3 * (k - 2) + 2
                c2_lits += 6 * (k - 2) + 4

    # C3 conservative estimate
    c3_clauses = 0
    c3_lits = 0
    for u, v, _ in edges:
        ku = len(domains[u]) * pe_count
        kv = len(domains[v]) * pe_count
        c3_clauses += ku + (ku * kv) // max(1, II)
        c3_lits += 2 * ku + 3 * ((ku * kv) // max(1, II))

    est_clauses = c1_clauses + c2_clauses + c3_clauses
    est_literals = c1_lits + c2_lits + c3_lits
    est_bytes = primary_vars * 256 + est_clauses * 128 + est_literals * 24
    return {
        "estimated_bytes": est_bytes,
        "primary_vars": primary_vars,
        "estimated_clauses": est_clauses,
        "estimated_literals": est_literals,
        "horizon": horizon,
        "infeasible_domain": False,
    }


def memory_budget_solve(nodes, edges, connections, II, max_bytes, *, solver_name="g3"):
    """Solve fixed-II mapping with memory guard; returns ``UNKNOWN_RESOURCE`` instead of OOM/false UNSAT."""
    _check_int(II, 1, "II")
    _check_int(max_bytes, 0, "max_bytes")
    started = perf_counter()
    est = estimate_memory_bytes(nodes, edges, connections, II)
    if est["infeasible_domain"]:
        return {
            "status": STATUS_PROVEN_INFEASIBLE,
            "sat": False,
            "mapping": None,
            "estimated_bytes": est["estimated_bytes"],
            "max_bytes": max_bytes,
            "elapsed_s": perf_counter() - started,
        }
    if est["estimated_bytes"] > max_bytes:
        return {
            "status": "UNKNOWN_RESOURCE",
            "sat": None,
            "mapping": None,
            "estimated_bytes": est["estimated_bytes"],
            "max_bytes": max_bytes,
            "elapsed_s": perf_counter() - started,
        }

    solved = stream_solve_fixed_ii(
        nodes, edges, connections, II,
        solver_name=solver_name, domain_policy="offset", propagation="combined",
    )
    return {
        "status": STATUS_PROVEN_FEASIBLE if solved["sat"] else STATUS_PROVEN_INFEASIBLE,
        "sat": solved["sat"],
        "mapping": solved["mapping"],
        "estimated_bytes": est["estimated_bytes"],
        "max_bytes": max_bytes,
        "elapsed_s": perf_counter() - started,
    }

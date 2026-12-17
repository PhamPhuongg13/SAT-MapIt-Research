"""Exact automorphic symmetry breaking for CGRA modulo scheduling (Direction F).

Combines two orthogonal, soundness-preserving symmetry-breaking mechanisms on
top of O6 (and optionally B2):
1. SB-Twin: Linear-size O(k*m) strict-order ladder encoding for structural
   twin DFG nodes that share identical normalized neighborhoods and identical
   current placement domains.
2. SB-Stab: Exact graph-automorphism stabilizer orbit pruning for one
   highest-degree singleton neighbor of the anchored node.
"""

from collections import defaultdict, deque
from functools import partial

from src.cgra_bt6_direction_b2_propagation import b2_propagate_domains
from src.cgra_compact_o456 import iter_compact_c3_clauses
from src.cgra_domain_stage6 import build_sparse_placements, tight_offset_time_domains
from src.cgra_min_ii_verified import _check_int, _checked_connections, _checked_graph
from src.cgra_v3_research import solve_v3_adaptive_min_ii
from src.cgra_verified import build_L, inverse_fold


def detect_structural_twin_groups(nodes, edges, *, exclude=()):
    """Return sorted groups (size >= 2) of structurally indistinguishable nodes."""
    excluded = set(exclude)
    in_sig = defaultdict(list)
    out_sig = defaultdict(list)
    adj = set()
    for src, dst, dist in edges:
        if src == dst:
            in_sig[dst].append(("SELF", dist))
            out_sig[src].append(("SELF", dist))
        else:
            in_sig[dst].append((src, dist))
            out_sig[src].append((dst, dist))
            adj.add((src, dst))
            adj.add((dst, src))

    buckets = defaultdict(list)
    for node in nodes:
        if node in excluded:
            continue
        sig = (tuple(sorted(in_sig[node], key=str)), tuple(sorted(out_sig[node], key=str)))
        buckets[sig].append(node)

    groups = []
    for members in buckets.values():
        if len(members) < 2:
            continue
        # Double-check no direct edge exists between any pair in the bucket.
        independent = []
        for u in sorted(members, key=str):
            if all((u, v) not in adj for v in independent):
                independent.append(u)
        if len(independent) >= 2:
            groups.append(tuple(independent))
    groups.sort(key=lambda g: tuple(str(x) for x in g))
    return groups


def _bfs_distances(adj_map, start):
    dist = {start: 0}
    q = deque([start])
    while q:
        u = q.popleft()
        for v in adj_map.get(u, ()):
            if v not in dist:
                dist[v] = dist[u] + 1
                q.append(v)
    return dist


def compute_stabilizer_neighbor_orbits(connections, anchor_pe, candidates, *,
                                       max_pes=64, max_visits=20000):
    """Return canonical orbit representatives of ``candidates`` under Stab(anchor_pe)."""
    cand_list = sorted(candidates, key=str)
    if len(cand_list) <= 1 or len(connections) > max_pes:
        return cand_list

    pes = list(connections.keys())
    out_adj = {p: set(connections[p]) for p in pes}
    in_adj = {p: set() for p in pes}
    for p, nbrs in out_adj.items():
        for q in nbrs:
            if q in in_adj:
                in_adj[q].add(p)

    d_out = _bfs_distances(out_adj, anchor_pe)
    d_in = _bfs_distances(in_adj, anchor_pe)
    sigs = {
        p: (d_out.get(p, -1), d_in.get(p, -1), len(out_adj[p]), len(in_adj[p]))
        for p in pes
    }
    anchor_sig = sigs[anchor_pe]
    buckets = defaultdict(list)
    for p in pes:
        if p != anchor_pe:
            buckets[sigs[p]].append(p)
    if any(sigs[p] == anchor_sig for p in pes if p != anchor_pe):
        pass  # anchor_pe is fixed regardless

    # Order PEs by tightest signature bucket first for fast backtracking.
    order = sorted([p for p in pes if p != anchor_pe], key=lambda p: (len(buckets[sigs[p]]), str(p)))
    mapping = {anchor_pe: anchor_pe}
    used = {anchor_pe}
    parent = {p: p for p in cand_list}
    visits = 0
    aborted = False

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            if str(ra) < str(rb):
                parent[rb] = ra
            else:
                parent[ra] = rb

    def backtrack(idx):
        nonlocal visits, aborted
        if aborted:
            return
        if idx == len(order):
            for c in cand_list:
                mc = mapping[c]
                if mc in parent:
                    union(c, mc)
            return
        u = order[idx]
        for v in buckets[sigs[u]]:
            if v in used:
                continue
            visits += 1
            if visits > max_visits:
                aborted = True
                return
            # Check adjacency consistency with already-mapped PEs.
            ok = True
            for mu, mv in mapping.items():
                if (mu in out_adj[u]) != (mv in out_adj[v]):
                    ok = False
                    break
                if (u in out_adj[mu]) != (v in out_adj[mv]):
                    ok = False
                    break
            if not ok:
                continue
            mapping[u] = v
            used.add(v)
            backtrack(idx + 1)
            used.remove(v)
            del mapping[u]

    backtrack(0)
    if aborted:
        return cand_list
    reps = sorted({find(c) for c in cand_list}, key=str)
    return reps


def _pe_domain_uniform(placements, var_info, nodes, connections, *, exclude=()):
    """Verify every non-excluded node has identical (cycle, iter) coords across all PEs."""
    all_pes = set(connections)
    excluded = set(exclude)
    for node in nodes:
        if node in excluded:
            continue
        by_pe = defaultdict(set)
        for lit in placements.get(node, ()):
            _, pe, cyc, it = var_info[lit]
            by_pe[pe].add((cyc, it))
        if set(by_pe) != all_pes:
            return False
        ref = next(iter(by_pe.values()))
        if any(coords != ref for coords in by_pe.values()):
            return False
    return True


def build_sb_stab_filter(nodes, edges, connections, *, twin_nodes=(), pre_filter=None):
    """Build a hall_filter callback that applies exact Stab(p0) orbit pruning."""
    twin_set = set(twin_nodes)
    rev_conn = defaultdict(set)
    for p, nbrs in connections.items():
        for q in nbrs:
            rev_conn[q].add(p)

    degree = defaultdict(int)
    adj_nodes = defaultdict(set)
    for src, dst, _ in edges:
        if src != dst:
            degree[src] += 1
            degree[dst] += 1
            adj_nodes[src].add(dst)
            adj_nodes[dst].add(src)

    def _filter(placements, var_info):
        if pre_filter is not None:
            var_info = pre_filter(placements, var_info)
            if var_info is None:
                return None
            placements = build_L(var_info, nodes)

        # Find if exactly one node is anchored to a single PE.
        pinned = []
        for n in nodes:
            pes = {var_info[lit][1] for lit in placements.get(n, ())}
            if not pes:
                return var_info
            if len(pes) == 1:
                pinned.append((n, next(iter(pes))))
        if len(pinned) != 1:
            return var_info
        anchor_node, anchor_pe = pinned[0]

        if not _pe_domain_uniform(placements, var_info, nodes, connections, exclude=(anchor_node,)):
            return var_info

        # Pick highest-degree singleton neighbor of anchor_node.
        cands = [v for v in adj_nodes[anchor_node] if v not in twin_set]
        if not cands:
            return var_info
        target = max(cands, key=lambda v: (degree[v], -nodes.index(v) if v in nodes else 0))

        # Determine allowed neighbor PEs of anchor_pe for target.
        allowed_pes = set(connections)
        has_out = any(src == anchor_node and dst == target for src, dst, _ in edges)
        has_in = any(src == target and dst == anchor_node for src, dst, _ in edges)
        if has_out:
            allowed_pes &= ({anchor_pe} | set(connections.get(anchor_pe, ())))
        if has_in:
            allowed_pes &= ({anchor_pe} | set(rev_conn.get(anchor_pe, ())))
        if not allowed_pes:
            return var_info

        orbit_cands = allowed_pes - {anchor_pe}
        reps = compute_stabilizer_neighbor_orbits(connections, anchor_pe, orbit_cands)
        keep_pes = ({anchor_pe} & allowed_pes) | set(reps)
        if keep_pes >= allowed_pes:
            return var_info

        return {
            lit: info for lit, info in var_info.items()
            if info[0] != target or info[1] in keep_pes
        }

    return _filter


def iter_compact_c3_with_twin_sb(placements, var_info, edges, connections, II,
                                 start_var, *, variant="O6", twin_groups=(),
                                 mode="full", stats=None, twin_encoding="ladder"):
    """Yield O6 compact C3 clauses plus an exact ordering of structural twins."""
    if twin_encoding not in ("ladder", "pairwise"):
        raise ValueError("twin_encoding must be 'ladder' or 'pairwise'")
    local_stats = {} if stats is None else stats
    yield from iter_compact_c3_clauses(
        placements, var_info, edges, connections, II, start_var,
        variant=variant, mode=mode, stats=local_stats,
    )
    nxt = local_stats["next_var"]
    c3_next = nxt
    sb_clauses = 0
    applied_groups = []

    for group in twin_groups:
        if len(group) < 2:
            continue
        coord_maps = []
        coord_sets = []
        valid = True
        for node in group:
            cmap = {}
            for lit in placements.get(node, ()):
                _, pe, cyc, it = var_info[lit]
                cmap[(pe, cyc, it)] = lit
            if not cmap:
                valid = False
                break
            coord_maps.append(cmap)
            coord_sets.append(set(cmap.keys()))
        if not valid or any(cs != coord_sets[0] for cs in coord_sets[1:]):
            continue

        coords = sorted(coord_sets[0], key=lambda c: (c[0], c[2], c[1]))
        k = len(group)
        m = len(coords)
        if m < k:
            yield []
            sb_clauses += 1
            applied_groups.append(list(group))
            continue

        lits = [[cmap[c] for c in coords] for cmap in coord_maps]
        applied_groups.append(list(group))

        # Prune impossible prefix/suffix positions.
        for i in range(k):
            for j in range(i):
                yield [-lits[i][j]]
                sb_clauses += 1
            for j in range(m - k + i + 1, m):
                yield [-lits[i][j]]
                sb_clauses += 1

        # One-hot placements make pairwise forbidden inversions an exact lex order.
        if twin_encoding == "pairwise":
            for i in range(k - 1):
                for a in range(m):
                    for b in range(a + 1):
                        yield [-lits[i][a], -lits[i + 1][b]]
                        sb_clauses += 1
            continue

        # Exact O(k*m) prefix-sum ladder enforcing increasing coordinate indices.
        for i in range(k - 1):
            lo, hi = i, m - k + i
            p = {j: nxt + (j - lo) for j in range(lo, hi + 1)}
            nxt += hi - lo + 1
            for j in range(lo, hi + 1):
                yield [-lits[i][j], p[j]]
                sb_clauses += 1
                if j > lo:
                    yield [-lits[i][j], -p[j - 1]]
                    sb_clauses += 1
            for j in range(lo, hi):
                yield [-p[j], p[j + 1]]
                sb_clauses += 1
            for j in range(i + 1, m - k + i + 2):
                yield [-lits[i + 1][j], p[j - 1]]
                sb_clauses += 1

    local_stats["next_var"] = nxt
    local_stats["twin_sb_groups"] = applied_groups
    local_stats["twin_sb_clauses"] = sb_clauses
    local_stats["twin_sb_encoding"] = twin_encoding
    local_stats["twin_sb_aux_vars"] = nxt - c3_next


def solve_o6_sb_min_ii(nodes, edges, connections, register_count=None, *,
                       min_ii=1, max_ii=12, ra_timeout_seconds=25.0,
                       enable_twin_sb=True, enable_stab_sb=True,
                       enable_b2=False, pass_cap=32, **kwargs):
    """Run exact O6 with optional SB-Twin, SB-Stab, and B2 domain pruning."""
    _check_int(min_ii, 1, "min_ii")
    _check_int(max_ii, min_ii, "max_ii")
    try:
        nodes, edges = _checked_graph(nodes, edges)
    except ValueError as error:
        if str(error) != "zero-distance dependencies must form a DAG":
            raise
        return {
            "status": "SEARCH_LIMIT_REACHED", "minimum_ii": None,
            "certified_lb": max_ii + 1, "mapping": None,
            "runtime_feature_trace": {"zero_distance_cycle_certificate": True},
        }
    links = _checked_connections(connections)

    twin_groups = detect_structural_twin_groups(nodes, edges) if enable_twin_sb else []
    twin_nodes = {n for g in twin_groups for n in g}

    def run_for_range(lo_ii, hi_ii, pre_filter=None):
        hf = (
            build_sb_stab_filter(nodes, edges, links, twin_nodes=twin_nodes, pre_filter=pre_filter)
            if enable_stab_sb else pre_filter
        )
        c3_gen = (
            partial(iter_compact_c3_with_twin_sb, variant="O6", twin_groups=twin_groups)
            if enable_twin_sb else partial(iter_compact_c3_clauses, variant="O6")
        )
        res = solve_v3_adaptive_min_ii(
            nodes, edges, links, register_count,
            min_ii=lo_ii, max_ii=hi_ii,
            ra_timeout_seconds=ra_timeout_seconds,
            policy_override="always_eager",
            eager_c3_generator=c3_gen,
            hall_filter=hf,
            **kwargs,
        )
        tr = res.setdefault("runtime_feature_trace", {})
        tr["direction_f_sb"] = {
            "enable_twin_sb": enable_twin_sb,
            "enable_stab_sb": enable_stab_sb,
            "enable_b2": enable_b2,
            "twin_group_sizes": [len(g) for g in twin_groups],
        }
        return res

    if not enable_b2:
        return run_for_range(min_ii, max_ii)

    # Selective B2 + SB: run B2 domain propagation per II, then O6 + SB.
    b2_trace = {"b2_pruned_iis": [], "b2_removed_literals": 0, "o6_calls": 0}
    for ii in range(min_ii, max_ii + 1):
        domains, horizon, _ = tight_offset_time_domains(nodes, edges, ii)
        if domains is None:
            b2_trace["b2_pruned_iis"].append(ii)
            continue
        sparse = build_sparse_placements(nodes, domains, links, ii, horizon)
        choices = {
            n: {
                (sparse["var_info"][lit][1],
                 inverse_fold(sparse["var_info"][lit][2], sparse["var_info"][lit][3], ii, horizon))
                for lit in sparse["placements"][n]
            }
            for n in nodes
        }
        prop = b2_propagate_domains(nodes, edges, links, ii, register_count,
                                    domains=choices, pass_cap=pass_cap)
        b2_trace["b2_removed_literals"] += prop["removed"]
        if prop["empty"]:
            b2_trace["b2_pruned_iis"].append(ii)
            continue
        allowed = prop["domains"]

        def b2_filter(placements, var_info, _allowed=allowed, _ii=ii, _h=horizon):
            return {
                lit: info for lit, info in var_info.items()
                if (info[1], inverse_fold(info[2], info[3], _ii, _h)) in _allowed[info[0]]
            }

        b2_trace["o6_calls"] += 1
        res = run_for_range(ii, ii, pre_filter=b2_filter)
        if res.get("minimum_ii") == ii:
            res["runtime_feature_trace"].update(b2_trace)
            return res
        if res.get("unresolved_ii") == ii or res.get("status") not in ("SEARCH_LIMIT_REACHED", "PROVEN_INFEASIBLE"):
            res["runtime_feature_trace"].update(b2_trace)
            return res

    return {
        "status": "SEARCH_LIMIT_REACHED", "minimum_ii": None,
        "certified_lb": max_ii + 1, "mapping": None,
        "runtime_feature_trace": b2_trace,
    }

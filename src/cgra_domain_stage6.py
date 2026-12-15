"""Stage 6 exact difference-constraint domains, symmetry breaking, and bounds."""

from collections import defaultdict, deque
import heapq

from src.cgra_propagation_stage6 import prune_placements
from src.minimum_ii_domain import recurrence_bound_scc


def _validate_graph(nodes, edges):
    nodes = tuple(nodes)
    node_set = set(nodes)
    if len(node_set) != len(nodes):
        raise ValueError("nodes must be unique")
    checked_edges = []
    for source, destination, distance in edges:
        if source not in node_set or destination not in node_set:
            raise ValueError("edge endpoint is not in nodes")
        if isinstance(distance, bool) or not isinstance(distance, int) or distance < 0:
            raise ValueError("dependency distance must be a non-negative integer")
        checked_edges.append((source, destination, distance))
    return nodes, tuple(checked_edges)


def _weak_components(nodes, edges):
    """Return weakly connected components ordered largest-first."""
    adjacency = {node: [] for node in nodes}
    for source, destination, _ in edges:
        if source != destination:
            adjacency[source].append(destination)
            adjacency[destination].append(source)
    seen = set()
    components = []
    for root in nodes:
        if root in seen:
            continue
        seen.add(root)
        queue = deque([root])
        component = []
        while queue:
            node = queue.popleft()
            component.append(node)
            for neighbor in adjacency[node]:
                if neighbor not in seen:
                    seen.add(neighbor)
                    queue.append(neighbor)
        components.append(component)
    components.sort(key=len, reverse=True)
    return components


def _extract_negative_cycle(start_node, count, pred):
    node = start_node
    for _ in range(count):
        node = pred[node][0]
    cycle_steps = []
    seen = {}
    current = node
    while current not in seen:
        seen[current] = len(cycle_steps)
        step = pred[current]
        cycle_steps.append(step)
        current = step[0]
    cycle = cycle_steps[seen[current]:]
    cycle.reverse()
    return tuple(cycle)


def _dijkstra(component, adjacency, start, potentials, reverse_sign=1):
    dist = {node: None for node in component}
    dist[start] = 0
    heap = [(0, 0, start)]
    seq = 0
    h_start = reverse_sign * potentials[start]
    while heap:
        cur_d, _, u = heapq.heappop(heap)
        if cur_d != dist[u]:
            continue
        for v, red_w in adjacency[u]:
            cand = cur_d + red_w
            best = dist[v]
            if best is None or cand < best:
                dist[v] = cand
                seq += 1
                heapq.heappush(heap, (cand, seq, v))
    return {
        node: dist[node] - h_start + reverse_sign * potentials[node]
        for node in component
    }


def _component_bounds(component, comp_edges, II):
    """Run Bellman-Ford + Johnson APSP on one component's difference graph."""
    diff_edges = []
    has_zero_incoming = set()
    for source, destination, distance in comp_edges:
        edge = (source, destination, distance)
        diff_edges.append((source, destination, (1 - distance) * II, edge))
        diff_edges.append((destination, source, distance * II - 1, edge))
        if distance == 0 and source != destination:
            has_zero_incoming.add(destination)

    root = component[0]
    potentials = {node: None for node in component}
    potentials[root] = 0
    pred = {}
    size = len(component)
    for step in range(size):
        updated_node = None
        for src, dst, weight, edge in diff_edges:
            if potentials[src] is None:
                continue
            cand = potentials[src] + weight
            if potentials[dst] is None or cand < potentials[dst]:
                potentials[dst] = cand
                pred[dst] = (src, dst, weight, edge)
                updated_node = dst
        if updated_node is None:
            break
        if step == size - 1:
            return None, None, _extract_negative_cycle(updated_node, size, pred)

    fwd_adj = {node: [] for node in component}
    rev_adj = {node: [] for node in component}
    for src, dst, weight, _ in diff_edges:
        red_w = weight + potentials[src] - potentials[dst]
        fwd_adj[src].append((dst, red_w))
        rev_adj[dst].append((src, red_w))

    lb = {}
    ub = {}
    for candidate in component:
        if candidate in has_zero_incoming:
            continue
        d_from = _dijkstra(component, fwd_adj, candidate, potentials, reverse_sign=1)
        if any(d_from[u] < 0 for u in component):
            continue
        d_to = _dijkstra(component, rev_adj, candidate, potentials, reverse_sign=-1)
        for node in component:
            cand_lb = max(0, -d_to[node])
            cand_ub = d_from[node]
            if node not in lb or cand_lb < lb[node]:
                lb[node] = cand_lb
            if node not in ub or cand_ub > ub[node]:
                ub[node] = cand_ub
    return lb, ub, None


def tight_offset_time_domains(nodes, edges, II):
    """Compute tight component-relative time domains via difference constraints.

    Returns ``(domains, horizon, None)`` where ``domains[v]`` is
    ``range(lb[v], ub[v] + 1)``, or ``(None, 0, certificate_edges)`` if a
    negative difference-constraint cycle proves UNSAT at ``II``.
    """
    if isinstance(II, bool) or not isinstance(II, int) or II <= 0:
        raise ValueError("II must be a positive integer")
    nodes, edges = _validate_graph(nodes, edges)
    if not nodes:
        return {}, 0, None

    components = _weak_components(nodes, edges)
    node_to_comp = {node: idx for idx, comp in enumerate(components) for node in comp}
    comp_edges = [[] for _ in components]
    for edge in edges:
        comp_edges[node_to_comp[edge[0]]].append(edge)

    domains = {}
    for idx, comp in enumerate(components):
        lb, ub, cert = _component_bounds(comp, comp_edges[idx], II)
        if cert is not None:
            return None, 0, cert
        # Global shift invariance fixes min_v t_v == 0 on the largest component;
        # other components may still shift by an arbitrary phase in [0, II - 1].
        phase_slack = 0 if idx == 0 else II - 1
        for node in comp:
            domains[node] = range(lb[node], ub[node] + phase_slack + 1)

    horizon = max(domain.stop for domain in domains.values())
    return domains, horizon, None


def _bfs_distances(adjacency, start):
    dist = {start: 0}
    queue = deque([start])
    while queue:
        u = queue.popleft()
        for v in adjacency[u]:
            if v not in dist:
                dist[v] = dist[u] + 1
                queue.append(v)
    return dist


def _find_automorphism(pes, links, reverse_links, target, sig_0):
    fdist_t = _bfs_distances(links, target)
    bdist_t = _bfs_distances(reverse_links, target)
    by_sig = defaultdict(list)
    for pe in pes:
        if pe != target:
            by_sig[(fdist_t.get(pe, -1), bdist_t.get(pe, -1))].append(pe)

    candidates = {}
    for pe in pes:
        if pe == 0:
            continue
        pool = by_sig.get(sig_0[pe])
        if not pool:
            return False
        candidates[pe] = pool

    order = sorted(candidates, key=lambda pe: len(candidates[pe]))
    mapping = {0: target}
    used = {target}
    assigned = [0]

    def backtrack(idx):
        if idx == len(order):
            return True
        u = order[idx]
        u_self = u in links[u]
        for v in candidates[u]:
            if v in used or (v in links[v]) != u_self:
                continue
            if not all(
                ((a in links[u]) == (mapping[a] in links[v]))
                and ((u in links[a]) == (v in links[mapping[a]]))
                for a in assigned
            ):
                continue
            mapping[u] = v
            used.add(v)
            assigned.append(u)
            if backtrack(idx + 1):
                return True
            assigned.pop()
            used.remove(v)
            del mapping[u]
        return False

    return backtrack(0)


def is_vertex_transitive_torus(connections):
    """Verify explicitly that ``connections`` admits a transitive automorphism group."""
    if not connections or 0 not in connections:
        return False
    pes = sorted(connections)
    links = {pe: set(neighbors) for pe, neighbors in connections.items()}
    reverse_links = {pe: set() for pe in pes}
    for pe, neighbors in links.items():
        if neighbors - links.keys():
            return False
        for nbr in neighbors:
            reverse_links[nbr].add(pe)

    n = len(pes)
    if n == 1:
        return True

    has_self = 0 in links[0]
    out_deg = len(links[0] - {0})
    in_deg = len(reverse_links[0] - {0})
    if any(
        (pe in links[pe]) != has_self
        or len(links[pe] - {pe}) != out_deg
        or len(reverse_links[pe] - {pe}) != in_deg
        for pe in pes
    ):
        return False

    # Fast path for 1D/2D translation-invariant grids and tori on 0..n-1.
    if pes == list(range(n)):
        for rows in range(1, n + 1):
            if n % rows != 0:
                continue
            cols = n // rows
            ok = True
            for dr in range(rows):
                for dc in range(cols):
                    for pe in range(n):
                        r, c = divmod(pe, cols)
                        img = ((r + dr) % rows) * cols + ((c + dc) % cols)
                        shifted = {
                            ((nr + dr) % rows) * cols + ((nc + dc) % cols)
                            for nr, nc in (divmod(nbr, cols) for nbr in links[pe])
                        }
                        if shifted != links[img]:
                            ok = False
                            break
                    if not ok:
                        break
                if not ok:
                    break
            if ok:
                return True

    if n > 32:
        return False

    fdist_0 = _bfs_distances(links, 0)
    bdist_0 = _bfs_distances(reverse_links, 0)
    sig_0 = {pe: (fdist_0.get(pe, -1), bdist_0.get(pe, -1)) for pe in pes}
    return all(_find_automorphism(pes, links, reverse_links, target, sig_0) for target in pes if target != 0)


def symmetry_anchor_candidates(placements, var_info, nodes, edges, connections):
    """Anchor one node to PE 0 when ``connections`` is verified vertex-transitive.

    Returns ``(filtered_var_info, anchor_node)`` where ``anchor_node`` is
    ``None`` when symmetry breaking is inapplicable.
    """
    nodes = tuple(nodes)
    if not nodes or not is_vertex_transitive_torus(connections):
        return var_info, None

    components = _weak_components(nodes, edges)
    degree = dict.fromkeys(nodes, 0)
    for src, dst, _ in edges:
        degree[src] += 1
        degree[dst] += 1

    largest = components[0]
    order = {node: idx for idx, node in enumerate(nodes)}
    candidates = sorted(
        largest,
        key=lambda node: (-degree[node], len(placements.get(node, ())), order[node]),
    )
    anchor_node = None
    for node in candidates:
        literals = placements.get(node, ())
        if not literals:
            continue
        by_pe = defaultdict(set)
        for lit in literals:
            _, pe, cycle, iteration = var_info[lit]
            by_pe[pe].add((cycle, iteration))
        if 0 in by_pe and all(coords == by_pe[0] for coords in by_pe.values()):
            anchor_node = node
            break

    if anchor_node is None:
        return var_info, None

    filtered = {
        lit: info
        for lit, info in var_info.items()
        if info[0] != anchor_node or info[1] == 0
    }
    return filtered, anchor_node


def build_sparse_placements(nodes, domains, connections, II, horizon, *, allowed_pes=None):
    """Build primary variables, ``placements``, ``var_info``, and ``(pe, cycle)`` index sparsely."""
    if isinstance(II, bool) or not isinstance(II, int) or II <= 0:
        raise ValueError("II must be a positive integer")
    if isinstance(horizon, bool) or not isinstance(horizon, int) or horizon < 0:
        raise ValueError("horizon must be a non-negative integer")

    nodes = tuple(nodes)
    var_info = {}
    placements = {}
    slot_index = defaultdict(list)
    next_var = 1

    for node in nodes:
        node_vars = []
        pe_pool = connections if allowed_pes is None else allowed_pes[node]
        times = tuple(domains[node])
        for pe in pe_pool:
            for time in times:
                cycle = (time - horizon) % II
                iteration = (horizon - 1 - time) // II
                var_info[next_var] = (node, pe, cycle, iteration)
                node_vars.append(next_var)
                slot_index[pe, cycle].append(next_var)
                next_var += 1
        placements[node] = node_vars

    return {
        "placements": placements,
        "var_info": var_info,
        "slot_index": dict(slot_index),
        "next_var": next_var,
    }


def _pe_components(connections):
    """Undirected connected component sizes of ``connections``."""
    undir = {pe: set(nbrs) for pe, nbrs in connections.items()}
    for pe, nbrs in connections.items():
        for nbr in nbrs:
            undir[nbr].add(pe)
    seen = set()
    sizes = []
    for root in undir:
        if root in seen:
            continue
        seen.add(root)
        queue = deque([root])
        size = 0
        while queue:
            pe = queue.popleft()
            size += 1
            for nbr in undir[pe]:
                if nbr not in seen:
                    seen.add(nbr)
                    queue.append(nbr)
        sizes.append(size)
    return sizes


def certified_lower_bound(nodes, edges, connections, max_ii):
    """Compute a sound certified lower bound on II without building CNF.

    Combines ResMII, RecMII (SCC), component/neighborhood capacity checks,
    tight difference-constraint negative-cycle checks, and combined C2/C3
    propagation. Returns ``(lb, certificates)``.
    """
    nodes, edges = _validate_graph(nodes, edges)
    links = {pe: set(nbrs) for pe, nbrs in connections.items()}
    if not links or any(nbrs - links.keys() for nbrs in links.values()):
        raise ValueError("invalid PE connections")
    if max_ii is not None and (isinstance(max_ii, bool) or not isinstance(max_ii, int) or max_ii < 1):
        raise ValueError("max_ii must be None or a positive integer")

    certificates = []
    if not nodes:
        return 1, certificates

    pe_count = len(links)
    res_ii = (len(nodes) + pe_count - 1) // pe_count
    if res_ii > 1:
        certificates.append({"kind": "res_mii", "bound": res_ii, "nodes": len(nodes), "pes": pe_count})

    rec_ii, rec_witness = recurrence_bound_scc(nodes, edges)
    if rec_ii > 1:
        certificates.append({"kind": "rec_mii", "bound": rec_ii, "cycle": rec_witness})

    dfg_comps = _weak_components(nodes, edges)
    max_pe_comp = max(_pe_components(links))
    comp_ii = max((len(comp) + max_pe_comp - 1) // max_pe_comp for comp in dfg_comps)
    if comp_ii > 1:
        certificates.append({"kind": "pe_component_capacity", "bound": comp_ii, "max_pe_comp": max_pe_comp})

    reverse_links = {pe: set() for pe in links}
    for pe, nbrs in links.items():
        for nbr in nbrs:
            reverse_links[nbr].add(pe)

    out_nbrs = {node: set() for node in nodes}
    in_nbrs = {node: set() for node in nodes}
    for src, dst, _ in edges:
        if src != dst:
            out_nbrs[src].add(dst)
            in_nbrs[dst].add(src)
    neighborhood_sizes = {
        pe: (
            len({pe} | links[pe]),
            len({pe} | reverse_links[pe]),
            len({pe} | links[pe] | reverse_links[pe]),
        )
        for pe in links
    }

    ii = max(1, res_ii, rec_ii, comp_ii)
    while max_ii is None or ii <= max_ii:
        allowed_pes = {}
        empty_degree_node = None
        for node in nodes:
            need_out = 1 + len(out_nbrs[node])
            need_in = 1 + len(in_nbrs[node])
            need_all = 1 + len(out_nbrs[node] | in_nbrs[node])
            surviving = [
                pe for pe, (cap_out, cap_in, cap_all) in neighborhood_sizes.items()
                if ii * cap_out >= need_out and ii * cap_in >= need_in and ii * cap_all >= need_all
            ]
            if not surviving:
                empty_degree_node = node
                break
            allowed_pes[node] = surviving
        if empty_degree_node is not None:
            certificates.append({
                "ii": ii, "kind": "neighborhood_capacity", "node": empty_degree_node,
            })
            ii += 1
            continue

        domains, horizon, neg_cert = tight_offset_time_domains(nodes, edges, ii)
        if domains is None:
            certificates.append({
                "ii": ii, "kind": "difference_negative_cycle", "cycle": neg_cert,
            })
            ii += 1
            continue

        sparse = build_sparse_placements(
            nodes, domains, links, ii, horizon, allowed_pes=allowed_pes,
        )
        var_info, anchor = symmetry_anchor_candidates(
            sparse["placements"], sparse["var_info"], nodes, edges, links,
        )
        if anchor is not None:
            placements = {node: [] for node in nodes}
            for lit, info in var_info.items():
                placements[info[0]].append(lit)
        else:
            placements = sparse["placements"]

        kept, counts = prune_placements(placements, var_info, edges, links, ii, "combined")
        surviving_nodes = {info[0] for info in kept.values()}
        empty_nodes = [node for node in nodes if node not in surviving_nodes]
        if empty_nodes:
            certificates.append({
                "ii": ii, "kind": "propagation_empty_domain",
                "empty_nodes": tuple(empty_nodes), "pruning_counts": counts,
            })
            ii += 1
            continue

        surviving_slots = {(info[1], info[2]) for info in kept.values()}
        if len(surviving_slots) < len(nodes):
            certificates.append({
                "ii": ii, "kind": "insufficient_surviving_slots",
                "slots": len(surviving_slots), "nodes": len(nodes),
            })
            ii += 1
            continue

        return ii, certificates

    return max_ii + 1, certificates

"""Bounded exact DFG automorphism discovery with sound O6 lex leaders."""

from collections import Counter, defaultdict
from functools import partial
from math import isfinite
from time import monotonic

from src.cgra_compact_o456 import iter_compact_c3_clauses
from src.cgra_symmetry_breaking import solve_o6_sb_min_ii
from src.cgra_v3_research import solve_v3_adaptive_min_ii


def _edge_counter(edges):
    return Counter(edges)


def _freeze(value):
    if isinstance(value, dict):
        return tuple(sorted((_freeze(k), _freeze(v)) for k, v in value.items()))
    if isinstance(value, (list, tuple)):
        return tuple(_freeze(v) for v in value)
    if isinstance(value, set):
        return tuple(sorted((_freeze(v) for v in value), key=repr))
    try:
        hash(value)
        return value
    except TypeError:
        return repr(value)


def verify_dfg_automorphism(nodes, edges, sigma, node_colors=None):
    """Exact check: a bijection preserving node colors and directed edge multiset."""
    nodes = tuple(nodes)
    if set(sigma) != set(nodes) or set(sigma.values()) != set(nodes):
        return False
    colors = node_colors or {}
    if any(_freeze(colors.get(u)) != _freeze(colors.get(sigma[u])) for u in nodes):
        return False
    return _edge_counter(edges) == _edge_counter(
        (sigma[u], sigma[v], distance) for u, v, distance in edges
    )


def discover_dfg_automorphisms(nodes, edges, *, node_colors=None,
                               max_nodes=24, max_visits=20000,
                               time_cap_seconds=0.15):
    """Find a bounded set of exact nonidentity automorphisms; None means budget hit."""
    nodes, edges = tuple(nodes), tuple(tuple(edge) for edge in edges)
    if len(nodes) > max_nodes:
        return None
    deadline = monotonic() + time_cap_seconds
    colors = node_colors or {}
    edge_counts = _edge_counter(edges)
    outgoing, incoming = defaultdict(list), defaultdict(list)
    for u, v, d in edges:
        outgoing[u].append((v, d)); incoming[v].append((u, d))
    # Degree/neighbor signatures only prune; completed maps always get exact verification.
    base = {u: (len(outgoing[u]), len(incoming[u]),
                tuple(sorted(d for _, d in outgoing[u])),
                tuple(sorted(d for _, d in incoming[u])), _freeze(colors.get(u)))
            for u in nodes}
    color_ids = {sig: i for i, sig in enumerate(dict.fromkeys(base.values()))}
    colors_now = {u: color_ids[base[u]] for u in nodes}
    while True:
        refined = {u: (colors_now[u],
                       tuple(sorted((d, colors_now[v]) for v, d in outgoing[u])),
                       tuple(sorted((d, colors_now[v]) for v, d in incoming[u])))
                   for u in nodes}
        ids = {sig: i for i, sig in enumerate(dict.fromkeys(refined.values()))}
        updated = {u: ids[refined[u]] for u in nodes}
        if all((colors_now[u] == colors_now[v]) == (updated[u] == updated[v])
               for u in nodes for v in nodes):
            colors_now = updated
            break
        colors_now = updated
    signatures = colors_now
    if len(set(signatures.values())) == len(nodes):
        return []
    candidates = {u: [v for v in nodes if signatures[u] == signatures[v]] for u in nodes}
    order = sorted(nodes, key=lambda u: (len(candidates[u]), -len(outgoing[u])-len(incoming[u]), str(u)))
    visits, autos = 0, []
    for fixed_src in nodes:
        for fixed_dst in candidates[fixed_src]:
            if fixed_src == fixed_dst:
                continue
            mapping, used = {fixed_src: fixed_dst}, {fixed_dst}

            def search():
                nonlocal visits
                if monotonic() >= deadline or visits >= max_visits:
                    raise TimeoutError
                if len(mapping) == len(nodes):
                    if verify_dfg_automorphism(nodes, edges, mapping, colors):
                        autos.append(dict(mapping))
                        return True
                    return False
                u = next(x for x in order if x not in mapping)
                for v in candidates[u]:
                    if v in used:
                        continue
                    visits += 1
                    if visits > max_visits:
                        raise TimeoutError
                    mapping[u] = v; used.add(v)
                    # Partial edge consistency across every already assigned pair.
                    if all(Counter(d for x, y, d in edges if (x, y) == (a, b)) ==
                           Counter(d for x, y, d in edges if (x, y) == (mapping[a], mapping[b]))
                           for a in mapping for b in mapping):
                        if search():
                            return True
                    used.remove(v); del mapping[u]
                return False

            try:
                if search():
                    break
            except TimeoutError:
                return None
        if autos:
            # A single exact generator is enough to break some, not all, orbit symmetry.
            break
    return autos


def _lex_leader_clauses(placements, var_info, nodes, sigma, start_var):
    """CNF for assignment(nodes) <=lex assignment(sigma(nodes))."""
    coords_by_node = {
        node: {tuple(var_info[lit][1:]) for lit in placements[node]}
        for node in nodes
    }
    if any(coords_by_node[node] != coords_by_node[sigma[node]] for node in nodes):
        return
    fresh = start_var
    prefix = None
    for node in nodes:
        other = sigma[node]
        left = {tuple(var_info[lit][1:]): lit for lit in placements[node]}
        right = {tuple(var_info[lit][1:]): lit for lit in placements[other]}
        coords = sorted(left)
        for i, a in enumerate(coords):
            for b in coords[:i]:
                yield ([-left[a], -right[b]] if prefix is None
                       else [-prefix, -left[a], -right[b]])
        if node == other:
            continue
        eq = fresh; fresh += 1
        for coord in coords:
            yield [eq, -left[coord], -right[coord]]
            yield [-eq, -left[coord], right[coord]]
            yield [-eq, left[coord], -right[coord]]
        if prefix is not None:
            nxt = fresh; fresh += 1
            yield [-nxt, prefix]
            yield [-nxt, eq]
            yield [nxt, -prefix, -eq]
            prefix = nxt
        else:
            prefix = eq


def _auto_c3(placements, var_info, edges, links, II, next_var, *, autos,
             mode="full", stats=None):
    local = {}
    yield from iter_compact_c3_clauses(placements, var_info, edges, links, II,
                                       next_var, mode=mode, variant="O6", stats=local)
    fresh = local["next_var"]
    nodes = tuple(placements)
    pinned = {n for n in nodes if {var_info[lit][1] for lit in placements[n]} == {0}}
    usable = [sigma for sigma in autos if all(sigma[n] == n for n in pinned)]
    stride = 2 * len(nodes) + 1
    for i, sigma in enumerate(usable):
        yield from _lex_leader_clauses(placements, var_info, nodes, sigma, fresh + i * stride)
    if stats is not None:
        stats["next_var"] = fresh + len(usable) * stride


def solve_direction_aut_sb_min_ii(nodes, edges, links, register_count=4, *,
                                  min_ii=1, max_ii=12, wall_timeout=10.0,
                                  ra_timeout_seconds=2.0, max_aut_nodes=24,
                                  aut_time_cap_seconds=0.15, node_colors=None, **kwargs):
    """Run bounded exact DFG-aut SB; fall open to established O6 SB on discovery miss."""
    nodes, edges = tuple(nodes), tuple(tuple(edge) for edge in edges)
    if not isinstance(wall_timeout, (int, float)) or not isfinite(wall_timeout) or wall_timeout <= 0:
        raise ValueError("wall_timeout must be positive and finite")
    discovery_cap = min(aut_time_cap_seconds, wall_timeout)
    autos = discover_dfg_automorphisms(
        nodes, edges, node_colors=node_colors, max_nodes=max_aut_nodes,
        time_cap_seconds=discovery_cap,
    )
    if not autos:
        result = solve_o6_sb_min_ii(nodes, edges, links, register_count,
                                    min_ii=min_ii, max_ii=max_ii,
                                    ra_timeout_seconds=ra_timeout_seconds, **kwargs)
        result.setdefault("runtime_feature_trace", {})["direction_aut_sb"] = "fallback_o6_sb_twin"
        return result
    result = solve_v3_adaptive_min_ii(
        nodes, edges, links, register_count, min_ii=min_ii, max_ii=max_ii,
        ra_timeout_seconds=ra_timeout_seconds, policy_override="always_eager",
        eager_c3_generator=partial(_auto_c3, autos=autos), **kwargs,
    )
    result.setdefault("runtime_feature_trace", {})["direction_aut_sb"] = {
        "exact_generators": len(autos), "discovery_nodes": len(nodes),
        "discovery_time_cap_seconds": discovery_cap,
    }
    return result

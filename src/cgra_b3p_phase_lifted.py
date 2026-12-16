"""Constructive phase-lifted search with an exact same-II O6 fallback."""
from time import monotonic

from src.cgra_compact_o456 import solve_compact_min_ii
from src.cgra_min_ii_verified import SEARCH_LIMIT_REACHED
from src.register_allocator_verified import STATUS_PROVEN_FEASIBLE, STATUS_TIMEOUT, STATUS_UNKNOWN, register_allocation
from src.fixed_ii_reference import validate_mapping

STATUS_UNKNOWN_LOCAL = "UNKNOWN"


class _Budget(Exception):
    pass


class _PotentialDSU:
    """Rollback DSU storing integer potentials value[node] - value[parent]."""
    def __init__(self, nodes):
        self.parent = {n: n for n in nodes}
        self.weight = {n: 0 for n in nodes}
        self.log = []

    def find(self, x):
        delta = 0
        while self.parent[x] != x:
            delta += self.weight[x]
            x = self.parent[x]
        return x, delta

    def mark(self):
        return len(self.log)

    def rollback(self, mark):
        while len(self.log) > mark:
            child, parent, old_weight = self.log.pop()
            self.parent[child], self.weight[child] = parent, old_weight

    def constrain(self, u, v, difference):
        ru, du = self.find(u)
        rv, dv = self.find(v)
        if ru == rv:
            return dv - du == difference
        self.log.append((rv, self.parent[rv], self.weight[rv]))
        self.parent[rv] = ru
        self.weight[rv] = difference + du - dv
        return True


def _closure_consistent(nodes, edges, phases, ii, tick):
    assigned = tuple(n for n in nodes if n in phases)
    idx = {n: i for i, n in enumerate(assigned)}
    inf = 10**18
    dist = [[inf] * len(assigned) for _ in assigned]
    for i in range(len(assigned)):
        dist[i][i] = 0
    for u, v, d in edges:
        if u in idx and v in idx:
            # 1-d*II <= T[v]-T[u] <= II-d*II
            dist[idx[u]][idx[v]] = min(dist[idx[u]][idx[v]], ii - d * ii)
            dist[idx[v]][idx[u]] = min(dist[idx[v]][idx[u]], d * ii - 1)
    for k in range(len(assigned)):
        for i in range(len(assigned)):
            if dist[i][k] == inf:
                continue
            for j in range(len(assigned)):
                tick()
                if dist[k][j] != inf and dist[i][j] > dist[i][k] + dist[k][j]:
                    dist[i][j] = dist[i][k] + dist[k][j]
        if any(dist[i][i] < 0 for i in range(len(assigned))):
            return False
    return True


def _b3_search(nodes, edges, connections, ii, registers, deadline, budget, ir_aware=True, closure=True):
    nodes, edges = tuple(nodes), tuple(edges)
    if len(set(nodes)) != len(nodes) or any(u not in nodes or v not in nodes or type(d) is not int or d < 0 for u, v, d in edges):
        raise ValueError("expected unique nodes and non-negative edges with known endpoints")
    pes = tuple(sorted(connections))
    if not nodes:
        return {}, None
    if len(nodes) > len(pes) * ii:
        return None, None
    incident = {n: [] for n in nodes}
    for edge in edges:
        incident[edge[0]].append(edge)
        if edge[1] != edge[0]:
            incident[edge[1]].append(edge)
    mapping, phases, occupied = {}, {}, set()
    dsu = _PotentialDSU(nodes)
    explored = 0

    def tick():
        nonlocal explored
        explored += 1
        if explored > budget or monotonic() >= deadline:
            raise _Budget

    def choose():
        remaining = [n for n in nodes if n not in mapping]
        return min(remaining, key=lambda n: (-sum(1 for e in incident[n] if (e[1] if e[0] == n else e[0]) in mapping), len(pes) * ii, str(n)))

    def visit():
        tick()
        if len(mapping) == len(nodes):
            ok, _ = validate_mapping(nodes, edges, connections, ii, mapping)
            if not ok:
                return None
            alloc = None
            if registers is not None:
                folded = {n: (pe, time % ii, -(time // ii) - 1) for n, (pe, time) in mapping.items()}
                alloc = register_allocation(folded, edges, ii, registers, nodes=nodes, connections=connections,
                                            timeout_seconds=max(.001, deadline - monotonic()))
                if alloc.get("status") != STATUS_PROVEN_FEASIBLE or alloc.get("proven_feasible") is not True:
                    return None
            return dict(mapping), alloc
        node = choose()
        # OR-first tries the earliest compatible PE before advancing phase.
        candidates = [(pe, phi) for pe in pes for phi in range(ii)]
        for pe, phi in candidates:
            tick()
            slot = (pe, phi)
            if slot in occupied:
                continue
            if ir_aware:
                # Preserve the first overwrite point: source PE slots inside a live delay stay empty.
                invalid = False
                for u, v, d in edges:
                    if not (v == node and u in mapping or u == node and v in mapping):
                        continue
                    up, ut = mapping[u] if u in mapping else (pe, 0)
                    vp, vt = mapping[v] if v in mapping else (pe, 0)
                    if u == node:
                        up = pe
                    if v == node:
                        vp = pe
                    delta = int((phases[v] if v in phases else phi) <= (phases[u] if u in phases else phi)) - d
                    delay = (phases[v] if v in phases else phi) - (phases[u] if u in phases else phi) + delta * ii + d * ii
                    if not 1 <= delay <= ii:
                        invalid = True
                        break
                    if up != vp and vp not in connections.get(up, ()):
                        invalid = True
                        break
                    if up != vp and any((up, (ut + s) % ii) in occupied for s in range(1, delay)):
                        invalid = True
                        break
                if invalid:
                    continue
            mark = dsu.mark()
            phases[node] = phi
            feasible = True
            for u, v, d in incident[node]:
                if u not in phases or v not in phases:
                    continue
                delta = int(phases[v] <= phases[u]) - d
                if not dsu.constrain(u, v, delta):
                    feasible = False
                    break
            if feasible and (not closure or _closure_consistent(nodes, edges, phases, ii, tick)):
                # Align a newly joined component to the absolute lift of its first assigned neighbor.
                proposals = []
                for u, v, d in incident[node]:
                    other = v if u == node else u
                    if other not in mapping:
                        continue
                    delta = int(phases[v] <= phases[u]) - d
                    edge_dt = phi - phases[other] + delta * ii if v == node else phi - phases[other] - delta * ii
                    proposals.append(mapping[other][1] + edge_dt)
                if proposals and any(value != proposals[0] for value in proposals[1:]):
                    feasible = False
                if not feasible:
                    del phases[node]
                    dsu.rollback(mark)
                    continue
                time = proposals[0] if proposals else phi
                mapping[node] = (pe, time)
                occupied.add(slot)
                result = visit()
                if result is not None:
                    return result
                occupied.remove(slot)
                del mapping[node]
            del phases[node]
            dsu.rollback(mark)
        return None

    try:
        result = visit()
        return result if result else (None, None)
    except _Budget:
        return STATUS_UNKNOWN_LOCAL, None


def solve_b3p_fixed_ii(nodes, edges, connections, register_count=None, *, ii, budget_seconds=2.0,
                       search_budget=2_000_000, ir_aware=True, closure=True, fallback=True, **o6_kwargs):
    """Find a valid witness at exactly ``ii``; constructive failure is UNKNOWN."""
    if type(ii) is not int or ii < 1:
        raise ValueError("ii must be a positive integer")
    if budget_seconds <= 0 or type(search_budget) is not int or search_budget < 1:
        raise ValueError("budgets must be positive")
    start, deadline = monotonic(), monotonic() + budget_seconds
    found, alloc = _b3_search(nodes, edges, connections, ii, register_count, deadline, search_budget,
                              ir_aware, closure)
    if found == STATUS_UNKNOWN_LOCAL:
        pass
    elif found is not None:
        return {"status": STATUS_PROVEN_FEASIBLE, "minimum_ii": ii, "mapping": found, "register_allocation": alloc,
                "method": "B3-P", "b3_seconds": monotonic() - start}
    if fallback and monotonic() < deadline:
        remaining = max(.001, deadline - monotonic())
        result = solve_compact_min_ii(nodes, edges, connections, register_count, min_ii=ii, max_ii=ii,
                                      ra_timeout_seconds=remaining, **o6_kwargs)
        if result.get("status") == STATUS_PROVEN_FEASIBLE and result.get("minimum_ii") == ii:
            result["method"] = "O6-fallback"
            result["b3_seconds"] = monotonic() - start
            return result
        if result.get("status") == SEARCH_LIMIT_REACHED:
            return {"status": "PROVEN_INFEASIBLE", "minimum_ii": ii, "mapping": None,
                    "method": "O6-fallback", "b3_seconds": monotonic() - start}
    return {"status": STATUS_UNKNOWN if found == STATUS_UNKNOWN_LOCAL else STATUS_UNKNOWN,
            "minimum_ii": None, "unresolved_ii": ii, "mapping": None, "method": "B3-P",
            "b3_seconds": monotonic() - start}


def solve_b3p_min_ii(nodes, edges, connections, register_count=None, *, min_ii=1, max_ii=12,
                     budget_seconds=2.0, search_budget=2_000_000, **kwargs):
    """Search increasing II; only O6 may certify an infeasible II."""
    if type(min_ii) is not int or type(max_ii) is not int or min_ii < 1 or max_ii < min_ii:
        raise ValueError("expected 1 <= min_ii <= max_ii")
    started = monotonic()
    for ii in range(min_ii, max_ii + 1):
        remaining = budget_seconds - (monotonic() - started)
        if remaining <= 0:
            return {"status": STATUS_UNKNOWN, "minimum_ii": None, "unresolved_ii": ii, "mapping": None}
        result = solve_b3p_fixed_ii(nodes, edges, connections, register_count, ii=ii,
                                    budget_seconds=remaining, search_budget=search_budget, **kwargs)
        if result["status"] == STATUS_PROVEN_FEASIBLE:
            result["minimum_ii"] = ii
            return result
        if result["status"] != "PROVEN_INFEASIBLE":
            return result
    return {"status": SEARCH_LIMIT_REACHED, "minimum_ii": None, "certified_lb": max_ii + 1, "mapping": None}

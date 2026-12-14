from itertools import product
from random import Random
from pysat.solvers import Solver
from d12_support import encode_c3_relation
from src.cgra_verified import encode_C3


def expected(mapping, edges, links, ii, use_retention=True):
    for u, v, distance in edges:
        p, start = mapping[u]
        q, end = mapping[v]
        end += distance * ii
        if not 1 <= end - start <= ii:
            return False
        if p == q:
            continue
        if q not in links[p]:
            return False
        if use_retention:
            for writer, (r, time) in mapping.items():
                if writer not in (u, v) and r == p:
                    if any((tick - time) % ii == 0 for tick in range(start + 1, end)):
                        return False
    return True


def check(domain, edges, links, ii, horizon, expected_count=None):
    places = {node: [] for node in domain}
    original = {}
    var_info = {}
    for node in domain:
        for pe, time in domain[node]:
            variable = 7 + 2 * len(var_info)
            places[node].append(variable)
            original[variable] = (pe, time)
            period, phase = divmod(time - horizon, ii)
            var_info[variable] = (node, pe, phase, -period - 1)
    next_var = max(var_info, default=0) + 1
    baseline, _ = encode_C3(places, var_info, edges, links, ii, next_var)
    formulas = {}
    for mode in ("support", "bidirectional", "forbidden"):
        clauses, after = encode_c3_relation(places, var_info, edges, links, ii, next_var, mode=mode)
        assert after == next_var
        assert all(abs(literal) in var_info for clause in clauses for literal in clause)
        formulas[mode] = clauses
    attempts, valid_count, preservation_draws = 0, 0, 0
    with Solver(name="g3", bootstrap_with=baseline) as solver:
        for choice in product(*places.values()):
            selection = set(choice)
            mapping = dict(zip(domain, map(original.__getitem__, choice), strict=True))
            valid = expected(mapping, edges, links, ii)
            valid_count += valid
            attempts += 1
            preservation_draws += not valid and expected(mapping, edges, links, ii, use_retention=False)
            assumptions = [x if x in selection else -x for x in var_info]
            assert solver.solve(assumptions=assumptions) == valid, (mapping, edges, ii, "V1")
            for mode, clauses in formulas.items():
                actual = all(any((x in selection if x > 0 else -x not in selection)
                                 for x in clause) for clause in clauses)
                assert actual == valid, (mapping, edges, ii, mode)
    if expected_count is not None:
        assert expected_count == valid_count, (expected_count, valid_count)
    return attempts, valid_count, preservation_draws


fixtures = (
    # Full period, same phase on distinct PEs, writer wraps into phase 0.
    ({0: [(0, 3)], 1: [(1, 3)], 2: [(0, 0), (0, 3), (1, 0)]}, [(0, 1, 1)], {0: {1}, 1: set()}, 4, 0, 2),
    # Same-PE internal storage accepts the same intermediate overwrite.
    ({0: [(0, 3)], 1: [(0, 1)], 2: [(0, 0)]}, [(0, 1, 1)], {0: set()}, 4, 0, 1),
    # Delay 1 allows a source-PE write at the destination timing.
    ({0: [(0, 3)], 1: [(1, 0)], 2: [(0, 0)]}, [(0, 1, 1)], {0: {1}, 1: set()}, 4, 0, 1),
    # Only reverse direction exists.
    ({0: [(0, 3)], 1: [(1, 0)]}, [(0, 1, 1)], {0: set(), 1: {0}}, 4, 5, 0),
    # Self-loop with same selected literal can support itself.
    ({0: [(0, 3), (0, 0), (1, 3)]}, [(0, 0, 1)], {0: {1}, 1: set()}, 4, 7, 3),
    # d=2 gives delay 1 despite a negative absolute endpoint.
    ({0: [(0, 3)], 1: [(1, -4)]}, [(0, 1, 2)] * 2, {0: {1}, 1: set()}, 4, 1, 1),
    # Distinct distances on repeated ordered endpoints cannot both satisfy the window.
    ({0: [(0, 3)], 1: [(1, -4)]}, [(0, 1, 2), (0, 1, 3)], {0: {1}, 1: set()}, 4, 1, 0),
    # Two overlapping retaining values, writer applies to both chosen pairs.
    ({0: [(0, 3)], 1: [(1, 1)], 2: [(2, 2)], 3: [(0, 0), (1, 0)]},
     [(0, 1, 1), (0, 2, 1)], {0: {1, 2}, 1: set(), 2: set()}, 4, 5, 1),
)
totals = [0, 0, 0]
for fixture in fixtures:
    totals = list(map(sum, zip(totals, check(*fixture))))
print("Targeted fixtures", len(fixtures), "assignments, valid, retention-only rejection", totals)

random = Random(20261215)
totals = [0, 0, 0]
for _ in range(1200):
    nodes = range(random.randint(1, 4))
    pes = range(random.randint(1, 3))
    ii = random.randint(1, 5)
    horizon = random.randint(0, 10)
    links = {p: {q for q in pes if random.random() < .45} for p in pes}
    domains = {
        node: list(dict.fromkeys((random.choice(pes), random.randint(-10, 10))
                                 for _ in range(random.randint(1, 6))))
        for node in nodes
    }
    edges = [
        (random.choice(nodes), random.choice(nodes), random.randint(0, 4))
        for _ in range(random.randint(0, 4))
    ]
    totals = list(map(sum, zip(totals, check(domains, edges, links, ii, horizon))))
print("Seeded fixtures", 1200, "assignments, valid, retention-only rejection", totals)
print("All modes and direct V1 C3 agree with independent absolute-time oracle.")

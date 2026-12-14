from itertools import product
from random import Random

from src.cgra_min_ii_verified import compute_rec_ii, solve_minimum_ii


def oracle(nodes, edges):
    """Find the smallest total distance of a closed walk for each length."""
    ratios = []
    for start in nodes:
        costs = {start: 0}
        for length in range(1, len(nodes) + 1):
            next_costs = {}
            for source, destination, distance in edges:
                if source in costs:
                    cost = costs[source] + distance
                    next_costs[destination] = min(cost, next_costs.get(destination, cost))
            costs = next_costs
            if start in costs:
                distance = costs[start]
                if distance == 0:
                    return None
                ratios.append((length + distance - 1) // distance)
    return max(ratios, default=0)


def check(nodes, edges):
    expected = oracle(nodes, edges)
    try:
        actual = compute_rec_ii(iter(nodes), (iter(edge) for edge in edges), recurrence_method="relaxation")
    except ValueError as exc:
        assert expected is None and "zero-distance" in str(exc), (nodes, edges, exc)
    else:
        assert actual == expected, (nodes, edges, actual, expected)
    return expected is not None


valid, rejected = 0, 0
for size in range(4):
    nodes = tuple(range(size))
    arcs = tuple(product(nodes, repeat=2))
    for distances in product((None, 0, 2), repeat=len(arcs)):
        edges = [(u, v, d) for (u, v), d in zip(arcs, distances) if d is not None]
        if check(nodes, edges):
            valid += 1
        else:
            rejected += 1

random = Random(20261215)
for _ in range(1000):
    nodes = tuple(range(random.randint(1, 9)))
    edges = [(random.choice(nodes), random.choice(nodes), random.choice((1, 2, 3, 10 ** 80)))
             for _ in range(random.randint(0, 35))]
    edges.extend((u, v, 0) for u, v in product(nodes, repeat=2)
                 if u < v and random.random() < 0.2)
    random.shuffle(edges)
    assert check(nodes, edges)
print(f"Exhaustive {valid+rejected} graphs: {valid} exact values, {rejected} zero-distance rejections. Random multigraphs: 1000 exact values.")

for nodes, edges in (
    ((), ()),
    ((0,), ((0, 0, 1),)),
    ((0, 1), ((0, 1, 0), (1, 0, 1))),
    ((0, 1), ((0, 1, 3),)),
    ((0, 1, 2), ((0, 1, 0), (1, 2, 0), (2, 0, 1))),
):
    for cap in (1, 2, 4):
        for registers in (0, 1, 4):
            args = (nodes, edges, {0: {1}, 1: {0}}, registers)
            baseline = solve_minimum_ii(*args, max_II=cap)
            actual = solve_minimum_ii(*args, max_II=cap, recurrence_method="relaxation")
            for key in ("minimum_ii", "mII", "status", "examined_ii", "failure_reason", "mapping"):
                assert actual[key] == baseline[key], (nodes, edges, cap, registers, key)
print("45 public solver integration cases: status, lower bound, minimum II, examined II, reason and mapping match.")

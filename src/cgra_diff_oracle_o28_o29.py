"""Independent bounded oracle and deterministic cases for O28/O29.

The oracle enumerates absolute-time mappings, checks them with the executable
specification, then asks the separate brute-force RA oracle. It intentionally
does not inspect solver clauses or model decoding.
"""

from itertools import product
import random

from src.fixed_ii_reference import validate_mapping


def reference_horizon(nodes, edges, ii):
    """Finite search bound from the path-translation argument."""
    step = max((max(abs(1 - d * ii), abs((1 - d) * ii))
                for u, v, d in edges if u != v), default=0)
    return 2 * max(0, len(nodes) - 1) * step + ii


def _ra_feasible(nodes, edges, links, ii, registers, mapping):
    # Delayed import keeps this module usable without importing test helpers at load time.
    from tests.register_allocation.oracles import ra_bruteforce_oracle

    result = ra_bruteforce_oracle(
        nodes, edges, links, ii, registers, mapping, convention="absolute"
    )
    return result["feasible"]


def fixed_ii_oracle(nodes, edges, connections, ii, register_count=None):
    """Return an exhaustive witness, or None, for bounded fixed-II mapping."""
    nodes, edges = tuple(nodes), tuple(tuple(e) for e in edges)
    horizon = reference_horizon(nodes, edges, ii)
    if register_count is not None and len(nodes) > len(connections) * ii:
        return None
    placements = tuple((pe, time) for pe in connections for time in range(horizon))
    for choice in product(placements, repeat=len(nodes)):
        mapping = dict(zip(nodes, choice))
        if not validate_mapping(nodes, edges, connections, ii, mapping)[0]:
            continue
        if register_count is None or _ra_feasible(
            nodes, edges, connections, ii, register_count, mapping
        ):
            return mapping
    return None


def minimum_ii_oracle(nodes, edges, connections, register_count, max_ii, min_ii=1):
    for ii in range(min_ii, max_ii + 1):
        if fixed_ii_oracle(nodes, edges, connections, ii, register_count) is not None:
            return ii
    return None


def deterministic_cases(seed=28029, count=12):
    """Small reproducible instances covering edge and topology corner cases."""
    rng = random.Random(seed)
    fixed = [
        ("sparse_disconnected", (0, 1, 2), ((0, 1, 0),), {0: set(), 1: set(), 2: set()}, 2, 3),
        ("directed_one_way", (0, 1, 2), ((0, 1, 0), (1, 2, 1)), {0: {1}, 1: set()}, 2, 4),
        ("parallel_self_positive", (0, 1), ((0, 1, 1), (0, 1, 1), (1, 1, 2)), {0: {1}, 1: set()}, 2, 4),
        ("boundary_ii", (0, 1), ((0, 1, 0),), {0: {1}, 1: set()}, 1, 2),
        ("high_distance", (0, 1), ((0, 1, 5),), {0: {1}, 1: set()}, 2, 3),
    ]
    for index in range(count):
        size = rng.choice((2, 3))
        nodes = tuple(range(size))
        pes = rng.choice((1, 2, 3))
        links = {p: {q for q in range(pes) if q != p and rng.random() < .55}
                 for p in range(pes)}
        edges = []
        # Only forward zero-distance dependencies keep the graph within contract.
        for u in nodes:
            for v in nodes:
                if u < v and rng.random() < .28:
                    edges.append((u, v, 0))
                if rng.random() < .12:
                    edges.append((u, v, rng.choice((1, 2, 4))))
        fixed.append((f"seeded_{index:02d}", nodes, tuple(edges), links,
                      rng.choice((0, 1, 2)), rng.choice((2, 3, 4))))
    return fixed


def challenge_set(seed=29028, sizes=None):
    """Generate the requested larger structural challenge cohort."""
    rng = random.Random(seed)
    sizes = sizes or {}
    cases = []
    for kind, default_size in (("hard_unsat", 32), ("large_encoding", 48),
                               ("high_fanout", 40), ("ra_stress", 36),
                               ("hall_bottleneck", 32), ("directed_sparse", 48)):
        size = sizes.get(kind, default_size)
        if not isinstance(size, int) or isinstance(size, bool) or size < 2:
            raise ValueError(f"{kind} size must be an integer >= 2")
        if not 32 <= size <= 48:
            raise ValueError(f"{kind} size must be between 32 and 48")
        nodes = list(range(size))
        edges = []
        if kind == "high_fanout":
            edges = [(0, v, 0) for v in range(1, size)]
        elif kind == "ra_stress":
            edges = [(i, i + 1, 0) for i in range(size - 1)]
            edges += [(i, i + 2, 1) for i in range(size - 2)]
        elif kind == "hall_bottleneck":
            edges = [(i, i + 1, 0) for i in range(size - 1)]
        elif kind == "directed_sparse":
            edges = [(i, i + 1, rng.choice((0, 1, 3))) for i in range(size - 1)]
        elif kind == "large_encoding":
            edges = [(i, i + 1, 0) for i in range(size - 1)]
            edges += [(i, i + 8, 2) for i in range(size - 8)]
        elif kind == "hard_unsat":
            edges = [(i, i + 1, 0) for i in range(size - 1)]
            edges.append((size - 1, size - 1, 0))  # impossible zero-distance recurrence
        grid = (4, 4) if len(cases) % 3 == 0 else (6, 6) if len(cases) % 3 == 1 else (8, 8)
        rows, cols = grid
        connections = {
            str(r * cols + c): [
                str(((r + dr) % rows) * cols + ((c + dc) % cols))
                for dr, dc in ((0, 1), (0, -1), (1, 0), (-1, 0))
            ]
            for r in range(rows) for c in range(cols)
        }
        cases.append({
            "id": kind, "nodes": nodes, "edges": edges,
            "connections": connections,
            "register_count": 1 if kind in ("ra_stress", "hall_bottleneck") else 8,
            "grid": [rows, cols],
            "max_ii": 16,
            "expected_pressure": kind,
            "expected_outcome": "UNSAT" if kind == "hard_unsat" else "DISCOVERY",
            "rationale": "zero-distance self recurrence is impossible" if kind == "hard_unsat" else None,
        })
    return cases

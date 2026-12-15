"""Architecture fixtures and projection checks for O0, O6, and O6-Prog.

This layer keeps the existing single-issue, unit-latency M_abstract contract and
supplies architecture-specific PE domains, directed links, operation support,
and RF capacity checks around the existing encoders.
"""

from collections import defaultdict
from itertools import count
from pathlib import Path
import csv
import platform
from time import perf_counter

from pysat.solvers import Solver

from src.cgra_compact_o456 import iter_compact_c3_clauses
from src.cgra_encoding_stage6 import _iter_c1_stream, _iter_c2_stream
from src.cgra_o6_progressive import ProgressiveO6Encoder
from src.cgra_v3_research import iter_factorized_c3_clauses
from src.fixed_ii_reference import validate_mapping


def architecture_cases():
    """Return small, deterministic architectures covering the WP19-21 scope."""
    mesh = {0: {1}, 1: {0, 2}, 2: {1}}
    king = {p: set() for p in range(9)}
    for y in range(3):
        for x in range(3):
            p = y * 3 + x
            king[p] = {
                yy * 3 + xx for yy in range(max(0, y - 1), min(3, y + 2))
                for xx in range(max(0, x - 1), min(3, x + 2))
                if (xx, yy) != (x, y)
            }
    return {
        "mesh_non_torus": {"connections": mesh, "ops": {n: {0, 1, 2} for n in "uvw"},
                           "rf_group": {p: p for p in mesh}, "rf_capacity": {p: 3 for p in mesh}},
        "king_8_neighbor": {"connections": king, "ops": {"u": {0, 1, 3}, "v": {1, 4, 5}, "w": {3, 5, 8}},
                            "rf_group": {p: p for p in king}, "rf_capacity": {p: 3 for p in king}},
        "irregular_directed": {"connections": {0: {1, 2}, 1: {2}, 2: set()},
                                "ops": {n: {0, 1, 2} for n in "uvw"},
                                "rf_group": {0: 0, 1: 1, 2: 2}, "rf_capacity": {0: 2, 1: 3, 2: 1}},
        "heterogeneous_pe": {"connections": {0: {1}, 1: {0, 2}, 2: {1}},
                             "ops": {"u": {0, 2}, "v": {1}, "w": {0, 1, 2}},
                             "rf_group": {0: 0, 1: 1, 2: 2}, "rf_capacity": {0: 2, 1: 3, 2: 1}},
        "asymmetric_shared_rf": {"connections": {0: {1}, 1: {0, 2}, 2: {1}},
                                  "ops": {n: {0, 1, 2} for n in "uvw"},
                                  "rf_group": {0: "shared-a", 1: "shared-a", 2: "local-c"},
                                  "rf_capacity": {"shared-a": 3, "local-c": 1}},
    }


def _placement_data(architecture, ii=3):
    nodes = ("u", "v", "w")
    edge_set = (("u", "v", 0), ("v", "w", 0), ("w", "u", 1))
    placements, info = {n: [] for n in nodes}, {}
    for node in nodes:
        for pe in sorted(architecture["ops"][node]):
            for time in range(3):
                lit = 100 + 13 * len(info)
                placements[node].append(lit)
                q, cycle = divmod(time, ii)
                info[lit] = node, pe, cycle, -q - 1
    return nodes, edge_set, placements, info


def _clauses(architecture, variant, ii=3):
    nodes, edges, placements, info = _placement_data(architecture, ii)
    links = architecture["connections"]
    cursor = max(info, default=0) + 17
    stats = {}
    if variant == "O0":
        clauses = list(_iter_c1_stream(placements, cursor, "hybrid", 6, stats))
        clauses += list(_iter_c2_stream(placements, info, stats["next_var"], "hybrid", 6, stats))
        clauses += list(iter_factorized_c3_clauses(placements, info, edges, links, ii,
                                                    stats["next_var"], stats=stats))
    elif variant == "O6":
        clauses = list(_iter_c1_stream(placements, cursor, "hybrid", 6, stats))
        clauses += list(_iter_c2_stream(placements, info, stats["next_var"], "hybrid", 6, stats))
        clauses += list(iter_compact_c3_clauses(placements, info, edges, links, ii,
                                                 stats["next_var"], variant="O6", stats=stats))
    elif variant == "O6-Prog":
        clauses = list(_iter_c1_stream(placements, cursor, "hybrid", 6, stats))
        clauses += list(_iter_c2_stream(placements, info, stats["next_var"], "hybrid", 6, stats))
        encoder = ProgressiveO6Encoder(placements, info, edges, links, ii, stats["next_var"])
        clauses += list(encoder.iter_base_clauses())
        for edge in edges:
            for source in placements[edge[0]]:
                clauses += encoder.promote_edge_source(edge, source)
    else:
        raise ValueError(f"unknown variant: {variant}")
    return clauses, nodes, edges, placements, info


def projected_models(architecture, variant, ii=3):
    """Enumerate primary placement projections for one architecture and encoder."""
    clauses, nodes, edges, placements, info = _clauses(architecture, variant, ii)
    result = set()
    with Solver(name="g3", bootstrap_with=clauses) as solver:
        while solver.solve():
            chosen = tuple(sorted(lit for lit in solver.get_model() if lit in info))
            if len(chosen) != len(nodes) or any(sum(lit in chosen for lit in ps) != 1
                                                 for ps in placements.values()):
                raise AssertionError("encoding did not select exactly one placement per node")
            mapping = {info[lit][0]: (info[lit][1], info[lit][2] - (info[lit][3] + 1) * ii)
                       for lit in chosen}
            valid, reasons = validate_mapping(nodes, edges, architecture["connections"], ii, mapping)
            if not valid:
                raise AssertionError(f"{variant} projection failed independent validation: {reasons}")
            result.add(chosen)
            solver.add_clause([-lit for lit in chosen])
    return result


def validate_architecture_mapping(nodes, edges, architecture, II, mapping, *, op_by_node=None):
    """Check M_abstract legality, PE operation support, and modeled RF capacity.

    RF usage is the maximum count of live node values at any periodic phase,
    summed per RF group. This is an explicit capacity contract, not an RA model.
    """
    links = architecture["connections"]
    ok, reasons = validate_mapping(nodes, edges, links, II, mapping)
    reasons = list(reasons)
    for node, (pe, _) in mapping.items():
        allowed_pes = architecture["ops"].get(node)
        if allowed_pes is not None and pe not in allowed_pes:
            reasons.append({"kind": "unsupported_op", "node": node,
                            "op": op_by_node.get(node) if op_by_node else None,
                            "pe": pe})
    live = defaultdict(list)
    for node, (pe, start) in mapping.items():
        ends = [mapping[v][1] + d * II for u, v, d in edges if u == node and v in mapping]
        end = max(ends, default=start + 1)
        group = architecture["rf_group"][pe]
        for phase in range(II):
            first = (start - phase) // II - 1
            last = (end - phase) // II + 2
            if any(start <= phase + k * II < end for k in range(first, last)):
                live[group].append(phase)
    for group, phases in live.items():
        peak = max((phases.count(phase) for phase in range(II)), default=0)
        if peak > architecture["rf_capacity"][group]:
            reasons.append({"kind": "rf_capacity", "group": group, "peak": peak,
                            "capacity": architecture["rf_capacity"][group]})
    return not reasons, reasons


def benchmark(output):
    """Write reproducible encoder projection timings for the small suite fixtures."""
    rows = []
    for name, architecture in architecture_cases().items():
        expected = None
        for variant in ("O0", "O6", "O6-Prog"):
            start = perf_counter()
            models = projected_models(architecture, variant)
            elapsed = perf_counter() - start
            if expected is None:
                expected = models
            if models != expected:
                raise AssertionError(f"{name}: {variant} projection differs from O0")
            rows.append({"architecture": name, "variant": variant, "ii": 3,
                         "projected_models": len(models), "projection_equivalent": True,
                         "elapsed_seconds": f"{elapsed:.6f}", "python": platform.python_version(),
                         "platform": platform.platform(), "solver": "Glucose3",
                         "pinned_sha": "165e9ebfb4fa68ddd67f140829e30af724b9dfe1",
                         "scope": "bounded synthetic M_abstract fixture"})
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return rows


if __name__ == "__main__":
    benchmark(Path(__file__).parents[1] / "docs/overnight_optimization/20261215t165621z/tables/ARCH_GENERALIZATION_RESULTS.csv")

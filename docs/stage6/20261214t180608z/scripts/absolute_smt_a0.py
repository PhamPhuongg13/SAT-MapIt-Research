"""Independent Z3 cross-check for the absolute A0 contract on a 4x4 torus."""

import argparse
import json
from pathlib import Path
from time import monotonic

import z3

from b05_pilot import official_graphs
from src.fixed_ii_reference import validate_mapping


def solve(nodes, edges, ii, timeout_ms, *, capture=None):
    """Use unbounded integer times, direct modulo occupancy, and edge semantics."""
    solver = z3.Solver()
    solver.set(timeout=timeout_ms)
    row = {node: z3.Int(f"r_{node}") for node in nodes}
    col = {node: z3.Int(f"c_{node}") for node in nodes}
    time = {node: z3.Int(f"t_{node}") for node in nodes}
    for node in nodes:
        solver.add(row[node] >= 0, row[node] < 4, col[node] >= 0, col[node] < 4)
    # A common time shift and torus translation preserve phases, delays and links.
    if nodes:
        first = nodes[0]
        solver.add(row[first] == 0, col[first] == 0, time[first] == 0)
    phase = {node: time[node] % ii for node in nodes}
    solver.add(z3.Distinct(*[ii * (4 * row[node] + col[node]) + phase[node] for node in nodes])
               if len(nodes) > 1 else z3.BoolVal(True))
    for source, destination, distance in edges:
        delay = time[destination] + distance * ii - time[source]
        same_row = row[source] == row[destination]
        same_col = col[source] == col[destination]
        vertical = (row[destination] - row[source]) % 4
        horizontal = (col[destination] - col[source]) % 4
        solver.add(delay >= 1, delay <= ii)
        same_pe = z3.And(same_row, same_col)
        solver.add(z3.Or(
            same_pe,
            z3.And(same_row, z3.Or(horizontal == 1, horizontal == 3)),
            z3.And(same_col, z3.Or(vertical == 1, vertical == 3)),
        ))
        for other in nodes:
            if other in (source, destination):
                continue
            for step in range(1, ii):
                solver.add(z3.Implies(
                    z3.And(z3.Not(same_pe), delay > step),
                    z3.Or(row[other] != row[source], col[other] != col[source],
                          phase[other] != (time[source] + step) % ii),
                ))
    if capture is not None:
        with capture.open("x") as output:
            output.write(solver.to_smt2())

    start = monotonic()
    verdict = solver.check()
    elapsed = monotonic() - start
    result = {"status": str(verdict), "solve_s": elapsed, "assertions": len(solver.assertions()),
              "solver": z3.get_version_string(), "ii": ii, "timeout_ms": timeout_ms}
    if verdict == z3.sat:
        model = solver.model()
        mapping = {
            node: (4 * model.eval(row[node]).as_long() + model.eval(col[node]).as_long(),
                   model.eval(time[node]).as_long()) for node in nodes
        }
        links = {
            4 * i + j: {4 * ((i + dx) % 4) + (j + dy) % 4 for dx, dy in (
                (0, 1), (0, -1), (1, 0), (-1, 0),
            )}
            for i in range(4) for j in range(4)
        }
        if not validate_mapping(nodes, edges, links, ii, mapping)[0]:
            raise AssertionError("SMT model fails absolute-time oracle")
        result["mapping"] = mapping
    elif verdict == z3.unknown:
        result["reason"] = solver.reason_unknown()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("graph")
    parser.add_argument("ii", type=int)
    parser.add_argument("--timeout-ms", type=int, default=60_000)
    parser.add_argument("--smt2", type=Path)
    args = parser.parse_args()
    nodes, edges = {name: (nodes, edges) for name, nodes, edges in official_graphs(args.original)}[args.graph]
    result = solve(nodes, edges, args.ii, args.timeout_ms, capture=args.smt2)
    print(json.dumps({"graph": args.graph, **result}))


if __name__ == "__main__":
    main()

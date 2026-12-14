"""Fixed-II A0 local diagnostic with an identical offset domain across C3 encoders."""
import argparse
import json
from pathlib import Path
import resource
from time import perf_counter

from pysat.solvers import Solver

from b05_pilot import official_graphs
from d12_support import encode_c3_relation
from src.cgra_fixed_ii_verified import decode_mapping
from src.cgra_verified import build_L, encode_C1, encode_C2, encode_C3
from src.fixed_ii_reference import validate_mapping
from src.minimum_ii_domain import offset_time_domains


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("graph", choices=("bit-count1", "reverse-bits1", "gsm1"))
    parser.add_argument("variant", choices=("v1", "support", "forbidden"))
    args = parser.parse_args()
    graphs = {name: (nodes, edges) for name, nodes, edges in official_graphs(args.original)}
    nodes, edges = graphs[args.graph]
    ii = {"gsm1": 3}.get(args.graph, 3)
    links = {
        row * 4 + col: {4 * ((row + dx) % 4) + (col + dy) % 4 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))}
        for row in range(4) for col in range(4)
    }
    domains, horizon = offset_time_domains(nodes, edges, ii)
    info = {}
    for node in nodes:
        lo, hi = domains[node]
        for pe in links:
            for time in range(lo, hi):
                info[len(info) + 1] = (node, pe, (time - horizon) % ii, (horizon - 1 - time) // ii)
    placements = build_L(info, nodes)
    c1, next_var = encode_C1(placements, len(info) + 1)
    c2 = encode_C2(placements, info, ii, nodes)
    start = perf_counter()
    if args.variant == "v1":
        c3, last = encode_C3(placements, info, edges, links, ii, next_var)
    else:
        c3, last = encode_c3_relation(placements, info, edges, links, ii, next_var, mode=args.variant)
    built = perf_counter()
    literals = sum(map(len, c3))
    with Solver(name="g3", bootstrap_with=c1 + c2 + c3) as solver:
        loaded = perf_counter()
        sat = solver.solve()
        done = perf_counter()
        mapping = decode_mapping(solver.get_model(), info, ii, horizon) if sat else None
    valid = validate_mapping(nodes, edges, links, ii, mapping)[0] if sat else None
    if sat and not valid:
        raise AssertionError("invalid decoded witness")
    print(json.dumps(dict(graph=args.graph, variant=args.variant, ii=ii, horizon=horizon,
                          primary=len(info), c3_aux=last-next_var, c3_clauses=len(c3),
                          c3_literals=literals, c3_build_s=built-start, load_and_count_s=loaded-built,
                          solve_s=done-loaded, sat=sat, witness_valid=valid, witness=mapping,
                          peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)))


if __name__ == "__main__":
    main()

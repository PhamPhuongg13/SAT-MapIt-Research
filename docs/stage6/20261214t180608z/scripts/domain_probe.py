"""Instrument the unchanged V1 fixed-II entry point for a local diagnostic."""
import argparse
import json
import resource
import sys
from pathlib import Path
from time import perf_counter

import src.cgra_min_ii_verified as mapper
from b05_pilot import official_graphs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("graph", choices=("bit-count1", "reverse-bits1"))
    parser.add_argument("mode", choices=("v1", "offset", "legacy"))
    args = parser.parse_args()
    graph = {name: (nodes, edges) for name, nodes, edges in official_graphs(args.original)}
    nodes, edges = graph[args.graph]
    ii = 3
    connections = {
        4 * row + col: {
            4 * ((row + dr) % 4) + (col + dc) % 4
            for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1))
        }
        for row in range(4) for col in range(4)
    }
    threshold = mapper.LEGACY_DOMAIN_PLACEMENTS
    approx = mapper.sufficient_horizon(nodes, edges, ii) * len(nodes) * len(connections)
    if args.mode == "legacy" and approx > threshold:
        parser.error("forced legacy exceeds the diagnostic envelope")
    mapper.LEGACY_DOMAIN_PLACEMENTS = {"v1": threshold, "offset": -1, "legacy": sys.maxsize}[args.mode]
    stats = {"case": args.graph, "variant": args.mode, "legacy_candidate_count": approx}
    original_search = mapper._search_mappings

    def search(result, problem, *parameters):
        stats.update(
            branch="legacy" if approx <= mapper.LEGACY_DOMAIN_PLACEMENTS else "offset",
            build_wall_s=perf_counter() - started,
            horizon=problem["horizon"],
            clauses=len(problem["clauses"]),
            primary_variables=len(problem["var_info"]),
            peak_rss_bytes_at_build=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        )
        return original_search(result, problem, *parameters)

    mapper._search_mappings = search
    started = perf_counter()
    result = mapper.solve_fixed_ii_with_ra(nodes, edges, connections, ii, 4, ra_timeout_seconds=2)
    stats.update({key: result[key] for key in (
        "II", "status", "failure_reason", "mapping", "mappings_tested",
        "total_time_seconds", "sat_time_seconds", "ra_time_seconds",
    )})
    stats["peak_rss_bytes"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    print(json.dumps(stats, ensure_ascii=False))


if __name__ == "__main__":
    main()

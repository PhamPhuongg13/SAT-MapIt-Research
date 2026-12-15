"""Check feasible A0/A1 witnesses without invoking the algorithm being measured."""

import argparse
from itertools import combinations
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stage6_inputs import add_input_arguments, load_problem
from strict_ra_validator import validate_abstract_placement


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def int_keys(record):
    require(isinstance(record, dict), "expected a JSON object")
    cast = {int(key): value for key, value in record.items()}
    require(len(cast) == len(record) and all(str(key) in record for key in cast), "noncanonical integer keys")
    return cast


def check_allocation(problem, witness, placements, ii, register_count):
    require(witness.get("register_count") == register_count, "register count mismatch")
    horizon = witness.get("horizon")
    require(type(horizon) is int and horizon > 0, "missing positive horizon")
    expected_folded = {node: [pe, (time - horizon) % ii, (horizon - 1 - time) // ii]
                       for node, (pe, time) in placements.items()}
    require(all(time < horizon for _, time in placements.values()) and
            int_keys(witness["folded_mapping"]) == expected_folded, "folded witness differs from absolute placement")
    assignment = witness["allocation"]
    require(assignment.get("model") == "M_abstract" and assignment.get("status") == "PROVEN_FEASIBLE" and
            assignment.get("proven_feasible") is True, "allocator certificate metadata mismatch")

    occupied = {(pe, time % ii) for pe, time in placements.values()}
    lifetime_end = {}
    ir_edges = set()
    for u, v, d in problem.edges:
        pe_u, time_u = placements[u]
        pe_v, time_v = placements[v]
        end = time_v + ii * d
        if pe_u == pe_v and any((pe_u, t % ii) in occupied for t in range(time_u + 1, end)):
            ir_edges.add((u, v, d))
            lifetime_end[u] = max(lifetime_end.get(u, end), end)

    live_slots = {}
    expected_ranges = {}
    for producer, end in lifetime_end.items():
        pe, start = placements[producer]
        live_slots.setdefault(pe, {})[producer] = {t % ii for t in range(start, end)}
        phase = expected_folded[producer][1]
        expected_ranges.setdefault(pe, {})[producer] = [phase, phase + end - start]
    colors = {pe: int_keys(values) for pe, values in int_keys(assignment["allocation"]).items()}
    require(set(colors) == set(live_slots), "assigned PE set differs from required live ranges")
    observed_graphs = {pe: int_keys(graph) for pe, graph in int_keys(assignment["graphs"]).items()}
    expected_graphs = {}
    for pe, ranges in live_slots.items():
        require(set(colors[pe]) == set(ranges), "missing or spurious producer allocation")
        for reg in colors[pe].values():
            require(type(reg) is int and 0 <= reg < register_count, "register index outside physical abstract budget")
        graph = {producer: [] for producer in ranges}
        for u, v in combinations(ranges, 2):
            if ranges[u] & ranges[v]:
                require(colors[pe][u] != colors[pe][v], "overlapping lifetime uses the same register")
                graph[u].append(v)
                graph[v].append(u)
        expected_graphs[pe] = {producer: sorted(conflicts) for producer, conflicts in graph.items()}
    require(observed_graphs == expected_graphs and
            {pe: int_keys(ranges) for pe, ranges in int_keys(assignment["live_ranges"]).items()} == expected_ranges,
            "allocator lifetime or interference evidence disagrees with independent calculation")
    expected_out = {node: colors.get(pe, {}).get(node, -1) for node, (pe, _) in placements.items()}
    require(int_keys(assignment["outregs"]) == expected_out, "allocator outregs disagree with concrete coloring")

    expected = {}
    for u, v, d in problem.edges:
        pe, _ = placements[u]
        if (u, v, d) in ir_edges:
            expected[u, v, d] = {"type": "IR", "pe": pe, "register": colors[pe][u]}
        else:
            expected[u, v, d] = {"type": "OR", "pe": pe}
    observed = {}
    for record in assignment["assignments"]:
        edge = tuple(record["edge"])
        require(all(type(value) is int for value in edge) and edge not in observed,
                "duplicate or malformed channel assignment")
        observed[edge] = {key: value for key, value in record.items() if key != "edge"}
    require(observed == expected, "edge-channel assignment differs from allocation")
    return {"checked_ir_producers": len(lifetime_end), "checked_edge_channels": len(expected)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    add_input_arguments(parser)
    parser.add_argument("--witness", type=Path, required=True)
    args = parser.parse_args()
    problem = load_problem(args)
    from strict_ra_validator import validate_abstract_placement

    witness = json.loads(args.witness.read_text())
    ii, mapping = validate_abstract_placement(problem, witness, max_ii=args.max_ii)
    if args.model == "a1":
        evidence = check_allocation(problem, witness, mapping, ii, args.registers)
        result = {"status": "VALID_M_ABSTRACT_RA_WITNESS", "ii": ii, **evidence}
    else:
        result = {"status": "VALID_PRE_RA_WITNESS", "ii": ii}
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()

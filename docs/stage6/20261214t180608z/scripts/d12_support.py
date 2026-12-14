"""Experimental Stage 6 C3 alternatives over V1 placement metadata."""

from src.cgra_verified import folded_dependency_delay, neighborhood_function, protected_literals


def encode_c3_relation(placements, var_info, edges, connections, ii, next_var, *, mode="support"):
    """Replace only C3; retain V1 C1 exactly-one and C2 occupancy clauses.

    Modes are one-way support (D12), bidirectional support (D12), and pairwise
    incompatibility (D11 control). All use identical conditional preservation.
    """
    if mode not in ("support", "bidirectional", "forbidden"):
        raise ValueError("unknown C3 relation mode")
    clauses = []
    for source_node, dest_node, distance in edges:
        dest_literals = placements[dest_node]
        reverse = {literal: [] for literal in dest_literals} if mode == "bidirectional" else None
        for source in placements[source_node]:
            supports = []
            for dest in dest_literals:
                delay = folded_dependency_delay(source, dest, var_info, distance, ii)
                link_type = neighborhood_function(source, dest, var_info, connections)
                if not (1 <= delay <= ii and link_type):
                    if mode == "forbidden":
                        clauses.append([-source, -dest])
                    continue
                supports.append(dest)
                if reverse is not None:
                    reverse[dest].append(source)
                if link_type == 2 and delay > 1:
                    for writer in protected_literals(source, var_info, ii, delay):
                        clauses.append([-source, -dest, -writer])
            if mode != "forbidden":
                clauses.append([-source, *supports])
        if reverse is not None:
            clauses.extend([-dest, *supports] for dest, supports in reverse.items())
    return clauses, next_var

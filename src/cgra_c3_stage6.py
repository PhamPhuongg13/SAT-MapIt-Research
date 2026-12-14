"""Opt-in Stage 6 dependency encoders on the verified placement domain."""

from src.cgra_verified import (
    encode_C3,
    folded_dependency_delay,
    neighborhood_function,
    protected_literals,
)

C3_ENCODINGS = ("v1", "forbidden", "support", "bidirectional", "adaptive")


def encode_c3_relation(placements, var_info, edges, connections, II, next_var, *, mode):
    """Encode the same C3 projection under C1 exactly-one for both nodes.

    The adaptive mode chooses the smaller edge formula by clause count,
    breaking ties by literal count and then preferring forbidden pairs.
    Shared preservation clauses do not affect the comparison.
    """
    if mode == "v1":
        return encode_C3(placements, var_info, edges, connections, II, next_var)
    if mode not in C3_ENCODINGS:
        raise ValueError("unknown c3_encoding")

    clauses = []
    for source_node, destination_node, distance in edges:
        sources = placements[source_node]
        destinations = placements[destination_node]
        supports = {}
        reverse = {destination: [] for destination in destinations} if mode == "bidirectional" else None
        forbidden_count = 0
        for source in sources:
            allowed = []
            for destination in destinations:
                delay = folded_dependency_delay(source, destination, var_info, distance, II)
                link = neighborhood_function(source, destination, var_info, connections)
                if not (1 <= delay <= II and link):
                    if mode == "forbidden":
                        clauses.append([-source, -destination])
                    forbidden_count += 1
                    continue
                allowed.append(destination)
                if reverse is not None:
                    reverse[destination].append(source)
                if link == 2 and delay > 1:
                    clauses.extend(
                        [-source, -destination, -writer]
                        for writer in protected_literals(source, var_info, II, delay)
                    )
            if mode != "forbidden":
                supports[source] = allowed

        support_count = len(supports)
        if mode == "adaptive":
            support_size = (support_count, support_count + sum(map(len, supports.values())))
            forbidden_size = (forbidden_count, 2 * forbidden_count)
            edge_mode = "support" if support_size < forbidden_size else "forbidden"
        else:
            edge_mode = mode

        if mode == "forbidden":
            continue
        if edge_mode == "forbidden":
            for source, allowed in supports.items():
                allowed_set = set(allowed)
                clauses.extend([-source, -destination] for destination in destinations
                               if destination not in allowed_set)
        else:
            clauses.extend([-source, *allowed] for source, allowed in supports.items())
        if reverse is not None:
            clauses.extend([-destination, *allowed] for destination, allowed in reverse.items())
    return clauses, next_var

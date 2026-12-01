"""Verified corrections for the SAT-MapIt reproduction.

The preserved ``cgra_original`` and ``cgra_corrected`` modules remain unchanged.
This module reuses their encoders and overrides only formulas established by the
audit. It is still a unit-latency, register-oblivious formulation.
"""

from math import ceil

from src.cgra_corrected import *  # noqa: F403


def inverse_fold(cycle, iteration, II, H):
    """Return the absolute MS time represented by the reproduction convention."""
    if II <= 0:
        raise ValueError("II must be positive")
    return H - (iteration + 1) * II + cycle


def dependency_delay(source, destination, var_info, distance, II, H):
    """Real-time delay from a source firing to its distance-shifted consumer."""
    if distance < 0:
        raise ValueError("dependency distance must be non-negative")
    _, _, cs, its = var_info[source]
    _, _, cd, itd = var_info[destination]
    ts = inverse_fold(cs, its, II, H)
    td = inverse_fold(cd, itd, II, H)
    return td + distance * II - ts


def folded_dependency_delay(source, destination, var_info, distance, II):
    """Compute true delay directly from folded coordinates; H cancels out."""
    if II <= 0 or distance < 0:
        raise ValueError("II must be positive and distance non-negative")
    _, _, cs, its = var_info[source]
    _, _, cd, itd = var_info[destination]
    return (its - itd + distance) * II + cd - cs


def is_timing_valid(var1, var2, var_info, distance):
    """Encode 1 <= dependency delay <= II without needing II explicitly."""
    if distance < 0:
        raise ValueError("dependency distance must be non-negative")
    _, _, cs, its = var_info[var1]
    _, _, cd, itd = var_info[var2]
    if cd > cs:
        return its == itd - distance
    return its == itd + 1 - distance


def build_candidate_pairs(edge, L, var_info):
    source, destination, distance = edge
    return [
        (x, y)
        for x in L[source]
        for y in L[destination]
        if is_timing_valid(x, y, var_info, distance)
    ]


def build_KMS(MS, II, H):
    """Fold MS, extending its deadline slack when II exceeds H.

    For II > H, shifting every original mobility point by 0..II-H yields
    exactly the mobility intervals obtained by extending the common deadline
    from H to II. This corrects the missing-phase case without claiming that
    the resulting scheduling domain is globally complete.
    """
    if II <= 0 or H < 0:
        raise ValueError("II must be positive and H non-negative")
    slack = max(0, II - H)
    KMS = {}
    for node, times in MS.items():
        expanded_times = sorted({t + shift for t in times for shift in range(slack + 1)})
        KMS[node] = [
            ((t - H) % II, (H - 1 - t) // II)
            for t in expanded_times
        ]
    return KMS


def build_var_info(nodes, edges, latency, connections, II, T):
    """Build literals with the verified KMS construction."""
    ASAP, ALAP = build_ASAP_ALAP(nodes, edges, latency, T)  # noqa: F405
    MS, H = build_MS(nodes, ASAP, ALAP)  # noqa: F405
    KMS = build_KMS(MS, II, H)
    var_info = {}
    next_var = 1
    for node in nodes:
        for pe in connections:
            for cycle, iteration in KMS[node]:
                var_info[next_var] = (node, pe, cycle, iteration)
                next_var += 1
    return var_info


def neighborhood_function(var1, var2, var_info, connections):
    """Classify same-PE independently of topology self-loop representation."""
    _, source_pe, _, _ = var_info[var1]
    _, destination_pe, _, _ = var_info[var2]
    if source_pe == destination_pe:
        return 1
    if destination_pe in connections.get(source_pe, set()):
        return 2
    return 0


def build_A(candidate_pairs, var_info, connections):
    return [
        pair
        for pair in candidate_pairs
        if neighborhood_function(*pair, var_info, connections) > 0
    ]


def build_B(candidate_pairs, var_info, connections):
    return [
        pair
        for pair in candidate_pairs
        if neighborhood_function(*pair, var_info, connections) == 1
    ]


def dependency_class(true_delay):
    """Eq. (9) correction: classify by true delay, not modulo residue."""
    if true_delay <= 0:
        raise ValueError("true dependency delay must be positive")
    return "gamma" if true_delay == 1 else "zeta"


def protected_literals(source, var_info, II, true_delay):
    """Return source-PE literals at real-time steps strictly between endpoints."""
    if not 1 <= true_delay <= II:
        raise ValueError("true delay must be in the verified interval [1, II]")
    _, source_pe, source_cycle, _ = var_info[source]
    protected_cycles = {
        (source_cycle + step) % II for step in range(1, true_delay)
    }
    return [
        variable
        for variable, (_, pe, cycle, _) in var_info.items()
        if pe == source_pe and cycle in protected_cycles
    ]


def build_V(var1, var2, var_info, II):
    """Compatibility wrapper for Eq. (17) under the one-period time window."""
    _, _, cs, _ = var_info[var1]
    _, _, cd, _ = var_info[var2]
    delay = (cd - cs) % II or II
    return protected_literals(var1, var_info, II, delay)


def encode_edge_dependency(edge, L, var_info, connections, II, next_var):
    """Compose one edge using true delay, directed connectivity and preservation."""
    candidate_pairs = build_candidate_pairs(edge, L, var_info)
    A = build_A(candidate_pairs, var_info, connections)
    B = set(build_B(candidate_pairs, var_info, connections))
    clauses = []
    terms = []
    for source, destination in A:
        delay = folded_dependency_delay(
            source, destination, var_info, edge[2], II
        )
        if dependency_class(delay) == "gamma":
            aux, new_clauses, next_var = encode_conjunction(  # noqa: F405
                [source, destination], next_var
            )
            terms.append(aux)
            clauses += new_clauses
            continue

        if (source, destination) in B:
            aux, new_clauses, next_var = encode_conjunction(  # noqa: F405
                [source, destination], next_var
            )
            terms.append(aux)
            clauses += new_clauses

        literals = [source, destination]
        literals += [
            -variable
            for variable in protected_literals(source, var_info, II, delay)
        ]
        aux, new_clauses, next_var = encode_conjunction(  # noqa: F405
            literals, next_var
        )
        terms.append(aux)
        clauses += new_clauses

    clauses.append(terms)
    return clauses, next_var


def encode_C3(L, var_info, edges, connections, II, next_var):
    """Conjoin verified dependency encodings for every DFG edge."""
    clauses = []
    for edge in edges:
        edge_clauses, next_var = encode_edge_dependency(
            edge, L, var_info, connections, II, next_var
        )
        clauses += edge_clauses
    return clauses, next_var


def recurrence_lower_bound(cycles):
    """Eq. (2) recurrence bound for (total_latency, total_distance) cycles."""
    bounds = []
    for latency, distance in cycles:
        if latency < 0 or distance <= 0:
            raise ValueError("cycle latency must be non-negative and distance positive")
        bounds.append(ceil(latency / distance))
    return max(bounds, default=0)


def recurrence_cycles(nodes, edges, latency):
    """Enumerate simple directed recurrence cycles as (latency, distance)."""
    index = {node: position for position, node in enumerate(nodes)}
    adjacency = {node: [] for node in nodes}
    for source, destination, distance in edges:
        adjacency[source].append((destination, distance))

    cycles = []
    for start in nodes:
        start_index = index[start]

        def visit(current, path, distances):
            for destination, distance in adjacency[current]:
                if destination == start:
                    total_distance = sum(distances) + distance
                    total_latency = sum(latency[node] for node in path)
                    if total_distance <= 0:
                        raise ValueError("zero-distance recurrence has no finite II")
                    cycles.append((total_latency, total_distance))
                elif (
                    destination not in path
                    and index[destination] >= start_index
                ):
                    visit(destination, path + [destination], distances + [distance])

        visit(start, [start], [])
    return cycles


def recurrence_lower_bound_from_graph(nodes, edges, latency):
    """Compute RecII over whole recurrence cycles, including self-loops."""
    return recurrence_lower_bound(recurrence_cycles(nodes, edges, latency))


def minimum_II_lower_bound(node_count, pe_count, recurrence_cycles=()):
    """Eq. (2) under homogeneous unit-capacity PE assumptions."""
    if node_count < 0 or pe_count <= 0:
        raise ValueError("node_count must be non-negative and pe_count positive")
    resource = ceil(node_count / pe_count)
    return max(resource, recurrence_lower_bound(recurrence_cycles))

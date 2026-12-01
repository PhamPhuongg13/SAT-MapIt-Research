"""Independent finite-domain semantics used by the audit tests."""

from itertools import combinations


def inverse_time(cycle, iteration, II, H):
    return H - (iteration + 1) * II + cycle


def dependency_delay(source, destination, distance, II, H):
    ts = inverse_time(source[1], source[2], II, H)
    td = inverse_time(destination[1], destination[2], II, H)
    return td + distance * II - ts


def temporal_valid(source, destination, distance, II, H, latency=1):
    delay = dependency_delay(source, destination, distance, II, H)
    return latency <= delay <= II


def connection_kind(source_pe, destination_pe, connections):
    """Independent 0/1/2 classification; same PE is topology-independent."""
    if source_pe == destination_pe:
        return 1
    if destination_pe in connections.get(source_pe, set()):
        return 2
    return 0


def temporal_candidate_pairs(edge, L, var_info, II, H):
    source, destination, distance = edge
    pairs = []
    for x in L[source]:
        for y in L[destination]:
            sx, sy = var_info[x], var_info[y]
            if temporal_valid(
                (sx[1], sx[2], sx[3]),
                (sy[1], sy[2], sy[3]),
                distance,
                II,
                H,
            ):
                pairs.append((x, y))
    return pairs


def connectivity_sets(edge, L, var_info, connections, II, H):
    candidates = temporal_candidate_pairs(edge, L, var_info, II, H)
    A = [
        pair
        for pair in candidates
        if connection_kind(var_info[pair[0]][1], var_info[pair[1]][1], connections) > 0
    ]
    B = [
        pair
        for pair in candidates
        if connection_kind(var_info[pair[0]][1], var_info[pair[1]][1], connections) == 1
    ]
    return candidates, A, B


def exactly_one(selected, domain):
    return sum(variable in selected for variable in domain) == 1


def resources_valid(selected, var_info):
    slots = []
    for variable in selected:
        _, pe, cycle, _ = var_info[variable]
        slots.append((pe, cycle))
    return len(slots) == len(set(slots))


def intermediate_cycles_by_simulation(source_cycle, delay, II):
    return [(source_cycle + step) % II for step in range(1, delay)]


def output_preserved(source_pe, source_cycle, delay, II, selected, var_info):
    protected = set(intermediate_cycles_by_simulation(source_cycle, delay, II))
    return not any(
        var_info[v][1] == source_pe and var_info[v][2] in protected
        for v in selected
    )


def mapping_semantics(selected, L, var_info, edges, connections, II, H):
    if not all(exactly_one(selected, domain) for domain in L.values()):
        return False
    if not resources_valid(selected, var_info):
        return False
    chosen = {var_info[v][0]: v for v in selected}
    for source, destination, distance in edges:
        x, y = chosen[source], chosen[destination]
        sx, sy = var_info[x], var_info[y]
        if not temporal_valid((sx[1], sx[2], sx[3]), (sy[1], sy[2], sy[3]), distance, II, H):
            return False
        if connection_kind(sx[1], sy[1], connections) == 0:
            return False
        delay = dependency_delay(
            (sx[1], sx[2], sx[3]), (sy[1], sy[2], sy[3]), distance, II, H
        )
        if sx[1] != sy[1] and not output_preserved(
            sx[1], sx[2], delay, II, selected - {x, y}, var_info
        ):
            return False
    return True


def all_pairs_at_most_one(variables):
    return list(combinations(variables, 2))

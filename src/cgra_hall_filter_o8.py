"""Matching-supported placement filtering for periodic resource slots."""

from collections import defaultdict

from src.cgra_v3_research import hall_matching_resource_check, solve_v3_adaptive_min_ii


def filter_hall_placements(placements, var_info):
    """Keep original literals on supported (node, PE, cycle) edges, or return None if deficient."""
    owners = {}
    if not hall_matching_resource_check(placements, var_info, placements, matching=owners)["feasible"]:
        return None

    predecessors = defaultdict(set)
    free = set()
    slots = {}
    for node, literals in placements.items():
        slots[node] = {var_info[lit][1:3] for lit in literals}
        for slot in slots[node]:
            if slot in owners:
                predecessors[owners[slot]].add(node)
            else:
                free.add(node)

    def ancestors(seeds):
        seen = set(seeds)
        pending = list(seen)
        while pending:
            for node in predecessors[pending.pop()]:
                if node not in seen:
                    seen.add(node)
                    pending.append(node)
        return seen

    # Contract matched edges. An unmatched edge can rotate a cycle or end at a free slot.
    reaches_free = ancestors(free)
    kept = {}
    for node, literals in placements.items():
        cycle_nodes = () if node in reaches_free else ancestors((node,))
        supported = {slot for slot in slots[node]
                     if slot not in owners or owners[slot] in reaches_free
                     or owners[slot] in cycle_nodes}
        kept.update((lit, var_info[lit]) for lit in literals if var_info[lit][1:3] in supported)
    return kept


def solve_hall_min_ii(nodes, edges, connections, register_count=None, **kwargs):
    """Run V3 with O8 replacing its feasibility-only Hall check."""
    return solve_v3_adaptive_min_ii(
        nodes, edges, connections, register_count, hall_filter=filter_hall_placements, **kwargs,
    )

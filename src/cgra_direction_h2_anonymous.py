"""H2 anonymous twin-group occupancy projection.

Each structural twin group receives one Boolean per shared placement
coordinate.  The Boolean is exactly the OR of the labeled placement literals
at that coordinate.  C1/C2/C3 remain the reference encoding; this channel is
an explicit, lossless occupancy projection and keeps SAT witnesses liftable.
"""

from functools import partial

from src.cgra_compact_o456 import iter_compact_c3_clauses
from src.cgra_symmetry_breaking import detect_structural_twin_groups
from src.cgra_v3_research import solve_v3_adaptive_min_ii


def canonical_reconstruct_group(group, occupied_coordinates):
    """Lift a k-coordinate occupancy set to a canonical labeled twin mapping."""
    members = sorted(group, key=str)
    coords = sorted(set(occupied_coordinates), key=lambda c: (c[0], c[2], c[1]))
    if len(members) != len(coords):
        raise ValueError("occupancy must contain exactly one distinct coordinate per twin")
    return dict(zip(members, coords))


def iter_h2_anonymous_c3(placements, var_info, edges, connections, II,
                         start_var, *, variant="O6", mode="full",
                         stats=None, twin_groups=()):
    """Emit ordinary O6 clauses plus exact anonymous group occupancy channels."""
    local = {} if stats is None else stats
    yield from iter_compact_c3_clauses(
        placements, var_info, edges, connections, II, start_var,
        variant=variant, mode=mode, stats=local,
    )
    next_var = local["next_var"]
    c3_next = next_var
    added = 0
    applied = []
    for group in twin_groups:
        maps = []
        for node in group:
            cmap = {(var_info[lit][1], var_info[lit][2], var_info[lit][3]): lit
                    for lit in placements.get(node, ())}
            maps.append(cmap)
        if not maps or not maps[0] or any(set(m) != set(maps[0]) for m in maps[1:]):
            continue
        applied.append(list(group))
        for coord in sorted(maps[0], key=lambda c: (c[0], c[2], c[1])):
            members = [m[coord] for m in maps]
            occupied = next_var
            next_var += 1
            # occupied <-> OR(member literals); C2 makes this a 0/1 occupancy.
            for lit in members:
                yield [-lit, occupied]
                added += 1
            yield [-occupied, *members]
            added += 1
    local["next_var"] = next_var
    local["h2_occupancy_groups"] = applied
    local["h2_occupancy_clauses"] = added
    local["h2_occupancy_aux_vars"] = next_var - c3_next


def solve_h2_anonymous_min_ii(nodes, edges, connections, register_count=None, *,
                              min_ii=1, max_ii=12, ra_timeout_seconds=25.0,
                              **kwargs):
    """Solve O6 with the exact anonymous occupancy projection enabled."""
    groups = detect_structural_twin_groups(nodes, edges)
    return solve_v3_adaptive_min_ii(
        nodes, edges, connections, register_count,
        min_ii=min_ii, max_ii=max_ii, ra_timeout_seconds=ra_timeout_seconds,
        policy_override="always_eager",
        eager_c3_generator=partial(iter_h2_anonymous_c3, twin_groups=groups),
        **kwargs,
    )

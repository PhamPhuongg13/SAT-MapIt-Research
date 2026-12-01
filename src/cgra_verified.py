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


def encode_edge_dependency(edge, L, var_info, connections, II, next_var):
    """Compose one edge using the verified temporal candidate relation."""
    candidate_pairs = build_candidate_pairs(edge, L, var_info)
    A = build_A(candidate_pairs, var_info, connections)  # noqa: F405
    B = build_B(candidate_pairs, var_info, connections)  # noqa: F405
    gamma, clauses, next_var = encode_gamma(A, var_info, II, next_var)  # noqa: F405
    zeta1, new_clauses, next_var = encode_zeta1(B, var_info, II, next_var)  # noqa: F405
    clauses += new_clauses
    zeta2, new_clauses, next_var = encode_zeta2(A, var_info, II, next_var)  # noqa: F405
    clauses += new_clauses
    clauses.append(gamma + zeta1 + zeta2)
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


def minimum_II_lower_bound(node_count, pe_count, recurrence_cycles=()):
    """Eq. (2) under homogeneous unit-capacity PE assumptions."""
    if node_count < 0 or pe_count <= 0:
        raise ValueError("node_count must be non-negative and pe_count positive")
    resource = ceil(node_count / pe_count)
    return max(resource, recurrence_lower_bound(recurrence_cycles))

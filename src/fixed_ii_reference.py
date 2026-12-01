"""Independent absolute-time reference semantics for fixed-II mapping.

This module deliberately does not import the KMS or SAT encoders.  It is a
small executable specification for the unit-latency, direct-connectivity,
register-oblivious model audited in this repository.
"""

from itertools import product


def validate_mapping(nodes, edges, connections, II, mapping):
    """Validate ``node -> (PE, absolute_time)`` and return (ok, reasons)."""
    if II <= 0:
        raise ValueError("II must be positive")

    expected = set(nodes)
    actual = set(mapping)
    reasons = []
    if actual != expected:
        missing = sorted(expected - actual, key=str)
        extra = sorted(actual - expected, key=str)
        reasons.append({"kind": "placement", "missing": missing, "extra": extra})
        return False, reasons

    occupied = {}
    for node in nodes:
        pe, time = mapping[node]
        if pe not in connections:
            reasons.append({"kind": "unknown_pe", "node": node, "pe": pe})
            continue
        if not isinstance(time, int):
            reasons.append({"kind": "non_integer_time", "node": node, "time": time})
            continue
        slot = (pe, time % II)
        if slot in occupied:
            reasons.append(
                {"kind": "resource", "slot": slot, "nodes": [occupied[slot], node]}
            )
        else:
            occupied[slot] = node

    for source, destination, distance in edges:
        if source not in mapping or destination not in mapping:
            reasons.append(
                {"kind": "edge_endpoint", "edge": [source, destination, distance]}
            )
            continue
        if distance < 0:
            raise ValueError("dependency distance must be non-negative")
        source_pe, source_time = mapping[source]
        destination_pe, destination_time = mapping[destination]
        delay = destination_time + distance * II - source_time
        if not 1 <= delay <= II:
            reasons.append(
                {
                    "kind": "timing",
                    "edge": [source, destination, distance],
                    "delay": delay,
                }
            )
            continue
        if source_pe != destination_pe and destination_pe not in connections.get(source_pe, set()):
            reasons.append(
                {
                    "kind": "connectivity",
                    "edge": [source, destination, distance],
                    "pes": [source_pe, destination_pe],
                }
            )
            continue

        # Same-PE delivery uses an abstract internal register.  For cross-PE
        # delivery the source output must survive every strict intermediate
        # periodic step.
        if source_pe != destination_pe:
            protected = {(source_time + step) % II for step in range(1, delay)}
            for node, (pe, time) in mapping.items():
                if node in (source, destination):
                    continue
                if pe == source_pe and time % II in protected:
                    reasons.append(
                        {
                            "kind": "preservation",
                            "edge": [source, destination, distance],
                            "overwriter": node,
                            "slot": [pe, time % II],
                        }
                    )

    return not reasons, reasons


def exhaustive_witness(nodes, edges, connections, II, horizon):
    """Return a valid bounded witness, or ``None`` after exhaustive search."""
    if horizon < 0:
        raise ValueError("horizon must be non-negative")
    nodes = list(nodes)
    if not nodes:
        return {}
    placements = [(pe, time) for pe in connections for time in range(horizon)]
    for choices in product(placements, repeat=len(nodes)):
        mapping = dict(zip(nodes, choices))
        valid, _ = validate_mapping(nodes, edges, connections, II, mapping)
        if valid:
            return mapping
    return None

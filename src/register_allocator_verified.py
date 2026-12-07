"""Verified Register Allocator for SAT-MapIt (Stage 3).

Implements exact steady-state register allocation under explicit hardware
semantics and input preconditions.  Does not mutate caller inputs, holds no
hidden global/class state, validates every input contract and output witness,
and distinguishes timeout/unsupported cases from infeasibility.
"""

from dataclasses import dataclass
import time


@dataclass(frozen=True)
class HardwareSpec:
    """Explicit hardware semantics contract for register allocation."""

    rw_order: str = "read_before_write"  # "read_before_write" | "write_before_read"
    output_write_mode: str = "always_write_or"  # "always_write_or" | "single_destination"
    nop_preserves_or: bool = True

    def __post_init__(self):
        if self.rw_order not in ("read_before_write", "write_before_read"):
            raise ValueError(f"Unsupported rw_order: {self.rw_order}")
        if self.output_write_mode not in ("always_write_or", "single_destination"):
            raise ValueError(f"Unsupported output_write_mode: {self.output_write_mode}")


def _is_strict_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def compute_dependency_delay(source_loc, dest_loc, distance, II, convention="reverse"):
    """Compute true real-time dependency delay Delta = t_d + distance * II - t_s."""
    if not _is_strict_int(II) or II <= 0:
        raise ValueError("II must be a positive integer")
    if not _is_strict_int(distance) or distance < 0:
        raise ValueError("distance must be a non-negative integer")

    if convention == "absolute":
        _, t_s = source_loc[0], source_loc[1]
        _, t_d = dest_loc[0], dest_loc[1]
        return t_d + distance * II - t_s

    _, cs, its = source_loc
    _, cd, itd = dest_loc
    if convention == "reverse":
        return (its - itd + distance) * II + cd - cs
    if convention == "forward":
        return (itd - its + distance) * II + cd - cs
    raise ValueError(f"Unsupported iteration_convention: {convention}")


def normalize_mapping(mapping, II, convention="reverse", nodes=None, connections=None):
    """Validate mapping and return normalized ``node -> (pe, cycle, abs_rel)``."""
    if not _is_strict_int(II) or II <= 0:
        raise ValueError("II must be a positive integer")
    if convention not in ("reverse", "forward", "absolute"):
        raise ValueError(f"Unsupported iteration_convention: {convention}")

    if nodes is not None:
        expected = set(nodes)
        actual = set(mapping)
        if actual != expected:
            raise ValueError(
                f"Mapping nodes mismatch: missing={sorted(expected - actual, key=str)}, "
                f"extra={sorted(actual - expected, key=str)}"
            )

    normalized = {}
    occupied = {}
    for node, loc in mapping.items():
        if convention == "absolute":
            if not isinstance(loc, tuple) or len(loc) not in (2, 3):
                raise ValueError(f"Invalid absolute mapping entry for {node}: {loc!r}")
            pe, t_abs = loc[0], loc[1]
            if not _is_strict_int(pe) or not _is_strict_int(t_abs):
                raise ValueError(f"Non-integer PE or time for {node}: {loc!r}")
            cycle = t_abs % II
            loc_tuple = (pe, t_abs)
        else:
            if not isinstance(loc, tuple) or len(loc) != 3:
                raise ValueError(f"Invalid folded mapping entry for {node}: {loc!r}")
            pe, cycle, it = loc
            if not _is_strict_int(pe) or not _is_strict_int(cycle) or not _is_strict_int(it):
                raise ValueError(f"Non-integer mapping entry for {node}: {loc!r}")
            if not (0 <= cycle < II):
                raise ValueError(f"Cycle {cycle} out of range [0, {II - 1}] for node {node}")
            loc_tuple = (pe, cycle, it)

        if connections is not None:
            if pe not in connections:
                raise ValueError(f"Unknown PE {pe} for node {node}")
        elif pe < 0:
            raise ValueError(f"Negative PE {pe} for node {node}")

        slot = (pe, cycle)
        if slot in occupied:
            raise ValueError(
                f"Resource collision at PE={pe}, cycle={cycle}: "
                f"nodes {occupied[slot]} and {node}"
            )
        occupied[slot] = node
        normalized[node] = (pe, cycle, loc_tuple)

    return normalized


def build_kernel(normalized_mapping, II):
    """Build modulo kernel table ``cycle -> {pe: node}`` from a validated mapping."""
    kernel = {c: {} for c in range(II)}
    for node, (pe, cycle, _) in normalized_mapping.items():
        kernel[cycle][pe] = node
    return kernel


def intermediate_cycles(cycle_s, delta, II):
    """Return strict intermediate modulo cycles {(cycle_s + k) % II : 1 <= k < delta}."""
    if not (1 <= delta <= II):
        raise ValueError(f"Dependency delay {delta} out of valid range [1, {II}]")
    return [(cycle_s + k) % II for k in range(1, delta)]


def need_register(kernel, pe_s, cycle_s, delta, II, hw=HardwareSpec()):
    """Determine whether a same-PE dependency of delay ``delta`` requires an IR."""
    if not _is_strict_int(II) or II <= 0:
        raise ValueError("II must be positive")
    if not (0 <= cycle_s < II):
        raise ValueError(f"cycle_s={cycle_s} out of range [0, {II - 1}]")
    if not (1 <= delta <= II):
        raise ValueError(f"delta={delta} out of range [1, {II}]")

    if hw.rw_order == "write_before_read":
        # Under write-before-read, consumer's own write on pe_s clobbers OR
        # before consumer reads it, so OR can never survive on the same PE.
        return True

    if delta == 1:
        return False

    if not hw.nop_preserves_or:
        return True

    for cyc in intermediate_cycles(cycle_s, delta, II):
        if pe_s in kernel[cyc]:
            return True
    return False


def validate_edges(normalized_mapping, edges, kernel, II, connections=None, convention="reverse", hw=HardwareSpec()):
    """Validate all DFG edges against timing, connectivity, and cross-PE preservation."""
    validated = []
    for edge in edges:
        if not isinstance(edge, tuple) or len(edge) != 3:
            raise ValueError(f"Invalid edge tuple: {edge!r}")
        u, v, distance = edge
        if u not in normalized_mapping or v not in normalized_mapping:
            raise ValueError(f"Edge references unmapped node: {edge!r}")
        pe_s, cycle_s, loc_s = normalized_mapping[u]
        pe_d, cycle_d, loc_d = normalized_mapping[v]
        delta = compute_dependency_delay(loc_s, loc_d, distance, II, convention=convention)
        if not (1 <= delta <= II):
            raise ValueError(
                f"Invalid dependency delay {delta} for edge {edge!r} with II={II}"
            )

        if connections is not None and pe_s != pe_d:
            if pe_d not in connections.get(pe_s, set()):
                raise ValueError(
                    f"Connectivity violation for edge {edge!r}: {pe_s} -> {pe_d}"
                )

        if pe_s != pe_d:
            if not hw.nop_preserves_or and delta > 1:
                raise ValueError(
                    f"Cross-PE OR preservation violated (nop_preserves_or=False) for edge {edge!r}"
                )
            for cyc in intermediate_cycles(cycle_s, delta, II):
                if pe_s in kernel[cyc]:
                    raise ValueError(
                        f"Cross-PE OR preservation violated for edge {edge!r}: "
                        f"node {kernel[cyc][pe_s]} overwrites PE {pe_s} at cycle {cyc}"
                    )
            if hw.rw_order == "write_before_read" and (pe_s in kernel[cycle_d] or not hw.nop_preserves_or):
                raise ValueError(
                    f"Cross-PE OR preservation violated under write_before_read for edge {edge!r}"
                )

        validated.append((u, v, distance, delta))
    return validated


def build_live_ranges(normalized_mapping, validated_edges, kernel, II, hw=HardwareSpec()):
    """Build merged per-(PE, producer) periodic live ranges for IR-requiring dependencies.

    Returns ``(live_ranges, ir_edges, cross_pe_or_producers)``.
    """
    live_ranges = {}
    ir_edges = set()
    cross_pe_or_producers = set()

    for u, v, distance, delta in validated_edges:
        pe_s, cycle_s, _ = normalized_mapping[u]
        pe_d, _, _ = normalized_mapping[v]

        if pe_s != pe_d:
            cross_pe_or_producers.add(u)
            continue

        if not need_register(kernel, pe_s, cycle_s, delta, II, hw=hw):
            continue

        ir_edges.add((u, v, distance))
        start = cycle_s
        end = start + delta
        pe_ranges = live_ranges.setdefault(pe_s, {})
        if u not in pe_ranges:
            pe_ranges[u] = (start, end)
        else:
            old_start, old_end = pe_ranges[u]
            pe_ranges[u] = (old_start, max(old_end, end))

    return live_ranges, ir_edges, cross_pe_or_producers


def is_overlap(a, b, II, rw_order="read_before_write"):
    """Exact periodic overlap check for intervals of length <= II (translation-invariant)."""
    if not _is_strict_int(II) or II <= 0:
        raise ValueError("II must be a positive integer")
    raw_sa, raw_ea = a
    raw_sb, raw_eb = b
    len_a = raw_ea - raw_sa
    len_b = raw_eb - raw_sb
    if len_a < 0 or len_b < 0:
        raise ValueError("Interval must have start <= end")
    if len_a == 0 or len_b == 0:
        if rw_order == "read_before_write":
            return False
    if len_a > II or len_b > II:
        # An interval spanning > II cycles covers every residue mod II.
        return True

    # Normalize starts into [0, II-1] so periodic translation by k*II is invariant,
    # guaranteeing shifts (-II, 0, II) cover all possible periodic overlaps.
    start_a = raw_sa % II
    end_a = start_a + len_a
    start_b = raw_sb % II
    end_b = start_b + len_b
    for shift in (-II, 0, II):
        shifted_start = start_b + shift
        shifted_end = end_b + shift
        if rw_order == "read_before_write":
            if start_a < shifted_end and shifted_start < end_a:
                return True
        else:
            if start_a <= shifted_end and shifted_start <= end_a:
                return True
    return False


def build_interference_graphs(live_ranges, II, hw=HardwareSpec()):
    """Build independent undirected interference graphs per PE."""
    graphs = {}
    for pe, ranges in live_ranges.items():
        graph = {node: set() for node in ranges}
        nodes = list(ranges.keys())
        for i in range(len(nodes)):
            u = nodes[i]
            if hw.rw_order == "write_before_read":
                # Under WBR, a full-period interval [s, s+II] overlaps itself at s+II.
                s_u, e_u = ranges[u]
                if e_u - s_u >= II:
                    graph[u].add(u)
            for j in range(i + 1, len(nodes)):
                v = nodes[j]
                if is_overlap(ranges[u], ranges[v], II, rw_order=hw.rw_order):
                    graph[u].add(v)
                    graph[v].add(u)
        graphs[pe] = graph
    return graphs


def verify_coloring(graph, coloring, register_count):
    """Independent postcondition check that ``coloring`` is a valid R-coloring."""
    if set(coloring) != set(graph):
        return False
    for u, reg in coloring.items():
        if not _is_strict_int(reg) or not (0 <= reg < register_count):
            return False
        for v in graph[u]:
            if u == v or coloring[v] == reg:
                return False
    return True


def color_interference_graph(graph, register_count, timeout_seconds=None):
    """Exact DSATUR + canonical-symmetry-breaking graph coloring.

    Returns ``{"status": "SAT"|"UNSAT"|"TIMEOUT", "coloring": dict|None}``.
    """
    if not _is_strict_int(register_count) or register_count < 0:
        raise ValueError("register_count must be a non-negative integer")

    if not graph:
        return {"status": "SAT", "coloring": {}}
    if register_count == 0:
        return {"status": "UNSAT", "coloring": None}

    for u, neighbors in graph.items():
        if u in neighbors:
            return {"status": "UNSAT", "coloring": None}

    nodes = sorted(graph.keys(), key=lambda n: (-len(graph[n]), str(n)))
    degree = {u: len(graph[u]) for u in nodes}
    allocation = {}
    deadline = None if timeout_seconds is None else (time.monotonic() + timeout_seconds)
    timed_out = False

    def select_next_vertex():
        best = None
        best_key = None
        for u in nodes:
            if u in allocation:
                continue
            sat = len({allocation[v] for v in graph[u] if v in allocation})
            key = (sat, degree[u])
            if best_key is None or key > best_key:
                best_key = key
                best = u
        return best

    def backtrack(max_color_used):
        nonlocal timed_out
        if deadline is not None and time.monotonic() > deadline:
            timed_out = True
            return False
        if len(allocation) == len(nodes):
            return True

        u = select_next_vertex()
        forbidden = {allocation[v] for v in graph[u] if v in allocation}
        upper = min(register_count, max_color_used + 2)
        for reg in range(upper):
            if reg in forbidden:
                continue
            allocation[u] = reg
            if backtrack(max(max_color_used, reg)):
                return True
            del allocation[u]
            if timed_out:
                return False
        return False

    if backtrack(-1):
        if not verify_coloring(graph, allocation, register_count):
            raise AssertionError("Internal error: produced invalid coloring")
        return {"status": "SAT", "coloring": dict(allocation)}

    if timed_out:
        return {"status": "TIMEOUT", "coloring": None}
    return {"status": "UNSAT", "coloring": None}


def assign_registers(normalized_mapping, validated_edges, allocation, ir_edges, hw=HardwareSpec()):
    """Build per-edge channel assignments and per-producer ``outregs``."""
    outregs = {node: -1 for node in normalized_mapping}
    for pe, pe_alloc in allocation.items():
        for node, reg in pe_alloc.items():
            outregs[node] = reg

    assignments = {}
    for u, v, distance, _ in validated_edges:
        pe_s = normalized_mapping[u][0]
        pe_d = normalized_mapping[v][0]
        key = (u, v, distance)

        if pe_s != pe_d:
            assignments[key] = {"type": "OR", "pe": pe_s}
        elif key in ir_edges:
            assignments[key] = {"type": "IR", "pe": pe_s, "register": allocation[pe_s][u]}
        elif hw.output_write_mode == "single_destination" and outregs[u] != -1:
            # Under single-destination ISA, u writes IR[outregs[u]] rather than OR;
            # redirect same-PE non-IR consumers to read u's assigned IR.
            assignments[key] = {"type": "IR", "pe": pe_s, "register": outregs[u]}
        else:
            assignments[key] = {"type": "OR", "pe": pe_s}

    return assignments, outregs


def register_allocation(
    mapping,
    edges,
    II,
    register_count,
    nodes=None,
    connections=None,
    iteration_convention="reverse",
    hardware_model=None,
    timeout_seconds=None,
):
    """Run verified steady-state register allocation.

    Returns a dictionary containing:
    - ``success``: ``True`` (feasible), ``False`` (infeasible), or ``None`` (timeout)
    - ``status``: ``"SAT"``, ``"INFEASIBLE"``, or ``"TIMEOUT"``
    - ``failure_reason``: explicit string when ``success is not True``
    - ``kernel``, ``live_ranges``, ``graphs``, ``allocation``, ``outregs``, ``assignments``
    """
    hw = HardwareSpec() if hardware_model is None else hardware_model
    if not _is_strict_int(register_count) or register_count < 0:
        raise ValueError("register_count must be a non-negative integer")

    normalized = normalize_mapping(
        mapping, II, convention=iteration_convention, nodes=nodes, connections=connections
    )
    kernel = build_kernel(normalized, II)
    validated_edges = validate_edges(
        normalized,
        edges,
        kernel,
        II,
        connections=connections,
        convention=iteration_convention,
        hw=hw,
    )
    live_ranges, ir_edges, cross_pe_or_producers = build_live_ranges(
        normalized, validated_edges, kernel, II, hw=hw
    )

    if hw.output_write_mode == "single_destination":
        ir_producers = {u for pe_ranges in live_ranges.values() for u in pe_ranges}
        conflicts = sorted(ir_producers & cross_pe_or_producers, key=str)
        if conflicts:
            return {
                "success": False,
                "status": "INFEASIBLE",
                "failure_reason": "SIMULTANEOUS_OR_IR_UNSUPPORTED_IN_SINGLE_DEST",
                "conflicting_producers": conflicts,
                "kernel": kernel,
                "live_ranges": live_ranges,
                "graphs": {},
            }

    graphs = build_interference_graphs(live_ranges, II, hw=hw)
    allocation = {}
    for pe in sorted(graphs):
        res = color_interference_graph(
            graphs[pe], register_count, timeout_seconds=timeout_seconds
        )
        if res["status"] == "TIMEOUT":
            return {
                "success": None,
                "status": "TIMEOUT",
                "failure_reason": "COLORING_TIMEOUT",
                "failed_pe": pe,
                "kernel": kernel,
                "live_ranges": live_ranges,
                "graphs": graphs,
            }
        if res["status"] == "UNSAT":
            return {
                "success": False,
                "status": "INFEASIBLE",
                "failure_reason": "INSUFFICIENT_REGISTERS",
                "failed_pe": pe,
                "kernel": kernel,
                "live_ranges": live_ranges,
                "graphs": graphs,
            }
        allocation[pe] = res["coloring"]

    assignments, outregs = assign_registers(
        normalized, validated_edges, allocation, ir_edges, hw=hw
    )

    return {
        "success": True,
        "status": "SAT",
        "failure_reason": None,
        "kernel": kernel,
        "live_ranges": live_ranges,
        "graphs": graphs,
        "allocation": allocation,
        "outregs": outregs,
        "assignments": assignments,
    }

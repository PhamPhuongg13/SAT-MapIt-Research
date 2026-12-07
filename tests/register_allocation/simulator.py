"""Independent token-provenance dynamic execution simulator for CGRA modulo schedules (RA-08).

This module deliberately contains NO interference-graph, live-range, overlap,
or graph-coloring logic.  It simulates cycle-by-cycle execution of a mapped
kernel over absolute cycles and verifies that every steady-state consumer
reads the exact `(producer_node, producer_iteration)` token required by the
DFG dependency semantics.
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class HardwareModel:
    """Explicit hardware execution and register-file semantics."""

    rw_order: str = "read_before_write"  # "read_before_write" | "write_before_read"
    output_write_mode: str = "always_write_or"  # "always_write_or" | "single_destination"
    nop_preserves_or: bool = True
    allow_cross_pe_ir: bool = False

    def __post_init__(self):
        if self.rw_order not in ("read_before_write", "write_before_read"):
            raise ValueError(f"Unsupported rw_order: {self.rw_order}")
        if self.output_write_mode not in ("always_write_or", "single_destination"):
            raise ValueError(f"Unsupported output_write_mode: {self.output_write_mode}")


@dataclass
class SimulationResult:
    valid_steady_state: bool
    errors: list[dict] = field(default_factory=list)
    prologue_events: list[dict] = field(default_factory=list)
    steady_state_checks: int = 0
    total_cycles_simulated: int = 0
    trace: list[dict] = field(default_factory=list)


def mapping_to_absolute_times(mapping, II, convention="reverse", horizon=None):
    """Convert mapping values to absolute base times ``node -> (pe, t_base)``.

    Supported conventions:
    - ``reverse``: ``mapping[n] = (pe, cycle, it)`` with ``t = H - (it + 1)*II + cycle``.
      When ``horizon`` is None, any constant horizon (e.g. ``(max_it + 1)*II``) shifts
      all times uniformly and preserves all delays and modulo slots.
    - ``forward``: ``mapping[n] = (pe, cycle, it)`` with ``t = it*II + cycle``.
    - ``absolute``: ``mapping[n] = (pe, abs_time)`` or ``(pe, abs_time, _)``.
    """
    if II <= 0:
        raise ValueError("II must be positive")
    if not mapping:
        return {}

    if convention == "absolute":
        raw = {}
        for node, val in mapping.items():
            pe = val[0]
            t = val[1]
            raw[node] = (pe, t)
    elif convention == "reverse":
        if horizon is None:
            max_it = max(val[2] for val in mapping.values())
            min_it = min(val[2] for val in mapping.values())
            span = max(0, max_it - min_it) + 1
            horizon = (max_it + 1) * II if max_it >= 0 else span * II
        raw = {
            node: (pe, horizon - (it + 1) * II + cycle)
            for node, (pe, cycle, it) in mapping.items()
        }
    elif convention == "forward":
        raw = {
            node: (pe, it * II + cycle)
            for node, (pe, cycle, it) in mapping.items()
        }
    else:
        raise ValueError(f"Unknown iteration convention: {convention}")

    # Translate all times uniformly by a multiple of II so min base time >= 0.
    min_t = min(t for _, t in raw.values())
    if min_t < 0:
        shift_periods = (-min_t + II - 1) // II
        shift = shift_periods * II
        return {node: (pe, t + shift) for node, (pe, t) in raw.items()}
    return raw


def simulate_allocation(
    nodes,
    edges,
    connections,
    II,
    register_count,
    mapping,
    assignments,
    producer_outregs=None,
    convention="reverse",
    horizon=None,
    hw=HardwareModel(),
    extra_steady_periods=4,
    record_trace=False,
):
    """Simulate dynamic execution and verify token provenance for every steady-state read.

    Parameters
    ----------
    mapping:
        ``node -> (pe, cycle, it)`` (for reverse/forward) or ``node -> (pe, t)``.
    assignments:
        ``(u, v, distance) -> {"type": "OR"|"IR", "pe": pe_s, ...}`` (and optional
        ``"register": reg_idx`` for ``"IR"``).
    producer_outregs:
        Optional ``node -> int`` (``-1`` for OR, ``0..R-1`` for IR).  Used to model
        ``single_destination`` hardware where each instruction writes only one
        destination (either OR or a single IR).  If omitted, inferred from
        ``assignments``: if any edge from ``u`` uses ``"IR"``, ``outreg`` is that
        register (error if conflicting IR registers for same ``u``).
    """
    if II <= 0 or register_count < 0:
        raise ValueError("Invalid II or register_count")

    nodes = list(nodes)
    if not nodes:
        return SimulationResult(valid_steady_state=True)

    abs_map = mapping_to_absolute_times(mapping, II, convention=convention, horizon=horizon)
    errors = []
    prologue_events = []
    trace = []

    # Validate basic structural mapping properties before simulating.
    if set(abs_map) != set(nodes):
        errors.append({"kind": "MAPPING_NODE_MISMATCH", "expected": nodes, "actual": list(abs_map)})
        return SimulationResult(valid_steady_state=False, errors=errors)

    for node, (pe, t_base) in abs_map.items():
        if pe not in connections:
            errors.append({"kind": "UNKNOWN_PE", "node": node, "pe": pe})
            return SimulationResult(valid_steady_state=False, errors=errors)

    # Infer or validate producer output destinations.
    inferred_outreg = {node: -1 for node in nodes}
    for edge in edges:
        u, v, dist = edge[0], edge[1], edge[2]
        key = (u, v, dist)
        if key not in assignments:
            errors.append({"kind": "MISSING_ASSIGNMENT", "edge": list(key)})
            return SimulationResult(valid_steady_state=False, errors=errors)
        spec = assignments[key]
        if spec["type"] == "IR":
            reg = spec.get("register")
            if reg is None or not isinstance(reg, int) or isinstance(reg, bool):
                errors.append({"kind": "INVALID_REGISTER_INDEX", "edge": list(key), "register": reg})
                return SimulationResult(valid_steady_state=False, errors=errors)
            if not (0 <= reg < register_count):
                errors.append(
                    {
                        "kind": "REGISTER_OUT_OF_RANGE",
                        "edge": list(key),
                        "register": reg,
                        "register_count": register_count,
                    }
                )
                return SimulationResult(valid_steady_state=False, errors=errors)
            if inferred_outreg[u] not in (-1, reg):
                errors.append(
                    {
                        "kind": "CONFLICTING_PRODUCER_IR",
                        "producer": u,
                        "first_reg": inferred_outreg[u],
                        "second_reg": reg,
                    }
                )
                return SimulationResult(valid_steady_state=False, errors=errors)
            inferred_outreg[u] = reg

    if producer_outregs is None:
        outreg_map = inferred_outreg
    else:
        outreg_map = {node: producer_outregs.get(node, -1) for node in nodes}
        for node, reg in outreg_map.items():
            if reg != -1 and (not isinstance(reg, int) or isinstance(reg, bool) or not (0 <= reg < register_count)):
                errors.append(
                    {
                        "kind": "REGISTER_OUT_OF_RANGE",
                        "producer": node,
                        "register": reg,
                        "register_count": register_count,
                    }
                )
                return SimulationResult(valid_steady_state=False, errors=errors)

    # Compute simulation horizon in absolute cycles.
    max_base = max(t_base for _, t_base in abs_map.values())
    max_dist = max((e[2] for e in edges), default=0)
    # Steady state starts once every node has executed at least max_dist + 1 times
    # AND all nodes are within the periodic kernel window (>= max_base).
    steady_start_cycle = max_base + (max_dist + 1) * II
    total_cycles = steady_start_cycle + extra_steady_periods * II

    # Build schedule table: cycle -> list of (pe, node, iteration_k)
    events_by_cycle = {}
    for node, (pe, t_base) in abs_map.items():
        k = 0
        while True:
            cyc = t_base + k * II
            if cyc >= total_cycles:
                break
            events_by_cycle.setdefault(cyc, []).append((pe, node, k))
            k += 1

    # Incoming edges indexed by destination node.
    incoming = {node: [] for node in nodes}
    for e in edges:
        incoming[e[1]].append((e[0], e[1], e[2]))

    # Architectural PE register states:
    # or_state[pe] = token or ("UNINIT",)
    # ir_state[pe][reg] = token or ("UNINIT",)
    pe_list = list(connections.keys())
    or_state = {pe: ("UNINIT",) for pe in pe_list}
    ir_state = {pe: {r: ("UNINIT",) for r in range(register_count)} for pe in pe_list}

    steady_checks = 0

    def perform_reads(cyc, pe, node, k):
        nonlocal steady_checks
        is_steady = cyc >= steady_start_cycle
        for u, v, dist in incoming[node]:
            pe_s, t_s = abs_map[u]
            _, t_d = abs_map[v]
            delay = t_d + dist * II - t_s
            prod_k = k - dist
            if prod_k < 0:
                prologue_events.append(
                    {
                        "cycle": cyc,
                        "consumer": v,
                        "consumer_iter": k,
                        "producer": u,
                        "producer_iter": prod_k,
                        "kind": "PROLOGUE_LIVE_IN",
                    }
                )
                continue

            expected_token = (u, prod_k)
            spec = assignments[(u, v, dist)]
            src_type = spec["type"]
            src_pe = spec.get("pe", pe_s)

            # Check topology / routing validity for OR vs IR.
            if src_type == "OR":
                if src_pe != pe_s:
                    errors.append(
                        {
                            "kind": "WRONG_SOURCE_PE",
                            "cycle": cyc,
                            "edge": [u, v, dist],
                            "expected_pe": pe_s,
                            "actual_pe": src_pe,
                        }
                    )
                    continue
                if pe_s != pe and pe not in connections.get(pe_s, set()):
                    errors.append(
                        {
                            "kind": "INVALID_ROUTING",
                            "cycle": cyc,
                            "edge": [u, v, dist],
                            "pe_s": pe_s,
                            "pe_d": pe,
                        }
                    )
                    continue
                actual_token = or_state[src_pe]
            elif src_type == "IR":
                reg = spec["register"]
                if not hw.allow_cross_pe_ir and (src_pe != pe or pe_s != pe):
                    errors.append(
                        {
                            "kind": "CROSS_PE_IR_FORBIDDEN",
                            "cycle": cyc,
                            "edge": [u, v, dist],
                            "pe_s": pe_s,
                            "pe_d": pe,
                            "src_pe": src_pe,
                        }
                    )
                    continue
                actual_token = ir_state[src_pe][reg]
            else:
                errors.append({"kind": "UNKNOWN_ASSIGNMENT_TYPE", "edge": [u, v, dist], "type": src_type})
                continue

            if delay <= 0:
                errors.append(
                    {
                        "kind": "NON_CAUSAL_DELAY",
                        "cycle": cyc,
                        "edge": [u, v, dist],
                        "delay": delay,
                    }
                )
                continue

            if is_steady:
                steady_checks += 1
                if actual_token == ("UNINIT",):
                    errors.append(
                        {
                            "kind": "UNINITIALIZED_READ",
                            "cycle": cyc,
                            "edge": [u, v, dist],
                            "expected": expected_token,
                            "source": spec,
                        }
                    )
                elif actual_token != expected_token:
                    errors.append(
                        {
                            "kind": "TOKEN_MISMATCH",
                            "cycle": cyc,
                            "edge": [u, v, dist],
                            "expected": expected_token,
                            "actual": actual_token,
                            "source": spec,
                        }
                    )

    def perform_writes(cyc, pe, node, k):
        token = (node, k)
        outreg = outreg_map[node]
        if hw.output_write_mode == "always_write_or":
            or_state[pe] = token
            if outreg != -1:
                ir_state[pe][outreg] = token
        elif hw.output_write_mode == "single_destination":
            if outreg == -1:
                or_state[pe] = token
            else:
                ir_state[pe][outreg] = token

    def perform_nop_clobbers(cyc, seen_pes):
        if not hw.nop_preserves_or:
            for pe in pe_list:
                if pe not in seen_pes:
                    or_state[pe] = ("NOP_CLOBBER", cyc)

    for cyc in range(total_cycles):
        cycle_events = events_by_cycle.get(cyc, [])
        # Detect resource collision on same (PE, cycle).
        seen_pes = {}
        for pe, node, k in cycle_events:
            if pe in seen_pes:
                errors.append(
                    {
                        "kind": "RESOURCE_COLLISION",
                        "cycle": cyc,
                        "pe": pe,
                        "nodes": [seen_pes[pe], (node, k)],
                    }
                )
                return SimulationResult(
                    valid_steady_state=False,
                    errors=errors,
                    prologue_events=prologue_events,
                    steady_state_checks=steady_checks,
                    total_cycles_simulated=cyc + 1,
                )
            seen_pes[pe] = (node, k)

        if hw.rw_order == "read_before_write":
            for pe, node, k in cycle_events:
                perform_reads(cyc, pe, node, k)
            for pe, node, k in cycle_events:
                perform_writes(cyc, pe, node, k)
            perform_nop_clobbers(cyc, seen_pes)
        else:
            for pe, node, k in cycle_events:
                perform_writes(cyc, pe, node, k)
            perform_nop_clobbers(cyc, seen_pes)
            for pe, node, k in cycle_events:
                perform_reads(cyc, pe, node, k)

        if record_trace:
            trace.append(
                {
                    "cycle": cyc,
                    "events": list(cycle_events),
                    "or_state": dict(or_state),
                    "ir_state": {p: dict(regs) for p, regs in ir_state.items()},
                }
            )

    return SimulationResult(
        valid_steady_state=(len(errors) == 0),
        errors=errors,
        prologue_events=prologue_events,
        steady_state_checks=steady_checks,
        total_cycles_simulated=total_cycles,
        trace=trace,
    )

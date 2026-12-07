"""Verified Register Allocator for SAT-MapIt (Stage 3).

Supports three explicit hardware/allocation models:
- ``M_abstract`` (``output_write_mode="always_write_or"``, ``ir_preserves_or=False``):
  Every non-NOP op updates ROUT and optionally one IR; exact graph-coloring decision.
- ``M_isa_conservative`` (``output_write_mode="single_destination"``, ``ir_preserves_or=False``):
  Single output destination per op, conservatively assuming every op clobbers ROUT
  (matching SAT C3's preservation rule). Rejections with R >= 1 return
  ``CONSERVATIVE_REJECT`` (never misreported as proven infeasible in general hardware).
- ``M_isa_general`` (``output_write_mode="single_destination"``, ``ir_preserves_or=True``):
  Exact physical single-destination allocation where writing IR[r] preserves ROUT,
  solved directly via PySAT CNF encoding.

Maintains no hidden global/class state, never mutates inputs, validates every
precondition and postcondition, and distinguishes timeout/conservative outcomes
from proven infeasibility.
"""

from dataclasses import dataclass
import threading
import time

from pysat.solvers import Solver as PySatSolver


STATUS_PROVEN_FEASIBLE = "PROVEN_FEASIBLE"
STATUS_PROVEN_INFEASIBLE = "PROVEN_INFEASIBLE"
STATUS_CONSERVATIVE_REJECT = "CONSERVATIVE_REJECT"
STATUS_UNSUPPORTED = "UNSUPPORTED"
STATUS_TIMEOUT = "TIMEOUT"
STATUS_UNKNOWN = "UNKNOWN"


@dataclass(frozen=True)
class HardwareSpec:
    """Explicit hardware semantics contract for register allocation."""

    rw_order: str = "read_before_write"  # "read_before_write" | "write_before_read"
    output_write_mode: str = "always_write_or"  # "always_write_or" | "single_destination"
    nop_preserves_or: bool = True
    ir_preserves_or: bool = False

    def __post_init__(self):
        if self.rw_order not in ("read_before_write", "write_before_read"):
            raise ValueError(f"Unsupported rw_order: {self.rw_order}")
        if self.output_write_mode not in ("always_write_or", "single_destination"):
            raise ValueError(f"Unsupported output_write_mode: {self.output_write_mode}")
        if self.ir_preserves_or and self.output_write_mode != "single_destination":
            raise ValueError("ir_preserves_or=True requires output_write_mode='single_destination'")

    @property
    def model_name(self):
        if self.output_write_mode == "always_write_or":
            return "M_abstract" if self.rw_order == "read_before_write" else "M_wbr"
        return "M_isa_general" if self.ir_preserves_or else "M_isa_conservative"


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
    """Validate mapping and return normalized ``node -> (pe, cycle, loc_tuple)``."""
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
    """Determine whether a same-PE dependency of delay ``delta`` requires an IR under C3 clobbering."""
    if not _is_strict_int(II) or II <= 0:
        raise ValueError("II must be positive")
    if not (0 <= cycle_s < II):
        raise ValueError(f"cycle_s={cycle_s} out of range [0, {II - 1}]")
    if not (1 <= delta <= II):
        raise ValueError(f"delta={delta} out of range [1, {II}]")

    if hw.rw_order == "write_before_read":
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
            if not hw.ir_preserves_or:
                for cyc in intermediate_cycles(cycle_s, delta, II):
                    if pe_s in kernel[cyc]:
                        raise ValueError(
                            f"Cross-PE OR preservation violated for edge {edge!r}: "
                            f"node {kernel[cyc][pe_s]} overwrites PE {pe_s} at cycle {cyc}"
                        )
            if hw.rw_order == "write_before_read" and not hw.ir_preserves_or and (pe_s in kernel[cycle_d] or not hw.nop_preserves_or):
                raise ValueError(
                    f"Cross-PE OR preservation violated under write_before_read for edge {edge!r}"
                )

        validated.append((u, v, distance, delta))
    return validated


def build_live_ranges(normalized_mapping, validated_edges, kernel, II, hw=HardwareSpec()):
    """Build merged per-(PE, producer) periodic live ranges for IR-requiring dependencies."""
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
        return True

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

    Returns ``{"status": "PROVEN_FEASIBLE"|"PROVEN_INFEASIBLE"|"TIMEOUT", "coloring": dict|None}``.
    """
    if not _is_strict_int(register_count) or register_count < 0:
        raise ValueError("register_count must be a non-negative integer")

    if not graph:
        return {"status": STATUS_PROVEN_FEASIBLE, "coloring": {}}
    if register_count == 0:
        return {"status": STATUS_PROVEN_INFEASIBLE, "coloring": None}

    for u, neighbors in graph.items():
        if u in neighbors:
            return {"status": STATUS_PROVEN_INFEASIBLE, "coloring": None}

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
        return {"status": STATUS_PROVEN_FEASIBLE, "coloring": dict(allocation)}

    if timed_out:
        return {"status": STATUS_TIMEOUT, "coloring": None}
    return {"status": STATUS_PROVEN_INFEASIBLE, "coloring": None}


def assign_registers(normalized_mapping, validated_edges, allocation, ir_edges, hw=HardwareSpec()):
    """Build per-edge channel assignments and per-producer ``outregs``."""
    outregs = {node: -1 for node in normalized_mapping}
    for _, pe_alloc in allocation.items():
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
            assignments[key] = {"type": "IR", "pe": pe_s, "register": outregs[u]}
        else:
            assignments[key] = {"type": "OR", "pe": pe_s}

    return assignments, outregs


def _solve_general_single_destination(
    normalized_mapping, validated_edges, kernel, II, register_count, hw, timeout_seconds
):
    """Exact PySAT physical solver for ``M_isa_general`` (single_destination + ir_preserves_or).

    Encodes directly:
    - Each op writes exactly one destination: OR (-1) or IR[r] (0..R-1).
    - Writing IR[r] leaves OR untouched; writing OR clobbers OR.
    - Every edge chooses OR or IR[r_u], with physical non-clobbering over all
      strict intermediate cycles (and consumer cycle under WBR).
    """
    if timeout_seconds is not None and timeout_seconds <= 0:
        return {
            "success": None,
            "proven_feasible": False,
            "proven_infeasible": False,
            "status": STATUS_TIMEOUT,
            "failure_reason": "SOLVER_TIMEOUT",
            "model": hw.model_name,
            "kernel": kernel,
            "live_ranges": {},
            "graphs": {},
        }

    nxt = 1
    writes_or = {}
    writes_ir = {}
    for u in normalized_mapping:
        writes_or[u] = nxt
        nxt += 1
        for r in range(register_count):
            writes_ir[(u, r)] = nxt
            nxt += 1

    unique_edges = []
    seen_keys = set()
    for u, v, d, delta in validated_edges:
        key = (u, v, d)
        if key not in seen_keys:
            seen_keys.add(key)
            unique_edges.append((u, v, d, delta))

    use_ir = {}
    for u, v, d, _ in unique_edges:
        use_ir[(u, v, d)] = nxt
        nxt += 1

    clauses = []
    # Exactly one physical output destination per scheduled node.
    for u in normalized_mapping:
        opts = [writes_or[u]] + [writes_ir[(u, r)] for r in range(register_count)]
        clauses.append(opts)
        for i in range(len(opts)):
            for j in range(i + 1, len(opts)):
                clauses.append([-opts[i], -opts[j]])

    for u, v, d, delta in unique_edges:
        key = (u, v, d)
        b = use_ir[key]
        pe_s, cs, _ = normalized_mapping[u]
        pe_d, cd, _ = normalized_mapping[v]

        if pe_s != pe_d:
            clauses.append([-b])

        if register_count == 0:
            clauses.append([-b])
        else:
            # Using IR requires producer u to write an IR (not OR).
            clauses.append([-b, -writes_or[u]])

        # Using OR requires producer u to write OR and no intermediate OR clobber.
        clauses.append([b, writes_or[u]])
        for cyc in intermediate_cycles(cs, delta, II):
            w = kernel[cyc].get(pe_s)
            if w is not None:
                clauses.append([b, -writes_or[w]])
            elif not hw.nop_preserves_or:
                clauses.append([b])

        if hw.rw_order == "write_before_read":
            w_end = kernel[cd].get(pe_s)
            if w_end is not None:
                clauses.append([b, -writes_or[w_end]])
            elif not hw.nop_preserves_or:
                clauses.append([b])

        # Physical IR non-clobbering over unrolled periods [0, 3*II).
        for r in range(register_count):
            for k in (0, 1):
                t_prod = cs + k * II
                t_cons = t_prod + delta
                end_step = t_cons if hw.rw_order == "read_before_write" else t_cons + 1
                for t_mid in range(t_prod + 1, end_step):
                    w = kernel[t_mid % II].get(pe_s)
                    if w is None:
                        continue
                    if w == u and hw.rw_order == "read_before_write":
                        continue
                    clauses.append([-b, -writes_ir[(u, r)], -writes_ir[(w, r)]])

    timed_out = False
    with PySatSolver(name="g3", bootstrap_with=clauses) as solver:
        timer = None
        if timeout_seconds is not None:
            def _on_timeout():
                nonlocal timed_out
                timed_out = True
                solver.interrupt()

            timer = threading.Timer(timeout_seconds, _on_timeout)
            timer.start()
        try:
            sat = solver.solve_limited(expect_interrupt=True)
        finally:
            if timer is not None:
                timer.cancel()

        if timed_out or sat is None:
            return {
                "success": None,
                "proven_feasible": False,
                "proven_infeasible": False,
                "status": STATUS_TIMEOUT if timed_out else STATUS_UNKNOWN,
                "failure_reason": "SOLVER_TIMEOUT" if timed_out else "SOLVER_UNKNOWN",
                "model": hw.model_name,
                "kernel": kernel,
                "live_ranges": {},
                "graphs": {},
            }

        if not sat:
            return {
                "success": False,
                "proven_feasible": False,
                "proven_infeasible": True,
                "status": STATUS_PROVEN_INFEASIBLE,
                "failure_reason": "INSUFFICIENT_REGISTERS",
                "model": hw.model_name,
                "kernel": kernel,
                "live_ranges": {},
                "graphs": {},
            }

        model = set(solver.get_model())

    outregs = {}
    allocation = {}
    for u, (pe, _, _) in normalized_mapping.items():
        if writes_or[u] in model:
            outregs[u] = -1
        else:
            assigned_r = None
            for r in range(register_count):
                if writes_ir[(u, r)] in model:
                    assigned_r = r
                    break
            if assigned_r is None:
                raise AssertionError(f"SAT model failed to choose output destination for {u}")
            outregs[u] = assigned_r
            allocation.setdefault(pe, {})[u] = assigned_r

    assignments = {}
    for u, v, d, _ in validated_edges:
        key = (u, v, d)
        pe_s = normalized_mapping[u][0]
        if use_ir[key] in model:
            assignments[key] = {"type": "IR", "pe": pe_s, "register": outregs[u]}
        else:
            assignments[key] = {"type": "OR", "pe": pe_s}

    return {
        "success": True,
        "proven_feasible": True,
        "proven_infeasible": False,
        "status": STATUS_PROVEN_FEASIBLE,
        "failure_reason": None,
        "model": hw.model_name,
        "kernel": kernel,
        "live_ranges": {},
        "graphs": {},
        "allocation": allocation,
        "outregs": outregs,
        "assignments": assignments,
    }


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

    Returns a dictionary containing explicit status and provenance flags:
    - ``status``: ``"PROVEN_FEASIBLE"`` | ``"PROVEN_INFEASIBLE"`` | ``"CONSERVATIVE_REJECT"``
      | ``"UNSUPPORTED"`` | ``"TIMEOUT"`` | ``"UNKNOWN"``
    - ``success``: ``True`` (proven feasible), ``False`` (proven infeasible), or ``None``
      (conservative rejection / unsupported / timeout / unknown)
    - ``proven_feasible`` / ``proven_infeasible``: strict booleans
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

    if hw.output_write_mode == "single_destination" and hw.ir_preserves_or:
        return _solve_general_single_destination(
            normalized, validated_edges, kernel, II, register_count, hw, timeout_seconds
        )

    live_ranges, ir_edges, cross_pe_or_producers = build_live_ranges(
        normalized, validated_edges, kernel, II, hw=hw
    )

    if hw.output_write_mode == "single_destination":
        ir_producers = {u for pe_ranges in live_ranges.values() for u in pe_ranges}
        conflicts = sorted(ir_producers & cross_pe_or_producers, key=str)
        if conflicts:
            if register_count == 0:
                return {
                    "success": False,
                    "proven_feasible": False,
                    "proven_infeasible": True,
                    "status": STATUS_PROVEN_INFEASIBLE,
                    "failure_reason": "INSUFFICIENT_REGISTERS",
                    "conflicting_producers": conflicts,
                    "model": hw.model_name,
                    "kernel": kernel,
                    "live_ranges": live_ranges,
                    "graphs": {},
                }
            # Under restricted clobbering, this cannot proceed; under general single-dest
            # hardware (ir_preserves_or=True), dummy IR writes might spare OR, so classify
            # as CONSERVATIVE_REJECT (never PROVEN_INFEASIBLE for general single-dest).
            return {
                "success": None,
                "proven_feasible": False,
                "proven_infeasible": False,
                "status": STATUS_CONSERVATIVE_REJECT,
                "failure_reason": "SIMULTANEOUS_OR_IR_CONSERVATIVE_CONFLICT",
                "conflicting_producers": conflicts,
                "model": hw.model_name,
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
        if res["status"] == STATUS_TIMEOUT:
            return {
                "success": None,
                "proven_feasible": False,
                "proven_infeasible": False,
                "status": STATUS_TIMEOUT,
                "failure_reason": "COLORING_TIMEOUT",
                "failed_pe": pe,
                "model": hw.model_name,
                "kernel": kernel,
                "live_ranges": live_ranges,
                "graphs": graphs,
            }
        if res["status"] == STATUS_PROVEN_INFEASIBLE:
            if hw.output_write_mode == "single_destination" and register_count > 0:
                return {
                    "success": None,
                    "proven_feasible": False,
                    "proven_infeasible": False,
                    "status": STATUS_CONSERVATIVE_REJECT,
                    "failure_reason": "CONSERVATIVE_COLORING_FAILURE",
                    "failed_pe": pe,
                    "model": hw.model_name,
                    "kernel": kernel,
                    "live_ranges": live_ranges,
                    "graphs": graphs,
                }
            return {
                "success": False,
                "proven_feasible": False,
                "proven_infeasible": True,
                "status": STATUS_PROVEN_INFEASIBLE,
                "failure_reason": "INSUFFICIENT_REGISTERS",
                "failed_pe": pe,
                "model": hw.model_name,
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
        "proven_feasible": True,
        "proven_infeasible": False,
        "status": STATUS_PROVEN_FEASIBLE,
        "failure_reason": None,
        "model": hw.model_name,
        "kernel": kernel,
        "live_ranges": live_ranges,
        "graphs": graphs,
        "allocation": allocation,
        "outregs": outregs,
        "assignments": assignments,
    }

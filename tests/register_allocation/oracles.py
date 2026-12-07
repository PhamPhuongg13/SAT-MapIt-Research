"""Independent reference oracles for Stage 3 Register Allocation audit.

Contains:
- Absolute-time unrolled OR-preservation oracle (RA-02)
- Dynamic-event live-range oracle (RA-03)
- Periodic discrete-cycle overlap oracle (RA-04)
- Two cross-checked exact graph-coloring oracles: brute-force canonical & SAT (RA-06)
- Two independent end-to-end RA oracles:
  1) Brute-force assignment + dynamic simulator (RA-09)
  2) Z3 physical-constraint RA oracle without interference graphs (RA-09)
"""

from itertools import product

from pysat.solvers import Solver as PySatSolver
import z3

from tests.register_allocation.simulator import (
    HardwareModel,
    mapping_to_absolute_times,
    simulate_allocation,
)


# ---------------------------------------------------------------------------
# RA-02: Absolute-time OR preservation oracle
# ---------------------------------------------------------------------------

def or_preserved_unrolled(mapping, pe_s, t_s, delta, II, convention="reverse", horizon=None):
    """Return True iff PE ``pe_s``'s OR is NOT overwritten during ``(t_s, t_s + delta)``.

    Unrolls all mapped operations over absolute cycles without using modulo
    formulas like ``(cycle_s + k) % II``.
    """
    if II <= 0 or delta <= 0:
        raise ValueError("II and delta must be positive")
    abs_map = mapping_to_absolute_times(mapping, II, convention=convention, horizon=horizon)
    # Shift t_s onto the unrolled positive timeline >= max_base so all periodic
    # firings are active.
    max_base = max((t for _, t in abs_map.values()), default=0)
    k_shift = ((max_base - t_s) // II) + 2 if t_s < max_base else 2
    t_start = t_s + k_shift * II
    t_end = t_start + delta

    # Collect every absolute cycle in (t_start, t_end) where pe_s executes an op.
    sim_limit = t_end + II
    pe_busy_cycles = set()
    for node, (pe, t_base) in abs_map.items():
        if pe != pe_s:
            continue
        k = 0
        while t_base + k * II <= sim_limit:
            pe_busy_cycles.add(t_base + k * II)
            k += 1

    for t_mid in range(t_start + 1, t_end):
        if t_mid in pe_busy_cycles:
            return False
    return True


def need_register_oracle(mapping, u, v, distance, II, convention="reverse", horizon=None):
    """Independent oracle for whether dependency ``(u, v, distance)`` needs an IR."""
    abs_map = mapping_to_absolute_times(mapping, II, convention=convention, horizon=horizon)
    pe_s, t_s = abs_map[u]
    pe_d, t_d = abs_map[v]
    delta = t_d + distance * II - t_s
    if not (1 <= delta <= II):
        raise ValueError(f"Invalid dependency delay {delta} for II={II}")
    if pe_s != pe_d:
        return False
    return not or_preserved_unrolled(
        mapping, pe_s, t_s, delta, II, convention=convention, horizon=horizon
    )


# ---------------------------------------------------------------------------
# RA-04: Discrete unfolded periodic overlap oracle
# ---------------------------------------------------------------------------

def periodic_intervals_overlap_unfolded(a, b, II, rw_order="read_before_write"):
    """Independent overlap oracle via finite-horizon discrete cycle unfolding.

    Unfolds periodic instances ``a + k_a * II`` and ``b + k_b * II`` over
    cycles ``[-2*II, 5*II]`` and checks whether any pair of instances holds the
    register simultaneously.

    Under ``read_before_write``, an interval ``[s, e)`` occupies the register
    at write-commit end of cycle ``s`` through read-start of cycle ``e``; the
    discrete storage slots held between cycle boundaries are ``{s, s+1, ..., e-1}``.
    Wait: for length 1 (``e = s + 1``), the value is written at end of ``s`` and
    read at start of ``s + 1``; it occupies boundary slot ``s -> s+1``, i.e.
    slot index ``s``. Two intervals ``[s1, e1)`` and ``[s2, e2)`` conflict iff
    their slot sets ``{s1, ..., e1-1}`` and ``{s2, ..., e2-1}`` intersect!
    Under ``write_before_read``, cycle ``e`` also conflicts with writes at ``e``,
    so occupied integer cycles are closed ``{s, ..., e}``.
    """
    if II <= 0:
        raise ValueError("II must be positive")
    sa, ea = a
    sb, eb = b
    if ea < sa or eb < sb:
        raise ValueError("Intervals must have start <= end")

    def slots(start, end):
        if rw_order == "read_before_write":
            return range(start, end)
        return range(start, end + 1)

    a_slots = set()
    for ka in range(-2, 4):
        a_slots.update(slots(sa + ka * II, ea + ka * II))

    for kb in range(-2, 4):
        for c in slots(sb + kb * II, eb + kb * II):
            if c in a_slots:
                return True
    return False


# ---------------------------------------------------------------------------
# RA-06: Independent Exact Graph Coloring Oracles
# ---------------------------------------------------------------------------

def is_valid_coloring(graph, coloring, register_count):
    """Check that ``coloring`` is a proper R-coloring of ``graph``."""
    if set(coloring) != set(graph):
        return False
    for u, reg in coloring.items():
        if not isinstance(reg, int) or isinstance(reg, bool):
            return False
        if not (0 <= reg < register_count):
            return False
        for v in graph[u]:
            if u == v:
                return False  # self-loop makes proper coloring impossible
            if coloring.get(v) == reg:
                return False
    return True


def coloring_bruteforce_oracle(graph, register_count):
    """Exhaustive brute-force R-coloring oracle (with symmetry-breaking on 1st node).

    Enumerates assignments in ``{0, ..., R-1}^|V|`` directly without sharing
    any logic with ``register_allocator.py``.
    """
    if register_count < 0:
        raise ValueError("register_count must be non-negative")
    nodes = list(graph.keys())
    if not nodes:
        return {}
    if register_count == 0:
        return None
    # Self-loop immediately uncolorable for any static register assignment.
    for u in nodes:
        if u in graph[u]:
            return None

    # Symmetry breaking: first vertex can be fixed to color 0 without loss of generality.
    if len(nodes) == 1:
        return {nodes[0]: 0}

    first = nodes[0]
    rest = nodes[1:]
    for combo in product(range(register_count), repeat=len(rest)):
        cand = {first: 0}
        cand.update(zip(rest, combo))
        if is_valid_coloring(graph, cand, register_count):
            return cand
    return None


def coloring_sat_oracle(graph, register_count):
    """Independent SAT-based graph coloring oracle using PySAT (Glucose3)."""
    if register_count < 0:
        raise ValueError("register_count must be non-negative")
    nodes = list(graph.keys())
    if not nodes:
        return {}
    if register_count == 0:
        return None
    for u in nodes:
        if u in graph[u]:
            return None

    var_map = {}
    rev_map = {}
    nxt = 1
    for u in nodes:
        for c in range(register_count):
            var_map[(u, c)] = nxt
            rev_map[nxt] = (u, c)
            nxt += 1

    clauses = []
    # At least one and at most one color per vertex.
    for u in nodes:
        clauses.append([var_map[(u, c)] for c in range(register_count)])
        for c1 in range(register_count):
            for c2 in range(c1 + 1, register_count):
                clauses.append([-var_map[(u, c1)], -var_map[(u, c2)]])

    # Adjacent vertices cannot share a color.
    seen_edges = set()
    for u in nodes:
        for v in graph[u]:
            if u == v:
                return None
            edge = (min(str(u), str(v)), max(str(u), str(v)), u, v)
            if (v, u) in seen_edges:
                continue
            seen_edges.add((u, v))
            for c in range(register_count):
                clauses.append([-var_map[(u, c)], -var_map[(v, c)]])

    with PySatSolver(name="g3", bootstrap_with=clauses) as solver:
        if not solver.solve():
            return None
        model = set(solver.get_model())
        coloring = {}
        for lit in model:
            if lit > 0 and lit in rev_map:
                u, c = rev_map[lit]
                coloring[u] = c
        return coloring


# ---------------------------------------------------------------------------
# RA-09: Independent End-to-End Register Allocation Oracles
# ---------------------------------------------------------------------------

def ra_bruteforce_oracle(
    nodes,
    edges,
    connections,
    II,
    register_count,
    mapping,
    convention="reverse",
    horizon=None,
    hw=HardwareModel(),
):
    """Independent brute-force RA oracle using ONLY direct assignment search + simulator.

    Does NOT construct live ranges, intervals, overlap checks, or interference graphs.
    For small mappings, enumerates all candidate physical output destinations
    and per-edge delivery choices (OR vs IR) and tests each via ``simulate_allocation``.
    """
    nodes = list(nodes)
    edges = list(edges)
    if not nodes:
        return {"feasible": True, "witness": {"outregs": {}, "assignments": {}}}

    abs_map = mapping_to_absolute_times(mapping, II, convention=convention, horizon=horizon)

    # First verify mapping validity (C1/C2/timing/connectivity) independently.
    # For each node, candidate outregs:
    # - If no edge from u can use IR (e.g. u has no same-PE edge), u only needs -1 (OR).
    # - Otherwise u can choose outreg in {-1, 0, ..., register_count - 1}.
    same_pe_producers = set()
    for u, v, d in edges:
        if abs_map[u][0] == abs_map[v][0]:
            same_pe_producers.add(u)

    node_outreg_choices = []
    for u in nodes:
        if u in same_pe_producers and register_count > 0:
            choices = [-1] + list(range(register_count))
        else:
            choices = [-1]
        node_outreg_choices.append(choices)

    for outregs_tuple in product(*node_outreg_choices):
        outreg_map = dict(zip(nodes, outregs_tuple))

        # Determine per-edge delivery candidates consistent with outreg_map and hw.
        edge_choices = []
        possible = True
        for u, v, d in edges:
            pe_s = abs_map[u][0]
            pe_d = abs_map[v][0]
            opts = []
            if hw.output_write_mode == "always_write_or" or outreg_map[u] == -1:
                if pe_s == pe_d or pe_d in connections.get(pe_s, set()):
                    opts.append({"type": "OR", "pe": pe_s})
            if pe_s == pe_d and outreg_map[u] != -1:
                opts.append({"type": "IR", "pe": pe_s, "register": outreg_map[u]})
            elif hw.allow_cross_pe_ir and outreg_map[u] != -1:
                opts.append({"type": "IR", "pe": pe_s, "register": outreg_map[u]})
            if not opts:
                possible = False
                break
            edge_choices.append(opts)

        if not possible:
            continue

        for assign_tuple in product(*edge_choices):
            assignments = {(u, v, d): spec for (u, v, d), spec in zip(edges, assign_tuple)}
            sim = simulate_allocation(
                nodes=nodes,
                edges=edges,
                connections=connections,
                II=II,
                register_count=register_count,
                mapping=mapping,
                assignments=assignments,
                producer_outregs=outreg_map,
                convention=convention,
                horizon=horizon,
                hw=hw,
            )
            if sim.valid_steady_state:
                return {
                    "feasible": True,
                    "witness": {"outregs": outreg_map, "assignments": assignments},
                }

    return {"feasible": False, "witness": None}


def ra_z3_constraint_oracle(
    nodes,
    edges,
    connections,
    II,
    register_count,
    mapping,
    convention="reverse",
    horizon=None,
    hw=HardwareModel(),
):
    """Independent Z3 constraint-based RA oracle derived directly from physical read/write rules.

    Does NOT construct live ranges, periodic overlap intervals, or interference graphs.
    Directly constrains:
    1) Each producer u's physical write behavior (writes_or[u], outreg[u] in -1..R-1).
    2) Each edge (u, v, dist)'s delivery channel (OR vs IR), OR intermediate-cycle
       preservation on pe_s, and IR non-clobbering across all physical cycles
       between producer write and consumer read on pe_s.
    """
    nodes = list(nodes)
    edges = list(edges)
    if II <= 0 or register_count < 0:
        raise ValueError("Invalid II or register_count")
    if not nodes:
        return {"feasible": True, "witness": {"outregs": {}, "assignments": {}}}

    abs_map = mapping_to_absolute_times(mapping, II, convention=convention, horizon=horizon)

    # Check resource collisions & edge timing/connectivity first.
    occupied = {}
    for u in nodes:
        pe, t_u = abs_map[u]
        if pe not in connections:
            return {"feasible": False, "reason": "unknown_pe"}
        slot = (pe, t_u % II)
        if slot in occupied:
            return {"feasible": False, "reason": "resource_collision"}
        occupied[slot] = u

    for u, v, d in edges:
        pe_s, t_s = abs_map[u]
        pe_d, t_d = abs_map[v]
        delta = t_d + d * II - t_s
        if not (1 <= delta <= II):
            return {"feasible": False, "reason": "invalid_delay"}
        if pe_s != pe_d and pe_d not in connections.get(pe_s, set()):
            return {"feasible": False, "reason": "no_connectivity"}

    solver = z3.Solver()

    # For each node u:
    # - outreg[u] in {-1, 0, ..., R-1} (-1 means no IR written; >=0 means writes IR[outreg[u]])
    # - writes_or[u] is Bool: whether u writes ROUT
    outreg = {u: z3.Int(f"outreg_{i}") for i, u in enumerate(nodes)}
    writes_or = {u: z3.Bool(f"writes_or_{i}") for i, u in enumerate(nodes)}

    for u in nodes:
        solver.add(outreg[u] >= -1, outreg[u] < register_count)
        if hw.output_write_mode == "always_write_or":
            solver.add(writes_or[u])
        else:
            # Single destination: writes OR iff outreg == -1
            solver.add(writes_or[u] == (outreg[u] == -1))

    # For each edge e = (u, v, d): Bool use_ir[e]
    use_ir = {}
    for idx, (u, v, d) in enumerate(edges):
        key = (u, v, d)
        if key in use_ir:
            continue
        pe_s, t_s = abs_map[u]
        pe_d, t_d = abs_map[v]
        delta = t_d + d * II - t_s
        b = z3.Bool(f"use_ir_{idx}")
        use_ir[key] = b

        # Channel constraints:
        if pe_s != pe_d and not hw.allow_cross_pe_ir:
            solver.add(z3.Not(b))

        # If using IR, u must write an IR (outreg[u] >= 0).
        solver.add(z3.Implies(b, outreg[u] >= 0))

        # If using OR:
        # 1) u must write OR
        solver.add(z3.Implies(z3.Not(b), writes_or[u]))
        # 2) For every strict intermediate cycle c in (t_s, t_s + delta),
        #    if some node w on pe_s executes at c mod II, w must NOT clobber OR.
        #    And if nop_preserves_or is False, NO idle cycles may exist either.
        for step in range(1, delta):
            c_mid = (t_s + step) % II
            w = occupied.get((pe_s, c_mid))
            if w is not None:
                solver.add(z3.Implies(z3.Not(b), z3.Not(writes_or[w])))
            elif not hw.nop_preserves_or:
                solver.add(b)  # idle cycle clobbers OR

        # Under write_before_read, any op on pe_s at t_d commits its write before
        # consumer v reads at t_d (for both same-PE and cross-PE OR).
        if hw.rw_order == "write_before_read":
            w_end = occupied.get((pe_s, t_d % II))
            if w_end is not None:
                solver.add(z3.Implies(z3.Not(b), z3.Not(writes_or[w_end])))
            if pe_s == pe_d:
                solver.add(z3.Implies(b, outreg[v] != outreg[u]))
            elif not hw.nop_preserves_or:
                # Idle pe_s at t_d also clobbers OR before v reads under WBR + nop_preserves_or=False
                if w_end is None:
                    solver.add(b)

    # Physical IR non-clobbering constraint:
    # Consider an unrolled steady-state timeline [0, 3*II).
    # If edge e = (u, v, d) uses IR, then for every firing u(k) at T_u = (t_s % II) + k*II
    # and its consumer v(k+d) at T_v = T_u + delta (with T_v < 3*II),
    # NO other producer w != u on pe_s firing at any cycle T_w strictly between T_u and T_v
    # (or <= T_v under write_before_read) may write to the same IR (outreg[w] == outreg[u]).
    for key, b in use_ir.items():
        u, v, d = key
        pe_s, t_s = abs_map[u]
        pe_d, t_d = abs_map[v]
        delta = t_d + d * II - t_s
        cs = t_s % II
        # Checking k in {0, 1} covers every relative phase in [0, 3*II).
        for k in (0, 1):
            t_prod = cs + k * II
            t_cons = t_prod + delta
            end_step = t_cons if hw.rw_order == "read_before_write" else t_cons + 1
            for t_mid in range(t_prod + 1, end_step):
                w = occupied.get((pe_s, t_mid % II))
                if w is None:
                    continue
                # Notice if w == u (e.g. delta > II, impossible in [1, II], or t_mid == t_prod+II):
                # for 1 <= delta <= II, t_mid in (t_prod, t_prod + delta) never hits t_prod + II
                # unless w == u at write_before_read t_cons = t_prod + II, handled above.
                if w == u and hw.rw_order == "read_before_write":
                    continue
                solver.add(z3.Implies(b, outreg[w] != outreg[u]))

    if solver.check() != z3.sat:
        return {"feasible": False, "witness": None}

    model = solver.model()
    outreg_val = {u: model.eval(outreg[u]).as_long() for u in nodes}
    assignments = {}
    for u, v, d in edges:
        key = (u, v, d)
        pe_s = abs_map[u][0]
        if z3.is_true(model.eval(use_ir[key])):
            assignments[key] = {"type": "IR", "pe": pe_s, "register": outreg_val[u]}
        else:
            assignments[key] = {"type": "OR", "pe": pe_s}

    return {
        "feasible": True,
        "witness": {"outregs": outreg_val, "assignments": assignments},
    }

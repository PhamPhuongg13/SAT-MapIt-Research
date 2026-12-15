"""Stage 6 Wave 2 algorithms: encodings, CDCL/incremental solving, and II search.

Implements 20 experiment IDs:
D03, D04, D05, D08, D15, D16, D18, D19, D20,
E03, E04, E05, E06, E09, E10, F02, F03, F05, F06, F07.
"""

from collections import defaultdict
from math import isqrt
import threading
from time import perf_counter

from pysat.card import CardEnc, EncType
from pysat.solvers import Solver
import z3

from src.cgra_domain_stage6 import (
    build_sparse_placements,
    certified_lower_bound,
    tight_offset_time_domains,
)
from src.cgra_encoding_stage6 import (
    _build_pe_time_index,
    _build_writers_by_slot,
    _iter_source_compatible_dests,
    iter_amo_clauses,
)
from src.cgra_fixed_ii_verified import decode_mapping
from src.cgra_min_ii_verified import (
    _check_int,
    _checked_connections,
    _checked_graph,
    solve_fixed_ii_with_ra,
)
from src.cgra_propagation_stage6 import prune_placements
from src.cgra_search_stage6 import _build_fixed_ii_cnf, greedy_incumbent_mapper
from src.cgra_verified import build_L, encode_C1, encode_C2
from src.fixed_ii_reference import validate_mapping
from src.register_allocator_verified import (
    STATUS_PROVEN_FEASIBLE,
    STATUS_PROVEN_INFEASIBLE,
    STATUS_TIMEOUT,
    STATUS_UNKNOWN,
)


# =====================================================================
# D03 / D04 / D05 / D08: At-Most-One & Native Cardinality Encodings
# =====================================================================


def _commander_aux_count(n, group_size):
    """Compute exact auxiliary variable count needed by recursive Commander AMO."""
    total = 0
    while n > group_size:
        groups = (n + group_size - 1) // group_size
        full_or_pair = n // group_size + (1 if (n % group_size) >= 2 else 0)
        total += full_or_pair
        n = groups
    return total


def iter_commander_amo(lits, next_var, group_size=4):
    """Recursive Commander AMO generator returning ``(clause_generator, updated_next_var)``."""
    _check_int(group_size, 2, "group_size")
    lits = tuple(lits)
    n = len(lits)
    if n <= 1:
        return iter(()), next_var
    updated_next_var = next_var + _commander_aux_count(n, group_size)

    def _gen():
        cur = lits
        nv = next_var
        while len(cur) > group_size:
            commanders = []
            for start in range(0, len(cur), group_size):
                grp = cur[start:start + group_size]
                if len(grp) == 1:
                    commanders.append(grp[0])
                    continue
                for i in range(len(grp)):
                    for j in range(i + 1, len(grp)):
                        yield [-grp[i], -grp[j]]
                cmd = nv
                nv += 1
                commanders.append(cmd)
                for x in grp:
                    yield [-x, cmd]
                yield [-cmd, *grp]
            cur = tuple(commanders)
        for i in range(len(cur)):
            for j in range(i + 1, len(cur)):
                yield [-cur[i], -cur[j]]

    return _gen(), updated_next_var


def iter_binary_amo(lits, next_var):
    """Binary ``ceil(log2 n)`` AMO generator returning ``(clause_generator, updated_next_var)``."""
    lits = tuple(lits)
    n = len(lits)
    if n <= 1:
        return iter(()), next_var
    bits = (n - 1).bit_length()
    updated_next_var = next_var + bits

    def _gen():
        for idx, lit in enumerate(lits):
            for bit in range(bits):
                bvar = next_var + bit
                yield [-lit, bvar if (idx >> bit) & 1 else -bvar]

    return _gen(), updated_next_var


def iter_product_amo(lits, next_var):
    """2D near-square product AMO generator returning ``(clause_generator, updated_next_var)``."""
    lits = tuple(lits)
    n = len(lits)
    if n <= 1:
        return iter(()), next_var
    if n <= 3:
        def _pw():
            for i in range(n):
                for j in range(i + 1, n):
                    yield [-lits[i], -lits[j]]
        return _pw(), next_var

    rows = isqrt(n)
    if rows * rows < n:
        rows += 1
    cols = (n + rows - 1) // rows
    updated_next_var = next_var + rows + cols

    def _gen():
        row_vars = [next_var + r for r in range(rows)]
        col_vars = [next_var + rows + c for c in range(cols)]
        for idx, lit in enumerate(lits):
            r, c = divmod(idx, cols)
            yield [-lit, row_vars[r]]
            yield [-lit, col_vars[c]]
        for i in range(rows):
            for j in range(i + 1, rows):
                yield [-row_vars[i], -row_vars[j]]
        for i in range(cols):
            for j in range(i + 1, cols):
                yield [-col_vars[i], -col_vars[j]]

    return _gen(), updated_next_var


def encode_native_cardinality(lits, bound=1, encoding="pysat_cardenc", *, top_id=None):
    """Encode cardinality ``sum(lits) <= bound`` (or ``== bound``) via PySAT CardEnc or Z3 AtMost."""
    lits = [int(x) for x in lits]
    _check_int(bound, 0, "bound")
    base_top = max([abs(x) for x in lits] + ([top_id] if top_id is not None else [0]))

    if encoding == "z3_atmost":
        if not lits:
            clauses = [] if bound >= 0 else [[]]
            return {
                "clauses": clauses,
                "next_var": base_top + 1,
                "bound": bound,
                "encoding": encoding,
                "num_clauses": len(clauses),
                "num_aux_vars": 0,
            }
        # Map positive/negative literals to Z3 Bool expressions
        z3_vars = {abs(x): z3.Bool(f"v_{abs(x)}") for x in lits}
        z3_lits = [z3_vars[x] if x > 0 else z3.Not(z3_vars[-x]) for x in lits]
        goal = z3.Goal()
        goal.add(z3.AtMost(*z3_lits, bound))
        subgoal = z3.Then("card2bv", "tseitin-cnf")(goal)[0]
        dimacs_lines = subgoal.dimacs().splitlines()

        z3_to_ext = {}
        raw_clauses = []
        for line in dimacs_lines:
            if line.startswith("c "):
                parts = line.split()
                if len(parts) == 3 and parts[2].startswith("v_"):
                    z3_id = int(parts[1])
                    ext_id = int(parts[2][2:])
                    z3_to_ext[z3_id] = ext_id
            elif line and not line.startswith("p "):
                raw_clauses.append([int(tok) for tok in line.split()[:-1]])

        next_var = base_top + 1
        clauses = []
        for cl in raw_clauses:
            mapped = []
            for lit in cl:
                zv = abs(lit)
                if zv not in z3_to_ext:
                    z3_to_ext[zv] = next_var
                    next_var += 1
                ev = z3_to_ext[zv]
                mapped.append(ev if lit > 0 else -ev)
            clauses.append(mapped)

        return {
            "clauses": clauses,
            "next_var": next_var,
            "bound": bound,
            "encoding": encoding,
            "num_clauses": len(clauses),
            "num_aux_vars": next_var - base_top - 1,
        }

    enc_map = {
        "pysat_cardenc": ("atmost", EncType.seqcounter),
        "pysat_seqcounter": ("atmost", EncType.seqcounter),
        "pysat_totalizer": ("atmost", EncType.totalizer),
        "pysat_sortnetwrk": ("atmost", EncType.sortnetwrk),
        "pysat_equals": ("equals", EncType.seqcounter),
    }
    if encoding not in enc_map:
        raise ValueError(f"unknown cardinality encoding: {encoding}")
    kind, enc_type = enc_map[encoding]
    if kind == "equals":
        cnf = CardEnc.equals(lits=lits, bound=bound, top_id=base_top, encoding=enc_type)
    else:
        cnf = CardEnc.atmost(lits=lits, bound=bound, top_id=base_top, encoding=enc_type)
    next_var = max(base_top + 1, cnf.nv + 1)
    return {
        "clauses": [list(c) for c in cnf.clauses],
        "next_var": next_var,
        "bound": bound,
        "encoding": encoding,
        "num_clauses": len(cnf.clauses),
        "num_aux_vars": next_var - base_top - 1,
    }


# =====================================================================
# D15: Factored (pe_var, time_var) + channeling solver
# =====================================================================


def solve_factored_primary_vars(nodes, edges, connections, II, *, solver_name="g3"):
    """Solve fixed-II mapping via factored ``(pe_var, time_var)`` + channeling variables."""
    _check_int(II, 1, "II")
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)
    if not nodes:
        return {"sat": True, "mapping": {}, "pe_vars": {}, "time_vars": {}, "channel_vars": {}, "clauses": 0}

    domains, horizon, neg_cert = tight_offset_time_domains(nodes, edges, II)
    if domains is None:
        return {
            "sat": False,
            "mapping": None,
            "pe_vars": {},
            "time_vars": {},
            "channel_vars": {},
            "clauses": 0,
            "certificate": neg_cert,
        }

    next_var = 1
    pe_vars = {}
    time_vars = {}
    channel_vars = {}
    pes = sorted(connections)

    for u in nodes:
        for pe in pes:
            pe_vars[u, pe] = next_var
            next_var += 1
        for t in domains[u]:
            time_vars[u, t] = next_var
            next_var += 1
        for pe in pes:
            for t in domains[u]:
                channel_vars[u, pe, t] = next_var
                next_var += 1

    clauses = []

    def add_eo(lits):
        nonlocal next_var
        clauses.append(list(lits))
        gen, next_var = iter_amo_clauses(lits, next_var, mode="hybrid", threshold=6)
        clauses.extend(gen)

    # C1 factored: EO on PE and EO on time, plus channeling X[u,pe,t] <-> (P[u,pe] & T[u,t])
    for u in nodes:
        add_eo([pe_vars[u, pe] for pe in pes])
        add_eo([time_vars[u, t] for t in domains[u]])
        for pe in pes:
            pv = pe_vars[u, pe]
            for t in domains[u]:
                tv = time_vars[u, t]
                xv = channel_vars[u, pe, t]
                clauses.append([-xv, pv])
                clauses.append([-xv, tv])
                clauses.append([-pv, -tv, xv])

    # C2: AMO over each modulo slot (pe, cycle)
    slots = defaultdict(list)
    for u in nodes:
        for pe in pes:
            for t in domains[u]:
                slots[pe, t % II].append(channel_vars[u, pe, t])
    for slot_lits in slots.values():
        if len(slot_lits) > 1:
            gen, next_var = iter_amo_clauses(slot_lits, next_var, mode="hybrid", threshold=6)
            clauses.extend(gen)

    # C3 factored: connectivity on PE vars, timing on time vars, preservation on channel vars
    for u, v, d in edges:
        if u == v:
            if d != 1:
                clauses.append([])
            continue
        # Connectivity on P vars
        for pe_u in pes:
            allowed_pes = [pe_vars[v, pe_v] for pe_v in ({pe_u} | connections[pe_u]) if (v, pe_v) in pe_vars]
            clauses.append([-pe_vars[u, pe_u], *allowed_pes])
        # Timing on T vars
        for t_u in domains[u]:
            allowed_ts = [
                time_vars[v, t_v] for t_v in domains[v] if 1 <= t_v + d * II - t_u <= II
            ]
            clauses.append([-time_vars[u, t_u], *allowed_ts])
        # Preservation on X vars for cross-PE delays > 1
        if II > 1:
            for pe_u in pes:
                for pe_v in connections[pe_u]:
                    if pe_v == pe_u:
                        continue
                    for t_u in domains[u]:
                        xu = channel_vars[u, pe_u, t_u]
                        for t_v in domains[v]:
                            delay = t_v + d * II - t_u
                            if 1 < delay <= II:
                                xv = channel_vars[v, pe_v, t_v]
                                prot = {(t_u + s) % II for s in range(1, delay)}
                                for w in nodes:
                                    if w in (u, v):
                                        continue
                                    for t_w in domains[w]:
                                        if t_w % II in prot:
                                            clauses.append([-xu, -xv, -channel_vars[w, pe_u, t_w]])

    with Solver(name=solver_name, bootstrap_with=clauses) as solver:
        if not solver.solve():
            return {
                "sat": False,
                "mapping": None,
                "pe_vars": pe_vars,
                "time_vars": time_vars,
                "channel_vars": channel_vars,
                "clauses": len(clauses),
            }
        pos = {lit for lit in solver.get_model() if lit > 0}

    mapping = {}
    for u in nodes:
        sel_pe = [pe for pe in pes if pe_vars[u, pe] in pos]
        sel_t = [t for t in domains[u] if time_vars[u, t] in pos]
        if len(sel_pe) != 1 or len(sel_t) != 1 or channel_vars[u, sel_pe[0], sel_t[0]] not in pos:
            raise AssertionError("factored channeling invariant violated")
        mapping[u] = (sel_pe[0], sel_t[0])
    valid, reasons = validate_mapping(nodes, edges, connections, II, mapping)
    if not valid:
        raise AssertionError(f"factored witness failed validation: {reasons}")
    return {
        "sat": True,
        "mapping": mapping,
        "pe_vars": pe_vars,
        "time_vars": time_vars,
        "channel_vars": channel_vars,
        "clauses": len(clauses),
    }


# =====================================================================
# D16: Edge-specialized C3 dispatcher
# =====================================================================


def encode_edge_specialized_c3(placements, var_info, edges, connections, II, next_var, *, stats=None):
    """Dispatch C3 encoding across self-loop, same-PE-only, ``d=0``, and ``d>=1`` edges."""
    _check_int(II, 1, "II")
    index, times = _build_pe_time_index(placements, var_info, II)
    writers_by_slot = _build_writers_by_slot(placements, var_info) if II > 1 else {}
    occ_vars = {}
    clauses = []
    counts = {"self_loop": 0, "same_pe_only": 0, "d0": 0, "d_ge_1": 0}

    for src_node, dst_node, distance in edges:
        sources = placements[src_node]
        destinations = placements[dst_node]

        # 1. Self-loop specialization
        if src_node == dst_node:
            counts["self_loop"] += 1
            if distance != 1:
                for src in sources:
                    clauses.append([-src])
            continue

        # 2. Same-PE-only specialization (no cross-PE connection between any candidate PEs)
        src_pes = {var_info[s][1] for s in sources}
        dst_pes = {var_info[d][1] for d in destinations}
        has_cross = any(
            (connections[pe_u] - {pe_u}) & dst_pes
            for pe_u in src_pes
        )
        if not has_cross:
            counts["same_pe_only"] += 1
            for src in sources:
                pe_u = var_info[src][1]
                t_u = times[src]
                low = t_u + 1 - distance * II
                high = t_u + (1 - distance) * II
                c_times, c_lits = index.get((dst_node, pe_u), ((), ()))
                allowed = [
                    c_lits[k] for k, t_v in enumerate(c_times) if low <= t_v <= high
                ]
                clauses.append([-src, *allowed])
            continue

        # 3 & 4. General d=0 vs d>=1 dispatch with shared slot-occupancy preservation
        if distance == 0:
            counts["d0"] += 1
        else:
            counts["d_ge_1"] += 1

        for src in sources:
            _, pe_u, cycle_u, _ = var_info[src]
            allowed = []
            for dst, delay, link in _iter_source_compatible_dests(
                src, dst_node, distance, pe_u, times[src], index, connections, II
            ):
                allowed.append(dst)
                if II > 1 and link == 2 and delay > 1:
                    for step in range(1, delay):
                        slot = (pe_u, (cycle_u + step) % II)
                        writers = writers_by_slot.get(slot)
                        if not writers:
                            continue
                        if len(writers) == 1:
                            clauses.append([-src, -dst, -writers[0]])
                            continue
                        occ = occ_vars.get(slot)
                        if occ is None:
                            occ = next_var
                            next_var += 1
                            occ_vars[slot] = occ
                            for w in writers:
                                clauses.append([-w, occ])
                        clauses.append([-src, -dst, -occ])
            clauses.append([-src, *allowed])

    if stats is not None:
        stats.update(counts)
        stats["occ_vars"] = len(occ_vars)
        stats["clauses"] = len(clauses)
    return clauses, next_var


# =====================================================================
# D18: Canonical SharedAuxInterner
# =====================================================================


class SharedAuxInterner:
    """Canonical immutable-key auxiliary variable interner guarded by ``(II, semantics_tag)``."""

    def __init__(self, next_var, II, semantics_tag="default"):
        _check_int(next_var, 1, "next_var")
        _check_int(II, 1, "II")
        self.next_var = next_var
        self.II = II
        self.semantics_tag = str(semantics_tag)
        self._table = {}
        self.hits = 0
        self.misses = 0

    def intern(self, key_tuple, clause_builder=None):
        full_key = (self.II, self.semantics_tag, tuple(key_tuple))
        hash(full_key)
        existing = self._table.get(full_key)
        if existing is not None:
            self.hits += 1
            return existing, []
        self.misses += 1
        aux = self.next_var
        self.next_var += 1
        self._table[full_key] = aux
        new_clauses = [list(c) for c in clause_builder(aux)] if clause_builder is not None else []
        return aux, new_clauses

    def get_next_var(self):
        return self.next_var

    def stats(self):
        return {
            "II": self.II,
            "semantics_tag": self.semantics_tag,
            "size": len(self._table),
            "hits": self.hits,
            "misses": self.misses,
            "next_var": self.next_var,
        }


# =====================================================================
# D19: Redundant clause elimination
# =====================================================================


def eliminate_redundant_clauses(clauses, *, max_rounds=5, return_stats=False):
    """Tautology, intra-clause dedup, exact-duplicate, and bounded unit/subsumption elimination."""
    _check_int(max_rounds, 0, "max_rounds")
    tautologies = 0
    exact_dups = 0
    subsumed = 0
    unit_props = 0

    cleaned = []
    seen_sets = set()
    for raw in clauses:
        if len(raw) == 0:
            stats = {"unsat": True, "tautologies": tautologies, "exact_dups": exact_dups,
                     "subsumed": subsumed, "unit_props": unit_props, "output_clauses": 1}
            return ([[]], stats) if return_stats else [[]]
        seen_lits = set()
        dedup = []
        taut = False
        for lit in raw:
            if -lit in seen_lits:
                taut = True
                break
            if lit not in seen_lits:
                seen_lits.add(lit)
                dedup.append(lit)
        if taut:
            tautologies += 1
            continue
        fset = frozenset(dedup)
        if fset in seen_sets:
            exact_dups += 1
            continue
        seen_sets.add(fset)
        cleaned.append(dedup)

    # Bounded unit propagation (preserving unit clauses themselves for equivalence)
    assigned = {}
    for _ in range(max_rounds):
        units = {}
        for cl in cleaned:
            if len(cl) == 1:
                lit = cl[0]
                v = abs(lit)
                if (v in assigned and assigned[v] != lit) or (v in units and units[v] != lit):
                    stats = {"unsat": True, "tautologies": tautologies, "exact_dups": exact_dups,
                             "subsumed": subsumed, "unit_props": unit_props, "output_clauses": 1}
                    return ([[]], stats) if return_stats else [[]]
                if v not in assigned:
                    units[v] = lit
        if not units:
            break
        assigned.update(units)
        unit_set = set(units.values())
        neg_set = {-u for u in unit_set}
        unit_props += len(units)

        next_cleaned = []
        seen_sets.clear()
        for cl in cleaned:
            if len(cl) == 1:
                fset = frozenset(cl)
                if fset not in seen_sets:
                    seen_sets.add(fset)
                    next_cleaned.append(cl)
                continue
            if any(lit in unit_set for lit in cl):
                subsumed += 1
                continue
            reduced = [lit for lit in cl if lit not in neg_set]
            if not reduced:
                stats = {"unsat": True, "tautologies": tautologies, "exact_dups": exact_dups,
                         "subsumed": subsumed, "unit_props": unit_props, "output_clauses": 1}
                return ([[]], stats) if return_stats else [[]]
            fset = frozenset(reduced)
            if fset not in seen_sets:
                seen_sets.add(fset)
                next_cleaned.append(reduced)
            else:
                exact_dups += 1
        cleaned = next_cleaned

    # Bounded forward subsumption by small clauses (len <= 3)
    small = [frozenset(cl) for cl in cleaned if 1 <= len(cl) <= 3]
    if small:
        kept = []
        for cl in cleaned:
            fset = frozenset(cl)
            if len(cl) > 1 and any(s < fset for s in small if len(s) < len(fset)):
                subsumed += 1
                continue
            kept.append(cl)
        cleaned = kept

    stats = {
        "unsat": False,
        "tautologies": tautologies,
        "exact_dups": exact_dups,
        "subsumed": subsumed,
        "unit_props": unit_props,
        "output_clauses": len(cleaned),
    }
    return (cleaned, stats) if return_stats else cleaned


# =====================================================================
# D20: Compressed torus displacement masks
# =====================================================================


def torus_displacement_masks(rows, cols, *, connections=None):
    """Build compressed relative-displacement neighbor masks for a homogeneous torus or fallback."""
    _check_int(rows, 1, "rows")
    _check_int(cols, 1, "cols")
    n_pes = rows * cols
    disps = sorted({
        (dr % rows, dc % cols)
        for dr, dc in ((0, 1), (0, -1), (1, 0), (-1, 0))
        if (dr % rows, dc % cols) != (0, 0)
    })

    def is_torus_neighbor(pe_u, pe_v):
        ru, cu = divmod(pe_u, cols)
        rv, cv = divmod(pe_v, cols)
        return ((rv - ru) % rows, (cv - cu) % cols) in disp_set

    disp_set = set(disps)

    def torus_neighbors_of(pe):
        r, c = divmod(pe, cols)
        return {((r + dr) % rows) * cols + ((c + dc) % cols) for dr, dc in disps}

    is_homogeneous = True
    if connections is not None:
        if set(connections) != set(range(n_pes)):
            is_homogeneous = False
        else:
            for pe in range(n_pes):
                if set(connections[pe]) != torus_neighbors_of(pe):
                    is_homogeneous = False
                    break

    if not is_homogeneous:
        explicit = {pe: set(nbrs) for pe, nbrs in connections.items()}
        return {
            "mode": "explicit_fallback",
            "rows": rows,
            "cols": cols,
            "displacements": (),
            "mask_bits": 0,
            "neighbors_of": lambda pe: set(explicit[pe]),
            "is_neighbor": lambda u, v: v in explicit.get(u, ()),
            "to_connections": lambda: {pe: set(nbrs) for pe, nbrs in explicit.items()},
        }

    # Bitmask over flattened (dr * cols + dc) displacement table
    mask_bits = 0
    for dr, dc in disps:
        mask_bits |= 1 << (dr * cols + dc)

    return {
        "mode": "torus_displacement",
        "rows": rows,
        "cols": cols,
        "displacements": tuple(disps),
        "mask_bits": mask_bits,
        "neighbors_of": torus_neighbors_of,
        "is_neighbor": is_torus_neighbor,
        "to_connections": lambda: {pe: torus_neighbors_of(pe) for pe in range(n_pes)},
    }


# =====================================================================
# E03 / E04 / E05 / E06 / E09 / E10: Incremental, Assumptions, Warm-Start, Ordering, CDCL, Cores
# =====================================================================


class IncrementalAcrossIISolver:
    """Activation-literal guarded incremental SAT solver across II values (no monotonicity assumption)."""

    def __init__(self, solver_name="g3"):
        self.solver_name = solver_name
        self._solver = Solver(name=solver_name)
        self._next_var = 1
        self.queries = 0

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def close(self):
        if self._solver is not None:
            self._solver.delete()
            self._solver = None

    def solve_ii(self, nodes, edges, connections, II):
        _check_int(II, 1, "II")
        nodes, edges = _checked_graph(nodes, edges)
        connections = _checked_connections(connections)
        self.queries += 1
        if not nodes:
            return {"sat": True, "II": II, "mapping": {}, "pre_sat_unsat": False}

        prob = _build_fixed_ii_cnf(nodes, edges, connections, II)
        if prob["unsat"]:
            return {"sat": False, "II": II, "mapping": None, "pre_sat_unsat": True}

        var_info = prob["var_info"]
        clauses = prob["clauses"]
        max_local = max(
            [max(var_info, default=0)] + [abs(l) for c in clauses for l in c],
            default=0,
        )
        offset = self._next_var - 1
        act = offset + max_local + 1
        self._next_var = act + 1

        for cl in clauses:
            shifted = [l + offset if l > 0 else l - offset for l in cl]
            self._solver.add_clause([-act, *shifted])

        sat = self._solver.solve(assumptions=[act])
        mapping = None
        if sat:
            shifted_model = self._solver.get_model()
            local_model = [
                (l - offset if l > 0 else l + offset)
                for l in shifted_model
                if offset < abs(l) < act
            ]
            mapping = decode_mapping(local_model, var_info, II, prob["horizon"])
            valid, reasons = validate_mapping(nodes, edges, connections, II, mapping)
            if not valid:
                raise AssertionError(f"IncrementalAcrossIISolver invalid mapping: {reasons}")

        # Permanently deactivate this II's guarded clauses before any future II query
        self._solver.add_clause([-act])
        return {"sat": bool(sat), "II": II, "mapping": mapping, "pre_sat_unsat": False}


def solve_with_assumptions(clauses, assumption_groups, *, solver_name="g3"):
    """Solve ``clauses`` under named ``assumption_groups`` and extract UNSAT core groups."""
    clause_list = [list(c) for c in clauses]
    max_var = max((abs(l) for c in clause_list for l in c), default=0)
    for grp_clauses in assumption_groups.values():
        for c in grp_clauses:
            for l in c:
                if abs(l) > max_var:
                    max_var = abs(l)

    next_var = max_var + 1
    group_to_act = {}
    act_to_group = {}
    guarded = list(clause_list)
    for name, grp_clauses in assumption_groups.items():
        act = next_var
        next_var += 1
        group_to_act[name] = act
        act_to_group[act] = name
        for c in grp_clauses:
            guarded.append([-act, *c])

    assumptions = [group_to_act[name] for name in assumption_groups]
    with Solver(name=solver_name, bootstrap_with=guarded) as solver:
        sat = solver.solve(assumptions=assumptions)
        if sat:
            return {
                "sat": True,
                "model": solver.get_model(),
                "unsat_core_groups": [],
                "unsat_core_lits": [],
            }
        core = list(solver.get_core() or ())
        return {
            "sat": False,
            "model": None,
            "unsat_core_groups": [act_to_group[l] for l in core if l in act_to_group],
            "unsat_core_lits": core,
        }


def solve_with_warm_start(clauses, primary_vars, hint_literals, solver_name="cd15"):
    """Soft ``set_phases`` warm start (never hard-fixes variables)."""
    clause_list = [list(c) for c in clauses]
    primary_set = None if primary_vars is None else {abs(v) for v in primary_vars}
    hints = [int(l) for l in hint_literals if l != 0]

    started = perf_counter()
    phase_applied = False
    with Solver(name=solver_name, bootstrap_with=clause_list) as solver:
        if hasattr(solver, "set_phases") and hints:
            try:
                solver.set_phases(hints)
                phase_applied = True
            except (NotImplementedError, AttributeError):
                phase_applied = False
        sat = solver.solve()
        raw_model = solver.get_model() if sat else None
    solve_s = perf_counter() - started
    model = (
        None if raw_model is None else
        (list(raw_model) if primary_set is None else [l for l in raw_model if abs(l) in primary_set])
    )
    return {
        "sat": bool(sat),
        "model": model,
        "phase_applied": phase_applied,
        "solve_s": solve_s,
    }


def solve_with_variable_ordering(nodes, edges, connections, II, order_policy="slack", *, solver_name="g3"):
    """Deterministic primary-variable bijection by slack/degree/domain size with exact witness decode."""
    _check_int(II, 1, "II")
    if order_policy not in ("slack", "degree", "domain_size", "identity"):
        raise ValueError(f"unknown order_policy: {order_policy}")
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)
    if not nodes:
        return {"sat": True, "mapping": {}, "order_policy": order_policy, "node_order": [], "clauses": 0}

    prob = _build_fixed_ii_cnf(nodes, edges, connections, II)
    if prob["unsat"]:
        return {"sat": False, "mapping": None, "order_policy": order_policy, "node_order": list(nodes), "clauses": 0}

    var_info = prob["var_info"]
    placements = build_L(var_info, nodes)
    degree = dict.fromkeys(nodes, 0)
    for u, v, _ in edges:
        degree[u] += 1
        degree[v] += 1
    orig_idx = {u: i for i, u in enumerate(nodes)}

    if order_policy == "identity":
        node_order = list(nodes)
    elif order_policy == "degree":
        node_order = sorted(nodes, key=lambda u: (-degree[u], orig_idx[u]))
    elif order_policy == "domain_size":
        node_order = sorted(nodes, key=lambda u: (len(placements[u]), orig_idx[u]))
    else:  # slack
        node_order = sorted(
            nodes,
            key=lambda u: (len({var_info[l][2:] for l in placements[u]}), -degree[u], orig_idx[u]),
        )

    old_to_new = {}
    new_to_old = {}
    next_id = 1
    for u in node_order:
        for old_v in sorted(placements[u]):
            old_to_new[old_v] = next_id
            new_to_old[next_id] = old_v
            next_id += 1
    for cl in prob["clauses"]:
        for lit in cl:
            av = abs(lit)
            if av not in old_to_new:
                old_to_new[av] = next_id
                new_to_old[next_id] = av
                next_id += 1

    permuted = [
        [old_to_new[abs(l)] if l > 0 else -old_to_new[abs(l)] for l in cl]
        for cl in prob["clauses"]
    ]
    with Solver(name=solver_name, bootstrap_with=permuted) as solver:
        sat = solver.solve()
        if not sat:
            return {
                "sat": False,
                "mapping": None,
                "order_policy": order_policy,
                "node_order": node_order,
                "clauses": len(permuted),
            }
        perm_model = solver.get_model()

    orig_model = [new_to_old[abs(l)] if l > 0 else -new_to_old[abs(l)] for l in perm_model]
    mapping = decode_mapping(orig_model, var_info, II, prob["horizon"])
    valid, reasons = validate_mapping(nodes, edges, connections, II, mapping)
    if not valid:
        raise AssertionError(f"variable-ordered decode invalid: {reasons}")
    return {
        "sat": True,
        "mapping": mapping,
        "order_policy": order_policy,
        "node_order": node_order,
        "clauses": len(permuted),
    }


def solve_with_cdcl_config(clauses, solver_name="g3", stats_only=False):
    """Solve ``clauses`` with CDCL solver and return ``accum_stats`` + runtime."""
    clause_list = [list(c) for c in clauses]
    started = perf_counter()
    with Solver(name=solver_name, bootstrap_with=clause_list) as solver:
        sat = solver.solve()
        solve_s = perf_counter() - started
        stats = dict(solver.accum_stats() or {}) if hasattr(solver, "accum_stats") else {}
        model = None if (stats_only or not sat) else list(solver.get_model())
    return {
        "sat": bool(sat),
        "solver": solver_name,
        "stats": stats,
        "solve_s": solve_s,
        "model": model,
    }


def extract_unsat_core_groups(nodes, edges, connections, II, *, solver_name="g3"):
    """Map UNSAT core back to named ``C1(node)``, ``C2(pe, cycle)``, and ``C3(edge)`` groups."""
    _check_int(II, 1, "II")
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)
    if not nodes:
        return {"sat": True, "core_groups": [], "edge_core": [], "c2_core": [], "c1_core": []}

    domains, horizon, neg_cert = tight_offset_time_domains(nodes, edges, II)
    if domains is None:
        return {
            "sat": False,
            "pre_sat": True,
            "core_groups": [("DIFF_CYCLE", e) for e in neg_cert],
            "edge_core": list(neg_cert),
            "c2_core": [],
            "c1_core": [],
        }

    sparse = build_sparse_placements(nodes, domains, connections, II, horizon)
    var_info = sparse["var_info"]
    placements = sparse["placements"]
    next_var = sparse["next_var"]

    assumption_groups = {}
    for u in nodes:
        c1_cls, next_var = encode_C1({u: placements[u]}, next_var)
        assumption_groups[("C1", u)] = c1_cls

    slots = defaultdict(list)
    for lit, (_, pe, cyc, _) in var_info.items():
        slots[pe, cyc].append(lit)
    for slot, slot_lits in slots.items():
        if len(slot_lits) > 1:
            gen, next_var = iter_amo_clauses(slot_lits, next_var, mode="pairwise")
            assumption_groups[("C2", slot)] = list(gen)

    for edge in edges:
        c3_cls, next_var = encode_edge_specialized_c3(
            placements, var_info, (edge,), connections, II, next_var
        )
        grp_key = ("C3", edge)
        if grp_key in assumption_groups:
            assumption_groups[grp_key].extend(c3_cls)
        else:
            assumption_groups[grp_key] = c3_cls

    res = solve_with_assumptions([], assumption_groups, solver_name=solver_name)
    if res["sat"]:
        mapping = decode_mapping(res["model"], var_info, II, horizon)
        return {
            "sat": True,
            "pre_sat": False,
            "mapping": mapping,
            "core_groups": [],
            "edge_core": [],
            "c2_core": [],
            "c1_core": [],
        }
    core_groups = res["unsat_core_groups"]
    return {
        "sat": False,
        "pre_sat": False,
        "core_groups": core_groups,
        "edge_core": [g[1] for g in core_groups if g[0] == "C3"],
        "c2_core": [g[1] for g in core_groups if g[0] == "C2"],
        "c1_core": [g[1] for g in core_groups if g[0] == "C1"],
    }


# =====================================================================
# F02 / F03 / F05 / F06 / F07: II Search Algorithms
# =====================================================================


def heuristic_upper_bound(nodes, edges, connections, max_ii, *, register_count=None, restarts=4):
    """Compute a validated incumbent upper bound via ``greedy_incumbent_mapper``."""
    res = greedy_incumbent_mapper(
        nodes, edges, connections, register_count=register_count, max_ii=max_ii, restarts=restarts
    )
    if not res["found"]:
        return {"found": False, "ub": None, "mapping": None, "elapsed_s": res["elapsed_s"]}
    valid, reasons = validate_mapping(nodes, edges, connections, res["II"], res["mapping"])
    if not valid:
        raise AssertionError(f"greedy_incumbent_mapper produced invalid witness: {reasons}")
    return {
        "found": True,
        "ub": res["II"],
        "mapping": res["mapping"],
        "register_allocation": res["register_allocation"],
        "elapsed_s": res["elapsed_s"],
    }


def bidirectional_ii_search(
    nodes, edges, connections, min_ii, max_ii, *, register_count=0, solver_name="g3"
):
    """Alternate low-II proof and high-II incumbent search without monotonicity assumptions."""
    _check_int(min_ii, 1, "min_ii")
    _check_int(max_ii, 1, "max_ii")
    lo = min_ii
    hi = max_ii
    best_ub = None
    best_mapping = None
    best_ra = None
    examined = []
    proven_infeasible = set()
    turn_low = True

    while lo <= hi:
        ii = lo if turn_low else hi
        turn_low = not turn_low
        examined.append(ii)
        fixed = solve_fixed_ii_with_ra(
            nodes, edges, connections, ii, register_count,
            solver_name=solver_name, domain_policy="offset", c3_encoding="adaptive", propagation="combined",
        )
        if fixed["status"] == STATUS_PROVEN_FEASIBLE:
            if ii == lo:
                # All min_ii .. lo-1 are proven infeasible -> exact certified minimum
                return {
                    "status": STATUS_PROVEN_FEASIBLE,
                    "minimum_ii": ii,
                    "mapping": fixed["mapping"],
                    "register_allocation": fixed["register_allocation"],
                    "examined_ii": examined,
                    "proven_infeasible": sorted(proven_infeasible),
                }
            best_ub = ii
            best_mapping = fixed["mapping"]
            best_ra = fixed["register_allocation"]
            hi = ii - 1
        elif fixed["status"] == STATUS_PROVEN_INFEASIBLE:
            proven_infeasible.add(ii)
            if ii == lo:
                lo += 1
            else:
                hi -= 1
        else:
            return {
                "status": fixed["status"],
                "minimum_ii": None,
                "best_ub": best_ub,
                "mapping": best_mapping,
                "examined_ii": examined,
                "proven_infeasible": sorted(proven_infeasible),
            }

    if best_ub is not None:
        return {
            "status": STATUS_PROVEN_FEASIBLE,
            "minimum_ii": best_ub,
            "mapping": best_mapping,
            "register_allocation": best_ra,
            "examined_ii": examined,
            "proven_infeasible": sorted(proven_infeasible),
        }
    return {
        "status": STATUS_PROVEN_INFEASIBLE,
        "minimum_ii": None,
        "mapping": None,
        "register_allocation": None,
        "examined_ii": examined,
        "proven_infeasible": sorted(proven_infeasible),
    }


def _solve_ii_timed(nodes, edges, connections, II, register_count, solver_name, budget_s):
    """Solve one II with SAT solver interrupt timer; never marks timeout as UNSAT."""
    if budget_s <= 0:
        return STATUS_TIMEOUT, None
    prob = _build_fixed_ii_cnf(nodes, edges, connections, II)
    if prob["unsat"]:
        return STATUS_PROVEN_INFEASIBLE, None
    with Solver(name=solver_name, bootstrap_with=prob["clauses"]) as solver:
        timer = threading.Timer(budget_s, solver.interrupt)
        timer.start()
        try:
            sat = solver.solve_limited(expect_interrupt=True)
        finally:
            timer.cancel()
        if sat is None:
            return STATUS_TIMEOUT, None
        if sat is False:
            return STATUS_PROVEN_INFEASIBLE, None
        mapping = decode_mapping(solver.get_model(), prob["var_info"], II, prob["horizon"])
        valid, reasons = validate_mapping(nodes, edges, connections, II, mapping)
        if not valid:
            raise AssertionError(f"timed solve produced invalid mapping: {reasons}")
        if register_count == 0:
            # Verify via full RA check to keep M_abstract contract
            fixed = solve_fixed_ii_with_ra(
                nodes, edges, connections, II, register_count,
                solver_name=solver_name, ra_timeout_seconds=max(0.01, budget_s),
                domain_policy="offset", c3_encoding="adaptive", propagation="combined",
            )
            return fixed["status"], fixed["mapping"]
        fixed = solve_fixed_ii_with_ra(
            nodes, edges, connections, II, register_count,
            solver_name=solver_name, ra_timeout_seconds=max(0.01, budget_s),
            domain_policy="offset", c3_encoding="adaptive", propagation="combined",
        )
        return fixed["status"], fixed["mapping"]


def adaptive_timeout_ii_search(
    nodes, edges, connections, lb, ub, total_budget_s, *, register_count=0, solver_name="g3"
):
    """Per-II budget allocator preserving unresolved ``UNKNOWN`` (never skips timed-out II as UNSAT)."""
    _check_int(lb, 1, "lb")
    _check_int(ub, 1, "ub")
    started = perf_counter()
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)

    proven_infeasible = []
    unknown_iis = []
    best_ub = None
    best_mapping = None

    for ii in range(lb, ub + 1):
        elapsed = perf_counter() - started
        remaining = max(0.0, total_budget_s - elapsed)
        rem_count = ub - ii + 1
        slice_s = remaining / rem_count if remaining > 0 else 0.0
        status, mapping = _solve_ii_timed(
            nodes, edges, connections, ii, register_count, solver_name, slice_s
        )
        if status == STATUS_PROVEN_FEASIBLE:
            best_ub = ii
            best_mapping = mapping
            if not unknown_iis:
                return {
                    "status": STATUS_PROVEN_FEASIBLE,
                    "minimum_ii": ii,
                    "best_ub": ii,
                    "mapping": mapping,
                    "proven_infeasible": proven_infeasible,
                    "unknown_iis": unknown_iis,
                    "elapsed_s": perf_counter() - started,
                }
            return {
                "status": STATUS_UNKNOWN,
                "minimum_ii": None,
                "best_ub": best_ub,
                "mapping": best_mapping,
                "proven_infeasible": proven_infeasible,
                "unknown_iis": unknown_iis,
                "elapsed_s": perf_counter() - started,
            }
        if status == STATUS_PROVEN_INFEASIBLE:
            proven_infeasible.append(ii)
        else:
            unknown_iis.append(ii)

    return {
        "status": STATUS_PROVEN_INFEASIBLE if not unknown_iis else STATUS_UNKNOWN,
        "minimum_ii": None,
        "best_ub": best_ub,
        "mapping": best_mapping,
        "proven_infeasible": proven_infeasible,
        "unknown_iis": unknown_iis,
        "elapsed_s": perf_counter() - started,
    }


def anytime_mapping_search(
    nodes, edges, connections, lb, max_ii, budget_s, *, register_count=0, solver_name="g3"
):
    """Anytime search maintaining validated incumbent UB + certified LB timeline."""
    _check_int(lb, 1, "lb")
    _check_int(max_ii, 1, "max_ii")
    started = perf_counter()
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)

    cert_lb, _ = certified_lower_bound(nodes, edges, connections, max_ii)
    cur_lb = max(lb, cert_lb)
    timeline = [{"t": round(perf_counter() - started, 6), "lb": cur_lb, "ub": None, "event": "certified_lb"}]

    best_ub = None
    best_mapping = None

    if cur_lb <= max_ii and (perf_counter() - started) < budget_s:
        heur = heuristic_upper_bound(
            nodes, edges, connections, max_ii, register_count=register_count, restarts=2
        )
        if heur["found"]:
            best_ub = heur["ub"]
            best_mapping = heur["mapping"]
            timeline.append({
                "t": round(perf_counter() - started, 6),
                "lb": cur_lb,
                "ub": best_ub,
                "event": "greedy_ub",
            })
            if best_ub <= cur_lb:
                return {
                    "optimal": True,
                    "lb": cur_lb,
                    "ub": best_ub,
                    "mapping": best_mapping,
                    "timeline": timeline,
                    "elapsed_s": perf_counter() - started,
                }

    upper = best_ub - 1 if best_ub is not None else max_ii
    for ii in range(cur_lb, upper + 1):
        remaining = budget_s - (perf_counter() - started)
        if remaining <= 0:
            break
        status, mapping = _solve_ii_timed(
            nodes, edges, connections, ii, register_count, solver_name, remaining
        )
        if status == STATUS_PROVEN_INFEASIBLE:
            cur_lb = ii + 1
            timeline.append({
                "t": round(perf_counter() - started, 6),
                "lb": cur_lb,
                "ub": best_ub,
                "event": "exact_unsat",
            })
        elif status == STATUS_PROVEN_FEASIBLE:
            best_ub = ii
            best_mapping = mapping
            timeline.append({
                "t": round(perf_counter() - started, 6),
                "lb": cur_lb,
                "ub": best_ub,
                "event": "exact_ub",
            })
            return {
                "optimal": True,
                "lb": ii,
                "ub": ii,
                "mapping": best_mapping,
                "timeline": timeline,
                "elapsed_s": perf_counter() - started,
            }
        else:
            break

    optimal = best_ub is not None and cur_lb >= best_ub
    return {
        "optimal": optimal,
        "lb": cur_lb,
        "ub": best_ub,
        "mapping": best_mapping,
        "timeline": timeline,
        "elapsed_s": perf_counter() - started,
    }


def unsat_driven_ii_search(
    nodes, edges, connections, max_ii, *, register_count=0, solver_name="g3"
):
    """Skip certified-infeasible IIs via ``certified_lower_bound`` and solve from ``lb``."""
    _check_int(max_ii, 1, "max_ii")
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)

    lb, certificates = certified_lower_bound(nodes, edges, connections, max_ii)
    skipped_ii = list(range(1, min(lb, max_ii + 1)))
    if lb > max_ii:
        return {
            "status": STATUS_PROVEN_INFEASIBLE,
            "minimum_ii": None,
            "mapping": None,
            "skipped_ii": skipped_ii,
            "examined_ii": [],
            "certificates": certificates,
        }

    examined = []
    for ii in range(lb, max_ii + 1):
        examined.append(ii)
        fixed = solve_fixed_ii_with_ra(
            nodes, edges, connections, ii, register_count,
            solver_name=solver_name, domain_policy="offset", c3_encoding="adaptive", propagation="combined",
        )
        if fixed["status"] == STATUS_PROVEN_FEASIBLE:
            return {
                "status": STATUS_PROVEN_FEASIBLE,
                "minimum_ii": ii,
                "mapping": fixed["mapping"],
                "register_allocation": fixed["register_allocation"],
                "skipped_ii": skipped_ii,
                "examined_ii": examined,
                "certificates": certificates,
            }
        if fixed["status"] != STATUS_PROVEN_INFEASIBLE:
            return {
                "status": fixed["status"],
                "minimum_ii": None,
                "mapping": None,
                "skipped_ii": skipped_ii,
                "examined_ii": examined,
                "certificates": certificates,
            }

    return {
        "status": STATUS_PROVEN_INFEASIBLE,
        "minimum_ii": None,
        "mapping": None,
        "skipped_ii": skipped_ii,
        "examined_ii": examined,
        "certificates": certificates,
    }

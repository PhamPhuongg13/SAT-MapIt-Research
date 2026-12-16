"""Stage 6 S2 memory-efficient, indexed, factorized, lazy-CEGAR, and streaming encoders."""

from bisect import bisect_left, bisect_right
from collections import defaultdict
from time import perf_counter

from pysat.solvers import Solver

from src.cgra_fixed_ii_verified import (
    LEGACY_DOMAIN_PLACEMENTS,
    decode_mapping,
    sufficient_horizon,
)
from src.cgra_propagation_stage6 import prune_placements
from src.cgra_verified import build_L, inverse_fold
from src.fixed_ii_reference import validate_mapping
from src.minimum_ii_domain import select_time_domain

AMO_MODES = ("pairwise", "sequential", "hybrid")
FACTORIZED_C3_MODES = ("support", "forbidden", "adaptive", "bidirectional")


def iter_amo_clauses(literals, next_var, mode="hybrid", threshold=6):
    """Return ``(clause_generator, updated_next_var)`` for at-most-one over ``literals``."""
    if mode not in AMO_MODES:
        raise ValueError(f"unknown amo_mode: {mode}")
    if threshold < 0:
        raise ValueError("threshold must be non-negative")
    literals = tuple(literals)
    n = len(literals)
    if n <= 1:
        return iter(()), next_var

    if mode == "pairwise" or (mode == "hybrid" and n <= threshold):
        def _pairwise():
            for i in range(n):
                neg_i = -literals[i]
                for j in range(i + 1, n):
                    yield [neg_i, -literals[j]]

        return _pairwise(), next_var

    def _sequential():
        yield [-literals[0], next_var]
        for i in range(1, n - 1):
            s_prev = next_var + i - 1
            s_curr = next_var + i
            xi = literals[i]
            yield [-xi, s_curr]
            yield [-s_prev, s_curr]
            yield [-s_prev, -xi]
        yield [-(next_var + n - 2), -literals[-1]]

    return _sequential(), next_var + n - 1


def _build_pe_time_index(placements, var_info, II):
    """Index active placement literals by ``(node, pe)`` sorted by unfolded time."""
    if II <= 0:
        raise ValueError("II must be positive")
    grouped = defaultdict(list)
    times = {}
    for lits in placements.values():
        for lit in lits:
            node, pe, cycle, iteration = var_info[lit]
            time = cycle - (iteration + 1) * II
            times[lit] = time
            grouped[node, pe].append((time, lit))

    index = {}
    for key, entries in grouped.items():
        entries.sort()
        index[key] = ([t for t, _ in entries], [lit for _, lit in entries])
    return index, times


def _iter_source_compatible_dests(
    source, dest_node, distance, pe_u, time_u, index, connections, II
):
    """Yield ``(dest, delay, link)`` for one ``source`` literal via D10 time-window bisect."""
    low = time_u + 1 - distance * II
    high = time_u + (1 - distance) * II

    # link == 1: same PE (independent of self-loop representation in connections)
    cand_times, cand_lits = index.get((dest_node, pe_u), ((), ()))
    if cand_times:
        start = bisect_left(cand_times, low)
        end = bisect_right(cand_times, high)
        for idx in range(start, end):
            yield cand_lits[idx], cand_times[idx] + distance * II - time_u, 1

    # link == 2: strict neighbor PEs
    for pe_v in connections.get(pe_u, ()):
        if pe_v == pe_u:
            continue
        cand_times, cand_lits = index.get((dest_node, pe_v), ((), ()))
        if not cand_times:
            continue
        start = bisect_left(cand_times, low)
        end = bisect_right(cand_times, high)
        for idx in range(start, end):
            yield cand_lits[idx], cand_times[idx] + distance * II - time_u, 2


def indexed_compatible_supports(placements, var_info, edges, connections, II):
    """Enumerate compatible ``(source -> [(dest, delay, link), ...])`` per edge using D10."""
    index, times = _build_pe_time_index(placements, var_info, II)
    result = {}
    for edge in edges:
        if edge in result:
            continue
        source_node, dest_node, distance = edge
        edge_supports = {}
        for source in placements[source_node]:
            pe_u = var_info[source][1]
            edge_supports[source] = list(
                _iter_source_compatible_dests(
                    source, dest_node, distance, pe_u, times[source],
                    index, connections, II,
                )
            )
        result[edge] = edge_supports
    return result


def _build_writers_by_slot(placements, var_info):
    """Map ``(pe, cycle) -> tuple[int, ...]`` for active placement literals."""
    slots = defaultdict(list)
    for lits in placements.values():
        for lit in lits:
            _, pe, cycle, _ = var_info[lit]
            slots[pe, cycle].append(lit)
    return {slot: tuple(lits) for slot, lits in slots.items()}


def _iter_c3_pairwise_and_collect_preservation(
    placements, var_info, edges, connections, II, mode, *, emit_preservation, stats=None,
    compatibility_index=None,
):
    """Stream pairwise timing/topology C3 clauses via D10, optionally yielding preservation checks."""
    if mode not in FACTORIZED_C3_MODES:
        raise ValueError(f"unknown c3_mode: {mode}")
    index, times = _build_pe_time_index(placements, var_info, II)
    live_masks = compatibility_index.domain_masks(placements) if compatibility_index is not None else None

    def compatible(source, dest_node, distance, pe_u):
        if compatibility_index is None:
            return _iter_source_compatible_dests(
                source, dest_node, distance, pe_u, times[source], index, connections, II,
            )
        return compatibility_index.compatible_destinations(
            source, dest_node, distance, live_masks[dest_node],
        )
    support_edges = 0
    forbidden_edges = 0

    for source_node, dest_node, distance in edges:
        sources = placements[source_node]
        destinations = placements[dest_node]
        num_dests = len(destinations)
        reverse = {dest: [] for dest in destinations} if mode == "bidirectional" else None

        if mode in ("support", "bidirectional"):
            support_edges += 1
            for source in sources:
                pe_u = var_info[source][1]
                cycle_u = var_info[source][2]
                allowed = []
                for dest, delay, link in compatible(source, dest_node, distance, pe_u):
                    allowed.append(dest)
                    if reverse is not None:
                        reverse[dest].append(source)
                    if emit_preservation and link == 2 and delay > 1:
                        yield ("pres", source, dest, pe_u, cycle_u, delay)
                yield ("clause", [-source, *allowed])
            if reverse is not None:
                for dest, rev_sources in reverse.items():
                    yield ("clause", [-dest, *rev_sources])
            continue

        if mode == "forbidden":
            forbidden_edges += 1
            for source in sources:
                pe_u = var_info[source][1]
                cycle_u = var_info[source][2]
                allowed_set = set()
                for dest, delay, link in compatible(source, dest_node, distance, pe_u):
                    allowed_set.add(dest)
                    if emit_preservation and link == 2 and delay > 1:
                        yield ("pres", source, dest, pe_u, cycle_u, delay)
                for dest in destinations:
                    if dest not in allowed_set:
                        yield ("clause", [-source] if source == dest else [-source, -dest])
            continue

        # adaptive: evaluate per-edge support vs forbidden sizes
        supports = {}
        total_allowed = 0
        for source in sources:
            pe_u = var_info[source][1]
            cycle_u = var_info[source][2]
            allowed = []
            for dest, delay, link in compatible(source, dest_node, distance, pe_u):
                allowed.append(dest)
                if emit_preservation and link == 2 and delay > 1:
                    yield ("pres", source, dest, pe_u, cycle_u, delay)
            supports[source] = allowed
            total_allowed += len(allowed)

        support_count = len(supports)
        forbidden_count = support_count * num_dests - total_allowed
        support_size = (support_count, support_count + total_allowed)
        forbidden_size = (forbidden_count, 2 * forbidden_count)
        if support_size < forbidden_size:
            support_edges += 1
            for source, allowed in supports.items():
                yield ("clause", [-source, *allowed])
        else:
            forbidden_edges += 1
            for source, allowed in supports.items():
                allowed_set = set(allowed)
                for dest in destinations:
                    if dest not in allowed_set:
                        yield ("clause", [-source] if source == dest else [-source, -dest])

    if stats is not None:
        stats["support_edges"] = support_edges
        stats["forbidden_edges"] = forbidden_edges


def iter_factorized_c3_clauses(
    placements, var_info, edges, connections, II, next_var, mode="adaptive", *, stats=None,
    compatibility_index=None,
):
    """Stream D14 shared-occupancy + D10/D21 C3 clauses; return updated ``next_var``."""
    writers_by_slot = _build_writers_by_slot(placements, var_info) if II > 1 else {}
    occ_vars = {}
    pairwise_clauses = 0
    preservation_clauses = 0
    occ_def_clauses = 0
    emit_preservation = II > 1

    edge_stats = {}
    for item in _iter_c3_pairwise_and_collect_preservation(
        placements, var_info, edges, connections, II, mode,
        emit_preservation=emit_preservation, stats=edge_stats,
        compatibility_index=compatibility_index,
    ):
        if item[0] == "clause":
            pairwise_clauses += 1
            yield item[1]
            continue

        _, source, dest, pe_u, cycle_u, delay = item
        for step in range(1, delay):
            slot = (pe_u, (cycle_u + step) % II)
            writers = writers_by_slot.get(slot)
            if not writers:
                continue
            if len(writers) == 1:
                preservation_clauses += 1
                yield [-source, -dest, -writers[0]]
                continue
            occ = occ_vars.get(slot)
            if occ is None:
                occ = next_var
                next_var += 1
                occ_vars[slot] = occ
                for writer in writers:
                    occ_def_clauses += 1
                    yield [-writer, occ]
            preservation_clauses += 1
            yield [-source, -dest, -occ]

    if stats is not None:
        stats["next_var"] = next_var
        stats["occ_vars"] = len(occ_vars)
        stats["occ_def_clauses"] = occ_def_clauses
        stats["pairwise_clauses"] = pairwise_clauses
        stats["preservation_clauses"] = preservation_clauses
        stats.update(edge_stats)
    return next_var


def _iter_c1_stream(placements, next_var, amo_mode, amo_threshold, stats):
    """Stream C1 (exactly-one per node) clauses and record ``next_var`` in ``stats``."""
    count = 0
    for node_lits in placements.values():
        count += 1
        yield list(node_lits)
        amo_gen, next_var = iter_amo_clauses(
            node_lits, next_var, mode=amo_mode, threshold=amo_threshold
        )
        for clause in amo_gen:
            count += 1
            yield clause
    stats["next_var"] = next_var
    stats["c1_clauses"] = count


def _iter_c2_stream(placements, var_info, next_var, amo_mode, amo_threshold, stats, *, skip_slots=()):
    """Stream C2 (at-most-one per ``(pe, cycle)`` across distinct nodes) clauses."""
    slots = defaultdict(list)
    for _, node_lits in placements.items():
        for lit in node_lits:
            _, pe, cycle, _ = var_info[lit]
            slots[pe, cycle].append(lit)

    count = 0
    for slot_lits in slots.values():
        if (var_info[slot_lits[0]][1], var_info[slot_lits[0]][2]) in skip_slots:
            continue
        # Nodes are iterated in order; first != last node guarantees >= 2 distinct nodes.
        if len(slot_lits) < 2 or var_info[slot_lits[0]][0] == var_info[slot_lits[-1]][0]:
            continue
        if amo_mode == "pairwise" or (amo_mode == "hybrid" and len(slot_lits) <= amo_threshold):
            n = len(slot_lits)
            for i in range(n):
                li = slot_lits[i]
                node_i = var_info[li][0]
                for j in range(i + 1, n):
                    lj = slot_lits[j]
                    if var_info[lj][0] != node_i:
                        count += 1
                        yield [-li, -lj]
        else:
            amo_gen, next_var = iter_amo_clauses(
                slot_lits, next_var, mode=amo_mode, threshold=amo_threshold
            )
            for clause in amo_gen:
                count += 1
                yield clause
    stats["next_var"] = next_var
    stats["c2_clauses"] = count


def _extract_chosen_literals(model, placements):
    """Return ``{node: chosen_literal}`` from a PySAT model."""
    positive = {lit for lit in model if lit > 0}
    chosen = {}
    for node, lits in placements.items():
        selected = [lit for lit in lits if lit in positive]
        if len(selected) != 1:
            raise ValueError(f"model did not select exactly one literal for node {node}")
        chosen[node] = selected[0]
    return chosen


def _find_preservation_conflicts(chosen, var_info, edges, II):
    """Return unique exact violated clauses for the selected placement."""
    return [list(cut) for cut in dict.fromkeys(
        cut for _, _, cut in _iter_preservation_violations(chosen, var_info, edges, II)
    )]


def _iter_preservation_violations(chosen, var_info, edges, II):
    if II <= 1:
        return
    by_pe = defaultdict(list)
    for node, lit in chosen.items():
        _, pe, cycle, _ = var_info[lit]
        by_pe[pe].append((node, cycle, lit))

    for src_node, dst_node, distance in edges:
        src = chosen[src_node]
        dst = chosen[dst_node]
        _, pe_u, c_u, it_u = var_info[src]
        _, pe_v, c_v, it_v = var_info[dst]
        if pe_u == pe_v:
            continue
        delay = (it_u - it_v + distance) * II + c_v - c_u
        if delay <= 1:
            continue
        protected = {(c_u + step) % II for step in range(1, delay)}
        for w_node, c_w, w_lit in by_pe[pe_u]:
            if w_node not in (src_node, dst_node) and c_w in protected:
                yield (src_node, dst_node, distance), src, (-src, -dst, -w_lit)


def solve_lazy_c3_cegar(
    placements,
    var_info,
    edges,
    connections,
    II,
    *,
    solver_name="g3",
    amo_mode="hybrid",
    c3_mode="adaptive",
    amo_threshold=6,
    c2_amo_mode=None,
    c2_amo_threshold=None,
    horizon=None,
):
    """Solve fixed-II mapping via D17+I08 lazy C3 preservation CEGAR.

    Returns ``(sat, mapping_or_none, stats)``.
    """
    if II <= 0:
        raise ValueError("II must be positive")
    nodes = tuple(placements)
    edges = tuple(edges)
    c2_mode = amo_mode if c2_amo_mode is None else c2_amo_mode
    c2_thresh = amo_threshold if c2_amo_threshold is None else c2_amo_threshold

    next_var = max(var_info, default=0) + 1
    total_clauses = 0
    total_literals = 0
    c1_stats = {}
    c2_stats = {}
    c3_stats = {}

    encode_start = perf_counter()
    with Solver(name=solver_name) as solver:
        for clause in _iter_c1_stream(placements, next_var, amo_mode, amo_threshold, c1_stats):
            solver.add_clause(clause)
            total_clauses += 1
            total_literals += len(clause)
        next_var = c1_stats["next_var"]

        for clause in _iter_c2_stream(
            placements, var_info, next_var, c2_mode, c2_thresh, c2_stats
        ):
            solver.add_clause(clause)
            total_clauses += 1
            total_literals += len(clause)
        next_var = c2_stats["next_var"]

        c3_pairwise = 0
        for item in _iter_c3_pairwise_and_collect_preservation(
            placements, var_info, edges, connections, II, c3_mode,
            emit_preservation=False, stats=c3_stats,
        ):
            clause = item[1]
            solver.add_clause(clause)
            total_clauses += 1
            total_literals += len(clause)
            c3_pairwise += 1

        encode_s = perf_counter() - encode_start

        iterations = 0
        cuts_added = 0
        solve_s = 0.0
        while True:
            iterations += 1
            t0 = perf_counter()
            sat = solver.solve()
            solve_s += perf_counter() - t0
            if sat is not True:
                stats = {
                    "iterations": iterations,
                    "cuts_added": cuts_added,
                    "clauses": total_clauses,
                    "literals": total_literals,
                    "c1_clauses": c1_stats["c1_clauses"],
                    "c2_clauses": c2_stats["c2_clauses"],
                    "c3_pairwise_clauses": c3_pairwise,
                    "next_var": next_var,
                    "encode_s": encode_s,
                    "solve_s": solve_s,
                }
                return (False if sat is False else None), None, stats

            chosen = _extract_chosen_literals(solver.get_model(), placements)
            conflicts = _find_preservation_conflicts(chosen, var_info, edges, II)
            if not conflicts:
                effective_h = 0 if horizon is None else horizon
                mapping = {
                    node: (
                        var_info[lit][1],
                        inverse_fold(var_info[lit][2], var_info[lit][3], II, effective_h),
                    )
                    for node, lit in chosen.items()
                }
                valid, reasons = validate_mapping(nodes, edges, connections, II, mapping)
                if not valid:
                    raise AssertionError(f"CEGAR witness failed oracle validation: {reasons}")
                stats = {
                    "iterations": iterations,
                    "cuts_added": cuts_added,
                    "clauses": total_clauses,
                    "literals": total_literals,
                    "c1_clauses": c1_stats["c1_clauses"],
                    "c2_clauses": c2_stats["c2_clauses"],
                    "c3_pairwise_clauses": c3_pairwise,
                    "next_var": next_var,
                    "encode_s": encode_s,
                    "solve_s": solve_s,
                }
                return True, mapping, stats

            for cut in conflicts:
                solver.add_clause(cut)
                total_clauses += 1
                total_literals += len(cut)
                cuts_added += 1


def extract_structural_features(placements, var_info, edges, connections, II):
    """Compute structural features used by K10 without building CNF clauses."""
    total_placements = sum(len(lits) for lits in placements.values())
    max_c1 = max((len(lits) for lits in placements.values()), default=0)

    slot_counts = defaultdict(int)
    for lits in placements.values():
        for lit in lits:
            _, pe, cycle, _ = var_info[lit]
            slot_counts[pe, cycle] += 1
    max_c2 = max(slot_counts.values(), default=0)
    max_group_size = max(max_c1, max_c2)

    estimated_pairs = sum(
        len(placements[src]) * len(placements[dst]) for src, dst, _ in edges
    )
    if II <= 1 or not slot_counts:
        estimated_preservation = 0
    else:
        num_pes = max(1, len(connections))
        avg_writers = total_placements / max(1, num_pes * II)
        # Approximate cross-PE compatible density: 1/II timing match * avg_deg/num_pes * (II-1)/2 avg steps
        avg_deg = sum(len(set(nbrs) - {pe}) for pe, nbrs in connections.items()) / num_pes
        cross_fraction = avg_deg / num_pes
        estimated_preservation = int(
            estimated_pairs * (cross_fraction / II) * ((II - 1) / 2.0) * avg_writers
        )

    return {
        "total_placements": total_placements,
        "max_group_size": max_group_size,
        "estimated_pairs": estimated_pairs,
        "estimated_preservation": estimated_preservation,
    }


def select_encoder_policy(
    total_placements_or_placements,
    max_group_size_or_var_info=None,
    estimated_pairs_or_edges=None,
    estimated_preservation_or_connections=None,
    II=None,
):
    """K10 rule-based selector returning ``(amo_mode, c3_mode, use_lazy, use_streaming)``.

    Accepts either scalar structural features ``(total_placements, max_group_size,
    estimated_pairs, estimated_preservation)`` or problem structures
    ``(placements, var_info, edges, connections, II)``.
    """
    if isinstance(total_placements_or_placements, dict):
        features = extract_structural_features(
            total_placements_or_placements,
            max_group_size_or_var_info,
            estimated_pairs_or_edges,
            estimated_preservation_or_connections,
            II,
        )
    else:
        features = {
            "total_placements": total_placements_or_placements,
            "max_group_size": max_group_size_or_var_info,
            "estimated_pairs": estimated_pairs_or_edges,
            "estimated_preservation": estimated_preservation_or_connections,
        }

    max_group = features["max_group_size"]
    total_placements = features["total_placements"]
    estimated_pairs = features["estimated_pairs"]
    estimated_preservation = features["estimated_preservation"]

    amo_mode = "pairwise" if max_group <= 6 else "hybrid"
    c3_mode = "adaptive"
    use_lazy = estimated_preservation >= 5_000_000
    use_streaming = total_placements > 64 or estimated_pairs > 512
    return amo_mode, c3_mode, use_lazy, use_streaming


def stream_solve_fixed_ii(
    nodes,
    edges,
    connections,
    II,
    *,
    solver_name="g3",
    domain_policy="offset",
    propagation="none",
    amo_mode="auto",
    amo_threshold=6,
    c2_amo_mode=None,
    c2_amo_threshold=None,
    c3_mode="auto",
    use_lazy="auto",
    use_streaming="auto",
):
    """Solve fixed-II mapping via K01+K02+K03 streaming and K10 policy selection."""
    nodes = tuple(nodes)
    edges = tuple(edges)
    legacy_horizon = sufficient_horizon(nodes, edges, II)
    selected_domain, domains, horizon = select_time_domain(
        nodes, edges, II, len(nodes) * len(connections), legacy_horizon,
        LEGACY_DOMAIN_PLACEMENTS, domain_policy,
    )
    if domains is None:
        domains = {node: (0, horizon) for node in nodes}

    var_info = {}
    for node in nodes:
        start, stop = domains[node]
        for pe in connections:
            for time in range(start, stop):
                var_info[len(var_info) + 1] = (
                    node, pe, (time - horizon) % II, (horizon - 1 - time) // II,
                )
    del domains

    placements = build_L(var_info, nodes)
    pruning_counts = None
    if propagation != "none":
        var_info, pruning_counts = prune_placements(
            placements, var_info, edges, connections, II, propagation
        )
        placements = build_L(var_info, nodes)

    features = extract_structural_features(placements, var_info, edges, connections, II)
    rec_amo, rec_c3, rec_lazy, rec_stream = select_encoder_policy(
        features["total_placements"],
        features["max_group_size"],
        features["estimated_pairs"],
        features["estimated_preservation"],
    )
    resolved_amo = rec_amo if amo_mode == "auto" else amo_mode
    resolved_c2_amo = resolved_amo if c2_amo_mode is None else c2_amo_mode
    resolved_c2_thresh = amo_threshold if c2_amo_threshold is None else c2_amo_threshold
    resolved_c3 = rec_c3 if c3_mode == "auto" else c3_mode
    resolved_lazy = rec_lazy if use_lazy == "auto" else bool(use_lazy)
    resolved_stream = rec_stream if use_streaming == "auto" else bool(use_streaming)

    policy = {
        "amo_mode": resolved_amo,
        "c2_amo_mode": resolved_c2_amo,
        "c3_mode": resolved_c3,
        "use_lazy": resolved_lazy,
        "use_streaming": resolved_stream,
        "features": features,
    }

    if resolved_lazy:
        sat, mapping, cegar_stats = solve_lazy_c3_cegar(
            placements, var_info, edges, connections, II,
            solver_name=solver_name,
            amo_mode=resolved_amo,
            c3_mode=resolved_c3,
            amo_threshold=amo_threshold,
            c2_amo_mode=resolved_c2_amo,
            c2_amo_threshold=resolved_c2_thresh,
            horizon=horizon,
        )
        result = {
            "sat": sat,
            "mapping": mapping,
            "domain": selected_domain,
            "horizon": horizon,
            "primary_vars": len(var_info),
            "policy": policy,
            **cegar_stats,
        }
        if pruning_counts is not None:
            result["pruning_counts"] = pruning_counts
        return result

    next_var = max(var_info, default=0) + 1
    total_clauses = 0
    total_literals = 0
    c1_stats = {}
    c2_stats = {}
    c3_stats = {}

    encode_start = perf_counter()
    with Solver(name=solver_name) as solver:
        def _emit(clause_iter):
            nonlocal total_clauses, total_literals
            if resolved_stream:
                for clause in clause_iter:
                    solver.add_clause(clause)
                    total_clauses += 1
                    total_literals += len(clause)
            else:
                batch = list(clause_iter)
                for clause in batch:
                    solver.add_clause(clause)
                    total_clauses += 1
                    total_literals += len(clause)
                del batch

        _emit(_iter_c1_stream(placements, next_var, resolved_amo, amo_threshold, c1_stats))
        next_var = c1_stats["next_var"]

        _emit(
            _iter_c2_stream(
                placements, var_info, next_var,
                resolved_c2_amo, resolved_c2_thresh, c2_stats,
            )
        )
        next_var = c2_stats["next_var"]

        _emit(
            iter_factorized_c3_clauses(
                placements, var_info, edges, connections, II, next_var,
                mode=resolved_c3, stats=c3_stats,
            )
        )
        next_var = c3_stats["next_var"]

        # K03: release phase-local placement lists before solving
        del placements
        encode_s = perf_counter() - encode_start

        solve_start = perf_counter()
        sat = solver.solve()
        solve_s = perf_counter() - solve_start
        mapping = decode_mapping(solver.get_model(), var_info, II, horizon) if sat else None

    if sat:
        valid, reasons = validate_mapping(nodes, edges, connections, II, mapping)
        if not valid:
            raise AssertionError(f"SAT decoder produced an invalid mapping: {reasons}")

    result = {
        "sat": sat,
        "mapping": mapping,
        "domain": selected_domain,
        "horizon": horizon,
        "primary_vars": len(var_info),
        "next_var": next_var,
        "clauses": total_clauses,
        "literals": total_literals,
        "c1_clauses": c1_stats["c1_clauses"],
        "c2_clauses": c2_stats["c2_clauses"],
        "c3_clauses": (
            c3_stats["pairwise_clauses"]
            + c3_stats["occ_def_clauses"]
            + c3_stats["preservation_clauses"]
        ),
        "occ_vars": c3_stats["occ_vars"],
        "occ_def_clauses": c3_stats["occ_def_clauses"],
        "pairwise_clauses": c3_stats["pairwise_clauses"],
        "preservation_clauses": c3_stats["preservation_clauses"],
        "encode_s": encode_s,
        "solve_s": solve_s,
        "policy": policy,
    }
    if pruning_counts is not None:
        result["pruning_counts"] = pruning_counts
    return result

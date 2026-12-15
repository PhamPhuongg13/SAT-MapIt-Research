"""Stage 6 S3 search, backend, preprocessing, localized RA cuts, and hybrid bounds."""

from collections import defaultdict, deque
from random import Random
from time import perf_counter

from pysat.solvers import NoSuchSolverError, Solver
from pysolvers import error as SatBackendError

from src.cgra_domain_stage6 import (
    build_sparse_placements,
    certified_lower_bound,
    symmetry_anchor_candidates,
    tight_offset_time_domains,
)
from src.cgra_encoding_stage6 import (
    FACTORIZED_C3_MODES,
    iter_amo_clauses,
    iter_factorized_c3_clauses,
    select_encoder_policy,
)
from src.cgra_fixed_ii_verified import (
    LEGACY_DOMAIN_PLACEMENTS,
    build_fixed_ii_problem,
    decode_mapping,
    sufficient_horizon,
)
from src.cgra_min_ii_verified import (
    SEARCH_LIMIT_REACHED,
    _check_int,
    _checked_connections,
    _checked_graph,
    build_blocking_clause,
    compute_mii,
    get_selected_literals,
)
from src.cgra_propagation_stage6 import PROPAGATION_MODES, prune_placements
from src.cgra_verified import build_L, inverse_fold
from src.fixed_ii_reference import validate_mapping
from src.minimum_ii_domain import build_offset_problem, select_time_domain
from src.register_allocator_verified import (
    STATUS_CONSERVATIVE_REJECT,
    STATUS_PROVEN_FEASIBLE,
    STATUS_PROVEN_INFEASIBLE,
    STATUS_TIMEOUT,
    STATUS_UNKNOWN,
    STATUS_UNSUPPORTED,
    need_register,
    register_allocation,
)

PYSAT_BACKENDS = (
    "g3", "g4", "cd15", "cd19", "cadical153", "cadical195", "m22", "lgl", "mc"
)


# ==================================================
# 1. E01: PySAT backend probing & solving
# ==================================================


def available_pysat_solvers(candidates=PYSAT_BACKENDS):
    """Return PySAT solver names that instantiate and solve cleanly."""
    available = []
    for name in candidates:
        try:
            with Solver(name=name, bootstrap_with=[[1]]) as solver:
                if solver.solve() is True:
                    available.append(name)
        except (NoSuchSolverError, SatBackendError, ImportError, RuntimeError, ValueError):
            continue
    return available


def solve_with_backend(clauses, primary_vars, solver_name):
    """Solve ``clauses`` with ``solver_name`` and project model onto ``primary_vars``."""
    clause_list = [list(clause) for clause in clauses]
    primary_set = None if primary_vars is None else {abs(v) for v in primary_vars}
    started = perf_counter()
    with Solver(name=solver_name, bootstrap_with=clause_list) as solver:
        sat = solver.solve()
        solve_s = perf_counter() - started
        raw_model = solver.get_model() if sat is True else None
        stats = {}
        if hasattr(solver, "accum_stats"):
            try:
                stats = dict(solver.accum_stats() or {})
            except (NotImplementedError, AttributeError, SatBackendError):
                stats = {}
    if raw_model is None:
        model = None
    elif primary_set is None:
        model = list(raw_model)
    else:
        model = [lit for lit in raw_model if abs(lit) in primary_set]
    return {
        "sat": sat,
        "model": model,
        "solve_s": solve_s,
        "stats": stats,
    }


# ==================================================
# 2. E13: Sound bounded CNF preprocessing
# ==================================================


def preprocess_cnf_bounded(clauses, primary_vars, max_rounds=5):
    """Sound bounded CNF simplification preserving all primary-variable projections.

    Step A: Remove tautologies and deduplicate literals within each clause.
    Step B: Iteratively propagate unit clauses up to ``max_rounds``.
    Step C: Eliminate pure literals ONLY on auxiliary variables (not in ``primary_vars``).
    """
    _check_int(max_rounds, 0, "max_rounds")
    primary_set = {abs(v) for v in primary_vars}
    raw_clauses = [list(c) for c in clauses]
    input_count = len(raw_clauses)

    # Step A: tautology removal and intra-clause deduplication
    cleaned = []
    tautologies_removed = 0
    duplicates_removed = 0
    for clause in raw_clauses:
        if not clause:
            return [[]], [], {
                "unsat": True,
                "rounds": 0,
                "tautologies_removed": tautologies_removed,
                "duplicates_removed": duplicates_removed,
                "units_propagated": 0,
                "pure_aux_eliminated": 0,
                "input_clauses": input_count,
                "output_clauses": 1,
            }
        seen = set()
        dedup = []
        tautology = False
        for lit in clause:
            if -lit in seen:
                tautology = True
                break
            if lit not in seen:
                seen.add(lit)
                dedup.append(lit)
        if tautology:
            tautologies_removed += 1
            continue
        duplicates_removed += len(clause) - len(dedup)
        cleaned.append(dedup)

    # Step B: bounded unit propagation
    forced_units = []
    assigned = {}
    rounds = 0
    for _ in range(max_rounds):
        new_units = {}
        for clause in cleaned:
            if len(clause) != 1:
                continue
            lit = clause[0]
            var = abs(lit)
            prev = assigned.get(var)
            curr = new_units.get(var)
            if (prev is not None and prev != lit) or (curr is not None and curr != lit):
                return [[]], forced_units, {
                    "unsat": True,
                    "rounds": rounds + 1,
                    "tautologies_removed": tautologies_removed,
                    "duplicates_removed": duplicates_removed,
                    "units_propagated": len(forced_units),
                    "pure_aux_eliminated": 0,
                    "input_clauses": input_count,
                    "output_clauses": 1,
                }
            if prev is None and curr is None:
                new_units[var] = lit

        if not new_units:
            break
        rounds += 1
        assigned.update(new_units)
        forced_units.extend(new_units.values())
        unit_set = set(new_units.values())
        neg_unit_set = {-lit for lit in unit_set}

        next_clauses = []
        for clause in cleaned:
            if any(lit in unit_set for lit in clause):
                continue
            reduced = [lit for lit in clause if lit not in neg_unit_set]
            if not reduced:
                return [[]], forced_units, {
                    "unsat": True,
                    "rounds": rounds,
                    "tautologies_removed": tautologies_removed,
                    "duplicates_removed": duplicates_removed,
                    "units_propagated": len(forced_units),
                    "pure_aux_eliminated": 0,
                    "input_clauses": input_count,
                    "output_clauses": 1,
                }
            next_clauses.append(reduced)
        cleaned = next_clauses

    # Step C: pure literal elimination ONLY on auxiliary variables
    pure_aux_eliminated = 0
    while True:
        polarity_mask = {}
        for clause in cleaned:
            for lit in clause:
                var = abs(lit)
                bit = 1 if lit > 0 else 2
                polarity_mask[var] = polarity_mask.get(var, 0) | bit
        pure_lits = {
            var if mask == 1 else -var
            for var, mask in polarity_mask.items()
            if var not in primary_set and mask in (1, 2)
        }
        if not pure_lits:
            break
        pure_aux_eliminated += len(pure_lits)
        cleaned = [clause for clause in cleaned if not any(lit in pure_lits for lit in clause)]

    return cleaned, forced_units, {
        "unsat": False,
        "rounds": rounds,
        "tautologies_removed": tautologies_removed,
        "duplicates_removed": duplicates_removed,
        "units_propagated": len(forced_units),
        "pure_aux_eliminated": pure_aux_eliminated,
        "input_clauses": input_count,
        "output_clauses": len(cleaned),
    }


# ==================================================
# 3. G04 + G05: Localized RA conflict extraction & lazy cuts
# ==================================================


def _resolve_mapping_literals(mapping, var_info, II, horizon=None):
    """Recover ``{node: literal}`` for an absolute or folded mapping."""
    if not mapping:
        return {}
    sample = next(iter(mapping.values()))
    reverse = {info: lit for lit, info in var_info.items()}

    if len(sample) == 3:
        resolved = {}
        for node, (pe, cycle, iteration) in mapping.items():
            lit = reverse.get((node, pe, cycle, iteration))
            if lit is None:
                raise ValueError(f"literal not found in var_info for {(node, pe, cycle, iteration)}")
            resolved[node] = lit
        return resolved

    def match_horizon(cand_h):
        out = {}
        for node, (pe, abs_time) in mapping.items():
            cycle = (abs_time - cand_h) % II
            iteration = (cand_h - 1 - abs_time) // II
            lit = reverse.get((node, pe, cycle, iteration))
            if lit is None:
                return None
            out[node] = lit
        return out

    if horizon is not None:
        matched = match_horizon(horizon)
        if matched is None:
            raise ValueError("mapping does not match var_info at given horizon")
        return matched

    by_node_pe = defaultdict(list)
    for lit, (node, pe, cycle, iteration) in var_info.items():
        by_node_pe[node, pe].append((cycle - (iteration + 1) * II, lit))

    anchor_node = min(mapping, key=lambda n: len(by_node_pe.get((n, mapping[n][0]), ())))
    anchor_pe, anchor_time = mapping[anchor_node]
    max_time = max(t for _, t in mapping.values())
    cand_horizons = [anchor_time - rel for rel, _ in by_node_pe.get((anchor_node, anchor_pe), ())]
    cand_horizons.sort(key=lambda h: (h < max_time + 1, h))
    matches = []
    seen_horizons = set()
    for cand_h in cand_horizons:
        if cand_h in seen_horizons:
            continue
        seen_horizons.add(cand_h)
        matched = match_horizon(cand_h)
        if matched is not None:
            matches.append((cand_h, matched))
    if not matches:
        raise ValueError("could not resolve mapping literals from var_info")
    if len(matches) > 1:
        raise ValueError(
            f"ambiguous mapping literals across candidate horizons {[h for h, _ in matches]}; pass explicit horizon"
        )
    return matches[0][1]


def extract_ra_conflict_clause(
    mapping,
    var_info,
    edges,
    II,
    allocation_result,
    *,
    selected_literals=None,
    horizon=None,
):
    """Extract a sound localized RA blocking clause for ``allocation_result``.

    Returns ``None`` if ``allocation_result`` is NOT ``STATUS_PROVEN_INFEASIBLE``.
    Otherwise isolates the IR producers, their same-PE IR consumers, and all
    intervening writers on the failing PE ``pe*``, falling back to the full
    mapping blocking clause if no smaller subset can be isolated.
    """
    if (
        not allocation_result
        or allocation_result.get("status") != STATUS_PROVEN_INFEASIBLE
        or allocation_result.get("proven_infeasible") is not True
    ):
        return None

    if selected_literals is not None:
        node_to_lit = {}
        for lit in selected_literals:
            node = var_info[lit][0]
            if node in node_to_lit:
                raise ValueError(f"duplicate literal for node {node} in selected_literals")
            node_to_lit[node] = lit
        if set(mapping) != set(node_to_lit):
            raise ValueError("mapping keys must match selected_literals nodes")
        full_clause = build_blocking_clause(selected_literals)
    else:
        node_to_lit = _resolve_mapping_literals(mapping, var_info, II, horizon=horizon)
        full_clause = build_blocking_clause([node_to_lit[n] for n in node_to_lit])
    if not node_to_lit:
        raise ValueError("cannot extract RA conflict clause from empty mapping")

    if allocation_result.get("model") != "M_abstract":
        return full_clause

    failed_pe = allocation_result.get("failed_pe")
    live_ranges = allocation_result.get("live_ranges") or {}
    kernel = allocation_result.get("kernel") or {}
    if failed_pe is None or failed_pe not in live_ranges or not live_ranges[failed_pe]:
        return full_clause

    ir_producers = set(live_ranges[failed_pe])
    # Map modulo cycle -> writer node on failed_pe
    pe_writers = {}
    for cyc, pe_map in kernel.items():
        if failed_pe in pe_map:
            pe_writers[cyc] = pe_map[failed_pe]

    conflict_nodes = set(ir_producers)
    for u, v, distance in edges:
        if u not in ir_producers:
            continue
        lit_u = node_to_lit[u]
        lit_v = node_to_lit[v]
        _, pe_u, c_u, it_u = var_info[lit_u]
        _, pe_v, c_v, it_v = var_info[lit_v]
        if pe_u != failed_pe or pe_v != failed_pe:
            continue
        delta = (it_u - it_v + distance) * II + c_v - c_u
        if not (1 <= delta <= II):
            continue
        if not need_register(kernel, failed_pe, c_u, delta, II):
            continue
        conflict_nodes.add(v)
        for step in range(1, delta):
            intervening_cyc = (c_u + step) % II
            writer = pe_writers.get(intervening_cyc)
            if writer is not None:
                conflict_nodes.add(writer)

    if not conflict_nodes or len(conflict_nodes) >= len(node_to_lit):
        return full_clause

    ordered_nodes = [n for n in node_to_lit if n in conflict_nodes]
    return [-node_to_lit[n] for n in ordered_nodes]


def _build_fixed_ii_cnf(
    nodes,
    edges,
    connections,
    II,
    *,
    domain_policy="tight",
    c3_encoding="adaptive",
    propagation="combined",
    amo_mode="auto",
):
    """Build Stage 6 S1+S2 (or legacy/v1) CNF problem for fixed ``II``."""
    if not nodes:
        return {
            "unsat": False,
            "failure_reason": None,
            "horizon": 0,
            "var_info": {},
            "clauses": [],
            "domain": domain_policy,
            "pruning_counts": None,
            "policy": None,
        }

    if domain_policy in ("v1", "legacy"):
        legacy_horizon = sufficient_horizon(nodes, edges, II)
        selected, domains, horizon = select_time_domain(
            nodes, edges, II, len(nodes) * len(connections), legacy_horizon,
            LEGACY_DOMAIN_PLACEMENTS, domain_policy,
        )
        c3_mode = "v1" if c3_encoding in ("v1", "adaptive") else c3_encoding
        if selected == "legacy":
            prob = build_fixed_ii_problem(
                nodes, edges, connections, II, c3_encoding=c3_mode, propagation=propagation,
            )
        else:
            prob = build_offset_problem(
                nodes, edges, connections, II, domains, horizon,
                c3_encoding=c3_mode, propagation=propagation,
            )
        return {
            "unsat": False,
            "failure_reason": None,
            "horizon": prob["horizon"],
            "var_info": prob["var_info"],
            "clauses": prob["clauses"],
            "domain": selected,
            "pruning_counts": prob.get("pruning_counts"),
            "policy": None,
        }

    # S1: tight difference-constraint domains + sparse placements + symmetry + combined propagation
    domains, horizon, _ = tight_offset_time_domains(nodes, edges, II)
    if domains is None:
        return {
            "unsat": True,
            "failure_reason": "DIFFERENCE_NEGATIVE_CYCLE",
            "horizon": 0,
            "var_info": {},
            "clauses": [],
            "domain": "tight",
            "pruning_counts": None,
            "policy": None,
        }

    sparse = build_sparse_placements(nodes, domains, connections, II, horizon)
    var_info = sparse["var_info"]
    placements = sparse["placements"]
    var_info, anchor = symmetry_anchor_candidates(placements, var_info, nodes, edges, connections)
    if anchor is not None:
        placements = build_L(var_info, nodes)

    pruning_counts = None
    if propagation != "none":
        var_info, pruning_counts = prune_placements(
            placements, var_info, edges, connections, II, propagation,
        )
        placements = build_L(var_info, nodes)

    if any(not placements[node] for node in nodes):
        return {
            "unsat": True,
            "failure_reason": "PROPAGATION_EMPTY_DOMAIN",
            "horizon": horizon,
            "var_info": var_info,
            "clauses": [],
            "domain": "tight",
            "pruning_counts": pruning_counts,
            "policy": None,
        }

    surviving_slots = {(info[1], info[2]) for info in var_info.values()}
    if len(surviving_slots) < len(nodes):
        return {
            "unsat": True,
            "failure_reason": "INSUFFICIENT_SURVIVING_SLOTS",
            "horizon": horizon,
            "var_info": var_info,
            "clauses": [],
            "domain": "tight",
            "pruning_counts": pruning_counts,
            "policy": None,
        }

    # S2: K10 policy + hybrid AMO + factorized D14/D10 C3
    rec_amo, rec_c3, _, _ = select_encoder_policy(placements, var_info, edges, connections, II)
    resolved_amo = rec_amo if amo_mode == "auto" else amo_mode
    resolved_c3 = rec_c3 if c3_encoding in ("auto", "v1") else c3_encoding
    if resolved_c3 not in FACTORIZED_C3_MODES:
        raise ValueError(f"unknown c3_encoding: {c3_encoding}")

    next_var = max(var_info, default=0) + 1
    clauses = []

    # C1
    for node_lits in placements.values():
        clauses.append(list(node_lits))
        amo_gen, next_var = iter_amo_clauses(node_lits, next_var, mode=resolved_amo, threshold=6)
        clauses.extend(amo_gen)

    # C2
    slots = defaultdict(list)
    for node_lits in placements.values():
        for lit in node_lits:
            _, pe, cycle, _ = var_info[lit]
            slots[pe, cycle].append(lit)
    for slot_lits in slots.values():
        if len(slot_lits) >= 2 and var_info[slot_lits[0]][0] != var_info[slot_lits[-1]][0]:
            amo_gen, next_var = iter_amo_clauses(slot_lits, next_var, mode=resolved_amo, threshold=6)
            clauses.extend(amo_gen)

    # C3
    c3_stats = {}
    clauses.extend(
        iter_factorized_c3_clauses(
            placements, var_info, edges, connections, II, next_var,
            mode=resolved_c3, stats=c3_stats,
        )
    )

    return {
        "unsat": False,
        "failure_reason": None,
        "horizon": horizon,
        "var_info": var_info,
        "clauses": clauses,
        "domain": "tight",
        "pruning_counts": pruning_counts,
        "policy": {"amo_mode": resolved_amo, "c3_mode": resolved_c3},
    }


def _evaluate_sat_model(model, var_info, nodes, edges, connections, II, horizon, register_count,
                        ra_timeout_seconds):
    """Decode SAT model, validate mapping, and run verified register allocation."""
    selected = get_selected_literals(model, var_info, nodes)
    mapping = decode_mapping(selected, var_info, II, horizon)
    valid, reasons = validate_mapping(nodes, edges, connections, II, mapping)
    if not valid:
        raise AssertionError(f"SAT decoder produced an invalid mapping: {reasons}")

    folded_mapping = {}
    for lit in selected:
        node, pe, cycle, iteration = var_info[lit]
        folded_mapping[node] = (pe, cycle, iteration)

    started = perf_counter()
    allocation = register_allocation(
        folded_mapping, edges, II, register_count, nodes=nodes,
        connections=connections, timeout_seconds=ra_timeout_seconds,
    )
    ra_s = perf_counter() - started
    return selected, mapping, folded_mapping, allocation, ra_s


def solve_fixed_ii_lazy_ra_cuts(
    nodes,
    edges,
    connections,
    II,
    register_count,
    *,
    solver_name="g3",
    ra_timeout_seconds=None,
    domain_policy="tight",
    c3_encoding="adaptive",
    propagation="combined",
    amo_mode="auto",
    use_localized_cuts=True,
    preprocess=False,
    conflict_cut=None,
    extra_clauses=None,
):
    """Decide one ``II`` via incremental SAT and localized RA conflict cuts (G04+G05)."""
    start = perf_counter()
    _check_int(II, 1, "II")
    _check_int(register_count, 0, "register_count")
    if propagation not in PROPAGATION_MODES:
        raise ValueError("unknown propagation")
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)

    result = {
        "status": STATUS_UNKNOWN,
        "II": II,
        "horizon": None,
        "mapping": None,
        "folded_mapping": None,
        "register_allocation": None,
        "sat_calls": 0,
        "proven_ra_failures": 0,
        "extra_clauses": 0,
        "mappings_tested": 0,
        "mappings_blocked": 0,
        "localized_cuts": 0,
        "full_cuts": 0,
        "cut_sizes": [],
        "sat_time_seconds": 0.0,
        "ra_time_seconds": 0.0,
        "failure_reason": None,
        "domain": domain_policy,
    }

    try:
        problem = _build_fixed_ii_cnf(
            nodes, edges, connections, II,
            domain_policy=domain_policy,
            c3_encoding=c3_encoding,
            propagation=propagation,
            amo_mode=amo_mode,
        )
        result["horizon"] = problem["horizon"]
        result["domain"] = problem["domain"]
        if problem["pruning_counts"] is not None:
            result["pruning_counts"] = problem["pruning_counts"]

        if problem["unsat"]:
            result.update(
                status=STATUS_PROVEN_INFEASIBLE,
                failure_reason=problem["failure_reason"],
            )
            result["total_time_seconds"] = perf_counter() - start
            return result

        var_info = problem["var_info"]
        horizon = problem["horizon"]
        clauses = problem["clauses"]
        if extra_clauses is not None:
            added = list(extra_clauses(var_info, edges, II))
            clauses = clauses + added
            result["extra_clauses"] = len(added)
        if preprocess and clauses:
            reduced, forced_units, prep_stats = preprocess_cnf_bounded(
                clauses, var_info.keys(),
            )
            result["preprocess_stats"] = prep_stats
            if prep_stats["unsat"]:
                result.update(
                    status=STATUS_PROVEN_INFEASIBLE,
                    failure_reason="PREPROCESS_UNSAT",
                )
                result["total_time_seconds"] = perf_counter() - start
                return result
            primary_units = [[u] for u in forced_units if abs(u) in var_info]
            clauses = reduced + primary_units

        with Solver(name=solver_name, bootstrap_with=clauses) as solver:
            while True:
                t0 = perf_counter()
                result["sat_calls"] += 1
                sat = solver.solve()
                result["sat_time_seconds"] += perf_counter() - t0
                if sat is False:
                    result.update(
                        status=STATUS_PROVEN_INFEASIBLE,
                        failure_reason="FIXED_II_EXHAUSTED",
                    )
                    break
                if sat is not True:
                    result["failure_reason"] = "SAT_UNRESOLVED"
                    break

                selected, mapping, folded_mapping, allocation, ra_s = _evaluate_sat_model(
                    solver.get_model(), var_info, nodes, edges, connections,
                    II, horizon, register_count, ra_timeout_seconds,
                )
                result["ra_time_seconds"] += ra_s
                result["mappings_tested"] += 1

                status = allocation.get("status")
                if allocation.get("model") != "M_abstract":
                    result["failure_reason"] = "RA_MODEL_UNVERIFIED"
                    break
                if status == STATUS_PROVEN_FEASIBLE and allocation.get("proven_feasible") is True:
                    result.update(
                        status=status,
                        mapping=mapping,
                        folded_mapping=folded_mapping,
                        register_allocation=allocation,
                    )
                    break
                if status == STATUS_PROVEN_INFEASIBLE and allocation.get("proven_infeasible") is True:
                    result["proven_ra_failures"] += 1
                    if conflict_cut is not None:
                        cut = conflict_cut(mapping, var_info, edges, II, allocation, selected)
                    elif use_localized_cuts:
                        cut = extract_ra_conflict_clause(
                            mapping, var_info, edges, II, allocation,
                            selected_literals=selected, horizon=horizon,
                        )
                    else:
                        cut = build_blocking_clause(selected)
                    if cut is None:
                        result["failure_reason"] = "RA_UNRESOLVED"
                        break
                    solver.add_clause(cut)
                    result["mappings_blocked"] += 1
                    result["cut_sizes"].append(len(cut))
                    if len(cut) < len(selected):
                        result["localized_cuts"] += 1
                    else:
                        result["full_cuts"] += 1
                    continue

                if status in (STATUS_TIMEOUT, STATUS_UNKNOWN, STATUS_UNSUPPORTED,
                              STATUS_CONSERVATIVE_REJECT):
                    result["status"] = status
                result["failure_reason"] = allocation.get("failure_reason") or "RA_UNRESOLVED"
                break

    except NoSuchSolverError as error:
        result.update(status=STATUS_UNSUPPORTED, failure_reason=f"SAT_BACKEND: {error}")
    except SatBackendError as error:
        result.update(status=STATUS_UNKNOWN, failure_reason=f"SAT_BACKEND: {error}")
    except (MemoryError, OverflowError, RecursionError) as error:
        result.update(status=STATUS_UNKNOWN, failure_reason=f"RESOURCE_LIMIT: {type(error).__name__}")

    result["total_time_seconds"] = perf_counter() - start
    return result


# ==================================================
# 4. E02: Incremental vs Rebuild comparison at fixed II
# ==================================================


def solve_same_ii_incremental_vs_rebuild(
    nodes,
    edges,
    connections,
    II,
    register_count,
    *,
    solver_name="g3",
    ra_timeout_seconds=None,
    domain_policy="tight",
    c3_encoding="adaptive",
    propagation="combined",
    use_localized_cuts=True,
):
    """Compare persistent incremental PySAT vs fresh rebuild per RA cut at fixed ``II``."""
    _check_int(II, 1, "II")
    _check_int(register_count, 0, "register_count")
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)

    problem = _build_fixed_ii_cnf(
        nodes, edges, connections, II,
        domain_policy=domain_policy,
        c3_encoding=c3_encoding,
        propagation=propagation,
    )
    if problem["unsat"]:
        trivial = {
            "status": STATUS_PROVEN_INFEASIBLE,
            "mapping": None,
            "calls": 0,
            "cuts_added": 0,
            "load_s": 0.0,
            "solve_s": 0.0,
            "ra_s": 0.0,
            "total_s": 0.0,
        }
        return {
            "II": II,
            "status": STATUS_PROVEN_INFEASIBLE,
            "identical_outcome": True,
            "incremental": dict(trivial),
            "rebuild": dict(trivial),
        }

    base_clauses = problem["clauses"]
    var_info = problem["var_info"]
    horizon = problem["horizon"]

    def _next_cut(selected, mapping, allocation):
        if use_localized_cuts:
            return extract_ra_conflict_clause(
                mapping, var_info, edges, II, allocation,
                selected_literals=selected, horizon=horizon,
            )
        return build_blocking_clause(selected)

    def _run_incremental():
        t_total = perf_counter()
        calls = 0
        cuts_added = 0
        solve_s = 0.0
        ra_s = 0.0
        t_load = perf_counter()
        with Solver(name=solver_name, bootstrap_with=base_clauses) as solver:
            load_s = perf_counter() - t_load
            status = STATUS_UNKNOWN
            mapping = None
            while True:
                calls += 1
                t0 = perf_counter()
                sat = solver.solve()
                solve_s += perf_counter() - t0
                if sat is False:
                    status = STATUS_PROVEN_INFEASIBLE
                    break
                if sat is not True:
                    status = STATUS_UNKNOWN
                    break
                selected, cand_map, _, allocation, dt_ra = _evaluate_sat_model(
                    solver.get_model(), var_info, nodes, edges, connections,
                    II, horizon, register_count, ra_timeout_seconds,
                )
                ra_s += dt_ra
                ra_status = allocation.get("status")
                if ra_status == STATUS_PROVEN_FEASIBLE and allocation.get("proven_feasible") is True:
                    status = STATUS_PROVEN_FEASIBLE
                    mapping = cand_map
                    break
                if ra_status == STATUS_PROVEN_INFEASIBLE and allocation.get("proven_infeasible") is True:
                    cut = _next_cut(selected, cand_map, allocation)
                    if cut is None:
                        status = STATUS_UNKNOWN
                        break
                    t_add = perf_counter()
                    solver.add_clause(cut)
                    load_s += perf_counter() - t_add
                    cuts_added += 1
                    continue
                status = ra_status if ra_status in (
                    STATUS_TIMEOUT, STATUS_UNKNOWN, STATUS_UNSUPPORTED, STATUS_CONSERVATIVE_REJECT
                ) else STATUS_UNKNOWN
                break
        return {
            "status": status,
            "mapping": mapping,
            "calls": calls,
            "cuts_added": cuts_added,
            "load_s": load_s,
            "solve_s": solve_s,
            "ra_s": ra_s,
            "total_s": perf_counter() - t_total,
        }

    def _run_rebuild():
        t_total = perf_counter()
        calls = 0
        cuts = []
        load_s = 0.0
        solve_s = 0.0
        ra_s = 0.0
        status = STATUS_UNKNOWN
        mapping = None
        while True:
            calls += 1
            t_load = perf_counter()
            with Solver(name=solver_name, bootstrap_with=base_clauses) as solver:
                for cut in cuts:
                    solver.add_clause(cut)
                load_s += perf_counter() - t_load
                t0 = perf_counter()
                sat = solver.solve()
                solve_s += perf_counter() - t0
                model = solver.get_model() if sat is True else None
            if sat is False:
                status = STATUS_PROVEN_INFEASIBLE
                break
            if sat is not True:
                status = STATUS_UNKNOWN
                break
            selected, cand_map, _, allocation, dt_ra = _evaluate_sat_model(
                model, var_info, nodes, edges, connections,
                II, horizon, register_count, ra_timeout_seconds,
            )
            ra_s += dt_ra
            ra_status = allocation.get("status")
            if ra_status == STATUS_PROVEN_FEASIBLE and allocation.get("proven_feasible") is True:
                status = STATUS_PROVEN_FEASIBLE
                mapping = cand_map
                break
            if ra_status == STATUS_PROVEN_INFEASIBLE and allocation.get("proven_infeasible") is True:
                cut = _next_cut(selected, cand_map, allocation)
                if cut is None:
                    status = STATUS_UNKNOWN
                    break
                cuts.append(cut)
                continue
            status = ra_status if ra_status in (
                STATUS_TIMEOUT, STATUS_UNKNOWN, STATUS_UNSUPPORTED, STATUS_CONSERVATIVE_REJECT
            ) else STATUS_UNKNOWN
            break
        return {
            "status": status,
            "mapping": mapping,
            "calls": calls,
            "cuts_added": len(cuts),
            "load_s": load_s,
            "solve_s": solve_s,
            "ra_s": ra_s,
            "total_s": perf_counter() - t_total,
        }

    inc = _run_incremental()
    reb = _run_rebuild()
    return {
        "II": II,
        "status": inc["status"],
        "identical_outcome": inc["status"] == reb["status"],
        "incremental": inc,
        "rebuild": reb,
    }


# ==================================================
# 5. F09 + J12 + F08: BoundGapTracker, greedy incumbent, hybrid min-II
# ==================================================


class BoundGapTracker:
    """Track anytime ``(elapsed_s, lb, ub, event)`` bounds enforcing ``lb <= ub``."""

    def __init__(self, lb=1, ub=None):
        _check_int(lb, 1, "lb")
        if ub is not None:
            _check_int(ub, 1, "ub")
            if lb > ub:
                raise ValueError(f"Bound inversion: lb={lb} > ub={ub}")
        self._start = perf_counter()
        self.lb = lb
        self.ub = ub
        self.history = []

    def record(self, lb=None, ub=None, event="update"):
        new_lb = self.lb if lb is None else lb
        new_ub = self.ub if ub is None else ub
        _check_int(new_lb, 1, "lb")
        if new_ub is not None:
            _check_int(new_ub, 1, "ub")
            if new_lb > new_ub:
                raise ValueError(f"Bound inversion: lb={new_lb} > ub={new_ub}")
        self.lb = new_lb
        self.ub = new_ub
        entry = (perf_counter() - self._start, self.lb, self.ub, event)
        self.history.append(entry)
        return entry

    @property
    def gap(self):
        return None if self.ub is None else self.ub - self.lb

    @property
    def relative_gap(self):
        if self.ub is None or self.ub == 0:
            return None
        return (self.ub - self.lb) / self.ub

    @property
    def is_closed(self):
        return self.ub is not None and self.lb == self.ub


def _greedy_try_ii(
    nodes, edges, connections, II, register_count, restarts,
    out_adj, in_adj, self_loops, attempts_ref,
):
    """Attempt deterministic greedy + bounded-backtrack mapping at fixed ``II``."""
    if not nodes:
        ra = None
        if register_count is not None:
            ra = register_allocation(
                {}, edges, II, register_count, nodes=nodes,
                connections=connections, iteration_convention="absolute",
            )
            if ra.get("status") != STATUS_PROVEN_FEASIBLE or ra.get("proven_feasible") is not True:
                return None, None
        return {}, ra

    for u in nodes:
        for d in self_loops[u]:
            if not (1 <= d * II <= II):
                return None, None

    domains, horizon, _ = tight_offset_time_domains(nodes, edges, II)
    if domains is None:
        return None, None

    sparse = build_sparse_placements(nodes, domains, connections, II, horizon)
    var_info, _ = symmetry_anchor_candidates(
        sparse["placements"], sparse["var_info"], nodes, edges, connections,
    )
    placements = build_L(var_info, nodes)
    var_info, _ = prune_placements(placements, var_info, edges, connections, II, "combined")
    placements = build_L(var_info, nodes)
    if any(not placements[u] for u in nodes):
        return None, None

    cands = {}
    for u in nodes:
        pts = sorted(
            {
                (var_info[lit][1], inverse_fold(var_info[lit][2], var_info[lit][3], II, horizon))
                for lit in placements[u]
            },
            key=lambda pt: (pt[1], pt[0]),
        )
        cands[u] = pts

    idx_map = {u: i for i, u in enumerate(nodes)}
    order = sorted(
        nodes,
        key=lambda u: (
            len(cands[u]),
            len(domains[u]),
            -(len(out_adj[u]) + len(in_adj[u])),
            idx_map[u],
        ),
    )
    max_steps = max(200, 40 * len(nodes))
    pe_deg = {pe: len(nbrs) for pe, nbrs in connections.items()}

    for restart in range(restarts):
        rng = Random(20261215 + II * 101 + restart)
        assigned = {}
        occupied = {}  # (pe, t % II) -> node
        steps = 0

        def is_compatible(u, pe_u, t_u):
            slot = (pe_u, t_u % II)
            if slot in occupied:
                return False

            for v, d in out_adj[u]:
                if v not in assigned:
                    continue
                pe_v, t_v = assigned[v]
                delay = t_v + d * II - t_u
                if not (1 <= delay <= II):
                    return False
                if pe_u != pe_v and pe_v not in connections[pe_u]:
                    return False
                if pe_u != pe_v and delay > 1:
                    for w, (pe_w, t_w) in assigned.items():
                        if w != v and pe_w == pe_u and 1 <= (t_w - t_u) % II < delay:
                            return False
                elif register_count == 0 and pe_u == pe_v and delay > 1:
                    for w, (pe_w, t_w) in assigned.items():
                        if w != v and pe_w == pe_u and 1 <= (t_w - t_u) % II < delay:
                            return False

            for v, d in in_adj[u]:
                if v not in assigned:
                    continue
                pe_v, t_v = assigned[v]
                delay = t_u + d * II - t_v
                if not (1 <= delay <= II):
                    return False
                if pe_v != pe_u and pe_u not in connections[pe_v]:
                    return False
                if pe_v != pe_u and delay > 1:
                    for w, (pe_w, t_w) in assigned.items():
                        if w != v and pe_w == pe_v and 1 <= (t_w - t_v) % II < delay:
                            return False
                elif register_count == 0 and pe_v == pe_u and delay > 1:
                    for w, (pe_w, t_w) in assigned.items():
                        if w != v and pe_w == pe_v and 1 <= (t_w - t_v) % II < delay:
                            return False

            # Check if placing u on pe_u clobbers any already-assigned cross-PE (or R=0 same-PE) edge
            for a, (pe_a, t_a) in assigned.items():
                if pe_a != pe_u:
                    continue
                for b, d in out_adj[a]:
                    if b == u or b not in assigned:
                        continue
                    pe_b, t_b = assigned[b]
                    delay = t_b + d * II - t_a
                    if delay <= 1:
                        continue
                    if (pe_b != pe_a or register_count == 0) and 1 <= (t_u - t_a) % II < delay:
                        return False
            return True

        def ordered_choices(u):
            pe_counts = defaultdict(int)
            for pe_a, _ in assigned.values():
                pe_counts[pe_a] += 1
            pool = [pt for pt in cands[u] if is_compatible(u, pt[0], pt[1])]
            if restart == 0:
                pool.sort(key=lambda pt: (pe_counts[pt[0]], pt[1], pt[0]))
            elif restart == 1:
                pool.sort(key=lambda pt: (-pe_counts[pt[0]], pt[1], pt[0]))
            elif restart == 2:
                pool.sort(key=lambda pt: (pt[1], -pe_deg[pt[0]], pt[0]))
            else:
                rng.shuffle(pool)
            return pool

        def search(depth):
            nonlocal steps
            if steps >= max_steps:
                return None
            if depth == len(order):
                attempts_ref[0] += 1
                cand_map = dict(assigned)
                valid, _ = validate_mapping(nodes, edges, connections, II, cand_map)
                if not valid:
                    return None
                if register_count is None:
                    return cand_map, None
                ra = register_allocation(
                    cand_map, edges, II, register_count, nodes=nodes,
                    connections=connections, iteration_convention="absolute",
                )
                if ra.get("status") == STATUS_PROVEN_FEASIBLE and ra.get("proven_feasible") is True:
                    return cand_map, ra
                return None

            u = order[depth]
            for pe_u, t_u in ordered_choices(u):
                steps += 1
                if steps > max_steps:
                    return None
                assigned[u] = (pe_u, t_u)
                occupied[pe_u, t_u % II] = u
                found = search(depth + 1)
                if found is not None:
                    return found
                del occupied[pe_u, t_u % II]
                del assigned[u]
            return None

        hit = search(0)
        if hit is not None:
            return hit

    return None, None


def greedy_incumbent_mapper(
    nodes,
    edges,
    connections,
    register_count=None,
    max_ii=12,
    restarts=4,
    *,
    min_ii=None,
):
    """Search ``mII..max_ii`` for a validated feasible incumbent; never claims UNSAT."""
    started = perf_counter()
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)
    _check_int(max_ii, 1, "max_ii")
    _check_int(restarts, 1, "restarts")
    if register_count is not None:
        _check_int(register_count, 0, "register_count")

    mii = compute_mii(nodes, edges, len(connections))
    start_ii = mii if min_ii is None else max(mii, min_ii)
    out_adj = {u: [] for u in nodes}
    in_adj = {u: [] for u in nodes}
    self_loops = {u: [] for u in nodes}
    for u, v, d in edges:
        if u == v:
            self_loops[u].append(d)
        else:
            out_adj[u].append((v, d))
            in_adj[v].append((u, d))

    examined_ii = []
    attempts = [0]
    for ii in range(start_ii, max_ii + 1):
        examined_ii.append(ii)
        mapping, ra = _greedy_try_ii(
            nodes, edges, connections, ii, register_count, restarts,
            out_adj, in_adj, self_loops, attempts,
        )
        if mapping is not None:
            return {
                "found": True,
                "status": STATUS_PROVEN_FEASIBLE,
                "II": ii,
                "mapping": mapping,
                "register_allocation": ra,
                "mII": mii,
                "examined_ii": examined_ii,
                "attempts": attempts[0],
                "elapsed_s": perf_counter() - started,
            }

    return {
        "found": False,
        "status": STATUS_UNKNOWN,
        "II": None,
        "mapping": None,
        "register_allocation": None,
        "mII": mii,
        "examined_ii": examined_ii,
        "attempts": attempts[0],
        "elapsed_s": perf_counter() - started,
    }


def _fold_absolute_mapping(mapping, II, horizon):
    return {
        node: (pe, (abs_t - horizon) % II, (horizon - 1 - abs_t) // II)
        for node, (pe, abs_t) in mapping.items()
    }


def solve_hybrid_min_ii(
    nodes,
    edges,
    connections,
    register_count,
    *,
    max_II=None,
    greedy_max_ii=12,
    greedy_restarts=4,
    solver_name="g3",
    ra_timeout_seconds=None,
    domain_policy="tight",
    c3_encoding="adaptive",
    propagation="combined",
    use_localized_cuts=True,
    preprocess=False,
):
    """F08 hybrid solver: certified LB -> J12 greedy UB -> exact S1+S2+G05 search over [LB..UB-1]."""
    start = perf_counter()
    _check_int(register_count, 0, "register_count")
    if max_II is not None:
        _check_int(max_II, 1, "max_II")
    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)

    mii = compute_mii(nodes, edges, len(connections))
    lb, lb_certs = certified_lower_bound(nodes, edges, connections, max_II)
    tracker = BoundGapTracker(lb=max(1, lb), ub=None)
    tracker.record(lb=max(1, lb), ub=None, event="certified_lb")

    result = {
        "status": SEARCH_LIMIT_REACHED,
        "minimum_ii": None,
        "mapping": None,
        "folded_mapping": None,
        "register_allocation": None,
        "mII": mii,
        "certified_lb": lb,
        "incumbent_ii": None,
        "max_II": max_II,
        "examined_ii": [],
        "per_ii_results": {},
        "mappings_tested": 0,
        "mappings_blocked": 0,
        "sat_time_seconds": 0.0,
        "ra_time_seconds": 0.0,
        "failure_reason": "BOUNDED_RANGE_EXHAUSTED",
        "gap_tracker": tracker,
        "lb_certificates": lb_certs,
        "greedy_result": None,
    }

    if max_II is not None and lb > max_II:
        result["total_time_seconds"] = perf_counter() - start
        return result

    g_cap = greedy_max_ii if max_II is None else min(greedy_max_ii, max_II)
    greedy_res = None
    ub = None
    incumbent_mapping = None
    incumbent_ra = None
    if g_cap >= lb and greedy_restarts >= 1:
        greedy_res = greedy_incumbent_mapper(
            nodes, edges, connections, register_count=register_count,
            max_ii=g_cap, restarts=greedy_restarts, min_ii=lb,
        )
        result["greedy_result"] = greedy_res
        if greedy_res["found"]:
            ub = greedy_res["II"]
            incumbent_mapping = greedy_res["mapping"]
            incumbent_ra = greedy_res["register_allocation"]
            result["incumbent_ii"] = ub
            tracker.record(lb=lb, ub=ub, event="greedy_incumbent")

    if ub is not None and lb == ub:
        horizon = sufficient_horizon(nodes, edges, ub)
        result.update(
            status=STATUS_PROVEN_FEASIBLE,
            minimum_ii=ub,
            mapping=incumbent_mapping,
            folded_mapping=_fold_absolute_mapping(incumbent_mapping, ub, horizon),
            register_allocation=incumbent_ra,
            failure_reason=None,
        )
        tracker.record(lb=ub, ub=ub, event="lb_equals_ub")
        result["total_time_seconds"] = perf_counter() - start
        return result

    exact_limit = (ub - 1) if ub is not None else max_II
    II = lb
    while exact_limit is None or II <= exact_limit:
        fixed = solve_fixed_ii_lazy_ra_cuts(
            nodes, edges, connections, II, register_count,
            solver_name=solver_name,
            ra_timeout_seconds=ra_timeout_seconds,
            domain_policy=domain_policy,
            c3_encoding=c3_encoding,
            propagation=propagation,
            use_localized_cuts=use_localized_cuts,
            preprocess=preprocess,
        )
        result["examined_ii"].append(II)
        result["per_ii_results"][II] = fixed
        for key in ("mappings_tested", "mappings_blocked", "sat_time_seconds", "ra_time_seconds"):
            result[key] += fixed[key]

        if fixed["status"] == STATUS_PROVEN_INFEASIBLE:
            next_lb = II + 1
            tracker.record(lb=next_lb, ub=ub, event=f"ii_{II}_infeasible")
            II += 1
            continue

        if fixed["status"] == STATUS_PROVEN_FEASIBLE:
            tracker.record(lb=II, ub=II, event=f"ii_{II}_optimal")
            result.update(
                status=STATUS_PROVEN_FEASIBLE,
                minimum_ii=II,
                mapping=fixed["mapping"],
                folded_mapping=fixed["folded_mapping"],
                register_allocation=fixed["register_allocation"],
                failure_reason=None,
            )
            result["total_time_seconds"] = perf_counter() - start
            return result

        # Unresolved SAT/RA at II: preserve incumbent if available, cannot certify optimality
        result.update(
            status=fixed["status"],
            failure_reason=fixed["failure_reason"],
        )
        if incumbent_mapping is not None:
            horizon = sufficient_horizon(nodes, edges, ub)
            result.update(
                mapping=incumbent_mapping,
                folded_mapping=_fold_absolute_mapping(incumbent_mapping, ub, horizon),
                register_allocation=incumbent_ra,
            )
        result["total_time_seconds"] = perf_counter() - start
        return result

    if ub is not None:
        # All II in [lb .. ub - 1] were proven infeasible, so ub is certified optimal!
        horizon = sufficient_horizon(nodes, edges, ub)
        tracker.record(lb=ub, ub=ub, event="incumbent_certified_optimal")
        result.update(
            status=STATUS_PROVEN_FEASIBLE,
            minimum_ii=ub,
            mapping=incumbent_mapping,
            folded_mapping=_fold_absolute_mapping(incumbent_mapping, ub, horizon),
            register_allocation=incumbent_ra,
            failure_reason=None,
        )

    result["total_time_seconds"] = perf_counter() - start
    return result

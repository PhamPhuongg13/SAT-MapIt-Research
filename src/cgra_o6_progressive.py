"""O6-aware progressive preservation refinement for the V3 exact minimum-II search."""

from bisect import bisect_left
from collections import Counter, defaultdict
from itertools import count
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
    _build_pe_time_index,
    _build_writers_by_slot,
    _extract_chosen_literals,
    _iter_c1_stream,
    _iter_c2_stream,
    _iter_preservation_violations,
)
from src.cgra_fixed_ii_verified import decode_mapping
from src.cgra_min_ii_verified import (
    SEARCH_LIMIT_REACHED,
    _check_int,
    _checked_connections,
    _checked_graph,
    compute_mii,
)
from src.cgra_propagation_stage6 import prune_placements
from src.cgra_search_stage6 import extract_ra_conflict_clause
from src.cgra_v3_research import (
    extract_certified_ra_core_cut,
    hall_matching_resource_check,
)
from src.cgra_verified import build_L
from src.fixed_ii_reference import validate_mapping
from src.register_allocator_verified import (
    STATUS_PROVEN_FEASIBLE,
    STATUS_PROVEN_INFEASIBLE,
    STATUS_TIMEOUT,
    STATUS_UNKNOWN,
    STATUS_UNSUPPORTED,
    register_allocation,
)

BASE_VARIANTS = ("O4", "O5")
POLICIES = ("producer", "producer_pe", "edge", "conflict_budget")
GROUP_LEVELS = ("producer", "producer_pe", "edge")

_UNSET = object()
_DEFAULT_ESCALATION_ROUNDS = 5
_DEFAULT_ESCALATION_CUTS = 100
_DEFAULT_ESCALATION_SAT_CONFLICTS = 1000


class ProgressiveO6Encoder:
    """Compact C3 encoder (O4 or O5 base) with lazy O6 threshold preservation."""

    def __init__(
        self,
        placements,
        var_info,
        edges,
        connections,
        II,
        next_var,
        *,
        base_variant="O5",
    ):
        if base_variant not in BASE_VARIANTS:
            raise ValueError(f"unknown base_variant: {base_variant}")
        self.placements = placements
        self.var_info = var_info
        self.edges = tuple(dict.fromkeys(edges))
        self.connections = connections
        self.II = II
        self.base_variant = base_variant

        self.fresh = count(max(next_var, max(var_info, default=0) + 1))
        self.index, self.times = _build_pe_time_index(placements, var_info, II)
        self.writers = _build_writers_by_slot(placements, var_info)
        self.by_pe = defaultdict(dict)
        self.by_time = {}
        self.time_keys = {}
        self.timing = {}
        self.occ = {}
        self._cross_cache = {}
        self._promoted_pairs = set()

    def _threshold(self, node, time):
        keys = self.time_keys[node]
        rank = bisect_left(keys, time)
        if rank == 0:
            return True
        if rank == len(keys):
            return False
        return self.timing[node][rank - 1]

    @staticmethod
    def _emit_cond(clause, test, *, positive=True):
        if isinstance(test, bool):
            if test != positive:
                return [clause]
            return []
        return [[*clause, test if positive else -test]]

    def _ensure_timing(self, node):
        """Materialize order-threshold variables for ``node`` (used on O4->O6 promotion)."""
        if node in self.timing:
            return []
        keys = self.time_keys[node]
        thresholds = self.timing[node] = [next(self.fresh) for _ in keys[1:]]
        if not thresholds:
            return []
        clauses = [[-higher, lower] for lower, higher in zip(thresholds, thresholds[1:])]
        equal = self.by_time[node]
        for i, time in enumerate(keys):
            channel = equal[time]
            if i:
                clauses.append([-channel, thresholds[i - 1]])
            if i < len(thresholds):
                clauses.append([-channel, -thresholds[i]])
        return clauses

    def _occupancy(self, slot, out_clauses):
        if slot not in self.occ:
            literals = self.writers[slot]
            if len(literals) == 1:
                self.occ[slot] = literals[0]
            else:
                guard = next(self.fresh)
                self.occ[slot] = guard
                for writer in literals:
                    out_clauses.append([-writer, guard])
        return self.occ[slot]

    def iter_base_clauses(self):
        """Yield compact C3 topology and O4/O5 timing clauses (no preservation)."""
        for (node, pe), (_, lits) in self.index.items():
            channel = next(self.fresh)
            self.by_pe[node][pe] = channel
            for lit in lits:
                yield [-lit, channel]
            yield [-channel, *lits]

        for node, literals in self.placements.items():
            groups = defaultdict(list)
            for lit in literals:
                groups[self.times[lit]].append(lit)
            keys = self.time_keys[node] = sorted(groups)
            if self.base_variant == "O4":
                equal = self.by_time[node] = {}
                for time in keys:
                    channel = equal[time] = next(self.fresh)
                    for lit in groups[time]:
                        yield [-lit, channel]
                    yield [-channel, *groups[time]]
            else:
                thresholds = self.timing[node] = [next(self.fresh) for _ in keys[1:]]
                for lower, higher in zip(thresholds, thresholds[1:]):
                    yield [-higher, lower]
                for i, time in enumerate(keys):
                    for lit in groups[time]:
                        if i:
                            yield [-lit, thresholds[i - 1]]
                        if i < len(thresholds):
                            yield [-lit, -thresholds[i]]

        for u, v, distance in self.edges:
            offset = distance * self.II
            for pe, channel in self.by_pe[u].items():
                neighbors = self.connections.get(pe, ())
                yield [-channel, *(p for q, p in self.by_pe[v].items() if q == pe or q in neighbors)]

            if self.base_variant == "O4":
                dest = self.time_keys[v]
                for t, channel in self.by_time[u].items():
                    lo = bisect_left(dest, t + 1 - offset)
                    hi = bisect_left(dest, t + self.II + 1 - offset)
                    yield [-channel, *(self.by_time[v][s] for s in dest[lo:hi])]
            elif self.time_keys[u] and self.time_keys[v]:
                for t in self.time_keys[u]:
                    lower = self._threshold(u, t)
                    premise = [] if lower is True else [-lower]
                    yield from self._emit_cond(premise, self._threshold(v, t + 1 - offset))
                for t in self.time_keys[v]:
                    lower = self._threshold(v, t)
                    premise = [] if lower is True else [-lower]
                    yield from self._emit_cond(premise, self._threshold(u, t + offset - self.II))

    def _cross_info(self, v, pe):
        key = (v, pe)
        cached = self._cross_cache.get(key)
        if cached is None:
            neighbors = self.connections.get(pe, ())
            cross = any(q != pe and q in neighbors for q in self.by_pe[v])
            same_pe = [self.by_pe[v][pe]] if pe in self.by_pe[v] else []
            cached = (cross, same_pe)
            self._cross_cache[key] = cached
        return cached

    def promote_edge_source(self, edge, source):
        """Return O6 threshold preservation clauses for ``(edge, source)`` (idempotent)."""
        key = (edge, source)
        if key in self._promoted_pairs:
            return []
        self._promoted_pairs.add(key)
        if self.II <= 1:
            return []

        _, v, distance = edge
        _, pe, cycle, _ = self.var_info[source]
        cross, same_pe = self._cross_info(v, pe)
        if not cross:
            return []

        clauses = self._ensure_timing(v)
        offset = distance * self.II
        src_time = self.times[source]
        for step in range(1, self.II):
            slot = (pe, (cycle + step) % self.II)
            if slot not in self.writers:
                continue
            test = self._threshold(v, src_time + step + 1 - offset)
            if test is False:
                continue
            guard = self._occupancy(slot, clauses)
            clauses.extend(
                self._emit_cond([-source, *same_pe, -guard], test, positive=False)
            )
        return clauses

    @property
    def next_var(self):
        return next(self.fresh)


def _resolve_escalation_params(policy, escalation_rounds, escalation_cuts, escalation_sat_conflicts):
    if policy == "conflict_budget":
        return (
            _DEFAULT_ESCALATION_ROUNDS if escalation_rounds is _UNSET else escalation_rounds,
            _DEFAULT_ESCALATION_CUTS if escalation_cuts is _UNSET else escalation_cuts,
            _DEFAULT_ESCALATION_SAT_CONFLICTS if escalation_sat_conflicts is _UNSET else escalation_sat_conflicts,
        )
    return (
        None if escalation_rounds is _UNSET else escalation_rounds,
        None if escalation_cuts is _UNSET else escalation_cuts,
        None if escalation_sat_conflicts is _UNSET else escalation_sat_conflicts,
    )


def _timeout_result(status, ii, trace, failure_reason):
    return {
        "status": status,
        "minimum_ii": None,
        "certified_lb": ii,
        "unresolved_ii": ii,
        "mapping": None,
        "failure_reason": failure_reason,
        "runtime_feature_trace": trace,
    }


def _solve_ii_progressive(
    solver,
    encoder,
    placements,
    var_info,
    nodes,
    edges_u,
    connections,
    ii,
    horizon,
    register_count,
    *,
    policy,
    group_level,
    promote_after,
    esc_rounds,
    esc_cuts,
    esc_sat_confs,
    max_refinements,
    max_sat_conflicts,
    deadline,
    ra_timeout_seconds,
    use_certified_ra_core,
    trace,
):
    """Solve one II with O6-aware progressive preservation refinement.

    Returns ``("UNSAT", None)`` only when the solver proves infeasibility without
    exhausting any budget; otherwise returns ``("RESOLVED" | "HALT", result_dict)``.
    """
    out_edges = defaultdict(list)
    for edge in edges_u:
        out_edges[edge[0]].append(edge)

    by_u_pe = defaultdict(list)
    for u, lits in placements.items():
        for lit in lits:
            by_u_pe[u, var_info[lit][1]].append(lit)

    hits = Counter()
    promoted_groups = set()
    metrics = trace["o6_progressive"][ii] = {
        "base_variant": encoder.base_variant,
        "policy": policy,
        "group_level": group_level,
        "rounds": 0,
        "cegar_cuts": 0,
        "promotions": 0,
        "promoted_groups": 0,
        "promotion_clauses": 0,
        "escalated": False,
        "escalation_reason": None,
        "sat_conflicts": 0,
        "sat_solves": 0,
    }

    def _promote_sources(edge, sources, batch=None):
        clauses = [] if batch is None else batch
        new_promos = 0
        for src in sources:
            if (edge, src) not in encoder._promoted_pairs:
                new_promos += 1
                clauses.extend(encoder.promote_edge_source(edge, src))
        if new_promos:
            metrics["promotions"] += new_promos
        if batch is None and clauses:
            solver.append_formula(clauses)
            metrics["promotion_clauses"] += len(clauses)

    def _promote_group(group):
        if group in promoted_groups:
            return
        promoted_groups.add(group)
        metrics["promoted_groups"] += 1
        clauses = []
        if group_level == "producer_pe":
            u, pe = group
            srcs = by_u_pe[u, pe]
            for edge in out_edges[u]:
                _promote_sources(edge, srcs, clauses)
        elif group_level == "producer":
            u = group
            srcs = placements[u]
            for edge in out_edges[u]:
                _promote_sources(edge, srcs, clauses)
        else:
            edge = group
            _promote_sources(edge, placements[edge[0]], clauses)
        if clauses:
            solver.append_formula(clauses)
            metrics["promotion_clauses"] += len(clauses)

    def _escalate_all(reason):
        if metrics["escalated"]:
            return
        metrics["escalated"] = True
        metrics["escalation_reason"] = reason
        clauses = []
        for edge in edges_u:
            _promote_sources(edge, placements[edge[0]], clauses)
        if clauses:
            solver.append_formula(clauses)
            metrics["promotion_clauses"] += len(clauses)

    while True:
        if deadline is not None and perf_counter() >= deadline:
            return "HALT", _timeout_result(STATUS_TIMEOUT, ii, trace, "TIMEOUT")

        metrics["sat_solves"] += 1
        if max_sat_conflicts is not None:
            used_confs = solver.accum_stats().get("conflicts", 0)
            remaining_confs = max_sat_conflicts - used_confs
            if remaining_confs <= 0:
                metrics["sat_conflicts"] = used_confs
                return "HALT", _timeout_result(
                    STATUS_TIMEOUT, ii, trace, "SAT_CONFLICT_BUDGET_EXHAUSTED"
                )
            solver.conf_budget(remaining_confs)
            sat = solver.solve_limited()
            metrics["sat_conflicts"] = solver.accum_stats().get("conflicts", 0)
            if sat is None:
                return "HALT", _timeout_result(
                    STATUS_TIMEOUT, ii, trace, "SAT_CONFLICT_BUDGET_EXHAUSTED"
                )
        else:
            sat = solver.solve()
            metrics["sat_conflicts"] = solver.accum_stats().get("conflicts", 0)

        if sat is False:
            return "UNSAT", None
        if sat is not True:
            return "HALT", _timeout_result(STATUS_UNKNOWN, ii, trace, "SAT_UNRESOLVED")

        chosen = _extract_chosen_literals(solver.get_model(), placements)
        violations = defaultdict(set)
        for edge, source, cut in _iter_preservation_violations(chosen, var_info, edges_u, ii):
            violations[edge, source].add(cut)

        if violations:
            if max_refinements is not None and metrics["rounds"] >= max_refinements:
                return "HALT", _timeout_result(
                    STATUS_TIMEOUT, ii, trace, "REFINEMENT_BUDGET_EXHAUSTED"
                )
            metrics["rounds"] += 1
            cuts = sorted({cut for grp in violations.values() for cut in grp})
            solver.append_formula(cuts)
            metrics["cegar_cuts"] += len(cuts)
            trace["cegar_cuts"] += len(cuts)

            esc_reason = None
            if esc_rounds is not None and metrics["rounds"] >= esc_rounds:
                esc_reason = "rounds"
            elif esc_cuts is not None and metrics["cegar_cuts"] >= esc_cuts:
                esc_reason = "cuts"
            elif esc_sat_confs is not None and metrics["sat_conflicts"] >= esc_sat_confs:
                esc_reason = "sat_conflicts"

            if esc_reason is not None and not metrics["escalated"]:
                _escalate_all(esc_reason)
                continue

            if group_level == "producer_pe":
                keys = {(edge[0], var_info[src][1]) for edge, src in violations}
            elif group_level == "producer":
                keys = {edge[0] for edge, _ in violations}
            else:
                keys = {edge for edge, _ in violations}

            for key in keys:
                hits[key] += 1
                if hits[key] >= promote_after:
                    _promote_group(key)
            continue

        selected = [chosen[n] for n in nodes]
        mapping = decode_mapping(selected, var_info, ii, horizon)
        ok, reasons = validate_mapping(nodes, edges_u, connections, ii, mapping)
        if not ok:
            raise AssertionError(f"O6-Prog decoder invalid mapping: {reasons}")

        folded = {
            var_info[lit][0]: (var_info[lit][1], var_info[lit][2], var_info[lit][3])
            for lit in selected
        }
        if register_count is None:
            return "RESOLVED", {
                "status": STATUS_PROVEN_FEASIBLE,
                "minimum_ii": ii,
                "certified_lb": ii,
                "mapping": mapping,
                "horizon": horizon,
                "folded_mapping": folded,
                "register_allocation": None,
                "runtime_feature_trace": trace,
            }

        eff_ra_timeout = ra_timeout_seconds
        if deadline is not None:
            remaining_time = deadline - perf_counter()
            if remaining_time <= 0:
                return "HALT", _timeout_result(STATUS_TIMEOUT, ii, trace, "TIMEOUT")
            eff_ra_timeout = (
                remaining_time if eff_ra_timeout is None else min(eff_ra_timeout, remaining_time)
            )

        trace["ra_calls"] += 1
        alloc = register_allocation(
            folded, edges_u, ii, register_count,
            nodes=nodes, connections=connections, timeout_seconds=eff_ra_timeout,
        )
        if alloc.get("status") == STATUS_PROVEN_FEASIBLE and alloc.get("proven_feasible") is True:
            return "RESOLVED", {
                "status": STATUS_PROVEN_FEASIBLE,
                "minimum_ii": ii,
                "certified_lb": ii,
                "mapping": mapping,
                "horizon": horizon,
                "folded_mapping": folded,
                "register_allocation": alloc,
                "runtime_feature_trace": trace,
            }

        if alloc.get("status") == STATUS_PROVEN_INFEASIBLE and alloc.get("proven_infeasible") is True:
            if use_certified_ra_core:
                cut = extract_certified_ra_core_cut(
                    mapping, var_info, edges_u, ii, register_count, alloc,
                    selected_literals=selected, horizon=horizon,
                )
            else:
                cut = extract_ra_conflict_clause(
                    mapping, var_info, edges_u, ii, alloc,
                    selected_literals=selected, horizon=horizon,
                )
            trace["ra_cuts_g05"] += 1
            if cut is None:
                return "HALT", _timeout_result(STATUS_UNKNOWN, ii, trace, "RA_CUT_UNAVAILABLE")
            solver.add_clause(cut)
            continue

        halt_status = STATUS_TIMEOUT if alloc.get("status") == STATUS_TIMEOUT else STATUS_UNKNOWN
        return "HALT", _timeout_result(
            halt_status, ii, trace, alloc.get("failure_reason") or "RA_UNRESOLVED"
        )


def solve_o6_progressive_min_ii(
    nodes,
    edges,
    connections,
    register_count=None,
    *,
    min_ii=1,
    max_ii=12,
    base_variant="O5",
    policy="conflict_budget",
    group_level=None,
    promote_after=2,
    escalation_rounds=_UNSET,
    escalation_cuts=_UNSET,
    escalation_sat_conflicts=_UNSET,
    max_refinements=None,
    max_sat_conflicts=None,
    timeout_seconds=None,
    use_hall_check=True,
    use_certified_ra_core=True,
    ra_timeout_seconds=25.0,
    solver_name="g3",
):
    """Exact minimum-II solver with O6-aware progressive preservation refinement."""
    _check_int(min_ii, 1, "min_ii")
    _check_int(max_ii, min_ii, "max_ii")
    _check_int(promote_after, 1, "promote_after")
    if register_count is not None:
        _check_int(register_count, 0, "register_count")
    if base_variant not in BASE_VARIANTS:
        raise ValueError(f"unknown base_variant: {base_variant}")
    if policy not in POLICIES:
        raise ValueError(f"unknown policy: {policy}")
    if group_level is None:
        group_level = "producer_pe" if policy == "conflict_budget" else policy
    if group_level not in GROUP_LEVELS:
        raise ValueError(f"unknown group_level: {group_level}")
    if max_refinements is not None:
        _check_int(max_refinements, 0, "max_refinements")
    if max_sat_conflicts is not None:
        _check_int(max_sat_conflicts, 0, "max_sat_conflicts")
    if timeout_seconds is not None and timeout_seconds < 0:
        raise ValueError("timeout_seconds must be >= 0")

    esc_rounds, esc_cuts, esc_sat_confs = _resolve_escalation_params(
        policy, escalation_rounds, escalation_cuts, escalation_sat_conflicts
    )
    for name, val in (
        ("escalation_rounds", esc_rounds),
        ("escalation_cuts", esc_cuts),
        ("escalation_sat_conflicts", esc_sat_confs),
    ):
        if val is not None:
            _check_int(val, 1, name)

    nodes, edges = _checked_graph(nodes, edges)
    connections = _checked_connections(connections)
    edges_u = tuple(dict.fromkeys(edges))

    deadline = None if timeout_seconds is None else perf_counter() + timeout_seconds

    trace = {
        "certified_lb_calls": 0,
        "hall_checks": 0,
        "hall_pruned_iis": [],
        "policy_decisions": {},
        "c3_generators": {},
        "ra_calls": 0,
        "ra_cuts_g05": 0,
        "cegar_cuts": 0,
        "o6_progressive": {},
    }

    if not nodes:
        return {
            "status": STATUS_PROVEN_FEASIBLE,
            "minimum_ii": min_ii,
            "mapping": {},
            "register_allocation": None,
            "runtime_feature_trace": trace,
        }

    mii = compute_mii(nodes, edges, len(connections))
    lb, _ = certified_lower_bound(nodes, edges, connections, max_ii)
    trace["certified_lb_calls"] += 1
    start_ii = max(min_ii, mii, lb)

    if start_ii > max_ii:
        return {
            "status": SEARCH_LIMIT_REACHED,
            "minimum_ii": None,
            "certified_lb": start_ii,
            "mapping": None,
            "runtime_feature_trace": trace,
        }

    for ii in range(start_ii, max_ii + 1):
        if deadline is not None and perf_counter() >= deadline:
            return _timeout_result(STATUS_TIMEOUT, ii, trace, "TIMEOUT")

        domains, horizon, _ = tight_offset_time_domains(nodes, edges, ii)
        if domains is None:
            continue
        sparse = build_sparse_placements(nodes, domains, connections, ii, horizon)
        var_info, anchor = symmetry_anchor_candidates(
            sparse["placements"], sparse["var_info"], nodes, edges, connections
        )
        placements = build_L(var_info, nodes) if anchor is not None else sparse["placements"]
        var_info, _ = prune_placements(placements, var_info, edges, connections, ii, "combined")
        placements = build_L(var_info, nodes)
        if any(not placements[u] for u in nodes):
            continue

        if use_hall_check:
            trace["hall_checks"] += 1
            hall = hall_matching_resource_check(placements, var_info, nodes)
            if not hall["feasible"]:
                trace["hall_pruned_iis"].append(ii)
                continue

        trace["policy_decisions"][ii] = f"o6_prog:{base_variant}:{policy}"
        trace["c3_generators"][ii] = f"compact_{base_variant.lower()}_o6_progressive"

        try:
            with Solver(name=solver_name) as solver:
                nxt = max(var_info, default=0) + 1
                c1_st, c2_st = {}, {}
                solver.append_formula(_iter_c1_stream(placements, nxt, "hybrid", 6, c1_st))
                nxt = c1_st["next_var"]
                solver.append_formula(_iter_c2_stream(placements, var_info, nxt, "hybrid", 6, c2_st))
                nxt = c2_st["next_var"]

                encoder = ProgressiveO6Encoder(
                    placements, var_info, edges_u, connections, ii, nxt,
                    base_variant=base_variant,
                )
                solver.append_formula(encoder.iter_base_clauses())

                outcome, payload = _solve_ii_progressive(
                    solver,
                    encoder,
                    placements,
                    var_info,
                    nodes,
                    edges_u,
                    connections,
                    ii,
                    horizon,
                    register_count,
                    policy=policy,
                    group_level=group_level,
                    promote_after=promote_after,
                    esc_rounds=esc_rounds,
                    esc_cuts=esc_cuts,
                    esc_sat_confs=esc_sat_confs,
                    max_refinements=max_refinements,
                    max_sat_conflicts=max_sat_conflicts,
                    deadline=deadline,
                    ra_timeout_seconds=ra_timeout_seconds,
                    use_certified_ra_core=use_certified_ra_core,
                    trace=trace,
                )
                if outcome != "UNSAT":
                    return payload
        except NoSuchSolverError as error:
            return _timeout_result(STATUS_UNSUPPORTED, ii, trace, f"SAT_BACKEND: {error}")
        except SatBackendError as error:
            return _timeout_result(STATUS_UNKNOWN, ii, trace, f"SAT_BACKEND: {error}")

    return {
        "status": SEARCH_LIMIT_REACHED,
        "minimum_ii": None,
        "certified_lb": max_ii + 1,
        "mapping": None,
        "runtime_feature_trace": trace,
    }

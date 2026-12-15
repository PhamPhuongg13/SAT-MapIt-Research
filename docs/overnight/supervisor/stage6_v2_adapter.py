"""Opt-in Stage 6 V2 minimum-II adapter preserving exact A0/A1 validator contracts."""

import argparse
from pathlib import Path
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stage6_inputs import add_input_arguments, load_problem
from supervisor import atomic_json


V2_VARIANTS = ("v1", "c03_d12", "s1_only", "s2_only", "v2_all", "v2_cegar", "v2_cd19")


def slots(mapping, ii):
    return [{"node": node, "pe": pe, "cycle": time % ii, "time": time}
            for node, (pe, time) in sorted(mapping.items())]


def _solver_stats(solver):
    stats = {}
    if hasattr(solver, "accum_stats"):
        try:
            stats = dict(solver.accum_stats() or {})
        except (NotImplementedError, AttributeError):
            stats = {}
    nof_vars = solver.nof_vars() if hasattr(solver, "nof_vars") else 0
    return nof_vars, stats


def _format_a1_witness(ii, register_count, horizon, mapping, folded_mapping, allocation):
    return {
        "ii": ii,
        "register_count": register_count,
        "horizon": horizon,
        "placements": slots(mapping, ii),
        "folded_mapping": folded_mapping,
        "allocation": {
            **{key: value for key, value in allocation.items() if key not in {"graphs", "assignments"}},
            "graphs": {pe: {node: sorted(neighbors) for node, neighbors in graph.items()}
                       for pe, graph in allocation["graphs"].items()},
            "assignments": [{"edge": edge, **data} for edge, data in allocation["assignments"].items()],
        },
    }


def _evaluate_ra(selected, var_info, nodes, edges, links, ii, horizon, register_count, ra_timeout):
    from src.cgra_fixed_ii_verified import decode_mapping
    from src.fixed_ii_reference import validate_mapping
    from src.register_allocator_verified import register_allocation

    mapping = decode_mapping(selected, var_info, ii, horizon)
    valid, reasons = validate_mapping(nodes, edges, links, ii, mapping)
    if not valid:
        raise AssertionError(f"SAT decoder produced an invalid mapping: {reasons}")

    folded_mapping = {}
    for literal in selected:
        node, pe, cycle, iteration = var_info[literal]
        abs_pe, abs_time = mapping[node]
        expected = (abs_pe, (abs_time - horizon) % ii, (horizon - 1 - abs_time) // ii)
        if (pe, cycle, iteration) != expected:
            raise AssertionError("folded mapping disagrees with absolute mapping")
        folded_mapping[node] = (pe, cycle, iteration)

    started = perf_counter()
    allocation = register_allocation(
        folded_mapping, edges, ii, register_count,
        nodes=nodes, connections=links, timeout_seconds=ra_timeout,
    )
    return mapping, folded_mapping, allocation, perf_counter() - started


def _solve_v1_or_c03_d12_a0(nodes, edges, links, max_ii, variant):
    from pysat.solvers import Solver
    from src.cgra_fixed_ii_verified import build_fixed_ii_problem, decode_mapping, sufficient_horizon
    from src.cgra_min_ii_verified import compute_mii
    from src.minimum_ii_domain import build_offset_problem, offset_time_domains

    legacy_domain_placements = 20_000
    minimum = compute_mii(nodes, edges, len(links))
    report = {
        "mii": minimum, "mII": minimum, "lb": minimum, "examined_ii": [],
        "mappings_tested": 0, "mappings_blocked": 0, "sat_time_seconds": 0.0,
        "ra_time_seconds": 0.0, "failure_reason": None, "per_ii": [],
    }
    placement_count = len(nodes) * len(links)
    for ii in range(minimum, max_ii + 1):
        report["examined_ii"].append(ii)
        started = perf_counter()
        if variant == "v1":
            legacy_horizon = sufficient_horizon(nodes, edges, ii)
            if legacy_horizon * placement_count <= legacy_domain_placements:
                formula = build_fixed_ii_problem(nodes, edges, links, ii)
            else:
                domains, horizon = offset_time_domains(nodes, edges, ii)
                formula = build_offset_problem(nodes, edges, links, ii, domains, horizon)
        else:
            domains, horizon = offset_time_domains(nodes, edges, ii)
            formula = build_offset_problem(nodes, edges, links, ii, domains, horizon, c3_encoding="support")
        built = perf_counter()
        horizon = formula["horizon"]
        with Solver(name="g3", bootstrap_with=formula["clauses"]) as solver:
            loaded = perf_counter()
            sat = solver.solve()
            solved = perf_counter()
            model = solver.get_model() if sat is True else None
            variables, stats = _solver_stats(solver)
        solve_s = solved - loaded
        report["sat_time_seconds"] += solve_s
        report["per_ii"].append({
            "ii": ii, "sat": sat, "horizon": horizon,
            "primary_variables": len(formula["var_info"]), "solver_variables": variables,
            "total_clauses": len(formula["clauses"]),
            "total_literals": sum(map(len, formula["clauses"])),
            "encode_s": built - started, "load_s": loaded - built,
            "solve_s": solve_s, "ra_s": 0.0, "mappings_blocked": 0,
            "solver_stats": stats,
        })
        if sat is True:
            report["mappings_tested"] += 1
            mapping = decode_mapping(model, formula["var_info"], ii, horizon)
            report.update(status="MAPPED", proof_claim="EXACT_MINIMUM_II_BY_REVIEWED_SEARCH", ii=ii, lb=ii, ub=ii)
            return report, {"ii": ii, "placements": slots(mapping, ii)}
        del formula
        if sat is not False:
            report.update(status="UNKNOWN", failure_reason="SAT_UNRESOLVED")
            return report, None
        report["lb"] = ii + 1
    report.update(status="II_LIMIT", failure_reason="BOUNDED_RANGE_EXHAUSTED")
    return report, None


def _solve_v1_or_c03_d12_a1(nodes, edges, links, registers, max_ii, ra_timeout, variant):
    from src.cgra_min_ii_verified import SEARCH_LIMIT_REACHED, solve_minimum_ii

    kwargs = {} if variant == "v1" else {"domain_policy": "offset", "c3_encoding": "support"}
    result = solve_minimum_ii(
        nodes, edges, links, registers, max_II=max_ii,
        solver_name="g3", ra_timeout_seconds=ra_timeout, **kwargs,
    )
    report = {
        key: result[key]
        for key in ("mII", "examined_ii", "mappings_tested", "mappings_blocked",
                    "sat_time_seconds", "ra_time_seconds", "failure_reason")
    }
    report["mii"] = result["mII"]
    per_ii = []
    for ii in result["examined_ii"]:
        fixed = result["per_ii_results"][ii]
        entry = {key: value for key, value in fixed.items()
                 if key not in {"mapping", "register_allocation", "folded_mapping"}}
        entry.setdefault("ii", ii)
        entry.setdefault("solve_s", fixed["sat_time_seconds"])
        entry.setdefault("ra_s", fixed["ra_time_seconds"])
        entry.setdefault("sat", fixed["status"] == "PROVEN_FEASIBLE")
        per_ii.append(entry)
    report["per_ii"] = per_ii

    settled = result["minimum_ii"]
    if settled is None:
        status = ("II_LIMIT" if result["status"] == SEARCH_LIMIT_REACHED
                  else "UNSUPPORTED" if result["status"] == "UNSUPPORTED" else "UNKNOWN")
        lb = (max(result["mII"], result["examined_ii"][-1] + int(result["status"] == SEARCH_LIMIT_REACHED))
              if result["examined_ii"] else result["mII"])
        report.update(status=status, lb=lb)
        return report, None

    witness = _format_a1_witness(
        settled, registers, result["per_ii_results"][settled]["horizon"],
        result["mapping"], result["folded_mapping"], result["register_allocation"],
    )
    report.update(status="MAPPED", proof_claim="EXACT_MINIMUM_II_BY_REVIEWED_SEARCH",
                  ii=settled, lb=settled, ub=settled)
    return report, witness


def _build_s1(nodes, edges, links, ii):
    from src.cgra_domain_stage6 import (
        build_sparse_placements, symmetry_anchor_candidates, tight_offset_time_domains,
    )
    from src.cgra_propagation_stage6 import prune_placements
    from src.cgra_verified import build_L

    domains, horizon, _ = tight_offset_time_domains(nodes, edges, ii)
    if domains is None:
        return None, None, 0
    sparse = build_sparse_placements(nodes, domains, links, ii, horizon)
    var_info, anchor = symmetry_anchor_candidates(
        sparse["placements"], sparse["var_info"], nodes, edges, links,
    )
    placements = build_L(var_info, nodes) if anchor is not None else sparse["placements"]
    var_info, _ = prune_placements(placements, var_info, edges, links, ii, "combined")
    placements = build_L(var_info, nodes)
    if any(not placements[node] for node in nodes):
        return None, None, horizon
    if len({(info[1], info[2]) for info in var_info.values()}) < len(nodes):
        return None, None, horizon
    return placements, var_info, horizon


def _build_offset_placements(nodes, edges, links, ii):
    from src.cgra_verified import build_L
    from src.minimum_ii_domain import offset_time_domains

    domains, horizon = offset_time_domains(nodes, edges, ii)
    var_info = {}
    for node in nodes:
        start, stop = domains[node]
        for pe in links:
            for time in range(start, stop):
                var_info[len(var_info) + 1] = (
                    node, pe, (time - horizon) % ii, (horizon - 1 - time) // ii,
                )
    return build_L(var_info, nodes), var_info, horizon


def _stream_s2_into_solver(solver, placements, var_info, edges, links, ii):
    from src.cgra_encoding_stage6 import _iter_c1_stream, _iter_c2_stream, iter_factorized_c3_clauses

    next_var = max(var_info, default=0) + 1
    c1_stats, c2_stats, c3_stats = {}, {}, {}
    total_clauses = 0
    total_literals = 0

    def _emit(clause_iter):
        nonlocal total_clauses, total_literals
        for clause in clause_iter:
            solver.add_clause(clause)
            total_clauses += 1
            total_literals += len(clause)

    _emit(_iter_c1_stream(placements, next_var, "hybrid", 6, c1_stats))
    next_var = c1_stats["next_var"]
    _emit(_iter_c2_stream(placements, var_info, next_var, "hybrid", 6, c2_stats))
    next_var = c2_stats["next_var"]
    _emit(iter_factorized_c3_clauses(placements, var_info, edges, links, ii, next_var, mode="adaptive", stats=c3_stats))
    return total_clauses, total_literals, c3_stats["occ_vars"]


def _stream_cegar_base_into_solver(solver, placements, var_info, edges, links, ii):
    from src.cgra_encoding_stage6 import (
        _iter_c1_stream, _iter_c2_stream, _iter_c3_pairwise_and_collect_preservation,
    )

    next_var = max(var_info, default=0) + 1
    c1_stats, c2_stats, c3_stats = {}, {}, {}
    total_clauses = 0
    total_literals = 0

    for clause in _iter_c1_stream(placements, next_var, "hybrid", 6, c1_stats):
        solver.add_clause(clause)
        total_clauses += 1
        total_literals += len(clause)
    next_var = c1_stats["next_var"]

    for clause in _iter_c2_stream(placements, var_info, next_var, "hybrid", 6, c2_stats):
        solver.add_clause(clause)
        total_clauses += 1
        total_literals += len(clause)
    next_var = c2_stats["next_var"]

    for item in _iter_c3_pairwise_and_collect_preservation(
        placements, var_info, edges, links, ii, "adaptive", emit_preservation=False, stats=c3_stats,
    ):
        clause = item[1]
        solver.add_clause(clause)
        total_clauses += 1
        total_literals += len(clause)
    return total_clauses, total_literals


def _solve_incremental_at_ii(
    solver, var_info, placements, nodes, edges, links, ii, horizon,
    model_kind, registers, ra_timeout, *, use_cegar, use_localized_cuts,
    total_clauses, total_literals,
):
    from src.cgra_encoding_stage6 import _extract_chosen_literals, _find_preservation_conflicts
    from src.cgra_fixed_ii_verified import decode_mapping
    from src.cgra_min_ii_verified import build_blocking_clause, get_selected_literals
    from src.cgra_search_stage6 import extract_ra_conflict_clause
    from src.fixed_ii_reference import validate_mapping
    from src.register_allocator_verified import STATUS_PROVEN_FEASIBLE, STATUS_PROVEN_INFEASIBLE

    solve_s = 0.0
    ra_s = 0.0
    mappings_tested = 0
    mappings_blocked = 0

    if model_kind == "a0":
        t0 = perf_counter()
        sat = solver.solve()
        solve_s += perf_counter() - t0
        witness = None
        if sat is True:
            mapping = decode_mapping(solver.get_model(), var_info, ii, horizon)
            valid, reasons = validate_mapping(nodes, edges, links, ii, mapping)
            if not valid:
                raise AssertionError(f"SAT decoder produced an invalid mapping: {reasons}")
            witness = {"ii": ii, "placements": slots(mapping, ii)}
        return ("PROVEN_FEASIBLE" if sat is True else "PROVEN_INFEASIBLE" if sat is False else "UNKNOWN"), witness, {
            "solve_s": solve_s, "ra_s": 0.0, "mappings_tested": int(sat is True),
            "mappings_blocked": 0, "total_clauses": total_clauses,
            "total_literals": total_literals, "failure_reason": None if sat is True else ("FIXED_II_EXHAUSTED" if sat is False else "SAT_UNRESOLVED"),
        }

    while True:
        t0 = perf_counter()
        sat = solver.solve()
        solve_s += perf_counter() - t0
        if sat is False:
            return "PROVEN_INFEASIBLE", None, {
                "solve_s": solve_s, "ra_s": ra_s, "mappings_tested": mappings_tested,
                "mappings_blocked": mappings_blocked, "total_clauses": total_clauses,
                "total_literals": total_literals, "failure_reason": "FIXED_II_EXHAUSTED",
            }
        if sat is not True:
            return "UNKNOWN", None, {
                "solve_s": solve_s, "ra_s": ra_s, "mappings_tested": mappings_tested,
                "mappings_blocked": mappings_blocked, "total_clauses": total_clauses,
                "total_literals": total_literals, "failure_reason": "SAT_UNRESOLVED",
            }

        raw_model = solver.get_model()
        if use_cegar:
            chosen = _extract_chosen_literals(raw_model, placements)
            conflicts = _find_preservation_conflicts(chosen, var_info, edges, ii)
            if conflicts:
                for cut in conflicts:
                    solver.add_clause(cut)
                    total_clauses += 1
                    total_literals += len(cut)
                continue
            selected = [chosen[node] for node in nodes]
        else:
            selected = get_selected_literals(raw_model, var_info, nodes)

        mapping, folded_mapping, allocation, dt_ra = _evaluate_ra(
            selected, var_info, nodes, edges, links, ii, horizon, registers, ra_timeout,
        )
        ra_s += dt_ra
        mappings_tested += 1

        ra_status = allocation.get("status")
        if allocation.get("model") != "M_abstract":
            return "UNKNOWN", None, {
                "solve_s": solve_s, "ra_s": ra_s, "mappings_tested": mappings_tested,
                "mappings_blocked": mappings_blocked, "total_clauses": total_clauses,
                "total_literals": total_literals, "failure_reason": "RA_MODEL_UNVERIFIED",
            }
        if ra_status == STATUS_PROVEN_FEASIBLE and allocation.get("proven_feasible") is True:
            witness = _format_a1_witness(ii, registers, horizon, mapping, folded_mapping, allocation)
            return "PROVEN_FEASIBLE", witness, {
                "solve_s": solve_s, "ra_s": ra_s, "mappings_tested": mappings_tested,
                "mappings_blocked": mappings_blocked, "total_clauses": total_clauses,
                "total_literals": total_literals, "failure_reason": None,
            }
        if ra_status == STATUS_PROVEN_INFEASIBLE and allocation.get("proven_infeasible") is True:
            cut = (
                extract_ra_conflict_clause(
                    mapping, var_info, edges, ii, allocation,
                    selected_literals=selected, horizon=horizon,
                )
                if use_localized_cuts
                else build_blocking_clause(selected)
            )
            if cut is None:
                return "UNKNOWN", None, {
                    "solve_s": solve_s, "ra_s": ra_s, "mappings_tested": mappings_tested,
                    "mappings_blocked": mappings_blocked, "total_clauses": total_clauses,
                    "total_literals": total_literals, "failure_reason": "RA_UNRESOLVED",
                }
            solver.add_clause(cut)
            total_clauses += 1
            total_literals += len(cut)
            mappings_blocked += 1
            continue

        final_status = "UNSUPPORTED" if ra_status == "UNSUPPORTED" else "UNKNOWN"
        return final_status, None, {
            "solve_s": solve_s, "ra_s": ra_s, "mappings_tested": mappings_tested,
            "mappings_blocked": mappings_blocked, "total_clauses": total_clauses,
            "total_literals": total_literals,
            "failure_reason": allocation.get("failure_reason") or "RA_UNRESOLVED",
        }


def _solve_v2_family(nodes, edges, links, model_kind, registers, max_ii, ra_timeout, variant):
    from pysat.solvers import NoSuchSolverError, Solver
    from pysolvers import error as SatBackendError
    from src.cgra_domain_stage6 import certified_lower_bound
    from src.cgra_encoding_stage6 import solve_lazy_c3_cegar, stream_solve_fixed_ii
    from src.cgra_min_ii_verified import compute_mii
    from src.cgra_verified import encode_C1, encode_C2, encode_C3

    nodes = tuple(nodes)
    edges = tuple(tuple(edge) for edge in edges)
    solver_name = "cd19" if variant == "v2_cd19" else "g3"
    use_s1 = variant != "s2_only"
    use_localized_cuts = variant in ("v2_all", "v2_cegar", "v2_cd19")
    use_cegar = variant == "v2_cegar"

    mii = compute_mii(nodes, edges, len(links))
    lb = certified_lower_bound(nodes, edges, links, max_ii)[0] if use_s1 else mii
    report = {
        "mii": mii, "mII": mii, "lb": lb, "examined_ii": [],
        "mappings_tested": 0, "mappings_blocked": 0,
        "sat_time_seconds": 0.0, "ra_time_seconds": 0.0,
        "failure_reason": None, "per_ii": [],
    }
    if lb > max_ii:
        report.update(status="II_LIMIT", failure_reason="CERTIFIED_LOWER_BOUND_EXCEEDS_MAX_II")
        return report, None

    try:
        for ii in range(lb, max_ii + 1):
            report["examined_ii"].append(ii)

            # Fast path for s2_only on A0 using stream_solve_fixed_ii directly.
            if variant == "s2_only" and model_kind == "a0":
                res = stream_solve_fixed_ii(
                    nodes, edges, links, ii, solver_name=solver_name,
                    domain_policy="offset", propagation="none",
                    amo_mode="hybrid", c3_mode="adaptive",
                    use_lazy=False, use_streaming=True,
                )
                sat = res["sat"]
                report["sat_time_seconds"] += res["solve_s"]
                report["mappings_tested"] += int(sat is True)
                report["per_ii"].append({
                    "ii": ii, "horizon": res["horizon"],
                    "primary_variables": res["primary_vars"],
                    "solver_variables": res["next_var"] - 1,
                    "total_clauses": res["clauses"], "total_literals": res["literals"],
                    "occ_vars": res["occ_vars"],
                    "encode_s": res["encode_s"], "solve_s": res["solve_s"],
                    "ra_s": 0.0, "mappings_blocked": 0, "sat": sat,
                })
                if sat is True:
                    report.update(status="MAPPED", proof_claim="EXACT_MINIMUM_II_BY_REVIEWED_SEARCH",
                                  ii=ii, lb=ii, ub=ii)
                    return report, {"ii": ii, "placements": slots(res["mapping"], ii)}
                if sat is not False:
                    report.update(status="UNKNOWN", failure_reason="SAT_UNRESOLVED")
                    return report, None
                report["lb"] = ii + 1
                continue

            encode_start = perf_counter()
            if use_s1:
                placements, var_info, horizon = _build_s1(nodes, edges, links, ii)
                if placements is None:
                    report["per_ii"].append({
                        "ii": ii, "horizon": horizon, "primary_variables": 0,
                        "solver_variables": 0, "total_clauses": 0, "total_literals": 0,
                        "encode_s": perf_counter() - encode_start, "solve_s": 0.0,
                        "ra_s": 0.0, "mappings_blocked": 0, "sat": False,
                    })
                    report["lb"] = ii + 1
                    continue
            else:
                placements, var_info, horizon = _build_offset_placements(nodes, edges, links, ii)

            primary_vars = len(var_info)

            # Fast path for v2_cegar on A0 using solve_lazy_c3_cegar directly.
            if use_cegar and model_kind == "a0":
                sat, mapping, cegar_stats = solve_lazy_c3_cegar(
                    placements, var_info, edges, links, ii,
                    solver_name=solver_name, amo_mode="hybrid", c3_mode="adaptive", horizon=horizon,
                )
                encode_s = (perf_counter() - encode_start) - cegar_stats["solve_s"]
                report["sat_time_seconds"] += cegar_stats["solve_s"]
                report["mappings_tested"] += int(sat is True)
                report["per_ii"].append({
                    "ii": ii, "horizon": horizon, "primary_variables": primary_vars,
                    "solver_variables": cegar_stats["next_var"] - 1,
                    "total_clauses": cegar_stats["clauses"],
                    "total_literals": cegar_stats["literals"],
                    "encode_s": max(0.0, encode_s), "solve_s": cegar_stats["solve_s"],
                    "ra_s": 0.0, "mappings_blocked": 0, "sat": sat,
                })
                if sat is True:
                    report.update(status="MAPPED", proof_claim="EXACT_MINIMUM_II_BY_REVIEWED_SEARCH",
                                  ii=ii, lb=ii, ub=ii, failure_reason=None)
                    return report, {"ii": ii, "placements": slots(mapping, ii)}
                if sat is False:
                    report["lb"] = ii + 1
                    continue
                report.update(status="UNKNOWN", failure_reason="SAT_UNRESOLVED")
                return report, None

            occ_vars = None
            with Solver(name=solver_name) as solver:
                if variant == "s1_only":
                    next_var = max(var_info, default=0) + 1
                    clauses, next_var = encode_C1(placements, next_var)
                    clauses += encode_C2(placements, var_info, ii, nodes)
                    dep_clauses, next_var = encode_C3(placements, var_info, edges, links, ii, next_var)
                    clauses += dep_clauses
                    total_clauses = len(clauses)
                    total_literals = sum(map(len, clauses))
                    for clause in clauses:
                        solver.add_clause(clause)
                    del clauses
                elif use_cegar:
                    total_clauses, total_literals = _stream_cegar_base_into_solver(
                        solver, placements, var_info, edges, links, ii,
                    )
                else:
                    total_clauses, total_literals, occ_vars = _stream_s2_into_solver(
                        solver, placements, var_info, edges, links, ii,
                    )
                encode_s = perf_counter() - encode_start

                status, witness, step_stats = _solve_incremental_at_ii(
                    solver, var_info, placements, nodes, edges, links, ii, horizon,
                    model_kind, registers, ra_timeout,
                    use_cegar=use_cegar, use_localized_cuts=use_localized_cuts,
                    total_clauses=total_clauses, total_literals=total_literals,
                )
                solver_variables, solver_stats = _solver_stats(solver)

            report["sat_time_seconds"] += step_stats["solve_s"]
            report["ra_time_seconds"] += step_stats["ra_s"]
            report["mappings_tested"] += step_stats["mappings_tested"]
            report["mappings_blocked"] += step_stats["mappings_blocked"]
            per_ii_entry = {
                "ii": ii, "horizon": horizon, "primary_variables": primary_vars,
                "solver_variables": solver_variables,
                "total_clauses": step_stats["total_clauses"],
                "total_literals": step_stats["total_literals"],
                "encode_s": encode_s, "solve_s": step_stats["solve_s"],
                "ra_s": step_stats["ra_s"], "mappings_blocked": step_stats["mappings_blocked"],
                "sat": status == "PROVEN_FEASIBLE" if status in ("PROVEN_FEASIBLE", "PROVEN_INFEASIBLE") else None,
                "solver_stats": solver_stats,
            }
            if occ_vars is not None:
                per_ii_entry["occ_vars"] = occ_vars
            report["per_ii"].append(per_ii_entry)

            if status == "PROVEN_FEASIBLE":
                report.update(status="MAPPED", proof_claim="EXACT_MINIMUM_II_BY_REVIEWED_SEARCH",
                              ii=ii, lb=ii, ub=ii, failure_reason=None)
                return report, witness
            if status == "PROVEN_INFEASIBLE":
                report["lb"] = ii + 1
                continue
            report.update(status=status, failure_reason=step_stats["failure_reason"])
            return report, None

        report.update(status="II_LIMIT", failure_reason="BOUNDED_RANGE_EXHAUSTED")
        return report, None
    except NoSuchSolverError as error:
        report.update(status="UNSUPPORTED", failure_reason=f"SAT_BACKEND: {error}")
        return report, None
    except SatBackendError as error:
        report.update(status="UNKNOWN", failure_reason=f"SAT_BACKEND: {error}")
        return report, None
    except (MemoryError, OverflowError, RecursionError) as error:
        report.update(status="UNKNOWN", failure_reason=f"RESOURCE_LIMIT: {type(error).__name__}")
        return report, None


def solve_problem(problem, args):
    nodes, edges, links = problem.nodes, problem.edges, problem.neighbors
    if args.variant in ("v1", "c03_d12"):
        if args.model == "a0":
            return _solve_v1_or_c03_d12_a0(nodes, edges, links, args.max_ii, args.variant)
        return _solve_v1_or_c03_d12_a1(
            nodes, edges, links, args.registers, args.max_ii, args.ra_timeout, args.variant,
        )
    return _solve_v2_family(
        nodes, edges, links, args.model, args.registers, args.max_ii, args.ra_timeout, args.variant,
    )


def main():
    started = perf_counter()
    parser = argparse.ArgumentParser(description=__doc__)
    add_input_arguments(parser)
    parser.add_argument("--mapper-root", type=Path, required=True)
    parser.add_argument("--dependency-root", type=Path, action="append", required=True)
    parser.add_argument("--trial-id", required=True)
    parser.add_argument("--variant", choices=V2_VARIANTS, required=True)
    parser.add_argument("--ra-timeout", type=float)
    args = parser.parse_args()
    if args.model == "a0" and args.ra_timeout is not None:
        parser.error("A0 does not accept --ra-timeout")
    if args.model == "a1" and not (args.ra_timeout is not None and args.ra_timeout > 0):
        parser.error("A1 requires a positive per-allocation timeout")
    problem = load_problem(args)
    sys.path.insert(0, str(args.mapper_root))
    sys.path.extend(str(root) for root in args.dependency_root)
    report, witness = solve_problem(problem, args)
    if witness is not None:
        atomic_json(Path("placement-witness.json"), witness)
    report.update(
        trial_id=args.trial_id, variant=args.variant, model=args.model,
        measurement_scope="input_load_to_adapter_output",
        inner_elapsed_s=perf_counter() - started,
    )
    atomic_json(Path("adapter-result.json"), report)


if __name__ == "__main__":
    main()

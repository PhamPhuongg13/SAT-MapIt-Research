"""End-to-end minimum-II adapter for the frozen Stage 6 C03/D12 batch."""

import argparse
from pathlib import Path
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stage6_inputs import VARIANTS, add_input_arguments, load_problem
from supervisor import atomic_json


def slots(mapping, ii):
    return [{"node": node, "pe": pe, "cycle": time % ii, "time": time}
            for node, (pe, time) in sorted(mapping.items())]


def solve_a0(problem, max_ii, encoding, baseline):
    from pysat.solvers import Solver
    from src.cgra_fixed_ii_verified import decode_mapping
    from src.cgra_min_ii_verified import compute_mii
    from src.minimum_ii_domain import build_offset_problem, offset_time_domains

    nodes, edges, links = problem.nodes, problem.edges, problem.neighbors
    minimum = compute_mii(nodes, edges, len(links))
    report = {"mii": minimum, "lb": minimum, "per_ii": []}
    for ii in range(minimum, max_ii + 1):
        started = perf_counter()
        domains, horizon = offset_time_domains(nodes, edges, ii)
        kwargs = {} if baseline else {"c3_encoding": encoding}
        formula = build_offset_problem(nodes, edges, links, ii, domains, horizon, **kwargs)
        built = perf_counter()
        with Solver(name="g3", bootstrap_with=formula["clauses"]) as solver:
            loaded = perf_counter()
            sat = solver.solve()
            solved = perf_counter()
            model = solver.get_model() if sat else None
            stats = solver.accum_stats()
            variables = solver.nof_vars()
        measurement = {"ii": ii, "sat": sat, "horizon": horizon, "primary_variables": len(formula["var_info"]),
                       "solver_variables": variables, "total_clauses": len(formula["clauses"]),
                       "total_literals": sum(map(len, formula["clauses"])), "encode_s": built - started,
                       "load_s": loaded - built, "solve_s": solved - loaded, "solver_stats": stats}
        report["per_ii"].append(measurement)
        if sat is True:
            mapping = decode_mapping(model, formula["var_info"], ii, horizon)
            report.update(status="MAPPED", proof_claim="EXACT_MINIMUM_II_BY_REVIEWED_SEARCH", ii=ii, lb=ii, ub=ii)
            return report, {"ii": ii, "placements": slots(mapping, ii)}
        del formula
        if sat is not False:
            report.update(status="UNKNOWN")
            return report, None
        report["lb"] = ii + 1
    report.update(status="II_LIMIT")
    return report, None


def solve_a1(problem, args, domains, encoding):
    from src.cgra_min_ii_verified import SEARCH_LIMIT_REACHED, solve_minimum_ii

    kwargs = {} if args.variant == "v1" else {"domain_policy": domains, "c3_encoding": encoding}
    result = solve_minimum_ii(problem.nodes, problem.edges, problem.neighbors, args.registers,
                              max_II=args.max_ii, solver_name="g3", ra_timeout_seconds=args.ra_timeout, **kwargs)
    report = {
        key: result[key] for key in ("mII", "examined_ii", "mappings_tested", "mappings_blocked",
                                    "sat_time_seconds", "ra_time_seconds", "failure_reason")
    }
    report["per_ii"] = [
        {key: value for key, value in result["per_ii_results"][ii].items()
         if key not in {"mapping", "register_allocation", "folded_mapping"}}
        for ii in result["examined_ii"]
    ]
    settled = result["minimum_ii"]
    if settled is None:
        report.update(status="II_LIMIT" if result["status"] == SEARCH_LIMIT_REACHED else
                      "UNSUPPORTED" if result["status"] == "UNSUPPORTED" else "UNKNOWN",
                      lb=max(result["mII"], result["examined_ii"][-1] +
                             int(result["status"] == SEARCH_LIMIT_REACHED)) if result["examined_ii"] else result["mII"])
        return report, None

    allocation = result["register_allocation"]
    witness = {
        "ii": settled,
        "register_count": args.registers,
        "horizon": result["per_ii_results"][settled]["horizon"],
        "placements": slots(result["mapping"], settled),
        "folded_mapping": result["folded_mapping"],
        "allocation": {
            **{key: value for key, value in allocation.items() if key not in {"graphs", "assignments"}},
            "graphs": {pe: {node: sorted(neighbors) for node, neighbors in graph.items()}
                       for pe, graph in allocation["graphs"].items()},
            "assignments": [{"edge": edge, **data} for edge, data in allocation["assignments"].items()],
        },
    }
    report.update(status="MAPPED", proof_claim="EXACT_MINIMUM_II_BY_REVIEWED_SEARCH", ii=settled, lb=settled, ub=settled)
    return report, witness


def main():
    started = perf_counter()
    parser = argparse.ArgumentParser(description=__doc__)
    add_input_arguments(parser)
    parser.add_argument("--mapper-root", type=Path, required=True)
    parser.add_argument("--dependency-root", type=Path, action="append", required=True)
    parser.add_argument("--trial-id", required=True)
    parser.add_argument("--variant", choices=tuple(VARIANTS), required=True)
    parser.add_argument("--ra-timeout", type=float)
    args = parser.parse_args()
    if args.model == "a0" and (args.variant not in {"v1", "d12"} or args.ra_timeout is not None):
        parser.error("A0 supports V1/D12 with the same historical offset domain")
    if args.model == "a1" and not (args.ra_timeout is not None and args.ra_timeout > 0):
        parser.error("A1 requires a positive per-allocation timeout")
    problem = load_problem(args)
    sys.path.insert(0, str(args.mapper_root))
    sys.path.extend(str(root) for root in args.dependency_root)
    domains, encoding = VARIANTS[args.variant]
    if args.model == "a0":
        report, witness = solve_a0(problem, args.max_ii, encoding, args.variant == "v1")
    else:
        report, witness = solve_a1(problem, args, domains, encoding)
    if witness is not None:
        atomic_json(Path("placement-witness.json"), witness)
    report.update(trial_id=args.trial_id, variant=args.variant, model=args.model,
                  measurement_scope="input_load_to_adapter_output", inner_elapsed_s=perf_counter() - started,
                  domain_policy="offset" if args.model == "a0" else domains, c3_encoding=encoding)
    atomic_json(Path("adapter-result.json"), report)


if __name__ == "__main__":
    main()

"""Thin pre-RA mapper adapter candidate. Execution requires orchestrator release."""

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_contract import load_problem, problem_arguments, require


def lite_mapping(mapper_root, edge_file, row_id):
    sys.path.insert(0, str(mapper_root / "Mapper"))
    from Mapper import Mapper
    from Parser import Parser

    parser = Parser()
    parser.parseEdgeFile(str(edge_file))
    mapper = Mapper(4, 4, parser.getDFG(), row_id)
    mapper.findMapping({})
    ii = mapper.II
    require(type(ii) is int and ii > 0, "Lite returned without a positive II")
    times = {}
    for time, nodes in mapper.schedule.items():
        for node in nodes:
            require(node not in times, "duplicate node in Lite schedule")
            times[node] = time
    placements = [
        {"node": node, "pe": pe, "cycle": cycle, "time": times[node]}
        for cycle, row in mapper.kernel.items() for pe, node in row.items()
    ]
    require(len(placements) == len(times), "Lite kernel and schedule lengths differ")
    return {"ii": ii, "placements": placements}


def research_mapping(mapper_root, problem, max_ii, solver):
    sys.path.insert(0, str(mapper_root))
    from src.cgra_fixed_ii_verified import solve_fixed_ii

    for ii in range(1, max_ii + 1):
        result = solve_fixed_ii(*problem, ii, solver_name=solver)
        if result["sat"]:
            return {"ii": ii, "placements": [
                {"node": node, "pe": pe, "cycle": time % ii, "time": time}
                for node, (pe, time) in result["mapping"].items()
            ]}
    return None


def research_stage4_mapping(mapper_root, problem, max_ii, solver):
    sys.path.insert(0, str(mapper_root))
    from pysat.solvers import Solver
    from src.cgra_fixed_ii_verified import decode_mapping
    from src.cgra_min_ii_verified import compute_mii, get_selected_literals
    from src.minimum_ii_domain import build_offset_problem, offset_time_domains

    nodes, edges, connections = problem
    try:
        mii = max(1, compute_mii(nodes, edges, len(connections)))
    except ValueError as error:
        if "zero-distance dependencies must form a DAG" in str(error):
            return None, {
                "status": "PROVEN_INFEASIBLE",
                "reason": str(error),
                "proof_scope": "M_abstract_zero_distance_cycle",
                "mii": None, "lb": None, "horizon": 0,
                "placement_vars": 0, "clauses": 0,
                "sat_calls": 0, "unsat_calls": 0, "examined_ii": [],
            }
        raise
    examined_ii = []
    sat_calls = 0
    unsat_calls = 0
    last_placement_vars = 0
    last_clauses = 0
    last_horizon = 0
    for ii in range(mii, max_ii + 1):
        domains, horizon = offset_time_domains(nodes, edges, ii)
        encoded = build_offset_problem(nodes, edges, connections, ii, domains, horizon)
        last_placement_vars = len(encoded["var_info"])
        last_clauses = len(encoded["clauses"])
        last_horizon = horizon
        examined_ii.append(ii)
        with Solver(name=solver, bootstrap_with=encoded["clauses"]) as sat_solver:
            sat = sat_solver.solve()
            sat_calls += 1
            if sat is True:
                selected = get_selected_literals(sat_solver.get_model(), encoded["var_info"], nodes)
                mapping = decode_mapping(selected, encoded["var_info"], ii, horizon)
                witness = {"ii": ii, "placements": [
                    {"node": node, "pe": pe, "cycle": time % ii, "time": time}
                    for node, (pe, time) in mapping.items()
                ]}
                metrics = {
                    "mii": mii, "lb": mii, "ub": ii, "horizon": last_horizon,
                    "placement_vars": last_placement_vars, "clauses": last_clauses,
                    "sat_calls": sat_calls, "unsat_calls": unsat_calls,
                    "examined_ii": examined_ii,
                    "proof_scope": "M_abstract_pre_RA_exact_min_ii",
                }
                return witness, metrics
            if sat is False:
                unsat_calls += 1
                continue
            return None, {
                "status": "UNKNOWN",
                "mii": mii, "lb": ii, "horizon": last_horizon,
                "placement_vars": last_placement_vars, "clauses": last_clauses,
                "sat_calls": sat_calls, "unsat_calls": unsat_calls,
                "examined_ii": examined_ii, "reason": "SAT_UNRESOLVED",
            }
    return None, {
        "status": "II_LIMIT",
        "mii": mii, "lb": max(mii, max_ii + 1), "horizon": last_horizon,
        "placement_vars": last_placement_vars, "clauses": last_clauses,
        "sat_calls": sat_calls, "unsat_calls": unsat_calls,
        "examined_ii": examined_ii,
        "reason": "Research Stage 4 exhausted the configured II range",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    problem_arguments(parser)
    parser.add_argument("--tool", choices=("lite", "research", "research-stage4"), required=True)
    parser.add_argument("--mapper-root", type=Path, required=True)
    parser.add_argument("--dependency-root", type=Path, action="append", default=[])
    parser.add_argument("--trial-id", required=True)
    args = parser.parse_args()
    candidate = json.loads(args.candidate.read_text())
    problem = load_problem(candidate, args.row, args.architecture, args.nodes, args.edges)
    sys.path.extend(str(root) for root in args.dependency_root)

    cap = candidate["maximum_accepted_ii"]
    metrics = {}
    if args.tool == "lite":
        witness = lite_mapping(args.mapper_root, args.edges, args.row)
    elif args.tool == "research":
        witness = research_mapping(args.mapper_root, problem, cap, candidate["research"]["solver"])
    else:
        witness, metrics = research_stage4_mapping(
            args.mapper_root, problem, cap, candidate["research"]["solver"]
        )

    report = {"trial_id": args.trial_id, "validation": "NOT_EVALUATED", **metrics}
    if witness is None:
        report.setdefault("status", "II_LIMIT")
        if "reason" not in report:
            report["reason"] = "Research exhausted the configured II range"
        if report.get("reason") == "SAT_UNRESOLVED":
            report["status"] = "UNKNOWN"
    elif witness["ii"] > cap:
        report.update(status="II_LIMIT", reason="Lite emitted a witness above the acceptance cap",
                      observed_ii=witness["ii"])
    else:
        Path("placement-witness.json").write_text(json.dumps(witness, indent=2) + "\n")
        report.update(status="MAPPED", ii=witness["ii"])
    Path("adapter-result.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()

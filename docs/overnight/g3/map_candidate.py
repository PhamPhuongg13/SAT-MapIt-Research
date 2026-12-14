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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    problem_arguments(parser)
    parser.add_argument("--tool", choices=("lite", "research"), required=True)
    parser.add_argument("--mapper-root", type=Path, required=True)
    parser.add_argument("--dependency-root", type=Path, action="append", default=[])
    parser.add_argument("--trial-id", required=True)
    args = parser.parse_args()
    candidate = json.loads(args.candidate.read_text())
    problem = load_problem(candidate, args.row, args.architecture, args.nodes, args.edges)
    sys.path.extend(str(root) for root in args.dependency_root)

    cap = candidate["maximum_accepted_ii"]
    if args.tool == "lite":
        witness = lite_mapping(args.mapper_root, args.edges, args.row)
    else:
        witness = research_mapping(args.mapper_root, problem, cap, candidate["research"]["solver"])

    report = {"trial_id": args.trial_id, "validation": "NOT_EVALUATED"}
    if witness is None:
        report.update(status="II_LIMIT", reason="Research exhausted the configured II range")
    elif witness["ii"] > cap:
        report.update(status="II_LIMIT", reason="Lite emitted a witness above the acceptance cap",
                      observed_ii=witness["ii"])
    else:
        Path("placement-witness.json").write_text(json.dumps(witness, indent=2) + "\n")
        report.update(status="MAPPED", ii=witness["ii"])
    Path("adapter-result.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()

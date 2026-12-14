"""Thin full-RA adapter for SAT-MapIt Original (4c2b0945) vs Research Stage 4 (solve_minimum_ii)."""

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_ra_witness import ROLES, load_ra_problem, require


def original_ra_mapping(mapper_root, file_map, registers, row_id, trial_id):
    sys.path.insert(0, str(mapper_root / "Mapper"))
    from main import Mapper, Parser, generateInstructions

    parser = Parser()
    parser.parseNodeFile(str(file_map["nodes"]))
    parser.parseEdgeFile(str(file_map["edges"]))
    parser.parseLiveInNodeFile(str(file_map["liveinnodes"]))
    parser.parseLiveOutNodeFile(str(file_map["liveoutnodes"]))
    parser.parseLiveInEdgeFile(str(file_map["livein_edges"]))
    parser.parseLiveOutEdgeFile(str(file_map["liveout_edges"]))
    parser.parseConstantsFile(str(file_map["constants"]))

    dfg = parser.getDFG()
    mapper = Mapper(4, 4, registers, dfg, row_id)
    mapper.findMapping()
    kernel = mapper.getKernel()
    if not kernel or not any(kernel.values()):
        return None, {"status": "UNKNOWN", "reason": "Original returned without a kernel"}

    ii = mapper.II
    require(type(ii) is int and ii > 0, "Original returned without positive II")
    times = {}
    for time, nodes in mapper.schedule.items():
        for node in nodes:
            require(node not in times, "duplicate node in Original schedule")
            times[node] = time
    seen_nodes = set()
    placements = []
    for cycle, row in kernel.items():
        for pe, node in row.items():
            require(node in times, "Original kernel node missing from schedule")
            require(node not in seen_nodes, "duplicate node in Original kernel")
            seen_nodes.add(node)
            placements.append({"node": node, "pe": pe, "cycle": cycle, "time": times[node]})
    require(seen_nodes == set(times), "Original kernel and schedule node sets differ")

    # Upstream RegisterAllocator/printAssembly may invoke exit(0) on coloring failure.
    # Write a fail-closed marker first; overwrite with MAPPED only if both return cleanly.
    Path("adapter-result.json").write_text(json.dumps({
        "trial_id": trial_id,
        "validation": "NOT_EVALUATED",
        "status": "UNKNOWN",
        "ii": ii,
        "reason": "Original exited inside RegisterAllocator or printAssembly before returning",
    }, indent=2) + "\n")

    instructions = generateInstructions(kernel, dfg)
    mapper.generateMapping(instructions)
    mapper.printAssembly()

    inst_rows = [
        {"node": inst.id, "pe": inst.pe, "cycle": inst.time,
         "registers": [inst.outreg, inst.opA, inst.opB, inst.muxflag]}
        for per_pe in instructions.values() for inst in per_pe
    ]
    witness = {
        "ii": ii,
        "register_count": registers,
        "placements": placements,
        "register_allocation_returned": True,
        "assembly_returned": True,
        "instructions": inst_rows,
    }
    return witness, {
        "status": "MAPPED",
        "ii": ii,
        "proof_scope": "original_first_sat_with_ra_and_assembly",
    }


def research_stage4_ra_mapping(mapper_root, problem, max_ii, registers, solver):
    sys.path.insert(0, str(mapper_root))
    from src.cgra_min_ii_verified import SEARCH_LIMIT_REACHED, solve_minimum_ii
    from src.register_allocator_verified import (
        STATUS_CONSERVATIVE_REJECT,
        STATUS_PROVEN_FEASIBLE,
        STATUS_PROVEN_INFEASIBLE,
        STATUS_TIMEOUT,
        STATUS_UNKNOWN,
        STATUS_UNSUPPORTED,
    )

    nodes, edges, connections = problem
    res = solve_minimum_ii(nodes, edges, connections, registers, max_II=max_ii, solver_name=solver)
    examined = res.get("examined_ii") or []
    last_per_ii = res.get("per_ii_results", {}).get(examined[-1], {}) if examined else {}
    metrics = {
        "mii": res.get("mII"),
        "horizon": last_per_ii.get("horizon"),
        "mappings_tested": res.get("mappings_tested"),
        "mappings_blocked": res.get("mappings_blocked"),
        "sat_time_seconds": res.get("sat_time_seconds"),
        "ra_time_seconds": res.get("ra_time_seconds"),
        "examined_ii": examined,
    }
    status = res.get("status")
    if status == STATUS_PROVEN_FEASIBLE:
        ii = res["minimum_ii"]
        mapping = res["mapping"]
        witness = {
            "ii": ii,
            "register_count": registers,
            "horizon": last_per_ii.get("horizon"),
            "placements": [
                {"node": n, "pe": pe, "cycle": t % ii, "time": t}
                for n, (pe, t) in mapping.items()
            ],
            "folded_mapping": {str(n): list(v) for n, v in res["folded_mapping"].items()},
            "register_allocation_status": res["register_allocation"]["status"],
        }
        metrics.update(lb=res.get("mII"), ub=ii, proof_scope="M_abstract_full_ra_exact_min_ii")
        return witness, {"status": "MAPPED", "ii": ii, **metrics}
    if status == SEARCH_LIMIT_REACHED:
        metrics.update(lb=max(res.get("mII") or 1, max_ii + 1),
                       reason=res.get("failure_reason") or "Stage 4 RA exhausted II cap")
        return None, {"status": "II_LIMIT", **metrics}
    if status == STATUS_PROVEN_INFEASIBLE:
        metrics.update(reason=res.get("failure_reason") or "Proven infeasible")
        return None, {"status": "PROVEN_INFEASIBLE", **metrics}
    mapped_status = "UNSUPPORTED" if status == STATUS_UNSUPPORTED else "UNKNOWN"
    if status in (STATUS_TIMEOUT, STATUS_CONSERVATIVE_REJECT, STATUS_UNKNOWN):
        mapped_status = "UNKNOWN"
    metrics.update(reason=res.get("failure_reason") or status)
    return None, {"status": mapped_status, **metrics}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--row", required=True)
    parser.add_argument("--architecture", type=Path, required=True)
    for role in ROLES:
        parser.add_argument(f"--{role.replace('_', '-')}", type=Path, required=True)
    parser.add_argument("--registers", type=int, required=True)
    parser.add_argument("--tool", choices=("original", "research-stage4-ra"), required=True)
    parser.add_argument("--mapper-root", type=Path, required=True)
    parser.add_argument("--dependency-root", type=Path, action="append", default=[])
    parser.add_argument("--trial-id", required=True)
    args = parser.parse_args()

    candidate = json.loads(args.candidate.read_text())
    file_map = {role: getattr(args, role) for role in ROLES}
    problem = load_ra_problem(candidate, args.row, args.architecture, file_map, register_count=args.registers)
    sys.path.extend(str(root) for root in args.dependency_root)

    cap = candidate["maximum_accepted_ii"]
    if args.tool == "original":
        witness, report_extra = original_ra_mapping(
            args.mapper_root, file_map, args.registers, args.row, args.trial_id
        )
    else:
        witness, report_extra = research_stage4_ra_mapping(
            args.mapper_root, problem, cap, args.registers, candidate["research"]["solver"]
        )

    report = {"trial_id": args.trial_id, "validation": "NOT_EVALUATED", **report_extra}
    if witness is not None and witness["ii"] > cap:
        report.update(status="II_LIMIT", reason="Witness II exceeded cap", observed_ii=witness["ii"])
        witness = None
    if witness is not None:
        Path("placement-witness.json").write_text(json.dumps(witness, indent=2) + "\n")
    Path("adapter-result.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()

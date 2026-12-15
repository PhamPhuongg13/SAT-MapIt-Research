"""Stage 6 V3 adapter: same loader, witness format, validator and measurement scope as the V2 adapter.

Kept separate from ``stage6_v2_adapter.py`` so the V2 entrypoint stays byte-identical.
"""

import argparse
from pathlib import Path
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stage6_inputs import add_input_arguments, load_problem
from stage6_v2_adapter import _format_a1_witness, slots
from supervisor import atomic_json


V3_VARIANTS = {
    "v3_adaptive": "adaptive",
    "v3_eager": "always_eager",
    "v3_lazy": "always_lazy",
    "v3_interval": "eager_interval",
}


def solve_problem_v3(problem, args):
    from src.cgra_v3_research import solve_v3_adaptive_min_ii
    from src.register_allocator_verified import STATUS_PROVEN_FEASIBLE

    nodes, edges, links = tuple(problem.nodes), tuple(tuple(e) for e in problem.edges), problem.neighbors
    registers = args.registers if args.model == "a1" else None
    started = perf_counter()
    res = solve_v3_adaptive_min_ii(
        nodes, edges, links, register_count=registers, min_ii=1, max_ii=args.max_ii,
        ra_timeout_seconds=args.ra_timeout if args.model == "a1" else 25.0,
        policy_override=V3_VARIANTS[args.variant],
    )
    elapsed = perf_counter() - started
    trace = res.get("runtime_feature_trace", {})
    report = {
        "examined_ii": sorted(trace.get("policy_decisions", {})), "mappings_tested": 0,
        "sat_time_seconds": None, "ra_time_seconds": None, "solve_total_seconds": elapsed,
        "failure_reason": None, "runtime_feature_trace": trace,
        "lb": res.get("certified_lb"),
    }
    if res["status"] == STATUS_PROVEN_FEASIBLE:
        ii = res["minimum_ii"]
        report.update(status="MAPPED", proof_claim="EXACT_MINIMUM_II_BY_REVIEWED_SEARCH", ii=ii, ub=ii)
        if args.model == "a0":
            return report, {"ii": ii, "placements": slots(res["mapping"], ii)}
        return report, _format_a1_witness(
            ii, registers, res["horizon"], res["mapping"], res["folded_mapping"], res["register_allocation"])
    status = {"SEARCH_LIMIT_REACHED": "II_LIMIT", "TIMEOUT": "TIMEOUT"}.get(res["status"], "UNKNOWN")
    report.update(status=status, failure_reason=str(res["status"]))
    return report, None


def main():
    started = perf_counter()
    parser = argparse.ArgumentParser(description=__doc__)
    add_input_arguments(parser)
    parser.add_argument("--mapper-root", type=Path, required=True)
    parser.add_argument("--dependency-root", type=Path, action="append", required=True)
    parser.add_argument("--trial-id", required=True)
    parser.add_argument("--variant", choices=sorted(V3_VARIANTS), required=True)
    parser.add_argument("--ra-timeout", type=float)
    args = parser.parse_args()
    if args.model == "a0" and args.ra_timeout is not None:
        parser.error("A0 does not accept --ra-timeout")
    if args.model == "a1" and not (args.ra_timeout is not None and args.ra_timeout > 0):
        parser.error("A1 requires a positive per-allocation timeout")
    problem = load_problem(args)
    sys.path.insert(0, str(args.mapper_root))
    sys.path.extend(str(root) for root in args.dependency_root)
    report, witness = solve_problem_v3(problem, args)
    if witness is not None:
        atomic_json(Path("placement-witness.json"), witness)
    report.update(trial_id=args.trial_id, variant=args.variant, model=args.model,
                  measurement_scope="input_load_to_adapter_output",
                  inner_elapsed_s=perf_counter() - started)
    atomic_json(Path("adapter-result.json"), report)


if __name__ == "__main__":
    main()

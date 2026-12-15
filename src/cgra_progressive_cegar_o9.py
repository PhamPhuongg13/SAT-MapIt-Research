"""Progressive preservation refinement for the V3 exact minimum-II search."""

from collections import Counter, defaultdict

from src.cgra_compact_o456 import iter_compact_c3_clauses
from src.cgra_encoding_stage6 import _iter_preservation_violations
from src.cgra_min_ii_verified import _check_int
from src.cgra_v3_research import solve_v3_adaptive_min_ii
from src.register_allocator_verified import STATUS_TIMEOUT

PROMOTIONS = ("factorized", "threshold")


def solve_progressive_min_ii(
    nodes, edges, connections, register_count=None, *,
    promotion="threshold", promote_after=2, max_refinements=None, **kwargs,
):
    """Promote an edge/source group after repeated violations at the same II."""
    if promotion not in PROMOTIONS:
        raise ValueError(f"unknown promotion: {promotion}")
    _check_int(promote_after, 1, "promote_after")
    if max_refinements is not None:
        _check_int(max_refinements, 0, "max_refinements")

    def start(solver, placements, info, edges, links, ii, next_var, trace):
        deferred = {}
        edges = tuple(dict.fromkeys(edges))
        for clause in iter_compact_c3_clauses(
            placements, info, edges, links, ii, next_var, deferred=deferred,
        ):
            solver.add_clause(clause)
        hits = Counter()
        metrics = trace.setdefault("progressive", {})[ii] = {
            "rounds": 0, "promotions": 0, "promotion_clauses": 0,
        }

        def refine(chosen):
            violations = defaultdict(set)
            for edge, source, cut in _iter_preservation_violations(chosen, info, edges, ii):
                violations[edge, source].add(cut)
            if not violations:
                return False
            if max_refinements is not None and metrics["rounds"] >= max_refinements:
                return STATUS_TIMEOUT
            metrics["rounds"] += 1
            for (edge, source), cuts in violations.items():
                group = edge, source
                hits[group] += 1
                assert hits[group] <= promote_after, "eager preservation group still violated"
                if hits[group] == promote_after:
                    metrics["promotions"] += 1
                    for clause in deferred["promote"](*edge[1:], source, promotion == "threshold"):
                        solver.add_clause(clause)
                        metrics["promotion_clauses"] += 1
                else:
                    for cut in sorted(cuts):
                        solver.add_clause(list(cut))
                        trace["cegar_cuts"] += 1
            return True

        return refine

    return solve_v3_adaptive_min_ii(
        nodes, edges, connections, register_count, policy_override="always_eager",
        progressive_c3=start, **kwargs,
    )

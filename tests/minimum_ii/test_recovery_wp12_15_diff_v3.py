"""Differential, metamorphic, and independently witnessed DFG sweep (REC-WP12-15)."""

from collections import Counter
from itertools import permutations
import importlib.util
import json
from pathlib import Path
import random
import subprocess

from src.cgra_bounded_oracle import BOUNDED_UNRESOLVED, fixed_ii_witness, minimum_ii_oracle
from src.cgra_compact_o456 import solve_compact_min_ii
from src.cgra_o6_progressive import solve_o6_progressive_min_ii
from src.cgra_portfolio_marathon import solve_portfolio_min_ii
from src.cgra_progressive_cegar_o9 import solve_progressive_min_ii
from src.cgra_v3_research import solve_v3_adaptive_min_ii
from src.register_allocator_verified import STATUS_PROVEN_FEASIBLE


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/correctness_recovery/20261216t0254z"
SEED = 202612160254
LINKS = {0: {1}, 1: {0}}
CONFIGS = (("A0", None), *(('A1', r) for r in (0, 1, 2, 4)))
NAMES = ("O0_v3_eager", "O6", "O9", "O6-Prog", "O19->O6-Prog Portfolio")


def _canonical(nodes, edges):
    """Canonicalize up to relabeling; n is capped at six, so exhaustive is tiny."""
    best = None
    for order in permutations(range(len(nodes))):
        remap = {nodes[i]: order[i] for i in range(len(nodes))}
        key = tuple(sorted((remap[u], remap[v], d) for u, v, d in edges))
        if best is None or key < best:
            best = key
    return len(nodes), best


def _graphs(count=100, seed=SEED):
    rng = random.Random(seed)
    seen, graphs = set(), []

    def add(nodes, edges, tags=()):
        edges = tuple(sorted(set(edges)))
        key = _canonical(nodes, edges)
        if key not in seen:
            seen.add(key)
            graphs.append({"graph_id": f"g{len(graphs):03d}", "nodes": tuple(nodes),
                           "edges": edges, "tags": list(tags), "canonical": repr(key)})

    # Deliberate coverage before seeded random structures.
    add((0,), (), ("isolated", "disconnected"))
    add((0,), ((0, 0, 1),), ("positive_self_recurrence",))
    add((0, 1), ((0, 1, 0),), ("zero_distance", "dag"))
    add((0, 1, 2), ((0, 1, 1), (0, 2, 2)), ("fanout", "asymmetric"))
    add((0, 1, 2, 3), ((0, 1, 1), (1, 2, 1), (2, 3, 1), (3, 0, 3)), ("cycle", "distance_3_plus"))
    add((0, 1, 2, 3), tuple((u, v, 1) for u in range(4) for v in range(4) if u != v), ("dense",))
    add((0, 1, 2, 3), ((0, 1, 0), (2, 3, 2)), ("disconnected", "mixed_distance"))
    add((0, 1, 2, 3, 4), ((0, 1, 1), (0, 2, 1), (0, 3, 2), (0, 4, 3)), ("fanout",))
    add((0, 1, 2), ((0, 0, 2), (0, 1, 0), (1, 2, 3)), ("self_recurrence", "zero_distance"))

    attempts = 0
    while len(graphs) < count:
        attempts += 1
        n = rng.randint(1, 6)
        nodes = tuple(range(n))
        possible = [(u, v) for u in nodes for v in nodes]
        density = rng.choice((0.12, 0.22, 0.35, 0.55, 0.8))
        edges = []
        for u, v in possible:
            if rng.random() < density:
                distance = rng.choice((0, 1, 2, 3, 4))
                # Zero-distance dependencies must form a DAG for these solver APIs.
                if distance == 0 and u >= v:
                    distance = rng.choice((1, 2, 3, 4))
                edges.append((u, v, distance))
        if not edges and attempts % 3:
            continue
        tags = []
        if any(u == v and d > 0 for u, v, d in edges): tags.append("positive_self_recurrence")
        if any(d == 0 for _, _, d in edges): tags.append("zero_distance")
        if any(d >= 3 for _, _, d in edges): tags.append("distance_3_plus")
        if not edges: tags.append("disconnected")
        if any(u == v for u, v, _ in edges): tags.append("recurrence")
        if all(u != v for u, v, _ in edges): tags.append("dag_candidate")
        if len(edges) >= max(3, n * (n - 1) // 2): tags.append("dense")
        if len({u for u, _, _ in edges}) < n: tags.append("fanout_or_isolated")
        add(nodes, edges, tags)
        if attempts > 10000:
            raise AssertionError("could not generate enough non-isomorphic graphs")
    assert len({g["canonical"] for g in graphs}) == count
    return graphs


def _solve(nodes, edges, registers):
    args = (nodes, edges, LINKS, registers)
    return {
        NAMES[0]: solve_v3_adaptive_min_ii(*args, max_ii=4, policy_override="always_eager"),
        NAMES[1]: solve_compact_min_ii(*args, max_ii=4, variant="O6"),
        NAMES[2]: solve_progressive_min_ii(*args, max_ii=4, promotion="threshold"),
        NAMES[3]: solve_o6_progressive_min_ii(*args, max_ii=4),
        NAMES[4]: solve_portfolio_min_ii(*args, max_ii=4, max_temporal_checks=4, fallback="o19_o6prog"),
    }


def _modules():
    def load(name, path):
        spec = importlib.util.spec_from_file_location(name, ROOT / path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    strict = load("wp12_15_strict_ra_validator", "docs/overnight/independent_review/remediation/strict_ra_validator.py")
    stage6 = load("wp12_15_stage6_validator", "docs/overnight/supervisor/stage6_validator.py")
    return strict, stage6


def _problem(strict, nodes, edges):
    return strict.ProblemSpec(list(nodes), {n: "add" for n in nodes}, [], list(edges), set(), set(), [], [], {},
                              {pe: {((pe // 4 + dr) % 4) * 4 + ((pe % 4 + dc) % 4)
                                    for dr, dc in ((0, 1), (0, -1), (1, 0), (-1, 0))}
                               for pe in range(16)})


def _witness(nodes, mapping, ii, horizon=None, folded=None, allocation=None, registers=None):
    horizon = max((time for _, time in mapping.values()), default=0) + 1 if horizon is None else horizon
    folded = folded or {node: (pe, (time - horizon) % ii, (horizon - 1 - time) // ii)
                        for node, (pe, time) in mapping.items()}

    def jsonable(value):
        if isinstance(value, dict):
            return {str(key): jsonable(item) for key, item in value.items()}
        if isinstance(value, (tuple, list)):
            return [jsonable(item) for item in value]
        return value

    return {
        "ii": ii,
        "placements": [{"node": n, "pe": pe, "cycle": t % ii, "time": t} for n, (pe, t) in mapping.items()],
        "horizon": horizon,
        "folded_mapping": {str(n): list(v) for n, v in folded.items()},
        "register_count": registers,
        "allocation": ({**jsonable({k: v for k, v in allocation.items() if k != "assignments"}),
                        "assignments": [{"edge": list(edge), **jsonable(value)}
                                        for edge, value in allocation.get("assignments", {}).items()]}
                       if allocation else allocation),
    }


def _validate_sat(strict, stage6, problem, nodes, edges, model, registers, ii, result, mapping=None):
    mapping = result.get("mapping") if mapping is None else mapping
    assert mapping and set(mapping) == set(nodes)
    witness = _witness(nodes, mapping, ii, result.get("horizon"), result.get("folded_mapping"),
                       result.get("register_allocation"), registers)
    strict.validate_abstract_placement(problem, witness, max_ii=4)
    # Every witness carries a coherent finite horizon and the independently defined fold.
    expected_folded = {str(n): [pe, (t - witness["horizon"]) % ii, (witness["horizon"] - 1 - t) // ii]
                       for n, (pe, t) in mapping.items()}
    assert witness["horizon"] > max(t for _, t in mapping.values())
    assert witness["folded_mapping"] == expected_folded
    if model == "A1":
        assert result["status"] == STATUS_PROVEN_FEASIBLE
        strict.validate_strict_witness(problem, witness, registers, "research-stage4-ra", max_ii=4)
        # Stage 6's native edge-file contract only represents distances 0/1.
        if all(distance in (0, 1) and source != destination
               for source, destination, distance in edges):
            stage6.check_allocation(problem, witness, mapping, ii, registers)


def _metamorphic(strict, graphs):
    checks = []
    # Exercise all four transformations on six distinct graph shapes and both model families.
    for graph in graphs[:6]:
        nodes, edges = graph["nodes"], graph["edges"]
        for model, registers in (("A0", None), ("A1", 2)):
            base = minimum_ii_oracle(nodes, edges, LINKS, model=model, registers=registers, max_ii=4)
            assert base != BOUNDED_UNRESOLVED
            witness = fixed_ii_witness(nodes, edges, LINKS, base, model=model, registers=registers) if base else None
            if witness:
                min_time = min(t for _, t in witness.values())
                witness = {n: (pe, t - min_time) for n, (pe, t) in witness.items()}
            renaming = {n: 101 + 13 * i for i, n in enumerate(nodes)}
            renamed = tuple(renaming[n] for n in nodes)
            renamed_edges = tuple((renaming[u], renaming[v], d) for u, v, d in edges)
            assert minimum_ii_oracle(renamed, renamed_edges, LINKS, model=model, registers=registers, max_ii=4) == base
            checks.append({"graph_id": graph["graph_id"], "model": model, "invariant": "node_relabeling", "passed": True})

            assert minimum_ii_oracle(nodes, tuple(reversed(edges)), LINKS, model=model, registers=registers, max_ii=4) == base
            checks.append({"graph_id": graph["graph_id"], "model": model, "invariant": "dependency_order_permutation", "passed": True})

            swapped_links = {0: {1}, 1: {0}}
            assert minimum_ii_oracle(nodes, edges, swapped_links, model=model, registers=registers, max_ii=4) == base
            if witness and witness != BOUNDED_UNRESOLVED:
                swapped = {n: (1 - pe, t) for n, (pe, t) in witness.items()}
                strict.validate_abstract_placement(_problem(strict, nodes, edges),
                    _witness(nodes, swapped, base), max_ii=4)
            checks.append({"graph_id": graph["graph_id"], "model": model, "invariant": "topology_automorphism", "passed": True})

            if witness and witness != BOUNDED_UNRESOLVED:
                shift = 2 * base + 3
                translated = {n: (pe, t + shift) for n, (pe, t) in witness.items()}
                shifted_witness = _witness(nodes, translated, base)
                strict.validate_abstract_placement(_problem(strict, nodes, edges), shifted_witness, max_ii=4)
            checks.append({"graph_id": graph["graph_id"], "model": model, "invariant": "global_time_translation", "passed": True})
    return checks


def test_differential_fuzz_v3_and_metamorphic_validation():
    graphs = _graphs()
    assert len(graphs) == 100 and all(1 <= len(g["nodes"]) <= 6 for g in graphs)
    strict, stage6 = _modules()
    counts = Counter()
    oracle_counts = Counter()
    rows, mismatches = [], []
    for graph in graphs:
        nodes, edges = graph["nodes"], graph["edges"]
        problem = _problem(strict, nodes, edges)
        for model, registers in CONFIGS:
            counts["configuration_count"] += 1
            oracle = minimum_ii_oracle(nodes, edges, LINKS, model=model, registers=registers, max_ii=4)
            if oracle == BOUNDED_UNRESOLVED:
                oracle_counts["unresolved_count"] += 1
            elif oracle is None:
                oracle_counts["unsat_count"] += 1
            else:
                oracle_counts["sat_count"] += 1
            oracle_map = (fixed_ii_witness(nodes, edges, LINKS, oracle, model=model, registers=registers)
                          if oracle not in (None, BOUNDED_UNRESOLVED) else None)
            if oracle_map == BOUNDED_UNRESOLVED:
                oracle_counts["unresolved_count"] += 1
            elif oracle_map:
                # The oracle emits placements only; its A1 acceptance independently checks RA.
                min_time = min(t for _, t in oracle_map.values())
                oracle_map = {n: (pe, t - min_time) for n, (pe, t) in oracle_map.items()}
                strict.validate_abstract_placement(
                    problem, _witness(nodes, oracle_map, oracle), max_ii=4,
                )

            results = _solve(nodes, edges, registers)
            counts["solver_invocation_count"] += len(results)
            row = {"graph_id": graph["graph_id"], "canonical": graph["canonical"], "tags": graph["tags"],
                   "nodes": list(nodes), "edges": [list(e) for e in edges], "model": model,
                   "registers": registers, "oracle_minimum_ii": oracle, "solvers": {}}
            for name, result in results.items():
                status = result.get("status")
                ii = result.get("minimum_ii")
                sat = status == STATUS_PROVEN_FEASIBLE and ii is not None
                counts["sat_count" if sat else "unresolved_count" if status in ("UNKNOWN", "TIMEOUT", "UNSUPPORTED", "SEARCH_LIMIT_REACHED", BOUNDED_UNRESOLVED) else "unsat_count"] += 1
                row["solvers"][name] = {"status": status, "minimum_ii": ii,
                                        "unresolved_ii": result.get("unresolved_ii"),
                                        "mapping": result.get("mapping"),
                                        "portfolio_trace": result.get("portfolio_trace")}
                failed = (oracle != BOUNDED_UNRESOLVED and
                          ((oracle is None) != (not sat) or (sat and ii != oracle)))
                if sat:
                    _validate_sat(strict, stage6, problem, nodes, edges, model, registers, ii, result)
                    counts["witness_validation_count"] += 1
                if failed:
                    counts["mismatch_count"] += 1
                    mismatches.append({"graph_id": graph["graph_id"], "model": model,
                                       "registers": registers, "solver": name,
                                       "oracle": oracle, "status": status, "minimum_ii": ii})
            rows.append(row)

    metamorphic = _metamorphic(strict, graphs)
    execution_sha = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip()
    summary = {
        "execution_sha": execution_sha,
        "pinned_sha": "f4bf7152a76d8b443bbeff2317b5ced824acd751",
        "seed": SEED,
        "oracle": "src.cgra_bounded_oracle.minimum_ii_oracle (bounded absolute-time independent search)",
        "topology": {"connections": {str(k): sorted(v) for k, v in LINKS.items()}, "max_ii": 4},
        "unique_graph_count": len(graphs),
        "oracle_sat_count": oracle_counts["sat_count"],
        "oracle_unsat_count": oracle_counts["unsat_count"],
        "oracle_unresolved_count": oracle_counts["unresolved_count"],
        **{key: counts[key] for key in ("configuration_count", "solver_invocation_count", "sat_count",
                                         "unsat_count", "unresolved_count", "witness_validation_count",
                                         "mismatch_count")},
        "solver_names": list(NAMES),
        "results": rows,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "DIFFERENTIAL_ORACLE_V3_RESULTS.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    (OUT / "METAMORPHIC_VALIDATION_RESULTS.json").write_text(json.dumps({
        "execution_sha": execution_sha, "unique_graph_count": len(graphs),
        "invariant_check_count": len(metamorphic), "all_passed": all(c["passed"] for c in metamorphic),
        "invariants": metamorphic,
    }, indent=2, sort_keys=True) + "\n")
    assert not mismatches, f"REC-WP12-15 found {len(mismatches)} differential mismatch(es)"

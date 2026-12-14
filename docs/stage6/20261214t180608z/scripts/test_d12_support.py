"""Candidate-side bounded projection check against the absolute-time oracle."""
from itertools import product

from pysat.solvers import Solver

from d12_support import encode_c3_relation
from src.cgra_fixed_ii_verified import build_fixed_ii_problem, decode_mapping
from src.cgra_verified import encode_C1, encode_C2
from src.fixed_ii_reference import validate_mapping


def test_projection():
    fixtures = (
        ("empty", (), (), {0: set()}, 1),
        ("self", (0,), ((0, 0, 1),), {0: {1}, 1: set()}, 3),
        ("empty support", (0,), ((0, 0, 2),), {0: set()}, 2),
        ("directed", (0, 1), ((0, 1, 0),), {0: {1}, 1: set()}, 2),
        ("distance 2", (0, 1), ((0, 1, 2),), {0: {1}, 1: set()}, 2),
        ("preservation", (0, 1, 2), ((0, 1, 1),), {0: {1}, 1: set()}, 3),
        ("multiple edges", (0, 1, 2), ((0, 1, 0), (0, 2, 1), (1, 2, 0)), {0: {1}, 1: {0}}, 2),
    )
    total = 0
    preservation_rejections = 0
    for name, nodes, edges, connections, ii in fixtures:
        baseline = build_fixed_ii_problem(nodes, edges, connections, ii)
        info, horizon = baseline["var_info"], baseline["horizon"]
        # V1's L is built only from primary placements.
        placements = {node: [literal for literal, meta in info.items() if meta[0] == node] for node in nodes}
        c1, next_var = encode_C1(placements, len(info) + 1)
        common = c1 + encode_C2(placements, info, ii, nodes)
        maps = list(product(*(placements[node] for node in nodes)))
        expected = []
        for assumptions in maps:
            mapping = decode_mapping(assumptions, info, ii, horizon)
            ok, reasons = validate_mapping(nodes, edges, connections, ii, mapping)
            preservation_rejections += sum(r["kind"] == "preservation" for r in reasons)
            expected.append(ok)
        formulas = {"v1": baseline["clauses"]}
        for mode in ("support", "bidirectional", "forbidden"):
            clauses, after = encode_c3_relation(placements, info, edges, connections, ii, next_var, mode=mode)
            assert after == next_var
            formulas[mode] = common + clauses
        for mode, cnf in formulas.items():
            with Solver(name="g3", bootstrap_with=cnf) as solver:
                for assumptions, ok in zip(maps, expected, strict=True):
                    assert solver.solve(assumptions=list(assumptions)) == ok, (name, mode, assumptions)
            total += len(maps)
            print(f"{name},{mode},{len(cnf)},{sum(map(len, cnf))},{len(maps)},{sum(expected)}")
    assert preservation_rejections
    print(f"{total} projection comparisons, {preservation_rejections} observed preservation failures in the oracle.")


if __name__ == "__main__":
    test_projection()

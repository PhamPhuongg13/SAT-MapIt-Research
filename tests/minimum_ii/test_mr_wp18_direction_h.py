"""Direction H exactness checks and small oracle differential suite."""
from src.cgra_bounded_oracle import minimum_ii_oracle
from src.cgra_direction_h_quotient import encoding_cost, exact_twin_groups
from src.cgra_symmetry_breaking import solve_o6_sb_min_ii


def test_twin_cnf_cost_and_non_twin_controls():
    ladder = encoding_cost(4, 12, "ladder")
    pairwise = encoding_cost(4, 12, "pairwise")
    assert ladder["primary_vars"] == pairwise["primary_vars"] == 48
    assert ladder["auxiliary_vars"] > 0 and pairwise["auxiliary_vars"] == 0
    assert pairwise["clauses"] > ladder["clauses"]
    star = [0, 1, 2, 3, 4]
    assert (1, 2, 3, 4) in exact_twin_groups(star, [(0, n, 0) for n in star[1:]])
    # A near-isomorphic control: one leaf's edge distance differs.
    assert (1, 2, 3, 4) not in exact_twin_groups(
        star, [(0, 1, 0), (0, 2, 0), (0, 3, 0), (0, 4, 1)]
    )


def test_differential_oracle_20_cases():
    links = {0: {1}, 1: {0}}
    for n in range(2, 7):
        cases = [
            (list(range(n)), [(0, i, 0) for i in range(1, n)], "A0", None),
            (list(range(n)), [(i, i + 1, 0) for i in range(n - 1)], "A0", None),
            (list(range(n)), [(0, i, i % 2) for i in range(1, n)], "A1", 1),
            (list(range(n)), [(0, i, 0) for i in range(1, n - 1)] + [(n - 2, n - 1, 1)], "A1", 2),
        ]
        for nodes, edges, model, regs in cases:
            expected = minimum_ii_oracle(nodes, edges, links, model=model,
                                         registers=regs, max_ii=3)
            actual = solve_o6_sb_min_ii(
                nodes, edges, links, regs, min_ii=1, max_ii=3,
                enable_twin_sb=True, enable_stab_sb=False, ra_timeout_seconds=1,
            )["minimum_ii"]
            assert actual == expected, (nodes, edges, model, expected, actual)

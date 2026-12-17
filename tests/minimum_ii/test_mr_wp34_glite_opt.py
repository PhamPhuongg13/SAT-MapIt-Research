"""WP34 G-Lite v2 soundness and overhead regressions."""

from src.cgra_bounded_oracle import minimum_ii_oracle
import src.cgra_direction_g_selective as glite


def test_v2_never_prunes_oracle_feasible_ii_on_symmetric_and_asymmetric_links():
    topologies = (
        {0: {1}, 1: {0}},
        {0: {1, 2}, 1: {0, 2}, 2: {0, 1}},
        {0: {1}, 1: {2}, 2: {0}},
        {0: {1}, 1: {0, 2}, 2: {1}},
    )
    for links in topologies:
        n = len(links)
        nodes = list(range(min(n, 4)))
        edge_sets = (
            [(0, i, 0) for i in range(1, len(nodes))],
            [(i, i + 1, 0) for i in range(len(nodes) - 1)],
            [(0, 1, 0), (1, 2, 1)] if len(nodes) > 2 else [(0, 1, 0)],
        )
        for edges in edge_sets:
            oracle = minimum_ii_oracle(nodes, edges, links, model="A0", max_ii=5)
            bound = glite.certified_fanout_lower_bound_v2(nodes, edges, links, 1, 5)
            assert bound <= oracle, (links, edges, bound, oracle)


def test_budget_exhaustion_uses_exact_fallback(monkeypatch):
    nodes = list(range(5))
    edges = [(0, i, 0) for i in range(1, 5)]
    links = {0: {1}, 1: {0, 2}, 2: {1, 3}, 3: {2, 4}, 4: {3}}
    domains, _, _ = glite.tight_offset_time_domains(nodes, edges, 3)
    expected = glite._producer_capacity(0, set(nodes[1:]), edges, links, 3, domains)
    monkeypatch.setattr(glite, "_matching_size_budgeted", lambda candidates: None)
    actual = glite._producer_capacity_v2(0, set(nodes[1:]), edges, links, 3, domains)
    assert actual == expected


def test_matching_cache_uses_only_identical_induced_views(monkeypatch):
    calls = []
    exact = glite._matching_size_budgeted
    monkeypatch.setattr(glite, "_matching_size_budgeted",
                        lambda candidates: (calls.append(candidates) or exact(candidates)))
    nodes = [0, 1, 2]
    edges = [(0, 1, 0), (0, 2, 0)]
    links = {0: set()}
    domains = {0: {0}, 1: {0}, 2: {0}}
    capacity = glite._producer_capacity_v2(0, {1, 2}, edges, links, 3, domains)
    assert capacity == 0
    assert len(calls) == 1  # Three overwrite views induce the same empty graph.


def test_easy_normal_fanouts_skip_matching(monkeypatch):
    def unexpected(*args, **kwargs):
        raise AssertionError("matching should be skipped for non-bottleneck fanout")

    monkeypatch.setattr(glite, "_matching_size_budgeted", unexpected)
    monkeypatch.setattr(glite, "_matching_size", unexpected)
    links = {pe: {((pe - 1) % 4), ((pe + 1) % 4)} for pe in range(4)}
    for nodes, edges in (
        (list(range(6)), [(0, 4, 0), (0, 3, 0), (1, 2, 0), (2, 1, 1),
                          (3, 4, 0), (4, 5, 0), (4, 0, 1)]),
        (list(range(4)), [(0, 1, 0), (1, 2, 0), (2, 3, 0)]),
    ):
        glite.certified_fanout_lower_bound_v2(nodes, edges, links, 1, 4)


def test_only_large_bottlenecks_reach_matching(monkeypatch):
    calls = []
    exact = glite._producer_capacity_v2
    monkeypatch.setattr(glite, "_producer_capacity_v2",
                        lambda *args: (calls.append(args[0]) or exact(*args)))
    links = {pe: {(pe - 1) % 8, (pe + 1) % 8} for pe in range(8)}
    nodes = list(range(5))
    edges = [(0, leaf, 0) for leaf in nodes[1:]]
    glite.certified_fanout_lower_bound_v2(nodes, edges, links, 3, 3)
    assert calls == [0]


def test_pure_star_v2_constructs_before_general_backend(monkeypatch):
    def unexpected(*args, **kwargs):
        raise AssertionError("pure-star construction should return first")

    monkeypatch.setattr(glite, "certified_fanout_lower_bound_v2", unexpected)
    links = {0: {1, 2}, 1: {0, 2}, 2: {0, 1}}
    result = glite.solve_direction_g_lite_v2_min_ii(
        [0, 1, 2], [(0, 1, 0), (0, 2, 0)], links, max_ii=4
    )
    assert result["minimum_ii"] is not None
    assert result["runtime_feature_trace"]["direction_g_v2"]["primary_backend"] == "pure_star_construct"

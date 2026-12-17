"""Direction G structural dispatch and exactness regression checks."""

import itertools
import json
import subprocess
import sys
from pathlib import Path

from src.cgra_bounded_oracle import minimum_ii_oracle
from src.cgra_direction_g_selective import solve_direction_g_min_ii, structural_features

ROOT = Path(__file__).resolve().parents[2]
T2 = {0: {1}, 1: {0}}


def _cases():
    cases = []
    for n in range(2, 6):
        nodes = list(range(n))
        for shape in ("chain", "star", "fork"):
            if shape == "chain":
                edges = [(i, i + 1, 0) for i in range(n - 1)]
            elif shape == "star":
                edges = [(0, i, 0) for i in range(1, n)]
            else:
                edges = [(0, i, i % 2) for i in range(1, n)]
            cases.append((nodes, edges))
    for mask in range(13):
        code = mask
        edges = []
        for u, v in ((0, 1), (1, 2), (0, 2)):
            digit, code = code % 3, code // 3
            if digit:
                edges.append((u, v, digit - 1))
        cases.append(([0, 1, 2], edges))
    assert len(cases) == 25
    return cases


def test_differential_oracle_25_cases_a0_a1():
    for nodes, edges in _cases():
        for model, regs in (("A0", None), ("A1", 2)):
            expected = minimum_ii_oracle(nodes, edges, T2, model=model, registers=regs, max_ii=5)
            actual = solve_direction_g_min_ii(nodes, edges, T2, regs, min_ii=1, max_ii=5,
                                              ra_timeout_seconds=2)
            assert actual["minimum_ii"] == expected, (nodes, edges, model, expected, actual)


def test_star_construction_and_exact_fallback(monkeypatch):
    nodes, edges = ["h", "x", "y"], [("h", "x", 0), ("h", "y", 0)]
    direct = solve_direction_g_min_ii(nodes, edges, T2, min_ii=1, max_ii=5)
    assert direct["minimum_ii"] == 2
    assert direct["runtime_feature_trace"]["direction_g"]["primary_backend"] == "pure_star_construct"
    from src import cgra_direction_g_selective as g
    monkeypatch.setattr(g, "solve_fanout_aware_min_ii", lambda *a, **k: {"minimum_ii": None})
    fallback = solve_direction_g_min_ii(nodes, edges, T2, min_ii=1, max_ii=5)
    assert fallback["minimum_ii"] == 2
    assert fallback["runtime_feature_trace"]["direction_g"]["fallback"] == "pure_star_result_unresolved"


def test_dispatch_features_are_relabeling_invariant():
    nodes = ["a", "b", "c", "d", "e"]
    edges = [("a", "b", 0), ("a", "c", 0), ("a", "d", 0), ("a", "e", 0)]
    rename = dict(zip(nodes, [91, 7, 42, 3, 18]))
    renamed = [rename[n] for n in nodes]
    redges = [(rename[u], rename[v], d) for u, v, d in edges]
    f1 = structural_features(nodes, edges, T2)
    f2 = structural_features(renamed, redges, T2)
    assert f1 == f2
    assert f1["select_b2"] is f2["select_b2"]
    r1 = solve_direction_g_min_ii(nodes, edges, T2, min_ii=1, max_ii=5)
    r2 = solve_direction_g_min_ii(renamed, redges, T2, min_ii=1, max_ii=5)
    t1, t2 = r1["runtime_feature_trace"]["direction_g"], r2["runtime_feature_trace"]["direction_g"]
    assert (t1["primary_backend"], t1.get("b2_enabled")) == (t2["primary_backend"], t2.get("b2_enabled"))
    dense = structural_features([0, 1, 2, 3],
        [(u, v, 0) for u in range(4) for v in range(4) if u != v],
        {0: {1}, 1: {0}})
    assert dense["select_b2"] is False


def test_stab_ablation_preserves_optimum_and_reports_setting():
    nodes = [0, 1, 2, 3, 4]
    edges = [(0, 1, 0), (0, 2, 0), (0, 3, 1), (1, 4, 0), (2, 4, 0)]
    off = solve_direction_g_min_ii(nodes, edges, T2, min_ii=1, max_ii=5,
                                   mode="bbound", enable_stab_sb=False)
    on = solve_direction_g_min_ii(nodes, edges, T2, min_ii=1, max_ii=5,
                                  mode="bbound", enable_stab_sb=True)
    assert off["minimum_ii"] == on["minimum_ii"]
    assert off["runtime_feature_trace"]["direction_g"]["stab_enabled"] is False
    assert on["runtime_feature_trace"]["direction_g"]["stab_enabled"] is True


def test_stage6_validator_named_workloads(tmp_path):
    workloads = [
        ("near_star-24", "docs/autonomous_overnight/20261216t1630z/inputs/near_star-24.json"),
        ("high_fanout-24", "docs/official_experimental_campaign/20261216t0443z/inputs/high_fanout-24.json"),
        ("long_preservation-24", "docs/official_experimental_campaign/20261216t0443z/inputs/long_preservation-24.json"),
        ("sha11", "docs/official_experimental_campaign/20261216t0443z/inputs/sha11.json"),
    ]
    for name, source in workloads:
        out = tmp_path / name
        proc = subprocess.run([sys.executable, "-m", "src.cgra_a1_official_runner",
            "--input-json", str(ROOT / source), "--variant", "dir_g", "--model", "A1",
            "--max-ii", "12", "--wall-timeout", "90", "--ra-timeout", "5",
            "--output-dir", str(out)], cwd=ROOT, capture_output=True, text=True, timeout=100)
        assert proc.returncode == 0, proc.stdout + proc.stderr
        record = json.loads((out / "trial_record.json").read_text())
        assert record["independent_validation"] is True, (name, record)

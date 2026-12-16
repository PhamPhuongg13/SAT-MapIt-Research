"""Regression tests for the NIGHT-WP01 independent review findings."""

import json
import random
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from src import cgra_a1_official_runner as runner
from src import cgra_bt6_direction_a2_core as a2
from src import cgra_bt6_direction_b2_propagation as b2
from src import cgra_bt6_direction_c2_bounds as c2
from src import cgra_bt6_unified as unified
from src.cgra_bounded_oracle import BOUNDED_UNRESOLVED, minimum_ii_oracle


ROOT = Path(__file__).resolve().parents[2]


def test_b2_sentinel_excludes_producer_slot_and_prunes_five_consumers():
    nodes = list(range(6))
    edges = [(0, node, 0) for node in nodes[1:]]
    links = {0: {1, 2}, 1: set(), 2: set()}
    domains = {node: {(pe, time) for pe in links for time in (1, 2)}
               for node in nodes[1:]}
    domains[0] = {(0, 0)}
    assert not b2._supported((0, 0), 0, domains, edges, links, 2)
    result = b2.b2_propagate_domains(nodes, edges, links, 2, domains=domains)
    assert result["empty"]
    assert result["removed"] > 0


def test_c2_isolated_pe_topology_does_not_crash():
    list(c2._local_capacity_certificates(
        [0, 1], [(0, 1, 0)], {0: set(), 1: set()}, 1,
        ({}, {(0, 1): (1, 1)}),
    ))


@pytest.mark.parametrize("unresolved_ii", [1, 2, 3])
def test_a2_deadline_reports_first_unresolved_ii_and_reserves_fallback(
        monkeypatch, unresolved_ii):
    visited = []

    class Context:
        nodes = [0, 1]
        edges = [(0, 1, 0)]
        connections = {0: {1}, 1: set()}
        recurrence_lb = 1

    monkeypatch.setattr(a2, "_context", lambda *args: Context())
    monkeypatch.setattr(a2, "compute_res_ii", lambda *args: 1)

    def domains(nodes, edges, ii):
        if ii == unresolved_ii:
            raise a2._Unresolved("DECOMPOSITION_BUDGET")
        return None, None, None

    monkeypatch.setattr(a2, "tight_offset_time_domains", domains)

    def fallback(nodes, edges, links, registers, ii, seconds, ra_timeout):
        visited.append((ii, seconds, ra_timeout))
        return {"status": a2.STATUS_UNKNOWN, "minimum_ii": None,
                "unresolved_ii": ii, "reason": "fallback timeout"}

    monkeypatch.setattr(a2, "_o6_at_ii", fallback)
    monkeypatch.setattr(a2, "perf_counter", lambda: 0.0)
    result = a2._search([0, 1], [(0, 1, 0)], {0: {1}, 1: set()}, None,
                        1, 3, 10.0, 4.0)
    assert result["status"] == a2.STATUS_UNKNOWN
    assert result["unresolved_ii"] == unresolved_ii
    assert visited == [(unresolved_ii, 10.0, 4.0)]


def test_a2_fallback_payload_forwards_ra_timeout(monkeypatch):
    seen = {}

    class Completed:
        stdout = __import__("pickle").dumps({"status": "UNKNOWN"})

    def run(command, **kwargs):
        seen.update(kwargs)
        seen["payload"] = __import__("pickle").loads(kwargs["input"])
        return Completed()

    monkeypatch.setattr(a2.subprocess, "run", run)
    a2._o6_at_ii([0], [], {0: set()}, None, 1, 2.0, 0.25)
    assert seen["timeout"] == 2.0
    assert seen["payload"][-1] == 0.25


def test_a2_timeout_after_proving_one_ii_does_not_claim_remaining_range(monkeypatch):
    clock = [0.0]

    class Context:
        nodes = [0, 1]
        edges = [(0, 1, 0)]
        connections = {0: {1}, 1: set()}
        recurrence_lb = 1

    monkeypatch.setattr(a2, "_context", lambda *args: Context())
    monkeypatch.setattr(a2, "compute_res_ii", lambda *args: 1)
    monkeypatch.setattr(a2, "tight_offset_time_domains",
                        lambda *args: (_ for _ in ()).throw(a2._Unresolved("budget")))

    def fallback(*args):
        clock[0] = 10.0
        return {"status": a2.SEARCH_LIMIT_REACHED, "minimum_ii": None}

    monkeypatch.setattr(a2, "_o6_at_ii", fallback)
    monkeypatch.setattr(a2, "perf_counter", lambda: clock[0])
    result = a2._search([0, 1], [(0, 1, 0)], {0: {1}, 1: set()}, None,
                        1, 3, 10.0, 4.0)
    assert result["status"] == a2.STATUS_UNKNOWN
    assert result["unresolved_ii"] == 2


def test_factorial_b_only_uses_bound_constructor_then_o6(monkeypatch):
    calls = []

    def exact(*args, **kwargs):
        calls.append(("O6", kwargs))
        return {"status": "PROVEN_FEASIBLE", "minimum_ii": 1, "mapping": {}}

    def forbidden(*args, **kwargs):
        calls.append(("B_FULL", kwargs))
        raise AssertionError("B factor must not launch its exact fallback")

    monkeypatch.setattr(unified, "solve_compact_min_ii", exact)
    monkeypatch.setattr(unified, "solve_fanout_aware_min_ii", forbidden, raising=False)
    result = unified.solve_unified_min_ii(
        [0, 1, 2], [(0, 1, 0), (1, 2, 0)], {0: {1}, 1: {0}},
        mode="o6_factorial_0100", max_ii=3,
    )
    assert [name for name, _ in calls] == ["O6"]
    assert result["actual_execution_trace"] == ["B_CERTIFIED_BOUND", "O6_EXACT_FALLBACK"]


def test_factorial_b_star_early_exit_records_actual_constructor():
    result = unified.solve_unified_min_ii(
        [0, 1, 2], [(0, 1, 0), (0, 2, 0)], {0: {1, 2}, 1: {0}, 2: {0}},
        mode="o6_factorial_0100", max_ii=3,
    )
    assert result["status"] == "PROVEN_FEASIBLE"
    assert result["runtime_feature_trace"]["star_constructed"]
    assert result["actual_execution_trace"] == ["B_CERTIFIED_BOUND", "B_STAR_CONSTRUCTOR"]


def test_bound_only_uses_b_bound_then_unpruned_o6(monkeypatch):
    calls = []
    monkeypatch.setattr(unified, "solve_b2_min_ii",
                        lambda *a, **k: calls.append("B2") or {})
    monkeypatch.setattr(unified, "solve_compact_min_ii",
                        lambda *a, **k: calls.append(("O6", k)) or {"status": "UNKNOWN"})
    result = unified.solve_unified_min_ii(
        [0, 1, 2], [(0, 1, 0), (1, 2, 0)], {0: {1}, 1: {0}},
        mode="o6_bound_only", max_ii=3,
    )
    assert calls[0][0] == "O6"
    assert "B2" not in calls
    assert result["actual_execution_trace"] == ["B_CERTIFIED_BOUND", "O6_EXACT_FALLBACK"]


def test_worker_separates_verified_feasible_ii_from_minimum_claim(monkeypatch, tmp_path):
    monkeypatch.setattr(runner, "_load_input", lambda path: ({}, [0], [], {0: set()}, 1, 1))
    monkeypatch.setattr(runner, "_solve", lambda *a: {
        "status": "PROVEN_FEASIBLE", "minimum_ii": 2, "mapping": {0: (0, 0)},
        "horizon": 2, "folded_mapping": {0: (0, 0, 0)},
    })
    monkeypatch.setattr(runner, "_allocation_witness", lambda allocation: None)
    monkeypatch.setattr(runner.subprocess, "run", lambda *a, **k: SimpleNamespace(
        returncode=0, stdout='{"status":"VALID_PRE_RA_WITNESS"}\n', stderr=""))
    args = SimpleNamespace(input_json=tmp_path / "in.json", output_dir=tmp_path / "out",
                           model="A0", register_count=4, max_ii=3, ra_timeout=1,
                           temporal_budget_assignments=1, temporal_budget_seconds=1,
                           seed=1, wall_timeout=5, variant="o6")
    runner._worker(args)
    record = json.loads((args.output_dir / "_worker_result.json").read_text())
    assert record["verified_feasible_ii"] == 2
    assert record["independently_certified_minimum_ii"] is None


def test_worker_process_forwards_wall_timeout(monkeypatch, tmp_path):
    (tmp_path / "in.json").write_text("{}")
    seen = {}

    def tracked(command, **kwargs):
        seen["command"] = command
        seen["kwargs"] = kwargs
        return {
        "input_sha256": "x", "wall_time_seconds": 0, "worker_last_rss_bytes": 0,
        "worker_peak_rss_bytes": 0, "process_tree_peak_bytes": 0,
        "cgroup_peak_bytes": 0, "exit_status": 0, "timeout_reason": None,
        }

    monkeypatch.setattr(runner, "cgra_repro_runner", SimpleNamespace(run=tracked))
    monkeypatch.setattr(runner, "_load_input", lambda path: ({}, [], [], {0: set()}, 1, 1))
    monkeypatch.setattr(sys, "argv", ["runner", "--input-json", str(tmp_path / "in.json"),
                                      "--variant", "o6", "--model", "A0", "--wall-timeout", "7",
                                      "--output-dir", str(tmp_path / "out")])
    runner.main()
    assert seen["kwargs"]["timeout_seconds"] == 7
    index = seen["command"].index("--wall-timeout")
    assert seen["command"][index + 1] == "7.0"


def test_benchmark_smoke_keeps_trials_and_honors_variants_repetitions_timeout(tmp_path):
    output = tmp_path / "ledger"
    proc = subprocess.run([
        "/Users/vuphuongpham/Desktop/SAT-MapIt-Research/.venv/bin/python",
        "scripts/run_bt_wp06_benchmark.py", "--smoke", "--variants", "o6_b", "o6_a2",
        "--repetitions", "2", "--timeout", "20", "--max-ii", "4",
        "--output-prefix", str(output),
    ], cwd=ROOT, capture_output=True, text=True, timeout=60)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    rows = [json.loads(line) for line in output.with_suffix(".jsonl").read_text().splitlines()]
    assert len(rows) == 4
    assert {row["variant"] for row in rows} == {"o6_b", "o6_a2"}
    assert {row["repetition"] for row in rows} == {1, 2}
    for row in rows:
        trial = Path(row["artifacts_dir"])
        assert (trial / "input.json").exists()
        assert (trial / "result" / "trial_record.json").exists()
        assert "--wall-timeout" in row["raw_command"]
        assert row["raw_config"]["timeout_seconds"] == 20


def test_one_hundred_deterministic_graphs_match_bounded_oracle():
    rng = random.Random(606021)
    links = {0: {1}, 1: {0}}
    checked = 0
    for case in range(100):
        nodes = list(range(2 + case % 2))
        edges = [(u, v, rng.randrange(2)) for u in nodes for v in nodes
                 if rng.random() < 0.35]
        expected = minimum_ii_oracle(nodes, edges, links, model="A0", max_ii=2,
                                     search_budget=250_000, wall_clock_budget=1)
        if expected == BOUNDED_UNRESOLVED:
            continue
        result = b2.solve_b2_min_ii(nodes, edges, links, max_ii=2)
        assert result["minimum_ii"] == expected, (case, nodes, edges)
        checked += 1
    assert checked == 100

"""Isolated mutation testing & branch coverage runner for RA-13.

Mutates a temporary copy of ``src/register_allocator_verified.py`` (never modifying
the repository source) for all 24 mandatory mutation targets from Section 18.
Run: ``.venv/bin/python -m tests.register_allocation.run_mutations``
"""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

EVIDENCE_DIR = Path("docs/03_register_allocation/evidence")
SOURCE_FILE = Path("src/register_allocator_verified.py")


MUTATIONS = [
    ("M01_drop_modulo_intermediate", "return [(cycle_s + k) % II for k in range(1, delta)]", "return [(cycle_s + k) for k in range(1, delta)]"),
    ("M02_wrong_intermediate_range", "for k in range(1, delta)", "for k in range(1, max(1, delta - 1))"),
    ("M03_need_register_return_false", "        if pe_s in kernel[cyc]:\n            return True", "        if pe_s in kernel[cyc]:\n            return False"),
    ("M04_drop_same_pe_check", "        if pe_s != pe_d:\n            cross_pe_or_producers.add(u)\n            continue", "        if False:\n            cross_pe_or_producers.add(u)\n            continue"),
    ("M05_use_cycle_d_on_wrap", "        start = cycle_s\n        end = start + delta", "        start = cycle_s\n        end = normalized_mapping[v][1]"),
    ("M06_merge_min_instead_of_max", "pe_ranges[u] = (old_start, max(old_end, end))", "pe_ranges[u] = (old_start, min(old_end, end))"),
    ("M07_no_live_range_merge", "        if u not in pe_ranges:\n            pe_ranges[u] = (start, end)\n        else:\n            old_start, old_end = pe_ranges[u]\n            pe_ranges[u] = (old_start, max(old_end, end))", "        pe_ranges[u] = (start, end)"),
    ("M08_overlap_current_period_only", "for shift in (-II, 0, II):", "for shift in (0,):"),
    ("M09_drop_prev_period_shift", "for shift in (-II, 0, II):", "for shift in (0, II):"),
    ("M10_drop_next_period_shift", "for shift in (-II, 0, II):", "for shift in (-II, 0):"),
    ("M11_non_strict_overlap_inequality", "            if start_a < shifted_end and shifted_start < end_a:", "            if start_a <= shifted_end and shifted_start <= end_a:"),
    ("M12_drop_interference_edge", "                    graph[u].add(v)\n                    graph[v].add(u)", "                    pass"),
    ("M13_add_false_interference_edge", "                if is_overlap(ranges[u], ranges[v], II, rw_order=hw.rw_order):\n                    graph[u].add(v)\n                    graph[v].add(u)", "                graph[u].add(v)\n                graph[v].add(u)"),
    ("M14_one_way_interference_edge", "                    graph[u].add(v)\n                    graph[v].add(u)", "                    graph[u].add(v)"),
    ("M15_allow_reg_equal_count", "        upper = min(register_count, max_color_used + 2)", "        upper = min(register_count + 1, max_color_used + 2)"),
    ("M16_ignore_neighbor_color", "            if reg in forbidden:\n                continue", "            if False:\n                continue"),
    ("M17_drop_backtracking", "            if backtrack(max(max_color_used, reg)):\n                return True\n            del allocation[u]", "            return backtrack(max(max_color_used, reg))"),
    ("M18_degree_plus_1_as_chromatic", "    for u, neighbors in graph.items():\n        if u in neighbors:\n            return {\"status\": \"UNSAT\", \"coloring\": None}", "    for u, neighbors in graph.items():\n        if u in neighbors or len(neighbors) + 1 > register_count:\n            return {\"status\": \"UNSAT\", \"coloring\": None}"),
    ("M19_wrong_assigned_source_reg", "assignments[key] = {\"type\": \"IR\", \"pe\": pe_s, \"register\": allocation[pe_s][u]}", "assignments[key] = {\"type\": \"IR\", \"pe\": pe_s, \"register\": (allocation[pe_s][u] + 1) % max(1, len(allocation[pe_s]) + 1)}"),
    ("M20_wrong_iteration_delay_sign", "    if convention == \"reverse\":\n        return (its - itd + distance) * II + cd - cs", "    if convention == \"reverse\":\n        return (itd - its + distance) * II + cd - cs"),
    ("M21_drop_register_write_outreg", "    for pe, pe_alloc in allocation.items():\n        for node, reg in pe_alloc.items():\n            outregs[node] = reg", "    pass"),
    ("M22_always_assign_or_drop_ir_read", "        elif key in ir_edges:\n            assignments[key] = {\"type\": \"IR\", \"pe\": pe_s, \"register\": allocation[pe_s][u]}", "        elif False:\n            assignments[key] = {\"type\": \"IR\", \"pe\": pe_s, \"register\": allocation[pe_s][u]}"),
    ("M23_shared_mutable_allocation_state", "def color_interference_graph(graph, register_count, timeout_seconds=None):", "def color_interference_graph(graph, register_count, timeout_seconds=None, _shared_alloc={}):"),
    ("M24_return_success_with_uncolored_vertex", "        if len(allocation) == len(nodes):\n            return True", "        if len(allocation) >= max(0, len(nodes) - 1):\n            return True"),
]


def run_single_mutant(name, target, replacement, base_source):
    if target not in base_source:
        return {"mutant": name, "status": "INVALID", "reason": "target snippet not found"}

    # Special adjustment for M23 to actually use _shared_alloc across calls
    if name == "M23_shared_mutable_allocation_state":
        mutated = base_source.replace(target, replacement, 1).replace(
            "    allocation = {}", "    allocation = _shared_alloc", 1
        )
    else:
        mutated = base_source.replace(target, replacement, 1)

    if mutated == base_source:
        return {"mutant": name, "status": "INVALID", "reason": "no change"}

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_src = Path(tmpdir) / "src"
        tmp_src.mkdir()
        # Mirror src/ files by symlinking untouched files and writing mutated register_allocator_verified.py
        for f in Path("src").glob("*.py"):
            if f.name == "register_allocator_verified.py":
                (tmp_src / f.name).write_text(mutated)
            else:
                (tmp_src / f.name).symlink_to(f.resolve())

        (Path(tmpdir) / "tests").symlink_to(Path("tests").resolve())
        (Path(tmpdir) / "docs").symlink_to(Path("docs").resolve())
        try:
            proc = subprocess.run(
                [
                    sys.executable, "-m", "pytest", "-x", "-q",
                    "tests/register_allocation/test_mutation_targets.py",
                    "tests/register_allocation/test_input_contract.py",
                    "tests/register_allocation/test_kernel.py",
                    "tests/register_allocation/test_need_register.py",
                    "tests/register_allocation/test_live_ranges.py",
                    "tests/register_allocation/test_periodic_overlap.py",
                    "tests/register_allocation/test_interference_graph.py",
                    "tests/register_allocation/test_graph_coloring.py",
                    "tests/register_allocation/test_register_assignment.py",
                ],
                capture_output=True,
                text=True,
                timeout=30,
                cwd=tmpdir,
            )
            if proc.returncode != 0:
                return {"mutant": name, "status": "KILLED", "returncode": proc.returncode}
            return {"mutant": name, "status": "SURVIVED"}
        except subprocess.TimeoutExpired:
            return {"mutant": name, "status": "TIMEOUT"}


def measure_branch_coverage():
    """Measure line and branch coverage on src/register_allocator_verified.py using stdlib trace + AST."""
    import ast
    import trace

    tracer = trace.Trace(count=1, trace=0)
    import pytest
    tracer.runfunc(
        pytest.main,
        [
            "-q",
            "tests/register_allocation",
        ],
    )
    results = tracer.results()
    target_path = str(SOURCE_FILE.resolve())
    counts = {}
    for (filename, lineno), cnt in results.counts.items():
        if Path(filename).resolve() == SOURCE_FILE.resolve():
            counts[lineno] = counts.get(lineno, 0) + cnt

    source_lines = SOURCE_FILE.read_text().splitlines()
    tree = ast.parse("\n".join(source_lines))
    exec_lines = set()
    branch_lines = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.stmt) and not isinstance(node, (ast.FunctionDef, ast.ClassDef, ast.Import, ast.ImportFrom)):
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                continue
            exec_lines.add(node.lineno)
        if isinstance(node, (ast.If, ast.For, ast.While)):
            branch_lines.add(node.lineno)

    covered_exec = sorted(l for l in exec_lines if l in counts)
    uncovered_exec = sorted(l for l in exec_lines if l not in counts)
    covered_branch = sorted(l for l in branch_lines if l in counts)
    uncovered_branch = sorted(l for l in branch_lines if l not in counts)
    return {
        "executable_lines": len(exec_lines),
        "covered_lines": len(covered_exec),
        "line_coverage_pct": round(100.0 * len(covered_exec) / max(1, len(exec_lines)), 2),
        "branch_header_lines": len(branch_lines),
        "covered_branch_headers": len(covered_branch),
        "branch_header_coverage_pct": round(100.0 * len(covered_branch) / max(1, len(branch_lines)), 2),
        "uncovered_lines": uncovered_exec,
        "uncovered_branch_headers": uncovered_branch,
    }


def main():
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    base_source = SOURCE_FILE.read_text()
    t0 = time.monotonic()
    results = []
    for name, target, replacement in MUTATIONS:
        res = run_single_mutant(name, target, replacement, base_source)
        results.append(res)
        print(f"  {name}: {res['status']}")

    killed = sum(1 for r in results if r["status"] == "KILLED")
    survived = sum(1 for r in results if r["status"] == "SURVIVED")
    invalid = sum(1 for r in results if r["status"] == "INVALID")
    timeout = sum(1 for r in results if r["status"] == "TIMEOUT")
    non_eq = len(results) - invalid
    score = round(100.0 * killed / max(1, non_eq), 2)

    cov = measure_branch_coverage()
    payload = {
        "campaign": "mutation_and_coverage",
        "total_mutants": len(results),
        "killed": killed,
        "survived": survived,
        "invalid": invalid,
        "timeout": timeout,
        "mutation_score_pct": score,
        "mutants": results,
        "coverage": cov,
        "elapsed_s": round(time.monotonic() - t0, 3),
    }
    (EVIDENCE_DIR / "mutation_results.json").write_text(json.dumps(payload, indent=2))
    print(f"Mutation score: {killed}/{non_eq} ({score}%) | Coverage: {cov}")


if __name__ == "__main__":
    main()

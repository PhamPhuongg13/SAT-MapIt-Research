"""Isolated mutation testing & true two-outcome branch coverage runner for RA-13.

Mutates a temporary copy of ``src/register_allocator_verified.py`` (never modifying
the repository source) for 26 mutation targets, after first verifying that the
unmodified baseline passes 100% in the same isolated temporary directory.

Also measures true two-outcome bytecode branch coverage (`BRANCH_LEFT` / `BRANCH_RIGHT`)
via Python 3.15 stdlib ``sys.monitoring`` + ``dis`` (since ``coverage.py`` is not
installed in the offline sandbox environment).

Run: ``SAT_MAPIT_OFFICIAL_DIR=/tmp/sat-mapit-official .venv/bin/python -m tests.register_allocation.run_mutations``
"""

import ast
import dis
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

EVIDENCE_DIR = Path("docs/03_register_allocation/evidence")
SOURCE_FILE = Path("src/register_allocator_verified.py")

MUTATION_TEST_TARGETS = [
    "tests/register_allocation/test_mutation_targets.py",
    "tests/register_allocation/test_input_contract.py",
    "tests/register_allocation/test_kernel.py",
    "tests/register_allocation/test_need_register.py",
    "tests/register_allocation/test_live_ranges.py",
    "tests/register_allocation/test_periodic_overlap.py",
    "tests/register_allocation/test_interference_graph.py",
    "tests/register_allocation/test_graph_coloring.py",
    "tests/register_allocation/test_register_assignment.py",
    "tests/register_allocation/test_properties.py",
    "tests/register_allocation/test_dynamic_execution.py",
]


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
    ("M18_degree_plus_1_as_chromatic", "    for u, neighbors in graph.items():\n        if u in neighbors:\n            return {\"status\": STATUS_PROVEN_INFEASIBLE, \"coloring\": None}", "    for u, neighbors in graph.items():\n        if u in neighbors or len(neighbors) + 1 > register_count:\n            return {\"status\": STATUS_PROVEN_INFEASIBLE, \"coloring\": None}"),
    ("M19_wrong_assigned_source_reg", "assignments[key] = {\"type\": \"IR\", \"pe\": pe_s, \"register\": allocation[pe_s][u]}", "assignments[key] = {\"type\": \"IR\", \"pe\": pe_s, \"register\": (allocation[pe_s][u] + 1) % max(1, len(allocation[pe_s]) + 1)}"),
    ("M20_wrong_iteration_delay_sign", "    if convention == \"reverse\":\n        return (its - itd + distance) * II + cd - cs", "    if convention == \"reverse\":\n        return (itd - its + distance) * II + cd - cs"),
    ("M21_drop_register_write_outreg", "    for _, pe_alloc in allocation.items():\n        for node, reg in pe_alloc.items():\n            outregs[node] = reg", "    pass"),
    ("M22_always_assign_or_drop_ir_read", "        elif key in ir_edges:\n            assignments[key] = {\"type\": \"IR\", \"pe\": pe_s, \"register\": allocation[pe_s][u]}", "        elif False:\n            assignments[key] = {\"type\": \"IR\", \"pe\": pe_s, \"register\": allocation[pe_s][u]}"),
    ("M23_shared_mutable_allocation_state", "def color_interference_graph(graph, register_count, timeout_seconds=None):", "def color_interference_graph(graph, register_count, timeout_seconds=None, _shared_alloc={}):"),
    ("M24_return_success_with_uncolored_vertex", "        if len(allocation) == len(nodes):\n            return True", "        if len(allocation) >= max(0, len(nodes) - 1):\n            return True"),
    ("M25_general_single_dest_drop_ir_nonclobber", "                    clauses.append([-b, -writes_ir[(u, r)], -writes_ir[(w, r)]])", "                    pass"),
    ("M26_conservative_reject_as_proven_infeasible", "            return {\n                \"success\": None,\n                \"proven_feasible\": False,\n                \"proven_infeasible\": False,\n                \"status\": STATUS_CONSERVATIVE_REJECT,", "            return {\n                \"success\": False,\n                \"proven_feasible\": False,\n                \"proven_infeasible\": True,\n                \"status\": STATUS_PROVEN_INFEASIBLE,"),
]

_INFRA_MARKERS = (
    "ERROR collecting",
    "INTERNALERROR",
    "SyntaxError:",
    "IndentationError:",
    "ImportError:",
    "ModuleNotFoundError:",
    "__IMPORT_PATH_MISMATCH__",
)


def _run_in_isolated_sandbox(source_text, label):
    """Run pytest against ``source_text`` as ``src/register_allocator_verified.py`` in a temp sandbox."""
    try:
        ast.parse(source_text)
    except SyntaxError as exc:
        return {"mutant": label, "status": "INVALID", "reason": f"SyntaxError: {exc}"}

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        tmp_src = tmp_path / "src"
        tmp_src.mkdir()
        for f in Path("src").glob("*.py"):
            if f.name == "register_allocator_verified.py":
                (tmp_src / f.name).write_text(source_text)
            else:
                (tmp_src / f.name).symlink_to(f.resolve())

        (tmp_path / "tests").symlink_to(Path("tests").resolve())
        (tmp_path / "docs").symlink_to(Path("docs").resolve())
        expected_file = str((tmp_src / "register_allocator_verified.py").resolve())

        runner = (
            "import pathlib, pytest, sys\n"
            "import src.register_allocator_verified as v\n"
            "resolved = str(pathlib.Path(v.__file__).resolve())\n"
            "print(f'__IMPORTED_FILE__={resolved}')\n"
            "if resolved != pathlib.Path('src/register_allocator_verified.py').resolve().__str__():\n"
            "    print('__IMPORT_PATH_MISMATCH__')\n"
            "    sys.exit(90)\n"
            f"sys.exit(pytest.main(['-x', '-q', '--tb=short'] + {MUTATION_TEST_TARGETS!r}))\n"
        )
        env = dict(os.environ)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["PYTHONPATH"] = str(tmp_path)

        try:
            proc = subprocess.run(
                [sys.executable, "-c", runner],
                capture_output=True,
                text=True,
                timeout=45,
                cwd=tmpdir,
                env=env,
            )
        except subprocess.TimeoutExpired:
            return {"mutant": label, "status": "TIMEOUT", "reason": "pytest subprocess exceeded 45s"}

        combined = proc.stdout + ("\n" + proc.stderr if proc.stderr else "")
        imported_line = next(
            (ln.split("=", 1)[1].strip() for ln in proc.stdout.splitlines() if ln.startswith("__IMPORTED_FILE__=")),
            None,
        )
        path_verified = imported_line == expected_file

        if not path_verified:
            return {
                "mutant": label,
                "status": "INFRA_ERROR",
                "returncode": proc.returncode,
                "imported_path": imported_line,
                "expected_path": expected_file,
                "output_tail": combined.splitlines()[-10:],
            }

        if any(marker in combined for marker in _INFRA_MARKERS):
            return {
                "mutant": label,
                "status": "INFRA_ERROR",
                "returncode": proc.returncode,
                "imported_path_verified": True,
                "output_tail": combined.splitlines()[-15:],
            }

        if proc.returncode == 0:
            return {
                "mutant": label,
                "status": "SURVIVED",
                "returncode": 0,
                "imported_path_verified": True,
            }

        failed_tests = [
            ln.split(" ", 1)[1].strip()
            for ln in proc.stdout.splitlines()
            if ln.startswith("FAILED ")
        ]
        # Pytest exit code 1 with at least one FAILED test node indicates genuine test assertion failure
        if proc.returncode == 1 and failed_tests:
            assert_lines = [
                ln.strip()
                for ln in proc.stdout.splitlines()
                if ln.lstrip().startswith(("E   ", "FAILED ", "AssertionError"))
            ][:8]
            return {
                "mutant": label,
                "status": "KILLED",
                "returncode": 1,
                "imported_path_verified": True,
                "failed_tests": failed_tests,
                "failure_evidence": assert_lines,
            }

        return {
            "mutant": label,
            "status": "INFRA_ERROR",
            "returncode": proc.returncode,
            "imported_path_verified": True,
            "output_tail": combined.splitlines()[-15:],
        }


def run_single_mutant(name, target, replacement, base_source):
    if target not in base_source:
        return {"mutant": name, "status": "INVALID", "reason": "target snippet not found"}

    if name == "M23_shared_mutable_allocation_state":
        mutated = base_source.replace(target, replacement, 1).replace(
            "    allocation = {}", "    allocation = _shared_alloc", 1
        )
    else:
        mutated = base_source.replace(target, replacement, 1)

    if mutated == base_source:
        return {"mutant": name, "status": "INVALID", "reason": "no change"}

    return _run_in_isolated_sandbox(mutated, name)


def _collect_code_objects(code_obj):
    out = [code_obj]
    for const in code_obj.co_consts:
        if isinstance(const, type(code_obj)):
            out.extend(_collect_code_objects(const))
    return out


def measure_branch_coverage():
    """Measure line and true two-outcome bytecode branch coverage via sys.monitoring + dis."""
    import importlib
    import pytest

    import src.register_allocator_verified as vra_mod
    importlib.reload(vra_mod)
    target_path = SOURCE_FILE.resolve()
    source_lines = SOURCE_FILE.read_text().splitlines()
    tree = ast.parse("\n".join(source_lines))
    exec_lines = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.stmt) and not isinstance(node, (ast.FunctionDef, ast.ClassDef, ast.Import, ast.ImportFrom)):
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                continue
            exec_lines.add(node.lineno)

    # Collect all code objects in register_allocator_verified module AST/compiled code
    compiled_mod = compile("\n".join(source_lines), str(target_path), "exec")
    # Also attach runtime code objects from the loaded module functions/methods
    code_objs = []
    seen_ids = set()

    def add_co(co):
        if Path(co.co_filename).resolve() != target_path:
            return
        if id(co) not in seen_ids:
            seen_ids.add(id(co))
            code_objs.append(co)
            for c in co.co_consts:
                if isinstance(c, type(co)):
                    add_co(c)

    for obj in vars(vra_mod).values():
        if hasattr(obj, "__code__"):
            add_co(obj.__code__)
        elif isinstance(obj, type):
            for attr in vars(obj).values():
                if hasattr(attr, "__code__"):
                    add_co(attr.__code__)
                elif isinstance(attr, property) and attr.fget and hasattr(attr.fget, "__code__"):
                    add_co(attr.fget.__code__)

    # Identify all conditional branch instructions across module functions/methods
    branch_ops = {
        "POP_JUMP_IF_FALSE",
        "POP_JUMP_IF_TRUE",
        "POP_JUMP_IF_NONE",
        "POP_JUMP_IF_NOT_NONE",
        "FOR_ITER",
        "SEND",
    }
    expected_branches = {}  # (co_qualname, lineno, offset) -> meta
    by_code_offset = {}
    for co in code_objs:
        for inst in dis.get_instructions(co):
            if inst.opname in branch_ops:
                lineno = inst.positions.lineno if inst.positions else co.co_firstlineno
                key = (co.co_qualname, lineno, inst.offset)
                expected_branches[key] = {
                    "function": co.co_qualname,
                    "lineno": lineno,
                    "offset": inst.offset,
                    "opname": inst.opname,
                    "source": source_lines[lineno - 1].strip() if 1 <= lineno <= len(source_lines) else "",
                }
                by_code_offset[(id(co), inst.offset)] = key

    seen_lines = set()
    seen_sides = set()  # (branch_key, "LEFT" | "RIGHT")

    tool_id = sys.monitoring.PROFILER_ID
    if sys.monitoring.get_tool(tool_id) is not None:
        sys.monitoring.free_tool_id(tool_id)
    sys.monitoring.use_tool_id(tool_id, "ra_branch_cov")

    def on_line(code, lineno):
        if Path(code.co_filename).resolve() == target_path:
            seen_lines.add(lineno)
        return sys.monitoring.DISABLE

    def on_left(code, offset, dst):
        k = by_code_offset.get((id(code), offset))
        if k is not None:
            seen_sides.add((k, "LEFT"))
        return sys.monitoring.DISABLE

    def on_right(code, offset, dst):
        k = by_code_offset.get((id(code), offset))
        if k is not None:
            seen_sides.add((k, "RIGHT"))
        return sys.monitoring.DISABLE

    E = sys.monitoring.events
    sys.monitoring.register_callback(tool_id, E.LINE, on_line)
    sys.monitoring.register_callback(tool_id, E.BRANCH_LEFT, on_left)
    sys.monitoring.register_callback(tool_id, E.BRANCH_RIGHT, on_right)
    for co in code_objs:
        sys.monitoring.set_local_events(tool_id, co, E.LINE | E.BRANCH_LEFT | E.BRANCH_RIGHT)

    try:
        pytest_rc = pytest.main(["-q", "tests/register_allocation"])
    finally:
        for co in code_objs:
            sys.monitoring.set_local_events(tool_id, co, 0)
        sys.monitoring.free_tool_id(tool_id)

    # Top-level module statements execute at import time, so mark module-level def/import lines aside:
    # runtime covered lines include executed statements inside functions/methods + executed runtime paths.
    # For accurate line coverage on executable lines inside functions/classes, exclude top-level class/def headers already excluded.
    # Module-level executable statements (status constants) ran at import time:
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for l in range(node.lineno, (node.end_lineno or node.lineno) + 1):
                if l in exec_lines:
                    seen_lines.add(l)

    covered_exec = sorted(l for l in exec_lines if l in seen_lines)
    uncovered_exec = sorted(l for l in exec_lines if l not in seen_lines)

    total_branch_outcomes = 2 * len(expected_branches)
    covered_outcomes = 0
    partial_missing = []
    uncovered_branches = []
    for k in sorted(expected_branches, key=lambda x: (x[1], x[2])):
        has_left = (k, "LEFT") in seen_sides
        has_right = (k, "RIGHT") in seen_sides
        if has_left:
            covered_outcomes += 1
        if has_right:
            covered_outcomes += 1
        meta = dict(expected_branches[k])
        if not has_left and not has_right:
            uncovered_branches.append(meta)
        elif not has_left or not has_right:
            meta["missing_outcomes"] = (["LEFT"] if not has_left else []) + (["RIGHT"] if not has_right else [])
            partial_missing.append(meta)

    return {
        "coverage_tool": "python_3.15_sys_monitoring_and_dis",
        "coverage_pytest_returncode": pytest_rc,
        "executable_lines": len(exec_lines),
        "covered_lines": len(covered_exec),
        "line_coverage_pct": round(100.0 * len(covered_exec) / max(1, len(exec_lines)), 2),
        "uncovered_lines": uncovered_exec,
        "total_branch_instructions": len(expected_branches),
        "total_branch_outcomes": total_branch_outcomes,
        "covered_branch_outcomes": covered_outcomes,
        "branch_coverage_pct": round(100.0 * covered_outcomes / max(1, total_branch_outcomes), 2),
        "partially_covered_branches": partial_missing,
        "uncovered_branches": uncovered_branches,
    }


def main():
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    base_source = SOURCE_FILE.read_text()

    print("Running isolated baseline test check first...")
    baseline = _run_in_isolated_sandbox(base_source, "BASELINE_UNMODIFIED")
    print(f"  Baseline status: {baseline['status']} (imported_path_verified={baseline.get('imported_path_verified')})")
    if baseline["status"] != "SURVIVED":
        raise RuntimeError(f"Unmodified baseline failed in isolated sandbox: {baseline}")

    t0 = time.monotonic()
    results = []
    for name, target, replacement in MUTATIONS:
        res = run_single_mutant(name, target, replacement, base_source)
        results.append(res)
        print(f"  {name}: {res['status']}")

    killed = sum(1 for r in results if r["status"] == "KILLED")
    survived = sum(1 for r in results if r["status"] == "SURVIVED")
    invalid = sum(1 for r in results if r["status"] == "INVALID")
    infra_error = sum(1 for r in results if r["status"] == "INFRA_ERROR")
    timeout = sum(1 for r in results if r["status"] == "TIMEOUT")
    non_eq = len(results) - invalid - infra_error
    score = round(100.0 * killed / max(1, non_eq), 2)

    cov = measure_branch_coverage()
    payload = {
        "campaign": "mutation_and_coverage",
        "baseline_unmodified": {
            "status": "PASSED" if baseline["status"] == "SURVIVED" else baseline["status"],
            "imported_path_verified": baseline.get("imported_path_verified", False),
            "test_targets": MUTATION_TEST_TARGETS,
        },
        "total_mutants": len(results),
        "killed": killed,
        "survived": survived,
        "invalid": invalid,
        "infra_error": infra_error,
        "timeout": timeout,
        "mutation_score_pct": score,
        "mutants": results,
        "coverage": cov,
        "elapsed_s": round(time.monotonic() - t0, 3),
    }
    (EVIDENCE_DIR / "mutation_results.json").write_text(json.dumps(payload, indent=2))
    print(
        f"Mutation score: {killed}/{non_eq} ({score}%) | "
        f"Line cov: {cov['covered_lines']}/{cov['executable_lines']} ({cov['line_coverage_pct']}%) | "
        f"Branch outcomes: {cov['covered_branch_outcomes']}/{cov['total_branch_outcomes']} ({cov['branch_coverage_pct']}%)"
    )


if __name__ == "__main__":
    main()

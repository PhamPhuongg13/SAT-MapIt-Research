"""Run the Stage 4 mutation targets on isolated source copies."""

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


TEST = "tests/minimum_ii/test_minimum_ii.py::"
SOURCE = Path("src/cgra_min_ii_verified.py")
MUTATIONS = [
    ("advance_after_ra_failure", "solver.add_clause(build_blocking_clause(selected))",
     'result["status"] = STATUS_PROVEN_INFEASIBLE\n                break',
     "test_first_mapping_failure"),
    ("retry_without_block", "solver.add_clause(build_blocking_clause(selected))",
     "pass", "test_first_mapping_failure"),
    ("positive_block", "return [-literal for literal in selected_literals]",
     "return [literal for literal in selected_literals]", "test_projected_blocking_clause"),
    ("incomplete_block", "return [-literal for literal in selected_literals]",
     "return [-literal for literal in selected_literals[:-1]]", "test_projected_blocking_clause"),
    ("block_auxiliaries", "build_blocking_clause(selected))",
     "build_blocking_clause([v for v in solver.get_model() if v > 0]))",
     "test_first_mapping_failure"),
    ("unknown_is_unsat", "if sat is False:", "if sat is not True:",
     "test_sat_unknown_stops_minimum_search"),
    ("timeout_is_infeasible", 'if status == STATUS_PROVEN_INFEASIBLE and allocation.get("proven_infeasible") is True:',
     'if status == STATUS_TIMEOUT or (status == STATUS_PROVEN_INFEASIBLE and allocation.get("proven_infeasible") is True):',
     "test_unresolved_ra_stops_without_blocking[TIMEOUT-M_abstract-TIMEOUT]"),
    ("skip_ii", "II += 1", "II += 2", "test_advances_after_proof_only"),
    ("start_below_bound", "II = lower_bound", "II = lower_bound - 1",
     "test_lower_bound_and_bounded_exhaustion"),
    ("unresolved_claims_minimum", 'if fixed["status"] == STATUS_PROVEN_FEASIBLE:',
     'if fixed["status"] != STATUS_PROVEN_INFEASIBLE:', "test_sat_unknown_stops_minimum_search"),
    ("cap_is_global_unsat", '"status": SEARCH_LIMIT_REACHED,',
     '"status": STATUS_PROVEN_INFEASIBLE,', "test_lower_bound_and_bounded_exhaustion"),
    ("wrong_reverse_fold", "folded_mapping[node] = (pe, cycle, iteration)",
     "folded_mapping[node] = (pe, cycle, -iteration)", "test_first_mapping_failure"),
    ("skip_validation", "if not valid:", "if False:", "test_invalid_decoding_raises_before_ra"),
]


def run_test(root, node, mark):
    # Verify the intended file and variant before running pytest in this process.
    driver = """
from pathlib import Path
import pytest
from src import cgra_min_ii_verified as target
import sys

assert Path(target.__file__).resolve() == (Path.cwd() / sys.argv[1]).resolve()
assert target.MUTATION_MARK == sys.argv[2]
raise SystemExit(pytest.main(["-q", sys.argv[3]]))
"""
    return subprocess.run(
        [sys.executable, "-B", "-c", driver, str(SOURCE), mark, TEST + node],
        cwd=root, capture_output=True, text=True, timeout=20,
    )


def main():
    original = SOURCE.read_text()
    results = []
    with tempfile.TemporaryDirectory(prefix="min-ii-mutations-") as location:
        root = Path(location)
        for directory in ("src", "tests"):
            shutil.copytree(directory, root / directory, ignore=shutil.ignore_patterns("__pycache__"))
        cases = Path("docs/04_minimum_ii_correctness/counterexamples")
        shutil.copytree(cases, root / cases)
        for name, old, new, node in MUTATIONS:
            assert original.count(old) == 1, (name, old)
            baseline_path = root / SOURCE
            baseline_path.write_text(original + '\nMUTATION_MARK = "baseline"\n')
            baseline = run_test(root, node, "baseline")
            assert baseline.returncode == 0, baseline.stdout + baseline.stderr
            baseline_path.write_text(original.replace(old, new) + f'\nMUTATION_MARK = "{name}"\n')
            try:
                mutant = run_test(root, node, name)
                killed = mutant.returncode == 1 and "1 failed" in mutant.stdout
                results.append({
                    "mutation": name, "node": TEST + node,
                    "baseline_exit": baseline.returncode, "mutant_exit": mutant.returncode,
                    "outcome": "KILLED" if killed else "SURVIVED_OR_INVALID",
                    "failure_output": mutant.stdout + mutant.stderr,
                })
            except subprocess.TimeoutExpired:
                results.append({"mutation": name, "node": TEST + node,
                                "baseline_exit": baseline.returncode, "outcome": "TIMEOUT"})
    print(json.dumps(results, indent=2))
    return int(any(run["outcome"] != "KILLED" for run in results))


if __name__ == "__main__":
    raise SystemExit(main())

"""Run and export the deterministic WP18 differential/metamorphic fuzz sweep."""

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

from tests.minimum_ii.test_marathon_wp18_fuzz import run_sweep


def main():
    report = run_sweep()
    report["baseline_sha"] = "e81d8662f03bc1ab0f94d137467afcd675d70474"
    report["validator"] = "docs/overnight/supervisor/stage6_validator.py"
    output = Path(__file__).with_name("DIFFERENTIAL_FUZZING_RESULTS.json")
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(json.dumps({key: report[key] for key in ("graph_cases", "input_cases", "solver_runs")}, sort_keys=True))


if __name__ == "__main__":
    main()

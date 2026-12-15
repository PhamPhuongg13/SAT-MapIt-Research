"""Compare temporal-master/O6 search with integrated O6, one worker at a time."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).parent))
import run_o456_bench as o456
from src.cgra_compact_o456 import solve_compact_min_ii
from src.cgra_exact_search_marathon import solve_exact_temporal_min_ii

CASES = {"sha11": 12, "long_pres_16": 10, "scale_24": 12}
CAP_S = 60


def worker(case, variant, sha11_dir):
    problem = o456.load(case, Path(sha11_dir))
    started = perf_counter()
    if variant == "O6":
        result = solve_compact_min_ii(*problem, 4, max_ii=CASES[case], variant="O6")
    else:
        result = solve_exact_temporal_min_ii(*problem, 4, max_ii=CASES[case])
    print(json.dumps({
        "case": case, "variant": variant, "status": result["status"],
        "minimum_ii": result.get("minimum_ii"), "total_s": perf_counter() - started,
    }), flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("sha11_dir", type=Path)
    parser.add_argument("--worker", nargs=2)
    args = parser.parse_args()
    if args.worker:
        worker(*args.worker, args.sha11_dir)
        return
    output = Path(__file__).with_name("wp08_11_search_bench.json")
    data = {
        "baseline_sha": "90045c9b5270158c9afa891e82bba0974b3e9d61",
        "model": "M_abstract A1", "registers": 4, "solver": "g3",
        "max_ii": CASES, "worker_cap_s": CAP_S,
        "python": platform.python_version(), "platform": platform.platform(),
        "sha11_input_sha256": {
            path.name: sha256(path.read_bytes()).hexdigest()
            for path in sorted(args.sha11_dir.glob("sha11_*")) if not path.suffix
        },
        "results": [],
    }
    for case in CASES:
        for variant in ("O6", "WP08+WP10+WP11"):
            cmd = [sys.executable, __file__, str(args.sha11_dir), "--worker", case, variant]
            try:
                proc = subprocess.run(cmd, capture_output=True, text=True, timeout=CAP_S, check=True)
                row = json.loads(proc.stdout.splitlines()[-1])
            except subprocess.TimeoutExpired:
                row = {"case": case, "variant": variant, "status": "WALL_TIMEOUT",
                       "minimum_ii": None, "total_s": CAP_S}
            data["results"].append(row)
            output.write_text(json.dumps(data, indent=2) + "\n")
            print(case, variant, row["status"], row["minimum_ii"], flush=True)


if __name__ == "__main__":
    main()

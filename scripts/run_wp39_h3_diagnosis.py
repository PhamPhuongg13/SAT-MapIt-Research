"""WP39: End-to-End H3 Diagnosis vs O6, SB-Twin, and H2 (bounded subprocess per trial)."""

import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

CAMP = ROOT / "docs/wp38_consolidation_campaign/20261217t1135z"
WP32_INPUTS = ROOT / "docs/wp31_research_campaign/20261217t1025z/wp32_generalization/inputs"
OFFICIAL_INPUTS = ROOT / "docs/official_experimental_campaign/20261216t0443z/inputs"

WORKER_CODE = """
import json, sys, time
from pathlib import Path
ROOT = Path(sys.argv[1])
sys.path.insert(0, str(ROOT))
from src import cgra_a1_official_runner as runner
from src.cgra_compact_o456 import solve_compact_min_ii
from src.cgra_direction_h2_anonymous import solve_h2_anonymous_min_ii
from src.cgra_direction_h3_quotient import solve_direction_h3_min_ii
from src.cgra_symmetry_breaking import solve_o6_sb_min_ii

path = Path(sys.argv[2])
var = sys.argv[3]
regs = int(sys.argv[4])
_, nodes, edges, links, rows, cols = runner._load_input(path)
t0 = time.monotonic()
if var == "o6":
    res = solve_compact_min_ii(nodes, edges, links, regs, min_ii=1, max_ii=12, variant="O6", ra_timeout_seconds=2.0)
elif var == "o6_sb_twin":
    res = solve_o6_sb_min_ii(nodes, edges, links, regs, min_ii=1, max_ii=12, ra_timeout_seconds=2.0,
                             enable_twin_sb=True, enable_stab_sb=False, enable_b2=False)
elif var == "o6_h2_anon":
    res = solve_h2_anonymous_min_ii(nodes, edges, links, regs, min_ii=1, max_ii=12, ra_timeout_seconds=2.0)
elif var == "o6_h3_quotient":
    res = solve_direction_h3_min_ii(nodes, edges, links, regs, min_ii=1, max_ii=12, wall_timeout=8.0, ra_timeout_seconds=2.0)
else:
    raise ValueError(var)
elapsed = round(time.monotonic() - t0, 5)
trace = res.get("runtime_feature_trace") or {}
print(json.dumps({
    "status": res.get("status"),
    "minimum_ii": res.get("minimum_ii"),
    "elapsed_s": elapsed,
    "quotient_primary_vars": trace.get("quotient_primary_vars"),
    "c1_clauses": trace.get("c1_clauses"),
    "c2_clauses": trace.get("c2_clauses"),
    "lazy_c3_cuts": trace.get("lazy_c3_cuts"),
    "ra_cuts": trace.get("ra_cuts"),
    "ra_calls": trace.get("ra_calls"),
    "twin_groups": trace.get("twin_groups"),
    "trace": trace,
}))
"""


def main():
    CAMP.mkdir(parents=True, exist_ok=True)
    cases = [
        ("BitCount", WP32_INPUTS / "BitCount.json", 4),
        ("famB_tiny_twin_chains_6", WP32_INPUTS / "famB_tiny_twin_chains_6.json", 4),
        ("famC_small_random_nontwin_16", WP32_INPUTS / "famC_small_random_nontwin_16.json", 4),
        ("wp29_connected_near_star_24", WP32_INPUTS / "wp29_connected_near_star_24.json", 4),
        ("high_fanout-24", OFFICIAL_INPUTS / "high_fanout-24.json", 4),
        ("famA_med_shared_consumer_24", WP32_INPUTS / "famA_med_shared_consumer_24.json", 4),
        ("long_preservation-24", OFFICIAL_INPUTS / "long_preservation-24.json", 4),
    ]
    variants = ("o6", "o6_sb_twin", "o6_h2_anon", "o6_h3_quotient")
    rows = []
    for cname, path, regs in cases:
        for var in variants:
            t0 = time.monotonic()
            try:
                p = subprocess.run(
                    [sys.executable, "-c", WORKER_CODE, str(ROOT), str(path), var, str(regs)],
                    cwd=ROOT, capture_output=True, text=True, timeout=10.0,
                )
                row = json.loads(p.stdout.strip().splitlines()[-1]) if p.returncode == 0 and p.stdout.strip() else {
                    "status": f"ERROR_EXIT_{p.returncode}", "minimum_ii": None,
                    "elapsed_s": round(time.monotonic() - t0, 5), "stderr": p.stderr[-300:],
                }
            except subprocess.TimeoutExpired:
                row = {
                    "status": "WALL_TIMEOUT", "minimum_ii": None,
                    "elapsed_s": round(time.monotonic() - t0, 5),
                    "lazy_c3_cuts": None, "ra_cuts": None,
                }
            row["case"] = cname
            row["variant"] = var
            rows.append(row)
            print(f"{cname:28s} | {var:14s} | {row['status']:20s} | II={row.get('minimum_ii')} | t={row['elapsed_s']:.4f}s | c3_cuts={row.get('lazy_c3_cuts')} | ra_cuts={row.get('ra_cuts')}", flush=True)

    (CAMP / "results_wp39_h3_diagnosis.json").write_text(json.dumps({"rows": rows}, indent=2) + "\n")
    print("WP39 COMPLETE")


if __name__ == "__main__":
    main()

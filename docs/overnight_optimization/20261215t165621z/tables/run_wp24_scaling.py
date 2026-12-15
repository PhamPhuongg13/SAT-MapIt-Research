"""WP24 deterministic A1/R4 scaling study with isolated, wall-capped trials."""

import csv
import json
import platform
import resource
import subprocess
import sys
from threading import Event, Thread
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[4]
SUPERVISOR = ROOT / "docs/overnight/supervisor"
sys.path[:0] = [str(ROOT), str(SUPERVISOR),
                str(ROOT / "docs/overnight/independent_review/remediation")]

import stage6_validator
import strict_ra_validator
from stage6_v2_adapter import _format_a1_witness
from src import cgra_v3_research as v3
from src.cgra_compact_o456 import solve_compact_min_ii
from src.cgra_o6_progressive import solve_o6_progressive_min_ii
from src.cgra_physical_stage6 import torus_connections
from src.cgra_progressive_cegar_o9 import solve_progressive_min_ii
from src.fixed_ii_reference import validate_mapping

CAP_S = 15
REGISTERS = 4
MAX_II = 12
SIZES = {16: (4, 4), 24: (6, 6), 32: (6, 6), 48: (8, 8), 64: (8, 8)}
VARIANTS = ("O0", "O6", "O6-Prog", "O9")
FIELDS = ("node_count", "grid", "variant", "status", "minimum_ii", "inner_s",
          "wall_s", "peak_rss_mib", "validator_ok")
TABLES = Path(__file__).resolve().parent


def problem(n):
    nodes = tuple(range(n))
    edges = [(i, i + 1, 0) for i in range(n - 1)]
    # A deterministic sparse DAG with short forward dependences and recurrences.
    edges.extend((i, i + step, 0) for step in (2, 3) for i in range(n - step))
    edges.extend((i, i - 2, 1) for i in range(2, n, 5))
    edges = tuple(dict.fromkeys(edges))
    rows, cols = SIZES[n]
    links = torus_connections(rows, cols)
    spec = strict_ra_validator.ProblemSpec(
        nodes=list(nodes), opcodes={node: "add" for node in nodes}, branch_nodes=[],
        edges=list(edges), livein_nodes=set(), liveout_nodes=set(), livein_edges=[],
        liveout_edges=[], constants_by_dst={}, neighbors=links,
    )
    return nodes, edges, links, spec, (rows, cols)


def execute(n, variant):
    nodes, edges, links, spec, grid = problem(n)
    args = (nodes, edges, links, REGISTERS)
    started = perf_counter()
    if variant == "O0":
        result = v3.solve_v3_adaptive_min_ii(*args, max_ii=MAX_II,
                                             policy_override="always_eager")
    elif variant == "O6":
        result = solve_compact_min_ii(*args, max_ii=MAX_II, variant="O6")
    elif variant == "O6-Prog":
        result = solve_o6_progressive_min_ii(*args, max_ii=MAX_II, policy="conflict_budget")
    else:
        result = solve_progressive_min_ii(*args, max_ii=MAX_II, promotion="threshold")
    inner_s = perf_counter() - started
    ii = result.get("minimum_ii")
    valid = None
    if result.get("status") == "PROVEN_FEASIBLE" and ii is not None:
        mapping = result["mapping"]
        assert validate_mapping(nodes, edges, links, ii, mapping)[0]
        witness = {"ii": ii, "placements": [
            {"node": node, "pe": pe, "cycle": time % ii, "time": time}
            for node, (pe, time) in mapping.items()]}
        strict_ra_validator.validate_abstract_placement(spec, witness, max_ii=MAX_II)
        allocation = result.get("register_allocation") or {}
        a1 = _format_a1_witness(ii, REGISTERS, result["horizon"], mapping,
                                result["folded_mapping"], allocation)
        stage6_validator.check_allocation(spec, a1, mapping, ii, REGISTERS)
        valid = True
    rows, cols = grid
    peak = peak_rss_mib()
    return {"node_count": n, "grid": f"{rows}x{cols}", "variant": variant,
            "status": result.get("status"), "minimum_ii": ii,
            "inner_s": round(inner_s, 6), "peak_rss_mib": round(peak, 3),
            "validator_ok": valid}


def peak_rss_mib():
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return round(peak / (2**20 if platform.system() == "Darwin" else 1024), 3)


def worker(n, variant):
    stop = Event()
    def heartbeat():
        while not stop.wait(0.25):
            print(json.dumps({"heartbeat": True, "peak_rss_mib": peak_rss_mib()}), flush=True)
    monitor = Thread(target=heartbeat, daemon=True)
    monitor.start()
    try:
        row = execute(int(n), variant)
    except Exception as exc:
        row = {"node_count": int(n), "variant": variant, "status": "WORKER_ERROR",
               "error": f"{type(exc).__name__}: {exc}"}
    finally:
        stop.set()
    print(json.dumps(row), flush=True)


def run_study():
    rows = []
    for n in SIZES:
        for variant in VARIANTS:
            started = perf_counter()
            try:
                proc = subprocess.run([sys.executable, __file__, "--worker", str(n), variant],
                                      capture_output=True, text=True, timeout=CAP_S)
                row = json.loads(proc.stdout.splitlines()[-1]) if proc.stdout.strip() else {
                    "status": "WORKER_ERROR", "error": proc.stderr[-500:]}
                if proc.returncode and row.get("status") != "WORKER_ERROR":
                    row["status"] = "WORKER_ERROR"
                    row["error"] = proc.stderr[-500:]
            except subprocess.TimeoutExpired as exc:
                output = exc.stdout or ""
                if isinstance(output, bytes):
                    output = output.decode(errors="replace")
                heartbeat_rows = [json.loads(line) for line in output.splitlines()
                                  if line.startswith("{") and '"heartbeat"' in line]
                row = {"status": "WALL_TIMEOUT", "minimum_ii": None,
                       "inner_s": None, "peak_rss_mib": heartbeat_rows[-1]["peak_rss_mib"]
                       if heartbeat_rows else None, "validator_ok": None}
            rows_count = n
            row.update(node_count=rows_count, grid=f"{SIZES[n][0]}x{SIZES[n][1]}",
                       variant=variant, wall_s=round(perf_counter() - started, 6))
            rows.append(row)
            print(f"{n} {variant}: {row['status']} II={row.get('minimum_ii')}", flush=True)
            write_results(rows)
    return rows


def write_results(rows):
    with (TABLES / "SCALABILITY_RESULTS.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n", extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    metadata = {"study": "WP24 Scalability Study", "baseline_sha": "00a1ee4173662995111c9e59412c5785b64e7cf8",
                "branch": "ovn/wp24", "model": "A1", "registers": REGISTERS,
                "node_counts": list(SIZES), "grids": {str(n): f"{r}x{c}" for n, (r, c) in SIZES.items()},
                "max_ii": MAX_II, "wall_cap_s_per_trial": CAP_S,
                "variants": list(VARIANTS), "results": rows}
    (TABLES / "wp24_scaling.json").write_text(json.dumps(metadata, indent=2) + "\n")
    verified = sum(row.get("validator_ok") is True for row in rows)
    timeouts = sum(row.get("status") == "WALL_TIMEOUT" for row in rows)
    dossier = ["# WP24 — Scalability Study", "",
               "A1 register allocation with R=4; 4x4, 6x6, and 8x8 torus grids. Each of the 20 solver trials ran in a fresh subprocess with a 15 s wall cap. The deterministic workload is a sparse forward DAG with distance-1 recurrence edges. Feasible results were checked by `strict_ra_validator` and `stage6_validator`.", "",
               f"The sweep produced {verified} validator-approved feasible witnesses and {timeouts} wall-cap timeouts. `SEARCH_LIMIT_REACHED` is reported separately from timeouts; it means the solver ended without a minimum-II proof.", "",
               "| Nodes | Grid | Variant | Status | II | Inner s | Wall s | Peak RSS MiB | Valid |",
               "|---:|:---:|:---|:---|---:|---:|---:|---:|:---:|"]
    for row in rows:
        dossier.append("| {node_count} | {grid} | {variant} | {status} | {minimum_ii} | {inner_s} | {wall_s} | {peak_rss_mib} | {validator_ok} |".format(**{k: row.get(k, "") for k in FIELDS}))
    (TABLES.parent / "dossiers/WP24_SCALING.md").write_text("\n".join(dossier) + "\n")


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--worker":
        worker(sys.argv[2], sys.argv[3])
    else:
        run_study()

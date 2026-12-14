"""Build canonical Stage 6 tables and verify historical artifact references."""
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
from statistics import median, quantiles

root = Path(__file__).resolve().parents[1]
repo = root.parents[2]


def read(path):
    with path.open(newline="") as file:
        return list(csv.DictReader(file))


def write(path, header, data):
    with (root / path).open("w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(data)


historic = repo / "docs/overnight/results"
old = read(historic / "raw_trials.csv")
assert Counter(row["status"] for row in old) == {"MAPPED": 139, "OOM": 6, "NOT_RUN": 70}
old_by_id = {r["run_id"]: r for r in old}
checks = []
for path in (repo / "docs/overnight/independent_review/evidence").glob("*index*.csv"):
    for row in read(path):
        orig = old_by_id.get(row["run_id"], {})
        for label in ("manifest", "stdout", "stderr", "witness"):
            name = row.get("manifest_url" if label == "manifest" else f"{label}_resolved_path")
            if name:
                normalized = name.removeprefix("docs/overnight/results/")
                file = historic / normalized
                digest = row.get(f"{label}_sha256") or orig.get(f"{label}_sha256")
                checks.append((row["run_id"], label, normalized, file.is_file(),
                               hashlib.sha256(file.read_bytes()).hexdigest() == digest
                               if file.is_file() and digest else None))
write("raw/historical_index_check.csv", ("run_id", "role", "path", "exists", "digest_matches"), checks)

groups = defaultdict(list)
for row in read(root / "raw/b05-bound-local.csv"):
    key = (row["graph"], row["method"], row["rec_mii"])
    groups[key].append(int(row["wall_ns"]) / 1000)
summaries = []
for key, values in groups.items():
    q1, _, q3 = quantiles(values, n=4, method="inclusive")
    summaries.append((*key, len(values), round(median(values), 3), round(q3-q1, 3)))
write("comparison_runtime.csv", ("graph", "bound_method", "rec_mii", "local_n", "median_us", "iqr_us"), summaries)

trials = []
for manifest in sorted((root / "manifests").glob("*.json")):
    status = json.loads(manifest.read_text())
    stdout = root / "raw" / (manifest.stem + ".stdout")
    result = json.loads(stdout.read_text()) if stdout.stat().st_size else {}
    if "status" in result:
        result["mapper_status"] = result.pop("status")
    trials.append({"run_id": manifest.stem, "production_comparable": False, **status, **result})
(root / "raw_trials.jsonl").write_text("".join(json.dumps(row) + "\n" for row in trials))
write("raw_trials.csv", ("run_id", "cohort", "process_status", "exit", "mapper_status", "fixed_ii", "peak_rss_bytes"),
      [(r["run_id"], "LOCAL_DIAGNOSTIC", r["status"], r["exit"], r.get("mapper_status"), r.get("II", r.get("ii", r["intended_ii"])), r.get("peak_rss_bytes")) for r in trials])
write("comparison_ii.csv", ("run_id", "fixed_ii", "solver_sat", "minimum_ii", "scope"),
      [(r["run_id"], r.get("II", r.get("ii", r["intended_ii"])), r.get("sat"), None, "LOCAL_FIXED_II") for r in trials])
write("phase_metrics.csv", ("run_id", "build_wall_s", "c3_build_s", "load_and_count_s", "solve_s", "ra_s"),
      [(r["run_id"], r.get("build_wall_s"), r.get("c3_build_s"), r.get("load_and_count_s"), r.get("solve_s", r.get("sat_time_seconds")), r.get("ra_time_seconds")) for r in trials])
write("witness_validation.csv", ("run_id", "scope", "valid"),
      [(r["run_id"], "A0_FIXED_II_REFERENCE", r.get("witness_valid")) for r in trials if r["run_id"].startswith("c3")])
write("COMPARABILITY_MATRIX.csv", ("cohort", "production_eligible", "reason"),
      [("B05_LOCAL_BOUND", False, "Chỉ đo cận trên Mac"), ("A0_LOCAL_FIXED_II", False, "Một lượt chẩn đoán ở mỗi cấu hình"),
       ("A1_LOCAL_FIXED_II", False, "Một lượt chẩn đoán ở mỗi cấu hình"), ("STAGE5", False, "Tham chiếu lịch sử"),
       ("P", False, "Oracle vật lý chưa đủ")])
registry = read(root / "EXPERIMENT_REGISTRY.csv")
write("blocked_rows.csv", ("id", "priority", "state", "blocker"),
      [(r["id"], r["priority"], r["status"], r["blocker"]) for r in registry])
(root / "TASK_LEDGER.json").write_text(json.dumps({"counts": dict(Counter(r["status"] for r in registry)),
    "priorities": dict(Counter(r["priority"] for r in registry)), "local_fixed_ii_trial_count": len(trials),
    "production_attempted": 0, "ranked": 0}, indent=2) + "\n")
print("Historical artifact checks", Counter((r[3], r[4]) for r in checks))
print("Diagnostics", Counter(r["status"] for r in trials))

#!/usr/bin/env python3
"""Independent verification of Stage 5 ledger, raw artifacts, SHA256SUMS, and M-02 broken CSV links."""

import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
RES = ROOT / "docs/overnight/results"
EVID = ROOT / "docs/overnight/independent_review/evidence"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    EVID.mkdir(parents=True, exist_ok=True)
    with (RES / "raw_trials.csv").open(encoding="utf-8", newline="") as f:
        csv_rows = list(csv.DictReader(f))
    jsonl_rows = [json.loads(line) for line in (RES / "raw_trials.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(csv_rows) == len(jsonl_rows) == 215, f"Row count mismatch: {len(csv_rows)} vs {len(jsonl_rows)}"

    # Check SHA256SUMS
    sha_sums_results = []
    for line in (RES / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        expected_sha, rel = line.split()
        target = RES / rel
        actual_sha = sha256_file(target)
        sha_sums_results.append({
            "file": rel,
            "bytes": target.stat().st_size,
            "expected": expected_sha,
            "actual": actual_sha,
            "match": expected_sha == actual_sha,
        })

    broken_csv_fields = Counter()
    resolved_matches = Counter()
    hash_mismatches = []
    status_counts = Counter()
    cohort_status = Counter()
    remediated_rows = []

    for c_row, j_row in zip(csv_rows, jsonl_rows):
        assert c_row["run_id"] == j_row["run_id"]
        status = c_row["status"]
        status_counts[status] += 1
        cohort_status[(j_row["cohort"], j_row["mapper"], status)] += 1

        manifest_rel = (c_row.get("manifest_url") or "").strip()
        manifest_dir = (RES / manifest_rel).parent if manifest_rel else None
        out_row = {
            "run_id": c_row["run_id"],
            "cohort": c_row["cohort"],
            "candidate_id": c_row["candidate_id"],
            "mapper": c_row["mapper"],
            "R": c_row["R"],
            "status": status,
            "II": c_row["II"],
            "validation_status": c_row["validation_status"],
            "manifest_url": manifest_rel,
            "manifest_exists": False,
            "manifest_sha256": "",
            "stdout_csv_path": c_row["stdout_path"],
            "stdout_csv_exists": False,
            "stdout_resolved_path": "",
            "stdout_sha256_match": "",
            "stderr_csv_path": c_row["stderr_path"],
            "stderr_csv_exists": False,
            "stderr_resolved_path": "",
            "stderr_sha256_match": "",
            "witness_csv_path": c_row["witness_path"],
            "witness_csv_exists": False,
            "witness_resolved_path": "",
            "witness_sha256_match": "",
        }

        if manifest_rel:
            mp = RES / manifest_rel
            out_row["manifest_exists"] = mp.is_file()
            if mp.is_file():
                out_row["manifest_sha256"] = sha256_file(mp)

        for field_base, fname, j_sha_key in [
            ("stdout", "stdout.log", "stdout_sha256"),
            ("stderr", "stderr.log", "stderr_sha256"),
            ("witness", "placement-witness.json", "witness_sha256"),
        ]:
            csv_val = (c_row.get(f"{field_base}_path") or "").strip()
            exp_sha = (c_row.get(j_sha_key) or "").strip()
            if csv_val:
                csv_exists = (RES / csv_val).is_file()
                out_row[f"{field_base}_csv_exists"] = csv_exists
                if not csv_exists:
                    broken_csv_fields[field_base] += 1
                else:
                    broken_csv_fields[f"{field_base}_ok"] += 1

            resolved_rel = ""
            if manifest_dir is not None and (manifest_dir / fname).is_file():
                resolved_p = manifest_dir / fname
                resolved_rel = str(resolved_p.relative_to(RES))
                actual_sha = sha256_file(resolved_p)
                match = (actual_sha == exp_sha) if exp_sha else "no_expected_sha"
                out_row[f"{field_base}_resolved_path"] = resolved_rel
                out_row[f"{field_base}_sha256_match"] = str(match)
                if match is True:
                    resolved_matches[f"{field_base}_sha_ok"] += 1
                elif match is False:
                    hash_mismatches.append({"run_id": c_row["run_id"], "field": field_base, "expected": exp_sha, "actual": actual_sha})
            elif exp_sha:
                resolved_matches[f"{field_base}_missing_with_sha"] += 1

        remediated_rows.append(out_row)

    idx_path = EVID / "remediated_artifact_index.csv"
    with idx_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(remediated_rows[0].keys()))
        w.writeheader()
        w.writerows(remediated_rows)

    summary = {
        "total_rows": len(csv_rows),
        "status_counts": dict(status_counts),
        "cohort_mapper_status": {f"{k[0]} | {k[1]} | {k[2]}": v for k, v in sorted(cohort_status.items())},
        "sha256sums_all_match": all(x["match"] for x in sha_sums_results),
        "sha256sums": sha_sums_results,
        "m02_broken_csv_paths": dict(broken_csv_fields),
        "resolved_via_manifest_parent": dict(resolved_matches),
        "hash_mismatches": hash_mismatches,
        "remediated_index_sha256": sha256_file(idx_path),
    }
    out_json = EVID / "artifact_and_ledger_audit.json"
    out_json.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

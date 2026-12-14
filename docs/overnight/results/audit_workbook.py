#!/usr/bin/env python3
"""Deterministic independent verification of the generated G7 workbook and CSV exports."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET
from zipfile import ZipFile

X = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"


def verify_sha256sums(results_dir: Path) -> None:
    sums_path = results_dir / "SHA256SUMS"
    assert sums_path.is_file(), "SHA256SUMS missing"
    for line in sums_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        expected, name = line.split(None, 1)
        target = results_dir / name.strip()
        assert target.is_file(), f"Missing hashed file: {name}"
        actual = hashlib.sha256(target.read_bytes()).hexdigest()
        assert actual == expected, f"SHA-256 mismatch for {name}: {actual} != {expected}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results_dir", type=Path)
    args = parser.parse_args()
    out = args.results_dir

    verify_sha256sums(out)

    xlsx = out / "SAT_MapIt_Benchmark_Results.xlsx"
    with ZipFile(xlsx) as zf:
        assert zf.testzip() is None
        wb = ET.fromstring(zf.read("xl/workbook.xml"))
        sheets = [s.get("name") for s in wb.iter(f"{{{X}}}sheet")]
        assert len(sheets) == 19, f"Expected 19 sheets, got {len(sheets)}"

    with (out / "published_date_2023.csv").open(encoding="utf-8") as f:
        pub = list(csv.DictReader(f))
        assert len(pub) == 44, f"Expected 44 published DATE rows, got {len(pub)}"
        assert {r["result_group"] for r in pub} == {"PUBLISHED_DATE_2023"}

    with (out / "blocked_rows.csv").open(encoding="utf-8") as f:
        blocked = list(csv.DictReader(f))
        date_blocked = [r for r in blocked if r["scope"] == "DATE"]
        assert len(date_blocked) == 44, f"Expected 44 DATE blockers, got {len(date_blocked)}"
        assert any(r["tool"] == "PathSeeker" and r["status"] == "BLOCKED" for r in blocked)

    with (out / "benchmark_provenance.csv").open(encoding="utf-8") as f:
        prov = list(csv.DictReader(f))
        assert all(r["exact_DATE_input"] == "UNVERIFIED" for r in prov), "No DATE input is verified"

    with (out / "comparison_runtime.csv").open(encoding="utf-8") as f:
        rt = list(csv.DictReader(f))
        for row in rt:
            assert row["eligible"] == "False", f"Runtime unexpectedly marked eligible: {row}"
            assert row["author_div_research_speedup"] == "", f"Speedup must remain blank: {row}"

    with (out / "comparison_ii.csv").open(encoding="utf-8") as f:
        ii_rows = list(csv.DictReader(f))
        for row in ii_rows:
            if row["eligible"] == "True":
                a_ii = int(row["author_II"])
                r_ii = int(row["research_II"])
                assert int(row["author_minus_research_cycles"]) == a_ii - r_ii
                assert int(row["author_validated_trials"]) > 0
                assert int(row["research_validated_trials"]) > 0

    raw_jsonl = [json.loads(line) for line in (out / "raw_trials.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    with (out / "raw_trials.csv").open(encoding="utf-8") as f:
        raw_csv = list(csv.DictReader(f))
    assert len(raw_jsonl) == len(raw_csv) > 0
    for rec in raw_jsonl:
        if rec["status"] == "NOT_RUN":
            assert rec["wall_s"] is None, f"NOT_RUN must have null wall_s: {rec['run_id']}"
        if rec["validation_status"] == "VALID_PRE_RA_WITNESS":
            assert rec["status"] == "MAPPED" and rec["II"] is not None

    print(json.dumps({
        "status": "AUDIT_PASS",
        "sheets": len(sheets),
        "published_date_rows": len(pub),
        "date_blockers": len(date_blocked),
        "raw_trials": len(raw_jsonl),
        "executed_trials": sum(1 for r in raw_jsonl if r["status"] != "NOT_RUN"),
        "validated_trials": sum(1 for r in raw_jsonl if r["validation_status"] == "VALID_PRE_RA_WITNESS"),
        "eligible_ii_groups": sum(1 for r in ii_rows if r["eligible"] == "True"),
    }, indent=2))


if __name__ == "__main__":
    main()

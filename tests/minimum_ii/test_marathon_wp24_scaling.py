"""End-to-end WP24 scaling run and artifact checks."""

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "docs/overnight_optimization/20261215t165621z/tables"))
import run_wp24_scaling


def test_wp24_scaling_study_exports_all_trials():
    rows = run_wp24_scaling.run_study()
    assert len(rows) == 20
    assert {(row["node_count"], row["variant"]) for row in rows} == {
        (n, variant) for n in run_wp24_scaling.SIZES for variant in run_wp24_scaling.VARIANTS
    }
    assert all(row["wall_s"] <= run_wp24_scaling.CAP_S + 1 for row in rows)
    assert all(row["peak_rss_mib"] is not None for row in rows)

    csv_path = run_wp24_scaling.TABLES / "SCALABILITY_RESULTS.csv"
    json_path = run_wp24_scaling.TABLES / "wp24_scaling.json"
    dossier = run_wp24_scaling.TABLES.parent / "dossiers/WP24_SCALING.md"
    with csv_path.open(newline="") as f:
        assert len(list(csv.DictReader(f))) == 20
    data = json.loads(json_path.read_text())
    assert data["baseline_sha"] == "00a1ee4173662995111c9e59412c5785b64e7cf8"
    assert len(data["results"]) == 20
    assert dossier.is_file() and "15 s wall cap" in dossier.read_text()

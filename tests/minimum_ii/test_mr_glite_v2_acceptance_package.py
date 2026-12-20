"""Automated consistency & integrity checks for docs/glite_v2_acceptance/."""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PKG = ROOT / "docs/glite_v2_acceptance"
SCRIPT = ROOT / "scripts/build_glite_v2_acceptance_package.py"

SOURCE_FILES = {
    "wp41_ablation": "docs/wp38_consolidation_campaign/20261217t1135z/results_wp41_ablation.json",
    "wp43_linux": "docs/wp38_consolidation_campaign/20261217t1135z/results_wp43_linux.json",
    "wp49_randomization": "docs/wp48_scientific_campaign/20261217t1415z/results_wp49_randomization.json",
    "wp50_pilot": "docs/wp48_scientific_campaign/20261217t1415z/results_wp50_matched_pilot.json",
    "wp51_profiling": "docs/wp48_scientific_campaign/20261217t1415z/results_wp51_profiling.json",
    "wp52_primary": "docs/wp52_holdout_campaign/20261219t1752z/results_wp52_primary.json",
    "wp52_set_phases": "docs/wp52_holdout_campaign/20261219t1752z/results_wp52_set_phases.json",
    "wp52_cgroup_proof": "docs/wp52_holdout_campaign/20261219t1752z/wp52_linux_cgroup_proof.json",
}


def test_snapshot_hashes_and_metrics_match_raw_sources():
    snap = json.loads((PKG / "DATA_SNAPSHOT.json").read_text(encoding="utf-8"))
    assert snap["canonical_variant"] == "dir_g_lite_v2_nostab"
    assert snap["frozen_src_commit"] == "6bf3ffa1e"

    for key, rel in SOURCE_FILES.items():
        raw_path = ROOT / rel
        expected_sha = hashlib.sha256(raw_path.read_bytes()).hexdigest()
        assert snap["source_sha256"][key] == expected_sha, f"SHA mismatch for {key}"

    wp41 = json.loads((ROOT / SOURCE_FILES["wp41_ablation"]).read_text(encoding="utf-8"))
    wp43 = json.loads((ROOT / SOURCE_FILES["wp43_linux"]).read_text(encoding="utf-8"))
    wp52p = json.loads((ROOT / SOURCE_FILES["wp52_primary"]).read_text(encoding="utf-8"))
    wp52s = json.loads((ROOT / SOURCE_FILES["wp52_set_phases"]).read_text(encoding="utf-8"))

    assert snap["wp41"]["summary"] == wp41["summary"]
    assert snap["wp43"]["summary"] == wp43["summary"]
    assert snap["wp52"]["summary_overall"] == wp52p["summary_overall"]
    assert snap["wp52"]["summary_stratified_18_fresh"] == wp52p["summary_stratified_18_fresh"]
    assert snap["wp52"]["summary_stratified_5_historical"] == wp52p["summary_stratified_5_historical"]
    assert snap["wp52"]["summary_by_family"] == wp52p["summary_by_family"]
    assert snap["wp52"]["set_phases_summary_by_variant"] == wp52s["summary_by_variant"]
    assert len(snap["wp52"]["cases"]) == 23
    assert len(snap["wp52"]["portfolio_union_solved_cases"]) == 11


def test_svgs_are_valid_xml_and_all_six_exist():
    expected = [
        "fig1_pipeline_and_architecture.svg",
        "fig2_wp41_wp43_dev_comparison.svg",
        "fig3_wp52_holdout_overall_and_stratified.svg",
        "fig4_wp52_family_heatmap.svg",
        "fig5_memory_and_profiling.svg",
        "fig6_wp52_set_phases_sensitivity.svg",
    ]
    for name in expected:
        p = PKG / "figures" / name
        assert p.exists(), f"Missing figure: {p}"
        root = ET.fromstring(p.read_text(encoding="utf-8"))
        assert root.tag.endswith("svg")


def test_markdown_and_html_contain_verified_numbers_and_wp55_errata():
    dossier = (PKG / "GLITE_V2_ACCEPTANCE_DOSSIER_VI.md").read_text(encoding="utf-8")
    html_doc = (PKG / "GLITE_V2_ACCEPTANCE_REPORT_VI.html").read_text(encoding="utf-8")

    # Key verified numbers & boundaries
    for token in (
        "dir_g_lite_v2_nostab",
        "34.2733",
        "37.5441",
        "414.2",
        "NOT_COMPARABLE",
        "M_abstract",
        "APPROVED_POST_HOLDOUT_EVIDENCE",
        "0.898291s",
        "Holdout V4",
    ):
        assert token in dossier, f"Missing {token!r} in dossier"
        assert token in html_doc, f"Missing {token!r} in HTML"

    # Ensure raw LaTeX dollar $H^*$ did not leak into standalone HTML
    assert "$H^*$" not in html_doc


def test_markdown_relative_links_resolve():
    link_re = re.compile(r"\[[^\]]+\]\((\./[^)#]+)\)")
    for md_name in (
        "START_HERE_GLITE_V2_VI.md",
        "GLITE_V2_ACCEPTANCE_DOSSIER_VI.md",
        "ACCEPTANCE_CHECKLIST_VI.md",
    ):
        md_path = PKG / md_name
        text = md_path.read_text(encoding="utf-8")
        for rel_target in link_re.findall(text):
            resolved = (md_path.parent / rel_target).resolve()
            assert resolved.exists(), f"Broken link {rel_target} in {md_name}"


def test_generator_enforces_wp46_non_overwrite_and_rebuilds_cleanly(tmp_path):
    existing = tmp_path / "existing_dir"
    existing.mkdir()
    res_fail = subprocess.run(
        [sys.executable, str(SCRIPT), "--output-dir", str(existing)],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert res_fail.returncode != 0
    assert "FileExistsError" in res_fail.stderr or "already exists" in res_fail.stderr

    fresh = tmp_path / "fresh_pkg"
    res_ok = subprocess.run(
        [sys.executable, "-W", "error", str(SCRIPT), "--output-dir", str(fresh)],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert res_ok.returncode == 0, res_ok.stderr
    assert (fresh / "GLITE_V2_ACCEPTANCE_REPORT_VI.html").exists()
    assert (fresh / "DATA_SNAPSHOT.json").exists()

"""WP46: post-WP45 dispatch identity and immutable campaign output."""

import subprocess
import sys
from pathlib import Path

import pytest

from scripts import run_wp41_factorial_ablation as wp41
from src import cgra_a1_official_runner as runner

ROOT = Path(__file__).resolve().parents[2]


def test_wp41_uses_explicit_pure_star_dispatch(monkeypatch):
    import src.cgra_bt_direction_b_fanout as fanout
    import src.cgra_bt_unified as unified

    monkeypatch.setattr(fanout, "solve_fanout_aware_min_ii", lambda *a, **kw: {"status": "PURE_STAR"})
    monkeypatch.setattr(unified, "solve_unified_min_ii", lambda *a, **kw: {"status": "UNIFIED"})
    args = ([0], [], {0: set()}, "A0", None, 3, 1, 2, 1, 42)
    assert "o6_b_pure_star" in wp41.VARIANTS and "o6_b" not in wp41.VARIANTS
    assert len(wp41.VARIANTS) == 13
    assert runner._solve("o6_b_pure_star", *args)["status"] == "PURE_STAR"
    assert runner._solve("o6_b", *args)["status"] == "UNIFIED"


@pytest.mark.parametrize("script", ["run_wp41_factorial_ablation.py", "run_wp43_linux_campaign.py"])
def test_campaign_refuses_existing_output(script, tmp_path):
    sentinel = tmp_path / "historical.json"
    sentinel.write_text("unchanged")
    p = subprocess.run([sys.executable, str(ROOT / "scripts" / script),
                        "--output-dir", str(tmp_path)], cwd=ROOT, capture_output=True, text=True)
    assert p.returncode != 0
    assert "FileExistsError" in p.stderr
    assert sentinel.read_text() == "unchanged"
    assert list(tmp_path.iterdir()) == [sentinel]

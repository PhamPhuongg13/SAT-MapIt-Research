"""WP38 memory measurement isolation & high-then-low non-inheritance regression tests."""

import json
import sys
from pathlib import Path

from src import cgra_repro_runner


def test_high_then_low_memory_does_not_inherit_peak(tmp_path):
    dummy_input = tmp_path / "dummy.json"
    dummy_input.write_text("{}")

    high_code = (
        "import json, time, tracemalloc\n"
        "tracemalloc.start()\n"
        "buf = bytearray(64 * 1024 * 1024)\n"
        "buf[0::4096] = b'x' * len(buf[0::4096])\n"
        "time.sleep(0.18)\n"
        "_, peak = tracemalloc.get_traced_memory()\n"
        "tracemalloc.stop()\n"
        "print(json.dumps({'python_alloc_peak_bytes': peak}))\n"
    )
    low_code = (
        "import json, time, tracemalloc\n"
        "tracemalloc.start()\n"
        "buf = bytearray(1 * 1024 * 1024)\n"
        "buf[0::4096] = b'y' * len(buf[0::4096])\n"
        "time.sleep(0.18)\n"
        "_, peak = tracemalloc.get_traced_memory()\n"
        "tracemalloc.stop()\n"
        "print(json.dumps({'python_alloc_peak_bytes': peak}))\n"
    )

    rec_high = cgra_repro_runner.run(
        [sys.executable, "-c", high_code],
        input_path=dummy_input,
        architecture="test",
    )
    rec_low = cgra_repro_runner.run(
        [sys.executable, "-c", low_code],
        input_path=dummy_input,
        architecture="test",
    )

    # Process-tree / sampled RSS / VmHWM must drop sharply on Trial 2.
    assert rec_high["process_tree_peak_bytes"] is not None
    assert rec_low["process_tree_peak_bytes"] is not None
    assert rec_high["process_tree_peak_bytes"] > rec_low["process_tree_peak_bytes"] + 30 * 1024 * 1024
    assert rec_high["python_alloc_peak_bytes"] > rec_low["python_alloc_peak_bytes"] + 30 * 1024 * 1024

    if sys.platform.startswith("linux"):
        if rec_high["cgroup_isolated"] and rec_low["cgroup_isolated"]:
            assert rec_high["cgroup_worker_membership_verified"] is True
            assert rec_low["cgroup_worker_membership_verified"] is True
            assert rec_high["cgroup_identity"] != rec_low["cgroup_identity"]
            assert rec_high["cgroup_peak_bytes"] > rec_low["cgroup_peak_bytes"] + 30 * 1024 * 1024
        else:
            # Non-isolated shared cgroup must NEVER emit a shared memory.peak.
            assert rec_high["cgroup_peak_bytes"] is None
            assert rec_low["cgroup_peak_bytes"] is None
    else:
        assert rec_high["cgroup_isolated"] is False
        assert rec_high["cgroup_peak_bytes"] is None
        assert rec_low["cgroup_peak_bytes"] is None


def test_shared_cgroup_peak_is_suppressed_when_not_isolated(monkeypatch, tmp_path):
    dummy_input = tmp_path / "dummy.json"
    dummy_input.write_text("{}")

    monkeypatch.setattr(cgra_repro_runner, "_systemd_scope_prefix", lambda unit: None)
    monkeypatch.setattr(
        cgra_repro_runner,
        "_cgroup_info",
        lambda pid: {
            "cgroup_path": "/user.slice/shared.scope",
            "memory_peak_bytes": 999 * 1024 * 1024,
            "memory_max_bytes": "max",
        },
    )
    rec = cgra_repro_runner.run(
        [sys.executable, "-c", "import time; time.sleep(0.12)"],
        input_path=dummy_input,
        architecture="test",
    )
    assert rec["cgroup_isolated"] is False
    assert rec["cgroup_worker_membership_verified"] is False
    assert rec["cgroup_peak_bytes"] is None

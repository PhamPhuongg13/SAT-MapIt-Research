"""Schema, process-tree timeout, and end-to-end witness checks for the repro runner."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

from src.cgra_repro_runner import read_record, run

ROOT = Path(__file__).resolve().parents[2]
ORACLE_ROOT = ROOT / "docs/overnight/independent_review/remediation"


def test_schema_v2_metadata_and_legacy_v1_reading(tmp_path):
    input_path = tmp_path / "graph.json"
    data = b'{"nodes": []}'
    input_path.write_bytes(data)
    record = run([sys.executable, "-c", "print('{}')"], input_path=input_path,
                 architecture="4x4-torus", ii=3, minimum_ii=2, register_count=4,
                 max_ii=8, solver_config={"variant": "O6"}, search_status="PROVEN_FEASIBLE", seed=17)
    assert record["schema_version"] == 2
    assert record["input_sha256"] == hashlib.sha256(data).hexdigest()
    assert record["command"] == [sys.executable, "-c", "print('{}')"]
    assert record["initiation_interval"] == 3 and record["minimum_ii"] == 2
    assert record["register_count"] == 4 and record["max_ii"] == 8
    assert record["architecture"] == "4x4-torus"
    assert record["solver_config"] == {"variant": "O6"}
    assert record["search_status"] == "PROVEN_FEASIBLE"
    assert record["seed"] == 17 and record["solver_seed_applied"] is False
    assert record["commit_sha"] and isinstance(record["dirty_worktree"], bool)
    assert record["dependency_versions"]["python"]
    assert record["host_info"]["system"]
    assert record["rss_sampling_interval_seconds"] > 0
    for field in ("worker_sampled_rss_bytes", "worker_peak_rss_bytes", "process_tree_peak_bytes"):
        assert record[field] is None or record[field] > 0
    assert record["python_alloc_peak_bytes"] is None
    assert record["cgroup_peak_bytes"] is None or record["cgroup_peak_bytes"] > 0
    assert "R" not in record
    old = read_record({"schema_version": 1, "ii": 3, "R": 3, "timeout_class": "none"})
    assert old["schema_version"] == 2
    assert old["initiation_interval"] == 3 and old["register_count"] is None
    assert old["timeout_reason"] == "none"


def _process_running(pid):
    try:
        fields = Path(f"/proc/{pid}/stat").read_text().split()
        return fields[2] != "Z"
    except OSError:
        try:
            return subprocess.run(["kill", "-0", str(pid)], check=False).returncode == 0
        except OSError:
            return False


def test_process_tree_timeout_kills_grandchild_and_closes_pipes(tmp_path):
    input_path = tmp_path / "input"
    input_path.write_text("x")
    pids = tmp_path / "pids"
    grandchild = (
        "import os,signal,time; signal.signal(signal.SIGTERM, signal.SIG_IGN); "
        f"open({str(pids)!r}, 'w').write(str(os.getpid())); "
        "print('grandchild-ready', flush=True); time.sleep(30)"
    )
    parent = (
        "import subprocess,sys,time; "
        f"subprocess.Popen([sys.executable, '-c', {grandchild!r}]); time.sleep(30)"
    )
    start = time.perf_counter()
    record = run([sys.executable, "-c", parent], input_path=input_path,
                 architecture="test", seed=1, timeout_seconds=0.35)
    elapsed = time.perf_counter() - start
    assert record["timeout_class"] == "wall"
    assert record["timeout_reason"] == "wall_timeout"
    assert elapsed <= 0.35 + 2 * 0.15 + 0.5
    assert pids.is_file()
    grandchild_pid = int(pids.read_text())
    deadline = time.monotonic() + 1
    while _process_running(grandchild_pid) and time.monotonic() < deadline:
        time.sleep(0.02)
    assert not _process_running(grandchild_pid)


def test_real_o6_run_reads_input_exports_full_witness_and_validates(tmp_path):
    input_path = tmp_path / "dfg.json"
    input_path.write_text(json.dumps({"nodes": [0, 1], "edges": [[0, 1, 0]]}))
    witness_path = tmp_path / "witness.json"
    validation_result_path = tmp_path / "validator.json"
    script = f'''import hashlib, json, pathlib, subprocess, sys, time
root = pathlib.Path({str(ROOT)!r})
input_path = pathlib.Path({str(input_path)!r})
payload = json.loads(input_path.read_text())
sys.path.insert(0, str(root))
from src.cgra_compact_o456 import solve_compact_min_ii
from src.cgra_physical_stage6 import torus_connections
started = time.perf_counter()
result = solve_compact_min_ii(payload["nodes"], [tuple(e) for e in payload["edges"]],
    torus_connections(4, 4), 4, max_ii=4, variant="O6")
inner = time.perf_counter() - started
assert result["status"] == "PROVEN_FEASIBLE", result
ii, mapping = result["minimum_ii"], result["mapping"]
tmp = input_path.parent
prefix = "case"
architecture = {{"rows":4,"cols":4,"pe_numbering":"row_major_zero_based",
 "four_neighbor_wraparound":True,"slots_per_pe_per_cycle":1,"edge_latency_cycles":1,
 "same_pe_storage":"abstract_unbounded","read_before_write":True}}
(tmp / "architecture.json").write_text(json.dumps(architecture))
(tmp / f"{{prefix}}_nodes").write_text("".join(f"{{n}} add\\n" for n in payload["nodes"]))
(tmp / f"{{prefix}}_edges").write_text("".join(f"{{u}} {{v}} {{d}} 1\\n" for u,v,d in payload["edges"]))
for role in ("liveinnodes","liveoutnodes","livein_edges","liveout_edges","constants"):
    (tmp / f"{{prefix}}_{{role}}").write_text("")
witness = {{"ii":ii, "placements":[{{"node":n,"pe":pe,"cycle":t % ii,"time":t}}
    for n,(pe,t) in mapping.items()], "horizon":result["horizon"],
    "folded_mapping":result["folded_mapping"]}}
witness_path = pathlib.Path({str(witness_path)!r})
witness_path.write_text(json.dumps(witness, sort_keys=True))
command = [sys.executable, str(root / "docs/overnight/supervisor/stage6_validator.py"),
 "--architecture", str(tmp / "architecture.json"), "--oracle-root", {str(ORACLE_ROOT)!r},
 "--model", "a0", "--max-ii", "4", "--witness", str(witness_path)]
for role in ("nodes","edges","liveinnodes","liveoutnodes","livein_edges","liveout_edges","constants"):
    command.extend(("--" + role.replace("_","-"), str(tmp / f"{{prefix}}_{{role}}")))
validated = subprocess.run(command, capture_output=True, text=True)
pathlib.Path({str(validation_result_path)!r}).write_text(json.dumps({{"exit_code":validated.returncode,
 "stdout":validated.stdout,"stderr":validated.stderr}}))
print(json.dumps({{"minimum_ii":ii,"inner_time_seconds":inner,"search_status":result["status"],
 "solver_config":{{"variant":"O6","register_count":4,"max_ii":4}},
 "witness_artifact":str(witness_path),"witness_sha256":hashlib.sha256(witness_path.read_bytes()).hexdigest(),
 "validator_exit_code":validated.returncode,"validator_output":validated.stdout.strip(),
 "independent_validation":validated.returncode == 0,"solver_seed_applied":False}}))
'''
    record = run([sys.executable, "-c", script], input_path=input_path,
                 architecture="4x4-torus", initiation_interval=1, register_count=4,
                 max_ii=4, seed=23, timeout_seconds=30)
    witness = json.loads(witness_path.read_text())
    validation = json.loads(validation_result_path.read_text())
    assert record["exit_status"] == 0, record["stderr"]
    assert record["timeout_class"] == "none"
    assert record["inner_time_seconds"] > 0 and record["wall_time_seconds"] >= record["inner_time_seconds"]
    assert record["minimum_ii"] == witness["ii"] == 1
    assert len(witness["placements"]) == 2 and witness["folded_mapping"]
    assert record["witness_sha256"] == hashlib.sha256(witness_path.read_bytes()).hexdigest()
    assert record["input_sha256"] == hashlib.sha256(input_path.read_bytes()).hexdigest()
    assert record["validator_exit_code"] == validation["exit_code"] == 0
    assert record["independent_validation"] is True
    assert json.loads(record["validator_output"])["status"] == "VALID_PRE_RA_WITNESS"

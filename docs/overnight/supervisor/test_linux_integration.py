"""Run destructive-to-fixture-only supervisor tests in a fresh delegated service."""

import argparse
from datetime import timedelta
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import tempfile
import time
from unittest.mock import patch

import supervisor as sup


AA = "a" * 64
PLAN = {
    "ok": ("UNKNOWN", 4),
    "crash": ("PROCESS_ERROR", 4),
    "timeout": ("TIMEOUT", 1),
    "oom": ("OOM", 8),
    "interrupt": ("INTERRUPTED", 4),
    "lost-dispatcher": ("INTERRUPTED", 3),
}
FIXTURE = """
import json
import os
from pathlib import Path
import subprocess
import sys
import time

case = sys.argv[1]
Path("identity.json").write_text(json.dumps({
    "cpus": sorted(os.sched_getaffinity(0)),
    "cgroup": Path("/proc/self/cgroup").read_text().strip(),
}))
print("started", flush=True)
if case == "ok":
    Path("adapter-result.json").write_text(json.dumps({"trial_id": case, "status": "UNKNOWN"}))
elif case == "crash":
    print("fixture crash", file=sys.stderr, flush=True)
    os._exit(77)
elif case in {"timeout", "interrupt", "lost-dispatcher"}:
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"],
                             start_new_session=True)
    Path("child-pid").write_text(str(child.pid))
    time.sleep(60)
elif case == "oom":
    data = []
    for _ in range(16):
        data.append(bytearray(8 * 1024 * 1024))
"""


def wait_for(predicate, timeout=12):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return
        time.sleep(0.05)
    raise AssertionError(f"condition did not hold within {timeout}s")


def state_for(case, work, cgroup):
    root = work / "results" / "overnight" / f"q-{AA}"
    root.mkdir(parents=True, exist_ok=True)
    checkpoint = root / "checkpoint.json"
    fixture = work / "fixture.py"
    fixture.write_text(FIXTURE)
    interpreter = Path(sys.executable).resolve()
    trial = {
        "trial_id": case, "timeout_seconds": PLAN[case][1],
        "argv": [str(interpreter), "-I", "-B", str(fixture), case],
        "verified_files": {str(p): sup.sha256(p) for p in (interpreter, fixture)},
        "verified_trees": {},
    }
    release = {"cpu_id": min(os.sched_getaffinity(0)), "trials": [trial]}
    deadline = (sup.timestamp(json.loads(checkpoint.read_text())["hard_deadline"])
                if checkpoint.exists() else sup.utc() + timedelta(minutes=45))
    return root, checkpoint, release, deadline, sup.initial_state(checkpoint, release, AA, cgroup, deadline)


def dispatch(case, work, cgroup):
    root, checkpoint, release, deadline, state = state_for(case, work, cgroup)
    sup.atomic_json(checkpoint, state)
    attempt = root / case
    group = cgroup / f"{root.name}-{case}"
    # Only the deliberate OOM fixture receives a tighter cap. Other runs assert production settings.
    new_cap = 64 * 1024**2 if case == "oom" else sup.MEMORY_MAX
    with sup.lease(work / ".fixture.lock") as handle, patch.object(sup, "MEMORY_MAX", new_cap):
        sup.run_trial(release["trials"][0], release, deadline, state, checkpoint, root, cgroup,
                      lambda: case == "interrupt" and (attempt / "child-pid").is_file(),
                      handle.fileno())
    result = assert_durable(case, root, checkpoint, group)
    metadata = json.loads((attempt / "run-manifest.json").read_text())
    identity = json.loads((attempt / "identity.json").read_text())
    assert identity == {"cpus": [release["cpu_id"]],
                        "cgroup": "0::" + "/" + group.relative_to("/sys/fs/cgroup").as_posix()}
    assert metadata["limits"] == {"memory.max": new_cap, "memory.swap.max": 0, "pids.max": 64}
    assert metadata["release_sha256"] == AA and metadata["trial"]["trial_id"] == case
    assert result["usage"]["memory.peak"] > 0
    if case == "oom":
        assert result["usage"]["memory.events"]["oom_kill"] > 0
    if case == "crash":
        assert result["exit_code"] == 77 and (attempt / "stderr.log").read_bytes() == b"fixture crash\n"
    print(json.dumps({"case": case, "observed": result["status"], "limits": metadata["limits"],
                      "cpu": release["cpu_id"], "exit": result["exit_code"]}), flush=True)


def assert_durable(case, root, checkpoint, group):
    result = json.loads((root / case / "result.json").read_text())
    assert result["status"] == PLAN[case][0], result
    assert result["trial_id"] == case and result["release_sha256"] == AA
    entry = json.loads(checkpoint.read_text())["trials"][case]
    assert all(entry[key] == value for key, value in result.items())
    for name in ("stdout", "stderr"):
        assert result[f"{name}_sha256"] == sup.sha256(root / case / f"{name}.log")
    assert not group.exists()
    return result


def verify_active_group(work, group):
    marker = work / "results" / "overnight" / ".active_dispatch.json"
    marker.parent.mkdir(parents=True, exist_ok=True)
    sup.atomic_json(marker, {"status": "ACTIVE", "cgroup_path": str(group)})
    try:
        sup.check_active_dispatch(work)
    except ValueError as exc:
        assert "orphaned dispatch still has active processes" in str(exc)
    else:
        raise AssertionError("active cgroup marker allowed concurrent dispatch")


def exercise_lost_dispatcher(work, cgroup):
    case = "lost-dispatcher"
    root, checkpoint, release, deadline, state = state_for(case, work, cgroup)
    group = cgroup / f"{root.name}-{case}"
    cmd = [sys.executable, str(Path(__file__).resolve()), "--cgroup-root", str(cgroup),
           "--fixture-worker", str(work)]
    with subprocess.Popen(cmd, start_new_session=True) as worker:
        try:
            wait_for((root / case / "child-pid").is_file)
            verify_active_group(work, group)
            worker.send_signal(signal.SIGKILL)
        finally:
            if worker.poll() is None:
                worker.kill()
            assert worker.wait(timeout=5) == -signal.SIGKILL
    wait_for(lambda: not group.exists())

    def lease_free():
        try:
            with sup.lease(work / ".fixture.lock"):
                return True
        except ValueError:
            return False

    wait_for(lease_free, timeout=2)
    with sup.lease(work / ".fixture.lock"):
        sup.check_active_dispatch(work)
        resumed = sup.initial_state(checkpoint, release, AA, cgroup,
                                   sup.timestamp(json.loads(checkpoint.read_text())["hard_deadline"]))
        sup.recover(resumed, checkpoint, root, cgroup)
    assert resumed["trials"][case]["status"] == "INTERRUPTED"
    assert sup.queue_action(resumed["trials"][case]["status"]) == "SKIP"
    assert (root / case / "stdout.log").read_text() == "started\n"
    print(json.dumps({"case": case, "observed": "INTERRUPTED", "resumed_after_cleanup": True}), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cgroup-root", type=Path, required=True)
    parser.add_argument("--fixture-worker", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    assert sys.platform == "linux" and socket.gethostname().split(".")[0] == "cgra"
    group_root = sup.verified_cgroup_root(args.cgroup_root)
    membership = Path("/proc/self/cgroup").read_text().strip().removeprefix("0::")
    current = Path("/sys/fs/cgroup") / membership.lstrip("/")
    assert current.name == "control" and current.parent == group_root.parent and group_root.name == "trials"
    try:
        sup.verified_cgroup_root(current)
    except ValueError as exc:
        assert "controllers" in str(exc)
    else:
        raise AssertionError("the ordinary service leaf must not replace the delegated trial root")
    assert not list(group_root.glob("q-*")) or args.fixture_worker is not None
    if args.fixture_worker is not None:
        dispatch("lost-dispatcher", args.fixture_worker, group_root)
        raise AssertionError("dispatcher should have been interrupted by the fixture controller")
    with tempfile.TemporaryDirectory(prefix="stage6-supervisor-") as dirname:
        work = Path(dirname).resolve()
        for case in PLAN:
            if case != "lost-dispatcher":
                dispatch(case, work / case, group_root)
        exercise_lost_dispatcher(work / "lost", group_root)


if __name__ == "__main__":
    main()

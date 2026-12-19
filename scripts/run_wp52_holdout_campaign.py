"""WP52 Frozen V3 Holdout & Separated set_phases Campaign Runner.

Enforces:
- WP46-03 non-overwrite guard (`--output-dir` must not exist unless `--resume-from` is given)
- Explicit-only `--resume-from` with parity checks, trailing JSONL crash recovery, and `trial_id` dedup
- Pre-execution verification of HOLDOUT_FREEZE_MANIFEST.json and 23/23 input_sha256
- Linux cgroup v2 MemoryMax=8G wrapper (`systemd-run` shim outside `--output-dir`) and preflight
- Strict track separation between Primary deterministic `g3` (460 trials) and `set_phases` (60 trials)
- Dev-only `--smoke-dev` mode that never reads or executes holdout cases
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import random
import shutil
import signal
import statistics
import subprocess
import sys
import tempfile
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.cgra_a1_official_runner import classify_trial_status  # noqa: E402

FREEZE_MANIFEST = ROOT / "docs/correctness_recovery/20261216t0254z/HOLDOUT_FREEZE_MANIFEST.json"
V3_MANIFEST = ROOT / "docs/correctness_recovery/20261216t0254z/CHALLENGE_SET_MANIFEST_V3.json"

EXPECTED_FREEZE_MANIFEST_SHA256 = "132ccb5edcd9356d8a2a7c8a44414c79eca0add8944962c76f4e5beb90af3d7d"
EXPECTED_HOLDOUT_SHA256 = "ff8346e8b7edd6be483d6cb0ace5362d619fa5f8a22e51a97bde856ff12d0592"
EXPECTED_HOLDOUT_COUNT = 23
MEMORY_MAX_BYTES = 8 * 1024 * 1024 * 1024  # 8589934592

PRIMARY_VARIANTS = ("o6", "o6_sb_twin", "dir_g_lite_v2", "dir_g_lite_v2_nostab")
REP_SEEDS = (20261217, 20261218, 20261219, 20261220, 20261221)

SET_PHASES_CASES = (
    "dense_dependency-64",
    "long_preservation-64",
    "register_pressure_stress-64",
    "resource_saturation-64",
    "topology_constrained_placement-48",
    "mixed_architecture-96",
)
SET_PHASES_VARIANTS = ("dir_g_lite_v2", "dir_g_lite_v2_nostab")
SET_PHASES_SEEDS = (101, 202, 303, 404, 505)
SET_PHASES_SHUFFLE_SEED = 20261222

SMOKE_DEV_CASES = ("high_fanout-24", "long_preservation-24")
SMOKE_SET_PHASES_CASES = ("long_preservation-24",)
SMOKE_REP_SEEDS = (20261217,)
SMOKE_SET_PHASES_SEEDS = (101,)

HISTORICAL_DEC16_CASES = frozenset(
    {
        "sparse_recurrence-64",
        "sparse_recurrence-128",
        "dense_dependency-64",
        "dense_dependency-96",
        "dense_dependency-128",
    }
)

RESUME_PARITY_KEYS = (
    "manifest_sha256",
    "holdout_sha256",
    "track",
    "smoke_dev",
    "git_head",
    "wall_timeout_s",
    "ra_timeout_s",
    "register_count",
)


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _canonical_json_bytes(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()


def _git_head() -> str | None:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def _host_metadata() -> dict:
    return {
        "system": platform.system(),
        "release": platform.release(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "python": platform.python_version(),
        "cpu_count": os.cpu_count(),
        "hostname": platform.node(),
        "taskset_available": shutil.which("taskset") is not None,
        "systemd_run_available": shutil.which("systemd-run") is not None,
    }


def verify_holdout_manifest(
    freeze_manifest_path: Path = FREEZE_MANIFEST,
    v3_manifest_path: Path = V3_MANIFEST,
) -> dict:
    """Verify frozen holdout manifest, holdout_sha256, and 23/23 input_sha256."""
    freeze_bytes = freeze_manifest_path.read_bytes()
    freeze_sha = _sha256_bytes(freeze_bytes)
    if freeze_sha != EXPECTED_FREEZE_MANIFEST_SHA256:
        raise ValueError(
            f"HOLDOUT_FREEZE_MANIFEST sha256 mismatch: {freeze_sha} != {EXPECTED_FREEZE_MANIFEST_SHA256}"
        )
    freeze = json.loads(freeze_bytes.decode())
    if freeze.get("holdout_sha256") != EXPECTED_HOLDOUT_SHA256:
        raise ValueError(
            f"freeze.holdout_sha256 mismatch: {freeze.get('holdout_sha256')} != {EXPECTED_HOLDOUT_SHA256}"
        )

    v3 = json.loads(v3_manifest_path.read_text())
    holdout_cases = [c for c in v3.get("cases", []) if c.get("split") == "holdout"]
    if len(holdout_cases) != EXPECTED_HOLDOUT_COUNT:
        raise ValueError(f"expected {EXPECTED_HOLDOUT_COUNT} holdout cases, got {len(holdout_cases)}")

    holdout_sha = _sha256_bytes(_canonical_json_bytes(holdout_cases))
    if holdout_sha != EXPECTED_HOLDOUT_SHA256:
        raise ValueError(f"holdout_cases sha256 mismatch: {holdout_sha} != {EXPECTED_HOLDOUT_SHA256}")

    freeze_by_id = {entry["case_id"]: entry for entry in freeze.get("cases", [])}
    holdout_ids = {case["case_id"] for case in holdout_cases}
    if set(freeze_by_id) != holdout_ids:
        raise ValueError("holdout case_id set differs between HOLDOUT_FREEZE_MANIFEST and CHALLENGE_SET_MANIFEST_V3")

    for case in holdout_cases:
        cid = case["case_id"]
        freeze_entry = freeze_by_id[cid]
        case_copy = {k: v for k, v in case.items() if k != "input_sha256"}
        computed_sha = _sha256_bytes(_canonical_json_bytes(case_copy))
        if computed_sha != case.get("input_sha256"):
            raise ValueError(f"{cid}: computed input_sha256 {computed_sha} != manifest {case.get('input_sha256')}")
        if computed_sha != freeze_entry.get("input_sha256"):
            raise ValueError(f"{cid}: computed input_sha256 {computed_sha} != freeze {freeze_entry.get('input_sha256')}")
        if case.get("canonical_fingerprint") != freeze_entry.get("canonical_fingerprint"):
            raise ValueError(
                f"{cid}: canonical_fingerprint {case.get('canonical_fingerprint')} != freeze {freeze_entry.get('canonical_fingerprint')}"
            )

    return {
        "manifest_sha256": freeze_sha,
        "holdout_sha256": holdout_sha,
        "holdout_case_count": len(holdout_cases),
        "holdout_cases": holdout_cases,
        "verified_input_sha256": {c["case_id"]: c["input_sha256"] for c in holdout_cases},
        "freeze_manifest": freeze,
    }


def build_connections(arch: dict) -> dict[str, list[int]]:
    """Build deterministic PE adjacency dict for mesh, torus, or king topologies."""
    rows, cols, topology = int(arch["rows"]), int(arch["cols"]), str(arch["topology"])
    offsets = ((0, 1), (0, -1), (1, 0), (-1, 0))
    if topology == "king":
        offsets = offsets + ((1, 1), (1, -1), (-1, 1), (-1, -1))
    elif topology not in ("mesh", "torus"):
        raise ValueError(f"unsupported topology: {topology!r}")
    result: dict[str, list[int]] = {}
    for y in range(rows):
        for x in range(cols):
            i = y * cols + x
            linked: set[int] = set()
            for dy, dx in offsets:
                yy, xx = y + dy, x + dx
                if topology == "torus":
                    yy, xx = yy % rows, xx % cols
                if 0 <= yy < rows and 0 <= xx < cols and yy * cols + xx != i:
                    linked.add(yy * cols + xx)
            result[str(i)] = sorted(linked)
    return result


def _materialize_cases(cases: list[dict], inputs_dir: Path, *, register_count: int, smoke_dev: bool) -> dict[str, dict]:
    inputs_dir.mkdir(parents=True, exist_ok=True)
    min_cap = 12 if smoke_dev else 30
    materialized: dict[str, dict] = {}
    for case in cases:
        cid = case["case_id"]
        arch = case["architecture"]
        target_ii = int(case.get("target_ii", 1))
        max_ii = max(min_cap, target_ii)
        payload = {
            "case_id": cid,
            "family": case["family"],
            "split": case["split"],
            "nodes": case["nodes"],
            "edges": case["edges"],
            "architecture": {
                "rows": int(arch["rows"]),
                "cols": int(arch["cols"]),
                "topology": arch["topology"],
                "latency": int(arch.get("latency", 1)),
            },
            "connections": build_connections(arch),
            "max_ii": max_ii,
            "register_count": register_count,
            "manifest_input_sha256": case["input_sha256"],
            "canonical_fingerprint": case["canonical_fingerprint"],
        }
        in_path = inputs_dir / f"{cid}.json"
        if not in_path.exists():
            in_path.write_text(json.dumps(payload, sort_keys=True, indent=2) + "\n")
        exported_sha = _sha256_bytes(in_path.read_bytes())
        unsat_ev = case.get("unsat_evidence") or {}
        manifest_unsat_cls = unsat_ev.get("classification") if isinstance(unsat_ev, dict) else None
        materialized[cid] = {
            "case_id": cid,
            "family": case["family"],
            "split": case["split"],
            "node_count": len(case["nodes"]),
            "edge_count": len(case["edges"]),
            "topology": arch["topology"],
            "rows": int(arch["rows"]),
            "cols": int(arch["cols"]),
            "target_ii": target_ii,
            "max_ii": max_ii,
            "register_count": register_count,
            "previously_touched_dec16": cid in HISTORICAL_DEC16_CASES,
            "manifest_unsat_classification": manifest_unsat_cls,
            "manifest_input_sha256": case["input_sha256"],
            "exported_input_sha256": exported_sha,
            "input_path": in_path,
        }
    return materialized


class _SystemdShimContext:
    """Create external `systemd-run` wrapper injecting `-p MemoryMax=8G` for inner/outer scopes."""

    def __init__(self, enabled: bool):
        self.enabled = enabled
        self._tmpdir: tempfile.TemporaryDirectory | None = None
        self.env: dict[str, str] = os.environ.copy()
        self.real_systemd_run: str | None = None

    def __enter__(self) -> "_SystemdShimContext":
        if not self.enabled:
            return self
        real = shutil.which("systemd-run")
        if not real:
            raise RuntimeError("systemd-run not found in PATH on Linux")
        self.real_systemd_run = real
        self._tmpdir = tempfile.TemporaryDirectory(prefix="wp52_bin_")
        shim_path = Path(self._tmpdir.name) / "systemd-run"
        shim_code = f"""#!{sys.executable}
import os
import sys

REAL_SYSTEMD_RUN = {real!r}
args = sys.argv[1:]
sep_idx = args.index("--") if "--" in args else len(args)
head = args[:sep_idx]
has_mem_max = any("MemoryMax=" in a for a in head)
if "--user" in head and "--scope" in head and not has_mem_max:
    args = head + ["-p", "MemoryMax=8G"] + args[sep_idx:]
os.execv(REAL_SYSTEMD_RUN, [REAL_SYSTEMD_RUN, *args])
"""
        shim_path.write_text(shim_code)
        shim_path.chmod(0o755)
        self.env["PATH"] = f"{self._tmpdir.name}:{self.env.get('PATH', '')}"
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if self._tmpdir is not None:
            self._tmpdir.cleanup()
            self._tmpdir = None


def run_linux_cgroup_preflight(out_root: Path, env: dict[str, str]) -> dict:
    """Verify Linux cgroup v2 MemoryMax=8G (outer + inner scopes) and 64 MiB -> 1 MiB peak drop."""
    proof_path = out_root / "wp52_linux_cgroup_proof.json"
    timestamp = datetime.now(timezone.utc).isoformat()
    outer_check: dict = {}
    high_trial: dict = {}
    low_trial: dict = {}
    try:
        if not sys.platform.startswith("linux"):
            raise RuntimeError(f"cgroup preflight requires Linux, got {sys.platform}")
        if shutil.which("taskset") is None:
            raise RuntimeError("taskset is required on Linux")
        if shutil.which("systemd-run", path=env.get("PATH")) is None:
            raise RuntimeError("systemd-run is required on Linux")

        step_a_script = (
            "import json; from pathlib import Path\n"
            "cg_line = next(l for l in Path('/proc/self/cgroup').read_text().splitlines() if l.startswith('0::'))\n"
            "cg_path = cg_line[3:].strip()\n"
            "mem_max_raw = (Path('/sys/fs/cgroup') / cg_path.lstrip('/') / 'memory.max').read_text().strip()\n"
            "cpus_line = next(l for l in Path('/proc/self/status').read_text().splitlines() if l.startswith('Cpus_allowed_list:'))\n"
            "cpus = cpus_line.split(':', 1)[1].strip()\n"
            "print(json.dumps({'cgroup_path': cg_path, 'memory_max_bytes': int(mem_max_raw) if mem_max_raw.isdigit() else mem_max_raw, 'cpus_allowed_list': cpus}))\n"
        )
        step_a = subprocess.run(
            [
                "systemd-run",
                "--user",
                "--scope",
                "-q",
                "-p",
                "MemoryAccounting=yes",
                "-p",
                "MemoryMax=8G",
                "--",
                "taskset",
                "-c",
                "0",
                sys.executable,
                "-c",
                step_a_script,
            ],
            env=env,
            capture_output=True,
            text=True,
            timeout=20.0,
        )
        if step_a.returncode != 0:
            raise RuntimeError(f"Step A outer scope check failed (rc={step_a.returncode}): {step_a.stderr}")
        outer_check = json.loads(step_a.stdout.strip().splitlines()[-1])
        if outer_check.get("memory_max_bytes") != MEMORY_MAX_BYTES:
            raise RuntimeError(f"Step A memory.max != {MEMORY_MAX_BYTES}: {outer_check}")
        if outer_check.get("cpus_allowed_list") != "0":
            raise RuntimeError(f"Step A Cpus_allowed_list != '0': {outer_check}")

        with tempfile.TemporaryDirectory(prefix="wp52_preflight_") as pf_dir:
            dummy_in = Path(pf_dir) / "dummy.json"
            dummy_in.write_text("{}\n")
            step_b_script = (
                "import json, sys, time\n"
                "from pathlib import Path\n"
                "sys.path.insert(0, str(Path(sys.argv[1])))\n"
                "from src import cgra_repro_runner\n"
                "dummy_in = Path(sys.argv[2])\n"
                "def _run_alloc(mb):\n"
                "    code = f'import time; b=bytearray({mb}*1024*1024); b[0]=1; b[-1]=1; time.sleep(0.18)'\n"
                "    return cgra_repro_runner.run([sys.executable, '-c', code], input_path=dummy_in, architecture='preflight', timeout_seconds=15.0)\n"
                "print(json.dumps({'high_trial': _run_alloc(64), 'low_trial': _run_alloc(1)}))\n"
            )
            step_b = subprocess.run(
                [sys.executable, "-c", step_b_script, str(ROOT), str(dummy_in)],
                env=env,
                cwd=ROOT,
                capture_output=True,
                text=True,
                timeout=45.0,
            )
        if step_b.returncode != 0:
            raise RuntimeError(f"Step B repro_runner check failed (rc={step_b.returncode}): {step_b.stderr}")
        parsed_b = json.loads(step_b.stdout.strip().splitlines()[-1])
        high_trial = parsed_b["high_trial"]
        low_trial = parsed_b["low_trial"]

        assert high_trial.get("cgroup_isolated") is True, f"high cgroup_isolated={high_trial.get('cgroup_isolated')}"
        assert low_trial.get("cgroup_isolated") is True, f"low cgroup_isolated={low_trial.get('cgroup_isolated')}"
        assert high_trial.get("cgroup_worker_membership_verified") is True, "high membership not verified"
        assert low_trial.get("cgroup_worker_membership_verified") is True, "low membership not verified"
        assert high_trial.get("cgroup_memory_max_bytes") == MEMORY_MAX_BYTES, (
            f"high memory_max={high_trial.get('cgroup_memory_max_bytes')}"
        )
        assert low_trial.get("cgroup_memory_max_bytes") == MEMORY_MAX_BYTES, (
            f"low memory_max={low_trial.get('cgroup_memory_max_bytes')}"
        )
        assert high_trial.get("cgroup_identity") != low_trial.get("cgroup_identity"), "cgroup identities collided"
        high_peak = high_trial.get("cgroup_peak_bytes") or 0
        low_peak = low_trial.get("cgroup_peak_bytes") or 0
        assert high_peak > low_peak + 30 * 1024 * 1024, (
            f"64 MiB -> 1 MiB drop failed: high={high_peak}, low={low_peak}"
        )

        proof = {
            "schema_version": 1,
            "preflight_passed": True,
            "timestamp_utc": timestamp,
            "memory_max_bytes": MEMORY_MAX_BYTES,
            "outer_scope_check": outer_check,
            "high_trial": high_trial,
            "low_trial": low_trial,
        }
        proof_path.write_text(json.dumps(proof, sort_keys=True, indent=2) + "\n")
        return proof
    except Exception as exc:
        proof = {
            "schema_version": 1,
            "preflight_passed": False,
            "timestamp_utc": timestamp,
            "memory_max_bytes": MEMORY_MAX_BYTES,
            "error": f"{type(exc).__name__}: {exc}",
            "outer_scope_check": outer_check,
            "high_trial": high_trial,
            "low_trial": low_trial,
        }
        proof_path.write_text(json.dumps(proof, sort_keys=True, indent=2) + "\n")
        raise


def _model_canonical_sha256(witness_path: Path) -> str | None:
    if not witness_path.exists():
        return None
    try:
        w = json.loads(witness_path.read_text())
    except (OSError, json.JSONDecodeError):
        return None
    canonical = {
        "ii": w.get("ii"),
        "folded_mapping": w.get("folded_mapping"),
        "absolute_time_mapping": w.get("absolute_time_mapping"),
        "allocation": w.get("allocation"),
    }
    return _sha256_bytes(_canonical_json_bytes(canonical))


def _cgroup_oom_detected(cgroup_path: str | None) -> bool:
    if not cgroup_path or not sys.platform.startswith("linux"):
        return False
    events_path = Path("/sys/fs/cgroup") / cgroup_path.lstrip("/") / "memory.events"
    try:
        for line in events_path.read_text().splitlines():
            parts = line.split()
            if len(parts) == 2 and parts[0] in ("oom", "oom_kill") and int(parts[1]) > 0:
                return True
    except (OSError, ValueError):
        return False
    return False


def normalize_trial_status(rec: dict, exit_code: int, *, outer_timeout: bool = False) -> str:
    """Normalize raw runner/worker outcome into the WP52 status taxonomy."""
    if outer_timeout:
        return "OUTER_TIMEOUT"
    timeout_reason = rec.get("timeout_reason")
    if timeout_reason and "wall" in str(timeout_reason).lower():
        return "WALL_TIMEOUT"
    search_status = rec.get("search_status")
    if _cgroup_oom_detected(rec.get("cgroup_path")) or (
        exit_code in (-9, 137) and timeout_reason is None and search_status is None
    ):
        return "OOM"
    if search_status == "TIMEOUT":
        return "RA_TIMEOUT"
    if search_status == "SEARCH_LIMIT_REACHED":
        return "SEARCH_LIMIT_REACHED"
    if search_status == "PROVEN_FEASIBLE":
        if rec.get("independent_validation") is True:
            return "PROVEN_FEASIBLE"
        return "INVALID_WITNESS"
    return "UNKNOWN"


def _cleanup_timed_out_trial(proc: subprocess.Popen, outer_unit: str | None, trial_dir: Path) -> None:
    try:
        os.killpg(proc.pid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    try:
        proc.wait(timeout=0.5)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        try:
            proc.wait(timeout=1.0)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()

    if sys.platform.startswith("linux"):
        if outer_unit:
            try:
                subprocess.run(
                    ["systemctl", "--user", "stop", f"{outer_unit}.scope"],
                    capture_output=True,
                    text=True,
                    timeout=5.0,
                )
            except (OSError, subprocess.SubprocessError):
                pass
        # Best-effort cleanup of any lingering worker/validator referencing this trial_dir.
        needle = str(trial_dir)
        for proc_dir in Path("/proc").iterdir():
            if not proc_dir.name.isdigit():
                continue
            pid = int(proc_dir.name)
            if pid == os.getpid():
                continue
            try:
                cmdline = (proc_dir / "cmdline").read_bytes().replace(b"\x00", b" ").decode(errors="ignore")
            except OSError:
                continue
            if needle in cmdline:
                try:
                    cg_line = next(
                        (l for l in (proc_dir / "cgroup").read_text().splitlines() if l.startswith("0::")),
                        "",
                    )
                    cg_name = Path(cg_line[3:].strip()).name if cg_line else ""
                    if cg_name.startswith("satmapit-trial-") and cg_name.endswith(".scope"):
                        subprocess.run(
                            ["systemctl", "--user", "stop", cg_name],
                            capture_output=True,
                            text=True,
                            timeout=5.0,
                        )
                except (OSError, subprocess.SubprocessError):
                    pass
                try:
                    os.kill(pid, signal.SIGKILL)
                except OSError:
                    pass


def _iqr(vals: list[float]) -> float | None:
    if not vals:
        return None
    if len(vals) < 2:
        return 0.0
    qs = statistics.quantiles(vals, n=4)
    return round(qs[2] - qs[0], 6)


def _summarize_primary_group(items: list[dict], variants: tuple[str, ...]) -> dict[str, dict]:
    by_var: dict[str, list[dict]] = defaultdict(list)
    for row in items:
        by_var[row["variant"]].append(row)

    summary: dict[str, dict] = {}
    for var in variants:
        rows = by_var.get(var, [])
        solved = [r for r in rows if r["solved_ok"]]
        inners = [r["inner_time_seconds"] for r in solved if r["inner_time_seconds"] is not None]
        walls = [r["wall_time_seconds"] for r in solved if r["wall_time_seconds"] is not None]
        cgroups = [r["cgroup_memory_peak_mib"] for r in rows if r.get("cgroup_memory_peak_mib") is not None]

        by_case: dict[str, list[dict]] = defaultdict(list)
        for r in rows:
            by_case[r["case_id"]].append(r)
        unique_cases_solved = sum(1 for c_rows in by_case.values() if any(r["solved_ok"] for r in c_rows))
        solved_cases_majority = sum(
            1 for c_rows in by_case.values() if sum(1 for r in c_rows if r["solved_ok"]) > len(c_rows) / 2.0
        )

        summary[var] = {
            "solved_count": len(solved),
            "solved_cases_majority": solved_cases_majority,
            "unique_cases_solved": unique_cases_solved,
            "total_trials": len(rows),
            "total_cases": len(by_case),
            "par2_mean_s": round(statistics.mean(r["par2_s"] for r in rows), 6) if rows else None,
            "median_inner_s": round(statistics.median(inners), 6) if inners else None,
            "iqr_inner_s": _iqr(inners),
            "median_wall_s": round(statistics.median(walls), 6) if walls else None,
            "iqr_wall_s": _iqr(walls),
            "median_cgroup_mib": round(statistics.median(cgroups), 4) if cgroups else None,
            "max_cgroup_mib": round(max(cgroups), 4) if cgroups else None,
            "isolated_cgroup_count": sum(
                1
                for r in rows
                if r.get("cgroup_isolated") is True and r.get("cgroup_worker_membership_verified") is True
            ),
            "memory_max_8g_verified_count": sum(
                1 for r in rows if r.get("cgroup_memory_max_bytes") == MEMORY_MAX_BYTES
            ),
            "invalid_witness_count": sum(
                1
                for r in rows
                if r.get("search_status") == "PROVEN_FEASIBLE" and r.get("independent_validation") is not True
            ),
            "status_counts": dict(sorted(Counter(r["status"] for r in rows).items())),
            "solver_seed_applied_true": sum(1 for r in rows if r.get("solver_seed_applied") is True),
        }
    return summary


def _compute_hypotheses_metrics(primary_rows: list[dict], summary_overall: dict) -> dict:
    by_cell = {(r["case_id"], r["variant"], r["rep"]): r for r in primary_rows}
    h1: dict[str, dict] = {}
    o6_summary = summary_overall.get("o6", {})
    for var in ("dir_g_lite_v2", "dir_g_lite_v2_nostab"):
        vs = summary_overall.get(var, {})
        paired_speedups = []
        paired_par2_diffs = []
        for (cid, v, rep), r in by_cell.items():
            if v != var:
                continue
            base = by_cell.get((cid, "o6", rep))
            if base is None:
                continue
            paired_par2_diffs.append(r["par2_s"] - base["par2_s"])
            if (
                r["solved_ok"]
                and base["solved_ok"]
                and r.get("inner_time_seconds")
                and base.get("inner_time_seconds")
            ):
                paired_speedups.append(base["inner_time_seconds"] / r["inner_time_seconds"])
        h1[var] = {
            "solved_count_delta_vs_o6": (
                (vs["solved_count"] - o6_summary["solved_count"])
                if vs.get("solved_count") is not None and o6_summary.get("solved_count") is not None
                else None
            ),
            "unique_cases_solved_delta_vs_o6": (
                (vs["unique_cases_solved"] - o6_summary["unique_cases_solved"])
                if vs.get("unique_cases_solved") is not None and o6_summary.get("unique_cases_solved") is not None
                else None
            ),
            "par2_mean_delta_vs_o6_s": (
                round(vs["par2_mean_s"] - o6_summary["par2_mean_s"], 6)
                if vs.get("par2_mean_s") is not None and o6_summary.get("par2_mean_s") is not None
                else None
            ),
            "paired_par2_diff_mean_s": (
                round(statistics.mean(paired_par2_diffs), 6) if paired_par2_diffs else None
            ),
            "paired_inner_speedup_median": (
                round(statistics.median(paired_speedups), 6) if paired_speedups else None
            ),
            "paired_both_solved_count": len(paired_speedups),
            "invalid_witness_count": vs.get("invalid_witness_count", 0),
        }

    v2_par2 = summary_overall.get("dir_g_lite_v2", {}).get("par2_mean_s")
    ns_par2 = summary_overall.get("dir_g_lite_v2_nostab", {}).get("par2_mean_s")
    twin_par2 = summary_overall.get("o6_sb_twin", {}).get("par2_mean_s")
    h2 = {
        "variants_compared": ["dir_g_lite_v2", "dir_g_lite_v2_nostab", "o6_sb_twin"],
        "solved_count_by_variant": {
            v: summary_overall.get(v, {}).get("solved_count")
            for v in ("dir_g_lite_v2", "dir_g_lite_v2_nostab", "o6_sb_twin")
        },
        "par2_mean_s_by_variant": {
            v: summary_overall.get(v, {}).get("par2_mean_s")
            for v in ("dir_g_lite_v2", "dir_g_lite_v2_nostab", "o6_sb_twin")
        },
        "dir_g_lite_v2_minus_nostab_par2_s": (
            round(v2_par2 - ns_par2, 6) if v2_par2 is not None and ns_par2 is not None else None
        ),
        "dir_g_lite_v2_minus_o6_sb_twin_par2_s": (
            round(v2_par2 - twin_par2, 6) if v2_par2 is not None and twin_par2 is not None else None
        ),
    }
    return {"H_primary_1": h1, "H_primary_2": h2}


def _write_primary_results(
    out_root: Path,
    primary_rows: list[dict],
    *,
    meta: dict,
) -> Path:
    summary_overall = _summarize_primary_group(primary_rows, PRIMARY_VARIANTS)
    fresh_rows = [r for r in primary_rows if not r["previously_touched_dec16"]]
    hist_rows = [r for r in primary_rows if r["previously_touched_dec16"]]
    summary_fresh = _summarize_primary_group(fresh_rows, PRIMARY_VARIANTS)
    summary_hist = _summarize_primary_group(hist_rows, PRIMARY_VARIANTS)

    by_family: dict[str, list[dict]] = defaultdict(list)
    for r in primary_rows:
        by_family[r["family"]].append(r)
    summary_by_family = {
        fam: _summarize_primary_group(rows, PRIMARY_VARIANTS)
        for fam, rows in sorted(by_family.items())
    }

    payload = {
        "schema_version": 1,
        "work_package": "WP52",
        "track": "primary",
        "git_head": meta["git_head"],
        "host_metadata": meta["host_metadata"],
        "manifest_sha256": meta["manifest_sha256"],
        "holdout_sha256": meta["holdout_sha256"],
        "smoke_dev": meta["smoke_dev"],
        "wall_timeout_s": meta["wall_timeout_s"],
        "ra_timeout_s": meta["ra_timeout_s"],
        "par2_penalty_s": 2.0 * meta["wall_timeout_s"],
        "total_trials": len(primary_rows),
        "summary_overall": summary_overall,
        "summary_stratified_18_fresh": summary_fresh,
        "summary_stratified_5_historical": summary_hist,
        "summary_by_family": summary_by_family,
        "hypotheses_metrics": _compute_hypotheses_metrics(primary_rows, summary_overall),
        "trials": primary_rows,
    }
    out_path = out_root / "results_wp52_primary.json"
    out_path.write_text(json.dumps(payload, sort_keys=True, indent=2) + "\n")
    return out_path


def _write_set_phases_results(
    out_root: Path,
    sp_rows: list[dict],
    *,
    meta: dict,
) -> Path:
    by_cell: dict[tuple[str, str], list[dict]] = defaultdict(list)
    by_var: dict[str, list[dict]] = defaultdict(list)
    for r in sp_rows:
        by_cell[(r["case_id"], r["variant"])].append(r)
        by_var[r["variant"]].append(r)

    summary_by_case_variant: dict[str, dict] = {}
    for (cid, var), rows in sorted(by_cell.items()):
        solved = [r for r in rows if r["solved_ok"]]
        walls = [r["wall_time_seconds"] for r in rows if r.get("wall_time_seconds") is not None]
        conflicts = [r.get("total_conflicts") for r in rows]
        decisions = [r.get("total_decisions") for r in rows]
        sat_calls = [r.get("sat_calls") for r in rows]
        distinct_stats = len(
            {
                (r.get("total_conflicts"), r.get("total_decisions"))
                for r in rows
                if r.get("total_conflicts") is not None and r.get("total_decisions") is not None
            }
        )
        distinct_models = len(
            {r["model_canonical_sha256"] for r in solved if r.get("model_canonical_sha256") is not None}
        )
        summary_by_case_variant[f"{cid}__{var}"] = {
            "case_id": cid,
            "variant": var,
            "total_trials": len(rows),
            "solved_count": len(solved),
            "distinct_stats": distinct_stats,
            "distinct_models": distinct_models,
            "min_wall_s": round(min(walls), 6) if walls else None,
            "median_wall_s": round(statistics.median(walls), 6) if walls else None,
            "max_wall_s": round(max(walls), 6) if walls else None,
            "conflicts_list": conflicts,
            "decisions_list": decisions,
            "sat_calls_list": sat_calls,
            "invalid_witness_count": sum(
                1
                for r in rows
                if r.get("search_status") == "PROVEN_FEASIBLE" and r.get("independent_validation") is not True
            ),
            "status_counts": dict(sorted(Counter(r["status"] for r in rows).items())),
        }

    summary_by_variant: dict[str, dict] = {}
    for var in SET_PHASES_VARIANTS:
        rows = by_var.get(var, [])
        solved = [r for r in rows if r["solved_ok"]]
        walls = [r["wall_time_seconds"] for r in rows if r.get("wall_time_seconds") is not None]
        cgroups = [r["cgroup_memory_peak_mib"] for r in rows if r.get("cgroup_memory_peak_mib") is not None]
        summary_by_variant[var] = {
            "total_trials": len(rows),
            "solved_count": len(solved),
            "median_wall_s": round(statistics.median(walls), 6) if walls else None,
            "iqr_wall_s": _iqr(walls),
            "median_cgroup_mib": round(statistics.median(cgroups), 4) if cgroups else None,
            "max_cgroup_mib": round(max(cgroups), 4) if cgroups else None,
            "isolated_cgroup_count": sum(
                1
                for r in rows
                if r.get("cgroup_isolated") is True and r.get("cgroup_worker_membership_verified") is True
            ),
            "memory_max_8g_verified_count": sum(
                1 for r in rows if r.get("cgroup_memory_max_bytes") == MEMORY_MAX_BYTES
            ),
            "invalid_witness_count": sum(
                1
                for r in rows
                if r.get("search_status") == "PROVEN_FEASIBLE" and r.get("independent_validation") is not True
            ),
            "solver_seed_applied_true": sum(1 for r in rows if r.get("solver_seed_applied") is True),
            "status_counts": dict(sorted(Counter(r["status"] for r in rows).items())),
        }

    payload = {
        "schema_version": 1,
        "work_package": "WP52",
        "track": "set_phases",
        "git_head": meta["git_head"],
        "host_metadata": meta["host_metadata"],
        "manifest_sha256": meta["manifest_sha256"],
        "holdout_sha256": meta["holdout_sha256"],
        "smoke_dev": meta["smoke_dev"],
        "wall_timeout_s": meta["wall_timeout_s"],
        "ra_timeout_s": meta["ra_timeout_s"],
        "total_trials": len(sp_rows),
        "summary_by_case_variant": summary_by_case_variant,
        "summary_by_variant": summary_by_variant,
        "trials": sp_rows,
    }
    out_path = out_root / "results_wp52_set_phases.json"
    out_path.write_text(json.dumps(payload, sort_keys=True, indent=2) + "\n")
    return out_path


def _load_resume_records(jsonl_path: Path, out_root: Path) -> tuple[dict[str, dict], bool]:
    """Load raw_trials.jsonl with corrupt trailing-line recovery and completion validation."""
    raw_lines = jsonl_path.read_text().splitlines()
    while raw_lines and not raw_lines[-1].strip():
        raw_lines.pop()

    parsed_rows: list[dict] = []
    dropped_trailing = False
    for idx, line in enumerate(raw_lines):
        if not line.strip():
            raise ValueError(f"{jsonl_path}: empty non-trailing line at line {idx + 1}")
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            if idx == len(raw_lines) - 1:
                print(
                    f"[WP52 resume] WARNING: dropping truncated trailing JSONL line {idx + 1}: {exc}",
                    file=sys.stderr,
                )
                dropped_trailing = True
                break
            raise ValueError(f"{jsonl_path}: corrupt non-trailing JSONL line {idx + 1}: {exc}") from exc
        if not isinstance(row, dict) or "trial_id" not in row:
            if idx == len(raw_lines) - 1:
                print(
                    f"[WP52 resume] WARNING: dropping malformed trailing JSONL object at line {idx + 1}",
                    file=sys.stderr,
                )
                dropped_trailing = True
                break
            raise ValueError(f"{jsonl_path}: invalid non-trailing JSONL record at line {idx + 1}")
        parsed_rows.append(row)

    completed_by_id: dict[str, dict] = {}
    for row in parsed_rows:
        tid = row["trial_id"]
        if row["track"] == "primary":
            trial_dir = out_root / "trials" / f"{row['case_id']}__{row['variant']}__r{row['rep']}"
        else:
            trial_dir = (
                out_root / "set_phases_track" / "trials" / f"{row['case_id']}__{row['variant']}__s{row['seed']}"
            )
        if (trial_dir / "trial_record.json").exists() or row.get("status") == "OUTER_TIMEOUT":
            completed_by_id[tid] = row

    return completed_by_id, dropped_trailing


def _trial_dir_for_job(out_root: Path, job: dict) -> Path:
    if job["track"] == "primary":
        return out_root / "trials" / f"{job['case_id']}__{job['variant']}__r{job['rep']}"
    return out_root / "set_phases_track" / "trials" / f"{job['case_id']}__{job['variant']}__s{job['seed']}"


def _run_one_trial(
    job: dict,
    *,
    case_meta: dict,
    out_root: Path,
    args,
    env: dict[str, str],
    use_linux_isolation: bool,
    idx: int,
) -> dict:
    trial_dir = _trial_dir_for_job(out_root, job)
    trial_dir.mkdir(parents=True, exist_ok=True)
    input_path = case_meta["input_path"]

    if job["track"] == "primary":
        worker_cmd = [
            sys.executable,
            "-m",
            "src.cgra_a1_official_runner",
            "--input-json",
            str(input_path),
            "--variant",
            job["variant"],
            "--model",
            "A1",
            "--register-count",
            str(case_meta["register_count"]),
            "--max-ii",
            str(case_meta["max_ii"]),
            "--wall-timeout",
            str(args.wall_timeout),
            "--ra-timeout",
            str(args.ra_timeout),
            "--seed",
            str(job["seed"]),
            "--output-dir",
            str(trial_dir),
        ]
    else:
        worker_cmd = [
            sys.executable,
            str(ROOT / "scripts" / "wp52_set_phases_worker.py"),
            "--input-json",
            str(input_path),
            "--variant",
            job["variant"],
            "--model",
            "A1",
            "--register-count",
            str(case_meta["register_count"]),
            "--max-ii",
            str(case_meta["max_ii"]),
            "--wall-timeout",
            str(args.wall_timeout),
            "--ra-timeout",
            str(args.ra_timeout),
            "--seed",
            str(job["seed"]),
            "--output-dir",
            str(trial_dir),
        ]

    outer_unit = None
    outer_memory_max_bytes = None
    cmd = worker_cmd
    if use_linux_isolation:
        outer_unit = f"wp52-outer-{os.getpid()}-{idx}"
        outer_memory_max_bytes = MEMORY_MAX_BYTES
        cmd = [
            "systemd-run",
            "--user",
            "--scope",
            "-q",
            f"--unit={outer_unit}",
            "-p",
            "MemoryAccounting=yes",
            "-p",
            "MemoryMax=8G",
            "--",
            "taskset",
            "-c",
            "0",
            *worker_cmd,
        ]

    started_at_utc = datetime.now(timezone.utc).isoformat()
    t0 = time.monotonic()
    outer_timeout_expired = False
    exit_code = -1
    proc = subprocess.Popen(
        cmd,
        cwd=ROOT,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    try:
        stdout, stderr = proc.communicate(timeout=args.wall_timeout + 15.0)
        exit_code = proc.returncode
    except subprocess.TimeoutExpired:
        outer_timeout_expired = True
        _cleanup_timed_out_trial(proc, outer_unit, trial_dir)
        stdout, stderr = "", "OUTER_TIMEOUT"
        exit_code = proc.returncode if proc.returncode is not None else -1
    outer_wall_s = round(time.monotonic() - t0, 6)
    finished_at_utc = datetime.now(timezone.utc).isoformat()

    rec_path = trial_dir / "trial_record.json"
    rec = json.loads(rec_path.read_text()) if rec_path.exists() else {}
    status = normalize_trial_status(rec, exit_code, outer_timeout=outer_timeout_expired)
    raw_classify_status = "OUTER_TIMEOUT" if outer_timeout_expired else classify_trial_status(rec, exit_code)

    search_status = rec.get("search_status")
    independent_validation = rec.get("independent_validation")
    solved_ok = bool(status == "PROVEN_FEASIBLE" and independent_validation is True)
    wall_time_seconds = rec.get("wall_time_seconds")
    par2_base_wall = wall_time_seconds if wall_time_seconds is not None else outer_wall_s
    par2_s = round(float(par2_base_wall) if solved_ok else (2.0 * args.wall_timeout), 6)

    witness_path = trial_dir / "witness.json"
    model_canonical_sha256 = _model_canonical_sha256(witness_path) if solved_ok else None

    if job["track"] == "primary":
        solver_seed_applied = False
        phase_seeding_mode = None
    else:
        solver_seed_applied = True
        phase_seeding_mode = "pysat_set_phases"

    verified_feasible_ii = rec.get("verified_feasible_ii")
    certified_min_ii = rec.get("independently_certified_minimum_ii")
    if not solved_ok or verified_feasible_ii != 1:
        certified_min_ii = None

    return {
        "trial_id": job["trial_id"],
        "track": job["track"],
        "case_id": case_meta["case_id"],
        "family": case_meta["family"],
        "node_count": case_meta["node_count"],
        "edge_count": case_meta["edge_count"],
        "topology": case_meta["topology"],
        "rows": case_meta["rows"],
        "cols": case_meta["cols"],
        "target_ii": case_meta["target_ii"],
        "max_ii": case_meta["max_ii"],
        "register_count": case_meta["register_count"],
        "previously_touched_dec16": case_meta["previously_touched_dec16"],
        "manifest_unsat_classification": case_meta["manifest_unsat_classification"],
        "variant": job["variant"],
        "rep": job.get("rep"),
        "seed": job["seed"],
        "solver_seed_applied": solver_seed_applied,
        "phase_seeding_mode": phase_seeding_mode,
        "manifest_input_sha256": case_meta["manifest_input_sha256"],
        "exported_input_sha256": case_meta["exported_input_sha256"],
        "canonical_topology_hash": rec.get("canonical_topology_hash"),
        "status": status,
        "raw_classify_status": raw_classify_status,
        "search_status": search_status,
        "search_reason": rec.get("search_reason"),
        "solved_ok": solved_ok,
        "minimum_ii": rec.get("minimum_ii"),
        "verified_feasible_ii": verified_feasible_ii,
        "independently_certified_minimum_ii": certified_min_ii,
        "independent_validation": independent_validation,
        "witness_sha256": rec.get("witness_sha256"),
        "model_canonical_sha256": model_canonical_sha256,
        "inner_time_seconds": rec.get("inner_time_seconds"),
        "wall_time_seconds": wall_time_seconds,
        "outer_wall_s": outer_wall_s,
        "par2_s": par2_s,
        "worker_vmhwm_mib": rec.get("worker_vmhwm_mib"),
        "cgroup_isolated": rec.get("cgroup_isolated"),
        "cgroup_worker_membership_verified": rec.get("cgroup_worker_membership_verified"),
        "cgroup_identity": rec.get("cgroup_identity"),
        "cgroup_memory_max_bytes": rec.get("cgroup_memory_max_bytes"),
        "outer_memory_max_bytes": outer_memory_max_bytes,
        "cgroup_memory_peak_mib": rec.get("cgroup_memory_peak_mib"),
        "cgroup_peak_timestamp_utc": rec.get("cgroup_peak_timestamp_utc"),
        "sat_calls": rec.get("sat_calls"),
        "set_phases_invocations": rec.get("set_phases_invocations"),
        "total_conflicts": rec.get("total_conflicts"),
        "total_decisions": rec.get("total_decisions"),
        "runtime_feature_trace": rec.get("runtime_feature_trace"),
        "exit_code": exit_code,
        "timeout_reason": "outer_timeout" if outer_timeout_expired else rec.get("timeout_reason"),
        "full_timeout_failure_reason": (
            "timeout=outer_timeout"
            if outer_timeout_expired
            else rec.get("full_timeout_failure_reason")
        ),
        "started_at_utc": started_at_utc,
        "finished_at_utc": finished_at_utc,
    }


def _build_jobs(
    cases_by_id: dict[str, dict],
    *,
    track: str,
    smoke_dev: bool,
) -> list[dict]:
    jobs: list[dict] = []
    if track in ("primary", "all"):
        case_ids = list(SMOKE_DEV_CASES) if smoke_dev else list(cases_by_id.keys())
        rep_seeds = SMOKE_REP_SEEDS if smoke_dev else REP_SEEDS
        for rep_idx, seed in enumerate(rep_seeds, 1):
            rep_jobs = [
                {
                    "trial_id": f"primary:{cid}:{var}:r{rep_idx}",
                    "track": "primary",
                    "case_id": cid,
                    "variant": var,
                    "rep": rep_idx,
                    "seed": seed,
                }
                for cid in case_ids
                for var in PRIMARY_VARIANTS
            ]
            random.Random(seed).shuffle(rep_jobs)
            jobs.extend(rep_jobs)

    if track in ("set-phases", "all"):
        sp_cases = list(SMOKE_SET_PHASES_CASES) if smoke_dev else list(SET_PHASES_CASES)
        sp_seeds = SMOKE_SET_PHASES_SEEDS if smoke_dev else SET_PHASES_SEEDS
        sp_jobs = [
            {
                "trial_id": f"set_phases:{cid}:{var}:s{seed}",
                "track": "set_phases",
                "case_id": cid,
                "variant": var,
                "rep": None,
                "seed": seed,
            }
            for cid in sp_cases
            for var in SET_PHASES_VARIANTS
            for seed in sp_seeds
        ]
        if not smoke_dev:
            random.Random(SET_PHASES_SHUFFLE_SEED).shuffle(sp_jobs)
        jobs.extend(sp_jobs)

    return jobs


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        required=True,
        help="New output directory (WP46-03 non-overwrite unless --resume-from is provided).",
    )
    parser.add_argument(
        "--resume-from",
        type=Path,
        default=None,
        help="Explicit existing run directory containing campaign_meta.json and raw_trials.jsonl.",
    )
    parser.add_argument(
        "--track",
        choices=("primary", "set-phases", "all"),
        default="all",
    )
    parser.add_argument("--smoke-dev", action="store_true")
    parser.add_argument("--preflight-only", action="store_true")
    parser.add_argument("--skip-cgroup-check", action="store_true")
    parser.add_argument("--wall-timeout", type=float, default=30.0)
    parser.add_argument("--ra-timeout", type=float, default=2.0)
    parser.add_argument("--register-count", type=int, default=4)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)

    if args.skip_cgroup_check and not args.smoke_dev:
        print(
            "ERROR: --skip-cgroup-check is allowed ONLY when --smoke-dev is also passed.",
            file=sys.stderr,
        )
        return 2

    out_root = args.output_dir.resolve()
    resume_root = args.resume_from.resolve() if args.resume_from is not None else None

    if resume_root is None:
        # WP46-03 strict non-overwrite guard (raises FileExistsError if directory already exists).
        out_root.mkdir(parents=True, exist_ok=False)
    else:
        if not resume_root.is_dir():
            print(f"ERROR: --resume-from directory does not exist: {resume_root}", file=sys.stderr)
            return 2
        if not (resume_root / "campaign_meta.json").exists() or not (resume_root / "raw_trials.jsonl").exists():
            print(
                f"ERROR: --resume-from missing campaign_meta.json or raw_trials.jsonl in {resume_root}",
                file=sys.stderr,
            )
            return 2
        if out_root != resume_root:
            out_root.mkdir(parents=True, exist_ok=False)

    use_linux_isolation = not (args.skip_cgroup_check and args.smoke_dev)
    if use_linux_isolation and not sys.platform.startswith("linux"):
        print(
            f"ERROR: Linux cgroup v2 isolation is required on non-smoke-dev runs (platform={sys.platform}).",
            file=sys.stderr,
        )
        return 2

    with _SystemdShimContext(enabled=use_linux_isolation) as shim:
        if use_linux_isolation:
            try:
                run_linux_cgroup_preflight(out_root, shim.env)
            except Exception as exc:
                print(f"ERROR: Linux cgroup v2 preflight failed: {exc}", file=sys.stderr)
                return 1
            if args.preflight_only:
                print(f"PREFLIGHT OK: {out_root / 'wp52_linux_cgroup_proof.json'}")
                return 0
        elif args.preflight_only:
            print("ERROR: --preflight-only cannot be combined with --skip-cgroup-check.", file=sys.stderr)
            return 2

        git_head = _git_head()
        host_meta = _host_metadata()

        if args.smoke_dev:
            v3 = json.loads(V3_MANIFEST.read_text())
            manifest_sha256 = _sha256_bytes(V3_MANIFEST.read_bytes())
            holdout_sha256 = None
            dev_by_id = {
                c["case_id"]: c
                for c in v3.get("cases", [])
                if c.get("split") == "dev" and c.get("case_id") in SMOKE_DEV_CASES
            }
            if set(dev_by_id) != set(SMOKE_DEV_CASES):
                raise RuntimeError("Missing expected smoke-dev cases in CHALLENGE_SET_MANIFEST_V3.json")
            selected_cases = [dev_by_id[cid] for cid in SMOKE_DEV_CASES]
        else:
            verified = verify_holdout_manifest()
            manifest_sha256 = verified["manifest_sha256"]
            holdout_sha256 = verified["holdout_sha256"]
            selected_cases = verified["holdout_cases"]

        campaign_meta = {
            "schema_version": 1,
            "work_package": "WP52",
            "created_at_utc": datetime.now(timezone.utc).isoformat(),
            "git_head": git_head,
            "host_metadata": host_meta,
            "manifest_sha256": manifest_sha256,
            "holdout_sha256": holdout_sha256,
            "track": args.track,
            "smoke_dev": bool(args.smoke_dev),
            "wall_timeout_s": float(args.wall_timeout),
            "ra_timeout_s": float(args.ra_timeout),
            "register_count": int(args.register_count),
        }

        completed_by_id: dict[str, dict] = {}
        jsonl_path = out_root / "raw_trials.jsonl"

        if resume_root is not None:
            prior_meta = json.loads((resume_root / "campaign_meta.json").read_text())
            for key in RESUME_PARITY_KEYS:
                if prior_meta.get(key) != campaign_meta.get(key):
                    print(
                        f"ERROR: --resume-from parity mismatch on {key}: "
                        f"prior={prior_meta.get(key)!r} != current={campaign_meta.get(key)!r}",
                        file=sys.stderr,
                    )
                    return 2
            completed_by_id, dropped_trailing = _load_resume_records(
                resume_root / "raw_trials.jsonl", resume_root
            )
            if out_root != resume_root:
                for sub in ("inputs", "trials", "set_phases_track"):
                    src_sub = resume_root / sub
                    if src_sub.exists():
                        shutil.copytree(src_sub, out_root / sub, dirs_exist_ok=True)
                (out_root / "campaign_meta.json").write_text(json.dumps(prior_meta, sort_keys=True, indent=2) + "\n")
                with jsonl_path.open("w") as f:
                    for row in completed_by_id.values():
                        f.write(json.dumps(row, sort_keys=True) + "\n")
            elif dropped_trailing:
                with jsonl_path.open("w") as f:
                    for row in completed_by_id.values():
                        f.write(json.dumps(row, sort_keys=True) + "\n")
            campaign_meta = prior_meta
        else:
            (out_root / "campaign_meta.json").write_text(json.dumps(campaign_meta, sort_keys=True, indent=2) + "\n")

        cases_meta = _materialize_cases(
            selected_cases,
            out_root / "inputs",
            register_count=args.register_count,
            smoke_dev=bool(args.smoke_dev),
        )
        jobs = _build_jobs(cases_meta, track=args.track, smoke_dev=bool(args.smoke_dev))

        remaining = [job for job in jobs if job["trial_id"] not in completed_by_id]
        print(
            f"[WP52] track={args.track} smoke_dev={args.smoke_dev} "
            f"total_jobs={len(jobs)} resumed={len(completed_by_id)} remaining={len(remaining)}",
            flush=True,
        )

        with jsonl_path.open("a") as jsonl_handle:
            for idx, job in enumerate(remaining, 1):
                row = _run_one_trial(
                    job,
                    case_meta=cases_meta[job["case_id"]],
                    out_root=out_root,
                    args=args,
                    env=shim.env,
                    use_linux_isolation=use_linux_isolation,
                    idx=idx,
                )
                completed_by_id[row["trial_id"]] = row
                jsonl_handle.write(json.dumps(row, sort_keys=True) + "\n")
                jsonl_handle.flush()
                if idx % 20 == 0 or idx == len(remaining):
                    print(
                        f"[WP52] progress {idx}/{len(remaining)} "
                        f"({row['trial_id']} -> {row['status']})",
                        flush=True,
                    )

        ordered_records = [completed_by_id[job["trial_id"]] for job in jobs if job["trial_id"] in completed_by_id]
        if args.track in ("primary", "all"):
            primary_rows = [r for r in ordered_records if r["track"] == "primary"]
            _write_primary_results(out_root, primary_rows, meta=campaign_meta)
        if args.track in ("set-phases", "all"):
            sp_rows = [r for r in ordered_records if r["track"] == "set_phases"]
            _write_set_phases_results(out_root, sp_rows, meta=campaign_meta)

    print(f"[WP52] COMPLETE: {out_root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

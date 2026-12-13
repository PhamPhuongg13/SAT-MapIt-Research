"""Run the reviewed smoke cases, serialized within an existing VM workspace."""

import argparse
import csv
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import tempfile
from time import monotonic

# Isolated Python ignores PYTHONPATH and user site-packages.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from provenance import BUNDLE, FIXTURES, PINS, TOOLS, exclusive_workspace_lease, verify
from witness import verdict


def command(root, run, tool, checked, env):
    repos = checked["repositories"]
    scripts = BUNDLE / "scripts"
    if tool.startswith("ramp"):
        fixture = FIXTURES[tool]
        spec = PINS["ramp"][tool]
        config = checked["configuration"]
        return [str(root / spec["binary"]), "-NODE", str(BUNDLE / fixture["nodes"]),
                "-EDGE", str(BUNDLE / fixture["edges"]), "-X", str(config["rows"]),
                "-Y", str(config["cols"]), "-R", str(config["registers"]), *spec["args"]], run

    python = [checked["python"]["python"], "-I", "-S", "-B", "-u", "-X", f"pycache_prefix={run / 'empty-pycache'}"]
    site_packages = checked["python"]["site_packages"]
    if tool == "lite":
        cwd = Path(repos[tool]["path"]) / "Mapper"
        entry = "import site; site.setquit(); import runpy,sys; sys.path.insert(0,sys.argv[1]); sys.path.insert(0,sys.argv[2]); runpy.run_path(sys.argv[3],run_name='__main__')"
        return [*python, "-c", entry, site_packages, str(cwd), str(cwd / "main.py")], cwd
    if tool.startswith("original"):
        repo = Path(repos[tool]["path"])
        prefix = (repo / "benchmarks/StringSearch/stringsearch1" if tool == "original-legacy"
                  else BUNDLE / "benchmarks/smoke_original_native/acc")
        entry = ("import site; site.setquit(); import runpy,sys; site,script,repo,mode,prefix=sys.argv[1:]; "
                 "sys.path.insert(0,site); sys.argv=[script,repo,mode,prefix]; "
                 "runpy.run_path(script,run_name='__main__')")
        return [*python, "-c", entry, site_packages, str(scripts / "run-original-legacy.py"),
                str(repo), tool, str(prefix)], run

    env["SAT_MAPIT_OFFICIAL_DIR"] = repos["original"]["path"]
    env["SAT_MAPIT_LITE_DIR"] = repos["lite"]["path"]
    cwd = Path(repos["research"]["path"])
    if tool == "research":
            entry = ("import site; site.setquit(); import sys; site,root=sys.argv[1:]; sys.path.insert(0,site); "
                     "sys.path.insert(0,root); import pytest; "
                     "raise SystemExit(pytest.main(['-q','-c','/dev/null','--rootdir',root,"
                     "'-p','no:cacheprovider',root+'/tests']))")
    else:
        entry = ("import site; site.setquit(); import runpy,sys; site,root=sys.argv[1:]; sys.path.insert(0,site); "
                 "sys.path.insert(0,root); runpy.run_module('src.cgra_min_ii_verified',run_name='__main__')")
    return [*python, "-c", entry, site_packages, str(cwd)], cwd


def terminate_group(process):
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass


def execute(argv, cwd, run, env, timeout):
    measured = ["/usr/bin/time", "-o", str(run / "resource-usage.txt"), "-f",
                "%e %U %S %M %x", *argv]
    start = monotonic()
    timed_out = False
    with (run / "execution.log").open("wb") as log:
        process = subprocess.Popen(measured, cwd=cwd, env=env, stdout=log,
                                   stderr=subprocess.STDOUT, start_new_session=True)
        try:
            process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
        finally:
            terminate_group(process)
            process.wait()
    elapsed = monotonic() - start
    usage = {"wall_seconds": elapsed}
    path = run / "resource-usage.txt"
    if path.exists() and path.read_text().splitlines():
        fields = path.read_text().splitlines()[-1].split()
        if len(fields) == 5:
            usage.update(zip(("process_wall_seconds", "user_seconds", "system_seconds", "peak_rss_kib"),
                             [float(v) for v in fields[:3]] + [int(fields[3])]))
    return process.returncode, timed_out, usage, measured


def write_json(path, data):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
    os.replace(temporary, path)


def record(run, manifest, validation):
    for name, data in (("run-manifest", manifest), ("validation", validation)):
        write_json(run / f"{name}.json", data)
    fields = {"tool": manifest["tool"], "repeat_index": manifest["repeat_index"],
              "status": validation["status"], "validation": validation.get("validation"),
              "ii": validation.get("ii"), "returncode": manifest.get("returncode"),
              **manifest.get("usage", {})}
    with (run / "result.csv").open("w") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(fields))
        writer.writeheader()
        writer.writerow(fields)


def one_run(root, tool, index, count, timeout):
    run = Path(tempfile.mkdtemp(prefix=f"review-{tool}.", dir=root / "logs"))
    manifest = {"schema_version": 1, "tool": tool, "repeat_index": index, "repeat_count": count,
                "started_utc": datetime.now(timezone.utc).isoformat(), "timeout_seconds": timeout,
                "seed": None, "seed_policy": "upstream time(NULL)" if tool.startswith("ramp") else
                "upstream defaults, seed not controlled", "serial_scope": str(root)}
    try:
        # Keep ambient language, Python, loader and pytest settings out of the mapper.
        env = {"PATH": "/usr/bin:/bin", "HOME": str(run), "TMPDIR": str(run), "LC_ALL": "C.UTF-8",
               "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1"}
        manifest["provenance"] = verify(root, tool)
    except (ValueError, OSError, KeyError) as error:
        validation = {"status": "unsupported_input", "reason": str(error), "validation": "not_validated"}
    else:
        argv, cwd = command(root, run, tool, manifest["provenance"], env)
        manifest.update(argv=argv, cwd=str(cwd), environment=env)
        write_json(run / "run-manifest.json", manifest)
        try:
            rc, timeout_hit, usage, measured = execute(argv, cwd, run, env, timeout)
        except OSError as error:
            validation = {"status": "mapping_failed", "reason": str(error), "validation": "not_validated"}
        else:
            manifest.update(returncode=rc, timed_out=timeout_hit, usage=usage, timed_argv=measured)
            log = (run / "execution.log").read_text(errors="replace")
            validation = verdict(tool, log, run, manifest["provenance"]["configuration"], rc, timeout_hit)
    manifest["finished_utc"] = datetime.now(timezone.utc).isoformat()
    record(run, manifest, validation)
    print(json.dumps({"directory": str(run), "status": validation["status"],
                      "reason": validation.get("reason"), "ii": validation.get("ii")}), flush=True)
    return {"witness_fully_validated": 0, "tests_passed": 0, "witness_partially_validated": 3,
            "feasibility_proven": 0, "unsupported_input": 2, "timeout": 124}.get(validation["status"], 1)


def interrupted(signum, _frame):
    raise SystemExit(128 + signum)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tool", choices=TOOLS)
    parser.add_argument("--repeat", type=int, default=1)
    parser.add_argument("--timeout", type=float, default=180)
    options = parser.parse_args()
    if not 1 <= options.repeat <= 100 or not 0 < options.timeout <= 3600:
        parser.error("repeat must be in 1..100 and timeout must be in (0, 3600]")
    if sys.platform != "linux" or socket.gethostname().split(".")[0] != "cgra":
        parser.error("execute on VM cgra")
    root = Path(os.environ.get("CGRA_WORKSPACE", "~/CGRA-Research")).expanduser().resolve(strict=True)
    (root / "logs").mkdir(exist_ok=True)
    signal.signal(signal.SIGTERM, interrupted)
    signal.signal(signal.SIGHUP, interrupted)
    with exclusive_workspace_lease():
        statuses = [one_run(root, options.tool, index + 1, options.repeat, options.timeout)
                    for index in range(options.repeat)]
    return max(statuses)


if __name__ == "__main__":
    raise SystemExit(main())

"""Fail-closed checks against the reviewed setup pins."""

import hashlib
import contextlib
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys

BUNDLE = Path(__file__).resolve().parent.parent
PINS = json.loads((BUNDLE / "environment/pins.json").read_text())
FIXTURES = json.loads((BUNDLE / "environment/fixtures.json").read_text())
TOOLS = tuple(PINS["configurations"])


def cgroup_populated_state(contents):
    events = dict(line.split() for line in contents.splitlines())
    require(events.get("populated") in {"0", "1"}, "cgroup.events has no valid populated field")
    return events["populated"]


@contextlib.contextmanager
def exclusive_workspace_lease():
    """Serialize restores and all runner entry points across workspace paths."""
    path = Path.home() / "CGRA-Research/logs/.review-run.lock"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        marker = Path.home() / "CGRA-Research/results/overnight/.active_dispatch.json"
        if marker.exists():
            require(marker.is_file() and not marker.is_symlink(),
                    "active dispatch marker is not a regular file")
            state = json.loads(marker.read_text())
            require(state.get("status") in {"ACTIVE", "IDLE", "ORPHAN_DRAINED"},
                    "active dispatch marker has an unknown status")
            if state["status"] == "ACTIVE":
                group = Path(state["cgroup_path"])
                require(group.is_absolute() and group.is_relative_to("/sys/fs/cgroup"),
                        "active dispatch record has an invalid cgroup path")
                require(group != Path("/sys/fs/cgroup") and group == group.resolve(),
                        "active dispatch cgroup path is not canonical")
                try:
                    populated = cgroup_populated_state((group / "cgroup.events").read_text()) \
                        if group.exists() else "0"
                except (OSError, ValueError) as error:
                    raise ProvenanceError("active dispatch cgroup cannot be verified; refusing overlap") from error
                require(populated == "0",
                        f"orphaned dispatch still has active processes: {group}")
                state.update(status="ORPHAN_DRAINED", recovered_at=datetime.now(timezone.utc).isoformat())
                temporary = marker.with_suffix(".json.tmp")
                temporary.write_text(json.dumps(state, sort_keys=True, indent=2) + "\n")
                os.replace(temporary, marker)
        yield


class ProvenanceError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise ProvenanceError(message)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def output(*args, cwd=None):
    try:
        return subprocess.check_output(args, cwd=cwd, stderr=subprocess.PIPE)
    except subprocess.CalledProcessError as error:
        raise ProvenanceError(f"{args[0]} check failed: {error.stderr.decode(errors='replace').strip()}") from error


def git(repo, *args):
    return output("git", "--no-replace-objects", "-C", str(repo), *args)


def generated(path):
    return "__pycache__" in path.parts and path.suffix == ".pyc"


def check_tree(repo, revision, scopes, prefix="", source=None):
    """Rehash bytes on disk, bypassing Git's index/stat and assume-unchanged flags."""
    expected = set()
    entries = git(repo, "ls-tree", "-rz", revision, "--", *scopes)
    require(bool(entries), f"no tracked source for {scopes}")
    for entry in entries.decode().strip("\0").split("\0"):
        info, name = entry.split("\t", 1)
        mode, kind, digest = info.split()
        relative = Path(name).relative_to(prefix) if prefix else Path(name)
        if generated(relative):
            continue
        path = (source or repo) / relative
        require(kind == "blob" and path.is_file() and not path.is_symlink(),
                f"missing or non-regular tracked source: {path}")
        content = path.read_bytes()
        blob = hashlib.sha1(f"blob {len(content)}\0".encode() + content).hexdigest()
        require(blob == digest and bool(path.stat().st_mode & stat.S_IXUSR) == (mode == "100755"),
                f"tracked source changed: {path}")
        expected.add(path)
    roots = [source] if source else [repo / scope for scope in scopes]
    for root in roots:
        if root.is_dir():
            for path in root.rglob("*"):
                if not path.is_dir() or path.is_symlink():
                    require(path in expected or (generated(path) and not path.is_symlink()),
                            f"unexpected file in source tree: {path}")
    return len(expected)


def check_repo(root, name):
    relative, url, revision, scopes = PINS["repositories"][name]
    repo = root / relative
    require(git(repo, "rev-parse", "HEAD").decode().strip() == revision,
            f"incorrect revision: {name}, expected {revision}")
    count = check_tree(repo, revision, scopes)
    if name == "research":
        tracked_root = set(git(repo, "ls-tree", "--name-only", revision).decode().splitlines())
        for path in repo.iterdir():
            require(path.name in tracked_root or path.name in {".git", ".pytest_cache", ".hypothesis"},
                    f"unexpected Research root entry: {path}")
        for directory in ("src", "tests"):
            require((repo / directory).resolve(strict=True) == repo / directory,
                    f"symlinked Research source: {directory}")
        for name in ("conftest.py", "pytest.ini", "pyproject.toml", "setup.cfg", "tox.ini"):
            require(not (repo / name).exists(), f"unexpected pytest configuration: {name}")
    return {"path": str(repo), "upstream": url, "revision": revision, "tracked_files_verified": count}


def versions(name):
    lock = (BUNDLE / "environment/locks" / f"{name}.txt").read_text().splitlines()
    return {normalize(k): v for k, v in (line.split("==") for line in lock)}


def normalize(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def check_env(root, name):
    venv = root / PINS["venvs"][name]
    python = venv / "bin/python"
    code = (
        "import importlib.metadata as m,json,platform,sys;"
        "print(json.dumps([platform.python_version(),[(d.metadata['Name'],d.version) "
        "for d in m.distributions(path=[sys.argv[1]])]]))"
    )
    version = PINS["python"]
    site_packages = venv / "lib" / f"python{'.'.join(version.split('.')[:2])}" / "site-packages"
    require(python.is_file() and site_packages.is_dir() and not site_packages.is_symlink(),
            f"missing or unsafe virtual environment: {venv}")
    config = (venv / "pyvenv.cfg").read_text()
    require(re.search(r"(?m)^include-system-site-packages\s*=\s*false\s*$", config, re.I) is not None and
            re.search(rf"(?m)^version\s*=\s*{re.escape(version)}\s*$", config) is not None,
            f"unexpected virtual environment configuration: {venv / 'pyvenv.cfg'}")
    actual_version, deps = json.loads(output(str(python), "-I", "-S", "-B", "-X",
                                             "pycache_prefix=/dev/null/empty", "-c", code,
                                             str(site_packages)))
    require(actual_version == version, f"incorrect Python version: {python}")
    installed = {normalize(k): v for k, v in deps}
    require(len(installed) == len(deps) and installed == versions(name), f"dependency lock mismatch: {name}")
    return {"python": str(python), "version": version, "site_packages": str(site_packages),
            "dependencies": installed, "site_startup": "disabled with -S; site-packages inserted explicitly"}


def check_hashes(root, expected):
    actual = {}
    for relative, digest in expected.items():
        path = root / relative
        require(path.is_file() and not path.is_symlink() and sha256(path) == digest,
                f"checksum mismatch: {path}")
        actual[str(path)] = digest
    return actual


def graph(tool):
    spec = FIXTURES[tool]
    rows = (BUNDLE / spec["nodes"]).read_text().splitlines()
    edges = [line.split() for line in (BUNDLE / spec["edges"]).read_text().splitlines()]
    if tool.startswith("ramp"):
        nodes = {int(row[0]) for row in map(str.split, rows) if row[1] != "30"}
        internal = [(int(s), int(t), int(d), kind) for s, t, d, kind, _ in edges
                    if int(s) in nodes and int(t) in nodes]
    else:
        nodes = {int(row[0]) for row in map(str.split, rows)
                 if tool != "original" or row[1] == "instruction"}
        internal = [(int(s), int(t), int(d), int(l)) for s, t, d, l in edges
                    if int(s) in nodes and int(t) in nodes]
    if tool == "lite":
        require(nodes == {n for s, t, _, _ in internal for n in (s, t)},
                "Lite nodes must match its edge-derived node set")
    metadata = {"instruction_nodes": len(nodes), "internal_edges": len(internal)}
    require(metadata == spec["graph_metadata"], "fixture graph metadata mismatch")
    return nodes, internal


def build_command(spec, paths):
    return ["g++", "-std=c++11", "-O3", "-Wall", *spec["flags"], *paths, "-o", spec["binary"]]


def check_compiler():
    compiler = output("g++", "--version").decode().splitlines()[0]
    require(compiler == PINS["compiler"], f"compiler mismatch: {compiler}")
    return compiler


def verify(root, tool):
    report = {"configuration": PINS["configurations"][tool], "repositories": {}}
    if tool.startswith("ramp"):
        spec = PINS["ramp"][tool]
        report["repositories"]["ccf"] = check_repo(root, "ccf")
        ccf = root / PINS["repositories"]["ccf"][0]
        require(git(ccf, "rev-parse", spec["revision"] + "^{commit}").decode().strip() == spec["revision"],
                "missing exact RAMP revision")
        if tool == "ramp-v1":
            check_tree(ccf, spec["revision"], [spec["git_source"]],
                       spec["git_source"], root / spec["build_source"])
        report["compiler"] = check_compiler()
        report["binary"] = check_hashes(root, {spec["binary"]: spec["sha256"]})
        sources = sorted(str(p.relative_to(root)) for p in (root / spec["build_source"]).glob("*.cpp"))
        report["ramp_build"] = {"revision": spec["revision"], "argv": build_command(spec, sources)}
    else:
        repo = "research" if tool == "research-demo" else tool
        names = [repo, "original", "lite"] if repo == "research" else [repo]
        env = "original" if tool == "original-legacy" else repo
        if env == "original" and repo != "original":
            names.append("original")
        report["repositories"] = {name: check_repo(root, name) for name in names}
        report["python"] = check_env(root, env)
    if tool in FIXTURES:
        spec = FIXTURES[tool]
        report["inputs"] = check_hashes(BUNDLE, spec["fixture_sha256"])
        if spec["upstream_input_sha256"]:
            report["inputs"].update(check_hashes(root / PINS["repositories"][tool][0],
                                                 spec["upstream_input_sha256"]))
        graph(tool)
        report["graph_metadata"] = spec["graph_metadata"]
    report["controls"] = {path.name: sha256(path) for path in (
        BUNDLE / "environment/pins.json", BUNDLE / "environment/fixtures.json",
        *(BUNDLE / "scripts").glob("*.py"),
    )}
    return report

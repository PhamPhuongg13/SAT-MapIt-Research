"""Restore pinned components under an explicit workspace on VM cgra."""

import argparse
import json
from pathlib import Path
import socket
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from provenance import (
    BUNDLE, PINS, TOOLS, build_command, check_compiler, check_env, check_hashes,
    check_repo, check_tree, exclusive_workspace_lease, git, require, sha256, verify,
)


def install_repo(root, name):
    relative, url, revision, scopes = PINS["repositories"][name]
    repo = root / relative
    if not repo.exists():
        repo.parent.mkdir(parents=True, exist_ok=True)
        args = ["git", "clone", "--no-checkout"]
        if name == "ccf":
            args.append("--filter=blob:none")
        subprocess.run([*args, url, str(repo)], check=True)
        if name == "ccf":
            subprocess.run(["git", "-C", str(repo), "sparse-checkout", "set", "mappings/RAMP/src"], check=True)
        subprocess.run(["git", "-C", str(repo), "checkout", "--detach", revision], check=True)
    check_repo(root, name)


def install_venv(root, name, python):
    venv = root / PINS["venvs"][name]
    if not venv.exists():
        subprocess.run([python, "-m", "venv", str(venv)], check=True)
        lock = BUNDLE / "environment/locks" / f"{name}.txt"
        subprocess.run([str(venv / "bin/python"), "-I", "-m", "pip", "--isolated", "install",
                        "--disable-pip-version-check", "--index-url", "https://pypi.org/simple",
                        "--no-deps", "--only-binary=:all:", "-r", str(lock)], check=True)
    check_env(root, name)


def export_v1(root, spec):
    ccf = root / PINS["repositories"]["ccf"][0]
    source = root / spec["build_source"]
    prefix = spec["git_source"]
    if not source.exists():
        source.mkdir(parents=True)
        entries = git(ccf, "ls-tree", "-rz", spec["revision"], "--", prefix).decode()
        for item in entries.strip("\0").split("\0"):
            info, path = item.split("\t", 1)
            mode, kind, blob = info.split()
            require(kind == "blob" and mode in {"100644", "100755"}, f"unexpected v1 source: {path}")
            target = source / Path(path).relative_to(prefix)
            target.write_bytes(git(ccf, "cat-file", "blob", blob))
            target.chmod(int(mode[-3:], 8))
    check_tree(ccf, spec["revision"], [prefix], prefix, source)


def install_ramp(root, name, compiler):
    spec = PINS["ramp"][name]
    if name == "ramp-v1":
        export_v1(root, spec)
    target = root / spec["binary"]
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        sources = sorted(str(p.relative_to(root)) for p in (root / spec["build_source"]).glob("*.cpp"))
        argv = build_command(spec, sources)
        with (target.parent / "build.log").open("w") as log:
            log.write(json.dumps(argv) + "\n")
            log.flush()
            outcome = subprocess.run(argv, cwd=root, stdout=log, stderr=subprocess.STDOUT)
        if outcome.returncode:
            if target.is_file():
                target.rename(target.with_suffix(".unverified"))
            outcome.check_returncode()
        actual = sha256(target)
        provenance = {"revision": spec["revision"], "compiler": compiler, "argv": argv,
                      "actual_sha256": actual, "expected_sha256": spec["sha256"]}
        (target.parent / "build.json").write_text(json.dumps(provenance, indent=2) + "\n")
        if actual != spec["sha256"]:
            target.rename(target.with_suffix(".unverified"))
            raise ValueError(f"binary digest differs for {name}; see {target.parent / 'build.json'}")
    check_hashes(root, {spec["binary"]: spec["sha256"]})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("--python", default="/usr/bin/python3")
    args = parser.parse_args()
    require(sys.platform == "linux" and socket.gethostname().split(".")[0] == "cgra",
            "restore must run on VM cgra")
    version = subprocess.check_output([args.python, "-I", "-S", "-c",
                                       "import platform; print(platform.python_version())"]).decode().strip()
    require(version == PINS["python"], f"incorrect bootstrap Python: {version}")
    compiler = check_compiler()
    root = args.workspace.expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)
    with exclusive_workspace_lease():
        for fixture in json.loads((BUNDLE / "environment/fixtures.json").read_text()).values():
            check_hashes(BUNDLE, fixture["fixture_sha256"])
        for name in PINS["repositories"]:
            install_repo(root, name)
        for name in PINS["venvs"]:
            install_venv(root, name, args.python)
        for name in PINS["ramp"]:
            install_ramp(root, name, compiler)
        for tool in TOOLS:
            verify(root, tool)
    print(f"Verified pinned workspace: {root}")


if __name__ == "__main__":
    main()

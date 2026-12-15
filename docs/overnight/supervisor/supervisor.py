#!/usr/bin/env python3
"""Run a separately approved, checksum-pinned queue on VM cgra."""

import argparse
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import select
import signal
import socket
import subprocess
import sys
import tempfile
import time


GATES = ("G0", "G1", "G2", "G3", "G4", "G5")
STAGE6_SCOPE = "STAGE6_PRODUCTION"
STAGE6_RESERVE = 30 * 60
APPROVABLE_COHORTS = {
    "AUTHOR_COMMON_VM", "RESEARCH_COMMON_VM", "INDEPENDENT_EVALUATION",
    "DATE_INPUT_AUTHOR_VM", "DATE_INPUT_RESEARCH_VM",
}
MEMORY_MAX = 8 * 1024**3
FLUSH_SECONDS = 20 * 60
MAX_WINDOW_SECONDS = 270 * 60
DISPATCH_SECONDS = 2
ADAPTER_STATUSES = {"MAPPED", "FEASIBLE_UNPROVEN", "PROVEN_OPTIMAL", "PROVEN_INFEASIBLE",
                    "II_LIMIT", "UNSUPPORTED", "INVALID_WITNESS", "UNKNOWN"}
MAPPING_CLAIMS = {"MAPPED", "FEASIBLE_UNPROVEN", "PROVEN_OPTIMAL"}
CONTINUABLE = {"NOT_RUN", "INTERRUPTED", "TIMEOUT", "MAPPED", "FEASIBLE_UNPROVEN", "PROVEN_OPTIMAL",
              "PROVEN_INFEASIBLE", "II_LIMIT", "UNKNOWN", "MAPPING_CLAIM_UNVERIFIED"}
TRIAL_ID = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,63}\Z")
SHA256 = re.compile(r"[a-f0-9]{64}\Z")
GIT_SHA = re.compile(r"[a-f0-9]{40}\Z")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024**2), b""):
            digest.update(chunk)
    return digest.hexdigest()


def checked_file(path, expected):
    require(bool(SHA256.fullmatch(expected)), f"invalid expected SHA-256 for {path}")
    require(not path.is_symlink() and path.resolve(strict=True) == path,
            f"pinned artifact path is symlinked or non-canonical: {path}")
    require(path.is_file() and sha256(path) == expected, f"SHA-256 mismatch: {path}")
    return path


def tree_sha256(root):
    require(root.is_dir() and not root.is_symlink() and root.resolve(strict=True) == root,
            f"pinned tree is symlinked or non-canonical: {root}")
    records = []
    for path in sorted(root.rglob("*")):
        require(not path.is_symlink(), f"symlink inside pinned tree: {path}")
        if path.is_file():
            rel = path.relative_to(root).as_posix()
            mode = "x" if path.stat().st_mode & 0o111 else "-"
            records.append(f"{rel}\0{mode}\0{sha256(path)}\n")
    return hashlib.sha256("".join(records).encode()).hexdigest()


def checked_tree(path, expected):
    require(bool(SHA256.fullmatch(expected)), f"invalid expected tree SHA-256 for {path}")
    require(tree_sha256(path) == expected, f"tree SHA-256 mismatch: {path}")
    return path


def validate_invocation(trial, files, trees):
    spec = trial["adapter_invocation"]
    kind = spec["kind"]
    common = {"kind", "entrypoint", "entrypoint_sha256", "mapper_binary", "mapper_sha256",
              "adapter_revision", "mapper_revision"}
    allowed = common | ({"interpreter", "interpreter_sha256", "python_roots", "python_extra_roots"}
                        if kind == "python_script" else set())
    require(set(spec) == allowed, "adapter invocation has unknown or missing fields")
    require(bool(GIT_SHA.fullmatch(spec["adapter_revision"])) and
            bool(GIT_SHA.fullmatch(spec["mapper_revision"])),
            "adapter and mapper source revisions must be pinned Git SHAs")
    entrypoint = spec["entrypoint"]
    mapper = spec["mapper_binary"]
    require(entrypoint in files and files[entrypoint] == spec["entrypoint_sha256"],
            "adapter entrypoint must be byte-pinned")
    require(mapper in files and files[mapper] == spec["mapper_sha256"],
            "mapper executable must be byte-pinned")
    require(any(Path(entrypoint).is_relative_to(Path(root)) for root in trees),
            "adapter entrypoint must be covered by a pinned tree")
    if kind == "native":
        require(Path(mapper).read_bytes()[:4] == b"\x7fELF", "mapper executable must be a pinned ELF binary")
        expected_argv_prefix = [entrypoint]
        expected_chain = [entrypoint]
        require(Path(entrypoint).read_bytes()[:4] == b"\x7fELF",
                "native adapter entrypoint must be an ELF executable")
    elif kind == "python_script":
        require(Path(mapper).read_bytes()[:4] == b"\x7fELF" or
                any(Path(mapper).is_relative_to(root) for root in trees),
                "Python mapper must be a pinned ELF binary or covered by a pinned tree")
        interpreter = spec["interpreter"]
        require(interpreter in files and files[interpreter] == spec["interpreter_sha256"],
                "Python interpreter must be byte-pinned")
        require(Path(interpreter).read_bytes()[:4] == b"\x7fELF",
                "Python interpreter must be a pinned native executable")
        require(Path(entrypoint).read_bytes()[:2] != b"#!", "Python adapter scripts may not select a shebang interpreter")
        require(any(Path(entrypoint).is_relative_to(Path(root)) for root in trees),
                "Python adapter script is outside the pinned adapter tree")
        expected_argv_prefix = [interpreter, "-I", "-S", "-B", entrypoint]
        expected_chain = [interpreter, entrypoint]
        require("-m" not in trial["argv"], "module-based Python invocation is not permitted")
        python_roots = spec["python_roots"]
        require(isinstance(python_roots, list) and python_roots,
                "Python adapter must pin all import roots")
        require(all(root in trees for root in python_roots),
                "Python import roots must be covered by verified tree digests")
        extra_roots = spec["python_extra_roots"]
        require(isinstance(extra_roots, list) and all(root in trees for root in extra_roots),
                "Python dependency roots must be explicitly tree-pinned")
        require(Path(entrypoint).parent.as_posix() in python_roots,
                "Python adapter directory must be in the reviewed import roots")
        require(all(Path(root).is_absolute() and Path(root).resolve() == Path(root)
                    for root in python_roots), "Python import roots must be canonical absolute paths")
        # Import roots are metadata here, never discovered by executing the interpreter during
        # CHECK_ONLY. Their content is checked from verified_trees immediately before dispatch.
    else:
        raise ValueError(f"unsupported adapter invocation kind: {kind}")
    require(trial["argv"][:len(expected_argv_prefix)] == expected_argv_prefix and
            trial["exec_chain"] == expected_chain,
            "argv does not match the closed, reviewed adapter invocation schema")


def argv_sha256(argv):
    return hashlib.sha256(json.dumps(argv, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def validate_argv_paths(argv, files, trees):
    for part in argv:
        path_part = part.split("=", 1)[-1] if part.startswith("-") else part
        if "/" in part:
            require(Path(path_part).is_absolute() and (path_part in files or path_part in trees),
                    f"command path must be absolute and pinned: {path_part}")


def validate_witness_spec(spec, files, trees, row_review):
    required = {
        "kind", "interpreter", "interpreter_sha256", "entrypoint", "entrypoint_sha256",
        "argv", "reviewed_argv_sha256", "exec_chain", "witness_option", "timeout_seconds",
    }
    require(isinstance(spec, dict) and set(spec) - {"validation_scope"} == required,
            "witness validator has unknown or missing fields")
    scope = spec.get("validation_scope")
    if scope is not None:
        require(scope in {"A0", "A1_M_abstract"} and row_review.get("validation_scope") == scope,
                "witness validator scope is unknown or differs from row review")
    require(spec["kind"] == "python_script", "witness validator must be a Python script")
    interpreter, entrypoint = spec["interpreter"], spec["entrypoint"]
    for key, path in (("interpreter", interpreter), ("entrypoint", entrypoint)):
        digest = spec[f"{key}_sha256"]
        require(isinstance(path, str) and Path(path).is_absolute() and path in files
                and files[path] == digest, f"witness validator {key} must be byte-pinned")
        checked_file(Path(path), digest)
    require(Path(interpreter).read_bytes()[:4] == b"\x7fELF",
            "witness validator interpreter must be a pinned ELF binary")
    require(Path(entrypoint).read_bytes()[:2] != b"#!" and
            any(Path(entrypoint).is_relative_to(root) for root in trees),
            "witness validator script must be shebang-free and covered by a pinned tree")
    argv = spec["argv"]
    require(isinstance(argv, list) and all(isinstance(part, str) and part and "\0" not in part for part in argv)
            and argv[:5] == [interpreter, "-I", "-S", "-B", entrypoint]
            and spec["exec_chain"] == [interpreter, entrypoint],
            "argv does not match the closed, reviewed witness validator invocation")
    require("-m" not in argv, "module-based Python invocation is not permitted")
    validate_argv_paths(argv, files, trees)
    digest = argv_sha256(argv)
    require(spec["reviewed_argv_sha256"] == digest and
            row_review.get("validator_argv_sha256") == digest and
            row_review.get("validator_sha256") == spec["entrypoint_sha256"],
            "row review is not bound to exact witness validator and argv")
    option = spec["witness_option"]
    require(isinstance(option, str) and option.startswith("-") and option not in {"-", "--"}
            and not any(c.isspace() or c in "=/\0" for c in option)
            and not any(part == option or part.startswith(option + "=") for part in argv),
            "invalid or duplicate witness validator option")
    require(type(spec["timeout_seconds"]) is int and 0 < spec["timeout_seconds"] <= 120,
            "invalid witness validator timeout")


def check_active_dispatch(workspace):
    marker = workspace / "results/overnight/.active_dispatch.json"
    if not marker.exists():
        return
    require(marker.is_file() and not marker.is_symlink(), "active dispatch marker is not a regular file")
    state = json.loads(marker.read_text())
    require(state.get("status") in {"ACTIVE", "IDLE", "ORPHAN_DRAINED"},
            "active dispatch marker has an unknown status")
    if state.get("status") != "ACTIVE":
        return
    group = Path(state["cgroup_path"])
    require(group.is_absolute() and group.is_relative_to("/sys/fs/cgroup"),
            "active dispatch record has an invalid cgroup path")
    require(group != Path("/sys/fs/cgroup") and group == group.resolve(),
            "active dispatch cgroup path is not canonical")
    try:
        populated = cgroup_populated(group) if group.exists() else False
    except (OSError, ValueError) as error:
        raise ValueError("active dispatch cgroup cannot be verified; refusing overlap") from error
    require(not populated, f"orphaned dispatch still has active processes: {group}")
    state.update(status="ORPHAN_DRAINED", recovered_at=utc().isoformat())
    atomic_json(marker, state)


def update_active_dispatch(workspace, trial_id, release_digest, group, status):
    marker = workspace / "results/overnight/.active_dispatch.json"
    atomic_json(marker, {
        "status": status, "trial_id": trial_id, "release_sha256": release_digest,
        "cgroup_path": str(group), "updated_at": utc().isoformat(),
    })


def atomic_json(path, value):
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent, prefix=f".{path.name}.",
            delete=False,
        ) as handle:
            tmp = Path(handle.name)
            json.dump(value, handle, sort_keys=True, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        tmp.replace(path)
        descriptor = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def raw_log_digest(path):
    if not path.is_file():
        return None
    require(not path.is_symlink(), f"raw log is a symlink: {path.name}")
    with path.open("rb") as handle:
        digest = hashlib.sha256()
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
        os.fsync(handle.fileno())
    return digest.hexdigest()


def utc():
    return datetime.now(timezone.utc)


def timestamp(value):
    stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    require(stamp.tzinfo is not None, "deadline timestamps must have a UTC offset")
    return stamp.astimezone(timezone.utc)


def latest_deadline(started):
    return started + timedelta(seconds=MAX_WINDOW_SECONDS)


def load_stage6_plan(release, root):
    require(release.get("approval_scope") == STAGE6_SCOPE, "unknown release approval scope")
    require(release["flush_reserve_seconds"] == STAGE6_RESERVE,
            "Stage 6 release changes the reviewed reserve")
    path = (root / release["reviewed_plan"]).resolve()
    require(path.is_relative_to(root), "reviewed Stage 6 plan path escapes release directory")
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == release["reviewed_plan_sha256"],
            "reviewed Stage 6 plan bytes changed")
    plan = json.loads(raw)
    keys = ("window_started_at", "hard_deadline", "cpu_id", "candidate_author",
            "runner_revision", "runner_sha256", "trials")
    require(set(plan) == set(keys) and all(plan[key] == release[key] for key in keys),
            "Stage 6 release differs from reviewed plan")
    require(bool(GIT_SHA.fullmatch(plan["runner_revision"])) and
            sha256(Path(__file__).resolve()) == plan["runner_sha256"],
            "running Stage 6 supervisor differs from reviewed runner")


def verify_stage6_certificate(gate, record, root, path, release):
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == record["evidence_sha256"],
            f"{gate} Stage 6 evidence changed")
    certificate = json.loads(raw)
    require(certificate.get("schema_version") == 1 and certificate.get("scope") == STAGE6_SCOPE and
            certificate.get("gate") == gate and certificate.get("plan_sha256") == release["reviewed_plan_sha256"],
            f"{gate} certificate is not bound to the reviewed Stage 6 plan")
    require(all(certificate[key] == record[key] for key in ("decision", "reviewer")),
            f"{gate} approval differs from the Stage 6 certificate")
    if gate in {"G2", "G4"}:
        require(record["reviewer"].strip().casefold() != release["candidate_author"].strip().casefold(),
                f"{gate} Stage 6 reviewer is not independent")
        require(all(type(certificate[key]) is int and certificate[key] == record[key]
                    for key in ("score", "high", "critical")),
                f"{gate} score differs from the Stage 6 certificate")
    artifacts = certificate["artifacts"]
    require(isinstance(artifacts, list) and artifacts == record["reviewed_artifacts"] and artifacts,
            f"{gate} reviewed Stage 6 artifacts missing or changed")
    for artifact in artifacts:
        referenced = (root / artifact["path"]).resolve()
        require(referenced.is_relative_to(root), f"{gate} Stage 6 review artifact escapes release directory")
        checked_file(referenced, artifact["sha256"])


def load_release(path, expected):
    """Read and verify the exact document nominated by the independent reviewer."""
    # One snapshot supplies both the approved bytes and the parsed queue.
    raw = path.read_bytes()
    require(bool(SHA256.fullmatch(expected)) and hashlib.sha256(raw).hexdigest() == expected,
            "release SHA-256 mismatch")
    release = json.loads(raw)
    require(release["schema_version"] == 1, "unsupported queue schema")
    require(release["status"] == "APPROVED_FOR_PRODUCTION", "production release required")
    require(release["vm_hostname"] == "cgra", "incorrect release VM")
    started = timestamp(release["window_started_at"])
    deadline = timestamp(release["hard_deadline"])
    require(started < deadline <= latest_deadline(started), "deadline outside owner window")
    reserve = release.get("flush_reserve_seconds", FLUSH_SECONDS)
    require(type(reserve) is int and FLUSH_SECONDS <= reserve < (deadline - started).total_seconds(),
            "invalid release flush reserve")
    evidence_root = path.parent.resolve()
    stage6 = "approval_scope" in release
    if stage6:
        load_stage6_plan(release, evidence_root)
    for name in GATES:
        gate = release["gates"][name]
        require(gate["decision"] == "APPROVED" and bool(gate["reviewer"].strip()),
                f"{name} lacks independent approval")
        if name in {"G2", "G4"}:
            require(90 <= gate["score"] <= 100 and gate["high"] == gate["critical"] == 0,
                    f"{name} failed the review threshold")
        reviewed_evidence = (evidence_root / gate["evidence"]).resolve()
        require(reviewed_evidence.is_relative_to(evidence_root), "review evidence escapes release directory")
        if stage6:
            verify_stage6_certificate(name, gate, evidence_root, reviewed_evidence, release)
        else:
            checked_file(reviewed_evidence, gate["evidence_sha256"])

    require(type(release["cpu_id"]) is int and release["cpu_id"] >= 0, "invalid CPU id")
    require(isinstance(release["trials"], list) and release["trials"], "approved queue is empty")
    seen = set()
    for trial in release["trials"]:
        trial_id = trial["trial_id"]
        require(bool(TRIAL_ID.fullmatch(trial_id)) and trial_id not in seen, "invalid or duplicate trial id")
        seen.add(trial_id)
        require(trial["cohort"] in APPROVABLE_COHORTS, f"ineligible cohort for {trial_id}")
        require(trial["mapper"] in {"original", "original-legacy", "lite", "ramp", "ramp-v1", "research", "pathseeker"},
                f"unknown mapper identity for {trial_id}")
        require(trial["mapper"] != "pathseeker" or trial.get("official_implementation_verified") is True,
                "PathSeeker publication identity is unverified")
        eligibility = trial["eligibility"]
        predicates = ("author_revision_verified", "same_graph_verified", "same_arch_verified",
                      "same_output_contract_verified")
        require(all(eligibility.get(key) is True for key in predicates), f"contract incomplete for {trial_id}")
        require(eligibility.get("ii_comparable") is True or eligibility.get("runtime_comparable") is True,
                f"no comparable metric for {trial_id}")
        if trial["cohort"].startswith("DATE_INPUT_"):
            require(eligibility.get("paper_input_verified") is True, f"DATE identity missing for {trial_id}")
        require(bool(eligibility["review_id"].strip()) and bool(trial["candidate_id"].strip())
                and bool(trial["contract_id"].strip()), f"missing review or trial metadata for {trial_id}")
        require(type(trial["timeout_seconds"]) is int and 0 < trial["timeout_seconds"] <= 4000,
                f"invalid timeout for {trial_id}")
        require(isinstance(trial["argv"], list) and trial["argv"] and
                all(isinstance(part, str) and bool(part) and "\0" not in part for part in trial["argv"]),
                f"invalid argv for {trial_id}")
        files = trial["verified_files"]
        require(isinstance(files, dict) and Path(trial["argv"][0]).is_absolute()
                and trial["argv"][0] in files, f"unpinned executable for {trial_id}")
        require(all(Path(p).is_absolute() and SHA256.fullmatch(d) for p, d in files.items()),
                f"invalid pinned artifact path/hash for {trial_id}")
        trees = trial["verified_trees"]
        require(isinstance(trees, dict) and trees and
                all(Path(p).is_absolute() and SHA256.fullmatch(d) for p, d in trees.items()),
                f"invalid pinned code/dependency trees for {trial_id}")
        validate_invocation(trial, files, trees)
        chain = trial["exec_chain"]
        require(isinstance(chain, list) and chain,
                f"execution chain must be explicitly pinned for {trial_id}")
        require(all(Path(p).is_absolute() and p in files for p in chain),
                f"unpinned interpreter or adapter in execution chain for {trial_id}")
        argv_digest = argv_sha256(trial["argv"])
        require(trial.get("reviewed_argv_sha256") == argv_digest,
                f"command differs from reviewed argv for {trial_id}")
        row_review = trial["row_review"]
        require(bool(row_review["reviewer"].strip()) and
                row_review["review_id"] == eligibility["review_id"] and
                row_review["argv_sha256"] == argv_digest,
                f"row review evidence is not bound to this trial for {trial_id}")
        row_review_path = (evidence_root / row_review["evidence"]).resolve()
        require(row_review_path.is_relative_to(evidence_root),
                f"row review evidence escapes release directory for {trial_id}")
        checked_file(row_review_path, row_review["evidence_sha256"])
        graph = trial["input_graph"]
        architecture = trial["architecture_config"]
        for label, record in (("graph", graph), ("architecture", architecture)):
            file_path = record["path"]
            file_digest = record["sha256"]
            require(Path(file_path).is_absolute() and files.get(file_path) == file_digest and
                    record.get("reviewed_sha256") == file_digest,
                    f"{label} bytes are not bound to row review for {trial_id}")
            option = record.get("argv_option")
            require(isinstance(option, str) and option.startswith("-") and len(option) > 1
                    and "/" not in option and "=" not in option and not any(c.isspace() for c in option),
                    f"{label} argv option must be explicitly reviewed for {trial_id}")
            exact_forms = (f"{option}={file_path}",)
            separated_forms = sum(part == option and index + 1 < len(trial["argv"])
                                  and trial["argv"][index + 1] == file_path
                                  for index, part in enumerate(trial["argv"]))
            exact_matches = sum(part in exact_forms for part in trial["argv"])
            option_count = sum(part == option or part.startswith(option + "=") for part in trial["argv"])
            require(option_count == 1 and exact_matches + separated_forms == 1,
                    f"{label} path is not part of reviewed argv for {trial_id}")
        require(eligibility.get("reviewed_graph_sha256") == graph["sha256"] and
                eligibility.get("reviewed_architecture_sha256") == architecture["sha256"] and
                eligibility.get("reviewed_argv_sha256") == argv_digest and
                row_review["graph_sha256"] == graph["sha256"] and
                row_review["architecture_sha256"] == architecture["sha256"] and
                eligibility.get("reviewed_graph_argv_option") == graph["argv_option"] and
                eligibility.get("reviewed_architecture_argv_option") == architecture["argv_option"] and
                row_review["graph_argv_option"] == graph["argv_option"] and
                row_review["architecture_argv_option"] == architecture["argv_option"],
                f"row review is not bound to exact graph, architecture and argv for {trial_id}")
        adapter = trial["adapter_invocation"]
        require(eligibility.get("reviewed_adapter_revision") == adapter["adapter_revision"] and
                eligibility.get("reviewed_mapper_revision") == adapter["mapper_revision"] and
                eligibility.get("reviewed_adapter_sha256") == adapter["entrypoint_sha256"] and
                eligibility.get("reviewed_mapper_sha256") == adapter["mapper_sha256"] and
                row_review["adapter_revision"] == adapter["adapter_revision"] and
                row_review["mapper_revision"] == adapter["mapper_revision"] and
                row_review["adapter_sha256"] == adapter["entrypoint_sha256"] and
                row_review["mapper_sha256"] == adapter["mapper_sha256"] and
                row_review["interpreter_sha256"] == adapter.get("interpreter_sha256"),
                f"row review is not bound to exact adapter and mapper for {trial_id}")
        validate_argv_paths(trial["argv"], files, trees)
        if "witness_validator" in trial:
            validate_witness_spec(trial["witness_validator"], files, trees, row_review)
        if stage6:
            required_scope = {"STAGE6_A0": "A0", "STAGE6_A1_M_ABSTRACT": "A1_M_abstract"}.get(
                trial["contract_id"])
            require(required_scope and trial.get("witness_validator", {}).get("validation_scope") == required_scope,
                    "Stage 6 trial requires the independently reviewed validator for its contract")
        require(bool(trial["seed_policy"].strip()) and
                (trial["seed"] is None or type(trial["seed"]) is int), f"missing seed metadata for {trial_id}")
    return release, started, deadline


@contextmanager
def lease(path):
    with path.open("a+b") as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise ValueError(f"VM execution lease is held: {path}") from error
        yield handle


def verified_cgroup_root(path):
    root = path.resolve(strict=True)
    require(root.is_relative_to("/sys/fs/cgroup") and root != Path("/sys/fs/cgroup"),
            "require an existing delegated cgroup v2 subtree")
    for name in ("cgroup.controllers", "cgroup.subtree_control"):
        require((root / name).is_file(), f"missing cgroup v2 control: {name}")
    require({"memory", "pids"} <= set((root / "cgroup.subtree_control").read_text().split()),
            "delegated memory and pids controllers required")
    require(os.access(root, os.W_OK), "cgroup delegation is not writable")
    return root


def cgroup_values(path):
    result = {}
    for name in ("memory.peak", "memory.events", "cpu.stat", "cgroup.events"):
        fields = (path / name).read_text().splitlines()
        result[name] = int(fields[0]) if name == "memory.peak" else dict(
            (key, int(val)) for key, val in (line.split() for line in fields))
    return result


def write_control(path, value):
    path.write_text(str(value))


def cgroup_populated(path):
    events = dict(line.split() for line in (path / "cgroup.events").read_text().splitlines())
    require(events.get("populated") in {"0", "1"}, "cgroup.events has no valid populated field")
    return events["populated"] == "1"


def create_cgroup(path):
    path.mkdir(mode=0o700)
    try:
        for name in ("cgroup.kill", "cgroup.procs", "memory.peak", "cpu.stat"):
            require((path / name).is_file(), f"cgroup missing {name}")
        limits = {"memory.max": MEMORY_MAX, "memory.swap.max": 0, "pids.max": 64}
        for name, value in limits.items():
            write_control(path / name, value)
            require((path / name).read_text().strip() == str(value), f"unable to enforce {name}")
        return limits
    except (ValueError, OSError):
        path.rmdir()  # The new cgroup has never held a process.
        raise


def kill_cgroup(path):
    if path.exists():
        write_control(path / "cgroup.kill", 1)


def retire_cgroup(path):
    kill_cgroup(path)
    for _ in range(100):
        if not path.exists():
            return
        if not cgroup_populated(path):
            try:
                path.rmdir()
                return
            except OSError:
                pass
        time.sleep(0.05)
    raise ValueError(f"cgroup still populated after kill: {path}")


def initial_state(path, release, digest, cgroup_root, deadline):
    scope = release.get("approval_scope")
    if path.exists():
        state = json.loads(path.read_text())
        if scope == STAGE6_SCOPE:
            require(state.get("checkpoint_version") == 2 and state.get("approval_scope") == scope,
                    "Stage 6 checkpoint schema or approval scope is missing or changed")
        require(state["release_sha256"] == digest and state["cgroup_root"] == str(cgroup_root)
                and state["hard_deadline"] == deadline.isoformat(), "checkpoint disagrees with immutable release")
        require(set(state["trials"]) == {trial["trial_id"] for trial in release["trials"]},
                "checkpoint trial ids disagree with release")
        return state
    return {
        "release_sha256": digest,
        "cgroup_root": str(cgroup_root),
        "hard_deadline": deadline.isoformat(),
        "checkpoint_version": 2,
        "approval_scope": scope,
        "trials": {trial["trial_id"]: {"status": "NOT_RUN"} for trial in release["trials"]},
    }


DURABLE_ARTIFACTS = {
    "stdout_sha256": "stdout.log",
    "stderr_sha256": "stderr.log",
    "manifest_sha256": "run-manifest.json",
    "adapter_result_sha256": "adapter-result.json",
    "witness_sha256": "placement-witness.json",
    "validator_stdout_sha256": "validator-stdout.log",
    "validator_stderr_sha256": "validator-stderr.log",
}


def verified_durable_result(path, trial_id, release_digest, *, modern):
    require(path.is_file() and not path.is_symlink() and not path.parent.is_symlink(),
            f"durable result is missing or not regular for {trial_id}")
    raw = path.read_bytes()
    finished = json.loads(raw)
    require(finished["trial_id"] == trial_id and finished["release_sha256"] == release_digest and
            finished["status"] not in {"RUNNING", "NOT_RUN"}, "inconsistent durable result")
    requires_evidence = modern and (finished["status"] in MAPPING_CLAIMS or
                                    finished.get("comparison_eligible") is True)
    for key, name in DURABLE_ARTIFACTS.items():
        artifact = path.parent / name
        digest = finished.get(key)
        if digest is None:
            require(not modern or not (artifact.exists() or artifact.is_symlink()),
                    f"durable result artifact is unsigned for {trial_id}: {name}")
            require(not requires_evidence, f"comparable result is missing required evidence for {trial_id}: {name}")
        else:
            require(not artifact.is_symlink() and artifact.is_file() and sha256(artifact) == digest,
                    f"durable result artifact SHA-256 mismatch for {trial_id}: {name}")
    return finished, hashlib.sha256(raw).hexdigest()


def persist_terminal(path, checkpoint, state, item, result):
    for key, name in DURABLE_ARTIFACTS.items():
        artifact = path.parent / name
        if result.get(key) is None and artifact.is_file() and not artifact.is_symlink():
            result[key] = raw_log_digest(artifact)
    atomic_json(path, result)
    item.update(result)
    item["result_sha256"] = sha256(path)
    atomic_json(checkpoint, state)


def recover(state, checkpoint, state_dir, cgroup_root):
    modern = state.get("approval_scope") == STAGE6_SCOPE or state.get("checkpoint_version", 1) >= 2
    for trial_id, item in state["trials"].items():
        group = cgroup_root / f"{state_dir.name}-{trial_id}"
        status = item["status"]
        attempt = state_dir / trial_id
        if status == "NOT_RUN":
            require(not group.exists(), f"unexpected cgroup for queued trial {trial_id}")
            require(not attempt.exists() and not attempt.is_symlink(),
                    f"unexpected attempt directory for queued trial {trial_id}")
            continue
        if group.exists():
            retire_cgroup(group)
        raw = attempt / "result.json"
        if raw.exists() or raw.is_symlink():
            finished, digest = verified_durable_result(raw, trial_id, state["release_sha256"], modern=modern)
            if status == "RUNNING":
                item.update(finished, result_sha256=digest)
                atomic_json(checkpoint, state)
            else:
                prior_digest = item.get("result_sha256", None if modern else digest)
                require(all(item.get(key) == value for key, value in finished.items()) and
                        prior_digest == digest,
                        f"checkpoint disagrees with durable result for {trial_id}")
            continue
        if status == "RUNNING":
            raw.parent.mkdir(exist_ok=True)
            require(not raw.parent.is_symlink(), f"attempt directory is a symlink: {trial_id}")
            finished = {
                "status": "INTERRUPTED", "completed_at": utc().isoformat(),
                "reason": "Recovered unfinished attempt; no automatic retry",
                "trial_id": trial_id, "release_sha256": state["release_sha256"],
                "stdout_sha256": raw_log_digest(raw.parent / "stdout.log"),
                "stderr_sha256": raw_log_digest(raw.parent / "stderr.log"),
                "manifest_sha256": raw_log_digest(raw.parent / "run-manifest.json"),
                "comparison_eligible": False,
            }
            persist_terminal(raw, checkpoint, state, item, finished)
        else:
            require(not modern and status == "INTERRUPTED" and
                    "result_sha256" not in item,
                    f"durable result is missing for terminal trial {trial_id}")


def latest_launch(now, deadline, timeout, flush_reserve=FLUSH_SECONDS):
    return (now + timedelta(seconds=timeout + DISPATCH_SECONDS) <=
            deadline - timedelta(seconds=flush_reserve))


def queue_action(status, *, stage6=False):
    completed_failures = {"OOM", "PROCESS_ERROR", "UNSUPPORTED"} if stage6 else set()
    if status not in CONTINUABLE and status not in completed_failures:
        return "STOP"
    return "RUN" if status == "NOT_RUN" else "SKIP"


def adapter_outcome(claim):
    if claim in MAPPING_CLAIMS or claim == "PROVEN_INFEASIBLE":
        return "MAPPING_CLAIM_UNVERIFIED", "NOT_EVALUATED"
    return claim, "NOT_EVALUATED"


def validate_witness(spec, adapter, attempt, environment, evidence):
    try:
        witness_path = attempt / "placement-witness.json"
        require(not witness_path.is_symlink() and witness_path.is_file(),
                "placement-witness.json must be a regular non-symlink file")
        evidence["witness_sha256"] = raw_log_digest(witness_path)
        argv = spec["argv"] + [spec["witness_option"], str(witness_path.resolve())]
        with (attempt / "validator-stdout.log").open("x+b") as stdout, \
             (attempt / "validator-stderr.log").open("xb") as stderr:
            started = time.monotonic()
            try:
                process = subprocess.run(argv, cwd=attempt, env=environment, stdin=subprocess.DEVNULL,
                                         stdout=stdout, stderr=stderr, timeout=spec["timeout_seconds"])
            finally:
                evidence["validator_wall_seconds"] = time.monotonic() - started
            evidence["validator_exit_code"] = process.returncode
            require(process.returncode == 0, f"witness validator exited with code {process.returncode}")
            stdout.seek(0)
            verdict = json.load(stdout)
        expected_status = ("VALID_M_ABSTRACT_RA_WITNESS" if spec.get("validation_scope") == "A1_M_abstract"
                           else "VALID_PRE_RA_WITNESS")
        require(isinstance(verdict, dict) and verdict.get("status") == expected_status
                and type(verdict.get("ii")) is int, "invalid witness validator verdict")
        ii = verdict["ii"]
        require(adapter.get("ii") is None or ii == adapter["ii"], "witness validator II mismatch")
        evidence.update(validated_ii=ii, comparison_eligible=True)
        return adapter["status"], expected_status, None
    except (ValueError, OSError, RecursionError, subprocess.SubprocessError) as error:
        return "INVALID_WITNESS", "INVALID_WITNESS", str(error)


def watchdog(group_path, cutoff, ready_fd, lease_fd, owner_pid):
    """This monitor runs outside the trial cgroup and survives loss of the dispatcher."""
    path = Path(group_path)
    # The inherited open-file description keeps the VM lease until this group drains.
    os.fstat(lease_fd)
    until = time.monotonic() + max(0, (cutoff - utc()).total_seconds())
    try:
        os.write(ready_fd, b"1")
    except BrokenPipeError:
        # A lost dispatcher does not disarm this monitor.
        pass
    finally:
        os.close(ready_fd)
    while path.exists():
        try:
            os.kill(owner_pid, 0)
            owner_alive = True
        except ProcessLookupError:
            owner_alive = False
        except PermissionError:
            owner_alive = True
        remaining = min(until - time.monotonic(), (cutoff - utc()).total_seconds())
        if remaining <= 0:
            try:
                kill_cgroup(path)
            except FileNotFoundError:
                if path.exists():
                    raise
            remaining = 0.2
        if not owner_alive and not cgroup_populated(path):
            try:
                path.rmdir()
            except FileNotFoundError:
                return
            except OSError:
                pass
            if not path.exists():
                return
        time.sleep(min(max(remaining, 0.05), 0.2))


def run_trial(trial, release, deadline, state, checkpoint, state_dir, cgroup_root, stopping, lease_fd):
    trial_id = trial["trial_id"]
    item = state["trials"][trial_id]
    require(item["status"] == "NOT_RUN", "attempt already dispatched")
    attempt = state_dir / trial_id
    group = cgroup_root / f"{state_dir.name}-{trial_id}"
    for artifact, digest in trial["verified_files"].items():
        checked_file(Path(artifact), digest)
    for tree, digest in trial["verified_trees"].items():
        checked_tree(Path(tree), digest)
    # Hashing can take time. Check again directly before reserving the attempt.
    validator = trial.get("witness_validator")
    validation_budget = validator["timeout_seconds"] if validator is not None else 0
    flush_reserve = release.get("flush_reserve_seconds", FLUSH_SECONDS)
    if (not latest_launch(utc(), deadline, trial["timeout_seconds"] + validation_budget, flush_reserve)
            or stopping()):
        return False
    item.update(status="RUNNING", dispatched_at=utc().isoformat(), evidence=f"{trial_id}/result.json")
    atomic_json(checkpoint, state)
    attempt.mkdir(exist_ok=False)
    cutoff = min(deadline, utc() + timedelta(seconds=trial["timeout_seconds"]))
    try:
        limits = create_cgroup(group)
    except (ValueError, OSError) as error:
        item.update(status="RESOURCE_SETUP_BLOCKED", completed_at=utc().isoformat(), reason=str(error),
                    release_sha256=state["release_sha256"], trial_id=trial_id)
        persist_terminal(attempt / "result.json", checkpoint, state, item, item.copy())
        return False
    workspace = state_dir.parents[2]
    update_active_dispatch(workspace, trial_id, state["release_sha256"], group, "ACTIVE")
    environment = {
        "PATH": "/usr/bin:/bin", "LC_ALL": "C.UTF-8", "HOME": str(attempt), "TMPDIR": str(attempt),
        "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1",
    }
    metadata = {
        "release_sha256": state["release_sha256"], "trial": trial, "argv": trial["argv"],
        "cwd": str(attempt), "environment": environment, "cpu_id": release["cpu_id"], "limits": limits,
        "hard_deadline": deadline.isoformat(), "trial_cutoff": cutoff.isoformat(),
        "flush_reserve_seconds": flush_reserve,
    }
    atomic_json(attempt / "run-manifest.json", metadata)
    monitor = None
    read_fd, ready_fd = os.pipe()
    try:
        with (attempt / "watchdog.log").open("xb") as watchdog_log:
            monitor = subprocess.Popen(
                [sys.executable, "-I", "-B", str(Path(__file__).resolve()), "_watchdog",
                 str(group), cutoff.isoformat(), str(ready_fd), str(lease_fd), str(os.getpid())],
                start_new_session=True, stdin=subprocess.DEVNULL, stdout=watchdog_log,
                stderr=subprocess.STDOUT, env=environment, pass_fds=(ready_fd, lease_fd),
            )
        # The monitor must acknowledge the delegated cgroup before any mapper spawns.
        ready = select.select([read_fd], [], [], DISPATCH_SECONDS)[0]
        require(ready and os.read(read_fd, 1) == b"1" and monitor.poll() is None,
                "deadline watchdog did not arm")
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        retire_cgroup(group)
        update_active_dispatch(workspace, trial_id, state["release_sha256"], group, "IDLE")
        if monitor is not None:
            monitor.wait(timeout=2)
        item.update(status="WATCHDOG_BLOCKED", completed_at=utc().isoformat(), reason=str(error),
                    release_sha256=state["release_sha256"], trial_id=trial_id)
        persist_terminal(attempt / "result.json", checkpoint, state, item, item.copy())
        return False
    finally:
        os.close(read_fd)
        os.close(ready_fd)

    process = None
    started_at = utc()
    started = time.monotonic()
    execution_finished = None
    outcome = "PROCESS_EXITED"
    failure = None
    usage = None

    def confine():
        # The child joins the cgroup before executing the reviewed adapter.
        write_control(group / "cgroup.procs", os.getpid())
        os.sched_setaffinity(0, {release["cpu_id"]})
        require(utc() < cutoff, "trial deadline elapsed before exec")

    try:
        with (attempt / "stdout.log").open("xb") as stdout, (attempt / "stderr.log").open("xb") as stderr:
            if utc() >= cutoff or stopping():
                outcome = "DEADLINE_ABORT" if utc() >= deadline else "INTERRUPTED"
            else:
                process = subprocess.Popen(
                    trial["argv"], cwd=attempt, env=environment, stdin=subprocess.DEVNULL,
                    stdout=stdout, stderr=stderr, start_new_session=True, preexec_fn=confine,
                )
            while process is not None and process.poll() is None:
                if monitor.poll() is not None:
                    outcome = "WATCHDOG_LOST"
                    break
                if stopping():
                    outcome = "INTERRUPTED"
                    break
                if utc() >= cutoff or time.monotonic() - started >= trial["timeout_seconds"]:
                    outcome = "DEADLINE_ABORT" if utc() >= deadline else "TIMEOUT"
                    break
                time.sleep(0.05)
            if process is not None and outcome == "PROCESS_EXITED":
                if stopping():
                    outcome = "INTERRUPTED"
                elif utc() >= cutoff or time.monotonic() - started >= trial["timeout_seconds"]:
                    outcome = "DEADLINE_ABORT" if utc() >= deadline else "TIMEOUT"
                elif process.returncode != 0:
                    outcome = "PROCESS_ERROR"
                elif cgroup_populated(group):
                    outcome = "ORPHANED_DESCENDANTS"
    except (OSError, subprocess.SubprocessError) as error:
        outcome = "DISPATCH_ERROR"
        failure = str(error)
    finally:
        execution_finished = time.monotonic()
        kill_cgroup(group)
        if process is not None:
            process.wait(timeout=5)
        usage = cgroup_values(group)
        retire_cgroup(group)
        update_active_dispatch(workspace, trial_id, state["release_sha256"], group, "IDLE")
        monitor.wait(timeout=2)
    if outcome in {"PROCESS_EXITED", "PROCESS_ERROR"} and usage["memory.events"].get("oom_kill", 0):
        outcome = "OOM"
    cleanup_seconds = max(0.0, time.monotonic() - execution_finished)
    validation = "NOT_EVALUATED"
    witness_evidence = dict(witness_sha256=None, validated_ii=None, validator_exit_code=None,
                            validator_wall_seconds=None, comparison_eligible=False)
    claim = None
    adapter_report = attempt / "adapter-result.json"
    if outcome == "PROCESS_EXITED":
        try:
            adapter = json.loads(adapter_report.read_text())
            require(adapter["trial_id"] == trial_id and adapter["status"] in ADAPTER_STATUSES,
                    "adapter result does not match the trial or status schema")
            claim = adapter["status"]
            outcome, validation = adapter_outcome(claim)
            if validator is not None:
                if claim in MAPPING_CLAIMS:
                    outcome, validation, failure = validate_witness(
                        validator, adapter, attempt, environment, witness_evidence)
                elif claim in {"II_LIMIT", "UNSUPPORTED", "UNKNOWN"}:
                    validation = "NOT_APPLICABLE"
                elif claim == "INVALID_WITNESS":
                    validation = "INVALID_WITNESS"
        except (ValueError, OSError, TypeError, KeyError) as error:
            outcome = "PENDING_VALIDATION"
            validation = "NOT_EVALUATED"
            failure = str(error)
    completed = {
        "status": outcome, "release_sha256": state["release_sha256"], "trial_id": trial_id,
        "started_at": started_at.isoformat(), "completed_at": utc().isoformat(),
        "execution_wall_seconds": execution_finished - started if process is not None else None,
        "cleanup_seconds": cleanup_seconds,
        "exit_code": process.returncode if process is not None else None,
        "usage": usage, "failure": failure, "validation": validation,
        "adapter_claim": claim, **witness_evidence,
        "adapter_result_sha256": raw_log_digest(adapter_report),
        "validator_stdout_sha256": raw_log_digest(attempt / "validator-stdout.log"),
        "validator_stderr_sha256": raw_log_digest(attempt / "validator-stderr.log"),
        "stdout_sha256": raw_log_digest(attempt / "stdout.log"),
        "stderr_sha256": raw_log_digest(attempt / "stderr.log"),
        "manifest_sha256": sha256(attempt / "run-manifest.json"),
    }
    persist_terminal(attempt / "result.json", checkpoint, state, item, completed)
    return True


def execute(args, release, started, deadline):
    require(sys.platform == "linux" and socket.gethostname().split(".")[0] == "cgra",
            "production execution is restricted to VM cgra")
    require(started <= utc(), "release window has not started")
    workspace = args.workspace.resolve(strict=True)
    canonical_workspace = (Path.home() / "CGRA-Research").resolve(strict=True)
    require(workspace == canonical_workspace,
            "supervisor and mapper tools must use the canonical CGRA-Research workspace")
    require(args.cgroup_root is not None, "explicit existing cgroup delegation required")
    cgroup_root = verified_cgroup_root(args.cgroup_root)
    require(release["cpu_id"] in os.sched_getaffinity(0), "reviewed CPU is unavailable")
    logs = workspace / "logs"
    require(logs.is_dir(), "workspace logs directory is missing")
    stop = False
    stage6 = release.get("approval_scope") == STAGE6_SCOPE

    def on_signal(signum, _frame):
        nonlocal stop
        stop = True

    signal.signal(signal.SIGTERM, on_signal)
    signal.signal(signal.SIGINT, on_signal)
    with lease(canonical_workspace / "logs/.review-run.lock") as lease_handle:
        check_active_dispatch(canonical_workspace)
        state_dir = workspace / "results" / "overnight" / f"q-{args.release_sha256}"
        state_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
        checkpoint = state_dir / "checkpoint.json"
        state = initial_state(checkpoint, release, args.release_sha256, cgroup_root, deadline)
        atomic_json(checkpoint, state)
        recover(state, checkpoint, state_dir, cgroup_root)
        for trial in release["trials"]:
            if stop:
                break
            status = state["trials"][trial["trial_id"]]["status"]
            action = queue_action(status, stage6=stage6)
            if action == "STOP":
                break
            if action == "SKIP":
                continue
            check_active_dispatch(canonical_workspace)
            if not run_trial(trial, release, deadline, state, checkpoint, state_dir, cgroup_root,
                             lambda: stop, lease_handle.fileno()):
                break
            if queue_action(state["trials"][trial["trial_id"]]["status"], stage6=stage6) == "STOP":
                break
    print(json.dumps({"checkpoint": str(checkpoint), "dispatch_stopped": stop}))


def main():
    if len(sys.argv) == 7 and sys.argv[1] == "_watchdog":
        require(sys.platform == "linux" and socket.gethostname().split(".")[0] == "cgra",
                "watchdog is restricted to VM cgra")
        path = Path(sys.argv[2]).resolve(strict=True)
        require(path.is_relative_to("/sys/fs/cgroup") and re.fullmatch(r"q-[a-f0-9]{64}-[a-zA-Z0-9_.-]{1,64}",
                                                                        path.name), "invalid watchdog group")
        watchdog(str(path), timestamp(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6]))
        return
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release", type=Path)
    parser.add_argument("--release-sha256", required=True)
    parser.add_argument("--workspace", type=Path, default=Path.home() / "CGRA-Research")
    parser.add_argument("--cgroup-root", type=Path)
    parser.add_argument("--execute", action="store_true", help="dispatch an independently approved release")
    args = parser.parse_args()
    try:
        release, started, deadline = load_release(args.release, args.release_sha256)
        if args.execute:
            execute(args, release, started, deadline)
        else:
            print(json.dumps({"status": "CHECK_ONLY", "trials": len(release["trials"]),
                              "hard_deadline": deadline.isoformat()}))
    except (KeyError, TypeError, ValueError, OSError, subprocess.SubprocessError) as error:
        parser.exit(2, f"BLOCKED: {error}\n")


if __name__ == "__main__":
    main()

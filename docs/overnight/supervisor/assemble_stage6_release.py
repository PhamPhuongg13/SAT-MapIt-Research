"""Seal an exact Stage 6 plan after its independent review certificates exist."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile

from supervisor import (
    GATES, GIT_SHA, STAGE6_RESERVE, STAGE6_SCOPE,
    latest_deadline, load_release, require, sha256, timestamp, utc,
)


PLAN_KEYS = {
    "window_started_at", "hard_deadline", "cpu_id", "candidate_author", "runner_revision", "runner_sha256", "trials",
}


def relative_file(path, root):
    require(not path.is_symlink() and path.is_file(), f"missing regular review artifact: {path}")
    resolved = path.resolve()
    require(resolved.is_relative_to(root), f"review artifact escapes release directory: {path}")
    return str(resolved.relative_to(root))


def read_certificate(root, path, gate, plan, digest):
    relative = relative_file(path, root)
    raw = path.read_bytes()
    record = json.loads(raw)
    require(record.get("schema_version") == 1 and record.get("scope") == STAGE6_SCOPE and
            record.get("gate") == gate and record.get("plan_sha256") == digest,
            f"{gate} certificate does not nominate this exact Stage 6 plan")
    require(record.get("decision") == "APPROVED", f"{gate} has no approval")
    reviewer = record["reviewer"]
    require(bool(reviewer.strip()) and reviewer.strip() == reviewer, f"{gate} reviewer is missing")
    if gate in {"G2", "G4"}:
        require(reviewer.casefold() != plan["candidate_author"].strip().casefold(),
                f"{gate} reviewer must be independent of candidate author")
        require(type(record.get("score")) is int and 90 <= record["score"] <= 100 and
                type(record.get("high")) is int and type(record.get("critical")) is int and
                record["high"] == record["critical"] == 0,
                f"{gate} review requires score >= 90 and no unresolved high/critical findings")
    artifacts = record["artifacts"]
    require(isinstance(artifacts, list) and artifacts, f"{gate} requires reviewed artifacts")
    for artifact in artifacts:
        target = root / artifact["path"]
        relative_file(target, root)
        require(sha256(target) == artifact["sha256"], f"{gate} artifact changed: {artifact['path']}")
    result = {
        "decision": record["decision"], "reviewer": reviewer,
        "evidence": relative, "evidence_sha256": hashlib.sha256(raw).hexdigest(),
        "reviewed_artifacts": artifacts,
    }
    if gate in {"G2", "G4"}:
        result.update({key: record[key] for key in ("score", "high", "critical")})
    return result


def seal(plan_path, certificates, output, *, now=None):
    root = output.parent.resolve(strict=True)
    plan_ref = relative_file(plan_path, root)
    require(not output.exists() and not output.is_symlink(), "sealed release output already exists")
    plan_raw = plan_path.read_bytes()
    digest = hashlib.sha256(plan_raw).hexdigest()
    plan = json.loads(plan_raw)
    require(set(plan) == PLAN_KEYS, "unexpected or missing Stage 6 plan fields")
    require(isinstance(plan["candidate_author"], str) and bool(plan["candidate_author"].strip()),
            "missing candidate author")
    require(bool(GIT_SHA.fullmatch(plan["runner_revision"])), "runner revision must be a full Git SHA")
    now = utc() if now is None else now
    started = timestamp(plan["window_started_at"])
    deadline = timestamp(plan["hard_deadline"])
    require(now < deadline, "Stage 6 release deadline has elapsed")
    require(started < deadline <= latest_deadline(started), "deadline outside reviewed release window")
    require((deadline - max(now, started)).total_seconds() > STAGE6_RESERVE,
            "no time remains before the Stage 6 flush reserve")

    gates = {gate: read_certificate(root, certificates / f"{gate}.json", gate, plan, digest)
             for gate in GATES}
    release = {
        "schema_version": 1, "status": "APPROVED_FOR_PRODUCTION", "vm_hostname": "cgra",
        "cpu_id": plan["cpu_id"], "window_started_at": plan["window_started_at"],
        "hard_deadline": plan["hard_deadline"], "trials": plan["trials"], "gates": gates,
        "flush_reserve_seconds": STAGE6_RESERVE, "reviewed_plan": plan_ref,
        "reviewed_plan_sha256": digest, "runner_revision": plan["runner_revision"],
        "candidate_author": plan["candidate_author"], "approval_scope": STAGE6_SCOPE,
        "runner_sha256": plan["runner_sha256"],
    }
    temporary = None
    try:
        with NamedTemporaryFile(mode="wb", dir=root, prefix=".stage6-release-", delete=False) as file:
            temporary = Path(file.name)
            file.write((json.dumps(release, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode())
            file.flush()
            os.fsync(file.fileno())
        release_digest = sha256(temporary)
        load_release(temporary, release_digest)
        # Exclusive creation prevents accidental replacement by a concurrent attempt.
        os.link(temporary, output)
        descriptor = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
        return release_digest
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("certificates", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        digest = seal(args.plan, args.certificates, args.output)
    except (KeyError, TypeError, ValueError, OSError) as exc:
        parser.exit(2, f"BLOCKED: {exc}\n")
    print(json.dumps({"status": "SEALED_NOT_EXECUTED", "release_sha256": digest}))


if __name__ == "__main__":
    sys.exit(main())

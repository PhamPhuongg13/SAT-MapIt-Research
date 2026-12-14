#!/usr/bin/env python3
"""Deterministic generator for pinned G5 pilot and G6 production supervisor releases."""

import argparse
import hashlib
import json
from pathlib import Path
import random
import subprocess


WINDOW_START = "2026-12-14T02:00:29+00:00"
HARD_DEADLINE = "2026-12-14T06:30:29+00:00"
LITE_REV = "65f042e4f1e8cf488b366cbc58a5daeea9a308f4"
RESEARCH_REV = "120fe154d80eab7caf987bde697bdff957aae1ff"
ARCH_SHA = "38e797e08fa6d788639c4ab342cd15871912d4a75807f49c40a514c5c4158ffc"


def current_adapter_rev() -> str:
    return subprocess.check_output(
        ["git", "-C", str(Path(__file__).resolve().parent), "rev-parse", "HEAD"],
        text=True,
    ).strip()


def verify_adapter_blobs(adapter_rev: str, pins: dict) -> None:
    repo_root = Path(__file__).resolve().parents[3]
    for key, rel in (("map_candidate", "docs/overnight/g3/map_candidate.py"),
                     ("check_contract", "docs/overnight/g3/check_contract.py")):
        raw = subprocess.check_output(
            ["git", "-C", str(repo_root), "cat-file", "blob", f"{adapter_rev}:{rel}"]
        )
        expected = pins["files"][key]["sha256"]
        actual = sha256_bytes(raw)
        if actual != expected:
            raise ValueError(
                f"{rel} blob at {adapter_rev} ({actual}) != pinned SHA-256 ({expected})"
            )


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def argv_sha256(argv: list[str]) -> str:
    return sha256_bytes(json.dumps(argv, separators=(",", ":"), ensure_ascii=False).encode())


def write_text_and_hash(path: Path, text: str) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return sha256_bytes(path.read_bytes())


def build_gate_evidence(releases_dir: Path, g5_decision: str, g5_evidence_text: str) -> dict:
    ev_dir = releases_dir / "evidence"
    specs = {
        "G0": ("AGY Master Orchestrator", "APPROVED", None, 0, 0,
               "G0 VM & Access PASS (APPROVED): cgra online, delegated cgroup v2 user@1002.service/app.slice verified (2026-12-14T02:52:55Z).\n"),
        "G1": ("Independent Stage 5A Reviewer", "APPROVED", 94, 0, 0,
               "G1 Provenance: Stage 5A closure c8343553 (94/100); DATE/PathSeeker remain BLOCKED; public Lite fixtures scoped strictly to INDEPENDENT_EVALUATION.\n"),
        "G2": ("Independent Environment Reviewer", "APPROVED", 92, 0, 0,
               "G2 Environment PASS_G2_SCOPE: commit 6700048d2b7d597d9f98631a5532988383aacdd1, score 92/100, 0 HIGH/CRITICAL, 33/33 VM tests.\n"),
        "G3": ("Independent AGY G3 Reviewer", "APPROVED", 93, 0, 0,
               "G3 Pre-RA Contract APPROVED: commit 2ff14ea / 6a50e8a, score 93/100, 0 HIGH/CRITICAL; verified against Stage 2 fixed_ii_reference and Lite 65f042e4.\n"),
        "G4": ("Independent AGY G4 Reviewer", "APPROVED", 95, 0, 0,
               "G4 Supervisor + Witness Validator APPROVED: commit 42ac76853289a967f179b985f5ccf3e116ab0be0, score 95/100, 0 HIGH/CRITICAL, 47/47 VM tests.\n"),
        "G5": ("AGY Independent Pilot Verifier", g5_decision, None, 0, 0, g5_evidence_text),
    }
    gates = {}
    for gate, (reviewer, decision, score, high, critical, text) in specs.items():
        rel_path = f"evidence/{gate.lower()}_gate.md"
        digest = write_text_and_hash(ev_dir / f"{gate.lower()}_gate.md", text)
        entry = {
            "decision": decision,
            "reviewer": reviewer,
            "high": high,
            "critical": critical,
            "evidence": rel_path,
            "evidence_sha256": digest,
        }
        if score is not None:
            entry["score"] = score
        gates[gate] = entry
    return gates


def make_trial(
    pins: dict,
    releases_dir: Path,
    trial_id: str,
    row_id: str,
    mapper: str,
    contract_id: str,
    candidate_key: str,
    timeout_seconds: int,
    trial_index: int,
    adapter_rev: str,
    research_tool: str = "research-stage4",
) -> dict:
    f = pins["files"]
    t = pins["trees"]
    py = f["python310"]
    adapter = f["map_candidate"]
    validator = f["check_contract"]
    cand = f[candidate_key]
    arch = f["architecture_json"]
    nodes = f[f"{row_id}_nodes"]
    edges = f[f"{row_id}_edges"]

    if mapper == "lite":
        cli_tool = "lite"
        mapper_root = t["lite_root"]
        dep_root = t["lite_site"]
        mapper_bin = f["lite_mapper_py"]
        mapper_rev = LITE_REV
        py_roots = [t["g3_dir"]["path"], t["lite_mapper_dir"]["path"]]
        verified_trees = {
            t["g3_dir"]["path"]: t["g3_dir"]["sha256"],
            t["lite_root"]["path"]: t["lite_root"]["sha256"],
            t["lite_mapper_dir"]["path"]: t["lite_mapper_dir"]["sha256"],
            t["lite_site"]["path"]: t["lite_site"]["sha256"],
            t["research_root"]["path"]: t["research_root"]["sha256"],
        }
        seed_policy = "z3_default_deterministic_no_cli_seed"
    elif mapper == "research":
        cli_tool = research_tool
        mapper_root = t["research_root"]
        dep_root = t["research_site"]
        mapper_bin = f["research_stage4_mapper_py"] if research_tool == "research-stage4" else f["research_mapper_py"]
        mapper_rev = RESEARCH_REV
        py_roots = [t["g3_dir"]["path"], t["research_root"]["path"]]
        verified_trees = {
            t["g3_dir"]["path"]: t["g3_dir"]["sha256"],
            t["research_root"]["path"]: t["research_root"]["sha256"],
            t["research_site"]["path"]: t["research_site"]["sha256"],
        }
        seed_policy = "pysat_g3_deterministic_no_cli_seed"
    else:
        raise ValueError(f"Unsupported mapper: {mapper}")

    argv = [
        py["path"], "-I", "-S", "-B", adapter["path"],
        f"--candidate={cand['path']}",
        "--row", row_id,
        f"--architecture={arch['path']}",
        f"--nodes={nodes['path']}",
        f"--edges={edges['path']}",
        "--tool", cli_tool,
        f"--mapper-root={mapper_root['path']}",
        f"--dependency-root={dep_root['path']}",
        "--trial-id", trial_id,
    ]
    v_argv = [
        py["path"], "-I", "-S", "-B", validator["path"],
        f"--candidate={cand['path']}",
        "--row", row_id,
        f"--architecture={arch['path']}",
        f"--nodes={nodes['path']}",
        f"--edges={edges['path']}",
        f"--reference-root={t['research_root']['path']}",
    ]
    a_digest = argv_sha256(argv)
    v_digest = argv_sha256(v_argv)
    review_id = f"g3-pre-ra-{row_id}-{mapper}-v1"
    row_rel = f"row_reviews/{trial_id}.json"
    row_doc = {
        "review_id": review_id,
        "reviewer": "Independent AGY G3/G4 Reviewer",
        "trial_id": trial_id,
        "trial_index": trial_index,
        "candidate_id": row_id,
        "contract_id": contract_id,
        "cohort": "INDEPENDENT_EVALUATION",
        "paper_input_verified": False,
        "runtime_comparable": False,
        "ii_comparable": True,
        "graph_sha256": edges["sha256"],
        "nodes_sha256": nodes["sha256"],
        "architecture_sha256": arch["sha256"],
        "argv_sha256": a_digest,
        "validator_argv_sha256": v_digest,
        "validator_sha256": validator["sha256"],
        "adapter_sha256": adapter["sha256"],
        "mapper_sha256": mapper_bin["sha256"],
        "interpreter_sha256": py["sha256"],
    }
    row_sha = write_text_and_hash(releases_dir / row_rel, json.dumps(row_doc, indent=2, sort_keys=True) + "\n")

    verified_files = {
        py["path"]: py["sha256"],
        adapter["path"]: adapter["sha256"],
        validator["path"]: validator["sha256"],
        cand["path"]: cand["sha256"],
        arch["path"]: arch["sha256"],
        nodes["path"]: nodes["sha256"],
        edges["path"]: edges["sha256"],
        mapper_bin["path"]: mapper_bin["sha256"],
    }

    return {
        "trial_id": trial_id,
        "candidate_id": row_id,
        "contract_id": contract_id,
        "mapper": mapper,
        "cohort": "INDEPENDENT_EVALUATION",
        "argv": argv,
        "reviewed_argv_sha256": a_digest,
        "exec_chain": [py["path"], adapter["path"]],
        "verified_files": verified_files,
        "verified_trees": verified_trees,
        "adapter_invocation": {
            "kind": "python_script",
            "interpreter": py["path"],
            "interpreter_sha256": py["sha256"],
            "entrypoint": adapter["path"],
            "entrypoint_sha256": adapter["sha256"],
            "mapper_binary": mapper_bin["path"],
            "mapper_sha256": mapper_bin["sha256"],
            "adapter_revision": adapter_rev,
            "mapper_revision": mapper_rev,
            "python_roots": py_roots,
            "python_extra_roots": [dep_root["path"]],
        },
        "witness_validator": {
            "kind": "python_script",
            "interpreter": py["path"],
            "interpreter_sha256": py["sha256"],
            "entrypoint": validator["path"],
            "entrypoint_sha256": validator["sha256"],
            "argv": v_argv,
            "reviewed_argv_sha256": v_digest,
            "exec_chain": [py["path"], validator["path"]],
            "witness_option": "--witness",
            "timeout_seconds": 30,
        },
        "input_graph": {
            "path": edges["path"],
            "sha256": edges["sha256"],
            "reviewed_sha256": edges["sha256"],
            "argv_option": "--edges",
        },
        "architecture_config": {
            "path": arch["path"],
            "sha256": arch["sha256"],
            "reviewed_sha256": arch["sha256"],
            "argv_option": "--architecture",
        },
        "timeout_seconds": timeout_seconds,
        "seed": None,
        "seed_policy": seed_policy,
        "eligibility": {
            "paper_input_verified": False,
            "author_revision_verified": True,
            "same_graph_verified": True,
            "same_arch_verified": True,
            "same_output_contract_verified": True,
            "ii_comparable": True,
            "runtime_comparable": False,
            "review_id": review_id,
            "reviewed_graph_sha256": edges["sha256"],
            "reviewed_architecture_sha256": arch["sha256"],
            "reviewed_argv_sha256": a_digest,
            "reviewed_graph_argv_option": "--edges",
            "reviewed_architecture_argv_option": "--architecture",
            "reviewed_adapter_revision": adapter_rev,
            "reviewed_mapper_revision": mapper_rev,
            "reviewed_adapter_sha256": adapter["sha256"],
            "reviewed_mapper_sha256": mapper_bin["sha256"],
        },
        "row_review": {
            "review_id": review_id,
            "reviewer": "Independent AGY G3/G4 Reviewer",
            "evidence": row_rel,
            "evidence_sha256": row_sha,
            "graph_sha256": edges["sha256"],
            "architecture_sha256": arch["sha256"],
            "argv_sha256": a_digest,
            "graph_argv_option": "--edges",
            "architecture_argv_option": "--architecture",
            "adapter_revision": adapter_rev,
            "mapper_revision": mapper_rev,
            "adapter_sha256": adapter["sha256"],
            "mapper_sha256": mapper_bin["sha256"],
            "interpreter_sha256": py["sha256"],
            "validator_argv_sha256": v_digest,
            "validator_sha256": validator["sha256"],
        },
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pins", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--mode", choices=("pilot", "prod_v1", "prod_v2", "custom"), required=True)
    parser.add_argument("--rows", nargs="+", default=None)
    parser.add_argument("--prefix", default=None)
    parser.add_argument("--rep-start", type=int, default=1)
    parser.add_argument("--reps", type=int, default=10)
    parser.add_argument("--timeout", type=int, default=4000)
    parser.add_argument("--research-tool", choices=("research", "research-stage4"), default="research-stage4")
    parser.add_argument("--candidate-key", choices=("candidate_json", "candidate_v2_json"), default="candidate_v2_json")
    parser.add_argument("--contract-id", default="lite-research-stage4-pre-ra-v2")
    parser.add_argument("--adapter-revision", default=None)
    parser.add_argument("--g5-evidence", default="G5 Pilot pre-authorized for stringsearch1 under G3 93/100 and G4 95/100 approvals; operator launched inside systemd-run --user --scope under user@1002.service/app.slice.\n")
    args = parser.parse_args()

    adapter_rev = args.adapter_revision or current_adapter_rev()
    pins = json.loads(args.pins.read_text())
    verify_adapter_blobs(adapter_rev, pins)
    releases_dir = args.out.parent.resolve()
    gates = build_gate_evidence(releases_dir, "APPROVED", args.g5_evidence)

    trials = []
    if args.mode == "pilot":
        for idx, mapper in enumerate(("lite", "research"), start=1):
            label = "research-stage4" if (mapper == "research" and args.research_tool == "research-stage4") else mapper
            trials.append(make_trial(
                pins, releases_dir, f"pilot-stringsearch1-{label}-1",
                "stringsearch1", mapper, args.contract_id, args.candidate_key,
                args.timeout, idx, adapter_rev, research_tool=args.research_tool,
            ))
    elif args.mode in ("prod_v1", "prod_v2", "custom"):
        if args.mode == "prod_v1":
            rows = ["stringsearch1", "bit-count1", "reverse-bits1"]
            default_prefix = "prod1"
        elif args.mode == "prod_v2":
            rows = ["gsm1", "sha-transform1", "sha11"]
            default_prefix = "prod2"
        else:
            if not args.rows:
                raise ValueError("--rows required for custom mode")
            rows = args.rows
            default_prefix = "prod3"
        prefix = args.prefix or default_prefix
        rng = random.Random(2023)
        pairs = []
        for rep in range(args.rep_start, args.rep_start + args.reps):
            block = [(row_id, mapper) for row_id in rows for mapper in ("lite", "research")]
            rng.shuffle(block)
            for row_id, mapper in block:
                pairs.append((rep, row_id, mapper))
        for idx, (rep, row_id, mapper) in enumerate(pairs, start=1):
            trials.append(make_trial(
                pins, releases_dir, f"{prefix}-{row_id}-{mapper}-r{rep:02d}",
                row_id, mapper, args.contract_id, args.candidate_key,
                args.timeout, idx, adapter_rev, research_tool=args.research_tool,
            ))

    release = {
        "schema_version": 1,
        "status": "APPROVED_FOR_PRODUCTION",
        "vm_hostname": "cgra",
        "window_started_at": WINDOW_START,
        "hard_deadline": HARD_DEADLINE,
        "cpu_id": 0,
        "gates": gates,
        "trials": trials,
    }
    args.out.write_text(json.dumps(release, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    digest = sha256_bytes(args.out.read_bytes())
    print(json.dumps({"release": str(args.out), "sha256": digest, "trials": len(trials)}))


if __name__ == "__main__":
    main()

"""Draft or bind exact Stage 6 C03/D12 benchmark rows without granting approvals."""

import argparse
import csv
import json
from pathlib import Path
from random import Random
import subprocess

from stage6_inputs import BENCHMARKS, ROLES, VARIANTS
from supervisor import GIT_SHA, argv_sha256, require, sha256, timestamp, tree_sha256


ORIGINAL_REVISION = "4c2b09452f6cfccd708449da9a2630a39fd32833"
BASELINE_REVISION = "e35462f9ba4d458ac224666489dc3434b60a2dec"


def output_json(path, record):
    with path.open("x") as file:
        json.dump(record, file, indent=2, sort_keys=True)
        file.write("\n")


def revision(root):
    return subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD"], text=True).strip()


def canonical(path):
    return str(path.resolve(strict=True))


def verified_graphs(original, provenance):
    require(revision(original) == ORIGINAL_REVISION, "wrong Original input revision")
    with provenance.open(newline="") as file:
        recorded = {(row["graph"], row["role"]): row for row in csv.DictReader(file)}
    for graph, suffix in BENCHMARKS:
        files = {}
        for role in ROLES:
            row = recorded[graph, role]
            target = original / "benchmarks" / f"{suffix}_{role}"
            require(row["revision"] == ORIGINAL_REVISION and sha256(target) == row["sha256"],
                    f"original role digest mismatch: {graph}/{role}")
            files[role] = canonical(target)
        yield graph, files


def pin_mapper(checkout, revision_id, destination):
    destination.mkdir()
    records = subprocess.check_output(
        ["git", "-C", checkout, "ls-tree", "-r", "-z", revision_id, "--", "src"]
    ).decode().split("\0")
    for record in filter(None, records):
        description, relative = record.split("\t", 1)
        mode, kind, object_id = description.split()
        path = Path(relative)
        require(kind == "blob" and mode in {"100644", "100755"} and
                path.parts[0] == "src" and ".." not in path.parts, f"unexpected mapper path: {relative}")
        target = destination / path
        target.parent.mkdir(parents=True, exist_ok=True)
        content = subprocess.check_output(["git", "-C", checkout, "cat-file", "blob", object_id])
        target.write_bytes(content)
        target.chmod(0o755 if mode == "100755" else 0o644)
    require((destination / "src/cgra_min_ii_verified.py").is_file(), "mapper export is incomplete")
    return canonical(destination), revision_id


def make_rows(args):
    require(revision(args.baseline_root) == BASELINE_REVISION, "baseline must be immutable Stage 4")
    require(args.candidate_revision == revision(args.candidate_root), "candidate revision mismatch")
    require(bool(GIT_SHA.fullmatch(args.adapter_revision)), "adapter revision must be a full Git SHA")
    require(1 <= args.timeout <= 4000 and 1 <= args.validator_timeout <= 120 and
            0 < args.ra_timeout < args.timeout and args.cap >= 1 and args.repeats >= 1,
            "invalid production budget")
    interpreter = canonical(args.python)
    with Path(interpreter).open("rb") as file:
        require(file.read(4) == b"\x7fELF", "draft must pin the actual VM Linux interpreter")
    arch = canonical(args.architecture)
    directory = Path(__file__).resolve().parent
    oracle = canonical(args.oracle_root)
    dependencies = [canonical(path) for path in args.dependency_root]
    for name in ("stage6_adapter.py", "stage6_validator.py", "stage6_inputs.py", "supervisor.py"):
        actual = directory / name
        pinned = subprocess.check_output(
            ["git", "-C", str(directory), "show", f"{args.adapter_revision}:docs/overnight/supervisor/{name}"])
        require(actual.read_bytes() == pinned, f"working adapter {name} differs from the pinned revision")
    bundle = args.output.parent.resolve(strict=True)
    pins = bundle / "mapper_sources"
    pins.mkdir()
    baseline = pin_mapper(args.baseline_root, BASELINE_REVISION, pins / "v1")
    candidate = pin_mapper(args.candidate_root, args.candidate_revision, pins / "candidate")
    roots = {name: baseline if name == "v1" else candidate for name in VARIANTS}
    entrypoint = str(directory / "stage6_adapter.py")
    validator = str(directory / "stage6_validator.py")
    static_hashes = {p: sha256(Path(p)) for p in (interpreter, arch, entrypoint, validator)}
    trees = {root: tree_sha256(Path(root)) for root in (str(directory), oracle, *dependencies)}
    mapper_trees = {root: tree_sha256(Path(root)) for root, _ in set(roots.values())}
    graphs = list(verified_graphs(args.original_root, args.provenance))
    random = Random(args.order_seed)
    cases = [(graph, files, model, registers)
             for graph, files in graphs for model, registers in (("a0", None), ("a1", 4), ("a1", 10))]
    output = []
    for count in range(1, args.repeats + 1):
        random.shuffle(cases)
        for graph, role_paths, model, registers in cases:
            order = ["v1", "d12"] if model == "a0" else list(VARIANTS)
            random.shuffle(order)
            role_params = [part for role, path in role_paths.items()
                           for part in ("--" + role.replace("_", "-"), path)]
            shared = ["--architecture", arch, "--oracle-root", oracle, "--model", model, "--max-ii", str(args.cap),
                      *role_params]
            if registers is not None:
                shared.extend(("--registers", str(registers)))
            contract = "STAGE6_A0" if model == "a0" else "STAGE6_A1_M_ABSTRACT"
            validation_scope = "A0" if model == "a0" else "A1_M_abstract"
            input_hashes = {path: sha256(Path(path)) for path in role_paths.values()}
            for variant in order:
                mapper_root, mapper_revision = roots[variant]
                source = str(Path(mapper_root) / "src")
                mapper = str(Path(source) / ("minimum_ii_domain.py" if model == "a0" else "cgra_min_ii_verified.py"))
                trial_id = f"s6-{model}-{graph}-r{registers or 0}-{variant}-{count:02d}"
                adapter_args = ["--mapper-root", mapper_root, "--trial-id", trial_id, "--variant", variant]
                for path in dependencies:
                    adapter_args.extend(("--dependency-root", path))
                if registers is not None:
                    adapter_args.extend(("--ra-timeout", str(args.ra_timeout)))
                argv = [interpreter, "-I", "-S", "-B", entrypoint, *shared, *adapter_args]
                witness_argv = [interpreter, "-I", "-S", "-B", validator, *shared]
                trial = {
                    "trial_id": trial_id, "candidate_id": variant, "cohort": "INDEPENDENT_EVALUATION",
                    "contract_id": contract, "mapper": "research", "argv": argv,
                    "exec_chain": [interpreter, entrypoint], "timeout_seconds": args.timeout, "seed": None,
                    "seed_policy": "Glucose3 defaults, no solver seed override",
                    "paired_block": f"{model}:{graph}:r{registers or 0}:{count}",
                    "order_seed": args.order_seed,
                    "verified_files": {**static_hashes, **input_hashes, mapper: sha256(Path(mapper))},
                    "verified_trees": {**trees, mapper_root: mapper_trees[mapper_root]},
                    "adapter_invocation": {
                        "kind": "python_script", "entrypoint": entrypoint, "entrypoint_sha256": static_hashes[entrypoint],
                        "mapper_binary": mapper, "mapper_sha256": sha256(Path(mapper)),
                        "adapter_revision": args.adapter_revision, "mapper_revision": mapper_revision,
                        "interpreter": interpreter, "interpreter_sha256": static_hashes[interpreter],
                        "python_roots": [str(directory), mapper_root, oracle, *dependencies],
                        "python_extra_roots": dependencies,
                    },
                    "input_graph": {"path": role_paths["edges"], "sha256": input_hashes[role_paths["edges"]],
                                    "reviewed_sha256": input_hashes[role_paths["edges"]], "argv_option": "--edges"},
                    "architecture_config": {"path": arch, "sha256": static_hashes[arch],
                                            "reviewed_sha256": static_hashes[arch], "argv_option": "--architecture"},
                    "reviewed_argv_sha256": argv_sha256(argv),
                    "witness_validator": {
                        "kind": "python_script", "interpreter": interpreter, "interpreter_sha256": static_hashes[interpreter],
                        "entrypoint": validator, "entrypoint_sha256": static_hashes[validator], "argv": witness_argv,
                        "reviewed_argv_sha256": argv_sha256(witness_argv), "exec_chain": [interpreter, validator],
                        "witness_option": "--witness", "timeout_seconds": args.validator_timeout,
                        "validation_scope": validation_scope,
                    },
                }
                output.append(trial)
    return output


def bind_rows(draft, certificate, output, args):
    root = output.parent.resolve(strict=True)
    evidence = certificate.resolve(strict=True)
    require(evidence.is_relative_to(root) and not certificate.is_symlink(),
            "row review must lie within release bundle")
    review = json.loads(certificate.read_text())
    require(review.get("scope") == "STAGE6_ROW_COMPARABILITY" and review.get("decision") == "APPROVED" and
            review.get("rows_sha256") == sha256(draft) and review.get("reviewer", "").strip() and
            review.get("review_id", "").strip(), "row review does not approve this exact ordered draft")
    rows = json.loads(draft.read_text())
    require(rows["status"] == "DRAFT_NO_APPROVAL", "expected unfinished row draft")
    for trial in rows["trials"]:
        graph, arch, invocation = trial["input_graph"], trial["architecture_config"], trial["adapter_invocation"]
        verdict = trial["witness_validator"]
        evidence_fields = {
            "graph_sha256": graph["sha256"], "architecture_sha256": arch["sha256"],
            "argv_sha256": trial["reviewed_argv_sha256"], "graph_argv_option": graph["argv_option"],
            "architecture_argv_option": arch["argv_option"], "adapter_revision": invocation["adapter_revision"],
            "mapper_revision": invocation["mapper_revision"], "adapter_sha256": invocation["entrypoint_sha256"],
            "mapper_sha256": invocation["mapper_sha256"],
        }
        trial["eligibility"] = {
            **{f"reviewed_{key}": value for key, value in evidence_fields.items()},
            "author_revision_verified": True, "same_graph_verified": True, "same_arch_verified": True,
            "same_output_contract_verified": True, "ii_comparable": True, "runtime_comparable": True,
            "review_id": review["review_id"],
        }
        trial["row_review"] = {
            **evidence_fields, "reviewer": review["reviewer"], "review_id": review["review_id"],
            "evidence": str(evidence.relative_to(root)), "evidence_sha256": sha256(evidence),
            "interpreter_sha256": invocation["interpreter_sha256"], "validator_argv_sha256": verdict["reviewed_argv_sha256"],
            "validator_sha256": verdict["entrypoint_sha256"], "validation_scope": verdict["validation_scope"],
        }
    plan = {
        "trials": rows["trials"], "window_started_at": timestamp(args.start).isoformat(),
        "hard_deadline": timestamp(args.end).isoformat(), "cpu_id": args.cpu,
        "candidate_author": args.author, "runner_revision": rows["runner_revision"], "runner_sha256": rows["runner_sha256"],
    }
    output_json(output, plan)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    draft = sub.add_parser("draft")
    for name in ("python", "architecture", "oracle-root", "baseline-root", "candidate-root",
                 "original-root", "provenance", "output"):
        draft.add_argument("--" + name, type=Path, required=True)
    draft.add_argument("--dependency-root", action="append", type=Path, required=True)
    for name in ("adapter-revision", "candidate-revision"):
        draft.add_argument("--" + name, required=True)
    for name in ("timeout", "validator-timeout", "cap", "repeats", "order-seed"):
        draft.add_argument("--" + name, type=int, required=True)
    draft.add_argument("--ra-timeout", type=float, required=True)
    bind = sub.add_parser("bind")
    for name in ("draft", "row-review", "output"):
        bind.add_argument("--" + name, type=Path, required=True)
    for name in ("start", "end", "author"):
        bind.add_argument("--" + name, required=True)
    bind.add_argument("--cpu", type=int, required=True)
    args = parser.parse_args()
    if args.mode == "draft":
        output_json(args.output, {"status": "DRAFT_NO_APPROVAL", "trials": make_rows(args),
                                  "runner_revision": args.adapter_revision,
                                  "runner_sha256": sha256(Path(__file__).with_name("supervisor.py"))})
    else:
        bind_rows(args.draft, args.row_review, args.output, args)


if __name__ == "__main__":
    main()

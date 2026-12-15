"""Draft or bind exact Stage 6 V2 benchmark rows without granting approvals."""

import argparse
from pathlib import Path
from random import Random
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from draft_stage6_rows import (
    BASELINE_REVISION, bind_rows, canonical, output_json, pin_mapper, revision, verified_graphs,
)
from stage6_inputs import ROLES
from supervisor import GIT_SHA, argv_sha256, require, sha256, tree_sha256


V2_CORE_VARIANTS = ("v1", "c03_d12", "s2_only", "v2_all")
V2_ABLATION_VARIANTS = ("s1_only", "v2_cegar", "v2_cd19")
V2_ALL_VARIANTS = V2_CORE_VARIANTS + V2_ABLATION_VARIANTS

MAPPER_BINARY_BY_VARIANT = {
    "s1_only": "cgra_domain_stage6.py",
    "s2_only": "cgra_encoding_stage6.py",
    "v2_all": "cgra_search_stage6.py",
    "v2_cegar": "cgra_search_stage6.py",
    "v2_cd19": "cgra_search_stage6.py",
}


def parse_variants(raw_variants):
    if raw_variants is None:
        return None
    selected = []
    seen = set()
    for token in raw_variants:
        for item in token.split(","):
            name = item.strip()
            if not name:
                continue
            require(name in V2_ALL_VARIANTS, f"unknown Stage 6 V2 variant: {name}")
            if name not in seen:
                seen.add(name)
                selected.append(name)
    require(bool(selected), "variants list cannot be empty")
    return tuple(selected)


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
    for name in ("stage6_v2_adapter.py", "stage6_validator.py", "stage6_inputs.py", "supervisor.py"):
        actual = directory / name
        pinned = subprocess.check_output(
            ["git", "-C", str(directory), "show", f"{args.adapter_revision}:docs/overnight/supervisor/{name}"])
        require(actual.read_bytes() == pinned, f"working adapter {name} differs from the pinned revision")
    bundle = args.output.parent.resolve(strict=True)
    pins = bundle / "mapper_sources"
    pins.mkdir()
    baseline = pin_mapper(args.baseline_root, BASELINE_REVISION, pins / "v1")
    candidate = pin_mapper(args.candidate_root, args.candidate_revision, pins / "candidate")
    roots = {name: baseline if name == "v1" else candidate for name in V2_ALL_VARIANTS}
    entrypoint = str(directory / "stage6_v2_adapter.py")
    validator = str(directory / "stage6_validator.py")
    static_hashes = {p: sha256(Path(p)) for p in (interpreter, arch, entrypoint, validator)}
    trees = {root: tree_sha256(Path(root)) for root in (str(directory), oracle, *dependencies)}
    mapper_trees = {root: tree_sha256(Path(root)) for root, _ in set(roots.values())}
    graphs = list(verified_graphs(args.original_root, args.provenance))
    selected_variants = parse_variants(getattr(args, "variants", None))
    random = Random(args.order_seed)
    cases = [(graph, files, model, registers)
             for graph, files in graphs for model, registers in (("a0", None), ("a1", 4), ("a1", 10))]
    output = []
    for count in range(1, args.repeats + 1):
        random.shuffle(cases)
        for graph, role_paths, model, registers in cases:
            if selected_variants is not None:
                order = list(selected_variants)
            elif count == 1:
                order = list(V2_CORE_VARIANTS + V2_ABLATION_VARIANTS)
            else:
                order = list(V2_CORE_VARIANTS)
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
                default_mapper = "minimum_ii_domain.py" if model == "a0" else "cgra_min_ii_verified.py"
                mapper = str(Path(source) / MAPPER_BINARY_BY_VARIANT.get(variant, default_mapper))
                trial_id = f"s6v2-{model}-{graph}-r{registers or 0}-{variant}-{count:02d}"
                adapter_args = ["--mapper-root", mapper_root, "--trial-id", trial_id, "--variant", variant]
                for path in dependencies:
                    adapter_args.extend(("--dependency-root", path))
                if registers is not None:
                    adapter_args.extend(("--ra-timeout", str(args.ra_timeout)))
                argv = [interpreter, "-I", "-S", "-B", entrypoint, *shared, *adapter_args]
                witness_argv = [interpreter, "-I", "-S", "-B", validator, *shared]
                seed_policy = ("CaDiCaL 1.9.5 defaults, no solver seed override" if variant == "v2_cd19"
                               else "Glucose3 defaults, no solver seed override")
                trial = {
                    "trial_id": trial_id, "candidate_id": variant, "cohort": "INDEPENDENT_EVALUATION",
                    "contract_id": contract, "mapper": "research", "argv": argv,
                    "exec_chain": [interpreter, entrypoint], "timeout_seconds": args.timeout, "seed": None,
                    "seed_policy": seed_policy,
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
    draft.add_argument("--variants", nargs="+", default=None,
                       help="Optional subset of V2 variants (space or comma separated)")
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

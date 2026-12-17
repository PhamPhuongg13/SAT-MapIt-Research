"""Reproducible independent replay of all 135 WP30 recovered Linux witnesses."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.cgra_a1_official_runner import ORACLE_ROOT, VALIDATOR, _validator_accepts


TRIALS_ROOT = ROOT / "docs/master_research/20261217t0736z/linux_vm_pilots/trials"
STRICT_VALIDATOR = ORACLE_ROOT / "strict_ra_validator.py"
OUT_MANIFEST = ROOT / "docs/wp26_remediation_campaign/20261217t0932z/WP30_LINUX_WITNESS_RECOVERY_MANIFEST.json"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _parse_trial_name(name: str):
    parts = name.split("__")
    if len(parts) >= 3:
        return "__".join(parts[:-2]), parts[-2], parts[-1]
    return name, None, None


def main() -> int:
    trial_dirs = sorted(p for p in TRIALS_ROOT.iterdir() if p.is_dir())
    git_head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()

    trials_out = []
    recovered_count = 0
    passed_count = 0
    failed_count = 0
    missing_count = 0

    for tdir in trial_dirs:
        case_name, dir_variant, rep = _parse_trial_name(tdir.name)
        tr_path = tdir / "trial_record.json"
        wr_path = tdir / "_worker_result.json"
        tr = json.loads(tr_path.read_text()) if tr_path.exists() else {}
        wr = json.loads(wr_path.read_text()) if wr_path.exists() else {}

        raw_cfg = tr.get("raw_config") or {}
        solver_cfg = tr.get("solver_config") or wr.get("solver_config") or {}
        variant = raw_cfg.get("variant") or solver_cfg.get("variant") or dir_variant
        model = raw_cfg.get("model") or solver_cfg.get("model") or "A1"
        max_ii = raw_cfg.get("max_ii") or solver_cfg.get("max_ii") or 12
        reg_count = raw_cfg.get("register_count")
        if reg_count is None:
            reg_count = solver_cfg.get("register_count")
        if reg_count is None:
            reg_count = 4
        min_ii = tr.get("minimum_ii") if tr.get("minimum_ii") is not None else wr.get("minimum_ii")

        witness_path = tdir / "witness.json"
        stage6_input_dir = tdir / "stage6_input"
        stage6_problem_path = tdir / "stage6_problem.json"

        entry = {
            "trial": tdir.name,
            "case": case_name,
            "variant": variant,
            "rep": rep,
            "model": model,
            "register_count": reg_count if model == "A1" else None,
            "search_status": tr.get("search_status") or wr.get("search_status"),
            "minimum_ii": min_ii,
            "execution_sha": tr.get("execution_sha"),
            "input_sha256": tr.get("input_sha256"),
            "canonical_topology_hash": tr.get("canonical_topology_hash") or wr.get("canonical_topology_hash"),
            "witness_path": str(witness_path.relative_to(ROOT)) if witness_path.exists() else None,
            "witness_sha256": _sha256(witness_path) if witness_path.exists() else None,
            "problem_or_input_path": None,
            "validator_command": None,
            "replayed_validator_ok": None,
            "validator_returncode": None,
            "validator_stdout": None,
            "validator_stderr": None,
        }

        if not witness_path.exists():
            missing_count += 1
            trials_out.append(entry)
            continue

        recovered_count += 1
        if stage6_problem_path.exists():
            entry["problem_or_input_path"] = str(stage6_problem_path.relative_to(ROOT))
            val_script = (
                "import json, sys; from pathlib import Path\n"
                "sys.path.insert(0, str(Path(sys.argv[1]))); sys.path.insert(0, str(Path(sys.argv[2])))\n"
                "import strict_ra_validator as srv, stage6_validator as s6v\n"
                "spec = json.loads(Path(sys.argv[3]).read_text())\n"
                "links = {int(k): set(v) for k, v in spec['links'].items()}\n"
                "prob = srv.ProblemSpec(nodes=list(spec['nodes']), opcodes={n: 'add' for n in spec['nodes']}, branch_nodes=[], "
                "edges=[tuple(e) for e in spec['edges']], livein_nodes=set(), liveout_nodes=set(), "
                "livein_edges=[], liveout_edges=[], constants_by_dst={}, neighbors=links)\n"
                "wit = json.loads(Path(sys.argv[4]).read_text())\n"
                "ii, mapping = srv.validate_abstract_placement(prob, wit, max_ii=int(sys.argv[5]))\n"
                "res = {'status': 'VALID_PRE_RA_WITNESS', 'ii': ii}\n"
                "if sys.argv[6] == 'A1':\n"
                "    res = {'status': 'VALID_M_ABSTRACT_RA_WITNESS', 'ii': ii, **s6v.check_allocation(prob, wit, mapping, ii, int(sys.argv[7]))}\n"
                "print(json.dumps(res, sort_keys=True))\n"
            )
            cmd = [
                sys.executable, "-c", val_script,
                str(ORACLE_ROOT), str(VALIDATOR.parent),
                str(stage6_problem_path), str(witness_path),
                str(max_ii), model, str(reg_count),
            ]
            rel_cmd = [
                "python", "-c", "<strict_ra_validator+stage6_validator.check_allocation>",
                str(ORACLE_ROOT.relative_to(ROOT)), str(VALIDATOR.parent.relative_to(ROOT)),
                str(stage6_problem_path.relative_to(ROOT)), str(witness_path.relative_to(ROOT)),
                str(max_ii), model, str(reg_count),
            ]
        else:
            entry["problem_or_input_path"] = str(stage6_input_dir.relative_to(ROOT))
            cmd = [
                sys.executable, str(VALIDATOR),
                "--architecture", str(stage6_input_dir / "architecture.json"),
                "--oracle-root", str(ORACLE_ROOT),
                "--model", model.lower(),
                "--max-ii", str(max_ii),
                "--witness", str(witness_path),
            ]
            if model == "A1":
                cmd.extend(["--registers", str(reg_count)])
            for role in ("nodes", "edges", "liveinnodes", "liveoutnodes", "livein_edges", "liveout_edges", "constants"):
                cmd.extend(["--" + role.replace("_", "-"), str(stage6_input_dir / f"input_{role}")])
            rel_cmd = [
                "python" if idx == 0 else (str(Path(arg).relative_to(ROOT)) if str(arg).startswith(str(ROOT)) else arg)
                for idx, arg in enumerate(cmd)
            ]

        checked = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        ok = _validator_accepts(checked.stdout, checked.returncode, model, min_ii)
        if ok:
            passed_count += 1
        else:
            failed_count += 1

        entry["validator_command"] = rel_cmd
        entry["replayed_validator_ok"] = ok
        entry["validator_returncode"] = checked.returncode
        entry["validator_stdout"] = checked.stdout.strip()
        entry["validator_stderr"] = checked.stderr.strip()
        trials_out.append(entry)

    manifest = {
        "trials_root": str(TRIALS_ROOT.relative_to(ROOT)),
        "validator_script": str(VALIDATOR.relative_to(ROOT)),
        "validator_sha256": _sha256(VALIDATOR),
        "strict_ra_validator_script": str(STRICT_VALIDATOR.relative_to(ROOT)),
        "strict_ra_validator_sha256": _sha256(STRICT_VALIDATOR),
        "replay_script": str(Path(__file__).relative_to(ROOT)),
        "git_head": git_head,
        "python_version": sys.version.split()[0],
        "total_trial_dirs": len(trial_dirs),
        "recovered_witness_count": recovered_count,
        "missing_witness_count": missing_count,
        "replayed_validator_passed": passed_count,
        "replayed_validator_failed": failed_count,
        "trials": trials_out,
    }
    OUT_MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps({
        "total_trial_dirs": len(trial_dirs),
        "recovered_witness_count": recovered_count,
        "missing_witness_count": missing_count,
        "replayed_validator_passed": passed_count,
        "replayed_validator_failed": failed_count,
    }))
    return 0 if failed_count == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())

"""Ingest immutable supervisor trial outputs for G7 workbook and CSV exports."""

from datetime import datetime
import hashlib
import json
from pathlib import Path
import statistics


def _ms_utc(ts: str | None) -> str | None:
    if not ts:
        return None
    dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    return dt.replace(microsecond=(dt.microsecond // 1000) * 1000).isoformat().replace("+00:00", "Z")


def _argv_flag(argv: list[str], name: str) -> str | None:
    prefix = f"{name}="
    for i, item in enumerate(argv):
        if item.startswith(prefix):
            return item[len(prefix):]
        if item == name and i + 1 < len(argv):
            return argv[i + 1]
    return None


def sha256_file(path: Path) -> str | None:
    if not path.is_file():
        return None
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def quartile_iqr(values: list[float]) -> tuple[float | None, float | None]:
    if not values:
        return None, None
    s = sorted(values)
    med = statistics.median(s)
    if len(s) < 2:
        return med, 0.0
    qs = statistics.quantiles(s, n=4, method="inclusive")
    return med, qs[2] - qs[0]


def load_queue_records(raw_root: Path) -> list[dict]:
    """Load all trial records from raw_root/q-*/ directories."""
    if not raw_root.is_dir():
        return []
    records = []
    for qdir in sorted(raw_root.iterdir()):
        if not qdir.is_dir() or not qdir.name.startswith("q-"):
            continue
        meta_path = qdir / "queue_meta.json"
        meta = json.loads(meta_path.read_text()) if meta_path.is_file() else {}
        cp_path = qdir / "checkpoint.json"
        if not cp_path.is_file():
            continue
        cp = json.loads(cp_path.read_text())
        rel_path = qdir / "release.json"
        release = json.loads(rel_path.read_text()) if rel_path.is_file() else {}
        trial_specs = {t["trial_id"]: t for t in release.get("trials", [])}
        phase = meta.get("phase", "production")
        batch_id = meta.get("batch_id", qdir.name)
        for idx, (tid, state) in enumerate(cp.get("trials", {}).items(), start=1):
            spec = trial_specs.get(tid, {})
            tdir = qdir / tid
            result_path = tdir / "result.json"
            result = json.loads(result_path.read_text()) if result_path.is_file() else dict(state)
            adapter_path = tdir / "adapter-result.json"
            adapter = json.loads(adapter_path.read_text()) if adapter_path.is_file() else {}
            manifest_path = tdir / "run-manifest.json"
            manifest = json.loads(manifest_path.read_text()) if manifest_path.is_file() else {}
            val_stdout_path = tdir / "validator-stdout.log"
            val_stdout = {}
            if val_stdout_path.is_file():
                try:
                    val_stdout = json.loads(val_stdout_path.read_text())
                except ValueError:
                    val_stdout = {}

            usage = result.get("usage") or {}
            cpu_stat = usage.get("cpu.stat") or {}
            cpu_usec = cpu_stat.get("usage_usec")
            peak_bytes = usage.get("memory.peak")
            peak_kib = (peak_bytes // 1024) if isinstance(peak_bytes, int) and peak_bytes > 0 else (0 if peak_bytes == 0 else None)

            status = result.get("status", "NOT_RUN")
            validation = result.get("validation")
            validated_ii = result.get("validated_ii")
            adapter_ii = adapter.get("ii")
            ii_val = validated_ii if validated_ii is not None else adapter_ii

            inv = spec.get("adapter_invocation") or {}
            elig = spec.get("eligibility") or {}
            argv = spec.get("argv") or []
            reg_arg = _argv_flag(argv, "--registers")
            tool_arg = _argv_flag(argv, "--tool")
            witness_path = tdir / "placement-witness.json"
            witness_data = {}
            if witness_path.is_file():
                try:
                    witness_data = json.loads(witness_path.read_text())
                except ValueError:
                    witness_data = {}
            registers = int(reg_arg) if reg_arg is not None else witness_data.get("register_count")
            contract_id = spec.get("contract_id") or ""
            is_full_ra = contract_id.startswith("original-") or registers is not None
            mapper = spec.get("mapper")
            cohort = spec.get("cohort", "INDEPENDENT_EVALUATION")
            cohort_scoped = f"{cohort} ({phase}, full-RA)" if is_full_ra else f"{cohort} ({phase})"
            if is_full_ra:
                model_name = "M_abstract_full_RA" if mapper == "research" else "Original_full_RA_with_assembly"
            else:
                model_name = "M_abstract_pre_RA"
            cli_tool = tool_arg or (meta.get("research_tool") if mapper == "research" else mapper)

            records.append({
                "batch_id": batch_id,
                "phase": phase,
                "is_full_ra": is_full_ra,
                "cohort": cohort_scoped,
                "base_cohort": cohort,
                "run_id": f"{batch_id}/{tid}",
                "attempt_id": tid,
                "trial_order": idx,
                "candidate_id": spec.get("candidate_id"),
                "contract_id": contract_id or None,
                "mapper": mapper,
                "cli_tool": cli_tool,
                "revision": inv.get("mapper_revision"),
                "binary_sha256": inv.get("mapper_sha256"),
                "adapter_sha256": inv.get("entrypoint_sha256"),
                "graph_sha256": (spec.get("input_graph") or {}).get("sha256"),
                "architecture": "4x4 torus",
                "adjacency_sha256": (spec.get("architecture_config") or {}).get("sha256"),
                "R": registers,
                "OR": None,
                "model": model_name,
                "sat_time_s": adapter.get("sat_time_seconds"),
                "ra_time_s": adapter.get("ra_time_seconds"),
                "ra_status": adapter.get("register_allocation_status") or ("RETURNED_ASSEMBLY" if witness_data.get("assembly_returned") else None),
                "mappings_blocked": adapter.get("mappings_blocked"),
                "validator_scope": val_stdout.get("ra_scope") or ("full-RA" if is_full_ra else "pre-RA M_abstract"),
                "config_sha256": cp.get("release_sha256"),
                "seed": spec.get("seed"),
                "seed_policy": spec.get("seed_policy"),
                "timeout_s": spec.get("timeout_seconds"),
                "command": " ".join(spec.get("argv", [])) if spec.get("argv") else None,
                "vm_identity": release.get("vm_hostname", "cgra"),
                "environment_sha256": inv.get("interpreter_sha256"),
                "started_utc": _ms_utc(result.get("started_at")),
                "ended_utc": _ms_utc(result.get("completed_at")),
                "exit_code": result.get("exit_code"),
                "status": status,
                "II": ii_val,
                "LB": adapter.get("lb") if adapter.get("lb") is not None else adapter.get("mii"),
                "UB": adapter.get("ub") if adapter.get("ub") is not None else (ii_val if status == "MAPPED" else None),
                "mii": adapter.get("mii"),
                "horizon": adapter.get("horizon"),
                "examined_ii": adapter.get("examined_ii"),
                "proof_scope": adapter.get("proof_scope"),
                "variables": adapter.get("placement_vars"),
                "clauses": adapter.get("clauses"),
                "SAT_calls": adapter.get("sat_calls"),
                "mappings_tested": adapter.get("mappings_tested"),
                "unsat_calls": adapter.get("unsat_calls"),
                "wall_s": result.get("execution_wall_seconds"),
                "cpu_s": (cpu_usec / 1e6) if isinstance(cpu_usec, int) else None,
                "peak_rss_KiB": peak_kib,
                "cleanup_s": result.get("cleanup_seconds"),
                "validator_wall_s": result.get("validator_wall_seconds"),
                "stop_reason": result.get("failure") or adapter.get("reason"),
                "stdout_sha256": result.get("stdout_sha256"),
                "stderr_sha256": result.get("stderr_sha256"),
                "witness_sha256": result.get("witness_sha256"),
                "validation_status": validation or "NOT_EVALUATED",
                "validator_exit_code": result.get("validator_exit_code"),
                "validator_verdict": val_stdout,
                "ii_eligible": bool(elig.get("ii_comparable")) and bool(result.get("comparison_eligible")),
                "runtime_eligible": bool(elig.get("runtime_comparable")),
                "comparison_eligible": bool(result.get("comparison_eligible")),
                "manifest_rel": f"raw/{qdir.name}/{tid}/run-manifest.json" if manifest else None,
                "validator_sha256": (spec.get("witness_validator") or {}).get("entrypoint_sha256"),
            })
    return records

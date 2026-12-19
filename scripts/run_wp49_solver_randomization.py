"""WP49: Solver Randomization and Measurement Integrity Investigation."""

import argparse
import json
import random
import subprocess
import sys
import time
import tracemalloc
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from pysat.solvers import Solver
from src import cgra_a1_official_runner as runner
from src.cgra_bounded_oracle import minimum_ii_oracle
from src.cgra_compact_o456 import iter_compact_c3_clauses
from src.cgra_domain_stage6 import build_sparse_placements, prune_placements, symmetry_anchor_candidates, tight_offset_time_domains
from src.cgra_repro_runner import _rss_metrics
from src.cgra_v3_research import _iter_c1_stream, _iter_c2_stream
from src.cgra_verified import build_L

WP32_INPUTS = ROOT / "docs/wp31_research_campaign/20261217t1025z/wp32_generalization/inputs"
OFFICIAL_INPUTS = ROOT / "docs/official_experimental_campaign/20261216t0443z/inputs"


def _probe_configure_backends():
    rng = random.Random(12345)
    clauses = []
    for _ in range(380):
        vs = rng.sample(range(1, 101), 3)
        clauses.append([v if rng.random() < 0.5 else -v for v in vs])

    configs = [
        ("g3", lambda s: {"rnd_seed": s, "rnd_freq": 0.1}),
        ("g4", lambda s: {"rnd_seed": s, "rnd_freq": 0.1}),
        ("g42", lambda s: {"rnd_seed": s, "rnd_freq": 0.1}),
        ("cd153", lambda s: {"seed": s}),
        ("cd195", lambda s: {"seed": s}),
        ("m22", lambda s: {"rnd_seed": s, "rnd_freq": 0.1}),
        ("mc", lambda s: {"rnd_seed": s, "rnd_freq": 0.1}),
        ("lgl", lambda s: {"seed": s}),
    ]
    rows = []
    for name, cfg_fn in configs:
        outs = []
        for seed in (1, 1, 2, 3, 4, 5):
            with Solver(name=name, bootstrap_with=clauses) as s:
                s.configure(cfg_fn(seed))
                sat = s.solve()
                st = s.accum_stats()
                outs.append((sat, st.get("conflicts"), st.get("decisions"), tuple(s.get_model()[:8]) if sat else None))
        rows.append({
            "backend": name,
            "same_seed_reproducible": outs[0] == outs[1],
            "distinct_stats_across_5_seeds": len({(o[1], o[2]) for o in outs[1:]}),
            "distinct_models_across_5_seeds": len({o[3] for o in outs[1:]}),
            "native_configure_randomization_effective": len({(o[1], o[2]) for o in outs[1:]}) > 1,
        })
    return rows


def _encode_at_ii(nodes, edges, links, ii):
    t_enc0 = time.perf_counter()
    domains, horizon, _ = tight_offset_time_domains(nodes, edges, ii)
    if domains is None:
        return None, 0, time.perf_counter() - t_enc0
    sparse = build_sparse_placements(nodes, domains, links, ii, horizon)
    var_info, anchor = symmetry_anchor_candidates(sparse["placements"], sparse["var_info"], nodes, edges, links)
    placements = build_L(var_info, nodes) if anchor is not None else sparse["placements"]
    var_info, _ = prune_placements(placements, var_info, edges, links, ii, "combined")
    placements = build_L(var_info, nodes)
    if any(not placements[u] for u in nodes):
        return None, 0, time.perf_counter() - t_enc0
    nxt = max(var_info, default=0) + 1
    c1_st, c2_st = {}, {}
    clauses = list(_iter_c1_stream(placements, nxt, "pairwise", 6, c1_st))
    nxt = c1_st["next_var"]
    clauses.extend(_iter_c2_stream(placements, var_info, nxt, "pairwise", 6, c2_st))
    nxt = c2_st["next_var"]
    clauses.extend(iter_compact_c3_clauses(placements, var_info, edges, links, ii, nxt, mode="full"))
    return clauses, nxt - 1, time.perf_counter() - t_enc0


def _test_phase_seeding():
    workloads = [
        ("BitCount", WP32_INPUTS / "BitCount.json", 3),
        ("GSM", WP32_INPUTS / "GSM.json", 4),
        ("long_preservation-24", OFFICIAL_INPUTS / "long_preservation-24.json", 8),
    ]
    results = []
    for name, path, ii in workloads:
        _, nodes, edges, links, *_ = runner._load_input(path)
        clauses, nvars, enc_s = _encode_at_ii(nodes, edges, links, ii)
        # Verify oracle on tiny case or runner on full case
        runs = []
        for seed in (101, 101, 202, 303, 404, 505):
            tracemalloc.start()
            t0 = time.perf_counter()
            rng = random.Random(seed)
            phases = [v if rng.random() < 0.5 else -v for v in range(1, nvars + 1)]
            with Solver(name="g3", bootstrap_with=clauses) as s:
                s.set_phases(phases)
                sat = s.solve()
                st = s.accum_stats()
                model = tuple(s.get_model()[:12]) if sat else None
            solve_s = time.perf_counter() - t0
            _, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            runs.append({
                "seed": seed, "sat": sat, "conflicts": st.get("conflicts"),
                "decisions": st.get("decisions"), "solve_s": round(solve_s, 6),
                "tracemalloc_peak_bytes": peak, "model_prefix": model,
            })
        repro = (runs[0]["conflicts"] == runs[1]["conflicts"] and runs[0]["model_prefix"] == runs[1]["model_prefix"])
        distinct_stats = len({(r["conflicts"], r["decisions"]) for r in runs[1:]})
        distinct_models = len({r["model_prefix"] for r in runs[1:]})
        results.append({
            "case": name, "ii": ii, "vars": nvars, "clauses": len(clauses), "encode_s": round(enc_s, 5),
            "same_seed_reproducible": repro,
            "distinct_stats_across_5_seeds": distinct_stats,
            "distinct_models_across_5_seeds": distinct_models,
            "runs": runs,
        })
    return results


def _measure_official_runner_variance(runs_root: Path):
    # Measure 5 repeated runs of dir_g_lite_v2 on BitCount & GSM with full WP49 metrics
    cases = [("BitCount", WP32_INPUTS / "BitCount.json", 4), ("GSM", WP32_INPUTS / "GSM.json", 4)]
    trials = []
    runs_root.mkdir(parents=True, exist_ok=True)
    for cname, path, regs in cases:
        for idx, seed in enumerate((101, 202, 303, 404, 505), 1):
            tdir = runs_root / f"{cname}__r{idx}"
            tdir.mkdir(parents=True, exist_ok=False)
            t0 = time.monotonic()
            p = subprocess.run(
                [
                    sys.executable, "-m", "src.cgra_a1_official_runner",
                    "--input-json", str(path), "--variant", "dir_g_lite_v2",
                    "--model", "A1", "--register-count", str(regs),
                    "--max-ii", "12", "--wall-timeout", "10", "--ra-timeout", "2",
                    "--seed", str(seed), "--output-dir", str(tdir),
                ],
                cwd=ROOT, capture_output=True, text=True, timeout=15,
            )
            wall = round(time.monotonic() - t0, 5)
            rec = json.loads((tdir / "trial_record.json").read_text())
            trials.append({
                "case": cname, "rep": idx, "seed": seed,
                "solver_seed_applied": rec.get("solver_seed_applied"),
                "status": rec.get("search_status"),
                "verified_feasible_ii": rec.get("verified_feasible_ii"),
                "independently_certified_minimum_ii": rec.get("independently_certified_minimum_ii"),
                "end_to_end_wall_s": wall,
                "solver_inner_s": rec.get("inner_time_seconds"),
                "worker_vmhwm_mib": rec.get("worker_vmhwm_mib"),
                "cgroup_isolated": rec.get("cgroup_isolated"),
                "cgroup_memory_peak_mib": rec.get("cgroup_memory_peak_mib"),
                "python_tracemalloc_peak_mib": rec.get("python_tracemalloc_peak_mib"),
                "exit_code": p.returncode,
            })
    return trials


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir", type=Path, required=True,
        help="New directory only; never reuse historical campaign paths.",
    )
    out_root = parser.parse_args().output_dir.resolve()
    git_head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    out_root.mkdir(parents=True, exist_ok=False)

    # Oracle correctness check first for set_phases vs default g3
    oracle_ii = minimum_ii_oracle([0, 1, 2], [(0, 1, 0), (0, 2, 0)], {0: {1, 2}, 1: {0, 2}, 2: {0, 1}}, model="A1", registers=4, max_ii=4)
    configure_probe = _probe_configure_backends()
    phase_seeding = _test_phase_seeding()
    runner_trials = _measure_official_runner_variance(out_root / "wp49_runs")

    payload = {
        "git_head": git_head,
        "pysat_version": __import__("pysat").__version__,
        "oracle_sanity_ii": oracle_ii,
        "configure_probe": configure_probe,
        "set_phases_experiment": phase_seeding,
        "official_runner_trials": runner_trials,
    }
    (out_root / "results_wp49_randomization.json").write_text(json.dumps(payload, indent=2) + "\n")
    print("WP49 COMPLETE")
    for r in phase_seeding:
        print(f"  set_phases {r['case']:22s}: repro={r['same_seed_reproducible']} | distinct_stats={r['distinct_stats_across_5_seeds']}/5 | distinct_models={r['distinct_models_across_5_seeds']}/5")


if __name__ == "__main__":
    main()

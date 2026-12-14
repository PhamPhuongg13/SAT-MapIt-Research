#!/usr/bin/env python3
"""Independent standalone witness auditor for all 139 MAPPED runs (zero shared code with src/ or g3/)."""

import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
RES = ROOT / "docs/overnight/results"
BM_ORIG = Path("/Users/vuphuongpham/.gemini/antigravity/brain/743022d1-6f8d-4ab6-8c72-7c04c789e52c/scratch/upstream_benchmarks_ro/Original")
EVID = ROOT / "docs/overnight/independent_review/evidence"

BRANCH_OPCODES = {"beq", "bne", "blt", "bge", "bltu", "bgeu", "ble", "bgt", "br", "jmp", "j"}


def parse_nodes_opcodes(nodes_path: Path) -> tuple[list[int], dict[int, str], list[int]]:
    node_ids = []
    opcodes = {}
    branch_nodes = []
    for raw in nodes_path.read_text(encoding="utf-8").splitlines():
        parts = raw.strip().split()
        if not parts:
            continue
        nid = int(parts[0])
        op = parts[1].lower() if len(parts) > 1 else ""
        node_ids.append(nid)
        opcodes[nid] = op
        if any(op == b or op.startswith(b) for b in BRANCH_OPCODES):
            branch_nodes.append(nid)
    return node_ids, opcodes, branch_nodes


def parse_edges(edges_path: Path) -> list[tuple[int, int, int]]:
    edges = []
    for raw in edges_path.read_text(encoding="utf-8").splitlines():
        parts = raw.strip().split()
        if not parts:
            continue
        edges.append((int(parts[0]), int(parts[1]), int(parts[2])))
    return edges


def torus_neighbors(pe: int) -> set[int]:
    r, c = divmod(pe, 4)
    return {((r + dr) % 4) * 4 + ((c + dc) % 4) for dr, dc in ((0, 1), (0, -1), (1, 0), (-1, 0))}


def check_witness_standalone(nodes: list[int], edges: list[tuple[int, int, int]], branch_nodes: list[int], witness: dict, time_shift: int = 0) -> dict:
    ii = witness["ii"]
    raw_slots = witness["placements"]
    seen_nodes = []
    placements = {}
    pe_cycle = {}
    errors = []

    for s in raw_slots:
        n, pe, cyc, t_raw = s["node"], s["pe"], s["cycle"], s["time"]
        seen_nodes.append(n)
        if not (0 <= pe < 16):
            errors.append(f"pe_oob:{n}:{pe}")
        if t_raw < 0 or cyc != t_raw % ii:
            errors.append(f"cycle_mismatch:{n}")
        t = t_raw + time_shift
        mc = t % ii
        if (pe, mc) in pe_cycle:
            errors.append(f"collision:{pe}:{mc}:{pe_cycle[(pe, mc)]}:{n}")
        pe_cycle[(pe, mc)] = n
        placements[n] = (pe, t, mc)

    if len(seen_nodes) != len(set(seen_nodes)):
        errors.append("duplicate_nodes")
    if set(seen_nodes) != set(nodes):
        errors.append("node_coverage_mismatch")

    for u, v, d in edges:
        pu, tu, cu = placements[u]
        pv, tv, cv = placements[v]
        delay = tv + d * ii - tu
        if not (1 <= delay <= ii):
            errors.append(f"edge_delay:{u}->{v}:{delay}")
        if pu != pv and pv not in torus_neighbors(pu):
            errors.append(f"torus_adj:{u}({pu})->{v}({pv})")
        if pu != pv and delay > 1:
            protected = {(tu + step) % ii for step in range(1, delay)}
            for other, (po, _, co) in placements.items():
                if other not in (u, v) and po == pu and co in protected:
                    errors.append(f"overwrite:{u}->{v}:by:{other}:cyc:{co}")

    # Folded mapping check (only on unshifted Research witnesses)
    folded_ok = None
    if time_shift == 0 and "folded_mapping" in witness:
        horizon = witness.get("horizon")
        folded_ok = True
        if not isinstance(horizon, int) or horizon <= 0:
            folded_ok = False
        else:
            for n in nodes:
                pe, t, _ = placements[n]
                exp = [pe, (t - horizon) % ii, (horizon - 1 - t) // ii]
                if witness["folded_mapping"].get(str(n)) != exp:
                    folded_ok = False
                    errors.append(f"folded_mismatch:{n}")

    branch_cycles = {bn: placements[bn][2] for bn in branch_nodes}
    branch_last_ok = all(c == ii - 1 for c in branch_cycles.values()) if branch_nodes else None

    return {
        "abstract_placement_pass": len(errors) == 0,
        "errors": errors,
        "folded_ok": folded_ok,
        "branch_nodes": branch_nodes,
        "branch_cycles": branch_cycles,
        "branch_last_pass": branch_last_ok,
    }


def main() -> None:
    cand = json.loads((ROOT / "docs/overnight/g3/original_ra_candidate.json").read_text(encoding="utf-8"))
    bench_data = {}
    for row in cand["rows"]:
        rid = row["id"]
        npath = BM_ORIG / row["artifacts"]["nodes"]["path"].removeprefix("benchmarks/")
        epath = BM_ORIG / row["artifacts"]["edges"]["path"].removeprefix("benchmarks/")
        nids, opcodes, bnodes = parse_nodes_opcodes(npath)
        edges = parse_edges(epath)
        bench_data[rid] = {"nodes": nids, "opcodes": opcodes, "branch_nodes": bnodes, "edges": edges}

    with (EVID / "remediated_artifact_index.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))

    witness_rows = [r for r in rows if r["witness_resolved_path"]]
    summary_by_group = Counter()
    failures = []
    branch_audit = []
    phase_shift_results = []

    for r in witness_rows:
        wp = RES / r["witness_resolved_path"]
        w = json.loads(wp.read_text(encoding="utf-8"))
        b = bench_data[r["candidate_id"]]
        res = check_witness_standalone(b["nodes"], b["edges"], b["branch_nodes"], w)
        if not res["abstract_placement_pass"]:
            failures.append({"run_id": r["run_id"], "errors": res["errors"]})

        key = (r["cohort"], r["mapper"], r["candidate_id"], r["R"], w["ii"], res["abstract_placement_pass"], res["branch_last_pass"])
        summary_by_group[str(key)] += 1

        if r["candidate_id"] == "bit-count1":
            branch_audit.append({
                "run_id": r["run_id"],
                "mapper": r["mapper"],
                "R": r["R"],
                "ii": w["ii"],
                "branch_cycles": res["branch_cycles"],
                "branch_last_pass": res["branch_last_pass"],
                "abstract_placement_pass": res["abstract_placement_pass"],
            })
            if r["mapper"].startswith("research") and r["R"]:
                shifted = check_witness_standalone(b["nodes"], b["edges"], b["branch_nodes"], w, time_shift=1)
                phase_shift_results.append({
                    "run_id": r["run_id"],
                    "R": r["R"],
                    "shift": "+1",
                    "ii": w["ii"],
                    "shifted_branch_cycles": shifted["branch_cycles"],
                    "shifted_abstract_pass": shifted["abstract_placement_pass"],
                    "shifted_branch_last_pass": shifted["branch_last_pass"],
                    "note": "Shifting t'=t+1 satisfies branch-last (cycle=2) & abstract placement; does NOT prove Original physical single-destination ISA or assembly emission.",
                })

    out = {
        "total_witnesses_checked": len(witness_rows),
        "all_139_abstract_placement_pass": len(failures) == 0 and len(witness_rows) == 139,
        "abstract_failures": failures,
        "benchmark_branch_nodes": {k: {"branch_nodes": v["branch_nodes"], "opcodes": {bn: v["opcodes"][bn] for bn in v["branch_nodes"]}} for k, v in bench_data.items()},
        "group_breakdown_cohort_mapper_bm_R_II_absPass_brLastPass": dict(sorted(summary_by_group.items())),
        "bit_count1_full_ra_branch_audit": branch_audit,
        "bit_count1_global_phase_shift_diagnostic": phase_shift_results,
    }
    out_p = EVID / "independent_139_witness_audit.json"
    out_p.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "total_witnesses_checked": out["total_witnesses_checked"],
        "all_139_abstract_placement_pass": out["all_139_abstract_placement_pass"],
        "benchmark_branch_nodes": out["benchmark_branch_nodes"],
        "bit_count1_count": len(branch_audit),
        "phase_shift_pass_count": sum(1 for x in phase_shift_results if x["shifted_abstract_pass"] and x["shifted_branch_last_pass"]),
    }, indent=2))


if __name__ == "__main__":
    main()

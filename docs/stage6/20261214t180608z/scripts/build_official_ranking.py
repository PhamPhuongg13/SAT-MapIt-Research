#!/usr/bin/env python3
"""Official Master Handoff V2 §8.1 ranking computed from raw V2 trial table (no hand-entered scores).

Formula (handoff §8.1): per paired cell vs matched V1 control in the same (model, graph, R) cell,
  gII=(II_base-II_new)/II_base, gt=log2(T_base/T_new), gm=log2(M_base/M_new)
  score = w*(0.5+0.5*clip(g/k,-1,1)), kII=0.25, kt=km=2.
Aggregation: equal weight per config inside a graph, then equal weight per graph (not per repeat).
Only comparable measured cells. Missing weight is NOT redistributed: reports [known, known+unobserved].
Novelty/Combinability: 'If unknown, unscored' -> unscored until literature/ablation evidence exists.
"""
import csv, json, math, statistics
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
W = {"ii": 20, "time": 20, "ram": 15, "success": 15, "correctness": 15, "novelty": 10, "combinability": 5}
K = {"ii": 0.25, "time": 2.0, "ram": 2.0, "success": 0.5}  # success k is a PROPOSED, frozen value (handoff gives none)
BASE = "v1"


def clip(x):
    return max(-1.0, min(1.0, x))


def pts(w, g, k):
    return w * (0.5 + 0.5 * clip(g / k))


def med(xs):
    return statistics.median(xs) if xs else None


def main():
    rows = list(csv.DictReader(open(ROOT / "tables" / "v2_confirm_trials.csv")))
    cell = defaultdict(list)  # (variant, model, bench, R) -> trials
    for r in rows:
        cell[(r["variant"], r["model"], r["benchmark"], r["R"])].append(r)
    variants = sorted({r["variant"] for r in rows})
    cfgs = sorted({(r["model"], r["benchmark"], r["R"]) for r in rows})

    def stat(v, c):
        t = cell.get((v,) + c, [])
        ok = [x for x in t if x["checkpoint_status"] == "MAPPED"]
        return {
            "n": len(t), "mapped": len(ok),
            "p": len(ok) / len(t) if t else None,
            "T": med([float(x["wall_s"]) for x in ok]),
            "M": med([float(x["peak_mib"]) for x in ok]),
            "II": med([float(x["ii"]) for x in ok]) if ok else None,
            "valid": sum(1 for x in ok if x["validation"].startswith("VALID_")),
        }

    cell_rows, summary = [], []
    for v in variants:
        per = defaultdict(lambda: defaultdict(list))  # axis -> graph -> [cell scores]
        raw = defaultdict(list)
        valid = mapped = 0
        for c in cfgs:
            s, b = stat(v, c), stat(BASE, c)
            graph = c[1]
            valid += s["valid"]; mapped += s["mapped"]
            rec = {"variant": v, "model": c[0], "graph": graph, "R": c[2], "n_trials": s["n"], "mapped": s["mapped"],
                   "base_mapped": b["mapped"], "base_n": b["n"], "gII": "", "gt": "", "gm": "", "dP": ""}
            if s["p"] is not None and b["p"] is not None:
                dp = s["p"] - b["p"]
                rec["dP"] = round(dp, 4)
                per["success"][graph].append(pts(W["success"], dp, K["success"]))
                raw["dP"].append(dp)
            if s["mapped"] and b["mapped"]:
                g_ii = (b["II"] - s["II"]) / b["II"]
                g_t = math.log2(b["T"] / s["T"]); g_m = math.log2(b["M"] / s["M"])
                rec.update(gII=round(g_ii, 4), gt=round(g_t, 4), gm=round(g_m, 4))
                per["ii"][graph].append(pts(W["ii"], g_ii, K["ii"]))
                per["time"][graph].append(pts(W["time"], g_t, K["time"]))
                per["ram"][graph].append(pts(W["ram"], g_m, K["ram"]))
                raw["gt"].append(g_t); raw["gm"].append(g_m); raw["gII"].append(g_ii)
            cell_rows.append(rec)

        def agg(axis):
            gs = per[axis]
            if not gs:
                return None, 0
            return statistics.mean(statistics.mean(x) for x in gs.values()), sum(len(x) for x in gs.values())

        out = {"variant": v, "role": "CONTROL" if v == BASE else "CANDIDATE", "trials": sum(len(cell[(v,) + c]) for c in cfgs if (v,) + c in cell)}
        known = 0.0
        unobs = 0.0
        for axis in ("ii", "time", "ram", "success"):
            val, n = agg(axis)
            out[axis + "_pts"] = "" if val is None else round(val, 2)
            out[axis + "_cells"] = n
            if val is None:
                unobs += W[axis]
            else:
                known += val
        # correctness: hard gate = every MAPPED witness passes independent validator. Points need independent review too.
        gate = (mapped > 0 and valid == mapped)
        out["validator_pass"] = f"{valid}/{mapped}"
        out["correctness_gate"] = "PASS" if gate else ("FAIL" if mapped else "NO_WITNESS")
        out["correctness_pts"] = round(W["correctness"] * (valid / mapped), 2) if gate else 0.0 if mapped else ""
        if gate:
            known += out["correctness_pts"]
        else:
            unobs += W["correctness"]
        out["novelty_pts"] = ""   # unscored: literature audit not completed
        out["combinability_pts"] = ""  # unscored: needs proven compatibility + measured ablation
        unobs += W["novelty"] + W["combinability"]
        out["known_points"] = round(known, 2)
        out["unobserved_weight"] = round(unobs, 2)
        if mapped > 0 and not gate:
            out["interval"] = "DISQUALIFIED_CORRECTNESS_GATE"
            out["rank_status"] = "UNRANKED"
        else:
            out["interval"] = f"[{known:.1f}, {known + unobs:.1f}]"
            out["rank_status"] = "UNRANKED_CONTROL" if v == BASE else "PROVISIONAL_ESSENTIAL_AXES_MISSING"
        out["median_gt"] = round(med(raw["gt"]), 3) if raw["gt"] else ""
        out["median_gm"] = round(med(raw["gm"]), 3) if raw["gm"] else ""
        summary.append(out)

    # sensitivity on measured axes only (no redistribution of unmeasured axes)
    meas = ["ii", "time", "ram", "success", "correctness"]
    schemes = {"owner_weights_known_only": W, "equal": {a: 1 for a in meas},
               "runtime_heavy": {"ii": 1, "time": 4, "ram": 2, "success": 2, "correctness": 1},
               "quality_heavy": {"ii": 4, "time": 1, "ram": 1, "success": 2, "correctness": 2}}
    for s in summary:
        for name, wt in schemes.items():
            tot = den = 0.0
            for a in meas:
                v = s[a + "_pts"]
                if v == "":
                    continue
                tot += wt[a] * (float(v) / W[a]); den += wt[a]
            s["sens_" + name] = round(100 * tot / den, 1) if den else ""

    with open(ROOT / "tables" / "ranking_cells.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(cell_rows[0]), lineterminator="\n"); w.writeheader(); w.writerows(cell_rows)
    with open(ROOT / "tables" / "ranking_official_8_1.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0]), lineterminator="\n"); w.writeheader(); w.writerows(summary)
    (ROOT / "tables" / "ranking_params.json").write_text(json.dumps({"weights": W, "k": K, "base": BASE,
        "note": "k_success is a proposed frozen value; handoff §8.1 specifies none. Novelty/Combinability unscored (unknown)."}, indent=2))
    print(f"{len(cell_rows)} cells; wrote ranking_official_8_1.csv")
    for s in sorted(summary, key=lambda x: -x["known_points"]):
        print(s["variant"], s["role"], s["interval"], s["validator_pass"], s["ii_pts"], s["time_pts"], s["ram_pts"], s["success_pts"])


if __name__ == "__main__":
    main()

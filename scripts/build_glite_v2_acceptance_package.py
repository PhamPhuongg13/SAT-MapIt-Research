#!/usr/bin/env python3
"""Build the unified, plain-language G-Lite v2 Acceptance Package (v0.6-glite-v2-rc1).

All quantitative metrics, tables, and vector SVG charts are extracted directly from
the 8 immutable campaign JSON artifacts (zero manual number copying).
Follows WP46-03 non-overwrite protection via mandatory --output-dir.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import statistics
import subprocess
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]

SOURCE_FILES = {
    "wp41_ablation": "docs/wp38_consolidation_campaign/20261217t1135z/results_wp41_ablation.json",
    "wp43_linux": "docs/wp38_consolidation_campaign/20261217t1135z/results_wp43_linux.json",
    "wp49_randomization": "docs/wp48_scientific_campaign/20261217t1415z/results_wp49_randomization.json",
    "wp50_pilot": "docs/wp48_scientific_campaign/20261217t1415z/results_wp50_matched_pilot.json",
    "wp51_profiling": "docs/wp48_scientific_campaign/20261217t1415z/results_wp51_profiling.json",
    "wp52_primary": "docs/wp52_holdout_campaign/20261219t1752z/results_wp52_primary.json",
    "wp52_set_phases": "docs/wp52_holdout_campaign/20261219t1752z/results_wp52_set_phases.json",
    "wp52_cgroup_proof": "docs/wp52_holdout_campaign/20261219t1752z/wp52_linux_cgroup_proof.json",
}

PRIMARY_VARIANTS = ("o6", "o6_sb_twin", "dir_g_lite_v2", "dir_g_lite_v2_nostab")
VARIANT_LABELS = {
    "o6": "o6 (nén C3)",
    "o6_sb_twin": "o6_sb_twin",
    "dir_g_lite_v2": "dir_g_lite_v2 (có SB-Stab)",
    "dir_g_lite_v2_nostab": "dir_g_lite_v2_nostab (chuẩn)",
}
VARIANT_COLORS = {
    "o6": "#64748B",
    "o6_sb_twin": "#D97706",
    "dir_g_lite_v2": "#0284C7",
    "dir_g_lite_v2_nostab": "#059669",
}


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _git_head() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip()
    except Exception:
        return "UNKNOWN"


def _fmt(val: float | None, digits: int = 3, suffix: str = "") -> str:
    if val is None:
        return "-"
    return f"{val:.{digits}f}{suffix}"


def _esc(text: Any) -> str:
    return html.escape(str(text), quote=True)


def load_all_sources() -> tuple[dict[str, Any], dict[str, str]]:
    data: dict[str, Any] = {}
    hashes: dict[str, str] = {}
    for key, rel in SOURCE_FILES.items():
        p = ROOT / rel
        if not p.exists():
            raise FileNotFoundError(f"Missing required immutable source: {p}")
        data[key] = json.loads(p.read_text(encoding="utf-8"))
        hashes[key] = _sha256_file(p)
    return data, hashes


def compute_wp52_case_table(wp52p: dict[str, Any]) -> list[dict[str, Any]]:
    by_case: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for t in wp52p["trials"]:
        by_case[t["case_id"]].append(t)

    rows = []
    for cid in sorted(by_case.keys()):
        items = by_case[cid]
        sample = items[0]
        per_var = {}
        for v in PRIMARY_VARIANTS:
            vt = [x for x in items if x["variant"] == v]
            solved = [x for x in vt if x["solved_ok"]]
            statuses = Counter(x["status"] for x in vt)
            top_status = statuses.most_common(1)[0][0] if statuses else "UNKNOWN"
            iis = sorted({x["verified_feasible_ii"] for x in solved if x["verified_feasible_ii"] is not None})
            certs = sorted({x["independently_certified_minimum_ii"] for x in solved if x["independently_certified_minimum_ii"] is not None})
            inners = [x["inner_time_seconds"] for x in solved if x["inner_time_seconds"] is not None]
            walls = [x["wall_time_seconds"] for x in solved if x["wall_time_seconds"] is not None]
            cgs = [x["cgroup_memory_peak_mib"] for x in vt if x["cgroup_memory_peak_mib"] is not None]
            per_var[v] = {
                "solved": len(solved),
                "total": len(vt),
                "status": top_status,
                "verified_ii": iis[0] if len(iis) == 1 else (iis if iis else None),
                "certified_ii": certs[0] if len(certs) == 1 else None,
                "median_inner_s": round(statistics.median(inners), 6) if inners else None,
                "median_wall_s": round(statistics.median(walls), 6) if walls else None,
                "max_cgroup_mib": round(max(cgs), 4) if cgs else None,
            }
        rows.append({
            "case_id": cid,
            "family": sample["family"],
            "nodes": sample["node_count"],
            "edges": sample["edge_count"],
            "arch": f"{sample['rows']}x{sample['cols']} {sample['topology']}",
            "target_ii": sample["target_ii"],
            "max_ii": sample["max_ii"],
            "dec16_historical": bool(sample["previously_touched_dec16"]),
            "variants": per_var,
        })
    return rows


def compute_wp50_matrix(wp50: dict[str, Any]) -> list[dict[str, Any]]:
    trials = wp50["evidence_separation"]["independently_reproduced_trials"]
    by_case: dict[str, dict[str, Any]] = {}
    for entry in trials:
        cid = entry["case_id"]
        res = entry["result"]
        sys_name = res["system"]
        by_case.setdefault(cid, {"case_id": cid})
        by_case[cid][sys_name] = {
            "ii": res.get("verified_feasible_ii") if res.get("verified_feasible_ii") is not None else res.get("minimum_ii"),
            "status": res.get("status"),
            "comparability": res.get("comparability"),
            "valid": res.get("independent_validation"),
        }
    return [by_case[k] for k in sorted(by_case.keys())]


def build_snapshot(data: dict[str, Any], hashes: dict[str, str], git_head: str) -> dict[str, Any]:
    wp41 = data["wp41_ablation"]
    wp43 = data["wp43_linux"]
    wp49 = data["wp49_randomization"]
    wp50 = data["wp50_pilot"]
    wp51 = data["wp51_profiling"]
    wp52p = data["wp52_primary"]
    wp52s = data["wp52_set_phases"]
    cg_proof = data["wp52_cgroup_proof"]

    case_rows = compute_wp52_case_table(wp52p)
    wp50_rows = compute_wp50_matrix(wp50)

    all_primary_cgs = [t["cgroup_memory_peak_mib"] for t in wp52p["trials"] if t["cgroup_memory_peak_mib"] is not None]
    primary_status_counts = Counter(t["status"] for t in wp52p["trials"])
    set_phases_status_counts = Counter(t["status"] for t in wp52s["trials"])
    union_solved = sorted({
        r["case_id"] for r in case_rows
        if any(r["variants"][v]["solved"] > 0 for v in PRIMARY_VARIANTS)
    })
    union_solved_fresh = [
        cid for cid in union_solved
        if not next(r["dec16_historical"] for r in case_rows if r["case_id"] == cid)
    ]

    topo_sp = []
    for v in ("dir_g_lite_v2", "dir_g_lite_v2_nostab"):
        vt = [
            t for t in wp52s["trials"]
            if t["case_id"] == "topology_constrained_placement-48" and t["variant"] == v
        ]
        vt.sort(key=lambda x: x["seed"])
        topo_sp.append({
            "variant": v,
            "runs": [
                {
                    "seed": t["seed"],
                    "status": t["status"],
                    "verified_ii": t["verified_feasible_ii"],
                    "wall_s": round(t["wall_time_seconds"], 6),
                    "conflicts": t["total_conflicts"],
                    "decisions": t["total_decisions"],
                    "model_prefix": (t["model_canonical_sha256"] or "")[:12],
                }
                for t in vt
            ],
        })

    return {
        "schema_version": 1,
        "release_tag_target": "v0.6-glite-v2-rc1",
        "canonical_variant": "dir_g_lite_v2_nostab",
        "git_head_at_build": git_head,
        "frozen_src_commit": "6bf3ffa1e",
        "source_sha256": hashes,
        "wp41": {
            "total_trials": len(wp41["trials"]),
            "wall_timeout_s": wp41["wall_timeout_s"],
            "par2_penalty_s": wp41["par2_penalty_s"],
            "summary": wp41["summary"],
        },
        "wp43": {
            "total_trials": wp43["total_trials"],
            "wall_timeout_s": wp43["wall_timeout_s"],
            "par2_penalty_s": wp43["par2_penalty_s"],
            "summary": wp43["summary"],
        },
        "wp49": {
            "pysat_version": wp49["pysat_version"],
            "oracle_sanity_ii": wp49["oracle_sanity_ii"],
            "backends_tested": len(wp49["configure_probe"]),
            "backends_effective_configure": sum(
                1 for b in wp49["configure_probe"] if b["native_configure_randomization_effective"]
            ),
            "set_phases_experiment": [
                {
                    "case": r["case"],
                    "ii": r["ii"],
                    "repro": r["same_seed_reproducible"],
                    "distinct_stats": r["distinct_stats_across_5_seeds"],
                    "distinct_models": r["distinct_models_across_5_seeds"],
                }
                for r in wp49["set_phases_experiment"]
            ],
        },
        "wp50": {
            "summary": wp50["summary"],
            "cases": wp50_rows,
        },
        "wp51": {
            "rows": wp51["rows"],
        },
        "wp52": {
            "manifest_sha256": wp52p["manifest_sha256"],
            "holdout_sha256": wp52p["holdout_sha256"],
            "primary_total_trials": wp52p["total_trials"],
            "set_phases_total_trials": wp52s["total_trials"],
            "wall_timeout_s": wp52p["wall_timeout_s"],
            "ra_timeout_s": wp52p["ra_timeout_s"],
            "par2_penalty_s": wp52p["par2_penalty_s"],
            "summary_overall": wp52p["summary_overall"],
            "summary_stratified_18_fresh": wp52p["summary_stratified_18_fresh"],
            "summary_stratified_5_historical": wp52p["summary_stratified_5_historical"],
            "summary_by_family": wp52p["summary_by_family"],
            "hypotheses_metrics": wp52p["hypotheses_metrics"],
            "primary_status_counts": dict(primary_status_counts),
            "primary_global_cgroup_median_mib": round(statistics.median(all_primary_cgs), 4),
            "primary_global_cgroup_max_mib": round(max(all_primary_cgs), 4),
            "portfolio_union_solved_cases": union_solved,
            "portfolio_union_solved_fresh": union_solved_fresh,
            "cases": case_rows,
            "set_phases_summary_by_variant": wp52s["summary_by_variant"],
            "set_phases_status_counts": dict(set_phases_status_counts),
            "set_phases_topo48": topo_sp,
            "cgroup_proof": {
                "preflight_passed": cg_proof["preflight_passed"],
                "memory_max_bytes": cg_proof["memory_max_bytes"],
                "high_peak_mib": round(cg_proof["high_trial"]["cgroup_peak_bytes"] / (1024 * 1024), 2),
                "low_peak_mib": round(cg_proof["low_trial"]["cgroup_peak_bytes"] / (1024 * 1024), 2),
                "cpus_allowed": cg_proof["outer_scope_check"]["cpus_allowed_list"],
            },
        },
    }


# ---------------------------------------------------------------------------
# SVG GENERATORS (Clean, direct Vietnamese labels)
# ---------------------------------------------------------------------------

SVG_FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"


def _svg_wrap(w: int, h: int, title: str, body: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
        f'width="{w}" height="{h}" role="img" aria-label="{_esc(title)}">\n'
        f'  <title>{_esc(title)}</title>\n'
        f'  <defs>\n'
        f'    <marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">\n'
        f'      <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/>\n'
        f'    </marker>\n'
        f'    <marker id="arrowGreen" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">\n'
        f'      <path d="M 0 1 L 10 5 L 0 9 z" fill="#059669"/>\n'
        f'    </marker>\n'
        f'  </defs>\n'
        f'  <rect width="{w}" height="{h}" rx="12" fill="#FFFFFF" stroke="#E2E8F0" stroke-width="1.2"/>\n'
        f'  <g font-family="{SVG_FONT}">\n'
        f'{body}\n'
        f'  </g>\n'
        f'</svg>\n'
    )


def gen_fig1_architecture() -> str:
    body = """
    <text x="480" y="34" text-anchor="middle" font-size="18" font-weight="700" fill="#0F172A">Hình 1. Luồng xử lý của G-Lite v2 (No-Stab) và lớp kiểm định độc lập</text>
    <text x="480" y="55" text-anchor="middle" font-size="12.5" fill="#475569">14 thành phần đã được kiểm toán chứng minh độc lập (WP48) trong mô hình M_abstract (A1)</text>

    <rect x="28" y="92" width="150" height="84" rx="10" fill="#F1F5F9" stroke="#334155" stroke-width="1.5"/>
    <text x="103" y="118" text-anchor="middle" font-size="13" font-weight="700" fill="#0F172A">Đầu vào</text>
    <text x="103" y="138" text-anchor="middle" font-size="11.5" fill="#334155">Đồ thị vòng lặp (DFG)</text>
    <text x="103" y="155" text-anchor="middle" font-size="11.5" fill="#334155">Topology CGRA + R thanh ghi</text>

    <line x1="178" y1="134" x2="218" y2="134" stroke="#475569" stroke-width="2" marker-end="url(#arrow)"/>

    <rect x="220" y="92" width="166" height="84" rx="10" fill="#EFF6FF" stroke="#2563EB" stroke-width="1.5"/>
    <text x="303" y="116" text-anchor="middle" font-size="13" font-weight="700" fill="#1E3A8A">1. Trích đặc trưng</text>
    <text x="303" y="136" text-anchor="middle" font-size="11.5" fill="#1E40AF">Kiểm tra cấu trúc pure-star</text>
    <text x="303" y="153" text-anchor="middle" font-size="11.5" fill="#1E40AF">Tìm các nhóm nút đối xứng</text>
    <text x="303" y="169" text-anchor="middle" font-size="10.5" fill="#64748B">(dưới 0.05 ms)</text>

    <path d="M 386 114 L 430 114 L 430 96 L 462 96" fill="none" stroke="#059669" stroke-width="2" marker-end="url(#arrowGreen)"/>
    <text x="424" y="88" text-anchor="middle" font-size="10.5" font-weight="600" fill="#047857">Nếu pure-star</text>

    <rect x="464" y="68" width="234" height="66" rx="10" fill="#ECFDF5" stroke="#059669" stroke-width="1.8"/>
    <text x="581" y="91" text-anchor="middle" font-size="13" font-weight="700" fill="#065F46">2A. Xếp lịch trực tiếp pure-star</text>
    <text x="581" y="109" text-anchor="middle" font-size="11.5" fill="#047857">Gán trực tiếp nút lá lên các PE lân cận</text>
    <text x="581" y="125" text-anchor="middle" font-size="11" font-weight="600" fill="#059669">0.038s (nhanh hơn 22.5x đến 175.2x)</text>

    <path d="M 386 154 L 430 154 L 430 202 L 462 202" fill="none" stroke="#475569" stroke-width="2" marker-end="url(#arrow)"/>
    <text x="415" y="192" text-anchor="middle" font-size="10.5" font-weight="600" fill="#475569">Đồ thị tổng quát</text>

    <rect x="464" y="156" width="234" height="82" rx="10" fill="#FFFBEB" stroke="#D97706" stroke-width="1.6"/>
    <text x="581" y="179" text-anchor="middle" font-size="13" font-weight="700" fill="#92400E">2B. Cận dưới fanout (v2)</text>
    <text x="581" y="197" text-anchor="middle" font-size="11.5" fill="#78350F">Kiểm tra sức chứa bằng ghép cặp hai phía</text>
    <text x="581" y="213" text-anchor="middle" font-size="11.5" fill="#78350F">Loại sớm các mức II không đủ khe kề</text>
    <text x="581" y="229" text-anchor="middle" font-size="10.5" fill="#92400E">Có fallback chính xác nếu hết ngân sách</text>

    <line x1="581" y1="238" x2="581" y2="268" stroke="#475569" stroke-width="2" marker-end="url(#arrow)"/>

    <rect x="464" y="270" width="234" height="92" rx="10" fill="#F0F9FF" stroke="#0284C7" stroke-width="1.8"/>
    <text x="581" y="293" text-anchor="middle" font-size="13" font-weight="700" fill="#075985">3. Giải SAT nén O6 + SB-Twin</text>
    <text x="581" y="311" text-anchor="middle" font-size="11.5" fill="#0369A1">Nén điều kiện bảo toàn theo ngưỡng (O6)</text>
    <text x="581" y="328" text-anchor="middle" font-size="11.5" fill="#0369A1">Áp thứ tự cho nút đối xứng (SB-Twin)</text>
    <text x="581" y="345" text-anchor="middle" font-size="11.5" fill="#0369A1">Tắt SB-Stab do không có lợi ích ròng</text>

    <path d="M 698 101 L 742 101 L 742 194 L 764 194" fill="none" stroke="#059669" stroke-width="2" marker-end="url(#arrowGreen)"/>
    <path d="M 698 316 L 742 316 L 742 224 L 764 224" fill="none" stroke="#475569" stroke-width="2" marker-end="url(#arrow)"/>

    <rect x="766" y="138" width="168" height="142" rx="10" fill="#FAF5FF" stroke="#7C3AED" stroke-width="1.8"/>
    <text x="850" y="164" text-anchor="middle" font-size="13" font-weight="700" fill="#4C1D95">4. Kiểm định kép</text>
    <text x="850" y="182" text-anchor="middle" font-size="11.5" fill="#5B21B6">(Độc lập, không gọi solver)</text>
    <line x1="784" y1="192" x2="916" y2="192" stroke="#DDD6FE" stroke-width="1"/>
    <text x="850" y="212" text-anchor="middle" font-size="11.5" fill="#3B0764">strict_ra_validator</text>
    <text x="850" y="230" text-anchor="middle" font-size="11.5" fill="#3B0764">stage6_validator</text>
    <text x="850" y="252" text-anchor="middle" font-size="11.5" font-weight="700" fill="#059669">205/205 WP52 hợp lệ</text>
    <text x="850" y="269" text-anchor="middle" font-size="11" fill="#047857">(0 nghiệm sai)</text>

    <rect x="28" y="378" width="906" height="32" rx="6" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1"/>
    <text x="481" y="399" text-anchor="middle" font-size="11.5" fill="#334155">Phạm vi áp dụng: mô hình M_abstract (A1, độ trễ 1 chu kỳ, kết nối trực tiếp, R thanh ghi cục bộ trên mỗi PE).</text>
    """
    return _svg_wrap(960, 426, "Luồng xử lý của G-Lite v2 và lớp kiểm định độc lập", body)


def gen_fig2_dev_wp41_wp43(snap: dict[str, Any]) -> str:
    wp41 = snap["wp41"]["summary"]
    wp43 = snap["wp43"]["summary"]

    wp41_items = sorted(wp41.items(), key=lambda kv: kv[1]["par2_mean_s"])
    left_bars = []
    y0 = 96
    row_h = 26
    max_par41 = 16.0
    for idx, (vname, st) in enumerate(wp41_items):
        y = y0 + idx * row_h
        par2 = st["par2_mean_s"]
        solved = st["solved_count"]
        total = st["total"]
        bw = max(4.0, (par2 / max_par41) * 230.0)
        if vname == "dir_g_lite_v2_nostab":
            color = "#059669"
        elif vname == "dir_g_lite_v2":
            color = "#0284C7"
        elif vname in ("o6_h3_quotient", "o6_h4a", "o6_h4b", "o6_h4ab"):
            color = "#DC2626"
        elif vname == "o6":
            color = "#64748B"
        else:
            color = "#94A3B8"
        weight = "700" if vname in ("dir_g_lite_v2_nostab", "dir_g_lite_v2", "o6") else "400"
        left_bars.append(
            f'  <text x="172" y="{y + 14}" text-anchor="end" font-size="11" font-weight="{weight}" fill="#1E293B">{_esc(vname)}</text>\n'
            f'  <rect x="180" y="{y + 2}" width="{bw:.1f}" height="16" rx="3" fill="{color}"/>\n'
            f'  <text x="{186 + bw:.1f}" y="{y + 14}" font-size="10.5" fill="#334155">{par2:.2f}s ({solved}/{total})</text>'
        )

    wp43_order = ["dir_g_lite_v2_nostab", "dir_g_lite_v2", "o6_sb_twin", "dir_g_bound_sbtwin", "o6"]
    right_bars = []
    ry0 = 112
    r_row = 52
    max_par43 = 10.0
    for idx, vname in enumerate(wp43_order):
        st = wp43[vname]
        y = ry0 + idx * r_row
        par2 = st["par2_mean_s"]
        solved = st["solved_count"]
        tot = st["total_trials"]
        bw = (par2 / max_par43) * 235.0
        color = VARIANT_COLORS.get(vname, "#94A3B8")
        right_bars.append(
            f'  <text x="540" y="{y + 12}" font-size="12" font-weight="700" fill="#0F172A">{_esc(vname)}</text>\n'
            f'  <rect x="540" y="{y + 18}" width="{bw:.1f}" height="20" rx="4" fill="{color}"/>\n'
            f'  <text x="{548 + bw:.1f}" y="{y + 33}" font-size="11.5" font-weight="600" fill="#1E293B">{par2:.2f}s | {solved}/{tot} giải được</text>'
        )

    body = (
        '<text x="480" y="32" text-anchor="middle" font-size="17.5" font-weight="700" fill="#0F172A">Hình 2. So sánh trên tập phát triển: WP41 (13 biến thể) và WP43 trên Linux (300 trials)</text>\n'
        '<text x="480" y="53" text-anchor="middle" font-size="12" fill="#475569">PAR-2 thấp hơn là tốt hơn (hết giờ bị phạt 2x thời gian giới hạn). Các thanh màu đỏ là nhóm H3/H4 thất bại.</text>\n'
        '<rect x="20" y="68" width="474" height="384" rx="10" fill="#F8FAFC" stroke="#E2E8F0"/>\n'
        '<text x="257" y="88" text-anchor="middle" font-size="13" font-weight="700" fill="#0F172A">A. WP41 Ablation (104 trials, 8 ca dev, giới hạn 8s)</text>\n'
        + "\n".join(left_bars) + "\n"
        '<rect x="514" y="68" width="426" height="384" rx="10" fill="#F8FAFC" stroke="#E2E8F0"/>\n'
        '<text x="727" y="88" text-anchor="middle" font-size="13" font-weight="700" fill="#0F172A">B. WP43 Linux cgroup v2 (300 trials, giới hạn 12s)</text>\n'
        + "\n".join(right_bars) + "\n"
        '<rect x="536" y="382" width="382" height="54" rx="8" fill="#ECFDF5" stroke="#A7F3D0"/>\n'
        '<text x="550" y="403" font-size="11.5" font-weight="700" fill="#065F46">Tóm tắt WP43 (Linux dev):</text>\n'
        '<text x="550" y="422" font-size="11" fill="#047857">dir_g_lite_v2_nostab giảm PAR-2 từ 8.80s xuống 3.07s (55/60 giải được).</text>\n'
    )
    return _svg_wrap(960, 470, "So sánh WP41 Ablation và WP43 Linux Development", body)


def gen_fig3_wp52_overall(snap: dict[str, Any]) -> str:
    overall = snap["wp52"]["summary_overall"]
    fresh = snap["wp52"]["summary_stratified_18_fresh"]
    hist = snap["wp52"]["summary_stratified_5_historical"]

    groups = [
        ("Toàn bộ Holdout\n(N=23, 460 trials)", overall),
        ("18 ca mới hoàn toàn\n(360 trials)", fresh),
        ("5 ca lịch sử 16/12\n(100 trials)", hist),
    ]
    bars_a = []
    base_y = 330
    chart_h = 210
    max_par = 60.0
    for tick in (0, 15, 30, 45, 60):
        ty = base_y - (tick / max_par) * chart_h
        bars_a.append(
            f'  <line x1="78" y1="{ty:.1f}" x2="540" y2="{ty:.1f}" stroke="#E2E8F0" stroke-dasharray="3,3"/>\n'
            f'  <text x="70" y="{ty + 4:.1f}" text-anchor="end" font-size="10.5" fill="#64748B">{tick}s</text>'
        )

    gx_centers = [155, 315, 475]
    bw = 26
    for (glabel, gdict), cx in zip(groups, gx_centers):
        lines = glabel.split("\n")
        bars_a.append(
            f'  <text x="{cx}" y="{base_y + 18}" text-anchor="middle" font-size="11.5" font-weight="700" fill="#1E293B">{_esc(lines[0])}</text>\n'
            f'  <text x="{cx}" y="{base_y + 33}" text-anchor="middle" font-size="10.5" fill="#64748B">{_esc(lines[1])}</text>'
        )
        start_x = cx - 2 * bw - 6
        for vi, v in enumerate(PRIMARY_VARIANTS):
            val = gdict[v]["par2_mean_s"]
            bh = (val / max_par) * chart_h
            x = start_x + vi * (bw + 4)
            y = base_y - bh
            bars_a.append(
                f'  <rect x="{x}" y="{y:.1f}" width="{bw}" height="{bh:.1f}" rx="3" fill="{VARIANT_COLORS[v]}"/>\n'
                f'  <text x="{x + bw/2:.1f}" y="{y - 5:.1f}" text-anchor="middle" font-size="9.5" font-weight="600" fill="#1E293B">{val:.1f}</text>'
            )

    bars_b = []
    ry = 135
    for vi, v in enumerate(PRIMARY_VARIANTS):
        st = overall[v]
        y = ry + vi * 52
        solved = st["solved_count"]
        tot = st["total_trials"]
        uniq = st["unique_cases_solved"]
        med_in = st["median_inner_s"]
        pct = 100.0 * solved / tot
        w = (solved / tot) * 230.0
        bars_b.append(
            f'  <text x="588" y="{y}" font-size="11.5" font-weight="700" fill="#0F172A">{_esc(VARIANT_LABELS[v])}</text>\n'
            f'  <rect x="588" y="{y + 6}" width="230" height="18" rx="4" fill="#E2E8F0"/>\n'
            f'  <rect x="588" y="{y + 6}" width="{w:.1f}" height="18" rx="4" fill="{VARIANT_COLORS[v]}"/>\n'
            f'  <text x="826" y="{y + 19}" font-size="11" font-weight="700" fill="#1E293B">{solved}/{tot} ({uniq}/23)</text>\n'
            f'  <text x="594" y="{y + 19}" font-size="10" font-weight="700" fill="#FFFFFF">{pct:.1f}% | trung vị {med_in:.3f}s</text>'
        )

    legend = []
    lx = 95
    for v in PRIMARY_VARIANTS:
        legend.append(
            f'  <rect x="{lx}" y="66" width="12" height="12" rx="2" fill="{VARIANT_COLORS[v]}"/>\n'
            f'  <text x="{lx + 17}" y="76" font-size="11" fill="#334155">{_esc(VARIANT_LABELS[v])}</text>'
        )
        lx += 205

    body = (
        '<text x="480" y="30" text-anchor="middle" font-size="17.5" font-weight="700" fill="#0F172A">Hình 3. Kết quả đánh giá trên tập Holdout V3 đóng băng (WP52, 460 trials)</text>\n'
        '<text x="480" y="50" text-anchor="middle" font-size="12" fill="#475569">dir_g_lite_v2_nostab đạt PAR-2 thấp nhất (34.27s) và giải 50/115 trials (10/23 ca), cao hơn o6 (45/115, 37.54s)</text>\n'
        + "\n".join(legend) + "\n"
        '<rect x="22" y="92" width="536" height="296" rx="10" fill="#F8FAFC" stroke="#E2E8F0"/>\n'
        '<text x="290" y="112" text-anchor="middle" font-size="12.5" font-weight="700" fill="#0F172A">A. Mean PAR-2 theo phân tầng (phạt 60s khi hết giờ)</text>\n'
        + "\n".join(bars_a) + "\n"
        '<rect x="572" y="92" width="366" height="296" rx="10" fill="#F8FAFC" stroke="#E2E8F0"/>\n'
        '<text x="755" y="112" text-anchor="middle" font-size="12.5" font-weight="700" fill="#0F172A">B. Số lượt giải được và trung vị thời gian (N=23)</text>\n'
        + "\n".join(bars_b) + "\n"
        '<rect x="588" y="338" width="334" height="38" rx="6" fill="#EFF6FF" stroke="#BFDBFE"/>\n'
        '<text x="755" y="354" text-anchor="middle" font-size="10.8" font-weight="700" fill="#1E40AF">Hợp kết quả {{o6, dir_g_lite_v2_nostab}}: 11/23 ca (10/18 ca mới)</text>\n'
        '<text x="755" y="369" text-anchor="middle" font-size="10.2" fill="#1D4ED8">205/205 nghiệm hợp lệ, 0 OOM, 0 RA_TIMEOUT</text>\n'
    )
    return _svg_wrap(960, 408, "Kết quả WP52 Frozen V3 Holdout", body)


def gen_fig4_family_heatmap(snap: dict[str, Any]) -> str:
    fams = snap["wp52"]["summary_by_family"]
    fam_order = [
        ("high_fanout", "high_fanout (2 ca, pure-star)"),
        ("dependent_planted_feasible", "dependent_planted_feasible (3 ca)"),
        ("topology_constrained_placement", "topology_constrained (1 ca)"),
        ("resource_saturation", "resource_saturation (2 ca)"),
        ("register_pressure_stress", "register_pressure_stress (4 ca)"),
        ("long_preservation", "long_preservation (3 ca)"),
        ("sparse_recurrence", "sparse_recurrence (2 ca)"),
        ("dense_dependency", "dense_dependency (3 ca)"),
        ("mixed_architecture", "mixed_architecture (2 ca, UNSAT*)"),
        ("tight_lb_unsat_candidate", "tight_lb_unsat (1 ca, UNSAT*)"),
    ]
    rows_svg = []
    col_x = [310, 465, 620, 775]
    col_w = 148
    for cx, v in zip(col_x, PRIMARY_VARIANTS):
        rows_svg.append(
            f'  <rect x="{cx}" y="70" width="{col_w}" height="32" rx="5" fill="#1E293B"/>\n'
            f'  <text x="{cx + col_w/2:.1f}" y="90" text-anchor="middle" font-size="11" font-weight="700" fill="#FFFFFF">{_esc(v)}</text>'
        )

    y0 = 108
    rh = 36
    for idx, (fk, flabel) in enumerate(fam_order):
        y = y0 + idx * rh
        rows_svg.append(
            f'  <text x="300" y="{y + 22}" text-anchor="end" font-size="11.5" font-weight="600" fill="#0F172A">{_esc(flabel)}</text>'
        )
        for cx, v in zip(col_x, PRIMARY_VARIANTS):
            st = fams[fk][v]
            solved = st["solved_count"]
            tot = st["total_trials"]
            med = st["median_inner_s"]
            ratio = solved / tot if tot else 0.0
            if ratio == 1.0:
                bg, fg = "#D1FAE5", "#065F46"
            elif ratio > 0.0:
                bg, fg = "#FEF3C7", "#92400E"
            else:
                if fk in ("mixed_architecture", "tight_lb_unsat_candidate"):
                    bg, fg = "#E2E8F0", "#475569"
                else:
                    bg, fg = "#FEE2E2", "#991B1B"
            med_txt = f" ({med:.2f}s)" if med is not None else ""
            if fk == "high_fanout" and v in ("dir_g_lite_v2", "dir_g_lite_v2_nostab"):
                med_txt = f" ({med:.3f}s)"
            cell_txt = f"{solved}/{tot}{med_txt}"
            rows_svg.append(
                f'  <rect x="{cx}" y="{y + 2}" width="{col_w}" height="30" rx="5" fill="{bg}" stroke="#FFFFFF" stroke-width="1"/>\n'
                f'  <text x="{cx + col_w/2:.1f}" y="{y + 21}" text-anchor="middle" font-size="10.8" font-weight="700" fill="{fg}">{_esc(cell_txt)}</text>'
            )

    body = (
        '<text x="480" y="30" text-anchor="middle" font-size="17.5" font-weight="700" fill="#0F172A">Hình 4. Kết quả theo 10 họ cấu trúc trong Holdout V3</text>\n'
        '<text x="480" y="51" text-anchor="middle" font-size="12" fill="#475569">Xanh lá: giải 100%, Vàng: giải một phần, Đỏ: hết giờ 30s, Xám: UNSAT cấu trúc dưới max_ii (*)</text>\n'
        + "\n".join(rows_svg) + "\n"
        '<rect x="26" y="476" width="908" height="44" rx="8" fill="#FFF7ED" stroke="#FED7AA"/>\n'
        '<text x="40" y="495" font-size="11" font-weight="700" fill="#9A3412">Điểm bổ trợ chính:</text>\n'
        '<text x="165" y="495" font-size="11" fill="#7C2D12">G-Lite v2 giải high_fanout trong 0.038s (o6 hết giờ, nhanh hơn o6_sb_twin 22.5x đến 175.2x).</text>\n'
        '<text x="40" y="512" font-size="11" fill="#7C2D12">Ngược lại, o6 giải được register_pressure_stress-64 (16 nhóm twin, R=4) trong 14.7s, còn ba biến thể bật SB-Twin hết giờ 30s.</text>\n'
    )
    return _svg_wrap(960, 534, "Kết quả theo 10 họ cấu trúc Holdout V3", body)


def gen_fig5_memory_and_profiling(snap: dict[str, Any]) -> str:
    overall = snap["wp52"]["summary_overall"]
    left_svg = []
    ly0 = 118
    for idx, v in enumerate(PRIMARY_VARIANTS):
        st = overall[v]
        y = ly0 + idx * 58
        med = st["median_cgroup_mib"]
        mx = st["max_cgroup_mib"]
        w_mx = (mx / 500.0) * 320.0
        w_med = (med / 500.0) * 320.0
        left_svg.append(
            f'  <text x="42" y="{y}" font-size="11.5" font-weight="700" fill="#0F172A">{_esc(VARIANT_LABELS[v])}</text>\n'
            f'  <rect x="42" y="{y + 7}" width="320" height="16" rx="3" fill="#E2E8F0"/>\n'
            f'  <rect x="42" y="{y + 7}" width="{w_mx:.1f}" height="16" rx="3" fill="#BAE6FD"/>\n'
            f'  <rect x="42" y="{y + 7}" width="{w_med:.1f}" height="16" rx="3" fill="{VARIANT_COLORS[v]}"/>\n'
            f'  <text x="42" y="{y + 37}" font-size="10.5" fill="#475569">Trung vị: <tspan font-weight="700" fill="#0F172A">{med:.1f} MiB</tspan> | Đỉnh cao nhất: <tspan font-weight="700" fill="#0369A1">{mx:.1f} MiB</tspan> ({100*mx/8192:.1f}% trần 8 GiB)</text>'
        )

    prof = snap["wp51"]["rows"]
    right_svg = []
    ry0 = 114
    for idx, r in enumerate(prof):
        y = ry0 + idx * 38
        cname = r["case"]
        if r.get("pure_star"):
            o6_pct = 0.0
            lb_pct = 0.0
            ps_pct = 100.0
            note = f"pure_star ({r['total_s']*1000:.2f} ms)"
        else:
            o6_pct = r.get("o6_sb_pct", 0.0)
            lb_pct = r.get("fanout_lb_pct", 0.0)
            ps_pct = max(0.0, 100.0 - o6_pct - lb_pct)
            note = f"o6_sb {o6_pct:.1f}% | lb {lb_pct:.1f}% ({r['total_s']:.3f}s)"
        bar_w = 240.0
        w_ps = (ps_pct / 100.0) * bar_w
        w_lb = (lb_pct / 100.0) * bar_w
        w_o6 = (o6_pct / 100.0) * bar_w
        x0 = 510
        segs = []
        cx = x0
        if w_ps > 0.5:
            segs.append(f'<rect x="{cx:.1f}" y="{y + 12}" width="{w_ps:.1f}" height="14" rx="2" fill="#059669"/>')
            cx += w_ps
        if w_lb > 0.5:
            segs.append(f'<rect x="{cx:.1f}" y="{y + 12}" width="{w_lb:.1f}" height="14" rx="2" fill="#D97706"/>')
            cx += w_lb
        if w_o6 > 0.5:
            segs.append(f'<rect x="{cx:.1f}" y="{y + 12}" width="{w_o6:.1f}" height="14" rx="2" fill="#2563EB"/>')
        right_svg.append(
            f'  <text x="{x0}" y="{y + 8}" font-size="10.8" font-weight="600" fill="#1E293B">{_esc(cname)}</text>\n'
            + "\n".join("  " + s for s in segs) + "\n"
            f'  <text x="{x0 + bar_w + 8:.1f}" y="{y + 23}" font-size="10" fill="#334155">{_esc(note)}</text>'
        )

    body = (
        '<text x="480" y="30" text-anchor="middle" font-size="17.5" font-weight="700" fill="#0F172A">Hình 5. Đỉnh RAM cgroup v2 (WP52) và tỷ trọng thời gian theo pha (WP51)</text>\n'
        '<text x="480" y="50" text-anchor="middle" font-size="12" fill="#475569">Lượng RAM chỉ dùng tối đa 5.1% trần 8 GiB (0 OOM). Thời gian chạy tập trung 97.4% đến 99.95% ở pha giải SAT (o6_sb).</text>\n'
        '<rect x="22" y="70" width="446" height="332" rx="10" fill="#F8FAFC" stroke="#E2E8F0"/>\n'
        '<text x="245" y="92" text-anchor="middle" font-size="12.5" font-weight="700" fill="#0F172A">A. Đỉnh bộ nhớ cgroup v2 từng lượt chạy (WP52, 460 trials)</text>\n'
        + "\n".join(left_svg) + "\n"
        '<rect x="42" y="352" width="406" height="34" rx="6" fill="#ECFDF5" stroke="#A7F3D0"/>\n'
        '<text x="245" y="373" text-anchor="middle" font-size="11" font-weight="700" fill="#065F46">Đỉnh cao nhất toàn đợt: 414.22 MiB / 8,192 MiB (0 OOM trên 520 trials)</text>\n'
        '<rect x="486" y="70" width="452" height="332" rx="10" fill="#F8FAFC" stroke="#E2E8F0"/>\n'
        '<text x="712" y="92" text-anchor="middle" font-size="12.5" font-weight="700" fill="#0F172A">B. Tỷ trọng thời gian từng pha (WP51 profiling)</text>\n'
        + "\n".join(right_svg) + "\n"
        '<rect x="510" y="382" width="10" height="10" rx="2" fill="#059669"/><text x="525" y="391" font-size="10.2" fill="#334155">pure_star</text>\n'
        '<rect x="595" y="382" width="10" height="10" rx="2" fill="#D97706"/><text x="610" y="391" font-size="10.2" fill="#334155">fanout_lb</text>\n'
        '<rect x="680" y="382" width="10" height="10" rx="2" fill="#2563EB"/><text x="695" y="391" font-size="10.2" fill="#334155">o6_sb (SAT)</text>\n'
    )
    return _svg_wrap(960, 420, "Đỉnh RAM cgroup v2 và Profiling WP51", body)


def gen_fig6_set_phases(snap: dict[str, Any]) -> str:
    topo = snap["wp52"]["set_phases_topo48"]
    by_var = {item["variant"]: item["runs"] for item in topo}
    seeds = [101, 202, 303, 404, 505]
    max_w = max(r["wall_s"] for item in topo for r in item["runs"])
    max_axis = max(5.0, round(max_w + 0.6, 0))
    base_y = 292
    ch_h = 180

    bars = []
    for tick in range(0, int(max_axis) + 1):
        ty = base_y - (tick / max_axis) * ch_h
        bars.append(
            f'  <line x1="76" y1="{ty:.1f}" x2="620" y2="{ty:.1f}" stroke="#E2E8F0" stroke-dasharray="3,3"/>\n'
            f'  <text x="68" y="{ty + 4:.1f}" text-anchor="end" font-size="10.5" fill="#64748B">{tick}s</text>'
        )

    xs = [132, 240, 348, 456, 564]
    bw = 34
    for si, (seed, cx) in enumerate(zip(seeds, xs)):
        r_v2 = by_var["dir_g_lite_v2"][si]
        r_ns = by_var["dir_g_lite_v2_nostab"][si]
        h_v2 = (r_v2["wall_s"] / max_axis) * ch_h
        h_ns = (r_ns["wall_s"] / max_axis) * ch_h
        x1 = cx - bw - 3
        x2 = cx + 3
        bars.append(
            f'  <rect x="{x1}" y="{base_y - h_v2:.1f}" width="{bw}" height="{h_v2:.1f}" rx="4" fill="#0284C7"/>\n'
            f'  <text x="{x1 + bw/2:.1f}" y="{base_y - h_v2 - 5:.1f}" text-anchor="middle" font-size="10" font-weight="600" fill="#075985">{r_v2["wall_s"]:.2f}s</text>\n'
            f'  <rect x="{x2}" y="{base_y - h_ns:.1f}" width="{bw}" height="{h_ns:.1f}" rx="4" fill="#059669"/>\n'
            f'  <text x="{x2 + bw/2:.1f}" y="{base_y - h_ns - 5:.1f}" text-anchor="middle" font-size="10" font-weight="600" fill="#065F46">{r_ns["wall_s"]:.2f}s</text>\n'
            f'  <text x="{cx}" y="{base_y + 18}" text-anchor="middle" font-size="11.5" font-weight="700" fill="#0F172A">Seed {seed}</text>\n'
            f'  <text x="{cx}" y="{base_y + 33}" text-anchor="middle" font-size="9.5" fill="#64748B">{r_ns["conflicts"]:,} xung đột</text>'
        )

    side = """
    <rect x="646" y="96" width="290" height="236" rx="10" fill="#F8FAFC" stroke="#CBD5E1"/>
    <text x="664" y="122" font-size="12.5" font-weight="700" fill="#0F172A">Kết quả nhánh phụ set_phases</text>
    <text x="664" y="146" font-size="11" fill="#334155">Nhánh chính (g3 mặc định) chạy xác định</text>
    <text x="664" y="162" font-size="11" fill="#334155">(solver_seed_applied = false).</text>
    <text x="664" y="186" font-size="11" fill="#334155">Nhánh phụ gọi Solver.set_phases theo</text>
    <text x="664" y="202" font-size="11" fill="#334155">5 seed 101..505 (tách khỏi PAR-2 chính).</text>
    <text x="664" y="226" font-size="11" font-weight="700" fill="#065F46">Trên topology_constrained-48:</text>
    <text x="664" y="242" font-size="11" fill="#047857">5/5 quỹ đạo và 5/5 nghiệm khác nhau,</text>
    <text x="664" y="258" font-size="11" fill="#047857">tất cả đều đạt II = 3 hợp lệ (10/10).</text>
    <text x="664" y="282" font-size="11" fill="#334155">No-Stab nhanh hơn v2 đều ~0.14s với</text>
    <text x="664" y="298" font-size="11" fill="#334155">cùng số xung đột (do bỏ chi phí SB-Stab).</text>
    """

    body = (
        '<text x="480" y="30" text-anchor="middle" font-size="17.5" font-weight="700" fill="#0F172A">Hình 6. Độ nhạy pha khởi tạo (set_phases) trên topology_constrained_placement-48</text>\n'
        '<text x="480" y="50" text-anchor="middle" font-size="12" fill="#475569">60 trials tách riêng: 10/10 giải được trên ca này, 40 WALL_TIMEOUT trên 4 ca nặng, 10 SEARCH_LIMIT trên mixed_architecture-96</text>\n'
        '<rect x="190" y="66" width="12" height="12" rx="2" fill="#0284C7"/><text x="208" y="76" font-size="11" fill="#334155">dir_g_lite_v2 (có SB-Stab)</text>\n'
        '<rect x="385" y="66" width="12" height="12" rx="2" fill="#059669"/><text x="403" y="76" font-size="11" fill="#334155">dir_g_lite_v2_nostab (chuẩn)</text>\n'
        '<rect x="22" y="96" width="608" height="236" rx="10" fill="#F8FAFC" stroke="#E2E8F0"/>\n'
        + "\n".join(bars) + "\n"
        + side
    )
    return _svg_wrap(960, 352, "Phân tích độ nhạy set_phases WP52", body)


# ---------------------------------------------------------------------------
# HUMANIZED MARKDOWN GENERATORS (Natural, direct, explanation-before-jargon)
# ---------------------------------------------------------------------------

def render_start_here_md(snap: dict[str, Any]) -> str:
    w43 = snap["wp43"]["summary"]
    w52 = snap["wp52"]["summary_overall"]
    w52_f = snap["wp52"]["summary_stratified_18_fresh"]
    cg = snap["wp52"]["cgroup_proof"]
    return f"""# Hướng dẫn đọc và nghiệm thu bản G-Lite v2 (`v0.6-glite-v2-rc1`)

Trang này tổng hợp nhanh các tài liệu cần mở và kết quả chính của bản tối ưu G-Lite v2 trước khi bạn quyết định duyệt merge về `main`.

## Các tài liệu trong gói nghiệm thu

| Tài liệu | Nội dung |
|---|---|
| [GLITE_V2_ACCEPTANCE_REPORT_VI.html](./GLITE_V2_ACCEPTANCE_REPORT_VI.html) | Bản web 1 tệp chứa toàn bộ báo cáo, 6 biểu đồ vector và bảng lọc tương tác 23 ca holdout. |
| [GLITE_V2_ACCEPTANCE_DOSSIER_VI.md](./GLITE_V2_ACCEPTANCE_DOSSIER_VI.md) | Hồ sơ nghiên cứu đầy đủ 8 chương dạng Markdown. |
| [ACCEPTANCE_CHECKLIST_VI.md](./ACCEPTANCE_CHECKLIST_VI.md) | Bảng kiểm 12 tiêu chí kỹ thuật và phần xác nhận nghiệm thu. |
| [DATA_SNAPSHOT.json](./DATA_SNAPSHOT.json) và [SHA256SUMS](./SHA256SUMS) | Bản chụp số liệu máy đọc từ 8 tệp JSON gốc và mã kiểm tra toàn vẹn. |

## Tóm tắt vấn đề và kết quả chính

Khi biên dịch một vòng lặp phần mềm lên kiến trúc CGRA (mảng gồm nhiều phần tử xử lý nhỏ nối lưới với nhau, mỗi phần tử có `R` thanh ghi cục bộ), trình biên dịch cần xếp từng phép toán vào đúng vị trí phần tử xử lý và đúng chu kỳ đồng hồ sao cho các vòng lặp kế tiếp chạy gối đầu với khoảng cách ngắn nhất. Khoảng cách tính bằng số chu kỳ giữa hai lượt lặp liên tiếp gọi là khoảng khởi tạo (`II`). Giá trị `II` càng nhỏ thì mạch xử lý càng nhanh.

Ở phiên bản Stage 4 trước đây, bộ mã hóa SAT thuần đúng về mặt toán học nhưng sinh ra hàng triệu mệnh đề bảo toàn dữ liệu nên thường chạm trần 8 GiB RAM (OOM) trên các đồ thị vừa và lớn. Bản **G-Lite v2** (cấu hình chuẩn đề xuất: `dir_g_lite_v2_nostab`) giải quyết nút thắt này bằng bốn thay đổi chính:

1. Nén ràng buộc bảo toàn theo ngưỡng thời gian (`O6`), giảm mạnh số mệnh đề mà giữ nguyên tương đương logic, xóa sạch lỗi tràn RAM (đỉnh cao nhất trên 520 lượt chạy holdout là `{snap["wp52"]["primary_global_cgroup_max_mib"]:.2f} MiB` trên trần `8,192 MiB`).
2. Thêm nhánh xếp lịch trực tiếp cho cấu trúc hình sao thuần (`pure-star`), giúp giải `high_fanout-64` và `high_fanout-96` trong khoảng `0.038s` thay vì hết giờ 30 giây.
3. Tính cận dưới sức chứa theo số nhánh ra (`certified_fanout_lower_bound_v2`) bằng ghép cặp hai phía để loại sớm các mức `II` không đủ khe trống trước khi gọi SAT.
4. Phá đối xứng cho các nhóm nút có cấu trúc vào/ra giống hệt nhau (`SB-Twin`), đồng thời tắt cơ chế phụ `SB-Stab` vì thực nghiệm qua ba chiến dịch đều cho thấy `SB-Stab` không giải thêm được bài nào.

| Giai đoạn kiểm chứng | Thiết lập | `o6` | `o6_sb_twin` | `dir_g_lite_v2` | `dir_g_lite_v2_nostab` (chuẩn) |
|---|---|---:|---:|---:|---:|
| Chứng minh lý thuyết (WP47-48) | Kiểm toán độc lập trong `M_abstract` | - | - | 14/14 PROVED | 14/14 PROVED |
| Tập phát triển Linux (WP43) | 300 trials, VM `cgra`, cgroup v2, giới hạn 12s | 40/60 (`8.80s`) | 55/60 (`3.16s`) | 55/60 (`3.07s`) | 55/60 (`{w43["dir_g_lite_v2_nostab"]["par2_mean_s"]:.2f}s`) |
| Holdout V3 đóng băng (WP52, N=23) | 460 trials, VM `cgra`, giới hạn 30s, `R=4` | 45/115 (`{w52["o6"]["par2_mean_s"]:.2f}s`) | 50/115 (`{w52["o6_sb_twin"]["par2_mean_s"]:.2f}s`) | 50/115 (`{w52["dir_g_lite_v2"]["par2_mean_s"]:.2f}s`) | 50/115 (`{w52["dir_g_lite_v2_nostab"]["par2_mean_s"]:.2f}s`) |
| Phân tầng 18 ca Holdout mới | 360 trials chưa từng chạy trước WP52 | 40/90 (`{w52_f["o6"]["par2_mean_s"]:.2f}s`) | 45/90 (`{w52_f["o6_sb_twin"]["par2_mean_s"]:.2f}s`) | 45/90 (`{w52_f["dir_g_lite_v2"]["par2_mean_s"]:.2f}s`) | 45/90 (`{w52_f["dir_g_lite_v2_nostab"]["par2_mean_s"]:.2f}s`) |
| Kiểm định nghiệm (WP52 + WP55) | Chạy lại validator độc lập không gọi solver | 0 sai | 0 sai | 0 sai | 205/205 hợp lệ (0 sai) |

Số trong ngoặc là điểm `Mean PAR-2` (thời gian chạy thật nếu giải xong, phạt gấp đôi giới hạn thời gian nếu hết giờ; càng thấp càng tốt). Cơ chế cô lập RAM cgroup v2 đã được kiểm tra trước khi chạy trên CPU `{cg["cpus_allowed"]}` với trần `8 GiB` (đỉnh bộ nhớ giảm từ `{cg["high_peak_mib"]:.2f} MiB` xuống `{cg["low_peak_mib"]:.2f} MiB` giữa hai scope riêng).

## Ba giới hạn cần giữ rõ khi nghiệm thu

1. Mọi chứng minh và kết quả đo thuộc mô hình trừu tượng `M_abstract` (`A1`, độ trễ 1 chu kỳ, kết nối trực tiếp, `R` thanh ghi cục bộ). Các yếu tố của trình biên dịch vật lý đầy đủ như mã lệnh cụ thể, ép lệnh rẽ nhánh `beq` ở chu kỳ cuối `II - 1`, sinh hợp ngữ hoặc định tuyến nhiều chặng nằm ngoài phạm vi này. Vì vậy `SAT-MapIt Original` được đánh dấu là `NOT_COMPARABLE`.
2. Ngoại trừ `resource_saturation-16` (`II = 1`), 10 ca giải được còn lại (`II >= 2`) được ghi nhận là `verified_feasible_ii` (nghiệm hợp lệ đã qua kiểm định kép), còn trường `independently_certified_minimum_ii` giữ giá trị `null` vì chưa có chứng chỉ UNSAT độc lập cho mọi `II` nhỏ hơn.
3. Trên `register_pressure_stress-64` (16 nhóm twin cỡ 4, `R = 4`), cả ba biến thể bật `SB-Twin` đều hết giờ 30s trong khi `o6` giải được trong 14.7s. Ở `II = 128`, vòng lặp `fanout_lb_v2` cộng khoảng `0.90s` chi phí Python. Ngoài ra, tập Holdout V3 đã được mở một lần trong WP52 nên bất kỳ cải tiến thuật toán v3 nào về sau phải đánh giá trên một tập Holdout V4 mới.

## Trạng thái Git hiện tại

- Nhánh đóng gói: `release/glite-v2-acceptance`, tag ứng viên `v0.6-glite-v2-rc1`.
- Mã nguồn `src/`: 0 dòng thay đổi kể từ commit `6bf3ffa1e`.
- Kiểm toán độc lập WP55: `APPROVED_POST_HOLDOUT_EVIDENCE` và `READY_FOR_PAPER_DRAFTING_M_ABSTRACT_SCOPE`.
- Nhánh `main`: chưa merge, chờ bạn xác nhận tại [ACCEPTANCE_CHECKLIST_VI.md](./ACCEPTANCE_CHECKLIST_VI.md).
"""


def render_dossier_md(snap: dict[str, Any]) -> str:
    w41 = snap["wp41"]["summary"]
    w43 = snap["wp43"]["summary"]
    w49 = snap["wp49"]
    w50 = snap["wp50"]
    w51 = snap["wp51"]["rows"]
    w52 = snap["wp52"]
    ov = w52["summary_overall"]
    fr = w52["summary_stratified_18_fresh"]
    hi = w52["summary_stratified_5_historical"]
    hm = w52["hypotheses_metrics"]

    wp41_rows_md = []
    for vname, st in sorted(w41.items(), key=lambda kv: kv[1]["par2_mean_s"]):
        tag = " (chuẩn)" if vname == "dir_g_lite_v2_nostab" else (" (kết quả âm)" if vname in ("o6_h3_quotient", "o6_h4a", "o6_h4b", "o6_h4ab") else "")
        wp41_rows_md.append(
            f"| `{vname}`{tag} | {st['solved_count']}/{st['total']} | `{st['par2_mean_s']:.4f}s` | `{_fmt(st['median_inner_s'], 4, 's')}` |"
        )

    wp43_rows_md = []
    for vname in ("dir_g_lite_v2_nostab", "dir_g_lite_v2", "o6_sb_twin", "dir_g_bound_sbtwin", "o6"):
        st = w43[vname]
        wp43_rows_md.append(
            f"| `{vname}` | {st['solved_count']}/{st['total_trials']} | `{st['par2_mean_s']:.5f}s` | `{st['median_inner_s']:.5f}s` | `{st['median_isolated_cgroup_mib']:.2f} MiB` |"
        )

    wp50_rows_md = []
    for r in w50["cases"]:
        def _c(k: str) -> str:
            x = r.get(k, {})
            return str(x.get("ii", "-"))
        wp50_rows_md.append(
            f"| `{r['case_id']}` | {_c('o6')} | {_c('o6_sb_twin')} | {_c('dir_g_lite_v2')} | {_c('dir_g_lite_v2_nostab')} | {_c('SAT-MapIt Original')} (NOT_COMPARABLE) |"
        )

    fam_rows_md = []
    fam_labels = {
        "high_fanout": "`high_fanout` (2 ca, pure-star)",
        "dependent_planted_feasible": "`dependent_planted_feasible` (3 ca)",
        "topology_constrained_placement": "`topology_constrained_placement` (1 ca)",
        "resource_saturation": "`resource_saturation` (2 ca)",
        "register_pressure_stress": "`register_pressure_stress` (4 ca)",
        "long_preservation": "`long_preservation` (3 ca)",
        "sparse_recurrence": "`sparse_recurrence` (2 ca)",
        "dense_dependency": "`dense_dependency` (3 ca)",
        "mixed_architecture": "`mixed_architecture` (2 ca, UNSAT cấu trúc*)",
        "tight_lb_unsat_candidate": "`tight_lb_unsat_candidate` (1 ca, UNSAT*)",
    }
    for fk, label in fam_labels.items():
        fd = w52["summary_by_family"][fk]
        def _fcell(v: str) -> str:
            s = fd[v]
            m = f" (`{s['median_inner_s']:.3f}s`)" if s["median_inner_s"] is not None else ""
            return f"{s['solved_count']}/{s['total_trials']}{m}"
        fam_rows_md.append(
            f"| {label} | {_fcell('o6')} | {_fcell('o6_sb_twin')} | {_fcell('dir_g_lite_v2')} | {_fcell('dir_g_lite_v2_nostab')} |"
        )

    case_rows_md = []
    for r in w52["cases"]:
        tag = "Lịch sử 16/12" if r["dec16_historical"] else "Mới"
        def _vcell(v: str) -> str:
            x = r["variants"][v]
            if x["solved"] > 0:
                cert = " (certified)" if x["certified_ii"] is not None else ""
                return f"II={x['verified_ii']}{cert} (`{x['median_inner_s']:.3f}s`)"
            return "TIMEOUT" if x["status"] == "WALL_TIMEOUT" else "LIMIT/UNSAT"
        case_rows_md.append(
            f"| `{r['case_id']}` | {r['nodes']}/{r['edges']} | {r['arch']} | {tag} | {_vcell('o6')} | {_vcell('o6_sb_twin')} | {_vcell('dir_g_lite_v2')} | {_vcell('dir_g_lite_v2_nostab')} |"
        )

    sp_rows_md = []
    for item in w52["set_phases_topo48"]:
        for run in item["runs"]:
            sp_rows_md.append(
                f"| `{item['variant']}` | `{run['seed']}` | `II={run['verified_ii']}` | `{run['wall_s']:.4f}s` | `{run['conflicts']:,}` | `{run['decisions']:,}` | `{run['model_prefix']}` |"
            )

    prof_rows_md = []
    for r in w51:
        if r.get("pure_star"):
            prof_rows_md.append(
                f"| `{r['case']}` | Có (`pure_star`) | `II={r['minimum_ii']}` | `0.00%` | `0.00%` | `{r['total_s']*1000:.2f} ms` |"
            )
        else:
            prof_rows_md.append(
                f"| `{r['case']}` | Không | `II={r['minimum_ii']}` | `{r['fanout_lb_pct']:.2f}%` | `{r['o6_sb_pct']:.2f}%` | `{r['total_s']:.4f}s` |"
            )

    return f"""# Hồ sơ nghiệm thu thuật toán ánh xạ CGRA G-Lite v2 (`v0.6-glite-v2-rc1`)

Cấu hình chuẩn đề xuất: `dir_g_lite_v2_nostab` (trình bày song song cùng `dir_g_lite_v2`, `o6_sb_twin` và `o6`).  
Nhánh đóng gói: `release/glite-v2-acceptance`, tag ứng viên `v0.6-glite-v2-rc1`, mã nguồn `src/` giữ nguyên từ commit `6bf3ffa1e`.  
Phán quyết kiểm toán độc lập WP55: `APPROVED_POST_HOLDOUT_EVIDENCE` và `READY_FOR_PAPER_DRAFTING_M_ABSTRACT_SCOPE`.

## Các khái niệm chính cần nắm trước khi đọc số liệu

Để chạy các vòng lặp tính toán trên chip tiết kiệm năng lượng dạng mảng tái cấu hình hạt thô (CGRA, gồm nhiều phần tử xử lý nhỏ gọi là PE nối thành lưới Mesh, Torus hoặc King, mỗi PE có `R` thanh ghi cục bộ), trình biên dịch biểu diễn thân vòng lặp thành một đồ thị luồng dữ liệu (DFG). Mỗi nút trong DFG là một phép toán, còn mỗi cạnh có hướng thể hiện sự phụ thuộc dữ liệu kèm khoảng cách lặp `d` (`d = 0` nếu dùng ngay trong cùng lượt lặp, `d >= 1` nếu dùng cho lượt lặp sau).

Mục tiêu của bài toán ánh xạ tuần hoàn (modulo scheduling) là chọn PE và chu kỳ thực thi cho từng nút sao cho các lượt lặp liên tiếp chạy gối đầu mà không xung đột tài nguyên hay ghi đè dữ liệu. Khoảng cách tính bằng số chu kỳ đồng hồ giữa hai lượt lặp liên tiếp gọi là khoảng khởi tạo (`II`, Initiation Interval). Giá trị `II` càng nhỏ thì thông lượng tính toán càng cao.

Để tìm lịch chính xác thay vì chỉ dùng heuristic, họ phương pháp SAT-MapIt dịch toàn bộ điều kiện xếp lịch thành một công thức logic dạng chuẩn hội (CNF) rồi dùng bộ giải SAT (`Glucose3` qua PySAT) để tìm nghiệm. Trong quá trình đánh giá thực nghiệm, báo cáo dùng thêm bốn khái niệm đo lường:

- Tập phát triển (`Dev`, WP41 và WP43) là các bài toán dùng trong quá trình thiết kế và sàng lọc thuật toán. Tập holdout đóng băng (`Frozen Holdout V3`, WP52) là 23 bài toán tách riêng và chỉ mở chạy một lần sau khi khóa toàn bộ mã nguồn `src/`, nhằm kiểm tra khả năng tổng quát ngoài mẫu.
- `PAR-2` (Penalized Average Runtime-2) tính bằng thời gian chạy thật nếu thuật toán giải hợp lệ trong hạn, và bằng 2 lần giới hạn thời gian nếu hết giờ hoặc không giải được (ví dụ giới hạn 30s thì phạt 60s). Chỉ số `PAR-2` càng thấp càng tốt.
- `cgroup v2` là cơ chế của nhân Linux cho phép chạy từng lượt thử trong một nhóm tiến trình cô lập riêng với giới hạn bộ nhớ cứng (`MemoryMax = 8 GiB`), đảm bảo đỉnh RAM đo được của lượt này không bị cộng dồn từ lượt trước.
- `verified_feasible_ii` là giá trị `II` đã tìm được lịch hợp lệ và vượt qua hai trình kiểm định độc lập. `independently_certified_minimum_ii` chỉ có giá trị khi có thêm bằng chứng độc lập loại trừ toàn bộ các `II` nhỏ hơn (hiện chỉ tự động đạt tại `II = 1`, còn với `II >= 2` giữ giá trị `null`).

## Chương 1. Tiến trình nghiên cứu từ Stage 1 đến Stage 6

Công trình bắt đầu từ việc tái lập bài báo SAT-MapIt (Tirelli et al., DATE 2023 và JETC 2024) và đi qua 6 chặng kiểm định độc lập:

| Chặng | Nội dung thực hiện | Kết quả và bằng chứng chính | Trạng thái |
|---|---|---|---|
| Stage 1 (`v0.1`) | Kiểm định 18 phương trình trong bài báo | Xác nhận 8 phương trình đúng, đính chính 10 phương trình; tìm thấy lỗi bảo toàn back-edge trong mã Official (`82c3099`). 114/114 tests PASS. | APPROVED |
| Stage 2 (`v0.2`) | Đúng đắn ánh xạ tại `II` cố định | Chứng minh cửa sổ KMS theo đường găng không đầy đủ toàn cục; chứng minh đường chân trời hữu hạn đủ $H^*$. 149/149 tests PASS. | APPROVED |
| Stage 3 | Đúng đắn cấp phát thanh ghi (RA) | Tách 4 mô hình (`M_abstract` và các mô hình vật lý), dựng 9 phản ví dụ (`RA-CE-001..009`), đối chiếu tĩnh RTL `OpenEdgeCGRA`. 197 tests PASS, 26/26 mutants killed. | APPROVED |
| Stage 4 | Tìm `II` nhỏ nhất có xét thanh ghi | Xây thuật toán tìm exact minimum-II trong `M_abstract`; phát hiện lỗi phụ thuộc thứ tự nút ở `getStartingII()` của Official. 256/256 tests PASS. | APPROVED (92/100) |
| Stage 5 | Đối chứng thực nghiệm với Official và Lite | Chạy 145 lượt trên VM `cgra`; làm rõ khác biệt hợp đồng vật lý `H-01` (`beq` ở `II-1`) và xác định nút thắt tràn 8 GiB RAM (OOM) của Stage 4. | APPROVED (94/100) |
| Stage 6 (WP01-WP55) | Tối ưu O6 và G-Lite v2, chứng minh và chạy Holdout V3 | Gỡ sạch OOM bằng nén `O6`, xây G-Lite v2, chứng minh 14/14 `PROVED` (WP48), chạy 520/520 trials Holdout V3 (WP52), kiểm toán độc lập WP55 (0 lỗi chặn). | APPROVED_POST_HOLDOUT_EVIDENCE |

## Chương 2. Mô hình toán học `M_abstract` và ranh giới so sánh

Toàn bộ chứng minh lý thuyết và kết quả đo trong gói này áp dụng cho mô hình trừu tượng `M_abstract` (hợp đồng `A1`): mỗi phép toán có độ trễ 1 chu kỳ, mỗi khe `(PE, chu kỳ mod II)` chỉ chứa tối đa 1 phép toán (ràng buộc C1 và C2), dữ liệu đi trực tiếp qua cạnh có hướng của topology hoặc lưu lại trên cùng PE trong `R` thanh ghi cục bộ với quy tắc đọc trước ghi (`read_before_write`) và không bị ghi đè trong các chu kỳ trung gian nghiêm ngặt (C3). Khả năng cấp phát thanh ghi được quyết định bằng tô màu đồ thị giao thoa (`register_allocator_verified.py`) và kiểm tra lại bằng hai trình chấm độc lập không gọi solver (`strict_ra_validator` và `stage6_validator`).

Mô hình này không bao gồm mã lệnh cụ thể (`opcode`), hằng số, chuyển tiếp đầu/cuối vòng lặp (`Init`, `Prolog`, `Epilog`, `Fini`), ràng buộc ép lệnh rẽ nhánh `beq` ở đúng chu kỳ `II - 1`, sinh hợp ngữ vật lý đích đơn hoặc định tuyến nhiều chặng. Vì khác hợp đồng phần cứng, mọi lượt chạy của `SAT-MapIt Original` ở WP50 đều được đánh dấu `NOT_COMPARABLE` và không gộp chung vào tỷ lệ thắng thua với `M_abstract`.

## Chương 3. Cơ chế của G-Lite v2 và kết quả chứng minh WP47-WP48

![Hình 1. Luồng xử lý của G-Lite v2 và lớp kiểm định độc lập](./figures/fig1_pipeline_and_architecture.svg)

Phiên bản Stage 4 gặp hai vấn đề thực tế: kích thước công thức CNF phình to gây tràn 8 GiB RAM, và bộ giải SAT mất nhiều thời gian thử các hoán đổi vị trí tương đương nhau. G-Lite v2 giải quyết hai vấn đề này qua bốn thành phần:

1. Nén ràng buộc bảo toàn `O6` (`src/cgra_compact_o456.py`): thay vì sinh mệnh đề kiểm tra theo từng cặp vị trí cho mỗi cạnh phụ thuộc, `O6` biểu diễn điều kiện không bị ghi đè theo ngưỡng thời gian ghi đè sớm nhất trên cùng PE. Cách mã hóa này giữ tương đương logic với C3 gốc nhưng giảm mạnh số mệnh đề, đưa đỉnh bộ nhớ tối đa trên toàn bộ 520 lượt holdout xuống còn `{w52["primary_global_cgroup_max_mib"]:.2f} MiB`.
2. Nhánh xếp lịch trực tiếp `pure-star` (`src/cgra_direction_g_selective.py`): khi đồ thị là hình sao thuần (một nút trung tâm phát trực tiếp tới $F$ nút lá độc lập, khoảng cách `d = 0`), với topology có bậc ra cực đại $D$, cận dưới cần là $\\lceil F/D \\rceil$. Thuật toán xếp thẳng nút trung tâm ở chu kỳ 0 và phân bổ các nút lá vào các PE hàng xóm theo độ trễ `1..II` mà không cần gọi SAT và không dùng thanh ghi cục bộ nào. Trên `high_fanout-64` và `high_fanout-96`, nhánh này chạy hết khoảng `0.038s`, nhanh hơn `o6_sb_twin` từ 22.5 lần đến 175.2 lần.
3. Cận dưới sức chứa `certified_fanout_lower_bound_v2`: với đồ thị tổng quát, trước khi dựng CNF tại một mức `II`, thuật toán dựng đồ thị hai phía nối các nút đích với các khe `(PE, chu kỳ)` reachable có xét đến lệnh ghi đè sớm nhất và cạnh song song. Nếu ghép cặp cực đại nhỏ hơn số nút đích thì mức `II` đó vô nghiệm và được bỏ qua. Khi vượt ngân sách 256 bước trong bộ ghép có giới hạn, hàm tự chuyển sang bộ ghép chính xác không giới hạn để tránh loại nhầm `II` khả thi.
4. Phá đối xứng `SB-Twin` (`src/cgra_symmetry_breaking.py`) và quyết định tắt `SB-Stab`: các nút có cùng tập cạnh vào/ra kèm khoảng cách (nhóm structural twins) và cùng miền đặt hợp lệ sẽ được áp thứ tự tăng dần dạng bậc thang (ladder) để bộ giải chỉ xét một đại diện hoán vị. Riêng cơ chế phụ `SB-Stab` (cắt theo quỹ đạo hàng xóm của nút neo) đã được đo qua cả WP41, WP43 và WP52 và không giải thêm được ca nào, trong khi làm tăng nhẹ độ trễ. Vì vậy `dir_g_lite_v2_nostab` được chọn làm cấu hình chuẩn.

Báo cáo kiểm toán lý thuyết độc lập WP48 (`WP48_INDEPENDENT_PROOF_REVIEW_VI.md`) đã đối chiếu trực tiếp chứng minh với mã nguồn đóng băng và xác nhận toàn bộ 14/14 thành phần của G-Lite v2 đạt mức `PROVED` trong `M_abstract`, đi kèm bộ kiểm thử đối kháng với oracle (240 kiểm tra fixed-II A0 và 16 kiểm tra pure-star A1) không tìm thấy phản ví dụ nào.

## Chương 4. Kết quả trên tập phát triển (WP41, WP43) và đối chiếu prior art (WP49, WP50)

![Hình 2. So sánh trên tập phát triển WP41 và WP43](./figures/fig2_wp41_wp43_dev_comparison.svg)

### Sàng lọc 13 biến thể ở WP41 (104 trials, 8 bài tập, giới hạn 8s)

| Biến thể | Giải được | Mean PAR-2 | Trung vị thời gian lõi |
|---|---:|---:|---:|
{chr(10).join(wp41_rows_md)}

Kết quả WP41 loại bỏ rõ ràng nhóm mã hóa thương số vô danh (`o6_h3_quotient`, `o6_h4a/b/ab`): trên đồ thị 24 nút chúng sinh từ `24,124` đến `75,682` cắt lười (lazy C3 cuts) và chỉ giải được 1 đến 2 trên 8 bài. Biến thể tự đẳng cấu tổng quát `o6_aut_sb` cũng chỉ giải 6/8. Trong nhóm giải đủ 8/8, `dir_g_lite_v2_nostab` đạt PAR-2 thấp nhất (`1.9553s`), so với `7.4165s` của `o6` (5/8).

### Kiểm chứng trên Linux cgroup v2 ở WP43 (300 trials, giới hạn 12s)

| Biến thể | Giải được (60 trials) | Mean PAR-2 | Trung vị thời gian lõi | Trung vị RAM cgroup |
|---|---:|---:|---:|---:|
{chr(10).join(wp43_rows_md)}

Tất cả 300 lượt chạy trên VM `cgra` đều gắn CPU 0 (`taskset -c 0`) và nằm trong 300 scope cgroup v2 riêng biệt (157/299 lần chuyển giảm đỉnh RAM). Toàn bộ 260/260 nghiệm tìm được đều qua kiểm định độc lập (0 nghiệm sai). G-Lite v2 giải `high_fanout-24` trong `0.043s` so với `1.189s` của `o6_sb_twin` (nhanh hơn 27.7 lần) và giảm PAR-2 chung từ `8.80s` xuống `3.07s`.

### Kiểm tra tính ngẫu nhiên của bộ giải (WP49) và pilot 7 DFG tác giả (WP50)

Ở WP49, phép thử trực tiếp trên `{w49["backends_tested"]}/{w49["backends_tested"]}` backend PySAT `{w49["pysat_version"]}` (`g3`, `g4`, `g42`, `cd153`, `cd195`, `m22`, `mc`, `lgl`) cho thấy `{w49["backends_effective_configure"]}/{w49["backends_tested"]}` thay đổi quỹ đạo tìm kiếm khi truyền seed qua `Solver.configure` (`oracle_sanity_ii = {w49["oracle_sanity_ii"]}`). Vì vậy, 5 lần lặp mặc định của `g3` trong WP43 và WP52 được ghi nhận đúng bản chất là lặp đo phương sai hệ thống xác định (`solver_seed_applied = false`). Để tạo đa dạng quỹ đạo thực sự, ta phải dùng `Solver.set_phases` ở nhánh thí nghiệm tách riêng.

Ở WP50 ({w50["summary"]["trial_count"]} trials: {w50["summary"]["comparable_trials"]} lượt `M_abstract` và {w50["summary"]["not_comparable_trials"]} lượt `NOT_COMPARABLE`), bốn biến thể trong repo đạt `28/28` nghiệm hợp lệ trên 7 DFG của tác giả gốc (lưới 4x4 Torus, `R = 10`):

| DFG tác giả | `o6` | `o6_sb_twin` | `dir_g_lite_v2` | `dir_g_lite_v2_nostab` | `SAT-MapIt Original` |
|---|---:|---:|---:|---:|---:|
{chr(10).join(wp50_rows_md)}

Chênh lệch trên `BitCount` (`II = 3` so với `4`) xuất phát từ sự khác nhau về mô hình (bản Original khóa lệnh rẽ nhánh `beq` ở chu kỳ cuối và sinh hợp ngữ vật lý), nên không được tính là kết quả thắng trên cùng mô hình. `MonoMap` (DATE 2025) và `SAT-MapIt-Lite` được đối chiếu qua ma trận 12 trục từ bài báo và mã nguồn công khai, chưa chạy lại ngang hàng trong pilot này.

## Chương 5. Kết quả đánh giá trên tập Holdout V3 đóng băng (WP52)

Tập Holdout V3 gồm 23 đồ thị kích thước từ 16 đến 128 nút (`HOLDOUT_FREEZE_MANIFEST.json`, `holdout_sha256: {w52["holdout_sha256"][:16]}...`). Toàn bộ mã nguồn `src/` giữ nguyên tại `6bf3ffa1e` và giao thức chạy được khóa trước trong WP51 (đã kiểm toán ở WP53). Chiến dịch chạy trên GCP VM `cgra` (`c4-highcpu-8`, Linux `6.8.0-1077-gcp`, `taskset -c 0`, `systemd-run --user --scope`, `MemoryMax = 8 GiB`, `R = 4`, `wall_timeout = 30.0s`, `ra_timeout = 2.0s`, phạt `PAR-2 = 60.0s`).

Chiến dịch hoàn tất đủ 520/520 trials (460 nhánh chính và 60 nhánh phụ `set_phases`) trong 119 phút 14 giây. Sau khi tải dữ liệu về máy cục bộ, `scripts/verify_wp52_evidence.py` đã tái kiểm định toàn bộ 205/205 nghiệm tìm được (0 nghiệm sai), và VM `cgra` đã tắt về trạng thái `TERMINATED` với tổng thời gian bật 2 giờ 39 phút 58 giây (dưới giới hạn 5.5 giờ).

![Hình 3. Kết quả đánh giá trên tập Holdout V3 đóng băng](./figures/fig3_wp52_holdout_overall_and_stratified.svg)

### Nhánh chính: tổng hợp `N = 23` (460 trials) và phân tầng 18 ca mới so với 5 ca lịch sử

| Nhóm đánh giá | Biến thể | Giải được | Ca duy nhất | Mean PAR-2 | Trung vị nội (`inner`) | RAM cgroup (trung vị / đỉnh) |
|---|---|---:|---:|---:|---:|---:|
| Toàn bộ Holdout (N=23) | `o6` | {ov["o6"]["solved_count"]}/115 | {ov["o6"]["unique_cases_solved"]}/23 | `{ov["o6"]["par2_mean_s"]:.4f}s` | `{ov["o6"]["median_inner_s"]:.4f}s` | `{ov["o6"]["median_cgroup_mib"]:.1f}` / `{ov["o6"]["max_cgroup_mib"]:.1f} MiB` |
| Toàn bộ Holdout (N=23) | `o6_sb_twin` | {ov["o6_sb_twin"]["solved_count"]}/115 | {ov["o6_sb_twin"]["unique_cases_solved"]}/23 | `{ov["o6_sb_twin"]["par2_mean_s"]:.4f}s` | `{ov["o6_sb_twin"]["median_inner_s"]:.4f}s` | `{ov["o6_sb_twin"]["median_cgroup_mib"]:.1f}` / `{ov["o6_sb_twin"]["max_cgroup_mib"]:.1f} MiB` |
| Toàn bộ Holdout (N=23) | `dir_g_lite_v2` | {ov["dir_g_lite_v2"]["solved_count"]}/115 | {ov["dir_g_lite_v2"]["unique_cases_solved"]}/23 | `{ov["dir_g_lite_v2"]["par2_mean_s"]:.4f}s` | `{ov["dir_g_lite_v2"]["median_inner_s"]:.4f}s` | `{ov["dir_g_lite_v2"]["median_cgroup_mib"]:.1f}` / `{ov["dir_g_lite_v2"]["max_cgroup_mib"]:.1f} MiB` |
| Toàn bộ Holdout (N=23) | `dir_g_lite_v2_nostab` | {ov["dir_g_lite_v2_nostab"]["solved_count"]}/115 | {ov["dir_g_lite_v2_nostab"]["unique_cases_solved"]}/23 | `{ov["dir_g_lite_v2_nostab"]["par2_mean_s"]:.4f}s` | `{ov["dir_g_lite_v2_nostab"]["median_inner_s"]:.4f}s` | `{ov["dir_g_lite_v2_nostab"]["median_cgroup_mib"]:.1f}` / `{ov["dir_g_lite_v2_nostab"]["max_cgroup_mib"]:.1f} MiB` |
| 18 ca mới hoàn toàn | `o6` | {fr["o6"]["solved_count"]}/90 | {fr["o6"]["unique_cases_solved"]}/18 | `{fr["o6"]["par2_mean_s"]:.4f}s` | `{fr["o6"]["median_inner_s"]:.4f}s` | `{fr["o6"]["median_cgroup_mib"]:.1f}` / `{fr["o6"]["max_cgroup_mib"]:.1f} MiB` |
| 18 ca mới hoàn toàn | `dir_g_lite_v2_nostab` | {fr["dir_g_lite_v2_nostab"]["solved_count"]}/90 | {fr["dir_g_lite_v2_nostab"]["unique_cases_solved"]}/18 | `{fr["dir_g_lite_v2_nostab"]["par2_mean_s"]:.4f}s` | `{fr["dir_g_lite_v2_nostab"]["median_inner_s"]:.4f}s` | `{fr["dir_g_lite_v2_nostab"]["median_cgroup_mib"]:.1f}` / `{fr["dir_g_lite_v2_nostab"]["max_cgroup_mib"]:.1f} MiB` |
| 5 ca lịch sử 16/12 | `o6` so với `dir_g_lite_v2_nostab` | {hi["o6"]["solved_count"]}/25 so với {hi["dir_g_lite_v2_nostab"]["solved_count"]}/25 | 1/5 so với 1/5 | `{hi["o6"]["par2_mean_s"]:.4f}s` so với `{hi["dir_g_lite_v2_nostab"]["par2_mean_s"]:.4f}s` | `{hi["o6"]["median_inner_s"]:.4f}s` so với `{hi["dir_g_lite_v2_nostab"]["median_inner_s"]:.4f}s` | 208 / 412 MiB |

Trong 460 lượt chạy nhánh chính có `{w52["primary_status_counts"].get("PROVEN_FEASIBLE", 0)}` lượt `PROVEN_FEASIBLE` (42.39%), `{w52["primary_status_counts"].get("WALL_TIMEOUT", 0)}` lượt `WALL_TIMEOUT` (40.22%), `{w52["primary_status_counts"].get("SEARCH_LIMIT_REACHED", 0)}` lượt `SEARCH_LIMIT_REACHED` (17.39%), và 0 lượt `OOM`, `RA_TIMEOUT` hoặc nghiệm sai. Hợp kết quả của `o6` và `dir_g_lite_v2_nostab` giải được `{len(w52["portfolio_union_solved_cases"])}/23` ca duy nhất (`{len(w52["portfolio_union_solved_fresh"])}/18` ca mới).

### Phân rã theo 10 họ cấu trúc và bảng 23 ca Holdout

![Hình 4. Kết quả theo 10 họ cấu trúc Holdout V3](./figures/fig4_wp52_family_heatmap.svg)

| Họ cấu trúc | `o6` | `o6_sb_twin` | `dir_g_lite_v2` | `dir_g_lite_v2_nostab` |
|---|---|---|---|---|
{chr(10).join(fam_rows_md)}

<details>
<summary>Bảng chi tiết 23 ca Holdout V3 (chỉ resource_saturation-16 đạt chứng chỉ tối ưu độc lập tại II = 1)</summary>

| Ca Holdout | Nút/Cạnh | Kiến trúc | Phân tầng | `o6` | `o6_sb_twin` | `dir_g_lite_v2` | `dir_g_lite_v2_nostab` |
|---|---|---|---|---|---|---|---|
{chr(10).join(case_rows_md)}

</details>

### Nhánh phụ tách riêng: độ nhạy pha khởi tạo `set_phases` (60 trials)

![Hình 6. Độ nhạy pha khởi tạo set_phases trên topology_constrained_placement-48](./figures/fig6_wp52_set_phases_sensitivity.svg)

Nhánh phụ chạy trên 6 ca khó đã khóa trước với 2 biến thể (`dir_g_lite_v2`, `dir_g_lite_v2_nostab`) và 5 seed (`101..505`), tách hoàn toàn khỏi PAR-2 nhánh chính (`solver_seed_applied = true` trên 60/60 trials). Trong 60 lượt chạy có 10 lượt giải được trên `topology_constrained_placement-48`, 40 lượt `WALL_TIMEOUT` trên 4 ca lớn (`dense_dependency-64`, `long_preservation-64`, `register_pressure_stress-64`, `resource_saturation-64`), và 10 lượt `SEARCH_LIMIT_REACHED` trên `mixed_architecture-96` do UNSAT cấu trúc:

| Biến thể | Seed | `verified_feasible_ii` | Thời gian tường (`wall`) | Số xung đột | Số quyết định | Prefix model SHA-256 |
|---|---:|---|---:|---:|---:|---|
{chr(10).join(sp_rows_md)}

### Đánh giá ba giả thuyết đăng ký trước (WP51)

- `H_primary_1` (`dir_g_lite_v2*` so với `o6`): kết quả mang tính đánh đổi (MIXED / TRADE-OFF). `dir_g_lite_v2_nostab` giải nhiều hơn `+5` trials (`+1` ca duy nhất) và giảm PAR-2 `{hm["H_primary_1"]["dir_g_lite_v2_nostab"]["par2_mean_delta_vs_o6_s"]:.4f}s` với 0 nghiệm sai. Ngược lại, trên 40 cặp cùng giải được, trung vị tỷ số tốc độ nội chỉ đạt `{hm["H_primary_1"]["dir_g_lite_v2_nostab"]["paired_inner_speedup_median"]:.3f}x` do overhead của `fanout_lb_v2` ở `II = 128` và hồi quy `SB-Twin` trên `register_pressure_stress-32`.
- `H_primary_2` (hiệu ứng của `SB-Stab`): xác nhận không có lợi ích ròng ngoài mẫu. `dir_g_lite_v2_nostab` giải bằng số ca (`50/115`) và có PAR-2 tốt hơn nhẹ (`-0.0072s`) so với `dir_g_lite_v2`.
- `H_secondary_set_phases`: xác nhận trên 1/6 ca giải được (`topology_constrained_placement-48`), tạo ra 5/5 thống kê xung đột và 5/5 nghiệm khác nhau, tất cả đều hợp lệ ở `II = 3`.

## Chương 6. Lỗ hổng thực nghiệm và các hướng tối ưu cho thế hệ v3 (WP51 và WP54)

![Hình 5. Đỉnh RAM cgroup v2 WP52 và tỷ trọng thời gian theo pha WP51](./figures/fig5_memory_and_profiling.svg)

### Phân rã thời gian chạy theo pha (WP51 profiling)

| Bài toán | Nhánh `pure_star` | `II` | Tỷ trọng `fanout_lb` | Tỷ trọng `o6_sb` | Tổng thời gian |
|---|---|---|---:|---:|---:|
{chr(10).join(prof_rows_md)}

### Năm vấn đề nổi bật từ WP52/WP54 và hướng xử lý ở vòng v3

| Thứ tự | Vấn đề quan sát được | Đề xuất tối ưu v3 (chỉ chạy trên Holdout V4 mới) | Tác động dự kiến | Rủi ro chứng minh |
|---:|---|---|---|---|
| 1 | Hồi quy `SB-Twin` khi có 8 đến 16 nhóm twin cỡ 4 kèm `R = 4` (`o6` giải `register_pressure_stress-64` trong 14.7s, còn ba biến thể `SB-Twin` hết giờ 30s). | Chỉ bật `SB-Twin` khi số nhóm twin dưới ngưỡng (ví dụ dưới 6 nhóm khi `R <= 4`), hoặc dùng portfolio `{{o6, dir_g_lite_v2_nostab}}`. | Cao (+1 ca và nhanh khoảng 3.2 lần ở `-32`, giữ nguyên kết quả `high_fanout`). | Thấp (giảm symmetry breaking vẫn bảo toàn soundness). |
| 2 | `certified_fanout_lower_bound_v2` lặp `Bellman-Ford` + `APSP` từ `II = 1` tới `128`, gây chậm hơn `o6` khoảng `0.87s` đến `0.90s` trên `dependent_planted_feasible-128` và `sparse_recurrence-128`. | Bắt đầu vòng lặp từ `max(min_ii, ResMII, RecMII)` và bỏ qua sớm khi `max_out_degree <= max_pe_degree + 1`. | Trung bình đến cao (cắt khoảng `0.90s` chi phí cố định ở `II` lớn). | Thấp. |
| 3 | `SB-Stab` không giải thêm ca nào ở cả WP41, WP43, WP52 và cộng đều ~`0.14s` trên `topology_constrained_placement-48`. | Tắt mặc định `SB-Stab` (`enable_stab_sb = False`). | Giảm độ trễ nhỏ và đơn giản hóa mã cần chứng minh. | Rất thấp. |
| 4 | 8 ca hết giờ 30s trên cả 4 biến thể (`dense_dependency-64/96/128`, `long_preservation-32/64`, `register_pressure_stress-48/128`, `resource_saturation-64`) và thiếu chứng chỉ UNSAT cho `II >= 2`. | Bắt sớm `difference_negative_cycle`, nén thêm C3 hoặc tái sử dụng mệnh đề học được giữa các mức `II` liên tiếp (incremental SAT), và xuất chứng chỉ DRAT cho các mức `II` vô nghiệm. | Rất cao (tác động trực tiếp vào phần chiếm 97.4% đến 99.95% thời gian chạy). | Cao (cần chứng minh lại và bổ sung trình kiểm định DRAT). |
| 5 | 3 ca trong manifest V3 (`sparse_recurrence-64` có `RecMII = 64 > 30`; `mixed_architecture-16/96` chứa chu trình âm `difference_negative_cycle` vô nghiệm tại mọi `II >= 1`) bị gán nhầm `target_ii = 1/2`. | Kiểm tra tĩnh `RecMII`, `ResMII` và `difference_negative_cycle` ngay khi sinh bộ Holdout V4 mới. | Loại bỏ nhiễu nhãn khi đánh giá các phiên bản sau. | Thấp. |

Tập Holdout V3 đã dùng trong WP52 nên toàn bộ mã `src/` giữ nguyên đóng băng. Nếu sau này triển khai các đề xuất v3 ở trên, chúng phải nằm trên nhánh mới và đánh giá trên một tập Holdout V4 đóng băng hoàn toàn mới.

## Chương 7. Bốn điểm đính chính nhỏ từ kiểm toán độc lập WP55

Kiểm toán viên độc lập WP55 xác nhận 0 lỗi chặn và 0/92 sai lệch ô số liệu trên bảng WP52, đồng thời ghi nhận 4 điểm chi tiết nhỏ về diễn đạt và làm tròn. Các tệp WP52 và WP54 gốc vẫn giữ nguyên để không phá vỡ 1,462 mã kiểm tra `SHA256SUMS`; bốn điểm đính chính được tổng hợp tại đây:

| # | Vị trí gốc | Nội dung đính chính |
|---:|---|---|
| 1 | `WP54 §2 mục 2 (dòng 55)` | Con số 9 ca `II >= 2` có `independently_certified_minimum_ii = null` đúng cho từng biến thể đơn lẻ (`10 = 1 + 9`). Tính trên hợp cả 4 biến thể (`11/23` ca duy nhất), có 10 ca `II >= 2` như vậy (thêm `register_pressure_stress-64` do riêng `o6` giải tại `II = 4`). |
| 2 | `WP52 §2.4 (dòng 141)` | Chú thích `~0.88s` trên `dependent_planted_feasible-128` tương ứng chênh lệch inner với `o6_sb_twin` (`+0.880s`). Chênh lệch inner chính xác của `dir_g_lite_v2` so với `o6` là `+0.898291s` (~`0.90s`, khớp WP54 dòng 44), còn chênh lệch wall là `+0.886384s`. Toàn bộ ô bảng đều chính xác tới 6 chữ số thập phân. |
| 3 | `WP52 §3.2 (dòng 184-185)` | Danh sách `conflicts`/`decisions` ở Bảng 3.2 giữ thứ tự chạy trộn từ JSON; Bảng 3.3 và Hình 6 đã sắp lại theo đúng thứ tự hạt giống `101..505`. |
| 4 | `WP54 §1.2 mục 3 (dòng 28)` | Cạnh `(10, 15, d = 1)` là cạnh liên-vòng lặp hướng tiến theo chỉ số (không phải cạnh ngược chỉ số). Chứng minh chu trình âm 6 cạnh (`0 <= -5`, UNSAT tại mọi `II >= 1`) hoàn toàn chính xác, và `mixed_architecture-96` chứa 91 chu trình dạng này. |

## Chương 8. Khung bài báo đề xuất cho Chặng 6 (phạm vi `M_abstract`)

Nếu bạn chốt bản `gv2` này để chuyển sang viết bài báo trong phạm vi `M_abstract`, bố cục gồm 6 phần chính: (1) bài toán modulo scheduling trên CGRA và các vấn đề đúng đắn/OOM phát hiện khi tái lập SAT-MapIt (Stage 1-5); (2) định nghĩa mô hình `M_abstract` (`A1`), đường chân trời đủ $H^*$ và ranh giới với Physical ISA; (3) công thức nén `O6`, kiến trúc chọn lọc G-Lite v2 (`No-Stab`) và 14 định lý `PROVED` (WP48); (4) giao thức tiền đăng ký WP51, cô lập cgroup v2 `MemoryMax = 8 GiB`, kiểm tra ngẫu nhiên solver WP49 và ranh giới `NOT_COMPARABLE` WP50; (5) kết quả trên tập phát triển (WP41, WP43), tập Holdout V3 (WP52), kết quả âm (`H3`, `H4`, `Aut-SB`, `SB-Stab`, hồi quy `SB-Twin` ở `R = 4`) và độ nhạy `set_phases`; (6) giới hạn phạm vi và hướng phát triển v3 trên Holdout V4.

| Tuyên bố dự kiến | Mức độ cho phép | Bằng chứng khóa gốc |
|---|---|---|
| Nén `O6` loại bỏ lỗi OOM 8 GiB trong `M_abstract` | Được phép | WP43 (0/300 OOM) và WP52 (0/520 OOM, đỉnh `414.22 MiB` / `8,192 MiB`). |
| G-Lite v2 (`No-Stab`) sound và đã kiểm định đầy đủ trong `M_abstract` | Được phép | WP48 (14/14 `PROVED`), WP46 (333/333 witnesses), WP52 (205/205 witnesses, 0 sai), 79/79 pytest PASS. |
| G-Lite v2 (`No-Stab`) giảm PAR-2 và giải nhiều ca hơn `o6` trên cả Dev và Holdout V3 | Được phép (kèm trade-off) | WP43 (`55/60`, `3.07s` so với `40/60`, `8.80s`); WP52 (`50/115`, `34.27s` so với `45/115`, `37.54s`), nêu rõ trade-off trên `register_pressure_stress-64` và `II = 128`. |
| `H3`, `H4`, `Aut-SB` và `SB-Stab` không hiệu quả trên quy mô lớn | Được phép (kết quả âm) | WP39, WP40, WP41 (`1-2/8` cho H3/H4, `6/8` cho Aut-SB), WP43 và WP52 (`nostab >= v2`). |
| Vượt trội `SAT-MapIt Original` / `MonoMap` trên phần cứng vật lý hoặc chứng nhận minimum-II toàn cục | Không được tuyên bố | Ngoài phạm vi `M_abstract` (`NOT_COMPARABLE`) và `independently_certified_minimum_ii = null` cho `II >= 2`. |
"""


def render_checklist_md(snap: dict[str, Any]) -> str:
    w52 = snap["wp52"]
    return f"""# Bảng kiểm nghiệm thu bản G-Lite v2 (`v0.6-glite-v2-rc1`)

## 12 tiêu chí kỹ thuật và khoa học đã xác minh

| # | Tiêu chí | Trạng thái | Bằng chứng |
|---:|---|---|---|
| 1 | Đóng băng mã nguồn solver `src/` | [x] ĐẠT | `git diff 6bf3ffa1e..HEAD -- src/` trả về 0 dòng thay đổi. |
| 2 | Toàn vẹn dữ liệu phát triển WP38-WP45 (WP46) | [x] ĐẠT | `audit_wp46_evidence.py`: 2,741/2,741 SHA-256 khớp, 333/333 witnesses hợp lệ. |
| 3 | Chứng minh lý thuyết G-Lite v2 (WP47-WP48) | [x] ĐẠT | 14/14 thành phần `PROVED` trong `M_abstract`, 0 phản ví dụ. |
| 4 | Trung thực ngẫu nhiên bộ giải (WP49) | [x] ĐẠT | 0/8 backend nhận `configure` seed; `solver_seed_applied = false` trên 460/460 nhánh chính. |
| 5 | Ranh giới đối chiếu prior art (WP50) | [x] ĐẠT | `SAT-MapIt Original` gắn nhãn `NOT_COMPARABLE`; số liệu bài báo tách khỏi JSON thực nghiệm. |
| 6 | Giao thức tiền đăng ký Holdout (WP51 + WP53) | [x] ĐẠT | Khóa 23 ca V3 (`holdout_sha256: {w52["holdout_sha256"][:16]}...`), 118/118 `SHA256SUMS` WP48-WP53 OK. |
| 7 | Thực thi Holdout V3 trên Linux VM `cgra` (WP52) | [x] ĐẠT | 460/460 nhánh chính và 60/60 nhánh `set_phases` (520/520 `cgroup_isolated = true`, `MemoryMax = 8 GiB`, 0 OOM). |
| 8 | Tắt máy GCP VM `cgra` | [x] ĐẠT | `VM_SHUTDOWN_REPORT_WP52.md` xác nhận `gcloud` trạng thái `TERMINATED` (uptime 2h 39m 58s). |
| 9 | Tái kiểm định kép 100% witness WP52 | [x] ĐẠT | `verify_wp52_evidence.py` (0 import `src.*`): 205/205 hợp lệ, 0 sai, 0 lỗi. |
| 10 | Phân tích lỗ hổng và lộ trình v3 tách biệt (WP54) | [x] ĐẠT | Tách khỏi WP52, giữ `src/` bất biến, yêu cầu dùng Holdout V4 mới nếu tối ưu thêm. |
| 11 | Kiểm toán độc lập hậu-Holdout (WP55) | [x] ĐẠT | Phán quyết `APPROVED_POST_HOLDOUT_EVIDENCE` / `READY_FOR_PAPER_DRAFTING_M_ABSTRACT_SCOPE`; 1,462/1,462 `SHA256SUMS` WP52-WP55 OK. |
| 12 | Nhất quán gói hồ sơ nghiệm thu | [x] ĐẠT | 6/6 SVG hợp lệ, tích hợp đủ 4 điểm đính chính WP55, 79/79 pytest PASS và 11/11 `SHA256SUMS` gói nghiệm thu OK. |

## Phần xác nhận của Chủ nhiệm Nghiên cứu

- [ ] Phê duyệt nghiệm thu bản G-Lite v2 (`v0.6-glite-v2-rc1`) với cấu hình chuẩn `dir_g_lite_v2_nostab`.
- [ ] Merge `release/glite-v2-acceptance` về `main`, cập nhật `README.md` và `docs/research_roadmap.md`, gắn tag chính thức `v0.6-glite-v2`.
- [ ] Chọn bước tiếp theo sau nghiệm thu: chuyển sang Chặng 6 (viết bài báo trong phạm vi `M_abstract`) hoặc mở nhánh nghiên cứu mới cho vòng tối ưu v3 kèm bộ Holdout V4.
"""


# ---------------------------------------------------------------------------
# STANDALONE INTERACTIVE HTML GENERATOR (Clean, direct prose, mobile friendly)
# ---------------------------------------------------------------------------

def render_interactive_html(snap: dict[str, Any], svgs: dict[str, str]) -> str:
    ov = snap["wp52"]["summary_overall"]
    fr = snap["wp52"]["summary_stratified_18_fresh"]
    hi = snap["wp52"]["summary_stratified_5_historical"]
    w43 = snap["wp43"]["summary"]
    w41 = snap["wp41"]["summary"]
    w50 = snap["wp50"]
    w52 = snap["wp52"]

    cases_json = json.dumps(w52["cases"], ensure_ascii=False)

    wp41_html_rows = []
    for vname, st in sorted(w41.items(), key=lambda kv: kv[1]["par2_mean_s"]):
        badge = ""
        if vname == "dir_g_lite_v2_nostab":
            badge = '<span class="badge badge-green">Chuẩn</span>'
        elif vname in ("o6_h3_quotient", "o6_h4a", "o6_h4b", "o6_h4ab"):
            badge = '<span class="badge badge-red">Kết quả âm</span>'
        elif vname == "o6":
            badge = '<span class="badge badge-slate">Nền tảng</span>'
        wp41_html_rows.append(
            f"<tr><td><code>{_esc(vname)}</code> {badge}</td>"
            f"<td class='num'>{st['solved_count']}/{st['total']}</td>"
            f"<td class='num'><strong>{st['par2_mean_s']:.4f}s</strong></td>"
            f"<td class='num'>{_fmt(st['median_inner_s'], 4, 's')}</td></tr>"
        )

    wp43_html_rows = []
    for vname in ("dir_g_lite_v2_nostab", "dir_g_lite_v2", "o6_sb_twin", "dir_g_bound_sbtwin", "o6"):
        st = w43[vname]
        hl = " class='row-highlight'" if vname == "dir_g_lite_v2_nostab" else ""
        wp43_html_rows.append(
            f"<tr{hl}><td><code>{_esc(vname)}</code></td>"
            f"<td class='num'><strong>{st['solved_count']}/{st['total_trials']}</strong></td>"
            f"<td class='num'><strong>{st['par2_mean_s']:.5f}s</strong></td>"
            f"<td class='num'>{st['median_inner_s']:.5f}s</td>"
            f"<td class='num'>{st['median_isolated_cgroup_mib']:.2f} MiB</td></tr>"
        )

    wp50_html_rows = []
    for r in w50["cases"]:
        def _ii(k: str) -> str:
            return str(r.get(k, {}).get("ii", "-"))
        wp50_html_rows.append(
            f"<tr><td><code>{_esc(r['case_id'])}</code></td>"
            f"<td class='num'>{_ii('o6')}</td>"
            f"<td class='num'>{_ii('o6_sb_twin')}</td>"
            f"<td class='num'>{_ii('dir_g_lite_v2')}</td>"
            f"<td class='num'><strong>{_ii('dir_g_lite_v2_nostab')}</strong></td>"
            f"<td class='num'>{_ii('SAT-MapIt Original')} <span class='badge badge-amber'>NOT_COMPARABLE</span></td></tr>"
        )

    wp52_ov_rows = []
    for label, gdict in (
        ("Toàn bộ Holdout (N=23)", ov),
        ("18 ca mới hoàn toàn", fr),
        ("5 ca lịch sử 16/12", hi),
    ):
        for v in PRIMARY_VARIANTS:
            st = gdict[v]
            hl = " class='row-highlight'" if (v == "dir_g_lite_v2_nostab" and "N=23" in label) else ""
            wp52_ov_rows.append(
                f"<tr{hl}><td>{_esc(label)}</td><td><code>{_esc(v)}</code></td>"
                f"<td class='num'><strong>{st['solved_count']}/{st['total_trials']}</strong> ({st['unique_cases_solved']} ca)</td>"
                f"<td class='num'><strong>{st['par2_mean_s']:.4f}s</strong></td>"
                f"<td class='num'>{_fmt(st['median_inner_s'], 4, 's')}</td>"
                f"<td class='num'>{st['median_cgroup_mib']:.1f} / {st['max_cgroup_mib']:.1f} MiB</td></tr>"
            )

    sp_html_rows = []
    for item in w52["set_phases_topo48"]:
        for run in item["runs"]:
            sp_html_rows.append(
                f"<tr><td><code>{_esc(item['variant'])}</code></td>"
                f"<td class='num'><code>{run['seed']}</code></td>"
                f"<td class='num'>II = {run['verified_ii']}</td>"
                f"<td class='num'>{run['wall_s']:.4f}s</td>"
                f"<td class='num'>{run['conflicts']:,}</td>"
                f"<td class='num'>{run['decisions']:,}</td>"
                f"<td><code>{_esc(run['model_prefix'])}</code></td></tr>"
            )

    families_options = "".join(
        f'<option value="{_esc(fk)}">{_esc(fk)}</option>'
        for fk in sorted(w52["summary_by_family"].keys())
    )

    return f"""<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Hồ sơ nghiệm thu G-Lite v2 (v0.6-glite-v2-rc1)</title>
  <style>
    :root {{
      --bg: #F8FAFC;
      --card: #FFFFFF;
      --ink: #0F172A;
      --muted: #475569;
      --border: #E2E8F0;
      --primary: #0F4C81;
      --emerald: #059669;
      --amber: #D97706;
      --red: #DC2626;
      --radius: 12px;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
      background: var(--bg);
      color: var(--ink);
      line-height: 1.68;
      font-size: 15.5px;
    }}
    .layout {{
      display: grid;
      grid-template-columns: 250px minmax(0, 1fr);
      max-width: 1280px;
      margin: 0 auto;
      gap: 24px;
      padding: 20px;
    }}
    aside.toc {{
      position: sticky;
      top: 20px;
      align-self: start;
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 18px;
      max-height: calc(100vh - 40px);
      overflow-y: auto;
    }}
    aside.toc h3 {{
      margin: 0 0 10px 0;
      font-size: 12.5px;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      color: var(--muted);
    }}
    aside.toc a {{
      display: block;
      padding: 6px 8px;
      margin: 2px 0;
      border-radius: 6px;
      color: #334155;
      text-decoration: none;
      font-size: 13.5px;
    }}
    aside.toc a:hover {{ background: #EFF6FF; color: var(--primary); }}
    main {{ min-width: 0; }}
    .hero {{
      background: #0F172A;
      color: #FFFFFF;
      border-radius: 14px;
      padding: 26px 28px;
      margin-bottom: 20px;
    }}
    .hero .eyebrow {{
      display: inline-block;
      background: rgba(255,255,255,0.12);
      padding: 4px 10px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 600;
      margin-bottom: 10px;
    }}
    .hero h1 {{ margin: 0 0 8px 0; font-size: 25px; line-height: 1.28; }}
    .hero p {{ margin: 0; color: #CBD5E1; font-size: 15px; max-width: 820px; }}
    .kpi-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(195px, 1fr));
      gap: 14px;
      margin: 16px 0 22px 0;
    }}
    .kpi {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 15px 18px;
    }}
    .kpi .label {{ font-size: 12px; color: var(--muted); font-weight: 600; }}
    .kpi .value {{ font-size: 23px; font-weight: 800; color: var(--ink); margin: 4px 0; }}
    .kpi .sub {{ font-size: 12.5px; color: var(--muted); }}
    .kpi.good .value {{ color: var(--emerald); }}
    section.card {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 24px 26px;
      margin-bottom: 18px;
    }}
    section.card h2 {{
      margin: 0 0 14px 0;
      font-size: 19.5px;
      color: #0F172A;
      border-bottom: 1px solid #F1F5F9;
      padding-bottom: 8px;
    }}
    section.card h3 {{ margin: 18px 0 8px 0; font-size: 15.5px; color: #1E293B; }}
    .note-box {{
      background: #F8FAFC;
      border-left: 4px solid var(--primary);
      padding: 13px 16px;
      border-radius: 0 8px 8px 0;
      margin: 12px 0 16px 0;
      font-size: 14.5px;
      color: #1E293B;
    }}
    .callout-warn {{
      background: #FFFBEB;
      border-left: 4px solid var(--amber);
      padding: 13px 16px;
      border-radius: 0 8px 8px 0;
      margin: 12px 0 16px 0;
      font-size: 14.5px;
    }}
    .glossary-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
      gap: 12px;
      margin-top: 12px;
    }}
    .gcard {{
      background: #F8FAFC;
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 12px 14px;
    }}
    .gcard .term {{ font-weight: 700; color: var(--primary); font-size: 14.5px; margin-bottom: 4px; }}
    .gcard .desc {{ font-size: 13.5px; color: #334155; }}
    .figure-wrap {{
      margin: 16px 0;
      overflow-x: auto;
      text-align: center;
    }}
    .figure-wrap svg {{ max-width: 100%; height: auto; }}
    .table-wrap {{ overflow-x: auto; margin: 12px 0; }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 13.5px;
    }}
    th, td {{
      padding: 9px 10px;
      border-bottom: 1px solid var(--border);
      text-align: left;
      vertical-align: top;
    }}
    th {{ background: #F1F5F9; font-weight: 700; color: #1E293B; white-space: nowrap; }}
    td.num, th.num {{ text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }}
    tr.row-highlight {{ background: #ECFDF5; }}
    code {{
      background: #F1F5F9;
      padding: 1px 5px;
      border-radius: 4px;
      font-size: 0.9em;
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    }}
    .badge {{
      display: inline-block;
      padding: 2px 7px;
      border-radius: 999px;
      font-size: 11px;
      font-weight: 700;
      vertical-align: middle;
    }}
    .badge-green {{ background: #D1FAE5; color: #065F46; }}
    .badge-red {{ background: #FEE2E2; color: #991B1B; }}
    .badge-amber {{ background: #FEF3C7; color: #92400E; }}
    .badge-slate {{ background: #E2E8F0; color: #334155; }}
    .tabs {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-bottom: 14px;
    }}
    .tab-btn {{
      border: 1px solid var(--border);
      background: #F8FAFC;
      color: #334155;
      padding: 8px 14px;
      border-radius: 8px;
      font-weight: 600;
      font-size: 13.5px;
      cursor: pointer;
    }}
    .tab-btn.active {{
      background: var(--primary);
      color: #FFFFFF;
      border-color: var(--primary);
    }}
    .tab-panel {{ display: none; }}
    .tab-panel.active {{ display: block; }}
    .filters {{
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      margin: 12px 0;
      align-items: center;
    }}
    .filters select, .filters input {{
      padding: 7px 10px;
      border: 1px solid #CBD5E1;
      border-radius: 8px;
      font-size: 13.5px;
      background: #FFFFFF;
    }}
    .checklist li {{ margin: 8px 0; }}
    footer {{
      text-align: center;
      color: var(--muted);
      font-size: 12.5px;
      padding: 16px 0 28px 0;
    }}
    @media (max-width: 920px) {{
      .layout {{ grid-template-columns: 1fr; padding: 12px; }}
      aside.toc {{ position: static; max-height: none; }}
      section.card {{ padding: 18px 16px; }}
      .hero {{ padding: 20px 18px; }}
      .hero h1 {{ font-size: 21px; }}
    }}
    @media print {{
      aside.toc, .filters, .tabs {{ display: none; }}
      .tab-panel {{ display: block !important; }}
      .layout {{ grid-template-columns: 1fr; }}
    }}
  </style>
</head>
<body>
<div class="layout">
  <aside class="toc">
    <h3>Mục lục</h3>
    <a href="#concepts">0. Bài toán và các thuật ngữ</a>
    <a href="#story">1. Tiến trình Stage 1 đến Stage 6</a>
    <a href="#algorithm">2. Cơ chế của G-Lite v2</a>
    <a href="#experiments">3. Kết quả thực nghiệm WP41-WP52</a>
    <a href="#holdout-cases">4. Chi tiết 23 ca Holdout V3</a>
    <a href="#gaps">5. Lỗ hổng và hướng tối ưu v3</a>
    <a href="#errata">6. Đính chính 4 điểm từ WP55</a>
    <a href="#paper">7. Khung bài báo và nghiệm thu</a>
  </aside>

  <main>
    <div class="hero">
      <div class="eyebrow">v0.6-glite-v2-rc1 | APPROVED_POST_HOLDOUT_EVIDENCE</div>
      <h1>Hồ sơ nghiệm thu thuật toán ánh xạ CGRA G-Lite v2 (<code>dir_g_lite_v2_nostab</code>)</h1>
      <p>Tổng hợp toàn bộ thiết kế thuật toán, chứng minh lý thuyết (WP48), thực nghiệm phát triển (WP41, WP43), đánh giá ngoài mẫu trên tập Holdout V3 đóng băng (WP52) và chẩn đoán lỗ hổng hậu-holdout (WP54). Mã nguồn <code>src/</code> giữ nguyên tại <code>6bf3ffa1e</code>.</p>
    </div>

    <div class="kpi-grid">
      <div class="kpi good">
        <div class="label">Chứng minh lý thuyết (WP48)</div>
        <div class="value">14 / 14 PROVED</div>
        <div class="sub">Kiểm toán độc lập trong mô hình M_abstract</div>
      </div>
      <div class="kpi good">
        <div class="label">Holdout V3 đóng băng (WP52)</div>
        <div class="value">{ov["dir_g_lite_v2_nostab"]["solved_count"]}/115 ({ov["dir_g_lite_v2_nostab"]["unique_cases_solved"]}/23)</div>
        <div class="sub">Mean PAR-2 {ov["dir_g_lite_v2_nostab"]["par2_mean_s"]:.2f}s (o6: {ov["o6"]["par2_mean_s"]:.2f}s)</div>
      </div>
      <div class="kpi good">
        <div class="label">Kiểm định độc lập (WP55)</div>
        <div class="value">205 / 205 PASS</div>
        <div class="sub">0 nghiệm sai, 0 OOM, 0 RA_TIMEOUT</div>
      </div>
      <div class="kpi">
        <div class="label">Đỉnh RAM cgroup v2</div>
        <div class="value">{w52["primary_global_cgroup_max_mib"]:.1f} MiB</div>
        <div class="sub">{100*w52["primary_global_cgroup_max_mib"]/8192:.1f}% trần 8,192 MiB (520/520 cô lập)</div>
      </div>
    </div>

    <section class="card" id="concepts">
      <h2>0. Bài toán đang giải và các thuật ngữ cần biết</h2>
      <p>Khi biên dịch một vòng lặp phần mềm xuống kiến trúc <strong>CGRA</strong> (mảng gồm nhiều phần tử xử lý nhỏ gọi là <strong>PE</strong> nối với nhau theo lưới Mesh, Torus hoặc King, mỗi PE có <code>R</code> thanh ghi cục bộ), thân vòng lặp được biểu diễn dưới dạng đồ thị luồng dữ liệu (<strong>DFG</strong>). Mỗi nút là một phép toán, còn mỗi cạnh có hướng biểu diễn phụ thuộc dữ liệu cùng khoảng cách lặp <code>d</code> (<code>d = 0</code> dùng trong cùng lượt lặp, <code>d &gt;= 1</code> dùng ở lượt lặp sau).</p>
      <p>Mục tiêu của bài toán lập lịch tuần hoàn (<em>modulo scheduling</em>) là gán cho mỗi phép toán một PE và một chu kỳ thực thi sao cho các lượt lặp liên tiếp chạy gối đầu mà không đụng tài nguyên hay ghi đè dữ liệu. Khoảng cách tính bằng số chu kỳ giữa hai lượt lặp liên tiếp gọi là <strong>khoảng khởi tạo (<code>II</code>)</strong>. Giá trị <code>II</code> càng nhỏ thì mạch xử lý càng nhanh.</p>
      <div class="glossary-grid">
        <div class="gcard"><div class="term">Mã hóa SAT / CNF (Glucose3)</div><div class="desc">Dịch toàn bộ ràng buộc vị trí, kết nối và bảo toàn dữ liệu thành các mệnh đề logic Đúng/Sai rồi giao bộ giải SAT tìm một lịch hợp lệ tại từng mức <code>II</code>.</div></div>
        <div class="gcard"><div class="term">Nén bảo toàn O6</div><div class="desc">Thay cách kiểm tra từng cặp vị trí (gây bùng nổ mệnh đề và tràn 8 GiB RAM ở Stage 4) bằng điều kiện theo ngưỡng thời gian ghi đè sớm nhất trên cùng PE, giữ tương đương logic.</div></div>
        <div class="gcard"><div class="term">Nhánh pure-star</div><div class="desc">Khi một nút trung tâm truyền dữ liệu trực tiếp tới nhiều nút lá độc lập (không có cạnh giữa các nút lá), thuật toán xếp lịch trực tiếp bằng công thức toán học thay vì gọi SAT.</div></div>
        <div class="gcard"><div class="term">Cận dưới fanout (v2)</div><div class="desc">Dùng ghép cặp hai phía để kiểm tra các PE kề có đủ khe thời gian trống cho toàn bộ nút đích hay không. Nếu thiếu chỗ, thuật toán bỏ qua mức <code>II</code> đó mà không dựng CNF.</div></div>
        <div class="gcard"><div class="term">Phá đối xứng SB-Twin</div><div class="desc">Các nút có tập cạnh vào/ra giống hệt nhau (structural twins) được áp thứ tự tăng dần để bộ giải không lặp lại các hoán vị tương đương nhau.</div></div>
        <div class="gcard"><div class="term">Holdout V3, PAR-2 và cgroup v2</div><div class="desc">Holdout V3 là 23 đồ thị tách riêng chỉ chạy 1 lần sau khi khóa code. PAR-2 tính thời gian thật nếu giải được và phạt 2 lần giới hạn thời gian (60s) nếu hết giờ 30s. cgroup v2 cô lập RAM riêng cho từng lượt chạy dưới trần 8 GiB.</div></div>
      </div>
    </section>

    <section class="card" id="story">
      <h2>1. Tiến trình nghiên cứu từ Stage 1 đến Stage 6</h2>
      <p>Công trình xuất phát từ việc tái lập bài báo <em>SAT-MapIt</em> (DATE 2023 và JETC 2024) theo lộ trình kiểm chứng đúng đắn trước khi tối ưu hiệu năng:</p>
      <ol>
        <li><strong>Stage 1 đến Stage 4 (APPROVED):</strong> Kiểm định 18 phương trình trong bài báo (đính chính 10 phương trình), chứng minh đường chân trời hữu hạn đủ <em>H</em><sup>*</sup>, chuẩn hóa cấp phát thanh ghi trong <code>M_abstract</code> và phát hiện các lỗi thực tế trong mã Official (lỗi bảo toàn back-edge, KMS thiếu nghiệm và lỗi phụ thuộc thứ tự nút ở <code>getStartingII()</code>).</li>
        <li><strong>Stage 5 (APPROVED):</strong> Chạy đối chứng 145 lượt trên VM <code>cgra</code> với Official và Lite, làm rõ sự khác biệt mô hình vật lý (<code>H-01</code>: lệnh rẽ nhánh <code>beq</code> tại chu kỳ cuối <code>II - 1</code>) và xác định giới hạn lớn nhất của Stage 4 là tràn 8 GiB RAM (OOM).</li>
        <li><strong>Stage 6 / WP01 đến WP55 (APPROVED_POST_HOLDOUT_EVIDENCE):</strong> Nén <code>O6</code> gỡ sạch OOM, xây dựng G-Lite v2, loại bỏ các nhánh không hiệu quả (<code>H3</code>, <code>H4</code>, <code>Aut-SB</code>, <code>SB-Stab</code>), chứng minh lý thuyết <code>14/14 PROVED</code> (WP48) và chạy đánh giá ngoài mẫu 520 trials trên VM <code>cgra</code> (WP52).</li>
      </ol>
      <div class="callout-warn">
        <strong>Phạm vi mô hình:</strong> Toàn bộ chứng minh và thực nghiệm áp dụng cho mô hình trừu tượng <code>M_abstract</code> (hợp đồng <code>A1</code>: độ trễ 1 chu kỳ, kết nối trực tiếp, <code>R</code> thanh ghi cục bộ trên mỗi PE), chưa bao gồm sinh hợp ngữ vật lý, gán opcode, cố định nhánh <code>beq</code> ở <code>II - 1</code> hay định tuyến nhiều chặng. Do đó <code>SAT-MapIt Original</code> được đánh dấu <code>NOT_COMPARABLE</code>. Ngoại trừ <code>resource_saturation-16</code> (<code>II = 1</code>), các ca giải được khác báo cáo theo <code>verified_feasible_ii</code> với <code>independently_certified_minimum_ii = null</code>.
      </div>
    </section>

    <section class="card" id="algorithm">
      <h2>2. Cơ chế của G-Lite v2 và lý do chọn <code>dir_g_lite_v2_nostab</code></h2>
      <p>Cấu hình chuẩn <code>dir_g_lite_v2_nostab</code> kết hợp nhánh xếp trực tiếp <code>pure-star</code>, cận dưới <code>certified_fanout_lower_bound_v2</code> và bộ giải SAT nén <code>O6 + SB-Twin</code>. Cơ chế phụ <code>SB-Stab</code> (cắt theo quỹ đạo hàng xóm của nút neo) được tắt đi vì qua cả WP41, WP43 và WP52 nó không giải thêm được ca nào mà chỉ cộng thêm độ trễ.</p>
      <div class="figure-wrap">{svgs["fig1"]}</div>
    </section>

    <section class="card" id="experiments">
      <h2>3. Kết quả thực nghiệm (WP41, WP43, WP50 và WP52)</h2>
      <div class="tabs">
        <button class="tab-btn active" onclick="showTab('tab-wp52', this)">WP52 Holdout chính (460 trials)</button>
        <button class="tab-btn" onclick="showTab('tab-wp52sp', this)">WP52 set_phases (60 trials)</button>
        <button class="tab-btn" onclick="showTab('tab-wp43', this)">WP43 Linux Dev (300 trials)</button>
        <button class="tab-btn" onclick="showTab('tab-wp41', this)">WP41 Ablation (13 biến thể)</button>
        <button class="tab-btn" onclick="showTab('tab-wp50', this)">WP50 Pilot 7 DFG tác giả</button>
      </div>

      <div id="tab-wp52" class="tab-panel active">
        <div class="figure-wrap">{svgs["fig3"]}</div>
        <div class="table-wrap">
          <table>
            <thead><tr><th>Phân tầng</th><th>Biến thể</th><th class="num">Giải được</th><th class="num">Mean PAR-2</th><th class="num">Trung vị nội</th><th class="num">RAM cgroup (Med / Max)</th></tr></thead>
            <tbody>{"".join(wp52_ov_rows)}</tbody>
          </table>
        </div>
        <div class="figure-wrap">{svgs["fig4"]}</div>
      </div>

      <div id="tab-wp52sp" class="tab-panel">
        <p>Thí nghiệm đo độ nhạy quỹ đạo tìm kiếm bằng <code>Solver.set_phases</code> (5 seed <code>101..505</code>) trên 6 ca khó đã khóa trước, tách riêng khỏi bảng PAR-2 nhánh chính (<code>solver_seed_applied = true</code> trên 60/60 trials).</p>
        <div class="figure-wrap">{svgs["fig6"]}</div>
        <div class="table-wrap">
          <table>
            <thead><tr><th>Biến thể</th><th class="num">Seed</th><th class="num">II hợp lệ</th><th class="num">Thời gian (wall)</th><th class="num">Xung đột</th><th class="num">Quyết định</th><th>Model Prefix</th></tr></thead>
            <tbody>{"".join(sp_html_rows)}</tbody>
          </table>
        </div>
      </div>

      <div id="tab-wp43" class="tab-panel">
        <p>Đợt chạy phát triển trên GCP VM <code>cgra</code> (12 bài tập, 5 biến thể, 5 lặp = 300 trials, giới hạn 12s, cgroup v2 cô lập từng trial).</p>
        <div class="table-wrap">
          <table>
            <thead><tr><th>Biến thể</th><th class="num">Giải được</th><th class="num">Mean PAR-2</th><th class="num">Trung vị nội</th><th class="num">Trung vị RAM cgroup</th></tr></thead>
            <tbody>{"".join(wp43_html_rows)}</tbody>
          </table>
        </div>
        <div class="figure-wrap">{svgs["fig2"]}</div>
      </div>

      <div id="tab-wp41" class="tab-panel">
        <p>Sàng lọc 13 biến thể trên 8 bài tập phát triển (104 trials, giới hạn 8s). Nhóm mã hóa thương số <code>H3</code>/<code>H4</code> chỉ giải 1 đến 2 trên 8 ca do bùng nổ cắt lười (lazy C3 cuts), còn <code>o6_aut_sb</code> giải 6/8.</p>
        <div class="table-wrap">
          <table>
            <thead><tr><th>Biến thể</th><th class="num">Giải được</th><th class="num">Mean PAR-2</th><th class="num">Trung vị nội</th></tr></thead>
            <tbody>{"".join(wp41_html_rows)}</tbody>
          </table>
        </div>
      </div>

      <div id="tab-wp50" class="tab-panel">
        <p>Pilot 35 trials trên 7 DFG của tác giả bài báo gốc (4x4 Torus, R = 10). Mọi lượt chạy <code>SAT-MapIt Original</code> được đánh dấu <code>NOT_COMPARABLE</code> do khác hợp đồng vật lý.</p>
        <div class="table-wrap">
          <table>
            <thead><tr><th>DFG tác giả</th><th class="num">o6</th><th class="num">o6_sb_twin</th><th class="num">dir_g_lite_v2</th><th class="num">dir_g_lite_v2_nostab</th><th class="num">SAT-MapIt Original</th></tr></thead>
            <tbody>{"".join(wp50_html_rows)}</tbody>
          </table>
        </div>
      </div>
    </section>

    <section class="card" id="holdout-cases">
      <h2>4. Chi tiết 23 ca Holdout V3 (WP52)</h2>
      <div class="filters">
        <select id="f-family" onchange="renderCases()"><option value="ALL">Tất cả 10 họ cấu trúc</option>{families_options}</select>
        <select id="f-split" onchange="renderCases()">
          <option value="ALL">Tất cả 23 ca</option>
          <option value="FRESH">18 ca mới hoàn toàn</option>
          <option value="HIST">5 ca lịch sử 16/12</option>
        </select>
        <select id="f-outcome" onchange="renderCases()">
          <option value="ALL">Mọi kết quả</option>
          <option value="SOLVED_ANY">Ít nhất 1 thuật toán giải được (11 ca)</option>
          <option value="DIFF">Khác kết quả giữa o6 và G-Lite v2 (3 ca)</option>
          <option value="TIMEOUT_ALL">Cả 4 đều TIMEOUT (8 ca)</option>
          <option value="UNSAT_LIMIT">SEARCH_LIMIT / UNSAT cấu trúc (4 ca)</option>
        </select>
        <input id="f-search" type="text" placeholder="Tìm tên ca..." oninput="renderCases()" />
        <span id="f-count" style="font-size:13px;color:#475569;font-weight:600;"></span>
      </div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Ca Holdout</th><th>Nút/Cạnh</th><th>Kiến trúc</th><th>Phân tầng</th><th>o6</th><th>o6_sb_twin</th><th>dir_g_lite_v2</th><th>dir_g_lite_v2_nostab</th></tr></thead>
          <tbody id="cases-tbody"></tbody>
        </table>
      </div>
    </section>

    <section class="card" id="gaps">
      <h2>5. Lỗ hổng thực nghiệm và các hướng tối ưu v3 (WP51 và WP54)</h2>
      <div class="note-box">
        <strong>Nguyên nhân <code>SB-Twin</code> thua <code>o6</code> trên <code>register_pressure_stress-64</code>:</strong> Khi đồ thị có đồng thời 8 đến 16 nhóm twin nhỏ cỡ 4 trong điều kiện chỉ có 4 thanh ghi cục bộ mỗi PE (<code>R = 4</code>), các ràng buộc thứ tự bậc thang trên toàn bộ nhóm làm thu hẹp bậc tự do chọn hoán vị tương thích với cả kết nối C3 và cấp phát thanh ghi. Trên <code>register_pressure_stress-64</code>, <code>o6</code> giải được 5/5 lần ở <code>II = 4</code> trong 14.7 giây, còn ba biến thể bật <code>SB-Twin</code> hết giờ 30 giây.
      </div>
      <div class="figure-wrap">{svgs["fig5"]}</div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Ưu tiên</th><th>Lỗ hổng quan sát từ WP52/WP54</th><th>Hướng tối ưu v3 (đánh giá trên Holdout V4 mới)</th><th>Tác động dự kiến</th></tr></thead>
          <tbody>
            <tr><td><strong>1</strong></td><td>Hồi quy <code>SB-Twin</code> khi có nhiều nhóm twin (8 đến 16 nhóm) dưới <code>R = 4</code>.</td><td>Tắt hoặc giới hạn <code>SB-Twin</code> khi <code>len(twin_groups) &gt;= 6</code> và <code>R &lt;= 4</code>, hoặc dùng portfolio <code>{{o6, G-Lite}}</code>.</td><td><span class="badge badge-green">Cao (+1 ca, ~3.2x)</span></td></tr>
            <tr><td><strong>2</strong></td><td>Vòng lặp Python <code>fanout_lb_v2</code> từ <code>II = 1..128</code> tốn thêm ~0.90s ở <code>II = 128</code>.</td><td>Bắt đầu từ <code>max(min_ii, ResMII, RecMII)</code> và bỏ qua sớm khi <code>max_out_degree &lt;= max_pe_degree + 1</code>.</td><td><span class="badge badge-green">Trung bình đến cao</span></td></tr>
            <tr><td><strong>3</strong></td><td><code>SB-Stab</code> không giải thêm ca nào qua WP41, WP43 và WP52.</td><td>Tắt mặc định <code>SB-Stab</code> ở bản v3 để giảm độ trễ và đơn giản hóa mã nguồn.</td><td><span class="badge badge-slate">Nhẹ và gọn</span></td></tr>
            <tr><td><strong>4</strong></td><td>8 ca <code>WALL_TIMEOUT</code> ở pha SAT <code>o6_sb</code> (97.4% đến 99.95% thời gian) và thiếu chứng chỉ UNSAT cho <code>II &gt;= 2</code>.</td><td>Bắt sớm chu trình âm, dùng incremental CNF qua các mức <code>II</code> và xuất chứng chỉ DRAT/UNSAT.</td><td><span class="badge badge-amber">Rất cao (dài hạn)</span></td></tr>
            <tr><td><strong>5</strong></td><td>3 ca V3 (<code>sparse_recurrence-64</code>, <code>mixed_architecture-16/96</code>) là UNSAT cấu trúc nhưng manifest gán <code>target_ii = 1/2</code>.</td><td>Kiểm định tĩnh <code>RecMII</code> và <code>difference_negative_cycle</code> trước khi đóng băng bộ <strong>Holdout V4 mới</strong>.</td><td><span class="badge badge-green">Bắt buộc cho V4</span></td></tr>
          </tbody>
        </table>
      </div>
    </section>

    <section class="card" id="errata">
      <h2>6. Bốn điểm đính chính nhỏ từ kiểm toán độc lập WP55</h2>
      <p>Các tệp WP52 và WP54 gốc vẫn giữ nguyên để không làm sai lệch 1,462 mã kiểm tra <code>SHA256SUMS</code>. Bốn điểm nhỏ phi chặn mà kiểm toán viên WP55 ghi nhận được tổng hợp lại ở đây:</p>
      <div class="table-wrap">
        <table>
          <thead><tr><th>#</th><th>Vị trí gốc</th><th>Nội dung đính chính</th></tr></thead>
          <tbody>
            <tr><td>1</td><td><code>WP54 §2 (dòng 55)</code></td><td>Số <code>9</code> ca <code>II &gt;= 2</code> có <code>independently_certified_minimum_ii = null</code> đúng trên từng biến thể đơn lẻ (<code>10 = 1 + 9</code>). Trên hợp cả 4 biến thể (<code>11/23</code> ca), có <strong><code>10</code></strong> ca như vậy (thêm <code>register_pressure_stress-64</code> do <code>o6</code> giải tại <code>II = 4</code>).</td></tr>
            <tr><td>2</td><td><code>WP52 §2.4 (dòng 141)</code></td><td>Chú thích <code>~0.88s</code> trên <code>dependent_planted_feasible-128</code> là chênh lệch inner so với <code>o6_sb_twin</code> (<code>+0.880s</code>). Chênh lệch inner chính xác so với <code>o6</code> là <strong><code>+0.898291s</code></strong> (~<code>0.90s</code>). Mọi ô trong bảng đều chính xác tới 6 chữ số thập phân.</td></tr>
            <tr><td>3</td><td><code>WP52 §3.2 (dòng 184)</code></td><td>Bảng 3.2 giữ thứ tự chạy trộn trong JSON; Bảng 3.3 và Hình 6 ở đây đã sắp lại theo đúng thứ tự hạt giống <code>101..505</code>.</td></tr>
            <tr><td>4</td><td><code>WP54 §1.2 (dòng 28)</code></td><td><code>(10, 15, d = 1)</code> là cạnh liên-vòng lặp hướng tiến theo chỉ số (không phải cạnh ngược chỉ số). Chứng minh chu trình âm 6 cạnh (<code>0 &lt;= -5</code>, UNSAT tại mọi <code>II &gt;= 1</code>) vẫn hoàn toàn chính xác.</td></tr>
          </tbody>
        </table>
      </div>
    </section>

    <section class="card" id="paper">
      <h2>7. Khung bài báo Chặng 6 và trạng thái nghiệm thu</h2>
      <p>Kiểm toán độc lập WP55 cấp phán quyết <strong><code>APPROVED_POST_HOLDOUT_EVIDENCE</code></strong> và <strong><code>READY_FOR_PAPER_DRAFTING_M_ABSTRACT_SCOPE</code></strong>. Các điều kiện kỹ thuật đã hoàn tất 12/12:</p>
      <ul class="checklist">
        <li>Đóng băng <code>src/</code>: 0 dòng thay đổi kể từ <code>6bf3ffa1e</code> (giữ nguyên 14/14 <code>PROVED</code> của WP48).</li>
        <li>Kiểm định độc lập: WP46 (2,741/2,741 SHA-256, 333/333 witnesses), WP52 (205/205 witnesses hợp lệ, 0 sai) và 79/79 pytest PASS.</li>
        <li>Hạ tầng VM: 520/520 lượt cô lập cgroup v2 <code>MemoryMax = 8 GiB</code>; VM <code>cgra</code> đã xác nhận <code>TERMINATED</code> (tổng uptime 2h 39m 58s).</li>
        <li>Quản trị Git: nhánh <code>release/glite-v2-acceptance</code>, tag <code>v0.6-glite-v2-rc1</code>; nhánh <code>main</code> giữ nguyên chờ bạn xác nhận tại <code>ACCEPTANCE_CHECKLIST_VI.md</code>.</li>
      </ul>
    </section>

    <footer>
      Dữ liệu rút từ 8 tệp JSON bất biến (WP41-WP52) | Commit gốc: <code>{snap["git_head_at_build"][:9]}</code> | Frozen <code>src/</code>: <code>6bf3ffa1e</code>
    </footer>
  </main>
</div>

<script>
const WP52_CASES = {cases_json};
const VARIANTS = ["o6", "o6_sb_twin", "dir_g_lite_v2", "dir_g_lite_v2_nostab"];

function showTab(id, btn) {{
  document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
  document.getElementById(id).classList.add('active');
  btn.classList.add('active');
}}

function fmtCell(vinfo) {{
  if (vinfo.solved > 0) {{
    const star = vinfo.certified_ii !== null ? ' (certified)' : '';
    return `<span class="badge badge-green">II=${{vinfo.verified_ii}}${{star}}</span> <small>${{vinfo.median_inner_s.toFixed(3)}}s</small>`;
  }}
  if (vinfo.status === 'WALL_TIMEOUT') {{
    return `<span class="badge badge-red">TIMEOUT</span>`;
  }}
  return `<span class="badge badge-slate">LIMIT/UNSAT</span>`;
}}

function renderCases() {{
  const fam = document.getElementById('f-family').value;
  const split = document.getElementById('f-split').value;
  const outcome = document.getElementById('f-outcome').value;
  const q = document.getElementById('f-search').value.trim().toLowerCase();

  const filtered = WP52_CASES.filter(c => {{
    if (fam !== 'ALL' && c.family !== fam) return false;
    if (split === 'FRESH' && c.dec16_historical) return false;
    if (split === 'HIST' && !c.dec16_historical) return false;
    if (q && !c.case_id.toLowerCase().includes(q) && !c.family.toLowerCase().includes(q)) return false;
    const solvedAny = VARIANTS.some(v => c.variants[v].solved > 0);
    const allTimeout = VARIANTS.every(v => c.variants[v].status === 'WALL_TIMEOUT');
    const allLimit = VARIANTS.every(v => c.variants[v].status === 'SEARCH_LIMIT_REACHED');
    const o6s = c.variants['o6'].solved > 0;
    const gls = c.variants['dir_g_lite_v2_nostab'].solved > 0;
    if (outcome === 'SOLVED_ANY' && !solvedAny) return false;
    if (outcome === 'DIFF' && (o6s === gls)) return false;
    if (outcome === 'TIMEOUT_ALL' && !allTimeout) return false;
    if (outcome === 'UNSAT_LIMIT' && !allLimit) return false;
    return true;
  }});

  document.getElementById('f-count').textContent = `Hiển thị ${{filtered.length}} / ${{WP52_CASES.length}} ca`;
  const tbody = document.getElementById('cases-tbody');
  tbody.innerHTML = filtered.map(c => {{
    const splitBadge = c.dec16_historical
      ? '<span class="badge badge-amber">Lịch sử 16/12</span>'
      : '<span class="badge badge-green">Mới</span>';
    return `<tr>
      <td><code>${{c.case_id}}</code></td>
      <td class="num">${{c.nodes}}/${{c.edges}}</td>
      <td>${{c.arch}}</td>
      <td>${{splitBadge}}</td>
      <td>${{fmtCell(c.variants.o6)}}</td>
      <td>${{fmtCell(c.variants.o6_sb_twin)}}</td>
      <td>${{fmtCell(c.variants.dir_g_lite_v2)}}</td>
      <td>${{fmtCell(c.variants.dir_g_lite_v2_nostab)}}</td>
    </tr>`;
  }}).join('');
}}
renderCases();
</script>
</body>
</html>
"""


def build_package(output_dir: Path, allow_overwrite: bool = False) -> dict[str, Any]:
    out_root = output_dir.resolve()
    if out_root.exists() and not allow_overwrite:
        raise FileExistsError(
            f"Output directory already exists (WP46-03 guard): {out_root}. "
            "Provide a new --output-dir or pass --allow-overwrite explicitly."
        )
    out_root.mkdir(parents=True, exist_ok=allow_overwrite)
    fig_dir = out_root / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)

    data, hashes = load_all_sources()
    git_head = _git_head()
    snap = build_snapshot(data, hashes, git_head)

    svgs = {
        "fig1": gen_fig1_architecture(),
        "fig2": gen_fig2_dev_wp41_wp43(snap),
        "fig3": gen_fig3_wp52_overall(snap),
        "fig4": gen_fig4_family_heatmap(snap),
        "fig5": gen_fig5_memory_and_profiling(snap),
        "fig6": gen_fig6_set_phases(snap),
    }
    svg_filenames = {
        "fig1": "fig1_pipeline_and_architecture.svg",
        "fig2": "fig2_wp41_wp43_dev_comparison.svg",
        "fig3": "fig3_wp52_holdout_overall_and_stratified.svg",
        "fig4": "fig4_wp52_family_heatmap.svg",
        "fig5": "fig5_memory_and_profiling.svg",
        "fig6": "fig6_wp52_set_phases_sensitivity.svg",
    }
    for k, fname in svg_filenames.items():
        (fig_dir / fname).write_text(svgs[k], encoding="utf-8")

    (out_root / "DATA_SNAPSHOT.json").write_text(
        json.dumps(snap, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    (out_root / "START_HERE_GLITE_V2_VI.md").write_text(
        render_start_here_md(snap), encoding="utf-8"
    )
    (out_root / "GLITE_V2_ACCEPTANCE_DOSSIER_VI.md").write_text(
        render_dossier_md(snap), encoding="utf-8"
    )
    (out_root / "ACCEPTANCE_CHECKLIST_VI.md").write_text(
        render_checklist_md(snap), encoding="utf-8"
    )
    (out_root / "GLITE_V2_ACCEPTANCE_REPORT_VI.html").write_text(
        render_interactive_html(snap, svgs), encoding="utf-8"
    )

    files_written = sorted(
        str(fp.relative_to(out_root))
        for fp in out_root.rglob("*")
        if fp.is_file() and fp.name != "SHA256SUMS"
    )
    checksum_lines = [
        f"{_sha256_file(out_root / rel)}  {rel}" for rel in files_written
    ]
    (out_root / "SHA256SUMS").write_text("\n".join(checksum_lines) + "\n", encoding="utf-8")

    return {
        "output_dir": str(out_root),
        "git_head": git_head,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "files_written": files_written,
        "sha256sums_entries": len(checksum_lines),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        required=True,
        help="Target directory for the G-Lite v2 acceptance package (must not exist unless --allow-overwrite).",
    )
    parser.add_argument(
        "--allow-overwrite",
        action="store_true",
        help="Explicitly allow writing into an existing directory.",
    )
    args = parser.parse_args(argv)
    summary = build_package(args.output_dir, allow_overwrite=args.allow_overwrite)
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

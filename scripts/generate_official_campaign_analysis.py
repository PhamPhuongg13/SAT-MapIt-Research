#!/usr/bin/env python3
"""Create reproducible SVG summaries directly from the official raw trial JSONL."""
import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
CAMPAIGN = ROOT / "docs/official_experimental_campaign/20261216t0443z"
FIGURES = CAMPAIGN / "figures"
RAW = CAMPAIGN / "MATCHED_BENCHMARK_RAW.jsonl"
MEMORY = ("worker_rss_mib", "process_tree_peak_mib", "cgroup_memory_peak_mib", "python_tracemalloc_peak_mib")


def svg_start(title, width=1100, height=620):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
            '<rect width="100%" height="100%" fill="white"/>',
            '<style>text{font-family:Arial,sans-serif;fill:#243247}.title{font-size:23px;font-weight:bold}.label{font-size:13px}.small{font-size:11px}.axis{stroke:#506176;stroke-width:1}.grid{stroke:#d8dee8;stroke-width:1}</style>',
            f'<text x="48" y="38" class="title">{escape(title)}</text>']


def label(parts, x, y, value, cls="label", anchor="middle", rotate=None):
    transform = f' transform="rotate({rotate} {x} {y})"' if rotate is not None else ""
    parts.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" class="{cls}"{transform}>{escape(str(value))}</text>')


def save(parts, name):
    parts.append("</svg>")
    (FIGURES / name).write_text("\n".join(parts) + "\n", encoding="utf-8")


def read_rows():
    return [json.loads(line) for line in RAW.read_text(encoding="utf-8").splitlines() if line.strip()]


def outcome_chart(rows):
    phases = ["main", "ablation", "scalability", "original", "holdout"]
    statuses = ["PROVEN_FEASIBLE", "SEARCH_LIMIT_REACHED", "UNKNOWN", "wall_timeout", "other"]
    colors = ["#2b8a3e", "#1971c2", "#f08c00", "#c92a2a", "#868e96"]
    counts = defaultdict(Counter)
    for r in rows:
        key = "wall_timeout" if r.get("timeout_reason") == "wall_timeout" else r.get("status", "other")
        if key not in statuses:
            key = "other"
        counts[r["phase"]][key] += 1
    p, w, h = svg_start("Trial outcomes by campaign phase", 1100, 560), 1100, 560
    x0, y0, chart_h, max_n = 170, 95, 340, 126
    for tick in range(0, max_n + 1, 20):
        y = y0 + chart_h - chart_h * tick / max_n
        p.append(f'<line x1="{x0}" y1="{y:.1f}" x2="1030" y2="{y:.1f}" class="grid"/>')
        label(p, x0 - 18, y + 4, tick, "small", "end")
    for i, phase in enumerate(phases):
        x, bottom = x0 + 55 + i * 165, y0 + chart_h
        for status, color in zip(statuses, colors):
            n = counts[phase][status]
            bh = chart_h * n / max_n
            bottom -= bh
            if n:
                p.append(f'<rect x="{x}" y="{bottom:.1f}" width="78" height="{bh:.1f}" fill="{color}"/>')
                if bh > 18:
                    label(p, x + 39, bottom + bh / 2 + 4, n, "small")
        label(p, x + 39, y0 + chart_h + 25, phase)
    p.append(f'<line x1="{x0}" y1="{y0+chart_h}" x2="1030" y2="{y0+chart_h}" class="axis"/>')
    p.append(f'<text x="26" y="265" class="label" transform="rotate(-90 26 265)">Trials</text>')
    for i, (status, color) in enumerate(zip(statuses, colors)):
        x, y = 190 + (i % 3) * 285, 505 + (i // 3) * 24
        p.append(f'<rect x="{x}" y="{y-11}" width="12" height="12" fill="{color}"/>')
        label(p, x + 20, y, status, "small", "start")
    save(p, "trial_outcomes_by_phase.svg")


def memory_chart(rows):
    variants = sorted({r["variant"] for r in rows})
    colors = {v: f'hsl({(i * 67) % 360},55%,42%)' for i, v in enumerate(variants)}
    valid = [r for r in rows if r.get("wall_time_seconds") is not None and r.get("process_tree_peak_mib") is not None]
    maxx = max(r["wall_time_seconds"] for r in valid) or 1
    maxy = max(r["process_tree_peak_mib"] for r in valid) or 1
    w, h, x0, y0, cw, ch = 1100, 620, 95, 85, 820, 430
    p = svg_start("Runtime and process-tree peak memory (distinct from other memory metrics)", w, h)
    for tick in range(0, int(maxx / 10 + 1) * 10 + 1, 10):
        x = x0 + cw * tick / maxx
        if x <= x0 + cw:
            p.append(f'<line x1="{x:.1f}" y1="{y0}" x2="{x:.1f}" y2="{y0+ch}" class="grid"/>')
            label(p, x, y0 + ch + 20, tick, "small")
    for tick in range(0, int(maxy / 20 + 1) * 20 + 1, 20):
        y = y0 + ch - ch * tick / maxy
        if y >= y0:
            p.append(f'<line x1="{x0}" y1="{y:.1f}" x2="{x0+cw}" y2="{y:.1f}" class="grid"/>')
            label(p, x0 - 12, y + 4, tick, "small", "end")
    for r in valid:
        x = x0 + cw * r["wall_time_seconds"] / maxx
        y = y0 + ch - ch * r["process_tree_peak_mib"] / maxy
        p.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{colors[r["variant"]]}" fill-opacity="0.72"><title>{escape(r["trial_id"])} ({r["variant"]})</title></circle>')
    p.append(f'<line x1="{x0}" y1="{y0+ch}" x2="{x0+cw}" y2="{y0+ch}" class="axis"/><line x1="{x0}" y1="{y0}" x2="{x0}" y2="{y0+ch}" class="axis"/>')
    label(p, x0 + cw / 2, 570, "Wall time (seconds)")
    p.append(f'<text x="25" y="300" class="label" transform="rotate(-90 25 300)">Process-tree peak (MiB)</text>')
    for i, v in enumerate(variants):
        x, y = 970, 100 + i * 24
        p.append(f'<circle cx="{x}" cy="{y-4}" r="4" fill="{colors[v]}"/>')
        label(p, x + 10, y, v, "small", "start")
    save(p, "runtime_vs_process_tree_peak.svg")


def summary_chart(rows):
    variants = sorted({r["variant"] for r in rows})
    groups = defaultdict(list)
    for r in rows:
        groups[r["variant"]].append(r)
    w, h, x0, y0, cw, ch = 1200, 680, 110, 88, 850, 450
    p = svg_start("Matched-run median wall time and proven-feasible rate by variant", w, h)
    maxx = max(r.get("wall_time_seconds", 0) or 0 for r in rows) or 1
    for tick in range(0, int(maxx / 10 + 1) * 10 + 1, 10):
        x = x0 + cw * tick / maxx
        if x <= x0 + cw:
            p.append(f'<line x1="{x:.1f}" y1="{y0}" x2="{x:.1f}" y2="{y0+ch}" class="grid"/>')
            label(p, x, y0 + ch + 20, tick, "small")
    for tick in range(0, 101, 20):
        y = y0 + ch - ch * tick / 100
        p.append(f'<line x1="{x0}" y1="{y:.1f}" x2="{x0+cw}" y2="{y:.1f}" class="grid"/>')
        label(p, x0 - 12, y + 4, f"{tick}%", "small", "end")
    for i, v in enumerate(variants):
        rs = groups[v]
        times = [r["wall_time_seconds"] for r in rs if r.get("wall_time_seconds") is not None]
        med = statistics.median(times) if times else 0
        rate = 100 * sum(r.get("status") == "PROVEN_FEASIBLE" and r.get("independent_validation") is True for r in rs) / len(rs)
        x, y = x0 + cw * med / maxx, y0 + ch - ch * rate / 100
        p.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7" fill="hsl({(i*67)%360},55%,42%)"><title>{escape(v)} median={med:.3f}s independently validated={rate:.1f}% n={len(rs)}</title></circle>')
        label(p, x + 9, y - 8, v, "small", "start")
    p.append(f'<line x1="{x0}" y1="{y0+ch}" x2="{x0+cw}" y2="{y0+ch}" class="axis"/><line x1="{x0}" y1="{y0}" x2="{x0}" y2="{y0+ch}" class="axis"/>')
    label(p, x0 + cw / 2, 610, "Median observed wall time (seconds)")
    p.append(f'<text x="25" y="300" class="label" transform="rotate(-90 25 300)">Validated completion rate</text>')
    p.append('<text x="110" y="652" class="small">Each point aggregates all phases; timeout observations remain at recorded wall time. See reports for PAR-2 and censoring definitions.</text>')
    save(p, "variant_runtime_validation_summary.svg")


def main():
    rows = read_rows()
    assert len(rows) == 187, f"expected 187 raw rows; got {len(rows)}"
    assert Counter(r["phase"] for r in rows) == {"main": 126, "ablation": 28, "scalability": 12, "original": 6, "holdout": 15}
    FIGURES.mkdir(exist_ok=True)
    outcome_chart(rows)
    memory_chart(rows)
    summary_chart(rows)
    print(json.dumps({
        "source": str(RAW.relative_to(ROOT)), "trials": len(rows),
        "phase_counts": dict(Counter(r["phase"] for r in rows)),
        "status_counts": dict(Counter(r.get("status", "") for r in rows)),
        "timeout_reasons": dict(Counter(r.get("timeout_reason") or "none" for r in rows)),
        "validation_true": sum(r.get("independent_validation") is True for r in rows),
        "figures": [str(p.relative_to(ROOT)) for p in sorted(FIGURES.glob("*.svg"))],
        "memory_fields_kept_separate": list(MEMORY),
    }, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

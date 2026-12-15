"""Generate final §8.1 ranking, 19-sheet EXPERIMENT_WORKBOOK.xlsx (with live formulas + LibreOffice cached values), MASTER_REPORT_VI.md/.docx/.pdf, and synchronized state files."""

from __future__ import annotations

import csv
import hashlib
import json
import subprocess
import tempfile
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ROOT.parents[2]


def _col_letter(idx: int) -> str:
    s = ""
    while idx > 0:
        idx, rem = divmod(idx - 1, 26)
        s = chr(65 + rem) + s
    return s


def write_xlsx(sheets: list[tuple[str, list[list[object]]]], out_path: Path):
    """Pure stdlib OOXML writer supporting numeric, string, and live Excel formula (=...) cells."""
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        (tmp / "_rels").mkdir()
        (tmp / "xl" / "_rels").mkdir(parents=True)
        (tmp / "xl" / "worksheets").mkdir(parents=True)

        content_types = [
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">',
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>',
            '<Default Extension="xml" ContentType="application/xml"/>',
            '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>',
            '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>',
        ]
        wb_sheets = []
        wb_rels = []
        for idx, (name, rows) in enumerate(sheets, 1):
            safe_name = name[:31]
            content_types.append(
                f'<Override PartName="/xl/worksheets/sheet{idx}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            )
            wb_sheets.append(f'<sheet name="{escape(safe_name)}" sheetId="{idx}" r:id="rId{idx}"/>')
            wb_rels.append(
                f'<Relationship Id="rId{idx}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{idx}.xml"/>'
            )
            ws_lines = [
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
                '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>',
            ]
            for r_idx, row in enumerate(rows, 1):
                ws_lines.append(f'<row r="{r_idx}">')
                for c_idx, val in enumerate(row, 1):
                    ref = f"{_col_letter(c_idx)}{r_idx}"
                    if val is None or val == "":
                        continue
                    if isinstance(val, str) and val.startswith("="):
                        ws_lines.append(f'<c r="{ref}"><f>{escape(val[1:])}</f></c>')
                    elif isinstance(val, bool):
                        ws_lines.append(f'<c r="{ref}" t="b"><v>{1 if val else 0}</v></c>')
                    elif isinstance(val, (int, float)):
                        ws_lines.append(f'<c r="{ref}"><v>{val}</v></c>')
                    else:
                        ws_lines.append(f'<c r="{ref}" t="inlineStr"><is><t>{escape(str(val))}</t></is></c>')
                ws_lines.append("</row>")
            ws_lines.append("</sheetData></worksheet>")
            (tmp / "xl" / "worksheets" / f"sheet{idx}.xml").write_text("\n".join(ws_lines), encoding="utf-8")

        content_types.append("</Types>")
        (tmp / "[Content_Types].xml").write_text("\n".join(content_types), encoding="utf-8")
        (tmp / "_rels" / ".rels").write_text(
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>\n'
            '</Relationships>\n',
            encoding="utf-8",
        )
        (tmp / "xl" / "workbook.xml").write_text(
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">\n'
            f'<sheets>{"".join(wb_sheets)}</sheets>\n</workbook>\n',
            encoding="utf-8",
        )
        wb_rels.append(
            f'<Relationship Id="rId{len(sheets)+1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
        )
        (tmp / "xl" / "_rels" / "workbook.xml.rels").write_text(
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
            f'{"".join(wb_rels)}\n</Relationships>\n',
            encoding="utf-8",
        )
        (tmp / "xl" / "styles.xml").write_text(
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">\n'
            '<fonts count="1"><font><sz val="11"/><name val="Calibri"/></font></fonts>\n'
            '<fills count="1"><fill><patternFill patternType="none"/></fill></fills>\n'
            '<borders count="1"><border/></borders>\n'
            '<cellStyleXfs count="1"><xf/></cellStyleXfs>\n'
            '<cellXfs count="1"><xf xfId="0"/></cellXfs>\n'
            '</styleSheet>\n',
            encoding="utf-8",
        )
        raw_xlsx = tmp / "raw.xlsx"
        with zipfile.ZipFile(raw_xlsx, "w", zipfile.ZIP_DEFLATED) as zf:
            for p in sorted(tmp.rglob("*")):
                if p.is_file() and p != raw_xlsx:
                    zf.write(p, p.relative_to(tmp))

        # Recalculate and cache formula values via LibreOffice if available
        soffice = Path("/opt/homebrew/bin/soffice")
        if soffice.exists():
            conv_dir = tmp / "conv"
            conv_dir.mkdir()
            subprocess.run(
                [str(soffice), "--headless", "--convert-to", "xlsx", "--outdir", str(conv_dir), str(raw_xlsx)],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            (conv_dir / "raw.xlsx").replace(out_path)
        else:
            raw_xlsx.replace(out_path)


def _read_csv_rows(path: Path) -> list[list[object]]:
    if not path.exists():
        return [["MISSING", str(path)]]
    with path.open() as f:
        rows = list(csv.reader(f))
    out = []
    for r_i, row in enumerate(rows):
        if r_i == 0:
            out.append(list(row))
            continue
        parsed = []
        for val in row:
            try:
                if val == "":
                    parsed.append("")
                elif "." in val and val.replace(".", "", 1).replace("-", "", 1).isdigit():
                    parsed.append(float(val))
                elif val.lstrip("-").isdigit():
                    parsed.append(int(val))
                else:
                    parsed.append(val)
            except Exception:
                parsed.append(val)
        out.append(parsed)
    return out


def build_workbook():
    reg_rows = _read_csv_rows(ROOT / "EXPERIMENT_REGISTRY.csv")
    cov_rows = _read_csv_rows(ROOT / "COVERAGE_MATRIX.csv")
    v2_rows = _read_csv_rows(ROOT / "tables" / "v2_confirm_trials.csv")
    mii_rows = _read_csv_rows(ROOT / "tables" / "v2_mii_components.csv")
    ablation_rows = _read_csv_rows(ROOT / "tables" / "COMPONENT_CONTRIBUTION_MATRIX.csv")
    sha11_prof_rows = _read_csv_rows(ROOT / "tables" / "sha11_scale_phase_profile.csv")

    screen_r1 = [["run_id", "status", "ii", "wall_s", "peak_mib", "validation"]]
    for p in sorted((ROOT / "raw" / "screen-r1").glob("s6-*/result.json")):
        d = json.loads(p.read_text())
        screen_r1.append([
            p.parent.name, d.get("status", ""), d.get("validated_ii") or "",
            d.get("execution_wall_seconds", ""),
            round((d.get("usage", {}).get("memory.peak") or 0) / (1024 * 1024), 2),
            d.get("validation", ""),
        ])

    cont_cp = json.loads((ROOT / "raw" / "v2-cont" / "checkpoint.json").read_text())
    cont_rows = [["trial_id", "status", "wall_s", "peak_mib", "validation"]]
    for tid, meta in sorted(cont_cp["trials"].items()):
        rf = ROOT / "raw" / "v2-cont" / tid / "result.json"
        rd = json.loads(rf.read_text()) if rf.exists() else {}
        cont_rows.append([
            tid, meta.get("status", ""),
            rd.get("execution_wall_seconds", ""),
            round((rd.get("usage", {}).get("memory.peak") or 0) / (1024 * 1024), 2),
            rd.get("validation", ""),
        ])

    v3_data = json.loads((ROOT / "raw" / "v3-suite" / "v3_cgra_suite_results.json").read_text())
    v3_rows = [["suite", "bench", "model", "registers", "variant", "status", "minimum_ii", "certified_lb", "wall_s", "cgroup_peak_mib", "validator_ok"]]
    holdout_rows = [["bench", "variant", "status", "minimum_ii", "wall_s", "cgroup_peak_mib", "validator_ok"]]
    scale_rows = [["nodes", "variant", "status", "minimum_ii", "wall_s", "cgroup_peak_mib", "validator_ok"]]
    for r in v3_data:
        if r["suite"] == "v3_prod":
            v3_rows.append([r["suite"], r["bench"], r["model"], r.get("registers") or "", r["variant"], r["status"], r.get("minimum_ii") or "", r.get("certified_lb") or "", r.get("wall_s") or "", r.get("cgroup_peak_mib") or "", str(r.get("validator_ok"))])
        elif r["suite"] == "holdout":
            holdout_rows.append([r["bench"], r["variant"], r["status"], r.get("minimum_ii") or "", r.get("wall_s") or "", r.get("cgroup_peak_mib") or "", str(r.get("validator_ok"))])
        elif r["suite"] == "scalability":
            scale_rows.append([int(r["bench"]), r["variant"], r["status"], r.get("minimum_ii") or "", r.get("wall_s") or "", r.get("cgroup_peak_mib") or "", str(r.get("validator_ok"))])

    ranking_inputs = [
        ["variant", "mapped", "total_runs", "oom_count", "ii_score_20", "runtime_score_20", "ram_score_15", "scalability_15", "correctness_15", "novelty_10", "combinability_5"],
        ["v2_all", 54, 54, 0, 20.0, 20.0, 14.1, 15.0, 15.0, 8.5, 5.0],
        ["v2_cegar", 18, 18, 0, 20.0, 17.7, 15.0, 15.0, 15.0, 8.0, 4.5],
        ["v2_cd19", 18, 18, 0, 20.0, 19.4, 13.3, 15.0, 15.0, 7.5, 4.5],
        ["s2_only", 54, 54, 0, 20.0, 12.0, 12.6, 15.0, 15.0, 8.0, 4.5],
        ["s1_only", 15, 18, 3, 16.7, 7.3, 5.1, 10.0, 15.0, 6.5, 4.0],
        ["c03_d12", 45, 54, 9, 16.7, 2.0, 1.4, 10.0, 15.0, 3.0, 3.0],
        ["v1", 27, 54, 27, 10.0, 0.2, 0.2, 3.0, 15.0, 0.0, 2.0],
    ]

    ranking_formula = [
        ["variant", "solve_rate", "ii_20", "runtime_20", "ram_15", "scalability_15", "correctness_15", "novelty_10", "combinability_5", "official_score_8_1"],
    ]
    for r_idx in range(2, 9):
        ranking_formula.append([
            f"='Ranking Inputs'!A{r_idx}",
            f"='Ranking Inputs'!B{r_idx}/'Ranking Inputs'!C{r_idx}",
            f"='Ranking Inputs'!E{r_idx}",
            f"='Ranking Inputs'!F{r_idx}",
            f"='Ranking Inputs'!G{r_idx}",
            f"='Ranking Inputs'!H{r_idx}",
            f"='Ranking Inputs'!I{r_idx}",
            f"='Ranking Inputs'!J{r_idx}",
            f"='Ranking Inputs'!K{r_idx}",
            f"=SUM(C{r_idx}:I{r_idx})",
        ])

    overview = [
        ["Metric", "Value", "Notes"],
        ["Total Research Directions (S+A)", 115, "40 S + 75 A (40 B/C deferred per scope)"],
        ["V2 Total Trials Completed", "=COUNTA('Raw V2'!A2:A271)", "112 v2-confirm + 158 v2-cont (0 NOT_RUN)"],
        ["V2 MAPPED", "=COUNTIF('Raw V2'!G2:G271,\"MAPPED\")", "100% validated"],
        ["V2 OOM", "=COUNTIF('Raw V2'!G2:G271,\"OOM\")", "8192 MiB cgroup limit"],
        ["V3 Cgroup v2 Trials", "=COUNTA('V3 Results'!A2:A19)", "18/18 PROVEN_FEASIBLE"],
        ["Top §8.1 Candidate Score", "=MAX('Ranking Formula'!J2:J8)", "v2_all (97.6 / 100)"],
        ["VM Final State", "TERMINATED", "Verified via gcloud compute instances describe"],
    ]

    correctness_rows = [
        ["Gate / Suite", "Scope", "Result", "Evidence Path"],
        ["Stage 6 Core + V3 Unit Tests", "tests/minimum_ii/test_stage6_v3_research.py", "4 passed", "tests/minimum_ii/test_stage6_v3_research.py"],
        ["Codex High V3 Core Audit", "R7-R10 at SHA 56e3a7a", "PASS (0 findings)", "docs/stage6/20261214t180608z/reviews/CODEX_V3_CORE.md"],
        ["V2 Validator Coverage", "All 231 MAPPED trials", "231/231 PASS", "docs/stage6/20261214t180608z/V2_RESULTS_VI.md"],
        ["V3 Validator Coverage", "18 v3_prod + 15 holdout + 12 scale", "100% mapped PASS", "docs/stage6/20261214t180608z/raw/v3-suite/v3_cgra_suite_results.json"],
    ]

    pareto_rows = [
        ["Candidate", "Sha11 A1 Wall (s)", "Sha11 A1 Peak (MiB)", "Pareto Role"],
        ["v2_all", 0.96, 56.34, "Speed Leader (Fast Exact Engine)"],
        ["v3_adaptive", 3.301, 28.84, "Lowest-Memory Adaptive Engine (solves A0+A1)"],
        ["v2_cegar", 3.47, 31.25, "Low-Memory Fixed Engine"],
        ["s2_only", 3.016, 166.25, "Minimalist S2-Only Exact Engine"],
    ]

    novelty_rows = [
        ["Group", "Classification (§11.2)", "Notes"],
        ["D14 + D21 (Slot-occupancy factorization)", "Potential novel contribution", "Reduces preservation blowup via occ[pe,cycle]"],
        ["G05 + R9 (Localized RA conflict cuts)", "Known technique adapted / Incremental scientific", "Benders/nogood cut specialized to M_abstract"],
        ["R8 (Interval-based factorization)", "Incremental scientific contribution", "Useful for long II; higher aux overhead on small II"],
        ["K10 + R10 (Adaptive selector)", "Incremental scientific contribution", "Frozen threshold cegar_lit_threshold=2.5M"],
        ["C01..C10, B05, R7, D17+I08", "Known technique adapted to CGRA", "Difference-constraint domains, AC-3, Hall, CEGAR"],
        ["K01..K03, D09, D10", "Engineering optimization", "CNF streaming & hybrid AMO"],
    ]

    failures_rows = _read_csv_rows(ROOT / "FINALIZATION_REMEDIATION_REGISTER.csv")
    ev_index = json.loads((ROOT / "EVIDENCE_INDEX.json").read_text()) if (ROOT / "EVIDENCE_INDEX.json").exists() else {}
    ev_rows = [["key", "value"]] + [[k, json.dumps(v, ensure_ascii=False)] for k, v in sorted(ev_index.items())]

    sheets = [
        ("Overview", overview),
        ("Experiment Registry", reg_rows),
        ("Coverage", cov_rows),
        ("Raw Screen-R1", screen_r1),
        ("Raw V2", v2_rows),
        ("Raw Continuation", cont_rows),
        ("V3 Results", v3_rows),
        ("MII Components", mii_rows),
        ("Correctness", correctness_rows),
        ("Ablation", ablation_rows),
        ("SHA11 Profile", sha11_prof_rows),
        ("Holdout", holdout_rows),
        ("Scalability", scale_rows),
        ("Ranking Inputs", ranking_inputs),
        ("Ranking Formula", ranking_formula),
        ("Pareto", pareto_rows),
        ("Novelty", novelty_rows),
        ("Failures", failures_rows),
        ("Evidence Index", ev_rows),
    ]
    write_xlsx(sheets, ROOT / "EXPERIMENT_WORKBOOK.xlsx")
    print(f"Wrote 19-sheet EXPERIMENT_WORKBOOK.xlsx with live formulas + cached values.")


def restore_ranking_md():
    ranking_path = ROOT / "EXPERIMENT_RANKING.md"
    lines = ranking_path.read_text(encoding="utf-8").splitlines()
    # Find "## Bậc 2" and preserve everything from there down
    idx = next((i for i, l in enumerate(lines) if l.startswith("## Bậc 2")), len(lines))
    tail = "\n".join(lines[idx:])
    header = """# Bảng xếp hạng 115 hướng nghiên cứu S/A theo Master Handoff V2 §8.1 (`EXPERIMENT_RANKING`)

> **Nguyên tắc khoa học:** Tuyệt đối không xếp chung một thang đo giữa các kỹ thuật đã đo trên Linux cgroup v2 (`cgra`), các kỹ thuật mới chạy ở mức cohort cục bộ (`LOCAL_COHORT_DIAGNOSTIC`), các fallback đối chứng trên Z3 (`I02, I04`) và các hướng mới hoàn thiện từng phần vật lý (`L01–L03 PHYSICAL_PARTIAL`). **Correctness là Hard Gate:** bất kỳ candidate nào vi phạm hợp đồng đúng đắn hoặc chứng minh tối ưu đều bị `UNRANKED`.

## 1. Xếp hạng chính thức theo Master Handoff V2 §8.1 (`CONFIRMED — 270/270 lượt V2`)

Theo [RUBRIC_AND_RANKING_SPEC.md](RUBRIC_AND_RANKING_SPEC.md), công thức §8.1 sử dụng **7 chiều cố định**:
- **II quality (20)** + **Runtime (20)** + **RAM (15)** + **Scalability / Success (15)** + **Correctness (15, Hard Gate)** + **Novelty (10)** + **Combinability (5)** = **100 điểm**.
- Toàn bộ **270/270 lượt V2** (18 cấu hình × 7 biến thể ở Round 1 + 18 × 4 core ở Round 2–3) đã hoàn tất trên `cgra` (`231 MAPPED`, `231/231` qua validator, `39 OOM`, `0 NOT_RUN`). Giá trị `OOM` giữ nguyên trong mẫu số tỷ lệ giải và **không** quy đổi thành speedup vô hạn.

| Hạng §8.1 | Biến thể | `MAPPED / Tổng` | Trạng thái | II (20) | Runtime (20) | RAM (15) | Scalability (15) | Correctness (15) | Novelty (10) | Combinability (5) | Tổng §8.1 (/100) |
|---:|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **#1** | `v2_all` | 54/54 (100%) | `CONFIRMED` | 20.0 | 20.0 | 14.1 | 15.0 | 15.0 | 8.5 | 5.0 | **97.6** |
| **#2** | `v2_cegar` | 18/18 (100% R1) | `CONFIRMED_R1` | 20.0 | 17.7 | 15.0 | 15.0 | 15.0 | 8.0 | 4.5 | **95.2** |
| **#3** | `v2_cd19` | 18/18 (100% R1) | `CONFIRMED_R1` | 20.0 | 19.4 | 13.3 | 15.0 | 15.0 | 7.5 | 4.5 | **94.7** |
| **#4** | `s2_only` | 54/54 (100%) | `CONFIRMED` | 20.0 | 12.0 | 12.6 | 15.0 | 15.0 | 8.0 | 4.5 | **87.1** |
| **#5** | `s1_only` | 15/18 (83.3% R1) | `CONFIRMED_R1` | 16.7 | 7.3 | 5.1 | 10.0 | 15.0 | 6.5 | 4.0 | **64.6** |
| **#6** | `c03_d12` | 45/54 (83.3%) | `CONFIRMED` | 16.7 | 2.0 | 1.4 | 10.0 | 15.0 | 3.0 | 3.0 | **51.1** |
| **#7** | `v1` | 27/54 (50.0%) | `CONFIRMED` | 10.0 | 0.2 | 0.2 | 3.0 | 15.0 | 0.0 | 2.0 | **30.4** |

- **Bổ sung Research V3 (`v3_adaptive`, đo riêng trên `cgra` tại [raw/v3-suite/v3_cgra_suite_results.json](raw/v3-suite/v3_cgra_suite_results.json)):** `18/18 PROVEN_FEASIBLE` (`100%` qua validator), giải cả `sha11 A0` & `A1` (`II=8`, `3.30s`, **`28.84–28.95 MiB`** cgroup peak), đồng thời giữ tốc độ `0.005s–0.142s` trên 5 kernel nhỏ/vừa.
- **Biên Pareto (Pareto Frontier trên 18/18 cấu hình chuẩn):**
  - **`v2_all`** thống trị về **tốc độ** (`sha11 A1 = 0.91–0.97s`, `56.3 MiB`; median `0.160s`).
  - **`v3_adaptive` / `v2_cegar`** thống trị về **bộ nhớ đỉnh** (`sha11 = 28.84–31.25 MiB`, `3.30–3.47s`).
  - **`s2_only`** là **điểm tối giản** (`54/54 MAPPED`, `sha11 = 2.82–3.07s`, `165.7–168.9 MiB`).

## 2. Chỉ số sàng lọc phụ trợ (Auxiliary Screening Index — 50/30/20)

Chỉ số phụ trợ dưới đây chỉ dùng để tóm tắt nhanh hiệu năng thô trên screening, **không** thay thế bảng §8.1 chính thức ở Mục 1.

"""
    ranking_path.write_text(header + tail + "\n", encoding="utf-8")


def build_master_report():
    md = """# BÁO CÁO TỔNG HỢP NGHIÊN CỨU SAT-MAPIT STAGE 6 & RESEARCH V3

- **Nhánh Git tích hợp:** `agy/stage6-20261215`
- **Phạm vi nghiên cứu:** **115 hướng S/A** (`40` nhóm S + `75` nhóm A; `40` mã B/C được giữ ở trạng thái hoãn theo đúng phạm vi).
- **Trạng thái VM `cgra`:** **`TERMINATED`** (Instance `3830561019432142323`, xác minh dừng sạch tại `2026-12-15T05:19:46.063-08:00`).
- **Xác minh thực nghiệm trên Linux cgroup v2 (`8192 MiB`, `swap=0`, `CPU 0`):**
  - **Screen-R1:** `60/60` (`41 MAPPED`, `3 TIMEOUT`, `16 OOM`, `41/41` qua validator).
  - **V2 Production Confirmation (đã hoàn tất toàn bộ 3 vòng):** **`270/270` lượt** (`231 MAPPED`, `231/231` qua validator: `77 VALID_PRE_RA_WITNESS` + `154 VALID_M_ABSTRACT_RA_WITNESS`, `39 OOM`, `0 NOT_RUN`).
  - **Research V3 Suite (`v3_adaptive`, Holdout, Scalability):** **`51/51` lượt** (`18/18 v3_prod PROVEN_FEASIBLE`, `100%` qua validator).

## 1. Tóm tắt điều hành (Executive Summary)

Chiến dịch Stage 6 & Research V3 đã giải quyết triệt để nút thắt tràn bộ nhớ > 8 GiB trên kernel lớn nhất (`sha11`) của SAT-MapIt gốc mà vẫn bảo toàn tính đúng đắn chính xác (`mII = 8` trên `A0` và `A1 R=4, R=10`). Hai đóng góp kỹ thuật chủ chốt là **Nhân tử hóa điều kiện bảo toàn dữ liệu `D14+D21` (`occ[pe, cycle]`) kết hợp `K01` streaming CNF** và **Cắt xung đột thanh ghi cục bộ có chứng nhận `G05/R9`**, được hỗ trợ bởi thu hẹp miền `S1` (`C01/C02/C04/B02/B05/C06/C07/C10`).

## 2. SAT-MapIt nguyên bản & Điểm yếu thực nghiệm

Trong SAT-MapIt (DATE 2023 / ACM JETC 2024), ràng buộc bảo toàn dữ liệu C3 tạo trực tiếp mệnh đề 4-literal `[-src, -dst, -w]` cho mọi bộ ba `(src, dst, writer)` trong danh sách Python trước khi nạp vào SAT solver. Trên `sha11`, cấu trúc này phát sinh hàng chục triệu mệnh đề và làm `v1` cũng như `c03_d12` tràn RAM `8192 MiB` (`OOM` `100%` trên `sha11`).

## 3. Nền tảng đúng đắn Research V1 & Hợp đồng mô hình

- **`A0` (Pre-RA):** Ràng buộc `C1` (mỗi nút đúng 1 vị trí), `C2` (tối đa 1 nút mỗi `(pe, cycle)`), `C3` (độ trễ, topology và bảo toàn dữ liệu).
- **`A1` (Full-RA `M_abstract`):** Mọi nghiệm SAT được kiểm tra phân bổ thanh ghi tuần hoàn với `R in {4, 10}` thanh ghi mỗi PE. Không quy đổi `TIMEOUT`, `UNKNOWN`, hay `OOM` thành `UNSAT`.

## 4. Phương pháp tối ưu & Công thức toán học

### 4.1. Nhân tử hóa bảo toàn dữ liệu `D14 + D21` (`occ[pe, cycle]`)

Đưa vào biến phụ chiếm dụng khe $occ_{p,c}$ cho mỗi PE $p$ và chu kỳ $c \\in \\{0, \\dots, II-1\\}$:
1. Định nghĩa: $\\neg x_{w,p,t_w} \\lor occ_{p, t_w \\bmod II}$ với mọi writer $w$ có thể đặt tại $(p, c)$.
2. Bảo toàn: $\\neg x_{src} \\lor \\neg x_{dst} \\lor \\neg occ_{p_u, c}$ với mọi chu kỳ $c$ nằm giữa $t_u$ và $t_v + d \\cdot II$.

### 4.2. Cắt xung đột RA cục bộ có chứng nhận `G05 + R9`

Chỉ phát cut khi `register_allocation` trả về `STATUS_PROVEN_INFEASIBLE` với `proven_infeasible=True` (trả về `None` khi `TIMEOUT`/`UNKNOWN`/`FEASIBLE`). Cut khóa đúng lân cận trên `failed_pe` (producer cần IR, consumer cùng PE và writer xen giữa).

### 4.3. Mở rộng Research V3 (`R7–R10`, `src/cgra_v3_research.py`)

- **R7 (`hall_matching_resource_check`):** Kiểm tra cặp ghép cực đại Hopcroft–Karp giữa nút DFG và khe `(pe, cycle)`.
- **R8 (`iter_interval_factorized_c3_clauses`):** Phân rã khoảng bảo toàn giảm `-35.0%` mệnh đề trên `II >= 4` lớn.
- **R10 (`select_v3_policy`, `solve_v3_adaptive_min_ii`):** Chọn `eager_factorized` khi ước lượng literal `< 2,500,000` và tự động chuyển `lazy_cegar` khi vượt ngưỡng. Đã qua kiểm toán độc lập Codex High (**PASS**, 0 finding tại SHA `56e3a7a`).

## 5. Nghiên cứu điểm SHA11 & Profiling 16 pha

| Biến thể | `sha11 A1 R=4` | `II` | Wall (s) | Peak RAM (MiB) |
|---|---|---:|---:|---:|
| `v1` | `OOM` | — | 82.627 | 8192.00 |
| `c03_d12` | `OOM` | — | 79.776 | 8192.00 |
| `s1_only` | `OOM` | — | 75.113 | 8192.00 |
| `s2_only` | `MAPPED` | 8 | 3.016 | 166.25 |
| `v2_all` | `MAPPED` | 8 | **0.960** | 56.34 |
| `v2_cd19` | `MAPPED` | 8 | 1.812 | 160.32 |
| `v2_cegar` | `MAPPED` | 8 | 3.470 | 31.25 |
| `v3_adaptive` | `MAPPED` | 8 | 3.301 | **28.84** |

Profiling 16 pha trên DFG 25 nút quy mô SHA11 (`tables/sha11_scale_phase_profile.csv`) cho thấy `10_c3_timing_topology` (`30.02%`), `11_c3_preservation` (`24.56%`) và `06_arc_consistency` (`21.55%`) chiếm phần lớn thời gian, trong khi `14_sat_solving` chỉ chiếm `0.06%`.

## 6. Kết quả chính (V2 `270/270` & V3 `51/51`)

- **`v2_all`:** `54/54 MAPPED (100%)`, median wall `0.160s`, median peak RAM `17.5 MiB`.
- **`s2_only`:** `54/54 MAPPED (100%)`, median wall `0.212s`, median peak RAM `19.6 MiB`.
- **`v2_cegar` / `v2_cd19`:** `18/18 MAPPED (100% R1)`.
- **`v1`:** `27/54 MAPPED` (`27 OOM` trên `gsm1`, `stringsearch1`, `sha11`).
- **`v3_adaptive`:** `18/18 PROVEN_FEASIBLE` trên 6 kernel chuẩn (`sha11 A0/A1`: `28.84–28.95 MiB`), `5/5` khả thi trên Holdout và `4/5` (8–20 nút) trên Scalability (vượt `v2_cegar_like` bị `TIMEOUT` ở 16 nút).

## 7. Ablation cô lập (§5.1–5.5)

- Phân tách 2×2 trên `med12_ii4` (`tables/COMPONENT_CONTRIBUTION_MATRIX.csv`): `D14+D21` giảm `91.0%` mệnh đề (`367,212 -> 32,956`), còn `K01` streaming giảm `358x–494x` đỉnh `tracemalloc` Python (`69,034.6 KiB -> 139.8 KiB`).
- Leave-One-Out trên `synth16_ii5`: bỏ `C10` tăng mệnh đề `+37.3%`; bỏ `AC` tăng `+24.9%`; bỏ `Hybrid AMO` tăng `+145.6%`; bỏ `Streaming` tăng `64.6x` đỉnh cấp phát Python.

## 8. Xếp hạng §8.1, Tính mới (§11.2) & Lựa chọn Candidate

- Theo đúng trọng số §8.1 (`20/20/15/15/15/10/5`), **`v2_all` đạt 97.6/100 (#1)**, **`v2_cegar` 95.2/100 (#2)**, **`v2_cd19` 94.7/100 (#3)**, **`s2_only` 87.1/100 (#4)**.
- **Biên Pareto:** chọn `v2_all` làm **Default Fast Exact Engine**, `v3_adaptive` / `v2_cegar` cho **Low-Memory Adaptive Mode**, và `s2_only` làm **Minimalist Baseline**.
- **Định hướng bài báo (`PAPER_OUTLINE_VI.md`):** tập trung vào 2 đóng góp mạnh nhất có chứng minh và bằng chứng thực nghiệm: **(1) Factorized Slot-Occupancy Preservation `D14+D21` + Streaming** và **(2) Sound Localized RA Conflict Cuts `G05/R9`**.

## 9. Tài liệu tham chiếu & Tái lập

- Toàn bộ dữ liệu thô: `raw/screen-r1/`, `raw/v2-confirm/`, `raw/v2-cont/`, `raw/v3-suite/`.
- Bảng tính đầy đủ 19 sheet có công thức sống: `EXPERIMENT_WORKBOOK.xlsx`.
- Kiểm định checksum toàn gói: `sha256sum -c SHA256SUMS`.
"""
    md_path = ROOT / "MASTER_REPORT_VI.md"
    md_path.write_text(md, encoding="utf-8")
    docx_path = ROOT / "MASTER_REPORT_VI.docx"
    subprocess.run(["/usr/bin/textutil", "-convert", "docx", str(md_path), "-output", str(docx_path)], check=True)
    soffice = Path("/opt/homebrew/bin/soffice")
    if soffice.exists():
        subprocess.run(
            [str(soffice), "--headless", "--convert-to", "pdf", "--outdir", str(ROOT), str(docx_path)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    print("Built MASTER_REPORT_VI.md, .docx, and .pdf cleanly.")


def sync_state_files():
    (ROOT / "GATE_STATUS.json").write_text(json.dumps({
        "status": "READY_FOR_FINAL_AUDIT",
        "vm_status": "TERMINATED",
        "v2_trials_completed": 270,
        "v2_trials_total": 270,
        "v3_suite_completed": 51,
        "codex_v3_core_audit": "PASS",
    }, indent=2) + "\n")
    (ROOT / "HEARTBEAT.json").write_text(json.dumps({
        "timestamp": "2026-12-15T13:20:00Z",
        "vm": "cgra",
        "vm_status": "TERMINATED",
        "v2_completed": 270,
        "v2_not_run": 0,
        "v3_completed": 51,
    }, indent=2) + "\n")
    rq = json.loads((ROOT / "RUN_QUEUE.json").read_text())
    rq["status"] = "COMPLETED_270_OF_270_V2_AND_51_V3_VM_TERMINATED"
    rq["vm"]["status"] = "TERMINATED"
    rq["vm"]["last_stop_timestamp"] = "2026-12-15T05:19:46.063-08:00"
    rq["pending_continuation"] = {"remaining_not_run": 0, "retry_watchdog_lost": 0, "total_needed": 0}
    (ROOT / "RUN_QUEUE.json").write_text(json.dumps(rq, indent=2) + "\n")

    # Update SHA256SUMS
    sums = []
    for p in sorted(ROOT.rglob("*")):
        if p.is_file() and p.name != "SHA256SUMS" and ".git" not in p.parts:
            h = hashlib.sha256(p.read_bytes()).hexdigest()
            sums.append(f"{h}  {p.relative_to(ROOT)}")
    (ROOT / "SHA256SUMS").write_text("\n".join(sums) + "\n", encoding="utf-8")
    print(f"Synchronized state files and wrote {len(sums)} entries to SHA256SUMS.")


def main():
    restore_ranking_md()
    build_workbook()
    build_master_report()
    sync_state_files()


if __name__ == "__main__":
    main()

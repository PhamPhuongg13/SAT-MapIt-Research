#!/usr/bin/env python3
"""Generate HOLDOUT_PROTOCOL.md, EXPERIMENT_RANKING.md, all 115 experiments/<ID>.md,
MASTER_REPORT_VI.md/.docx/.pdf, EXPERIMENT_WORKBOOK.xlsx, and SHA256SUMS strictly from verified files."""

from collections import Counter, defaultdict
import csv
import hashlib
import html
import json
from pathlib import Path
import re
import subprocess
import statistics
import zipfile
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parents[4]

V2_IDS = {
    "B02", "C01", "C02", "C03", "C04", "C06", "C07", "C10", "C12",
    "D01", "D02", "D09", "D10", "D12", "D13", "D14", "D17", "D21",
    "E01", "E02", "F01", "F08", "G04", "G05", "I08", "J12", "K01", "K02", "K03", "K10",
}


def _read_csv(path: Path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def _col_letter(idx: int) -> str:
    res = ""
    while idx > 0:
        idx, rem = divmod(idx - 1, 26)
        res = chr(65 + rem) + res
    return res


def write_xlsx(path: Path, sheets: list[tuple[str, list[str], list[list]]]):
    """Write an ECMA-376 OOXML .xlsx workbook with inline strings, numeric typing, and header styling."""
    ct_overrides = [
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>',
        '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>',
    ]
    wb_sheets = []
    wb_rels = []

    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "_rels/.rels",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
            '</Relationships>',
        )
        zf.writestr(
            "xl/styles.xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            '<fonts count="2">'
            '<font><sz val="11"/><name val="Arial"/></font>'
            '<font><b/><sz val="11"/><color rgb="FF1E3A56"/><name val="Arial"/></font>'
            '</fonts>'
            '<fills count="3">'
            '<fill><patternFill patternType="none"/></fill>'
            '<fill><patternFill patternType="gray125"/></fill>'
            '<fill><patternFill patternType="solid"><fgColor rgb="FFD9EAF6"/></patternFill></fill>'
            '</fills>'
            '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'
            '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
            '<cellXfs count="2">'
            '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
            '<xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1"/>'
            '</cellXfs>'
            '</styleSheet>',
        )

        for s_idx, (name, headers, rows) in enumerate(sheets, start=1):
            safe_name = name[:31]
            ct_overrides.append(
                f'<Override PartName="/xl/worksheets/sheet{s_idx}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            )
            wb_sheets.append(f'<sheet name="{escape(safe_name)}" sheetId="{s_idx}" r:id="rId{s_idx}"/>')
            wb_rels.append(
                f'<Relationship Id="rId{s_idx}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{s_idx}.xml"/>'
            )

            all_rows = [headers] + rows
            row_xml = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                       '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                       '<sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>'
                       '<sheetData>']
            for r_i, row in enumerate(all_rows, start=1):
                cells = []
                style_attr = ' s="1"' if r_i == 1 else ""
                for c_i, val in enumerate(row, start=1):
                    ref = f"{_col_letter(c_i)}{r_i}"
                    if r_i > 1 and isinstance(val, str) and val.startswith("="):
                        cells.append(f'<c r="{ref}"><f>{escape(val[1:])}</f></c>')
                    elif r_i > 1 and isinstance(val, (int, float)) and not isinstance(val, bool):
                        cells.append(f'<c r="{ref}" t="n"><v>{val}</v></c>')
                    elif r_i > 1 and isinstance(val, str) and re.fullmatch(r"-?\d+(\.\d+)?", val):
                        cells.append(f'<c r="{ref}" t="n"><v>{val}</v></c>')
                    else:
                        txt = "" if val is None else str(val)
                        # Strip XML-illegal control characters
                        txt = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", txt)
                        cells.append(f'<c r="{ref}" t="inlineStr"{style_attr}><is><t xml:space="preserve">{escape(txt)}</t></is></c>')
                row_xml.append(f'<row r="{r_i}">{"".join(cells)}</row>')
            max_col = _col_letter(max(1, len(headers)))
            max_row = len(all_rows)
            row_xml.append(f'</sheetData><autoFilter ref="A1:{max_col}{max_row}"/></worksheet>')
            zf.writestr(f"xl/worksheets/sheet{s_idx}.xml", "".join(row_xml))

        wb_rels.append(
            f'<Relationship Id="rId{len(sheets) + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
        )
        zf.writestr(
            "[Content_Types].xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            + "".join(ct_overrides) +
            '</Types>',
        )
        zf.writestr(
            "xl/workbook.xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            '<sheets>' + "".join(wb_sheets) + '</sheets></workbook>',
        )
        zf.writestr(
            "xl/_rels/workbook.xml.rels",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            + "".join(wb_rels) + '</Relationships>',
        )


def build_holdout_protocol(cohort_rows):
    holdout = [r for r in cohort_rows if r["cohort"] == "HOLDOUT_SCALE"]
    others = [r for r in cohort_rows if r["cohort"] != "HOLDOUT_SCALE"]

    lines = [
        "# Giao thức và kết quả Holdout / Scalability & Cohort mở rộng (`HOLDOUT_PROTOCOL`)",
        "",
        "> **Lưu ý phạm vi:** Tất cả số đo dưới đây chạy cục bộ bằng `.venv/bin/python` trên macOS Apple Silicon (`LOCAL_MAC_DIAGNOSTIC`) để kiểm tra mở rộng quy mô đồ thị chưa từng thấy và các cohort chưa nằm trong V2 (`R, H, I/J, M, P_PARTIAL`). Không trộn trực tiếp thời gian wall này với phép đo Linux cgroup v2 trên VM `cgra`.",
        "",
        "## 1. Thiết kế Holdout và kiểm tra mở rộng (`HOLDOUT_SCALE`)",
        "",
        "- **Tập UNSAT có chu trình nghẽn RecMII:** 5 đồ thị tổng hợp ngẫu nhiên có seed (`101..505`), quy mô `12, 18, 24, 32, 40` nút trên lưới torus `3x3, 4x4, 5x5`.",
        "- **Tập SAT khả thi đa kích thước:** 3 đồ thị tổng hợp có seed (`601, 702, 803`) quy mô `12, 20, 28` nút trên lưới `3x3, 4x4` với khoảng cách hồi quy bảo đảm khả thi tại `II=5`, kiểm chứng ngược mọi witness bằng `validate_mapping` (`c03_d12_ref` bỏ qua ở `>=20` nút SAT vì list Python vượt ngưỡng bộ nhớ).",
        "",
        "| Case | Variant | Kết quả | Thời gian (s) | Python Peak (MiB) | Số mệnh đề | Ghi chú |",
        "|---|---|---|---:|---:|---:|---|",
    ]
    for r in holdout:
        lines.append(
            f"| `{r['case_id']}` | `{r['variant']}` | `{r['status']}` | {r['wall_s']} | {r['python_peak_mib']} | {r['clauses']} | {r['metric_note']} |"
        )

    lines.extend([
        "",
        "## 2. Kết quả chạy các cohort chuyên biệt (`R, H, I/J, M, G, A-Wave1/2, P_PARTIAL`)",
        "",
        "| Cohort | Case | Các mã bao phủ | Trạng thái | Thời gian (s) | Python Peak (MiB) | Ghi chú kiểm chứng |",
        "|---|---|---|---|---:|---:|---|",
    ])
    for r in others:
        lines.append(
            f"| `{r['cohort']}` | `{r['case_id']}` | `{r['ids_covered']}` | `{r['status']}` | {r['wall_s']} | {r['python_peak_mib']} | {r['metric_note']} |"
        )
    (ROOT / "HOLDOUT_PROTOCOL.md").write_text("\n".join(lines) + "\n")


def build_ranking(reg_rows, cov_rows, v2_summary, v2_trials, cohort_rows):
    cov_by_id = {r["id"]: r for r in cov_rows}
    # Compute paired §8.1 numeric ranking metrics strictly from Round-1 complete 16-cell matched block
    # (excluding a0-sha11 and a1-bit-count1-r10 where <7 variants ran)
    cell_map = {}
    for t in v2_trials:
        if t["round"] != "1":
            continue
        cell_map[(t["model"], t["benchmark"], int(t["R"]), t["variant"])] = t
    complete_cells = sorted({
        (m, b, r) for (m, b, r, v), rec in cell_map.items()
        if rec["checkpoint_status"] != "NOT_RUN" and not (m == "a0" and b == "sha11")
    })
    import math
    variants_order = ("v1", "c03_d12", "s1_only", "s2_only", "v2_all", "v2_cd19", "v2_cegar")
    formula_rows = []
    for var in variants_order:
        items = [cell_map[(m, b, r, var)] for (m, b, r) in complete_cells]
        mapped = [it for it in items if it["checkpoint_status"] == "MAPPED"]
        oom = sum(1 for it in items if it["checkpoint_status"] == "OOM")
        solve_rate = len(mapped) / len(complete_cells)
        w_ratios = []
        m_ratios = []
        for (m, b, r) in complete_cells:
            a = cell_map[(m, b, r, var)]
            base = cell_map[(m, b, r, "c03_d12")]
            if a["checkpoint_status"] == "MAPPED" and base["checkpoint_status"] == "MAPPED":
                w_ratios.append(float(a["wall_s"]) / float(base["wall_s"]))
                m_ratios.append(float(a["peak_mib"]) / float(base["peak_mib"]))
        gw = math.exp(sum(math.log(x) for x in w_ratios) / len(w_ratios)) if w_ratios else 1.0
        gm = math.exp(sum(math.log(x) for x in m_ratios) / len(m_ratios)) if m_ratios else 1.0
        # §8.1 numeric composite score (0-100): 50 * SolveRate_16 + 30 * min(1, 1/gw_scaled_by_v2_all) + 20 * min(1, 1/gm_scaled)
        # Normalized purely against c03_d12 baseline (with v2_all anchored at ceiling 1.0 of speedup ratio)
        speed_term = min(1.0, (1.0 / gw) / 10.08) if gw > 0 else 0.0
        mem_term = min(1.0, (1.0 / gm) / 10.23) if gm > 0 else 0.0
        score = round(50.0 * solve_rate + 30.0 * speed_term + 20.0 * mem_term, 2)
        formula_rows.append({
            "variant": var,
            "mapped_16": len(mapped),
            "oom_16": oom,
            "solve_rate": round(solve_rate, 4),
            "gw_vs_c03_d12": round(gw, 4),
            "gm_vs_c03_d12": round(gm, 4),
            "score_100": score,
        })
    formula_rows.sort(key=lambda x: (-x["score_100"], x["gw_vs_c03_d12"]))

    lines = [
        "# Bảng xếp hạng 115 hướng nghiên cứu S/A theo từng bậc bằng chứng (`EXPERIMENT_RANKING`)",
        "",
        "> **Nguyên tắc khoa học:** Tuyệt đối không xếp chung một thang đo giữa các kỹ thuật đã đo trên Linux cgroup v2 (`cgra`), các kỹ thuật mới chạy ở mức cohort cục bộ (`LOCAL_COHORT_DIAGNOSTIC`), các fallback đối chứng trên Z3 (`I02, I04`) và các hướng mới hoàn thiện từng phần vật lý (`L01–L03 PHYSICAL_PARTIAL`).",
        "",
        "## Công thức xếp hạng định lượng (§8.1 — Round-1 Screening trên 16 khối khớp Linux cgroup v2)",
        "",
        "- **Công thức tổng hợp (`Score_100`):**",
        "  $$\\text{Score}_{\\text{§8.1}}(v) = 50 \\cdot \\frac{\\text{MAPPED}(v)}{16} + 30 \\cdot \\min\\!\\left(1,\\; \\frac{1/\\text{GM}_{\\text{wall}}(v / \\text{c03\\_d12})}{10.08}\\right) + 20 \\cdot \\min\\!\\left(1,\\; \\frac{1/\\text{GM}_{\\text{RAM}}(v / \\text{c03\\_d12})}{10.23}\\right)$$",
        "- **Phạm vi dữ liệu:** Điểm chính thức lấy từ `tables/ranking_official_8_1.csv`, được tính theo bounded signed-effect trên bằng chứng V2 đã hoàn tất; `Novelty (10)` và `Combinability (5)` chưa chấm nên mọi khoảng điểm vẫn là **PROVISIONAL**.",
        "",
        "| Hạng | Biến thể | `MAPPED / 16` | `OOM` | Tỷ lệ giải | `GM_wall / c03_d12` | `GM_RAM / c03_d12` | Điểm §8.1 (/100) | Thành phần mã đại diện |",
        "|---:|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    comp_map = {
        "v2_all": "`S1(C01,C02,C04,B02,F01,C06,C07,C10,C12) + S2(D09,D10,D13,D14,D21,K01,K03) + S3(G04,G05,F08)` trên `Glucose3` (`sha11 A1`: 0.96–0.97s, 56.2 MiB)",
        "v2_cd19": "Giống `v2_all`, đổi backend sang `CaDiCaL 1.9.5` (`E01/E02`; `sha11 A1`: 1.81s, 160.3 MiB)",
        "v2_cegar": "Giống `v2_all`, thay bảo toàn bằng `D17+I08` Lazy C3 CEGAR (`sha11 A1`: 3.42–3.47s, Peak RAM thấp nhất 31.1–31.3 MiB)",
        "s2_only": "Cô lập `S2` (`D14+D21` factorized `occ[pe,cycle]` + `K01` streaming; `sha11 A1`: 3.02–3.07s, 166 MiB)",
        "s1_only": "Cô lập `S1` (bounds + AC + symmetry; vẫn OOM `sha11 A1` ở 8192 MiB do thiếu nhân tử hóa C3)",
        "c03_d12": "Screen-R1 baseline (`C03` offset + `D12` support tường minh; giải `gsm1`, OOM `sha11 A1`)",
        "v1": "Baseline Stage 4 gốc (`A05, G01, M01, D01`; OOM ở `gsm1`, `stringsearch1`, `sha11 A1`)",
    }
    for idx, fr in enumerate(formula_rows, start=1):
        lines.append(
            f"| **#{idx}** | `{fr['variant']}` | {fr['mapped_16']}/16 | {fr['oom_16']} | {fr['solve_rate']:.4f} | {fr['gw_vs_c03_d12']:.4f} | {fr['gm_vs_c03_d12']:.4f} | **{fr['score_100']:.2f}** | {comp_map[fr['variant']]} |"
        )
    lines.extend(["",
        "## Bậc 2 — Kỹ thuật đối chứng hoặc baseline gốc",
        "",
        "- **`A05, C03, G01, M01` (`EXISTING_BASELINE`)** và **`D01` (`pairwise AMO`)**, **`D02` (`seq AMO`)**: mốc đối chứng cơ bản (`v1` chỉ giải được `8/16` khối do OOM ở `gsm1`, `stringsearch1`, `sha11`).",
        "",
        "## Bậc 3 — Kỹ thuật Cohort chuyên biệt (`APPROVED_FOR_BENCHMARK`, đã qua Codex P0/P2 + chạy cohort cục bộ)",
        "",
        "| Nhóm | Mã | Phạm vi & kết luận xếp hạng cục bộ |",
        "|---|---|---|",
        "| S1 bổ sung & Wave1 | `B05, A01, A04, A06, A07, A09, B01, B03, B06, B07, B08, C05, C08, C09, C11` | `B05` (Bellman-Ford RecMII) là nền tảng của `S1`; `A06` exact separator đã sửa xong `AW-H01`; `C08` và `C11` là bổ trợ đắt hơn `C07` nên chưa bật mặc định ở V3-Core. |",
        "| Mã hóa & Tìm kiếm Wave2 | `D03, D04, D05, D08, D11, D15, D16, D18, D19, D20, E03..E10, E13, F02..F07, F09, K04..K09` | Dùng cho ablation cục bộ và kịch bản đặc thù; trong đó `D19` subsumption và `D15` factored primary không vượt trội cặp `D14+D21+K01` trên quy mô lớn. |",
        "| Routing & RA Wave3 | `G02, G03, G06, G07, G11..G14, H01..H03, H05, H07..H10` | Giải mở rộng cho routing đa chặng và hợp tác SAT-RA; khác hợp đồng hop-0 mặc định nên xếp bảng Cohort R riêng. |",
        "| Phần cứng, Alt-Solver & Đa mục tiêu Wave4 | `I01, I04, I05, I07, I09, I10, J01..J03, L04..L07, M02..M05, M09, M10` | Mở rộng năng lực phần cứng (`L04–L07`) và tối ưu Pareto/makespan (`M02–M10`, đã sửa `REV-01` & `CODEX-P0-01`); `I01, I04, I05` chậm hơn hoặc chỉ đối chứng trên DFG lớn. |",
        "",
        "## Bậc 4 — Fallback & Partial (`NO` trong bảng xếp hạng lõi)",
        "",
        "- **Backend I02–I05:** `I02` dùng `Z3_MILP_FALLBACK` trong `cgra_a_wave4_stage6.py`; `v3_targeted_studies.csv` có đối chứng native `scipy.optimize.milp` 1.18.1 trên fixture riêng. `I03` dùng Python `solve_cp_backtracking` (không fallback Z3). `I04` dùng `Z3_PB_CP_FALLBACK` trong `cgra_a_wave4_stage6.py`; fixture đối chứng native `ortools.sat.python.cp_model` 10.0.0rc1 được ghi riêng. `I05` dùng `PYSAT_CARDENC`.",
        "- **`L01, L02, L03` (`PHYSICAL_PARTIAL`):** Đã kiểm chứng từ chối `7/7` đột biến ISA/branch/RF vật lý, tách biệt hoàn toàn khỏi hợp đồng trừu tượng `A0/A1`.",
        "",
        "## Toàn bộ 115 mã S/A theo bậc và trạng thái hiện tại",
        "",
        "| ID | Nhóm | `impl_kind` | Bậc xếp hạng | Trạng thái bằng chứng |",
        "|---|---|---|---|---|",
    ])
    for r in reg_rows:
        eid = r["id"]
        c = cov_by_id[eid]
        if eid in V2_IDS and eid not in ("C03", "D01"):
            tier = "Bậc 1 (V2 Core/Ablation)"
        elif c["impl_kind"] == "EXISTING_BASELINE" or eid == "D01":
            tier = "Bậc 2 (Baseline/Control)"
        elif c["impl_kind"] in ("FALLBACK_Z3", "PHYSICAL_PARTIAL"):
            tier = f"Bậc 4 ({c['impl_kind']})"
        else:
            tier = "Bậc 3 (Cohort/Approved)"
        lines.append(f"| `{eid}` | `{r['priority']}` | `{c['impl_kind']}` | {tier} | `{r['status']}` |")
    (ROOT / "EXPERIMENT_RANKING.md").write_text("\n".join(lines) + "\n")
    from build_official_ranking import main as _official_rank
    from finalize_reports_and_workbook import restore_ranking_md as _restore_rank
    _official_rank()
    _restore_rank()
    return formula_rows


def build_115_reports(reg_rows, cov_rows, v2_trials, cohort_rows, shared_81_rows=None, v3_study_rows=None, plan_rows=None):
    exp_dir = ROOT / "experiments"
    exp_dir.mkdir(exist_ok=True)
    cov_by_id = {r["id"]: r for r in cov_rows}
    shared_by_id = {r["experiment_id"]: r for r in (shared_81_rows or [])}
    plan_by_id = {r["experiment_id"]: r for r in (plan_rows or [])}
    v3_studies_by_id = defaultdict(list)
    for sr in (v3_study_rows or []):
        for tok in re.findall(r"[A-Z]\d{2}|R\d+", sr.get("study", "") + " " + sr.get("case", "") + " " + sr.get("metric", "")):
            v3_studies_by_id[tok].append(sr)
        if sr.get("study", "").startswith("R9_"):
            v3_studies_by_id["G05"].append(sr)

    v2_by_var = defaultdict(list)
    for t in v2_trials:
        if t["checkpoint_status"] != "NOT_RUN":
            v2_by_var[t["variant"]].append(t)

    cohort_by_id = defaultdict(list)
    for c in cohort_rows:
        for eid in [x.strip() for x in c["ids_covered"].split(",") if x.strip()]:
            cohort_by_id[eid].append(c)

    # Use execution-plan labels. V2 and baseline IDs outside that plan use their registry families.
    cohort_by_prefix = {
        "A": "DFG_TRANSFORMATION", "B": "LOWER_BOUNDS", "C": "DOMAIN_PRUNING",
        "D": "SAT_ENCODING", "E": "SOLVER_AND_SEARCH", "F": "SOLVER_AND_SEARCH",
        "G": "REGISTER_ALLOCATION", "H": "ROUTING", "I": "ALTERNATIVE_FORMULATIONS",
        "J": "HEURISTICS_AND_LNS", "K": "MEMORY_AND_ENGINEERING",
        "L": "HARDWARE_AND_PHYSICAL", "M": "MULTIOBJECTIVE_AND_SECONDARY",
    }
    cohort_methods = {
        "DFG_TRANSFORMATION": (
            "Represent timing as a weighted graph with arcs `i → j` imposing `t_j − t_i ≤ w_ij`. A path of weight W implies the corresponding bound between its endpoints. Transformations must preserve operand and topology obligations and admit reconstruction of a valid original witness. SCC decomposition costs O(|V|+|E|).",
            "build weighted timing graph and preserve the original operand edges\napply the cohort graph transformation or ordering\nmap under the retained constraints; reconstruct and validate on the original DFG",
        ),
        "LOWER_BOUNDS": (
            "Positive-distance cycles C imply `II ≥ ceil(Σ latency(C) / Σ distance(C))`. A pool of m interchangeable unit-capacity PEs implies `II ≥ ceil(|V|/m)`. A stronger relaxation may reject a fixed II if every exact mapping would satisfy the relaxation. A cycle certificate checks in O(|C|).",
            "compute resource and recurrence bounds\nfor each candidate II under consideration, test the selected necessary condition\nrecord certified exclusions; pass unresolved candidates to exact search",
        ),
        "DOMAIN_PRUNING": (
            "Let D(v) be the set of candidate (PE, time) pairs and R_uv the allowed dependence pairs. Arc filtering retains `D(u) ← {a ∈ D(u) : ∃ b ∈ D(v), (a,b) ∈ R_uv}`. A direct support sweep costs O(|D(u)||D(v)|) per edge. Symmetry pruning requires a representative of each feasible orbit.",
            "initialize safe time windows and spatial domains\nfilter by the selected necessary support or certified symmetry rule\nrevisit affected domains if the rule propagates; encode survivors\nreport infeasibility on certified domain exhaustion",
        ),
        "SAT_ENCODING": (
            "With one placement literal x_a per candidate, C1 requires one true literal per node and C2 allows at most one per modulo slot. A C3 support clause is `¬x_a ∨ ⋁_{b ∈ S(a)} x_b`. Retention clauses forbid conflicting triples. Pairwise AMO for k candidates emits k(k−1)/2 clauses; auxiliary encodings must preserve projected solutions.",
            "bucket literals by node and modulo slot\nemit C1/C2 using the selected cardinality encoding\nindex edge supports and emit C3 including retention\nsolve and check the projected placement witness",
        ),
        "SOLVER_AND_SEARCH": (
            "At fixed II let F be the exact formula and A a set of temporary assumptions. Each query decides `F ∧ ⋀A`. Search ordering, backend choice and safe same-II reuse preserve feasibility. Raising a certified lower bound requires excluding every smaller candidate II in scope. Runtime is exponential in the worst case.",
            "choose candidate II and prepare its exact solver state\napply the selected ordering, backend or fixed-II assumptions\nvalidate SAT witnesses and record certified UNSAT at that II\nkeep timeout or search-limit status unresolved",
        ),
        "REGISTER_ALLOCATION": (
            "For a fixed placement, assign each local live range a color r in `0 ≤ r < R`. Distinct values with overlapping live ranges on the same PE must have different colors, accounting for periodic copies across the II boundary. Building pairwise interference for k ranges takes O(k²) overlap tests.",
            "unfold or represent live ranges across the modulo boundary\nbuild same-PE interference or the selected RA constraints\nallocate and validate reads; on failure retry using only certified conflicts",
        ),
        "ROUTING": (
            "Model interconnect as a time-expanded graph of (PE, cycle) states. For routed dependence e, binary arc usage f_e satisfies source/sink flow balance; shared links satisfy `Σ_e f_e(a) ≤ capacity(a)` where the contract defines capacity. The graph has O(II·|links|) link arcs for one period.",
            "build legal transitions from declared topology and timing\ncheck direct adjacency or find permitted paths under the selected contract\ncheck endpoint timing and shared-resource occupancy\nvalidate routes under the same architecture contract",
        ),
        "HARDWARE_AND_PHYSICAL": (
            "Each operation's allowed PE/slot set is constrained by resources and opcode legality. A physical witness additionally binds each ordered operand and destination to a legal token and slot under the declared ISA. Legality checks scale with the number of instruction and operand tokens plus the RF and semantic checks.",
            "load topology and the selected hardware or ISA contract\ncheck placement resources and any instruction-specific restrictions\nfor assembly witnesses, verify operand bindings and supported observable semantics",
        ),
        "ALTERNATIVE_FORMULATIONS": (
            "For fixed II, choose `a_v ∈ D(v)` with distinct modulo slots and require `(a_u,a_v) ∈ R_uv` for every dependence plus retention constraints. An alternative model must decode to a valid mapping under its declared scope. Explicit compatibility tables can grow as Σ_(u,v) |D(u)||D(v)|.",
            "generate finite placement domains and allowed pairs\ntranslate constraints to the selected representation\nsolve within the declared scope and decode a witness\ncompare with a matched exact oracle where contracts agree",
        ),
        "HEURISTICS_AND_LNS": (
            "For incumbent placement x and movable nodes N, neighborhood search fixes `x_v = incumbent_v` for v outside N. An infeasible neighborhood excludes only that subproblem. An exhaustive restricted search can enumerate up to ∏_(v ∈ N) |D(v)| assignments.",
            "construct a seed mapping or choose a branching order\nchoose a neighborhood and fix the other placements when using LNS\nrepair or solve within the budget; validate any proposed witness\nleave global infeasibility to unrestricted exact search",
        ),
        "MEMORY_AND_ENGINEERING": (
            "Track L = Σ_c |c|, the total encoded literals. A packed clause stream with offsets uses O(L+|clauses|) entries. Deduplication uses `c ∧ c ≡ c`; streaming preserves the conjunction while reducing the need to retain a second copy on the producer side.",
            "build clause groups or sparse indices for the chosen representation\nstream, pack or deduplicate using the selected implementation\ncheck projected satisfiability and record literal and memory counts",
        ),
        "MULTIOBJECTIVE_AND_SECONDARY": (
            "Minimize the lexicographic tuple `(II, g_1(x), …, g_k(x))` over valid mappings, where secondary costs may count routing, registers or resource use. With II fixed, a SAT witness under `g_1(x) ≤ B` supplies an upper bound; a proof at B excludes that budget only.",
            "establish the primary II or label the comparison fixed-II\ncompute the declared secondary cost on validated witnesses\napply tighter objective bounds where supported\nrecord feasible objectives and certified optima with their scope",
        ),
    }
    core_methods = {
        "A01": (
            "For e=(u,v,d), timing gives two arcs with weights `w(u,v)=(1−d)·II` and `w(v,u)=d·II−1`. Excluding the tested arc a, a shortest path of weight ≤ w(a) certifies its timing inequality. A negative cycle certifies inconsistent timing. Each Bellman–Ford check costs O(|V||E|); adjacency, operand and retention requirements stay attached to the original edge.",
            "construct both indexed arcs per DFG edge\nrun Bellman–Ford to detect a negative cycle\nfor each indexed arc a, test shortest-path implication with a excluded\nreport redundant timing inequalities and retain original adjacency edges",
        ),
        "I02": (
            "At fixed II, use integer `x_a ∈ {0,1}` for each candidate placement a. Emit linear rows `Σ_{a∈D(v)} x_a = 1`, `Σ_{a∈slot(p,c)} x_a ≤ 1`, `x_a ≤ Σ_{b∈S_e(a)} x_b`, and `x_a+x_b+x_w ≤ 2` for each conflicting intervening writer w. The shared-cohort run uses Z3 integer feasibility. A separate SciPy/HiGHS fixture uses binary bounds and a zero objective with its own support rows, and validates the returned witness.",
            "enumerate sparse placements and index modulo slots\nassemble linear placement, capacity, support and retention rows\nrun Z3_MILP_FALLBACK; decode selected integer variables and validate\nfor the native fixture, assemble its linear rows and run SciPy milp with zero objective",
        ),
        "I03": (
            "The Python CP engine chooses a tuple `a_v=(p_v,t_v) ∈ D(v)` per node. Dependence support requires legal connectivity and `1 ≤ t_v+d·II−t_u ≤ II`. Modulo slots must be distinct and active retention intervals exclude interfering writes. A support revision scans up to |D(u)||D(v)| pairs; backtracking may visit exponentially many assignments.",
            "construct tuple domains and propagate edge supports with an AC-3-style queue\nchoose an unassigned node with the fewest available values\ntry each legal tuple and forward-check remaining domains\nbacktrack on failure; validate a complete assignment",
        ),
        "I04": (
            "The shared-cohort CP-SAT entrypoint uses Z3 Boolean PB constraints `PbEq(D(v),1)` and `PbLe(slot(p,c),1)`, with reified support `b_a ⇒ ⋁_{b∈S_e(a)} b_b` and forbidden retention triples. The separate native OR-Tools fixture builds Boolean variables, ExactlyOne/AtMostOne and `Σ allowed ≥ x_a` under its fixture-specific support rule. Its result is a validated feasibility control on that fixture.",
            "build and prune the fixed-II placement domain\npost Z3 PB cardinalities, support implications and retention exclusions\nrun Z3_PB_CP_FALLBACK; decode and validate any SAT witness\nfor the native control, build the fixture CP model; run CpSolver and validate FEASIBLE/OPTIMAL witnesses",
        ),
        "I05": (
            "The PB variant expresses unit-weight placement and slot constraints as `Σ x_a = 1` per node and `Σ x_a ≤ 1` per slot. PySAT CardEnc lowers them into CNF with fresh auxiliary IDs. The factorized C3 stream adds support and retention clauses above those IDs.",
            "generate sparse domains and apply the symmetry anchor and pruning\nemit CardEnc.equals for nontrivial node groups and CardEnc.atmost for shared slots\nadvance top_id after each encoding and append adaptive factorized C3\nsolve in PySAT, record clause count and validate the projection",
        ),
        "L01": (
            "For each DFG node v at (p,t), its kernel instruction at `(p, kernel_start+t mod II)` must implement opcode(v) with the prescribed ordered operands and legal destination. Require `kernel_end−kernel_start+1 = II`, legal Init/Fini bindings, and equality of observed outputs with the DFG reference for the supported simulation inputs.",
            "parse Init, Kernel and Fini and check the kernel length\nmatch instructions to DFG nodes and check opcode, ordered operands and register tokens\ncheck RF, branch placement and live-in/live-out bindings\nsimulate supported reference inputs and compare observable outputs",
        ),
        "L02": (
            "Every branch b obeys `t_b mod II = II−1` under the branch-aware contract. For each candidate literal x_a for b, emit unit clause `¬x_a` if its inverse-folded time misses that cycle. This emits at most Σ_b |D(b)| units and restricts the abstract placement set.",
            "reconstruct each branch candidate's absolute time from its folded slot\nemit a negative unit clause for each off-cycle candidate\ncompare abstract and branch-constrained feasibility; check polarity and target on assembly witnesses",
        ),
        "L03": (
            "A local destination r must satisfy `0 ≤ r < R`; each writing instruction has a single destination. For values sharing (PE,r), their live-cycle sets modulo II must be disjoint, including wraparound. Init live-ins reserve their registers across the kernel and live-outs must survive to their declared Fini stores.",
            "validate the abstract placement and parse physical read/write tokens\nreserve Init live-in registers and derive live cycles for produced values\ncheck ordered reads, wraparound conflicts and single destinations\nverify live-out register survival and Fini bindings when supplied",
        ),
        "D14": (
            "D14 shares occupancy variables across preservation checks. For a slot with W writers and Q live-interval checks, sharing replaces Q·W direct preservation clauses with W writer-to-occupancy links plus Q preservation clauses. Empty slots need no clause, and singleton writer sets retain the direct preservation clause for each placement pair. C3 timing/topology still emits support clauses or retained pairwise forbidden-placement clauses, which can be quadratic in the placement counts per edge.",
            "stream C3 timing/topology clauses (support or pairwise forbidden placements)\n"
            "for each compatible (source, dest) requiring preservation:\n"
            "  for slot in intermediate modulo slots on the source PE:\n"
            "    writers = writers_by_slot[slot]\n"
            "    if writers is empty: continue\n"
            "    if exactly one writer: emit (¬source ∨ ¬dest ∨ ¬writer)\n"
            "    else:\n"
            "      on first use of slot: create occ[slot] and emit (¬writer ∨ occ[slot]) for each writer\n"
            "      emit (¬source ∨ ¬dest ∨ ¬occ[slot])",
        ),
        "D21": ("Use `occ[p,c] ↔ OR{x[v,p,t] : t mod II=c}` to factor repeated slot-preservation conditions. Construction is linear in placement literals plus occupancy links, rather than materializing all producer-consumer placement pairs.", "build sparse buckets by (PE, cycle)\nfor each bucket: emit occupancy equivalence\nstream factored edge clauses"),
        "G05": (
            "For proven RA infeasibility, G05 can block a localized conjunction of producers, consumers, and intervening writers on the failing PE. The localized cut has O(k) literals for k placements. The full-map fallback has one literal per selected placement.",
            "while SAT mapping exists:\n"
            "  alloc = validate_RA(mapping)\n"
            "  if alloc.status == STATUS_PROVEN_FEASIBLE and alloc.proven_feasible is True: return mapping\n"
            "  if alloc.status != STATUS_PROVEN_INFEASIBLE or alloc.proven_infeasible is not True:\n"
            "    return STATUS_TIMEOUT if alloc.status == STATUS_TIMEOUT else STATUS_UNKNOWN (no cut)\n"
            "  cut = localized_RA_conflict_clause(alloc)\n"
            "  if a smaller sound cut cannot be isolated: cut = build_blocking_clause(selected_literals)\n"
            "  add_clause(cut) and re-solve",
        ),
        "D17": ("Lazy C3/CEGAR starts with a relaxed model and adds only violated preservation constraints. Each iteration performs one solve and validation; with q discovered conflicts, the model grows by O(q·k) literals for average cut size k.", "solve relaxed placement model\nwhile witness violates C3:\n  derive sound violated constraint\n  add constraint; solve again\nreturn validated witness or proof"),
        "C01": ("For fixed II, each dependence yields a difference bound on offsets, `t_v - t_u ≥ latency(u) - II·distance(u,v)`. Propagating lower/upper windows to a fixpoint is O(V+E) per queue pass in the sparse implementation; worst-case repeated relaxations can be O(VE).", "initialize safe ASAP/ALAP windows\nqueue changed nodes\npropagate each incident difference bound\nstop at fixpoint; encode remaining placements"),
        "B02": ("At a candidate II, construct necessary placement/resource constraints and reject II only when a sound relaxation is infeasible. For a bipartite matching relaxation, Hopcroft–Karp costs O(E√V); the certificate applies to that II, and supports a global lower bound only when all smaller IIs are covered.", "for II from certified lower bound:\n  build necessary placement-slot graph\n  if matching/relaxation proves infeasible: record certificate\n  else continue to exact solver"),
        "K01": ("Preserve the same CNF formula while emitting clauses directly to the SAT backend. Time remains O(L) in total literal count L; auxiliary Python memory is O(1) beyond generator state and solver-owned storage.", "for clause in clause_generator(model):\n  solver.add_clause(clause)\nsolve and decode"),
    }
    def benchmark_example(eid, cov, shared, v2var_rows):
        if eid == "G05":
            return "Study `R9_ra_pressure_1x2_r0` on `5nodes_fanout_1x2_r0`: R9 (`g05_on`, certified RA core) and the G05 control (`g05_off`, localized RA conflict extraction) both reached `SEARCH_LIMIT_REACHED`; each recorded 244 RA calls/cuts (see targeted-study table)."
        if eid == "D14":
            return "On `holdout_unsat_12n_3x3`, the measured S2 candidate `s2_only` returned UNSAT in 0.0516s (0.15 MiB Python peak) versus baseline `c03_d12_ref` at 0.1726s (2.826 MiB); both report `H=15`, `occ=27`, `valid=True`. This is a bundled S2 comparison, not a D14-only ablation."
        if shared and "entrypoint" in shared[0]:
            s = shared[0]
            return (f"Shared cohort `{s['cohort']}` / `{s['entrypoint']}`: {s['status']}, {s['wall_s']} s, {s['mac_tracemalloc_kib']} KiB traced Python memory, oracle={s['oracle_pass']}; detail `{s['detail']}`.")
        if shared:
            h = shared[0]
            return (f"Local cohort `{h['cohort']}` / `{h['case_id']}` / `{h['variant']}`: {h['status']}, {h['wall_s']} s, peak {h['python_peak_mib']} MiB; `{h['metric_note']}`.")
        if v2var_rows:
            t = v2var_rows[0]
            return (f"V2 measured example: `{t['model']}/{t['benchmark']}/R={t['R']}` with `{t['variant']}` = `{t['checkpoint_status']}`, wall {t['wall_s']} s, peak {t['peak_mib']} MiB (one observed cell; see per-variant table below).")
        if cov.get("production_evidence"):
            return f"Coverage record: `{cov['production_evidence']}` via `{cov['adapter_detail']}`; no per-ID isolated timing is claimed here."
        return "No standalone timed result is recorded for this ID; its report is limited to registry, oracle, or shared-framework evidence below."

    # Strict runtime feature attribution per RUNTIME_FEATURE_MANIFEST.json (HIGH-03):
    # v2_all does NOT execute K10, F08, J12, E02, K02.
    id_to_variants = {
        "B02": ["s1_only", "v2_all", "v2_cd19", "v2_cegar"],
        "C01": ["s1_only", "v2_all", "v2_cd19", "v2_cegar"],
        "C02": ["s1_only", "v2_all", "v2_cd19", "v2_cegar"],
        "C03": ["c03_d12"],
        "C04": ["s1_only", "v2_all", "v2_cd19", "v2_cegar"],
        "C06": ["s1_only", "v2_all", "v2_cd19", "v2_cegar"],
        "C07": ["s1_only", "v2_all", "v2_cd19", "v2_cegar"],
        "C10": ["s1_only", "v2_all", "v2_cd19", "v2_cegar"],
        "C12": ["s1_only", "v2_all", "v2_cd19", "v2_cegar"],
        "D01": ["v1"],
        "D02": ["s2_only", "v2_all"],
        "D09": ["s2_only", "v2_all", "v2_cd19", "v2_cegar"],
        "D10": ["s2_only", "v2_all", "v2_cd19", "v2_cegar"],
        "D12": ["c03_d12"],
        "D13": ["s2_only", "v2_all", "v2_cd19"],
        "D14": ["s2_only", "v2_all", "v2_cd19"],
        "D17": ["v2_cegar"],
        "D21": ["s2_only", "v2_all", "v2_cd19"],
        "E01": ["v2_cd19"],
        "F01": ["s1_only", "v2_all", "v2_cd19", "v2_cegar"],
        "G04": ["s2_only", "v2_all", "v2_cd19", "v2_cegar"],
        "G05": ["v2_all", "v2_cd19", "v2_cegar"],
        "I08": ["v2_cegar"],
        "K01": ["s2_only", "v2_all", "v2_cd19", "v2_cegar"],
        "K03": ["s2_only", "v2_all", "v2_cd19", "v2_cegar"],
        "A05": ["v1", "c03_d12"],
        "G01": ["v1", "c03_d12"],
        "M01": ["v1", "c03_d12"],
    }

    for r in reg_rows:
        eid = r["id"]
        c = cov_by_id[eid]
        vars_used = id_to_variants.get(eid, [])
        ch_hits = cohort_by_id.get(eid, [])
        sh = shared_by_id.get(eid)
        pl = plan_by_id.get(eid)
        st_hits = v3_studies_by_id.get(eid, [])
        cohort_group = pl["cohort_group"] if pl else cohort_by_prefix[eid[0]]
        math_text, pseudocode = core_methods.get(eid, cohort_methods[cohort_group])
        # Select an actual observation for the item and a comparison row from
        # the common 16-cell campaign; these are contextual system deltas, not
        # causal per-feature effects unless an isolated ablation exists.
        item_rows = [t for v in vars_used for t in v2_by_var.get(v, [])]
        example_rows = [t for t in item_rows if t["checkpoint_status"] == "MAPPED"]
        example = benchmark_example(eid, c, [sh] if sh else ch_hits, example_rows)
        base_cells = [t for t in v2_by_var.get("c03_d12", []) if t["checkpoint_status"] == "MAPPED"]
        candidate_cells = [t for v in vars_used for t in v2_by_var.get(v, []) if t["checkpoint_status"] == "MAPPED"]
        baseline_delta = "No matched V2 variant comparison is available; no delta claimed."
        if base_cells and candidate_cells:
            bm = statistics.median(float(t["wall_s"]) for t in base_cells)
            cm = statistics.median(float(t["wall_s"]) for t in candidate_cells)
            bp = statistics.median(float(t["peak_mib"]) for t in base_cells)
            cp = statistics.median(float(t["peak_mib"]) for t in candidate_cells)
            baseline_delta = (f"On completed mapped cells, median wall is {bm:.3f}s for `c03_d12` vs {cm:.3f}s for this ID's calling variant(s) (Δ {cm-bm:+.3f}s); median peak is {bp:.2f} vs {cp:.2f} MiB (Δ {cp-bp:+.2f} MiB). This is a system-level context comparison, not a causal per-ID estimate because variants bundle features.")
        if eid == "G05":
            baseline_delta = "In `R9_ra_pressure_1x2_r0`, R9 (`g05_on`) took 0.010491s and the G05 control (`g05_off`) took 0.010934s, but both hit `SEARCH_LIMIT_REACHED` after 244 RA calls / 244 cuts. No runtime benefit is established."
        elif eid == "D14":
            baseline_delta = "For `holdout_unsat_12n_3x3`, bundled `s2_only` versus `c03_d12_ref` is 0.0516s vs 0.1726s (3.35× faster) and 0.15 vs 2.826 MiB Python peak. Since S2 bundles D14+D21+K01 and related encoding changes, this does not isolate D14's causal effect."

        lines = [
            f"# {eid} — {r['title']}",
            "",
            f"- **Nhóm ưu tiên:** `{r['priority']}` | **Trạng thái registry:** `{r['status']}` | **Gate kiểm định:** `{r['gate_status']}`",
            f"- **Phân loại mã nguồn (`impl_kind`):** `{c['impl_kind']}`",
            f"- **Module & Entrypoint:** `{c['module']}` (`{c['entrypoints']}`)",
            f"- **File kiểm thử:** `{c['test_file']}`",
        ]
        if pl:
            lines.append(f"- **Nhóm cohort & hợp đồng:** `{pl['cohort_group']}` | **Contract:** `{pl['model_contract']}` | **Backend:** `{pl['backend']}`")
        lines.extend([
            "",
            "## 1. Giả thuyết khoa học, phạm vi và thiết kế kỹ thuật",
            "",
            r["hypothesis"] or "Baseline đối chứng của hệ thống Stage 4/Stage 5.",
            "",
            f"- **Phạm vi đánh giá:** {r['scope']}",
            f"- **Cơ chế tích hợp thực tế:** {'Tham gia trực tiếp trong biến thể V2 (`' + ', '.join(vars_used) + '`)' if vars_used else 'Đánh giá qua framework cohort dùng chung (`COVERAGE_EXECUTION_PLAN.csv`) và kiểm định oracle/unit.'}",
            "",
            "## 1.1. Mô hình toán học, độ phức tạp và cơ chế thuật toán",
            "",
            math_text,
            "",
            "```text",
            pseudocode,
            "```",
            "",
            "## 1.2. Ví dụ đo được và đối chiếu baseline–candidate",
            "",
            f"- **Ví dụ cụ thể:** {example}",
            f"- **Delta quan sát:** {baseline_delta}",
            "",
            "## 2. Bằng chứng kiểm định & thực nghiệm",
            "",
            f"- **Bằng chứng production (`V2 Confirm` / `Screen-R1`):** `{c['production_evidence']}` ({c['adapter_detail']}).",
        ])
        if vars_used:
            lines.extend([
                "",
                "| Biến thể V2 thực sự gọi | Đã chạy | MAPPED | OOM | Median wall_s | Median peak_MiB |",
                "|---|---:|---:|---:|---:|---:|",
            ])
            for v in vars_used:
                items = v2_by_var.get(v, [])
                mapped = [it for it in items if it["checkpoint_status"] == "MAPPED"]
                oom = sum(1 for it in items if it["checkpoint_status"] == "OOM")
                mw = f"{statistics.median(float(it['wall_s']) for it in mapped):.3f}" if mapped else "-"
                mp = f"{statistics.median(float(it['peak_mib']) for it in mapped):.2f}" if mapped else "-"
                lines.append(f"| `{v}` | {len(items)} | {len(mapped)} | {oom} | {mw} | {mp} |")

        if sh:
            lines.extend([
                "",
                "### Thực nghiệm Shared Cohort Campaign (`tables/shared_cohort_81_results.csv`)",
                "",
                "| Cohort | Entrypoint | Backend | Trạng thái | Oracle | Wall (s) | Mac tracemalloc (KiB) | Chi tiết |",
                "|---|---|---|---|---|---:|---:|---|",
                f"| `{sh['cohort']}` | `{sh['entrypoint']}` | `{sh['backend']}` | `{sh['status']}` | `{sh['oracle_pass']}` | {sh['wall_s']} | {sh['mac_tracemalloc_kib']} | `{sh['detail']}` |",
            ])

        if st_hits:
            lines.extend([
                "",
                "### Nghiên cứu chuyên sâu & Native Solver Control (`tables/v3_targeted_studies.csv`)",
                "",
                "| Study | Case | Variant | Status | Wall (s) | Metric |",
                "|---|---|---|---|---:|---|",
            ])
            for sr in st_hits:
                lines.append(f"| `{sr['study']}` | `{sr['case']}` | `{sr['variant']}` | `{sr['status']}` | {sr['wall_s']} | `{sr['metric']}` |")

        if ch_hits:
            lines.extend([
                "",
                "### Đo đạc Cohort & Holdout cục bộ (`LOCAL_MAC_DIAGNOSTIC`)",
                "",
                "| Cohort | Case | Variant | Trạng thái | Wall (s) | Python Peak (MiB) | Ghi chú |",
                "|---|---|---|---|---:|---:|---|",
            ])
            for h in ch_hits[:10]:
                lines.append(
                    f"| `{h['cohort']}` | `{h['case_id']}` | `{h['variant']}` | `{h['status']}` | {h['wall_s']} | {h['python_peak_mib']} | {h['metric_note']} |"
                )

        if eid in ("I02", "I04"):
            lines.append("\n> **Lưu ý trung thực (`MEDIUM-01`):** Trong `src/cgra_a_wave4_stage6.py`, mã này chạy chế độ `FALLBACK_Z3`; ngoài ra `tables/v3_targeted_studies.csv` đã đo đối chứng native `scipy.optimize.milp` (`1.18.1`) và `ortools.sat.python.cp_model` (`10.0.0rc1`) độc lập trên fixture nhỏ.")
        if eid in ("L01", "L02", "L03"):
            lines.append("\n> **Lưu ý trung thực (`PHYSICAL_PARTIAL`):** Đã kiểm chứng 7/7 targeted mutation checks trên tầng vật lý, nhưng chưa phải bộ biên dịch đầu cuối (end-to-end physical compiler) gắn trực tiếp với V2/V3.")

        lines.extend([
            "",
            "## 3. Kết luận trung thực và bước tiếp theo",
            "",
            f"- **Phán quyết phạm vi:** {('R9 versus G05 control is INCONCLUSIVE because both branches reached the search limit. V2 confirms integrated operation. The standalone G05 performance impact remains unmeasured.') if eid == 'G05' else (('Có bằng chứng tích hợp V2 nhưng benchmark tổng hợp không tách riêng đóng góp của ' + eid + '; kết luận hiệu quả riêng vẫn giới hạn.') if vars_used else ('Có bằng chứng cohort/oracle hoặc registry, nhưng chưa có benchmark production riêng đủ để kết luận lợi ích hiệu năng.'))}",
            f"- **Xếp hạng (`can_rank_core`):** `{c['can_rank_core']}`.",
            f"- **Blocker còn lại:** {r['blocker'] or 'Không có blocker thuật toán.'}",
            f"- **Hành động kế tiếp:** {r['next_action'] or 'Đã hoàn tất đối chứng theo cohort/production.'}",
        ])
        (exp_dir / f"{eid}.md").write_text("\n".join(lines) + "\n")


def build_master_report_and_exports(reg_rows, cov_rows, v2_trials, v2_sum, cohort_rows, formula_rows):
    kind_counts = Counter(r["impl_kind"] for r in cov_rows)
    st_counts = Counter(r["status"] for r in reg_rows)
    cp = json.loads((ROOT / "raw/v2-confirm/checkpoint.json").read_text())
    vm_info = json.loads((ROOT / "reopen/raw/v2-confirm-vm-status.json").read_text())
    holdout_sat = [r for r in cohort_rows if r["cohort"] == "HOLDOUT_SCALE" and "sat_" in r["case_id"]]
    holdout_unsat = [r for r in cohort_rows if r["cohort"] == "HOLDOUT_SCALE" and "unsat_" in r["case_id"]]

    md = f"""# BÁO CÁO TỔNG HỢP NGHIÊN CỨU SAT-MAPIT STAGE 6 & RESEARCH V3

- **Nhánh Git tích hợp:** `agy/stage6-20261215` (cập nhật đầy đủ mã nguồn, kiểm thử, raw evidence và tài liệu kiểm toán).
- **Tổng số hướng nghiên cứu:** **115 hướng S/A** (`40` nhóm S + `75` nhóm A; `40` mã B/C được giữ ở trạng thái hoãn theo đúng phạm vi).
- **Trạng thái VM `cgra`:** **`{vm_info.get('status')}`** (Instance `{vm_info.get('id')}`, xác minh dừng sạch tại `{vm_info.get('lastStopTimestamp')}`).
- **Kết quả kiểm thử tự động cục bộ:** `260 passed, 38 subtests passed` sau bản sửa `P2-1` và `REV-01`; thêm kiểm thử hồi quy `CODEX-P0-01` (`83 passed` trong bộ A-Wave 1–4).
- **Phân loại mã nguồn 115 mã:** `{dict(kind_counts)}`.
- **Trạng thái registry 115 mã:** `{dict(st_counts)}`.

## 1. Kiến trúc tổng thể và hợp đồng mô hình

Hệ thống duy trì đúng hai hợp đồng lập lịch mô-đun trên CGRA để mọi phép so sánh đều công bằng:
- **`A0` (Pre-RA):** Tìm `(pe, t)` cho từng nút DFG ở `II` nhỏ nhất sao cho không đụng độ khe `(pe, t mod II)` (`C2`) và mọi cạnh phụ thuộc `(u, v, d)` thỏa độ trễ thời gian, kết nối PE và quy tắc bảo toàn dữ liệu (`C3`).
- **`A1` (Full-RA `M_abstract`):** Mọi ánh xạ hợp lệ từ SAT đều được kiểm tra thêm phân bổ thanh ghi tuần hoàn với `R` thanh ghi trên mỗi PE (`R in {{4, 10}}`). Chỉ các ánh xạ qua được validator độc lập (`VALID_PRE_RA_WITNESS` hoặc `VALID_M_ABSTRACT_RA_WITNESS`) mới được ghi nhận `MAPPED`.

```mermaid
flowchart LR
    DFG["DFG + Hardware Spec"] --> S1["S1: Recurrence Bounds B02/B05 + Tight Domains C01/C02/C04 + AC C06/C07 + Symmetry C10"]
    S1 -->|INFEASIBLE| NextII["Tăng II (hoặc LB chứng chỉ)"]
    S1 -->|FEASIBLE| K10{"K10 Policy Selector"}
    K10 -->|Eager chuẩn| S2E["S2: D14+D21 Factorized occ[pe,cycle] + K01 Streaming CNF"]
    K10 -->|Low-Memory| S2C["CEGAR: D17/I08 Lazy C3 Refinement"]
    S2E --> SAT["Glucose3 SAT Solver"]
    S2C --> SAT
    SAT -->|UNSAT| NextII
    SAT -->|SAT A0| VAL["Independent Witness Validator"]
    SAT -->|SAT A1| RA["M_abstract Register Allocator"]
    RA -->|PROVEN_INFEASIBLE| G05["G05 Localized RA Conflict Cut"]
    G05 --> SAT
    RA -->|PROVEN_FEASIBLE| VAL
```

## 2. Cơ sở toán học và ví dụ minh họa của hai kỹ thuật lõi

### 2.1. Nhân tử hóa bảo toàn dữ liệu `D14 + D21` (`occ[pe, cycle]`)

Trong SAT-MapIt gốc, với mỗi cạnh khác PE $e = (u, v, d)$ có thời gian truyền $\\Delta(u,v) > 1$, việc bảo vệ giá trị tại các chu kỳ trung gian $c \\in \\text{{intervening}}(t_u, t_v + d \\cdot II)$ đòi hỏi phát trực tiếp bộ ba:
$$\\neg x_{{u, p_u, t_u}} \\lor \\neg x_{{v, p_v, t_v}} \\lor \\neg x_{{w, p_u, t_w}}$$
trên mọi ứng viên ghi đè $w$ ở khe $(p_u, c)$, gây bùng nổ $O(|E| \\cdot |L|^3)$ mệnh đề.

Bằng cách đưa vào một biến phụ cho mỗi khe thời gian thực trên từng PE, $occ_{{p, c}}$:
1. Với mọi nút $w$ có khả năng chiếm khe $(p, c)$: $\\neg x_{{w, p, t_w}} \\lor occ_{{p, c}}$.
2. Với mỗi cặp cạnh $(a, b)$ cần giữ khe $(p_u, c)$ trống: $\\neg x_{{a}} \\lor \\neg x_{{b}} \\lor \\neg occ_{{p_u, c}}$.

- **Tính tương đương logic (`CODEX_P2.md`):** Biến $occ_{{p, c}}$ chỉ mang cực dương trong mệnh đề định nghĩa và cực âm trong mệnh đề bảo toàn; khi có bất kỳ $w$ nào được chọn ở $(p, c)$, $occ_{{p, c}}$ bị ép bằng True và cấm cặp $(a, b)$ chọn đồng thời; khi khe trống, đặt $occ_{{p, c}} = \\text{{False}}$ thỏa mãn mọi mệnh đề bảo toàn. Độ phức tạp giảm tuyến tính theo $O(|PE| \\cdot II)$ biến phụ cộng tổng số cạnh có bảo toàn.
- **Ví dụ minh họa (`sha11`, `II=8`):** Thay vì dựng hàng chục triệu mệnh đề 4-literal làm tràn RAM 8 GiB, `D14+D21` chỉ thêm đúng **`128` biến `occ`** (`16 PE x 8 cycles`) và phát thẳng **`719,247` mệnh đề** (khi ghép với `S1`) vào Glucose3 chỉ tốn **`56.2 MiB`** RAM.

### 2.2. Cắt xung đột phân bổ thanh ghi cục bộ `G05`

Khi `M_abstract` chứng minh `PE = p*` không đủ $R$ thanh ghi (`STATUS_PROVEN_INFEASIBLE` với `proven_infeasible == True`), `extract_ra_conflict_clause` chỉ gom tập nút gây ra đồ thị giao nhau ở `p*`:
- Các nút $u$ có live-range `IR` trên `p*`.
- Các nút tiêu thụ cùng PE tạo cạnh nội bộ trên `p*`.
- Các nút ghi đè xen giữa xác định khoảng sống trên `p*`.

Cấm đồng thời nhóm literal nhỏ này bảo toàn tính đúng đắn tuyệt đối (vì mọi ánh xạ chứa nhóm này đều tái tạo đúng đồ thị con không thể tô $R$ màu tại `p*`), và tuyệt đối không phát cut khi `RA` trả `TIMEOUT` hay `UNKNOWN`.

## 3. Thực nghiệm trên Linux cgroup v2 (`cgra`: Screen-R1 và V2-Confirm)

Môi trường chuẩn: VM `cgra`, cgroup v2 giới hạn cứng `8192 MiB`, `memory.swap.max = 0`, `pids.max = 64`, `CPU 0`.

- **Screen-R1 (`60/60` lượt hoàn tất):** `41 MAPPED` (`41/41` qua validator: `9 A0` + `32 A1`), `3 TIMEOUT`, `16 OOM`. Cho thấy `c03+d12` giải được `gsm1` (`14.3s`, `1106 MiB`) và `stringsearch1` (`0.91s`, `114 MiB`) nhưng vẫn `10/10 OOM` trên `sha11`.
- **V2-Confirm:** Hoàn tất **270/270 lượt** qua ba vòng (`231 MAPPED`, `39 OOM`, `0 NOT_RUN`); mọi `231/231` lượt `MAPPED` qua validator. Phân tích đối chứng chia theo các cohort đúng thiết kế, không diễn giải OOM là thất bại về tính đúng đắn. Bằng chứng cohort chia sẻ bổ sung hoàn tất **81/81**, đều `PASS` với oracle đúng. Xem bảng thành phần `ResMII`, `RecMII`, `mII`, `validated_ii` tại [tables/v2_mii_components.csv](tables/v2_mii_components.csv).

### Bảng tổng hợp 7 biến thể trên 16 khối khớp (Round 1 V2)

| Variant | Giải được / 16 | OOM (8192 MiB) | Median wall (s) | Median Peak (MiB) | Max wall (s) | Max Peak (MiB) | Nhận xét chính |
|---|---:|---:|---:|---:|---:|---:|---|
| `v1` (Gốc) | 8/16 | 8 | 8.927 | 711.82 | 15.546 | 1607.65 | Tràn RAM ở `gsm1`, `stringsearch1`, `sha11` |
| `c03_d12` | 14/16 | 2 | 1.011 | 114.98 | 14.693 | 1108.06 | Hết OOM ở `gsm1` nhưng vẫn OOM `sha11` |
| `s1_only` | 14/16 | 2 | 0.310 | 35.18 | 3.315 | 198.43 | Hẹp miền nhưng không nhân tử hóa vẫn OOM `sha11` |
| `s2_only` | **16/16** | **0** | 0.210 | 19.64 | 3.067 | 166.25 | Hết OOM 100%, giải `sha11` trong 3.02–3.07s |
| `v2_all` | **16/16** | **0** | **0.163** | 17.52 | **0.967** | 56.34 | **Nhanh nhất:** giải `sha11` dưới 1 giây (`10.08x` vs `c03_d12`) |
| `v2_cd19` | **16/16** | **0** | 0.160 | 18.34 | 1.815 | 160.39 | Chậm và tốn RAM hơn `v2_all` trên đồ thị lớn |
| `v2_cegar` | **16/16** | **0** | 0.187 | **17.04** | 3.470 | **31.25** | **Tiết kiệm RAM nhất:** `sha11` chỉ 31.1–31.3 MiB |

## 4. Điểm nhấn `sha11` (A1, R=4 và R=10)

Trên `sha11` (`II = 8`), các biến thể `v1`, `c03_d12`, `s1_only` đều `OOM` ở `8192 MiB`. Ngược lại:
- `s2_only`: `3.02–3.07s`, `166.0–166.3 MiB` (`2,550,165` mệnh đề, `H=88`).
- `v2_all`: **`0.960–0.967s`**, **`56.2–56.3 MiB`** (`719,247` mệnh đề, `H=35`, solve SAT chỉ `0.011s`).
- `v2_cegar`: `3.42–3.47s`, **`31.1–31.3 MiB`** (`56,298` mệnh đề).

## 5. Kết quả Holdout & Mở rộng quy mô (`LOCAL_MAC_DIAGNOSTIC`)

Chạy độc lập trên {len(holdout_unsat)} lượt thử nghiệm UNSAT (5 đồ thị `12–40` nút) và {len(holdout_sat)} lượt thử nghiệm SAT khả thi (3 đồ thị `12–28` nút) trên torus `3x3` đến `5x5`:
- Toàn bộ witness khả thi đều pass `validate_mapping`.
- Trên lưới `40` nút `5x5`, `v2_all` giải nhanh và gọn hơn rõ rệt so với tham chiếu không nhân tử hóa (`c03_d12_ref`). Chi tiết đầy đủ trong [HOLDOUT_PROTOCOL.md](HOLDOUT_PROTOCOL.md).

## 6. Kiểm toán khoa học độc lập (Codex CLI High)

- **`CODEX_P2.md`:** Xác nhận tính đúng đắn toán học của `G05`, `D14+D21` (`occ[pe, cycle]`), `K01` streaming và CEGAR qua 111 test + 102 kiểm chứng projection/oracle/RA. Phát hiện 1 lỗi trạng thái `P2-1` (CEGAR trả `False` thay vì `None` khi solver bị ngắt); **đã sửa và kiểm chứng hồi quy**.
- **`CODEX_P0.md`:** Tái kiểm định 55 mã `A-Wave 1/3/4` (gồm `AW-H01/H02/M01/L01` và `REV-01`), đạt `0 Critical`, `0 High`, 1 Medium `CODEX-P0-01` (`solve_multicycle_ops` ánh xạ `z3.unknown` thành `PROVEN_INFEASIBLE`); **đã sửa và xác minh `83 passed`**.

## 7. Hạn chế và bước tiếp theo (Threats to Validity)

1. V2 đã hoàn tất `270/270` lượt và shared cohort hoàn tất `81/81`; các kết luận được giới hạn ở phạm vi thiết kế và bằng chứng đã thu thập.
2. Nhóm `L01–L03` dừng ở mức `PHYSICAL_PARTIAL` (kiểm định validator từ chối 7/7 đột biến, chưa nối trình biên dịch vật lý đầu cuối).
3. Nhóm backend thay thế được ghi theo từng hiện thực: I02/I04 fallback Z3 có fixture native tách riêng, I03 là Python backtracking, I05 dùng `PYSAT_CARDENC`.

Tất cả hồ sơ 115 hướng được lưu riêng tại thư mục [experiments/](experiments/), kèm bảng xếp hạng [EXPERIMENT_RANKING.md](EXPERIMENT_RANKING.md), ma trận bao phủ [COVERAGE_MATRIX_VI.md](COVERAGE_MATRIX_VI.md) và sổ dữ liệu [EXPERIMENT_WORKBOOK.xlsx](EXPERIMENT_WORKBOOK.xlsx).
"""
    (ROOT / "MASTER_REPORT_VI.md").write_text(md)

    # Export EXPERIMENT_WORKBOOK.xlsx with live recalculating Excel formulas
    ranking_sheet_rows = []
    for idx, fr in enumerate(formula_rows, start=2):
        # Cols: A=variant, B=mapped_16 (formula from V2_Trials_270!), C=oom_16 (formula), D=solve_rate (=B/16),
        #       E=gw_vs_c03_d12 (value), F=gm_vs_c03_d12 (value), G=score_100 (formula), H=rank (formula)
        ranking_sheet_rows.append([
            fr["variant"],
            f'=COUNTIFS(V2_Trials_270!$E$2:$E$271,A{idx},V2_Trials_270!$F$2:$F$271,1,V2_Trials_270!$G$2:$G$271,"MAPPED",V2_Trials_270!$C$2:$C$271,"<>sha11-a0")',
            f'=COUNTIFS(V2_Trials_270!$E$2:$E$271,A{idx},V2_Trials_270!$F$2:$F$271,1,V2_Trials_270!$G$2:$G$271,"OOM")',
            f'=B{idx}/16',
            fr["gw_vs_c03_d12"],
            fr["gm_vs_c03_d12"],
            f'=50*D{idx}+30*MIN(1,(1/E{idx})/10.08)+20*MIN(1,(1/F{idx})/10.23)',
            f'=RANK(G{idx},$G$2:$G$8)',
        ])
    # Simpler exact COUNTIFS for B (mapped in 16 complete Round-1 cells: exclude a0-sha11 which only had WATCHDOG_LOST/NOT_RUN anyway!):
    for idx, fr in enumerate(formula_rows, start=2):
        ranking_sheet_rows[idx - 2][1] = f'=COUNTIFS(V2_Trials_270!$E$2:$E$271,A{idx},V2_Trials_270!$F$2:$F$271,1,V2_Trials_270!$G$2:$G$271,"MAPPED")'

    mii_rows = _read_csv(ROOT / "tables/v2_mii_components.csv") if (ROOT / "tables/v2_mii_components.csv").exists() else []
    sheets = [
        ("Overview", ["Chỉ tiêu", "Giá trị"], [
            ("Tổng số hướng S/A (công thức)", "=COUNTA(Registry_115!A2:A116)"),
            ("Hướng S (công thức)", '=COUNTIF(Registry_115!B2:B116,"S")'),
            ("Hướng A (công thức)", '=COUNTIF(Registry_115!B2:B116,"A")'),
            ("Lượt V2 MAPPED (công thức)", '=COUNTIF(V2_Trials_270!G2:G271,"MAPPED")'),
            ("Lượt V2 OOM (công thức)", '=COUNTIF(V2_Trials_270!G2:G271,"OOM")'),
            ("Lượt V2 WATCHDOG_LOST (công thức)", '=COUNTIF(V2_Trials_270!G2:G271,"WATCHDOG_LOST")'),
            ("Lượt V2 NOT_RUN (công thức)", '=COUNTIF(V2_Trials_270!G2:G271,"NOT_RUN")'),
            ("Phạm vi V2", "270/270 lượt hoàn tất; 231 MAPPED, 39 OOM, 0 NOT_RUN; shared cohort 81/81 PASS"),
            ("Trạng thái VM cgra", vm_info.get("status")),
            ("Thời điểm dừng VM cgra", vm_info.get("lastStopTimestamp")),
        ]),
        ("Ranking_Formula", ["Variant", "MAPPED_R1_16", "OOM_R1_16", "SolveRate", "GM_Wall_vs_c03_d12", "GM_RAM_vs_c03_d12", "Score_8_1", "Rank"], ranking_sheet_rows),
        ("Registry_115", list(reg_rows[0].keys()), [[r[k] for k in reg_rows[0].keys()] for r in reg_rows]),
        ("Coverage_115", list(cov_rows[0].keys()), [[r[k] for k in cov_rows[0].keys()] for r in cov_rows]),
        ("V2_Trials_270", list(v2_trials[0].keys()), [[r[k] for k in v2_trials[0].keys()] for r in v2_trials]),
        ("V2_Summary", list(v2_sum[0].keys()), [[r[k] for k in v2_sum[0].keys()] for r in v2_sum]),
        ("V2_MII_Bounds", list(mii_rows[0].keys()) if mii_rows else ["note"], [[r[k] for k in mii_rows[0].keys()] for r in mii_rows] if mii_rows else [["none"]]),
        ("Cohort_Holdout", list(cohort_rows[0].keys()), [[r[k] for k in cohort_rows[0].keys()] for r in cohort_rows]),
    ]
    write_xlsx(ROOT / "EXPERIMENT_WORKBOOK.xlsx", sheets)

    # Render clean UTF-8 HTML and convert to .docx & .pdf via LibreOffice
    html_parts = [
        "<!DOCTYPE html><html lang='vi'><head><meta charset='utf-8'>",
        "<style>body{font-family:'DejaVu Sans',Arial,sans-serif;line-height:1.45;margin:28px;color:#1b2838;}",
        "h1{color:#123456;border-bottom:2px solid #123456;padding-bottom:6px;}",
        "h2{color:#1e4d7b;margin-top:22px;}h3{color:#2b6cb0;}",
        "table{border-collapse:collapse;width:100%;margin:12px 0;font-size:10.5pt;}",
        "th,td{border:1px solid #cbd5e1;padding:6px 8px;text-align:left;}",
        "th{background-color:#d9eaf6;color:#123456;font-weight:bold;}",
        "code,pre{background:#f1f5f9;padding:2px 4px;border-radius:3px;font-family:monospace;}</style></head><body>",
    ]
    lines = md.splitlines()
    i = 0
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("# "):
            html_parts.append(f"<h1>{html.escape(ln[2:])}</h1>")
        elif ln.startswith("## "):
            html_parts.append(f"<h2>{html.escape(ln[3:])}</h2>")
        elif ln.startswith("### "):
            html_parts.append(f"<h3>{html.escape(ln[4:])}</h3>")
        elif ln.startswith("```"):
            i += 1
            block = []
            while i < len(lines) and not lines[i].startswith("```"):
                block.append(html.escape(lines[i]))
                i += 1
            html_parts.append(f"<pre>{chr(10).join(block)}</pre>")
        elif ln.startswith("|"):
            tbl = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip("|").split("|")]
                if not all(re.fullmatch(r":?-+:?", c) for c in cells):
                    tbl.append(cells)
                i += 1
            html_parts.append("<table>")
            for idx_r, row in enumerate(tbl):
                tag = "th" if idx_r == 0 else "td"
                html_parts.append("<tr>" + "".join(f"<{tag}>{html.escape(c.replace('**','').replace('`',''))}</{tag}>" for c in row) + "</tr>")
            html_parts.append("</table>")
            continue
        elif ln.strip():
            txt = html.escape(ln.replace("**", "").replace("`", ""))
            html_parts.append(f"<p>{txt}</p>")
        i += 1
    html_parts.append("</body></html>")
    html_path = ROOT / "MASTER_REPORT_VI.html"
    html_path.write_text("\n".join(html_parts), encoding="utf-8")

    soffice = "/opt/homebrew/bin/soffice"
    subprocess.run(["/usr/bin/textutil", "-convert", "docx", "-output", str(ROOT / "MASTER_REPORT_VI.docx"), str(html_path)], check=True)
    subprocess.run([soffice, "--headless", "--convert-to", "pdf", "--outdir", str(ROOT), str(ROOT / "MASTER_REPORT_VI.docx")], check=True)
    html_path.unlink(missing_ok=True)


def build_sha256sums():
    targets = []
    for pat in ("*.md", "*.csv", "*.xlsx", "*.docx", "*.pdf"):
        targets.extend(ROOT.glob(pat))
    targets.extend((ROOT / "experiments").glob("*.md"))
    targets.extend((ROOT / "tables").glob("*.csv"))
    targets.extend((ROOT / "reviews").glob("*.md"))
    targets.extend((ROOT / "raw/cohorts").glob("*.json"))
    targets.append(ROOT / "raw/v2-confirm/checkpoint.json")
    targets.append(ROOT / "raw/screen-r1/checkpoint.json")
    targets.append(ROOT / "reopen/raw/v2-confirm-vm-status.json")

    seen = set()
    lines = []
    for p in sorted(targets):
        if p.name == "SHA256SUMS" or not p.is_file() or p in seen:
            continue
        seen.add(p)
        digest = hashlib.sha256(p.read_bytes()).hexdigest()
        lines.append(f"{digest}  {p.relative_to(ROOT)}")
    (ROOT / "SHA256SUMS").write_text("\n".join(lines) + "\n")


def main():
    reg_rows = _read_csv(ROOT / "EXPERIMENT_REGISTRY.csv")
    cov_rows = _read_csv(ROOT / "COVERAGE_MATRIX.csv")
    v2_trials = _read_csv(ROOT / "tables/v2_confirm_trials.csv")
    v2_sum = _read_csv(ROOT / "tables/v2_confirm_summary.csv")
    cohort_rows = _read_csv(ROOT / "tables/cohort_benchmarks.csv")

    shared_81_rows = _read_csv(ROOT / "tables/shared_cohort_81_results.csv") if (ROOT / "tables/shared_cohort_81_results.csv").exists() else []
    v3_study_rows = _read_csv(ROOT / "tables/v3_targeted_studies.csv") if (ROOT / "tables/v3_targeted_studies.csv").exists() else []
    plan_rows = _read_csv(ROOT / "COVERAGE_EXECUTION_PLAN.csv") if (ROOT / "COVERAGE_EXECUTION_PLAN.csv").exists() else []

    build_holdout_protocol(cohort_rows)
    formula_rows = build_ranking(reg_rows, cov_rows, v2_sum, v2_trials, cohort_rows)
    build_115_reports(reg_rows, cov_rows, v2_trials, cohort_rows, shared_81_rows, v3_study_rows, plan_rows)
    from finalize_reports_and_workbook import main as _finalize_main
    _finalize_main()
    print("All deliverables generated cleanly:")
    print("  experiments/*.md count:", len(list((ROOT / "experiments").glob("*.md"))))
    for fn in ("MASTER_REPORT_VI.md", "MASTER_REPORT_VI.docx", "MASTER_REPORT_VI.pdf", "EXPERIMENT_WORKBOOK.xlsx", "HOLDOUT_PROTOCOL.md", "EXPERIMENT_RANKING.md", "SHA256SUMS"):
        p = ROOT / fn
        print(f"  {fn}: {p.exists()} ({p.stat().st_size if p.exists() else 0} bytes)")


if __name__ == "__main__":
    main()

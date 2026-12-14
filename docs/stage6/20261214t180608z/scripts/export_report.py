"""Export the report and a workbook backed by canonical CSV/JSON data."""
from collections import Counter
import csv
import json
from pathlib import Path
import re

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from openpyxl import Workbook, load_workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

root = Path(__file__).resolve().parents[1]
historic = root.parents[2] / "docs/overnight/results"


def source(path):
    with path.open(newline="") as file:
        return list(csv.reader(file))


def docx_export():
    doc = Document()
    for style in doc.styles:
        if style.type in (1, 2):
            style.font.name = "Times New Roman"
            style.font.size = Pt(12)
            style.font.color.rgb = RGBColor(20, 32, 48)
    for name, size in (("Title", 20), ("Heading 1", 15)):
        doc.styles[name].font.size = Pt(size)
    for sec in doc.sections:
        sec.top_margin = Inches(.8)
        sec.bottom_margin = Inches(.7)
        footer = sec.footer.paragraphs[0]
        footer.alignment = 2
        footer.add_run("SAT-MapIt Stage 6  |  ")
        field = OxmlElement("w:fldSimple")
        field.set(qn("w:instr"), "PAGE")
        footer._p.append(field)
    markup = (root / "MASTER_REPORT_VI.md").read_text()
    lines = markup.splitlines()
    pos = 0
    titles = [line[3:] for line in lines if line.startswith("## ")]
    clean = lambda s: re.sub(r"\[([^]]+)\]\(([^)]+)\)", r"\1 (\2)", s.replace("**", ""))
    while pos < len(lines):
        line = lines[pos]
        pos += 1
        if line.startswith("# "):
            doc.add_heading(line[2:], 0)
            doc.add_paragraph("Mục lục", style="Heading 1")
            for title in titles:
                doc.add_paragraph(title, style="List Number")
        elif line.startswith("## "):
            doc.add_heading(line[3:], 1)
        elif line.startswith("|"):
            contents = []
            while True:
                cells = [clean(cell.strip()) for cell in line.strip("|").split("|")]
                if not all(re.fullmatch(r":?-+:?", cell) for cell in cells):
                    contents.append(cells)
                if pos >= len(lines) or not lines[pos].startswith("|"):
                    break
                line = lines[pos]
                pos += 1
            table = doc.add_table(rows=0, cols=len(contents[0]))
            table.style = "Table Grid"
            for idx, row in enumerate(contents):
                cells = table.add_row().cells
                for cell, value in zip(cells, row):
                    cell.text = value
                    for run in cell.paragraphs[0].runs:
                        run.font.size = Pt(10)
                        run.bold = idx == 0
                if idx == 0:
                    header = OxmlElement("w:tblHeader")
                    cells[0]._tc.getparent().get_or_add_trPr().append(header)
        elif line:
            doc.add_paragraph(clean(line))
    doc.save(root / "MASTER_REPORT_VI.docx")


def scalar(value):
    if isinstance(value, str) and re.fullmatch(r"-?\d+(\.\d+)?", value):
        return float(value) if "." in value else int(value)
    return None if value == "" else value


def workbook_export():
    wb = Workbook()
    wb.remove(wb.active)
    wb._fonts[0] = Font(name="Times New Roman", size=10)
    trials = [json.loads(line) for line in (root / "raw_trials.jsonl").read_text().splitlines()]
    registry = source(root / "EXPERIMENT_REGISTRY.csv")

    def tab(name, header, data):
        ws = wb.create_sheet(name)
        ws.append(list(header))
        for row in data:
            ws.append([scalar(v) for v in row])
        ws.freeze_panes = "C2" if ws.max_column > 3 else "A2"
        ws.sheet_view.showGridLines = False
        if ws.max_row > 1:
            ws.auto_filter.ref = ws.dimensions
        for col in ws.columns:
            width = min(55, max(13, max(len(str(cell.value or "")) for cell in col) + 3))
            ws.column_dimensions[get_column_letter(col[0].column)].width = width
            for cell in col:
                cell.alignment = Alignment(vertical="center", wrap_text=True)
                cell.font = Font(name="Times New Roman", size=10, bold=cell.row == 1, color="1E3A56")
                if cell.row == 1:
                    cell.fill = PatternFill("solid", fgColor="D9EAF6")
        ws.row_dimensions[1].height = 28
        for index, row in enumerate(ws.iter_rows(min_row=2), start=2):
            if any(len(str(c.value or "")) > 55 for c in row):
                ws.row_dimensions[index].height = 39
        return ws

    def csv_tab(name, path, filter_row=None):
        header, *data = source(path)
        if filter_row:
            data = [row for row in data if filter_row(header, row)]
        return tab(name, header, data)

    tab("A1_Huong_Dan", ["Mục", "Cách đọc"], [
        ("Bắt đầu", "Dashboard → Danh mục → Các phép đo tại chỗ"),
        ("II", "Số nhịp giữa hai lần lặp liên tiếp"),
        ("mII", "max(1, ceil(N/PE), RecMII), SAT-MapIt Eq. (2)"),
        ("A0 và A1", "A1 kiểm thêm thanh ghi theo M_abstract"),
        ("Stage 5", "Hai tab Original và Lite là số liệu miêu tả lịch sử"),
        ("Stage 6", "Các phép đo fixed-II và RecMII là chẩn đoán cục bộ"),
    ])
    states = Counter(row[registry[0].index("status")] for row in registry[1:])
    tab("A2_Dashboard", ["Chỉ tiêu", "Giá trị"], [
        ("Hướng S", 40), ("Hướng A", 75), ("Có bằng chứng tính năng đã triển khai", states["ALREADY_IMPLEMENTED"]),
        ("Kiểm chứng một phần", states["PARTIAL"]), ("Chưa bắt đầu", states["NOT_STARTED"]),
        ("Lượt fixed-II tại chỗ", len(trials)), ("Lượt RecMII tại chỗ", len(source(root / "raw/b05-bound-local.csv")) - 1),
        ("Production", 0), ("Xếp hạng", 0), ("VM", "TERMINATED"),
    ])
    selected = [registry[0].index(x) for x in ("id", "priority", "title", "status", "rank_eligibility", "report")]
    index = tab("A3_Danh_Muc_115", ["Mã", "Ưu tiên", "Tiêu đề", "Trạng thái", "Xếp hạng", "Hồ sơ"],
                ([row[i] for i in selected] for row in registry[1:]))
    for row in index.iter_rows(min_row=2):
        row[-1].hyperlink = row[-1].value
        row[-1].style = "Hyperlink"
    tab("A4_Xep_Hang", ["Phạm vi", "Trạng thái"], [("115 hướng", "UNRANKED"), ("Production", "0 lượt")])
    hdr, *hist = source(historic / "comparison_ii.csv")
    tab("A5_So_Sanh_Original", hdr, [r for r in hist if "full-RA" in r[0]])
    tab("A6_So_Sanh_Lite", hdr, [r for r in hist if "Pre-RA" in r[0] or "pre-ra" in "|".join(r).lower()])
    tab("A7_So_Sanh_V1", ["Lượt", "Biến thể", "II cố định", "Kết quả"], [
        (r["run_id"], r.get("branch", r.get("variant")), r.get("II", r.get("ii")), r.get("mapper_status", r.get("sat", r["status"])))
        for r in trials
    ])
    csv_tab("A8_Chat_Luong_II", root / "comparison_ii.csv")
    csv_tab("A9_Thoi_Gian", root / "comparison_runtime.csv")
    tab("A10_Bo_Nho", ["Lượt", "Peak RSS Mac (byte)"], [(r["run_id"], r.get("peak_rss_bytes")) for r in trials])
    encoding = tab("A11_SAT_Encoding", ["Lượt", "Biến sơ cấp", "Biến phụ C3", "Mệnh đề C3", "Literal C3"], [
        (r["run_id"], r.get("primary"), r.get("c3_aux"), r.get("c3_clauses"), r.get("c3_literals")) for r in trials if r["run_id"].startswith("c3")
    ])
    chart = BarChart()
    chart.add_data(Reference(encoding, min_col=4, min_row=1, max_row=4), titles_from_data=True)
    chart.set_categories(Reference(encoding, min_col=1, min_row=2, max_row=4))
    chart.width, chart.height = 20, 10
    chart.title = "Mệnh đề C3 trên bit-count1"
    encoding.add_chart(chart, "G2")
    tab("A12_Kha_Nang_Giai", ["Phạm vi", "Chỉ tiêu", "Số lượt"], [
        ("Fixed II local", k, v) for k, v in Counter(r["status"] for r in trials).items()
    ])
    tab("A13_Benchmark", ["Ma trận", "Lượt production"], [("ALL18", 0)])
    tab("A14_Ablation", ["Thay đổi một yếu tố", "Phạm vi"], [("Miền legacy/offset", "A1 fixed II"), ("C3", "A0 fixed II")])
    tab("A15_Combined", ["Thử nghiệm", "Trạng thái"], [("Tổ hợp", "Chưa chạy")])
    tab("A16_Ket_Luan", ["Hướng", "Kết quả"], [
        ("B05", "Giữ RecMII, có lợi cho đồ thị dày đã thử"),
        ("D11/D12", "Giữ phép chiếu C3 trong kiểm chứng độc lập"),
        ("L01–L03", "Validator chấp nhận 5 biến thể sai"),
    ])
    csv_tab("B1_Fixed_II_Raw", root / "raw_trials.csv")
    csv_tab("B2_Recurrence_Raw", root / "raw/b05-bound-local.csv")
    csv_tab("B3_Pha", root / "phase_metrics.csv")
    csv_tab("B4_Witness", root / "witness_validation.csv")
    csv_tab("B5_Blockers", root / "blocked_rows.csv")
    wb.save(root / "EXPERIMENT_WORKBOOK.xlsx")
    reopened = load_workbook(root / "EXPERIMENT_WORKBOOK.xlsx", data_only=True)
    assert reopened["A3_Danh_Muc_115"].max_row == 116
    priorities = Counter(reopened["A3_Danh_Muc_115"].cell(i, 2).value for i in range(2, 117))
    assert priorities == {"S": 40, "A": 75}
    assert all((root / cell.value).is_file() for (cell,) in reopened["A3_Danh_Muc_115"].iter_rows(min_row=2, min_col=6, max_col=6))
    assert reopened["B2_Recurrence_Raw"].max_row == 163
    assert reopened["B1_Fixed_II_Raw"].max_row == 16
    print("Workbook reopened", len(reopened.sheetnames), "sheets", priorities)


if __name__ == "__main__":
    docx_export()
    workbook_export()

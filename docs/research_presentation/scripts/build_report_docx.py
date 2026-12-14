#!/usr/bin/env python3
"""Convert RESEARCH_REPORT_VI.md into an academic Times New Roman DOCX with embedded figures and styled tables."""

from pathlib import Path
import re
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

BASE = Path(__file__).resolve().parents[1]
MD_PATH = BASE / "RESEARCH_REPORT_VI.md"
DOCX_PATH = BASE / "RESEARCH_REPORT_VI.docx"

NAVY = RGBColor(0x1B, 0x36, 0x5D)
BLUE = RGBColor(0x5B, 0x9B, 0xD4)
INK = RGBColor(0x19, 0x2B, 0x37)
MUTED = RGBColor(0x4A, 0x5C, 0x6A)


def set_cell_bg(cell, hex_color: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_cell_borders(cell, color="BBCDD9", sz="4") -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    borders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:left w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:right w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'</w:tcBorders>'
    )
    tcPr.append(borders)


def set_cell_margins(cell, top=90, bottom=90, left=120, right=120) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'<w:top w:w="{top}" w:type="dxa"/>'
        f'<w:left w:w="{left}" w:type="dxa"/>'
        f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'<w:right w:w="{right}" w:type="dxa"/>'
        f'</w:tcMar>'
    )
    tcPr.append(tcMar)


def add_bottom_border(paragraph, color="5B9BD4", sz="12") -> None:
    pPr = paragraph._p.get_or_add_pPr()
    pBdr = parse_xml(
        f'<w:pBdr {nsdecls("w")}>'
        f'<w:bottom w:val="single" w:sz="{sz}" w:space="4" w:color="{color}"/>'
        f'</w:pBdr>'
    )
    pPr.append(pBdr)


def add_callout_box(doc: Document, lines: list[str]) -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    set_cell_bg(cell, "EDF5FA")
    tcPr = cell._tc.get_or_add_tcPr()
    tcPr.append(
        parse_xml(
            f'<w:tcBorders {nsdecls("w")}>'
            f'<w:left w:val="single" w:sz="18" w:space="0" w:color="5B9BD4"/>'
            f'<w:top w:val="single" w:sz="4" w:space="0" w:color="D0DDE8"/>'
            f'<w:bottom w:val="single" w:sz="4" w:space="0" w:color="D0DDE8"/>'
            f'<w:right w:val="single" w:sz="4" w:space="0" w:color="D0DDE8"/>'
            f'</w:tcBorders>'
        )
    )
    set_cell_margins(cell, top=110, bottom=110, left=160, right=140)
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.25
    add_inline_runs(p, " ".join(l.strip() for l in lines if l.strip()), base_size=11)
    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)


def add_inline_runs(paragraph, text: str, base_size=11.5, base_color=INK, default_bold=False, default_italic=False):
    # Recursively parse **bold**, *italic*, and `code` so nested markers like **`foo`** strip ticks cleanly
    pattern = re.compile(r"(\*\*.*?\*\*|\*[^*]+\*|`[^`]+`)")
    pos = 0
    for m in pattern.finditer(text):
        if m.start() > pos:
            r = paragraph.add_run(text[pos:m.start()])
            r.font.name = "Times New Roman"
            r.font.size = Pt(base_size)
            r.font.color.rgb = base_color
            r.bold = default_bold
            r.italic = default_italic
        tok = m.group(0)
        if tok.startswith("**") and tok.endswith("**"):
            add_inline_runs(paragraph, tok[2:-2], base_size=base_size, base_color=base_color, default_bold=True, default_italic=default_italic)
        elif tok.startswith("*") and tok.endswith("*"):
            add_inline_runs(paragraph, tok[1:-1], base_size=base_size, base_color=base_color, default_bold=default_bold, default_italic=True)
        elif tok.startswith("`") and tok.endswith("`"):
            r = paragraph.add_run(tok[1:-1])
            r.font.name = "Times New Roman"
            r.font.size = Pt(base_size)
            r.font.color.rgb = NAVY
            r.bold = default_bold or True
            r.italic = default_italic
        pos = m.end()
    if pos < len(text):
        r = paragraph.add_run(text[pos:])
        r.font.name = "Times New Roman"
        r.font.size = Pt(base_size)
        r.font.color.rgb = base_color
        r.bold = default_bold
        r.italic = default_italic


def add_page_number_field(run):
    fldChar1 = parse_xml(r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls("w"))
    instrText = parse_xml(r'<w:instrText %s xml:space="preserve"> PAGE </w:instrText>' % nsdecls("w"))
    fldChar2 = parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls("w"))
    fldChar3 = parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls("w"))
    run._r.append(fldChar1)
    run._r.append(instrText)
    run._r.append(fldChar2)
    run._r.append(fldChar3)


def add_styled_table(doc: Document, headers: list[str], rows: list[list[str]], alignments: list[str]) -> None:
    tbl = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    # Compute smart proportional widths totaling 7.0 in
    raw_weights = []
    for c_i, h in enumerate(headers):
        h_clean = re.sub(r"\*\*|`", "", h)
        if "Benchmark" in h_clean or "Hạng mục" in h_clean or "Tên" in h_clean:
            raw_weights.append(1.48)
        elif any(k in h_clean for k in ("Nhận xét", "Đánh giá", "Giải thích", "Nghĩa", "Đường dẫn", "Tốt hơn", "Tương đương", "Kém hơn", "Chưa đủ")):
            raw_weights.append(2.05)
        elif "Biến" in h_clean or "Mệnh đề" in h_clean:
            raw_weights.append(1.22)
        elif "Research" in h_clean or "Lite" in h_clean or "Original" in h_clean:
            raw_weights.append(1.05)
        elif "thanh ghi" in h_clean.lower():
            raw_weights.append(0.88)
        elif any(k in h_clean for k in ("R)", "nền", "V|", "E|", "MII")):
            raw_weights.append(0.62)
        else:
            raw_weights.append(1.02)
    total_w = sum(raw_weights)
    col_widths = [Inches(7.0 * w / total_w) for w in raw_weights]
    tbl._tblPr.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'))
    tblGrid = tbl._tbl.tblGrid
    if tblGrid is not None:
        for grid_col in list(tblGrid):
            tblGrid.remove(grid_col)
        for w in col_widths:
            gc = OxmlElement("w:gridCol")
            gc.set(qn("w:w"), str(int(w.inches * 1440)))
            tblGrid.append(gc)
    for row_obj in tbl.rows:
        for c_i, w in enumerate(col_widths):
            row_obj.cells[c_i].width = w
            tcPr = row_obj.cells[c_i]._tc.get_or_add_tcPr()
            for old_w in tcPr.findall(qn("w:tcW")):
                tcPr.remove(old_w)
            tcW = OxmlElement("w:tcW")
            tcW.set(qn("w:w"), str(int(w.inches * 1440)))
            tcW.set(qn("w:type"), "dxa")
            tcPr.append(tcW)
    # Header row
    hdr_cells = tbl.rows[0].cells
    trPr = tbl.rows[0]._tr.get_or_add_trPr()
    trPr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))
    trPr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))

    hdr_pad = 60 if len(headers) >= 9 else 90
    hdr_font = Pt(9.0) if len(headers) >= 9 else Pt(10.0)
    for idx, h in enumerate(headers):
        cell = hdr_cells[idx]
        set_cell_bg(cell, "5B9BD4")
        set_cell_borders(cell, color="4B83B8", sz="6")
        set_cell_margins(cell, top=80, bottom=80, left=hdr_pad, right=hdr_pad)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(1)
        clean_h = re.sub(r"\*\*|`", "", h).replace("\\|", "|")
        r = p.add_run(clean_h)
        r.font.name = "Times New Roman"
        r.font.size = hdr_font
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        r.bold = True

    for r_i, row in enumerate(rows):
        row_obj = tbl.rows[r_i + 1]
        row_obj._tr.get_or_add_trPr().append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
        bg = "FFFFFF" if r_i % 2 == 0 else "F7FAFC"
        row_text = " ".join(row)
        if "OOM" in row_text and "Research" in row_text and "thắng" not in row_text:
            bg = "FCE1E3" if "Hết 8 GiB" in row_text or "hết 8 GiB" in row_text else bg
        for c_i, val in enumerate(row):
            cell = row_obj.cells[c_i]
            cell_bg = bg
            if "Research thắng" in val or "II = 3" in val and "bit-count1" in " ".join(row) and c_i >= 6:
                cell_bg = "E1EFCA"
            elif val.strip() in ("**OOM**", "OOM") or "OOM" in val and c_i in (6, 8):
                cell_bg = "FCE1E3"
            elif "Chưa chạy" in val:
                cell_bg = "F2F2F2"
            set_cell_bg(cell, cell_bg)
            set_cell_borders(cell, color="BBCDD9", sz="4")
            set_cell_margins(cell, top=70, bottom=70, left=85, right=85)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = cell.paragraphs[0]
            al = alignments[c_i] if c_i < len(alignments) else "left"
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if al == "right" else (WD_ALIGN_PARAGRAPH.CENTER if al == "center" else WD_ALIGN_PARAGRAPH.LEFT)
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.line_spacing = 1.15
            add_inline_runs(p, val.replace("\\|", "|").replace("\\*", "*"), base_size=9.5)

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)


def main():
    lines = MD_PATH.read_text(encoding="utf-8").splitlines()
    doc = Document()

    # Page margins (0.75 in for generous academic tables)
    sec = doc.sections[0]
    sec.top_margin = Inches(0.75)
    sec.bottom_margin = Inches(0.75)
    sec.left_margin = Inches(0.75)
    sec.right_margin = Inches(0.75)
    sec.different_first_page_header_footer = True

    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(11.5)
    normal.font.color.rgb = INK

    # Header & footer on subsequent pages
    hdr = sec.header.paragraphs[0]
    hdr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r_h = hdr.add_run("SAT-MapIt trên CGRA — Báo cáo Nghiên cứu Khoa học (Đánh giá có kiểm soát)")
    r_h.font.name = "Times New Roman"
    r_h.font.size = Pt(9.5)
    r_h.font.color.rgb = MUTED

    ftr = sec.footer.paragraphs[0]
    ftr.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_f1 = ftr.add_run("Trang ")
    r_f1.font.name = "Times New Roman"
    r_f1.font.size = Pt(9.5)
    r_f1.font.color.rgb = MUTED
    r_pg = ftr.add_run()
    r_pg.font.name = "Times New Roman"
    r_pg.font.size = Pt(9.5)
    r_pg.font.color.rgb = MUTED
    add_page_number_field(r_pg)

    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if not stripped or stripped == "---":
            i += 1
            continue

        # Title
        if stripped.startswith("# "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(8)
            r = p.add_run(re.sub(r"\*\*|`", "", stripped[2:].strip()))
            r.font.name = "Times New Roman"
            r.font.size = Pt(18)
            r.font.color.rgb = NAVY
            r.bold = True
            add_bottom_border(p, color="5B9BD4", sz="14")
            i += 1
            continue

        # H2 Chapter headings
        if stripped.startswith("## "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(14)
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.keep_with_next = True
            r = p.add_run(re.sub(r"\*\*|`", "", stripped[3:].strip()))
            r.font.name = "Times New Roman"
            r.font.size = Pt(15)
            r.font.color.rgb = NAVY
            r.bold = True
            add_bottom_border(p, color="DDEBF7", sz="8")
            i += 1
            continue

        # H3 Section headings
        if stripped.startswith("### "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(10)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.keep_with_next = True
            r = p.add_run(re.sub(r"\*\*|`", "", stripped[4:].strip()))
            r.font.name = "Times New Roman"
            r.font.size = Pt(13)
            r.font.color.rgb = RGBColor(0x2F, 0x6F, 0xA3)
            r.bold = True
            i += 1
            continue

        # Code blocks ```
        if stripped.startswith("```"):
            code_lines = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            add_callout_box(doc, code_lines)
            i += 1
            continue

        # Blockquote >
        if stripped.startswith("> "):
            q_lines = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                q_lines.append(lines[i].strip().lstrip(">").strip())
                i += 1
            add_callout_box(doc, q_lines)
            continue

        # Images ![alt](path)
        m_img = re.match(r"!\[(.*?)\]\((.*?)\)", stripped)
        if m_img:
            alt, rel = m_img.group(1), m_img.group(2)
            img_path = BASE / rel
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.keep_with_next = True
            shape = p.add_run().add_picture(str(img_path), width=Inches(6.75))
            docPr = shape._inline.docPr
            docPr.set("descr", alt)
            docPr.set("title", alt)
            cap = doc.add_paragraph()
            cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
            cap.paragraph_format.space_before = Pt(1)
            cap.paragraph_format.space_after = Pt(8)
            r_c = cap.add_run(alt)
            r_c.font.name = "Times New Roman"
            r_c.font.size = Pt(10)
            r_c.font.color.rgb = MUTED
            r_c.italic = True
            i += 1
            continue

        # Markdown Table (split ONLY on unescaped pipes)
        if stripped.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:\-\|]+\|$", lines[i + 1].strip()):
            headers = [c.strip() for c in re.split(r"(?<!\\)\|", stripped.strip("|"))]
            sep_cells = [c.strip() for c in lines[i + 1].strip().strip("|").split("|")]
            alignments = []
            for sc in sep_cells:
                if sc.startswith(":") and sc.endswith(":"):
                    alignments.append("center")
                elif sc.endswith(":"):
                    alignments.append("right")
                else:
                    alignments.append("left")
            rows = []
            i += 2
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in re.split(r"(?<!\\)\|", lines[i].strip().strip("|"))]
                rows.append(cells)
                i += 1
            add_styled_table(doc, headers, rows, alignments)
            continue

        # Bullet / numbered lists
        if re.match(r"^(\- |\d+\. )", stripped):
            is_num = not stripped.startswith("- ")
            if is_num:
                m_num = re.match(r"^(\d+\.)\s+(.*)$", stripped)
                prefix = m_num.group(1) + " "
                body = m_num.group(2)
            else:
                prefix = "•  "
                body = stripped[2:].strip()
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.28)
            p.paragraph_format.first_line_indent = Inches(-0.16)
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.line_spacing = 1.25
            r_pre = p.add_run(prefix)
            r_pre.font.name = "Times New Roman"
            r_pre.font.size = Pt(11.5)
            r_pre.bold = True
            r_pre.font.color.rgb = NAVY
            add_inline_runs(p, body, base_size=11.5)
            i += 1
            continue

        # Normal paragraph (respect markdown trailing 2-space hard line breaks)
        para_lines = [line]
        i += 1
        while i < len(lines):
            raw_nxt = lines[i]
            nxt = raw_nxt.strip()
            if not nxt or nxt == "---" or nxt.startswith(("#", "|", ">", "```", "![", "- ")) or re.match(r"^\d+\. ", nxt):
                break
            para_lines.append(raw_nxt)
            i += 1
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing = 1.28
        for idx_l, pl in enumerate(para_lines):
            add_inline_runs(p, pl.strip(), base_size=11.5)
            if idx_l < len(para_lines) - 1:
                if pl.endswith("  "):
                    p.add_run("\n")
                else:
                    p.add_run(" ")

    doc.save(DOCX_PATH)
    print("WROTE:", DOCX_PATH, DOCX_PATH.stat().st_size, "bytes")


if __name__ == "__main__":
    main()

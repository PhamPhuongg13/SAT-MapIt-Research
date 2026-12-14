#!/usr/bin/env python3
"""Export workbook and report PDF pages to high-res PNGs for visual layout verification."""

from pathlib import Path
import subprocess
import pypdfium2 as pdfium

REPO = Path(__file__).resolve().parents[3]
PRES = REPO / "docs/research_presentation"
QA_DIR = Path("/Users/vuphuongpham/.gemini/antigravity/brain/743022d1-6f8d-4ab6-8c72-7c04c789e52c/scratch/visual_qa")
SOFFICE = "/opt/homebrew/bin/soffice"


def render_pdf_pages(pdf_path: Path, out_dir: Path, prefix: str, max_pages: int | None = None):
    out_dir.mkdir(parents=True, exist_ok=True)
    doc = pdfium.PdfDocument(str(pdf_path))
    count = len(doc) if max_pages is None else min(len(doc), max_pages)
    written = []
    for i in range(count):
        page = doc[i]
        bmp = page.render(scale=2.0)
        pil_img = bmp.to_pil()
        out_p = out_dir / f"{prefix}_p{i+1:02d}.png"
        pil_img.save(out_p)
        written.append(out_p.name)
    print(f"{pdf_path.name}: total_pages={len(doc)}, rendered={written}")


def main():
    QA_DIR.mkdir(parents=True, exist_ok=True)
    wb_xlsx = PRES / "SAT_MapIt_Research_Workbook_VI.xlsx"
    # Build a small temp copy containing ONLY the 9 Group A sheets so LibreOffice renders crisp Group A PDF fast
    import openpyxl
    wb_full = openpyxl.load_workbook(wb_xlsx)
    wb_a = openpyxl.Workbook()
    # Actually convert the full workbook? Notice Group B has 19 wide sheets which can add 40+ pages; convert full workbook directly with soffice so formulas/charts work faithfully!
    subprocess.run([SOFFICE, "--headless", "--convert-to", "pdf", "--outdir", str(QA_DIR), str(wb_xlsx)], check=True)
    wb_pdf = QA_DIR / "SAT_MapIt_Research_Workbook_VI.pdf"
    # Group A sheets are first ~10-14 pages of wb_pdf
    render_pdf_pages(wb_pdf, QA_DIR / "workbook", "wb", max_pages=16)
    render_pdf_pages(PRES / "RESEARCH_REPORT_VI.pdf", QA_DIR / "report", "rep", max_pages=20)


if __name__ == "__main__":
    main()

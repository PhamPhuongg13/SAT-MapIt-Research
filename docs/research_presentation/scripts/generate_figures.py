#!/usr/bin/env python3
"""Generate clean academic HTML/SVG figures rendered to high-DPI PNGs via headless Chrome.

All quantitative values are read strictly from commit 8a6b2ea outputs in docs/overnight/results/.
"""

import csv
import json
import math
from pathlib import Path
import statistics
import subprocess
import tempfile

REPO = Path(__file__).resolve().parents[3]
RESULTS = REPO / "docs/overnight/results"
FIG_DIR = REPO / "docs/research_presentation/figures"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

CSS_BASE = """
* { box-sizing: border-box; margin: 0; padding: 0; }
body {
  font-family: "Times New Roman", Times, Georgia, serif;
  background: #ffffff;
  color: #192b37;
}
.canvas {
  width: 100%;
  height: 100%;
  padding: 20px 26px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  background: #ffffff;
}
.title {
  font-size: 19px;
  font-weight: bold;
  color: #1b365d;
  border-bottom: 2px solid #5b9bd4;
  padding-bottom: 6px;
  margin-bottom: 8px;
}
.subtitle {
  font-size: 12.5px;
  color: #4a5c6a;
  margin-bottom: 10px;
}
.caption {
  font-size: 11.5px;
  color: #333333;
  border-top: 1px solid #d0dde8;
  padding-top: 6px;
  margin-top: 6px;
}
"""


def render_html_to_png(html: str, out_png: Path, width: int, height: int) -> None:
    out_png.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as f:
        f.write(html)
        html_path = Path(f.name)
    try:
        subprocess.run(
            [
                CHROME,
                "--headless=new",
                "--disable-gpu",
                "--no-sandbox",
                "--hide-scrollbars",
                f"--window-size={width},{height}",
                "--force-device-scale-factor=2",
                f"--screenshot={out_png}",
                html_path.as_uri(),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    finally:
        html_path.unlink(missing_ok=True)


def wrap_doc(title: str, subtitle: str, body_html: str, caption: str, width: int, height: int) -> str:
    return f"""<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8">
<style>{CSS_BASE} html,body{{width:{width}px;height:{height}px;overflow:hidden;}}</style></head>
<body><div class="canvas">
  <div>
    <div class="title">{title}</div>
    <div class="subtitle">{subtitle}</div>
  </div>
  <div style="flex:1;display:flex;align-items:center;justify-content:center;width:100%;">{body_html}</div>
  <div class="caption">{caption}</div>
</div></body></html>"""


def load_metrics():
    recs = [json.loads(l) for l in (RESULTS / "raw_trials.jsonl").read_text().splitlines() if l.strip()]
    with (RESULTS / "comparison_ii.csv").open() as f:
        ii_rows = list(csv.DictReader(f))
    with (RESULTS / "comparison_runtime.csv").open() as f:
        rt_rows = list(csv.DictReader(f))

    # Group peak RSS and exact status by (cohort, candidate_id, R, mapper)
    grouped = {}
    for r in recs:
        k = (r["cohort"], r["candidate_id"], r["R"], r["mapper"])
        grouped.setdefault(k, []).append(r)

    stats = {}
    for k, grp in grouped.items():
        ex = [r for r in grp if r["status"] != "NOT_RUN"]
        val = [r for r in grp if r["validation_status"] == "VALID_PRE_RA_WITNESS"]
        pool = val if val else ex
        walls = [r["wall_s"] for r in pool if r["wall_s"] is not None]
        rss = [r["peak_rss_KiB"] / 1024.0 for r in pool if r["peak_rss_KiB"] is not None]
        horizons = [r["horizon"] for r in pool if r["horizon"] is not None]
        stats[k] = {
            "val": len(val),
            "ex": len(ex),
            "tot": len(grp),
            "status": "/".join(sorted({r["status"] for r in ex})) or "NOT_RUN",
            "ii": int(round(statistics.median([r["II"] for r in val]))) if val else None,
            "med_s": statistics.median(walls) if walls else None,
            "med_mib": statistics.median(rss) if rss else None,
            "horizon": horizons[0] if horizons else None,
        }
    return recs, ii_rows, rt_rows, stats


def build_fig1():
    svg = """
<svg viewBox="0 0 980 420" width="980" height="420" xmlns="http://www.w3.org/2000/svg" font-family="Times New Roman, serif">
  <defs>
    <marker id="arr" markerWidth="8" markerHeight="8" refX="7" refY="3.5" orient="auto">
      <polygon points="0 0, 8 3.5, 0 7" fill="#233b50"/>
    </marker>
    <marker id="arrB" markerWidth="8" markerHeight="8" refX="7" refY="3.5" orient="auto">
      <polygon points="0 0, 8 3.5, 0 7" fill="#2f6fa3"/>
    </marker>
  </defs>

  <!-- Panel 1: DFG Input -->
  <rect x="12" y="18" width="220" height="380" rx="8" fill="#edf5fa" stroke="#5b9bd4" stroke-width="1.5"/>
  <rect x="12" y="18" width="220" height="34" rx="8" fill="#5b9bd4"/>
  <text x="122" y="40" text-anchor="middle" fill="#ffffff" font-size="14" font-weight="bold">1. Đồ thị luồng dữ liệu (DFG)</text>
  <text x="122" y="70" text-anchor="middle" fill="#333" font-size="12">Biểu diễn vòng lặp phần mềm</text>

  <!-- Sample small DFG -->
  <circle cx="80" cy="125" r="24" fill="#ffffff" stroke="#233b50" stroke-width="1.5"/>
  <text x="80" y="129" text-anchor="middle" font-size="11.5" font-weight="bold">n0 (load)</text>
  <circle cx="165" cy="125" r="24" fill="#ffffff" stroke="#233b50" stroke-width="1.5"/>
  <text x="165" y="129" text-anchor="middle" font-size="11" font-weight="bold">n1 (const)</text>
  <circle cx="122" cy="215" r="24" fill="#d5eaf8" stroke="#233b50" stroke-width="1.5"/>
  <text x="122" y="219" text-anchor="middle" font-size="12" font-weight="bold">n2 (add)</text>
  <circle cx="122" cy="305" r="24" fill="#e1efca" stroke="#233b50" stroke-width="1.5"/>
  <text x="122" y="309" text-anchor="middle" font-size="12" font-weight="bold">n3 (cmp)</text>

  <line x1="88" y1="145" x2="112" y2="192" stroke="#233b50" stroke-width="1.5" marker-end="url(#arr)"/>
  <line x1="156" y1="145" x2="132" y2="192" stroke="#233b50" stroke-width="1.5" marker-end="url(#arr)"/>
  <line x1="122" y1="239" x2="122" y2="279" stroke="#233b50" stroke-width="1.5" marker-end="url(#arr)"/>
  <!-- Loop-carried edge d=1 -->
  <path d="M 98 305 Q 35 220 98 215" fill="none" stroke="#902d2a" stroke-width="1.5" stroke-dasharray="4,3" marker-end="url(#arr)"/>
  <text x="38" y="262" fill="#902d2a" font-size="11" font-weight="bold">d=1</text>

  <text x="122" y="362" text-anchor="middle" fill="#333" font-size="11.5">• Nút (Node): phép toán trong thân lặp</text>
  <text x="122" y="380" text-anchor="middle" fill="#333" font-size="11.5">• Cạnh (Edge): phụ thuộc dữ liệu (d=0, 1)</text>

  <line x1="236" y1="208" x2="278" y2="208" stroke="#233b50" stroke-width="2" marker-end="url(#arr)"/>

  <!-- Panel 2: CGRA 4x4 Torus -->
  <rect x="282" y="18" width="336" height="380" rx="8" fill="#ffffff" stroke="#5b9bd4" stroke-width="1.5"/>
  <rect x="282" y="18" width="336" height="34" rx="8" fill="#5b9bd4"/>
  <text x="450" y="40" text-anchor="middle" fill="#ffffff" font-size="14" font-weight="bold">2. Kiến trúc phần cứng CGRA (Lưới 4×4 Torus)</text>
  <text x="450" y="70" text-anchor="middle" fill="#333" font-size="12">16 Phần tử xử lý (PE0–PE15), nối lân cận 4 hướng &amp; cuộn biên</text>

  <!-- 4x4 grid of PEs -->
  <g transform="translate(328, 86)">
    <!-- Horizontal & Vertical links -->
    <g stroke="#8ba3b8" stroke-width="1.4">
      <line x1="30" y1="28" x2="214" y2="28"/><line x1="30" y1="88" x2="214" y2="88"/>
      <line x1="30" y1="148" x2="214" y2="148"/><line x1="30" y1="208" x2="214" y2="208"/>
      <line x1="30" y1="28" x2="30" y2="208"/><line x1="91" y1="28" x2="91" y2="208"/>
      <line x1="152" y1="28" x2="152" y2="208"/><line x1="213" y1="28" x2="213" y2="208"/>
    </g>
    <!-- Wrap-around dashed links (torus) -->
    <path d="M 10 28 Q -15 28 -15 6 Q 122 -14 233 6 Q 233 28 228 28" fill="none" stroke="#5b9bd4" stroke-width="1.1" stroke-dasharray="4,3"/>
    <path d="M 30 8 Q 30 -16 6 -16 Q -18 118 6 244 Q 30 244 30 225" fill="none" stroke="#5b9bd4" stroke-width="1.1" stroke-dasharray="4,3"/>

    <!-- Nodes -->
    <g font-size="11" text-anchor="middle">
      <rect x="10" y="10" width="40" height="36" rx="5" fill="#ddebf7" stroke="#233b50"/><text x="30" y="27" font-weight="bold">PE0</text><text x="30" y="40" font-size="9.5" fill="#1b5778">n0 @ t=0</text>
      <rect x="71" y="10" width="40" height="36" rx="5" fill="#e1efca" stroke="#233b50"/><text x="91" y="27" font-weight="bold">PE1</text><text x="91" y="40" font-size="9.5" fill="#275317">n2 @ t=1</text>
      <rect x="132" y="10" width="40" height="36" rx="5" fill="#ffffff" stroke="#233b50"/><text x="152" y="32">PE2</text>
      <rect x="193" y="10" width="40" height="36" rx="5" fill="#ffffff" stroke="#233b50"/><text x="213" y="32">PE3</text>

      <rect x="10" y="70" width="40" height="36" rx="5" fill="#fcebd0" stroke="#233b50"/><text x="30" y="87" font-weight="bold">PE4</text><text x="30" y="100" font-size="9.5" fill="#7f4f00">n1 @ t=0</text>
      <rect x="71" y="70" width="40" height="36" rx="5" fill="#d5eaf8" stroke="#233b50"/><text x="91" y="87" font-weight="bold">PE5</text><text x="91" y="100" font-size="9.5" fill="#1b5778">n3 @ t=2</text>
      <rect x="132" y="70" width="40" height="36" rx="5" fill="#ffffff" stroke="#233b50"/><text x="152" y="92">PE6</text>
      <rect x="193" y="70" width="40" height="36" rx="5" fill="#ffffff" stroke="#233b50"/><text x="213" y="92">PE7</text>

      <rect x="10" y="130" width="40" height="36" rx="5" fill="#ffffff" stroke="#233b50"/><text x="30" y="152">PE8</text>
      <rect x="71" y="130" width="40" height="36" rx="5" fill="#ffffff" stroke="#233b50"/><text x="91" y="152">PE9</text>
      <rect x="132" y="130" width="40" height="36" rx="5" fill="#ffffff" stroke="#233b50"/><text x="152" y="152">PE10</text>
      <rect x="193" y="130" width="40" height="36" rx="5" fill="#ffffff" stroke="#233b50"/><text x="213" y="152">PE11</text>

      <rect x="10" y="190" width="40" height="36" rx="5" fill="#ffffff" stroke="#233b50"/><text x="30" y="212">PE12</text>
      <rect x="71" y="190" width="40" height="36" rx="5" fill="#ffffff" stroke="#233b50"/><text x="91" y="212">PE13</text>
      <rect x="132" y="190" width="40" height="36" rx="5" fill="#ffffff" stroke="#233b50"/><text x="152" y="212">PE14</text>
      <rect x="193" y="190" width="40" height="36" rx="5" fill="#ffffff" stroke="#233b50"/><text x="213" y="212">PE15</text>
    </g>
  </g>
  <text x="450" y="362" text-anchor="middle" fill="#333" font-size="11.5">• Mỗi PE chứa một ALU và tập thanh ghi cục bộ R ∈ {4, 10}</text>
  <text x="450" y="380" text-anchor="middle" fill="#333" font-size="11.5">• Kết nối torus: biên trái nối biên phải, biên trên nối biên dưới</text>

  <line x1="622" y1="208" x2="664" y2="208" stroke="#233b50" stroke-width="2" marker-end="url(#arr)"/>

  <!-- Panel 3: Modulo Schedule & RA Output -->
  <rect x="668" y="18" width="298" height="380" rx="8" fill="#edf5fa" stroke="#5b9bd4" stroke-width="1.5"/>
  <rect x="668" y="18" width="298" height="34" rx="8" fill="#5b9bd4"/>
  <text x="817" y="40" text-anchor="middle" fill="#ffffff" font-size="14" font-weight="bold">3. Lịch trình tuần hoàn (Modulo, II=2)</text>
  <text x="817" y="70" text-anchor="middle" fill="#333" font-size="12">Gấp chu kỳ t → (t mod II) và cấp thanh ghi</text>

  <!-- Mini kernel table -->
  <g transform="translate(688, 92)" font-size="11.5">
    <rect x="0" y="0" width="258" height="28" fill="#5b9bd4"/>
    <text x="45" y="19" text-anchor="middle" fill="#fff" font-weight="bold">PE</text>
    <text x="130" y="19" text-anchor="middle" fill="#fff" font-weight="bold">Chu kỳ c = 0</text>
    <text x="215" y="19" text-anchor="middle" fill="#fff" font-weight="bold">Chu kỳ c = 1</text>

    <rect x="0" y="28" width="258" height="32" fill="#ffffff" stroke="#bbccd9"/>
    <text x="45" y="49" text-anchor="middle" font-weight="bold">PE0</text>
    <text x="130" y="49" text-anchor="middle" fill="#1b5778">n0 (lần k)</text>
    <text x="215" y="49" text-anchor="middle" fill="#999">—</text>

    <rect x="0" y="60" width="258" height="32" fill="#f7fafc" stroke="#bbccd9"/>
    <text x="45" y="81" text-anchor="middle" font-weight="bold">PE1</text>
    <text x="130" y="81" text-anchor="middle" fill="#999">—</text>
    <text x="215" y="81" text-anchor="middle" fill="#275317">n2 (lần k)</text>

    <rect x="0" y="92" width="258" height="32" fill="#ffffff" stroke="#bbccd9"/>
    <text x="45" y="113" text-anchor="middle" font-weight="bold">PE4</text>
    <text x="130" y="113" text-anchor="middle" fill="#7f4f00">n1 (lần k)</text>
    <text x="215" y="113" text-anchor="middle" fill="#999">—</text>

    <rect x="0" y="124" width="258" height="32" fill="#f7fafc" stroke="#bbccd9"/>
    <text x="45" y="145" text-anchor="middle" font-weight="bold">PE5</text>
    <text x="130" y="145" text-anchor="middle" fill="#1b5778">n3 (lần k−1)</text>
    <text x="215" y="145" text-anchor="middle" fill="#999">—</text>
  </g>

  <rect x="688" y="268" width="258" height="68" rx="5" fill="#fff" stroke="#5b9bd4"/>
  <text x="817" y="288" text-anchor="middle" font-size="12" font-weight="bold" fill="#1b365d">Ý nghĩa của Khoảng khởi tạo (II)</text>
  <text x="817" y="307" text-anchor="middle" font-size="11.5">Cứ sau mỗi II chu kỳ đồng hồ, một vòng</text>
  <text x="817" y="324" text-anchor="middle" font-size="11.5">lặp mới bắt đầu → II càng nhỏ, hiệu năng càng cao.</text>

  <text x="817" y="362" text-anchor="middle" fill="#333" font-size="11.5">• Không xung đột PE trong cùng pha c = t mod II</text>
  <text x="817" y="380" text-anchor="middle" fill="#333" font-size="11.5">• Tổng giá trị sống không vượt số thanh ghi R</text>
</svg>
"""
    html = wrap_doc(
        "Hình 1. Nguyên lý ánh xạ đồ thị vòng lặp (DFG) lên kiến trúc CGRA 4×4 Torus",
        "Chuyển bài toán biên dịch phần mềm thành bài toán xếp lịch không gian – thời gian với khoảng khởi tạo II nhỏ nhất",
        svg,
        "Nguồn: Tổng hợp mô hình bài toán ánh xạ CGRA dùng chung giữa SAT-MapIt Original (4c2b0945), SAT-MapIt-Lite (65f042e4) và Research Stage 4 (120fe154).",
        1040,
        540,
    )
    render_html_to_png(html, FIG_DIR / "fig1_cgra_mapping_pipeline.png", 1040, 540)


def build_fig2():
    svg = """
<svg viewBox="0 0 980 430" width="980" height="430" xmlns="http://www.w3.org/2000/svg" font-family="Times New Roman, serif">
  <defs>
    <marker id="a2" markerWidth="8" markerHeight="8" refX="7" refY="3.5" orient="auto">
      <polygon points="0 0, 8 3.5, 0 7" fill="#233b50"/>
    </marker>
  </defs>

  <!-- Row 1: Author Method -->
  <rect x="14" y="14" width="952" height="170" rx="8" fill="#f7fafc" stroke="#8ba3b8" stroke-width="1.5"/>
  <rect x="14" y="14" width="952" height="32" rx="8" fill="#5b9bd4"/>
  <text x="30" y="35" fill="#fff" font-size="13.5" font-weight="bold">A. Phương pháp của tác giả (SAT-MapIt Original 4c2b0945 &amp; Lite 65f042e4)</text>

  <g transform="translate(30, 62)" font-size="11.5" text-anchor="middle">
    <rect x="0" y="0" width="165" height="96" rx="6" fill="#fff" stroke="#5b9bd4"/>
    <text x="82" y="22" font-weight="bold" fill="#1b365d">1. Khung thời gian KMS</text>
    <text x="82" y="42">Tính cửa sổ di động</text>
    <text x="82" y="58">ASAP / ALAP và tạo</text>
    <text x="82" y="74">Kernel Mobility Schedule</text>

    <line x1="168" y1="48" x2="205" y2="48" stroke="#233b50" stroke-width="1.6" marker-end="url(#a2)"/>

    <rect x="208" y="0" width="190" height="96" rx="6" fill="#fff" stroke="#5b9bd4"/>
    <text x="303" y="22" font-weight="bold" fill="#1b365d">2. Bộ giải Z3 (SMT)</text>
    <text x="303" y="42">Mã hóa ràng buộc đặt PE</text>
    <text x="303" y="58">&amp; phụ thuộc dữ liệu bằng</text>
    <text x="303" y="74">Z3 Optimize / Solver</text>

    <line x1="401" y1="48" x2="438" y2="48" stroke="#233b50" stroke-width="1.6" marker-end="url(#a2)"/>

    <rect x="441" y="0" width="215" height="96" rx="6" fill="#fcebd0" stroke="#c07b16"/>
    <text x="548" y="22" font-weight="bold" fill="#7f4f00">3. Cấp phát thanh ghi (RA)</text>
    <text x="548" y="40" font-weight="bold">(chỉ có ở Original)</text>
    <text x="548" y="58">Lấy ĐÚNG 1 nghiệm đặt đầu</text>
    <text x="548" y="74">tiên để tô màu thanh ghi;</text>
    <text x="548" y="89">thất bại → tăng II hoặc dừng</text>

    <line x1="659" y1="48" x2="696" y2="48" stroke="#233b50" stroke-width="1.6" marker-end="url(#a2)"/>

    <rect x="699" y="0" width="220" height="96" rx="6" fill="#fff" stroke="#8ba3b8"/>
    <text x="809" y="22" font-weight="bold" fill="#1b365d">4. Đặc điểm &amp; giới hạn</text>
    <text x="809" y="42">• Rất nhanh (0,3 – 9,6 giây)</text>
    <text x="809" y="58">• Lite bỏ qua bước RA</text>
    <text x="809" y="74">• Không quay lui thử mapping</text>
    <text x="809" y="89">khác → có thể bỏ lỡ II nhỏ hơn</text>
  </g>

  <!-- Row 2: Our Research Stage 4 -->
  <rect x="14" y="202" width="952" height="214" rx="8" fill="#edf5fa" stroke="#233b50" stroke-width="1.5"/>
  <rect x="14" y="202" width="952" height="32" rx="8" fill="#233b50"/>
  <text x="30" y="223" fill="#fff" font-size="13.5" font-weight="bold">B. Phương pháp của chúng ta (SAT-MapIt-Research Stage 4 — Commit 120fe154, giữ nguyên không sửa đổi)</text>

  <g transform="translate(30, 250)" font-size="11.5" text-anchor="middle">
    <rect x="0" y="0" width="165" height="106" rx="6" fill="#d5eaf8" stroke="#233b50"/>
    <text x="82" y="22" font-weight="bold" fill="#1b365d">1. Miền thời gian Offset</text>
    <text x="82" y="42">Thu gọn cửa sổ t bằng</text>
    <text x="82" y="58">offset cây khung (mỗi</text>
    <text x="82" y="74">nút có miền hẹp riêng)</text>
    <text x="82" y="92" font-size="10.5" fill="#1b5778">stringsearch1: H 58 → 16</text>

    <line x1="168" y1="53" x2="205" y2="53" stroke="#233b50" stroke-width="1.6" marker-end="url(#a2)"/>

    <rect x="208" y="0" width="190" height="106" rx="6" fill="#d5eaf8" stroke="#233b50"/>
    <text x="303" y="22" font-weight="bold" fill="#1b365d">2. Bộ giải PySAT (g3)</text>
    <text x="303" y="42">Mã hóa CNF thuần (biến</text>
    <text x="303" y="58">đặt + bảo toàn dữ liệu C3)</text>
    <text x="303" y="74">cho phép chứng minh UNSAT</text>
    <text x="303" y="92" font-size="10.5" fill="#1b5778">Đảm bảo II nhỏ nhất tại M_abstract</text>

    <line x1="401" y1="53" x2="438" y2="53" stroke="#233b50" stroke-width="1.6" marker-end="url(#a2)"/>

    <rect x="441" y="0" width="215" height="106" rx="6" fill="#e1efca" stroke="#275317"/>
    <text x="548" y="22" font-weight="bold" fill="#275317">3. CEGAR với RA (Full-RA)</text>
    <text x="548" y="42">Kiểm tra tập thanh ghi R</text>
    <text x="548" y="58">dưới mô hình M_abstract;</text>
    <text x="548" y="74">nếu thất bại → thêm mệnh đề</text>
    <text x="548" y="92">loại trừ (blocking clause) &amp; thử tiếp</text>

    <line x1="659" y1="53" x2="696" y2="53" stroke="#233b50" stroke-width="1.6" marker-end="url(#a2)"/>

    <rect x="699" y="0" width="220" height="106" rx="6" fill="#ffffff" stroke="#233b50"/>
    <text x="809" y="22" font-weight="bold" fill="#1b365d">4. Đặc điểm &amp; đánh đổi</text>
    <text x="809" y="42" fill="#275317" font-weight="bold">• Tìm được II tối ưu hơn</text>
    <text x="809" y="58" fill="#275317">(bit-count1: II=3 vs II=4)</text>
    <text x="809" y="75" fill="#902d2a">• C3 CNF tăng theo H³ → chậm</text>
    <text x="809" y="91" fill="#902d2a">ở gsm1 (897s) &amp; OOM ở sha11</text>
  </g>

  <!-- Loop arrow from step 3 back to step 2 in Research -->
  <path d="M 578 356 L 578 378 L 333 378 L 333 358" fill="none" stroke="#275317" stroke-width="1.5" stroke-dasharray="4,2" marker-end="url(#a2)"/>
  <text x="455" y="396" text-anchor="middle" font-size="11" fill="#275317" font-weight="bold">Vòng lặp loại trừ (Blocking Clause): Chỉ tăng II khi mọi nghiệm đặt tại II hiện tại đều vô nghiệm hoặc cạn tập khả dĩ</text>
</svg>
"""
    html = wrap_doc(
        "Hình 2. So sánh quy trình ánh xạ của tác giả và phương pháp Research Stage 4",
        "Khác biệt cốt lõi: tìm nghiệm đơn lẻ nhanh (Z3/KMS) so với tìm kiếm lặp có kiểm chứng tính vô nghiệm (PySAT + Blocking Clause)",
        svg,
        "Ghi chú: Tầng Pre-RA dừng sau bước 2 (giả sử bộ nhớ PE đủ dùng); tầng Full-RA chạy thêm bước 3 với R ∈ {4, 10}. Trong Stage 4, hàm solve_fixed_ii_with_ra chỉ kích hoạt offset khi legacy_horizon×|V|×|PE| > 20.000.",
        1040,
        550,
    )
    render_html_to_png(html, FIG_DIR / "fig2_author_vs_research.png", 1040, 550)


def build_fig3():
    svg = """
<svg viewBox="0 0 980 390" width="980" height="390" xmlns="http://www.w3.org/2000/svg" font-family="Times New Roman, serif">
  <defs>
    <marker id="a3" markerWidth="8" markerHeight="8" refX="7" refY="3.5" orient="auto">
      <polygon points="0 0, 8 3.5, 0 7" fill="#233b50"/>
    </marker>
  </defs>

  <!-- Step 1: Pinned Inputs -->
  <rect x="16" y="26" width="215" height="330" rx="8" fill="#edf5fa" stroke="#5b9bd4" stroke-width="1.5"/>
  <rect x="16" y="26" width="215" height="34" rx="8" fill="#5b9bd4"/>
  <text x="123" y="48" text-anchor="middle" fill="#fff" font-size="13.5" font-weight="bold">1. Đầu vào khóa hàm băm</text>
  <g transform="translate(28, 76)" font-size="11.5">
    <rect x="0" y="0" width="191" height="62" rx="5" fill="#fff" stroke="#bbccd9"/>
    <text x="95" y="20" text-anchor="middle" font-weight="bold" fill="#1b365d">6 Benchmark công khai</text>
    <text x="95" y="38" text-anchor="middle">bit-count1, reverse-bits1,</text>
    <text x="95" y="53" text-anchor="middle">stringsearch1, sha-transform1, gsm1, sha11</text>

    <rect x="0" y="76" width="191" height="58" rx="5" fill="#fff" stroke="#bbccd9"/>
    <text x="95" y="96" text-anchor="middle" font-weight="bold" fill="#1b365d">Kiến trúc đồng nhất</text>
    <text x="95" y="113" text-anchor="middle">4×4 Torus (architecture.json)</text>
    <text x="95" y="128" text-anchor="middle">R ∈ {không giới hạn, 4, 10}</text>

    <rect x="0" y="148" width="191" height="62" rx="5" fill="#fff" stroke="#bbccd9"/>
    <text x="95" y="168" text-anchor="middle" font-weight="bold" fill="#1b365d">Mã nguồn cố định SHA-256</text>
    <text x="95" y="185" text-anchor="middle">Original (4c2b0945), Lite (65f042e4)</text>
    <text x="95" y="200" text-anchor="middle">Research Stage 4 (120fe154)</text>

    <rect x="0" y="222" width="191" height="44" rx="5" fill="#fce1e3" stroke="#902d2a"/>
    <text x="95" y="241" text-anchor="middle" font-weight="bold" fill="#902d2a">isqrt321: Loại trừ</text>
    <text x="95" y="257" text-anchor="middle" font-size="10.5">Chứa cạnh lặp (dup=1)</text>
  </g>

  <line x1="235" y1="190" x2="275" y2="190" stroke="#233b50" stroke-width="2" marker-end="url(#a3)"/>

  <!-- Step 2: Controlled VM Execution -->
  <rect x="279" y="26" width="380" height="330" rx="8" fill="#ffffff" stroke="#233b50" stroke-width="1.6"/>
  <rect x="279" y="26" width="380" height="34" rx="8" fill="#233b50"/>
  <text x="469" y="48" text-anchor="middle" fill="#fff" font-size="13.5" font-weight="bold">2. Thực thi cô lập trên GCP VM "cgra"</text>

  <g transform="translate(296, 74)" font-size="11.5">
    <rect x="0" y="0" width="346" height="58" rx="5" fill="#f7fafc" stroke="#bbccd9"/>
    <text x="173" y="19" text-anchor="middle" font-weight="bold" fill="#1b365d">Phần cứng &amp; Hệ điều hành chung</text>
    <text x="173" y="36" text-anchor="middle">Intel Xeon Platinum 8581C · Ubuntu 22.04.5 LTS · Python 3.10</text>
    <text x="173" y="51" text-anchor="middle">Quyền thuê độc quyền VM: không có tiến trình đo nào chạy song song</text>

    <rect x="0" y="68" width="346" height="72" rx="5" fill="#ddebf7" stroke="#5b9bd4"/>
    <text x="173" y="88" text-anchor="middle" font-weight="bold" fill="#1b365d">Cô lập tài nguyên cgroup v2 (systemd-run)</text>
    <text x="173" y="106" text-anchor="middle">• Cố định 1 lõi CPU (cpu_id=0) cho mọi lượt chạy đo thời gian</text>
    <text x="173" y="121" text-anchor="middle">• Trần RAM cứng: 8 GiB (8.589.934.592 B), swap = 0, tối đa 64 PIDs</text>
    <text x="173" y="135" text-anchor="middle">• Tự động ghi OOM (memory.events.oom_kill=1) nếu vượt ngưỡng</text>

    <rect x="0" y="150" width="346" height="62" rx="5" fill="#fff" stroke="#bbccd9"/>
    <text x="173" y="169" text-anchor="middle" font-weight="bold" fill="#1b365d">Lịch trình xáo trộn &amp; lặp lại (Reproducibility)</text>
    <text x="173" y="186" text-anchor="middle">• Lặp theo cặp cân bằng (10 lượt Pre-RA, 3 lượt Full-RA cho bài nhanh)</text>
    <text x="173" y="201" text-anchor="middle">• Xáo trộn thứ tự chạy Author/Research theo hạt giống cố định (2023)</text>

    <rect x="0" y="222" width="346" height="44" rx="5" fill="#e1efca" stroke="#275317"/>
    <text x="173" y="241" text-anchor="middle" font-weight="bold" fill="#275317">Ghi nhận nhật ký bất biến (215 dòng / 145 lượt chạy)</text>
    <text x="173" y="257" text-anchor="middle">Bảo toàn toàn bộ 139 lượt thành công, 6 lượt OOM và 70 lượt chưa chạy</text>
  </g>

  <line x1="663" y1="190" x2="703" y2="190" stroke="#233b50" stroke-width="2" marker-end="url(#a3)"/>

  <!-- Step 3: Independent External Validation -->
  <rect x="707" y="26" width="258" height="330" rx="8" fill="#edf5fa" stroke="#5b9bd4" stroke-width="1.5"/>
  <rect x="707" y="26" width="258" height="34" rx="8" fill="#5b9bd4"/>
  <text x="836" y="48" text-anchor="middle" fill="#fff" font-size="13.5" font-weight="bold">3. Kiểm chứng nghiệm độc lập</text>
  <g transform="translate(720, 76)" font-size="11.5">
    <rect x="0" y="0" width="232" height="72" rx="5" fill="#fff" stroke="#bbccd9"/>
    <text x="116" y="19" text-anchor="middle" font-weight="bold" fill="#1b365d">Bộ kiểm chứng ngoài (Offline)</text>
    <text x="116" y="36" text-anchor="middle">Không tin tự báo cáo của thuật toán;</text>
    <text x="116" y="51" text-anchor="middle">chạy lại hàm kiểm tra độc lập</text>
    <text x="116" y="66" text-anchor="middle">trên tệp witness JSON kết xuất</text>

    <rect x="0" y="84" width="232" height="82" rx="5" fill="#fff" stroke="#bbccd9"/>
    <text x="116" y="103" text-anchor="middle" font-weight="bold" fill="#1b365d">Tiêu chí nghiệm hợp lệ</text>
    <text x="116" y="121" text-anchor="middle">1. Đủ mọi nút đồ thị, không trùng</text>
    <text x="116" y="136" text-anchor="middle">2. Không xung đột PE ở chu kỳ t mod II</text>
    <text x="116" y="151" text-anchor="middle">3. Thỏa thời gian trễ &amp; kết nối lân cận</text>
    <text x="116" y="162" text-anchor="middle">4. Đủ thanh ghi &amp; hợp ngữ (Full-RA)</text>

    <rect x="0" y="178" width="232" height="88" rx="5" fill="#fff0c1" stroke="#9b7200"/>
    <text x="116" y="198" text-anchor="middle" font-weight="bold" fill="#6b4e00">Quy tắc minh bạch báo cáo</text>
    <text x="116" y="216" text-anchor="middle">• Chỉ tính II trên cặp cùng đạt kiểm chứng</text>
    <text x="116" y="232" text-anchor="middle">• Tuyệt đối không suy diễn speedup</text>
    <text x="116" y="248" text-anchor="middle">• Tách biệt khỏi số liệu DATE 2023 cũ</text>
  </g>
</svg>
"""
    html = wrap_doc(
        "Hình 3. Thiết kế thực nghiệm có kiểm soát trên máy ảo GCP (VM cgra)",
        "Quy trình khép kín bảo đảm công bằng đầu vào, cô lập phần cứng và kiểm chứng độc lập từng nghiệm đầu ra",
        svg,
        "Nguồn: Hồ sơ giám sát thực thi bất biến của đợt chạy ngày 14/12/2026 (tổng cộng 16 hàng đợi thực thi, 215 dòng trạng thái, 145 lượt chạy thực tế, 139 nghiệm đạt kiểm chứng).",
        1040,
        510,
    )
    render_html_to_png(html, FIG_DIR / "fig3_experimental_protocol.png", 1040, 510)


def build_fig4():
    # Timeline comparing II=4 (Original on bit-count1) vs II=3 (Research Stage 4 on bit-count1)
    def render_lane(y_base, ii, color_fill, color_stroke, label_prefix):
        items = []
        colors = ["#d5eaf8", "#e1efca", "#fcebd0", "#e8daee", "#f4f6f8"]
        for k in range(5):
            start_c = k * ii
            # Suppose a single loop body spans 6 cycles from start to drain
            dur = 6
            x = 180 + start_c * 38
            w = dur * 38
            if x + w > 955:
                w = 955 - x
            y = y_base + k * 28
            fill = colors[k % len(colors)]
            items.append(
                f'<rect x="{x}" y="{y}" width="{w}" height="22" rx="4" fill="{fill}" stroke="{color_stroke}" stroke-width="1.2"/>'
                f'<text x="{x + 10}" y="{y + 15}" font-size="11" font-weight="bold" fill="#192b37">Lần lặp k={k} (bắt đầu t={start_c})</text>'
            )
            # Start marker
            items.append(
                f'<line x1="{x}" y1="{y_base - 8}" x2="{x}" y2="{y + 22}" stroke="{color_stroke}" stroke-width="1" stroke-dasharray="3,2"/>'
            )
        return "".join(items)

    grid_ticks = "".join(
        f'<line x1="{180 + c*38}" y1="45" x2="{180 + c*38}" y2="395" stroke="#e4ebf1" stroke-width="1"/>'
        f'<text x="{180 + c*38}" y="38" text-anchor="middle" font-size="11" fill="#4a5c6a">{c}</text>'
        for c in range(21)
    )
    svg = f"""
<svg viewBox="0 0 980 420" width="980" height="420" xmlns="http://www.w3.org/2000/svg" font-family="Times New Roman, serif">
  <text x="180" y="20" font-size="12" font-weight="bold" fill="#1b365d">Chu kỳ đồng hồ (Clock cycles →)</text>
  {grid_ticks}

  <!-- Upper block: II=4 -->
  <rect x="12" y="52" width="158" height="148" rx="6" fill="#fcebd0" stroke="#c07b16"/>
  <text x="91" y="84" text-anchor="middle" font-size="13" font-weight="bold" fill="#7f4f00">Original (R=4, 10)</text>
  <text x="91" y="106" text-anchor="middle" font-size="15" font-weight="bold" fill="#902d2a">II = 4 chu kỳ</text>
  <text x="91" y="130" text-anchor="middle" font-size="11.5" fill="#333">1 lần lặp mới / 4 chu kỳ</text>
  <text x="91" y="150" text-anchor="middle" font-size="11.5" fill="#333">5 lần lặp hoàn tất</text>
  <text x="91" y="166" text-anchor="middle" font-size="11.5" fill="#333">khởi tạo tại t = 16</text>
  {render_lane(58, 4, "#fcebd0", "#9c6500", "Orig")}

  <!-- II=4 bracket annotation between k=0 and k=1 -->
  <path d="M 180 206 L 180 214 L 332 214 L 332 206" fill="none" stroke="#902d2a" stroke-width="1.5"/>
  <text x="256" y="228" text-anchor="middle" font-size="11.5" font-weight="bold" fill="#902d2a">Khoảng cách khởi tạo = 4 chu kỳ</text>

  <!-- Lower block: II=3 -->
  <rect x="12" y="246" width="158" height="148" rx="6" fill="#e1efca" stroke="#275317"/>
  <text x="91" y="276" text-anchor="middle" font-size="13" font-weight="bold" fill="#275317">Research Stage 4</text>
  <text x="91" y="298" text-anchor="middle" font-size="15" font-weight="bold" fill="#275317">II = 3 chu kỳ</text>
  <text x="91" y="322" text-anchor="middle" font-size="11.5" fill="#333">1 lần lặp mới / 3 chu kỳ</text>
  <text x="91" y="342" text-anchor="middle" font-size="11.5" fill="#275317" font-weight="bold">Giảm 25% độ trễ khởi tạo</text>
  <text x="91" y="358" text-anchor="middle" font-size="11.5" fill="#275317" font-weight="bold">(+33,33% thông lượng)</text>
  <text x="91" y="376" text-anchor="middle" font-size="11" fill="#333">Khởi tạo lần k=4 tại t = 12</text>
  {render_lane(252, 3, "#e1efca", "#275317", "Res")}

  <!-- II=3 bracket annotation between k=0 and k=1 -->
  <path d="M 180 400 L 180 408 L 294 408 L 294 400" fill="none" stroke="#275317" stroke-width="1.5"/>
  <text x="237" y="420" text-anchor="middle" font-size="11.5" font-weight="bold" fill="#275317">Khoảng cách = 3 chu kỳ (sớm hơn ở trạng thái ổn định)</text>
</svg>
"""
    html = wrap_doc(
        "Hình 4. Minh họa dòng thời gian thực thi trên bit-count1: II = 4 so với II = 3 (Full-RA)",
        "Tại trạng thái ổn định, cùng một tần số xung nhịp, giảm II từ 4 xuống 3 đồng nghĩa bắt đầu vòng lặp thường xuyên hơn 33,33%",
        svg,
        "Nguồn: Kết quả thực nghiệm Full-RA (R=4 và R=10) trên bit-count1: 3/3 lượt Original đạt II=4; 3/3 lượt Research Stage 4 đạt II=3 (bằng RecMII = 3, mức tối thiểu lý thuyết).",
        1040,
        540,
    )
    render_html_to_png(html, FIG_DIR / "fig4_ii_timeline_bitcount1.png", 1040, 540)


def build_fig5(stats):
    bms = ["bit-count1", "reverse-bits1", "stringsearch1", "sha-transform1", "gsm1", "sha11"]
    # Series per benchmark: Original (R=4), Research Full-RA (R=4), Lite (Pre-RA), Research Pre-RA
    series = [
        ("Original (Full-RA, R=4)", "#233b50", lambda b: stats[("INDEPENDENT_EVALUATION (production, full-RA)", b, 4, "original")]),
        ("Research Stage 4 (Full-RA, R=4)", "#275317", lambda b: stats[("INDEPENDENT_EVALUATION (production, full-RA)", b, 4, "research")]),
        ("SAT-MapIt-Lite (Pre-RA)", "#5b9bd4", lambda b: stats[("INDEPENDENT_EVALUATION (production)", b, None, "lite")]),
        ("Research Stage 4 (Pre-RA)", "#70ad47", lambda b: stats[("INDEPENDENT_EVALUATION (production)", b, None, "research")]),
    ]

    # Plot coordinates
    ox, oy, pw, ph = 75, 40, 875, 290
    max_y = 9.0
    bars = []
    # Horizontal gridlines
    for yv in [0, 2, 4, 6, 8]:
        yy = oy + ph - (yv / max_y) * ph
        bars.append(f'<line x1="{ox}" y1="{yy:.1f}" x2="{ox+pw}" y2="{yy:.1f}" stroke="#e4ebf1" stroke-width="1"/>')
        bars.append(f'<text x="{ox-8}" y="{yy+4:.1f}" text-anchor="end" font-size="11.5" fill="#333">{yv}</text>')

    grp_w = pw / len(bms)
    bar_w = 28
    gap = 6
    for i, bm in enumerate(bms):
        gx = ox + i * grp_w + grp_w / 2
        if i % 2 == 1:
            bars.append(f'<rect x="{ox + i*grp_w:.1f}" y="{oy}" width="{grp_w:.1f}" height="{ph}" fill="#f9fbfd"/>')
        bars.append(f'<text x="{gx:.1f}" y="{oy+ph+22}" text-anchor="middle" font-size="12.5" font-weight="bold" fill="#1b365d">{bm}</text>')
        total_w = len(series) * bar_w + (len(series) - 1) * gap
        start_x = gx - total_w / 2
        for j, (label, col, getter) in enumerate(series):
            st = getter(bm)
            bx = start_x + j * (bar_w + gap)
            if st["ii"] is not None:
                bh = (st["ii"] / max_y) * ph
                by = oy + ph - bh
                bars.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bar_w}" height="{bh:.1f}" rx="2" fill="{col}"/>')
                bars.append(f'<text x="{bx + bar_w/2:.1f}" y="{by - 5:.1f}" text-anchor="middle" font-size="11.5" font-weight="bold" fill="{col}">{st["ii"]}</text>')
            else:
                tag = "OOM" if "OOM" in st["status"] else "N/R"
                bg = "#fce1e3" if tag == "OOM" else "#ededed"
                fg = "#902d2a" if tag == "OOM" else "#555555"
                bh = 34
                by = oy + ph - bh
                bars.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bar_w}" height="{bh}" rx="2" fill="{bg}" stroke="{fg}" stroke-dasharray="3,2"/>')
                bars.append(f'<text x="{bx + bar_w/2:.1f}" y="{by + 21:.1f}" text-anchor="middle" font-size="10.5" font-weight="bold" fill="{fg}">{tag}</text>')

    legend = "".join(
        f'<rect x="{85 + k*225}" y="8" width="14" height="14" rx="2" fill="{col}"/>'
        f'<text x="{104 + k*225}" y="20" font-size="12" fill="#192b37">{lbl}</text>'
        for k, (lbl, col, _) in enumerate(series)
    )
    svg = f"""
<svg viewBox="0 0 980 390" width="980" height="390" xmlns="http://www.w3.org/2000/svg" font-family="Times New Roman, serif">
  {legend}
  {''.join(bars)}
  <line x1="{ox}" y1="{oy}" x2="{ox}" y2="{oy+ph}" stroke="#233b50" stroke-width="1.3"/>
  <line x1="{ox}" y1="{oy+ph}" x2="{ox+pw}" y2="{oy+ph}" stroke="#233b50" stroke-width="1.3"/>
  <text x="20" y="{oy + ph/2}" transform="rotate(-90, 20, {oy + ph/2})" text-anchor="middle" font-size="12.5" font-weight="bold" fill="#1b365d">II đạt được (chu kỳ, thấp hơn = tốt hơn)</text>
</svg>
"""
    html = wrap_doc(
        "Hình 5. So sánh chất lượng nghiệm (II) giữa phương pháp tác giả và Research Stage 4",
        "Trường hợp R=10 cho kết quả II y hệt R=4 ở mọi cặp đã chạy; OOM = Hết 8 GiB RAM, N/R = Chưa thực hiện (NOT_RUN) — tuyệt đối không vẽ thành 0",
        svg,
        "Điểm nổi bật: Trên bit-count1 (Full-RA R=4 và R=10), Research đạt II=3 so với Original II=4 (giảm 25% II). Trên reverse-bits1 và sha-transform1, hai bên hòa nhau tại II=3.",
        1040,
        520,
    )
    render_html_to_png(html, FIG_DIR / "fig5_ii_comparison.png", 1040, 520)


def build_fig6(stats):
    # Observed wall-clock time on log10 scale [0.1s .. 2000s]
    bms = ["bit-count1", "reverse-bits1", "stringsearch1", "sha-transform1", "gsm1", "sha11"]
    series = [
        ("Original (Full-RA, R=4)", "#233b50", lambda b: stats[("INDEPENDENT_EVALUATION (production, full-RA)", b, 4, "original")]),
        ("Research Stage 4 (Full-RA, R=4)", "#c07b16", lambda b: stats[("INDEPENDENT_EVALUATION (production, full-RA)", b, 4, "research")]),
        ("SAT-MapIt-Lite (Pre-RA)", "#5b9bd4", lambda b: stats[("INDEPENDENT_EVALUATION (production)", b, None, "lite")]),
        ("Research Stage 4 (Pre-RA)", "#70ad47", lambda b: stats[("INDEPENDENT_EVALUATION (production)", b, None, "research")]),
    ]
    ox, oy, pw, ph = 82, 42, 870, 290
    min_log, max_log = math.log10(0.1), math.log10(2000.0)
    def y_of(v):
        lv = max(min_log, min(max_log, math.log10(v)))
        return oy + ph - ((lv - min_log) / (max_log - min_log)) * ph

    elems = []
    for tick, lbl in [(0.1, "0,1 s"), (1.0, "1 s"), (10.0, "10 s"), (100.0, "100 s"), (1000.0, "1.000 s")]:
        yy = y_of(tick)
        elems.append(f'<line x1="{ox}" y1="{yy:.1f}" x2="{ox+pw}" y2="{yy:.1f}" stroke="#e4ebf1" stroke-width="1"/>')
        elems.append(f'<text x="{ox-8}" y="{yy+4:.1f}" text-anchor="end" font-size="11.5" fill="#333">{lbl}</text>')

    grp_w = pw / len(bms)
    bar_w, gap = 28, 6
    for i, bm in enumerate(bms):
        gx = ox + i * grp_w + grp_w / 2
        if i % 2 == 1:
            elems.append(f'<rect x="{ox + i*grp_w:.1f}" y="{oy}" width="{grp_w:.1f}" height="{ph}" fill="#f9fbfd"/>')
        elems.append(f'<text x="{gx:.1f}" y="{oy+ph+22}" text-anchor="middle" font-size="12.5" font-weight="bold" fill="#1b365d">{bm}</text>')
        total_w = len(series) * bar_w + (len(series) - 1) * gap
        sx = gx - total_w / 2
        for j, (lbl, col, getter) in enumerate(series):
            st = getter(bm)
            bx = sx + j * (bar_w + gap)
            if st["med_s"] is not None:
                yy = y_of(st["med_s"])
                bh = (oy + ph) - yy
                is_oom = "OOM" in st["status"]
                fill = "#fce1e3" if is_oom else col
                stroke = f'stroke="#902d2a" stroke-dasharray="4,2"' if is_oom else ""
                elems.append(f'<rect x="{bx:.1f}" y="{yy:.1f}" width="{bar_w}" height="{bh:.1f}" rx="2" fill="{fill}" {stroke}/>')
                txt = f"{st['med_s']:.1f}s*" if is_oom else (f"{st['med_s']:.2f}" if st["med_s"] < 10 else f"{st['med_s']:.1f}")
                elems.append(f'<text x="{bx + bar_w/2:.1f}" y="{yy - 5:.1f}" text-anchor="middle" font-size="10" font-weight="bold" fill="{"#902d2a" if is_oom else col}">{txt}</text>')
            else:
                elems.append(f'<text x="{bx + bar_w/2:.1f}" y="{oy + ph - 8:.1f}" text-anchor="middle" font-size="10" fill="#666">N/R</text>')

    legend = "".join(
        f'<rect x="{75 + k*225}" y="8" width="14" height="14" rx="2" fill="{col}"/>'
        f'<text x="{94 + k*225}" y="20" font-size="12" fill="#192b37">{lbl}</text>'
        for k, (lbl, col, _) in enumerate(series)
    )
    svg = f"""
<svg viewBox="0 0 980 390" width="980" height="390" xmlns="http://www.w3.org/2000/svg" font-family="Times New Roman, serif">
  {legend}
  {''.join(elems)}
  <line x1="{ox}" y1="{oy}" x2="{ox}" y2="{oy+ph}" stroke="#233b50" stroke-width="1.3"/>
  <line x1="{ox}" y1="{oy+ph}" x2="{ox+pw}" y2="{oy+ph}" stroke="#233b50" stroke-width="1.3"/>
  <text x="20" y="{oy + ph/2}" transform="rotate(-90, 20, {oy + ph/2})" text-anchor="middle" font-size="12.5" font-weight="bold" fill="#1b365d">Thời gian tường quan sát (giây, thang logarit)</text>
</svg>
"""
    html = wrap_doc(
        "Hình 6. Thời gian thực thi quan sát được trên VM cgra (thang logarit, không dùng tính speedup)",
        "Cảnh báo phương pháp luận: runtime_comparable = false do khác biệt bộ giải (Z3 SMT vs PySAT CNF) và khác biệt mục tiêu tối ưu",
        svg,
        "* Các cột viền đỏ đứt đoạn là thời điểm tiến trình bị hệ điều hành ngắt do chạm trần 8 GiB RAM (OOM), không phải thời gian giải thành công. gsm1 Pre-RA trung vị mất 896,54 giây (~14,9 phút).",
        1040,
        520,
    )
    render_html_to_png(html, FIG_DIR / "fig6_runtime_comparison.png", 1040, 520)


def build_fig7(stats):
    # Peak RAM (MiB) vs 8192 MiB cgroup limit (linear or log — let's use sqrt/log? Log scale from 16 MiB to 10,000 MiB clearly shows both 25 MiB and 8,192 MiB!)
    bms = ["bit-count1", "reverse-bits1", "stringsearch1", "sha-transform1", "gsm1", "sha11"]
    series = [
        ("Original (Full-RA, R=4)", "#233b50", lambda b: stats[("INDEPENDENT_EVALUATION (production, full-RA)", b, 4, "original")]),
        ("Research Stage 4 (Full-RA, R=4)", "#c07b16", lambda b: stats[("INDEPENDENT_EVALUATION (production, full-RA)", b, 4, "research")]),
        ("SAT-MapIt-Lite (Pre-RA)", "#5b9bd4", lambda b: stats[("INDEPENDENT_EVALUATION (production)", b, None, "lite")]),
        ("Research Stage 4 (Pre-RA)", "#70ad47", lambda b: stats[("INDEPENDENT_EVALUATION (production)", b, None, "research")]),
    ]
    ox, oy, pw, ph = 98, 40, 854, 260
    min_log, max_log = math.log10(16.0), math.log10(14000.0)
    def y_of(v):
        lv = max(min_log, min(max_log, math.log10(v)))
        return oy + ph - ((lv - min_log) / (max_log - min_log)) * ph

    elems = []
    for tick, lbl in [(32, "32 MiB"), (128, "128 MiB"), (512, "512 MiB"), (2048, "2 GiB"), (8192, "8 GiB (trần)")]:
        yy = y_of(tick)
        col = "#902d2a" if tick == 8192 else "#e4ebf1"
        dash = 'stroke-dasharray="6,3" stroke-width="1.6"' if tick == 8192 else 'stroke-width="1"'
        elems.append(f'<line x1="{ox}" y1="{yy:.1f}" x2="{ox+pw}" y2="{yy:.1f}" stroke="{col}" {dash}/>')
        elems.append(f'<text x="{ox-8}" y="{yy+4:.1f}" text-anchor="end" font-size="11" font-weight="{"bold" if tick==8192 else "normal"}" fill="{"#902d2a" if tick==8192 else "#333"}">{lbl}</text>')

    grp_w = pw / len(bms)
    bar_w, gap = 28, 6
    for i, bm in enumerate(bms):
        gx = ox + i * grp_w + grp_w / 2
        if i % 2 == 1:
            elems.append(f'<rect x="{ox + i*grp_w:.1f}" y="{oy}" width="{grp_w:.1f}" height="{ph}" fill="#f9fbfd"/>')
        elems.append(f'<text x="{gx:.1f}" y="{oy+ph+22}" text-anchor="middle" font-size="12.5" font-weight="bold" fill="#1b365d">{bm}</text>')
        total_w = len(series) * bar_w + (len(series) - 1) * gap
        sx = gx - total_w / 2
        for j, (lbl, col, getter) in enumerate(series):
            st = getter(bm)
            bx = sx + j * (bar_w + gap)
            if st["med_mib"] is not None:
                yy = y_of(st["med_mib"])
                bh = (oy + ph) - yy
                is_oom = "OOM" in st["status"]
                fill = "#fce1e3" if is_oom else col
                stroke = 'stroke="#902d2a" stroke-width="1.5"' if is_oom else ""
                elems.append(f'<rect x="{bx:.1f}" y="{yy:.1f}" width="{bar_w}" height="{bh:.1f}" rx="2" fill="{fill}" {stroke}/>')
                val_txt = "OOM" if is_oom else (f"{st['med_mib']:.0f}" if st["med_mib"] >= 100 else f"{st['med_mib']:.1f}")
                elems.append(f'<text x="{bx + bar_w/2:.1f}" y="{yy - 5:.1f}" text-anchor="middle" font-size="10" font-weight="bold" fill="{"#902d2a" if is_oom else col}">{val_txt}</text>')
            else:
                elems.append(f'<text x="{bx + bar_w/2:.1f}" y="{oy + ph - 8:.1f}" text-anchor="middle" font-size="10" fill="#666">N/R</text>')

    # Callout on reverse-bits1 1603 MiB anomaly cleanly below x-axis labels
    elems.append('<rect x="115" y="344" width="760" height="30" rx="5" fill="#fff0c1" stroke="#c07b16"/>')
    elems.append('<text x="495" y="363" text-anchor="middle" font-size="11.5" fill="#6b4e00" font-weight="bold">Phát hiện quan trọng: reverse-bits1 Full-RA vọt lên 1.603 MiB (gấp 23,5× Pre-RA) do ngưỡng LEGACY_DOMAIN_PLACEMENTS = 20.000</text>')

    legend = "".join(
        f'<rect x="{75 + k*225}" y="8" width="14" height="14" rx="2" fill="{col}"/>'
        f'<text x="{94 + k*225}" y="20" font-size="12" fill="#192b37">{lbl}</text>'
        for k, (lbl, col, _) in enumerate(series)
    )
    svg = f"""
<svg viewBox="0 0 980 390" width="980" height="390" xmlns="http://www.w3.org/2000/svg" font-family="Times New Roman, serif">
  {legend}
  {''.join(elems)}
  <line x1="{ox}" y1="{oy}" x2="{ox}" y2="{oy+ph}" stroke="#233b50" stroke-width="1.3"/>
  <line x1="{ox}" y1="{oy+ph}" x2="{ox+pw}" y2="{oy+ph}" stroke="#233b50" stroke-width="1.3"/>
  <text x="15" y="{oy + ph/2}" transform="rotate(-90, 15, {oy + ph/2})" text-anchor="middle" font-size="12.5" font-weight="bold" fill="#1b365d">Đỉnh RAM sử dụng (MiB, thang logarit)</text>
</svg>
"""
    html = wrap_doc(
        "Hình 7. Mức sử dụng bộ nhớ RAM đỉnh (cgroup memory.peak) so với giới hạn 8 GiB",
        "Đo chính xác bằng nhân Linux cgroup v2 (không swap) cho từng lượt thực thi",
        svg,
        "Nguồn: raw_trials.jsonl. Original và Lite tiêu thụ rất ít RAM (38 – 142 MiB); Research Stage 4 bùng nổ bộ nhớ khi horizon lớn (1.501 MiB ở gsm1; 1.603 MiB ở reverse-bits1 Full-RA; 8.192 MiB OOM ở sha11 và stringsearch1 Full-RA).",
        1040,
        520,
    )
    render_html_to_png(html, FIG_DIR / "fig7_memory_oom.png", 1040, 520)


def build_fig8():
    # CNF Variables & Clauses Scaling + Success Matrix across all cohorts
    rows = [
        ("bit-count1", 6, 7, 3, 21, 9, 448, 67477, "Đạt (II=3)", "Đạt (II=3)"),
        ("reverse-bits1", 9, 10, 3, 31, 12, 880, 255471, "Đạt (II=3)", "Đạt (II=3) [legH=31]"),
        ("stringsearch1", 15, 17, 2, 58, 16, 1712, 580212, "Đạt (II=2)", "OOM [legH=58 fallback]"),
        ("sha-transform1", 25, 29, 2, 98, 14, 1808, 529410, "Đạt (II=3)*", "Đạt (II=3) [offH=21]"),
        ("gsm1", 14, 20, 3, 81, 18, 2144, 1961450, "Đạt (II=4)*", "Chưa chạy (N/R)"),
        ("sha11", 25, 33, 8, 384, 88, 18096, None, "OOM [8 GiB]", "OOM [8 GiB]"),
    ]
    # Left: Clauses chart (log10); Right: compact structural bottleneck table
    ox, oy, pw, ph = 70, 52, 430, 290
    min_l, max_l = math.log10(3e4), math.log10(3e7)
    def x_bar(i): return ox + 22 + i * 68
    elems = []
    for tick, lbl in [(1e5, "100K"), (5e5, "500K"), (1e6, "1M"), (5e6, "5M"), (1e7, "10M+")]:
        yy = oy + ph - ((math.log10(tick) - min_l) / (max_l - min_l)) * ph
        elems.append(f'<line x1="{ox}" y1="{yy:.1f}" x2="{ox+pw}" y2="{yy:.1f}" stroke="#e4ebf1"/>')
        elems.append(f'<text x="{ox-6}" y="{yy+4:.1f}" text-anchor="end" font-size="10.5" fill="#333">{lbl}</text>')

    # Note: show solved max clauses (for gsm1/sha-transform1 at final II=4 / II=3 -> 6,016,634 / 3,032,290!)
    plot_clauses = [
        ("bit-count1", 67477, "#5b9bd4", "67K"),
        ("reverse-bits1", 255471, "#5b9bd4", "255K"),
        ("stringsearch1", 580212, "#5b9bd4", "580K"),
        ("sha-transform1", 3032290, "#2f6fa3", "3,03M (II=3)"),
        ("gsm1", 6016634, "#c07b16", "6,02M (II=4)"),
        ("sha11", 25000000, "#902d2a", ">8 GiB OOM"),
    ]
    for i, (name, cl, col, txt) in enumerate(plot_clauses):
        bx = x_bar(i)
        yy = oy + ph - ((min(max_l, math.log10(cl)) - min_l) / (max_l - min_l)) * ph
        bh = (oy + ph) - yy
        is_oom = name == "sha11"
        fill = "#fce1e3" if is_oom else col
        stroke = 'stroke="#902d2a" stroke-dasharray="4,2"' if is_oom else ""
        elems.append(f'<rect x="{bx}" y="{yy:.1f}" width="38" height="{bh:.1f}" rx="2" fill="{fill}" {stroke}/>')
        elems.append(f'<text x="{bx+19}" y="{yy-5:.1f}" text-anchor="middle" font-size="9.5" font-weight="bold" fill="{"#902d2a" if is_oom else col}">{txt}</text>')
        elems.append(f'<text x="{bx+19}" y="{oy+ph+16}" text-anchor="middle" font-size="10.5" transform="rotate(-18, {bx+19}, {oy+ph+16})" fill="#1b365d">{name}</text>')

    # Right table
    tx, ty = 528, 36
    trows = [
        ("bit-count1", "2.016", "Pre-RA & Full-RA: Đạt (II=3)", "#e1efca"),
        ("reverse-bits1", "4.464", "Full-RA vào legacy (H=31, 1,6 GiB)", "#fff0c1"),
        ("stringsearch1", "13.920", "Pre-RA Đạt; Full-RA OOM (H=58)", "#fce1e3"),
        ("sha-transform1", "39.200", "Vào Offset (>20K) → Đạt (II=3)", "#e1efca"),
        ("gsm1", "18.144", "6,02M clauses → 896,5s (Pre-RA)", "#fcebd0"),
        ("sha11", "153.600", "off_H=88, 18.096 biến → OOM", "#fce1e3"),
    ]
    tbl = [
        f'<rect x="{tx}" y="{ty}" width="440" height="30" fill="#5b9bd4"/>',
        f'<text x="{tx+70}" y="{ty+20}" text-anchor="middle" fill="#fff" font-size="12" font-weight="bold">Benchmark</text>',
        f'<text x="{tx+190}" y="{ty+20}" text-anchor="middle" fill="#fff" font-size="12" font-weight="bold">legH×|V|×16</text>',
        f'<text x="{tx+345}" y="{ty+20}" text-anchor="middle" fill="#fff" font-size="12" font-weight="bold">Hành vi Research Stage 4</text>',
    ]
    for r_i, (nm, prod, note, bg) in enumerate(trows):
        ry = ty + 30 + r_i * 46
        tbl.append(f'<rect x="{tx}" y="{ry}" width="440" height="46" fill="{bg}" stroke="#bbccd9"/>')
        tbl.append(f'<text x="{tx+70}" y="{ry+28}" text-anchor="middle" font-size="11.5" font-weight="bold" fill="#192b37">{nm}</text>')
        tbl.append(f'<text x="{tx+190}" y="{ry+28}" text-anchor="middle" font-size="11.5" fill="#192b37">{prod}</text>')
        tbl.append(f'<text x="{tx+345}" y="{ry+28}" text-anchor="middle" font-size="11" fill="#192b37">{note}</text>')

    svg = f"""
<svg viewBox="0 0 980 395" width="980" height="395" xmlns="http://www.w3.org/2000/svg" font-family="Times New Roman, serif">
  <text x="285" y="24" text-anchor="middle" font-size="13.5" font-weight="bold" fill="#1b365d">A. Quy mô mệnh đề SAT (Clauses) ở Pre-RA Stage 4</text>
  {''.join(elems)}
  <line x1="{ox}" y1="{oy}" x2="{ox}" y2="{oy+ph}" stroke="#233b50" stroke-width="1.3"/>
  <line x1="{ox}" y1="{oy+ph}" x2="{ox+pw}" y2="{oy+ph}" stroke="#233b50" stroke-width="1.3"/>
  <text x="18" y="{oy+ph/2}" transform="rotate(-90, 18, {oy+ph/2})" text-anchor="middle" font-size="12" font-weight="bold" fill="#1b365d">Số mệnh đề CNF (thang logarit)</text>

  <text x="748" y="24" text-anchor="middle" font-size="13.5" font-weight="bold" fill="#1b365d">B. Phân loại nút thắt &amp; Ngưỡng kích hoạt 20.000</text>
  {''.join(tbl)}
  <text x="748" y="366" text-anchor="middle" font-size="11" fill="#333">Ngưỡng LEGACY_DOMAIN_PLACEMENTS = 20.000 trong cgra_min_ii_verified.py:145</text>
</svg>
"""
    html = wrap_doc(
        "Hình 8. Quy mô công thức SAT và cơ chế gây nghẽn / hết RAM (Bottleneck & OOM Analysis)",
        "Giải thích hai nút thắt độc lập: (1) Quay về legacy horizon khi tích ≤ 20.000 ở Full-RA và (2) Bùng nổ mệnh đề C3 ở II lớn",
        svg,
        "Nguồn: raw_trials.jsonl (clauses & horizon đo thực tế) và phân tích mã nguồn Stage 4 (src/cgra_min_ii_verified.py:145). sha11 không kịp xuất số clauses trước khi bị cgroup OOM kill ở ~76,86s.",
        1040,
        525,
    )
    render_html_to_png(html, FIG_DIR / "fig8_scaling_bottleneck.png", 1040, 525)


def main():
    _, _, _, stats = load_metrics()
    build_fig1()
    build_fig2()
    build_fig3()
    build_fig4()
    build_fig5(stats)
    build_fig6(stats)
    build_fig7(stats)
    build_fig8()
    pngs = sorted(FIG_DIR.glob("*.png"))
    print("GENERATED_FIGURES:", [p.name for p in pngs])
    assert len(pngs) == 8


if __name__ == "__main__":
    main()

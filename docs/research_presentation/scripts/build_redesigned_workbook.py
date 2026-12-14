#!/usr/bin/env python3
"""Build SAT_MapIt_Research_Workbook_VI.xlsx matching the academic Times New Roman reference design.

Group A (9 reader-facing sheets, tab color #5B9BD4) presents human-friendly comparisons,
native Excel charts, plain-Vietnamese glossaries, and semantic highlights.
Group B copies all 19 immutable technical/evidence sheets from 8a6b2ea with zero data loss.
"""

import csv
from copy import copy
import json
import math
from pathlib import Path
import statistics
import openpyxl
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.pagebreak import Break

REPO = Path(__file__).resolve().parents[3]
RESULTS = REPO / "docs/overnight/results"
OUT_XLSX = REPO / "docs/research_presentation/SAT_MapIt_Research_Workbook_VI.xlsx"
ORIG_XLSX = RESULTS / "SAT_MapIt_Benchmark_Results.xlsx"

FONT_NAME = "Times New Roman"

# Palette faithful to Google Sheet reference + semantic status tones
FILL_TITLE = PatternFill("solid", fgColor="DDEBF7")
FILL_HDR = PatternFill("solid", fgColor="5B9BD4")
FILL_SEC = PatternFill("solid", fgColor="DDEBF7")
FILL_SUBGRP = PatternFill("solid", fgColor="EDF5FA")
FILL_ZEBRA = PatternFill("solid", fgColor="F7FAFC")
FILL_WHITE = PatternFill("solid", fgColor="FFFFFF")
FILL_WIN = PatternFill("solid", fgColor="E1EFCA")
FILL_TIE = PatternFill("solid", fgColor="FFF0C1")
FILL_WARN = PatternFill("solid", fgColor="FCEBD0")
FILL_OOM = PatternFill("solid", fgColor="FCE1E3")
FILL_NOT_RUN = PatternFill("solid", fgColor="EDEDED")

FONT_TITLE = Font(name=FONT_NAME, size=16, bold=True, color="1B365D")
FONT_SUBTITLE = Font(name=FONT_NAME, size=11, italic=True, color="333333")
FONT_SEC = Font(name=FONT_NAME, size=13, bold=True, color="1B365D")
FONT_HDR = Font(name=FONT_NAME, size=11, bold=True, color="FFFFFF")
FONT_HDR_SUB = Font(name=FONT_NAME, size=11, bold=True, color="1B365D")
FONT_BODY = Font(name=FONT_NAME, size=11, bold=False, color="192B37")
FONT_BODY_B = Font(name=FONT_NAME, size=11, bold=True, color="192B37")
FONT_WIN = Font(name=FONT_NAME, size=11, bold=True, color="275317")
FONT_WARN = Font(name=FONT_NAME, size=11, bold=True, color="7F4F00")
FONT_OOM = Font(name=FONT_NAME, size=11, bold=True, color="902D2A")
FONT_NOT_RUN = Font(name=FONT_NAME, size=11, italic=True, color="555555")
FONT_NOTE = Font(name=FONT_NAME, size=10.5, italic=True, color="333333")

THIN_SIDE = Side(border_style="thin", color="B4C6E7")
HDR_SIDE = Side(border_style="thin", color="4B83B8")
BORDER_DATA = Border(left=THIN_SIDE, right=THIN_SIDE, top=THIN_SIDE, bottom=THIN_SIDE)
BORDER_HDR = Border(left=HDR_SIDE, right=HDR_SIDE, top=HDR_SIDE, bottom=HDR_SIDE)


def load_empirical_data():
    recs = [json.loads(l) for l in (RESULTS / "raw_trials.jsonl").read_text().splitlines() if l.strip()]
    with (RESULTS / "comparison_ii.csv").open() as f:
        ii_csv = list(csv.DictReader(f))
    with (RESULTS / "comparison_runtime.csv").open() as f:
        rt_csv = list(csv.DictReader(f))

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
        iqr_w = 0.0
        if len(walls) >= 2:
            qs = statistics.quantiles(sorted(walls), n=4, method="inclusive")
            iqr_w = qs[2] - qs[0]
        rss = [r["peak_rss_KiB"] / 1024.0 for r in pool if r["peak_rss_KiB"] is not None]
        pvars = [r["variables"] for r in pool if r["variables"] is not None]
        clauses = [r["clauses"] for r in pool if r["clauses"] is not None]
        sat_calls = [r["SAT_calls"] for r in pool if r["SAT_calls"] is not None]
        horizons = [r["horizon"] for r in pool if r["horizon"] is not None]
        stats[k] = {
            "val": len(val),
            "ex": len(ex),
            "tot": len(grp),
            "status": "/".join(sorted({r["status"] for r in ex})) or "NOT_RUN",
            "ii": int(round(statistics.median([r["II"] for r in val]))) if val else None,
            "med_s": round(statistics.median(walls), 3) if walls else None,
            "iqr_s": round(iqr_w, 3) if walls else None,
            "med_mib": round(statistics.median(rss), 2) if rss else None,
            "vars": pvars[0] if pvars else None,
            "clauses": clauses[0] if clauses else None,
            "sat_calls": sat_calls[0] if sat_calls else None,
            "horizon": horizons[0] if horizons else None,
        }
    return recs, ii_csv, rt_csv, stats


BM_META = [
    ("bit-count1", "Đếm bit 1 trong từ dữ liệu", 6, 7, 1, 3, 3, 21, 9),
    ("reverse-bits1", "Đảo ngược thứ tự bit", 9, 10, 1, 3, 3, 31, 12),
    ("stringsearch1", "Tìm kiếm chuỗi ký tự", 15, 17, 1, 2, 2, 58, 16),
    ("sha-transform1", "Hàm nén khối băm SHA-1", 25, 29, 2, 2, 2, 98, 14),
    ("gsm1", "Bộ mã hóa thoại GSM", 14, 20, 1, 3, 3, 81, 18),
    ("sha11", "Vòng lặp mật mã SHA biến thể", 25, 33, 2, 8, 8, 384, 88),
]


def setup_sheet(wb, name: str, title: str, subtitle: str, ncols: int, freeze: str | None = None):
    ws = wb.create_sheet(title=name)
    ws.views.sheetView[0].showGridLines = False
    ws.sheet_properties.tabColor = "5B9BD4"
    ws.page_setup.orientation = ws.ORIENTATION_LANDSCAPE
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0

    end_col = get_column_letter(ncols)
    ws.merge_cells(f"A1:{end_col}1")
    c1 = ws["A1"]
    c1.value = title
    c1.font = FONT_TITLE
    c1.fill = FILL_TITLE
    c1.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[1].height = 30

    ws.merge_cells(f"A2:{end_col}2")
    c2 = ws["A2"]
    c2.value = subtitle
    c2.font = FONT_SUBTITLE
    c2.fill = FILL_SUBGRP
    c2.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True, indent=1)
    ws.row_dimensions[2].height = 24

    if freeze:
        ws.freeze_panes = freeze
    return ws


def add_section_banner(ws, row: int, text: str, ncols: int):
    end_col = get_column_letter(ncols)
    ws.merge_cells(f"A{row}:{end_col}{row}")
    c = ws.cell(row, 1, text)
    c.font = FONT_SEC
    c.fill = FILL_SEC
    c.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    for col in range(1, ncols + 1):
        ws.cell(row, col).border = Border(top=HDR_SIDE, bottom=HDR_SIDE)
    ws.row_dimensions[row].height = 25


def style_cell(cell, font=FONT_BODY, fill=FILL_WHITE, align="left", border=BORDER_DATA, num_format=None):
    cell.font = font
    cell.fill = fill
    cell.alignment = Alignment(horizontal=align, vertical="center", wrap_text=True)
    cell.border = border
    if num_format:
        cell.number_format = num_format


def auto_fit_rows(ws, widths: list[int], min_row: int = 4, max_row: int | None = None):
    for idx, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(idx)].width = w
    mr = max_row or ws.max_row
    # Map merged cell spans so wrapped text inside merged cells gets proper line estimation
    merged_widths = {}
    for rng in ws.merged_cells.ranges:
        span_w = sum(widths[c - 1] for c in range(rng.min_col, rng.max_col + 1) if c - 1 < len(widths))
        merged_widths[(rng.min_row, rng.min_col)] = span_w
    for r in range(min_row, mr + 1):
        if ws.row_dimensions[r].height and ws.row_dimensions[r].height >= 24:
            base_h = ws.row_dimensions[r].height
        else:
            base_h = 20
        needed = base_h
        for c in range(1, len(widths) + 1):
            val = ws.cell(r, c).value
            if val is None or str(val).startswith("="):
                continue
            txt = str(val)
            eff_w = max(8, merged_widths.get((r, c), widths[c - 1]) - 2)
            lines = 0
            for para in txt.split("\n"):
                lines += max(1, math.ceil(len(para) / eff_w))
            needed = max(needed, 10 + lines * 15)
        ws.row_dimensions[r].height = min(140, needed)


def status_vi(st: str) -> str:
    if st == "MAPPED":
        return "Đạt (Kiểm chứng hợp lệ)"
    if "OOM" in st:
        return "Hết RAM (OOM 8 GiB)"
    if st == "NOT_RUN":
        return "Chưa chạy (NOT_RUN)"
    return st


def style_status_cell(cell, st_label: str):
    if "Đạt" in st_label:
        style_cell(cell, font=FONT_WIN, fill=FILL_WIN, align="center")
    elif "Hết RAM" in st_label or "OOM" in st_label:
        style_cell(cell, font=FONT_OOM, fill=FILL_OOM, align="center")
    else:
        style_cell(cell, font=FONT_NOT_RUN, fill=FILL_NOT_RUN, align="center")


def make_bar_chart(ws, anchor: str, title: str, y_title: str, data_ref, cats_ref, width=16.5, height=9.5, palette=None):
    chart = BarChart()
    chart.type = "col"
    chart.grouping = "clustered"
    chart.overlap = -15
    chart.title = title
    chart.style = 10
    chart.y_axis.title = y_title
    chart.y_axis.majorGridlines = openpyxl.chart.axis.ChartLines()
    chart.x_axis.delete = False
    chart.y_axis.delete = False
    chart.legend.position = "b"
    chart.width = width
    chart.height = height
    chart.add_data(data_ref, titles_from_data=True)
    chart.set_categories(cats_ref)
    if palette:
        for s, hex_c in zip(chart.series, palette):
            s.graphicalProperties.solidFill = hex_c
    ws.add_chart(chart, anchor)


# ------------------------------------------------------------------
# Group A Builders
# ------------------------------------------------------------------

def build_a1_guide(wb):
    ws = setup_sheet(
        wb,
        "A1_Huong_Dan_Doc",
        "HƯỚNG DẪN ĐỌC BỘ SỔ KẾT QUẢ NGHIÊN CỨU SAT-MAPIT",
        "Trang khởi đầu dành cho giảng viên và người đánh giá — tách biệt khu vực đọc nghiên cứu (Nhóm A) và kho lưu trữ kỹ thuật (Nhóm B)",
        4,
        freeze="A5",
    )
    add_section_banner(ws, 4, "1. Cấu trúc tổng thể của Workbook (28 trang tính)", 4)
    headers = ["Nhóm / Trang tính", "Ký hiệu Tab", "Mục đích dành cho người đọc", "Khi nào nên mở?"]
    for c, h in enumerate(headers, 1):
        style_cell(ws.cell(5, c, h), font=FONT_HDR, fill=FILL_HDR, align="center", border=BORDER_HDR)

    nav_rows = [
        ("A2_Tong_Quan_Dashboard", "Xanh dương (Nhóm A)", "Bức tranh 2–3 phút: so sánh ai với ai, tổng số lượt chạy, tỷ lệ thắng/hòa/OOM và điểm nổi bật nhất.", "Mở ĐẦU TIÊN để nắm toàn cục."),
        ("A3_So_Sanh_Original", "Xanh dương (Nhóm A)", "Bảng so sánh song song hai tầng: Research Stage 4 vs SAT-MapIt Original (Full-RA, R=4 và R=10).", "Khi đánh giá đóng góp chính ở bài toán có thanh ghi."),
        ("A4_So_Sanh_Lite", "Xanh dương (Nhóm A)", "Bảng so sánh song song hai tầng: Research Stage 4 vs SAT-MapIt-Lite (Pre-RA, không thanh ghi).", "Khi đánh giá chất lượng xếp lịch cốt lõi không có RA."),
        ("A5_Chat_Luong_Nghiem_II", "Xanh dương (Nhóm A)", "Tổng hợp II đạt được, mức giảm % II, thông lượng lý thuyết tăng tương ứng và tỷ lệ giải thành công.", "Khi phân tích chất lượng nghiệm & hiệu năng kiến trúc."),
        ("A6_Thoi_Gian_Tinh_Toan", "Xanh dương (Nhóm A)", "Thời gian tường trung vị/IQR quan sát được và giải thích lý do KHÔNG tính tỷ số tăng tốc (speedup).", "Khi xem tốc độ biên dịch của hai họ bộ giải."),
        ("A7_Su_Dung_Bo_Nho", "Xanh dương (Nhóm A)", "Đỉnh RAM (MiB) đo bằng Linux cgroup v2 so với trần cứng 8 GiB và cảnh báo các ca tràn RAM (OOM).", "Khi tìm hiểu nút thắt bộ nhớ & ca anomaly reverse-bits1."),
        ("A8_Phan_Tich_Tung_Benchmark", "Xanh dương (Nhóm A)", "Hồ sơ chi tiết 6 đồ thị hợp lệ (Nodes, Edges, MII, Horizon, SAT Vars/Clauses) và lý do loại isqrt321.", "Khi tra cứu cấu trúc đồ thị & nguyên nhân từng bài."),
        ("A9_Ket_Luan_Han_Che", "Xanh dương (Nhóm A)", "Tổng hợp thẳng thắn: Tốt hơn ở đâu, Bằng ở đâu, Kém hơn ở đâu, Chưa đủ bằng chứng & Ưu tiên v2.", "Mở CUỐI CÙNG để đánh giá đóng góp & hướng tiếp theo."),
        ("Nhóm B (00_Dashboard .. 18_Review_Gates)", "Xám (19 trang gốc)", "Toàn bộ dữ liệu thô 215 dòng, chứng chỉ kiểm chứng, SHA-256, 44 cấu hình DATE 2023 bị chặn, nhật ký cổng.", "Chỉ mở khi kiểm toán chi tiết nguồn gốc kỹ thuật."),
    ]
    for i, row in enumerate(nav_rows, start=6):
        bg = FILL_WHITE if i % 2 == 0 else FILL_ZEBRA
        for c, val in enumerate(row, 1):
            style_cell(ws.cell(i, c, val), font=FONT_BODY_B if c == 1 else FONT_BODY, fill=FILL_SUBGRP if c == 2 else bg)

    r_sec = 17
    add_section_banner(ws, r_sec, "2. Bảng giải thích thuật ngữ chuyên ngành & quy ước màu sắc", 4)
    for c, h in enumerate(["Thuật ngữ / Ký hiệu", "Ý nghĩa dễ hiểu", "Quy ước hiển thị trong sổ", "Lưu ý khoa học bắt buộc"], 1):
        style_cell(ws.cell(r_sec + 1, c, h), font=FONT_HDR, fill=FILL_HDR, align="center", border=BORDER_HDR)

    terms = [
        ("II (Initiation Interval)", "Số chu kỳ đồng hồ giữa hai lần khởi chạy vòng lặp liên tiếp. II nhỏ hơn nghĩa là phần cứng cho ra kết quả nhanh hơn.", "Càng nhỏ càng tốt (Nền xanh lá nhạt #E1EFCA khi thắng).", "Giảm II 25% tương ứng tăng thông lượng lý thuyết 33,33% ở cùng tần số."),
        ("MII / ResMII / RecMII", "Cận dưới toán học nhỏ nhất của II dựa trên số nút/PE (ResMII) và độ dài chu trình phụ thuộc (RecMII).", "Cột tham chiếu số nguyên dương.", "Không một lịch hợp lệ nào có thể đạt II nhỏ hơn max(ResMII, RecMII)."),
        ("Full-RA vs. Pre-RA", "Full-RA: có kiểm tra giới hạn R thanh ghi cục bộ trên từng PE (R ∈ {4, 10}). Pre-RA: bỏ qua giới hạn thanh ghi.", "Tách riêng hai sheet A3 (Original Full-RA) và A4 (Lite Pre-RA).", "Tuyệt đối không trộn lẫn kết quả Pre-RA vào bảng Full-RA."),
        ("OOM (Hết RAM 8 GiB)", "Tiến trình bị nhân Linux cgroup v2 ngắt (oom_kill=1) do vượt quá trần 8.192 MiB RAM (không dùng swap).", "Nền đỏ nhạt (#FCE1E3), chữ 'Hết RAM (OOM)'.", "Không bao giờ ghi OOM thành 0 giây hoặc II=0."),
        ("Chưa chạy (NOT_RUN)", "Lượt chạy không được khởi phát do hàng đợi dừng sau ca OOM hoặc chạm giới hạn đồng hồ phiên đo.", "Nền xám nhạt (#EDEDED), chữ 'Chưa chạy'.", "Giữ nguyên trạng thái, không ước lượng bù số liệu."),
        ("runtime_comparable = False", "Hai thuật toán dùng công nghệ tìm kiếm khác nhau (Z3 heuristic đơn nghiệm vs PySAT chứng minh UNSAT + CEGAR).", "Cột tỷ lệ tăng tốc (Speedup) luôn để trống '—'.", "Chỉ báo cáo thời gian tường trung vị đo thực tế để minh bạch chi phí."),
    ]
    for i, row in enumerate(terms, start=r_sec + 2):
        bg = FILL_WHITE if i % 2 == 0 else FILL_ZEBRA
        for c, val in enumerate(row, 1):
            style_cell(ws.cell(i, c, val), font=FONT_BODY_B if c == 1 else FONT_BODY, fill=bg)
    ws.cell(r_sec + 2, 3).fill = FILL_WIN
    ws.cell(r_sec + 5, 3).fill = FILL_OOM
    ws.cell(r_sec + 6, 3).fill = FILL_NOT_RUN

    auto_fit_rows(ws, [35, 22, 42, 46])


def build_a2_dashboard(wb, recs, stats):
    ws = setup_sheet(
        wb,
        "A2_Tong_Quan_Dashboard",
        "TỔNG QUAN THỰC NGHIỆM (EXECUTIVE DASHBOARD)",
        "Tóm tắt 2–3 phút toàn bộ đợt đánh giá có kiểm soát trên GCP VM cgra (14/12/2026) — bao gồm cả thành công lẫn thất bại OOM",
        7,
        freeze="B6",
    )

    add_section_banner(ws, 4, "1. Bức tranh tổng thể & Độ phủ thực nghiệm", 7)
    for c, h in enumerate(["Hạng mục kiểm chứng", "Giá trị", "Diễn giải ngắn gọn dành cho người đọc"], 1):
        if c == 3:
            ws.merge_cells("C5:G5")
        style_cell(ws.cell(5, c, h if c <= 3 else None), font=FONT_HDR, fill=FILL_HDR, align="center", border=BORDER_HDR)
    for c in range(4, 8):
        ws.cell(5, c).border = BORDER_HDR
        ws.cell(5, c).fill = FILL_HDR

    kpis = [
        ("Đối tượng so sánh", "SAT-MapIt Original (4c2b0945) & SAT-MapIt-Lite (65f042e4) vs. Research Stage 4 (120fe154)", "So sánh cùng lúc hai tầng: Full-RA (có R=4, 10 thanh ghi) so với Original; Pre-RA (không thanh ghi) so với Lite.", FILL_WHITE),
        ("Bộ dữ liệu chuẩn (hợp lệ / loại trừ)", "6 benchmark công khai (+ 1 loại trừ: isqrt321)", "6 đồ thị chính chủ có đủ 7 tệp vai trò khóa SHA-256; isqrt321 bị loại vì chứa cạnh lặp (dup=1). 44 cấu hình DATE 2023 tách riêng ở Nhóm B (BLOCKED).", FILL_SUBGRP),
        ("Tổng số lượt trong sổ cái / Đã chạy thực tế", "215 dòng sổ cái | 145 lượt đã thực thi | 70 chưa chạy", "Gồm 4 lượt Pilot thử nghiệm và 141 lượt Production. Không loại bỏ các lượt OOM hay hàng đợi dừng giữa chừng.", FILL_WHITE),
        ("Kết quả kiểm chứng độc lập (siết chặt H-02)", "139 nghiệm Đạt phạm vi gốc | 24/24 thử nghiệm đối kháng bị chặn", "24 Original đạt hợp ngữ vật lý; 18 Research Full-RA đạt M_abstract (chỉ 6/18 đạt nhánh cuối); 97 Pre-RA đạt đặt-định tuyến. 6 ca OOM bị ngắt ở 8.192 MiB.", FILL_SUBGRP),
        ("Tổng kết đầy đủ 18 nhóm cấu hình sản xuất", "2 Quan sát khác hợp đồng (II thấp hơn) · 9 Hòa II · 5 OOM · 2 Chưa chạy", "Không đếm tách rời thắng/thua cùng mô hình: bit-count1 (R=4,10) là quan sát khác hợp đồng (H-01). Hòa II ở 5 Pre-RA & 4 Full-RA; 5 nhóm OOM; 2 nhóm chưa chạy.", FILL_WARN),
        ("Cảnh báo trung thực (Không giải được / Chậm)", "5 nhóm cấu hình sản xuất Research gặp OOM (stringsearch1 Full-RA, sha11) & 2 nhóm NOT_RUN (gsm1 Full-RA)", "Author giải được 100% (12/12 cấu hình Full-RA & 6/6 Pre-RA). Research còn hạn chế về thời gian ở gsm1 (896,5s) và trần 8 GiB RAM ở sha11 (3 nhóm), stringsearch1 Full-RA (2 nhóm), cộng 1 Pilot Stage 2.", FILL_WARN),
        ("Trọng tâm kiểm toán (H-01)", "bit-count1 (Full-RA, R=4 và R=10): Res II=3 (M_abstract) vs Orig II=4", "Quan sát khác hợp đồng: Original loại II=3 tại C3 cạnh 4→5 trước Z3 (z3_calls=0) do ép beq ở II-1; Research đặt beq tại cycle=1 ≠ 2 với mappings_blocked=0. Chưa kết luận ưu thế vật lý.", FILL_WARN),
        ("Benchmark gặp vấn đề lớn nhất", "sha11 (OOM 8 GiB ở mọi tầng) & gsm1 (896,54s Pre-RA)", "Cho thấy giới hạn của việc dựng hàng triệu mệnh đề CNF bằng Python thuần khi RecMII cao (sha11 RecMII=8) hoặc đồ thị dày (gsm1 6,02M clauses).", FILL_OOM),
    ]
    for idx, (k, v, desc, bg) in enumerate(kpis, start=6):
        ws.merge_cells(f"C{idx}:G{idx}")
        style_cell(ws.cell(idx, 1, k), font=FONT_BODY_B, fill=FILL_SUBGRP)
        style_cell(ws.cell(idx, 2, v), font=FONT_BODY_B, fill=bg, align="center")
        style_cell(ws.cell(idx, 3, desc), font=FONT_BODY, fill=bg)
        for col in range(4, 8):
            ws.cell(idx, col).border = BORDER_DATA

    # Table 2: Quick matrix of all 6 benchmarks side by side
    r0 = 15
    add_section_banner(ws, r0, "2. Ma trận kết quả nhanh trên cả 6 Benchmark (Thành công & Thất bại)", 7)
    hdrs = ["Benchmark", "MII nền", "Pre-RA: Lite II", "Pre-RA: Research II", "Full-RA (R=4, 10): Original II", "Full-RA (R=4, 10): Research II", "Điểm mấu chốt cần ghi nhớ"]
    for c, h in enumerate(hdrs, 1):
        style_cell(ws.cell(r0 + 1, c, h), font=FONT_HDR, fill=FILL_HDR, align="center", border=BORDER_HDR)

    notes_bm = {
        "bit-count1": "Quan sát khác hợp đồng: Research II=3 (M_abstract, beq cyc=1) vs Original II=4 (C3 chặn beq ở II=3 trước Z3). Tạm giữ kết luận tương đương ISA.",
        "reverse-bits1": "Hòa II=3 ở cả hai tầng (đạt cả nhánh cuối 6/6); profiler Full-RA xác nhận nhánh legacy (H=31, 6,91M clauses, 11,38s dựng) ngốn 1.603 MiB.",
        "stringsearch1": "Pre-RA giải hợp lệ trong 1,21s (II=2); profiler xác nhận Full-RA đi vào nhánh legacy (H=58, tích 13.920 ≤ 20.000) trước khi chạm OOM 8 GiB.",
        "sha-transform1": "Hòa II=3 (Research chứng minh II=2 vô nghiệm); Full-RA giữ nhánh offset (H=21) nên chạy mượt ~10,5s, ~725 MiB.",
        "gsm1": "Pre-RA hòa II=4 nhưng tốn 896,5s (6,02 triệu mệnh đề); Full-RA chưa chạy kịp trong cửa sổ 270 phút.",
        "sha11": "Đồ thị khó nhất (RecMII=8): Tác giả giải nhanh ~9,5s ở II=8, Research chạm trần 8 GiB OOM ở cả Pre-RA và Full-RA.",
    }
    for i, (bm, _, _, _, _, _, mii, _, _) in enumerate(BM_META, start=r0 + 2):
        bg = FILL_WHITE if i % 2 == 0 else FILL_ZEBRA
        st_l = stats[("INDEPENDENT_EVALUATION (production)", bm, None, "lite")]
        st_rp = stats[("INDEPENDENT_EVALUATION (production)", bm, None, "research")]
        st_o4 = stats[("INDEPENDENT_EVALUATION (production, full-RA)", bm, 4, "original")]
        st_r4 = stats[("INDEPENDENT_EVALUATION (production, full-RA)", bm, 4, "research")]

        style_cell(ws.cell(i, 1, bm), font=FONT_BODY_B, fill=FILL_SUBGRP)
        style_cell(ws.cell(i, 2, mii), font=FONT_BODY_B, fill=bg, align="center")
        style_cell(ws.cell(i, 3, st_l["ii"] if st_l["ii"] is not None else status_vi(st_l["status"])), font=FONT_BODY_B, fill=bg, align="center")

        if st_rp["ii"] is not None:
            style_cell(ws.cell(i, 4, st_rp["ii"]), font=FONT_BODY_B, fill=FILL_TIE, align="center")
        else:
            style_status_cell(ws.cell(i, 4, "Hết RAM (OOM)"), "OOM")

        style_cell(ws.cell(i, 5, st_o4["ii"]), font=FONT_BODY_B, fill=bg, align="center")

        if st_r4["ii"] is not None:
            is_win = st_r4["ii"] < st_o4["ii"]
            style_cell(ws.cell(i, 6, st_r4["ii"]), font=FONT_WARN if is_win else FONT_BODY_B, fill=FILL_WARN if is_win else FILL_TIE, align="center")
        elif "OOM" in st_r4["status"]:
            style_status_cell(ws.cell(i, 6, "Hết RAM (OOM)"), "OOM")
        else:
            style_status_cell(ws.cell(i, 6, "Chưa chạy"), "NOT_RUN")

        style_cell(ws.cell(i, 7, notes_bm[bm]), font=FONT_BODY, fill=bg)

    # Compact numeric chart anchor below row 24 referencing A5 or hidden/clean small numeric block?
    # Build clean chart referencing A16:F22 numeric/empty values! Notice non-numeric cells in openpyxl plot as 0 in BarChart if text is present, so for clean visual BarChart we place numeric-only chart helper table neatly on right/below with empty cells for OOM/NOT_RUN!
    # Clean break before chart section so table + chart do not strand sha11
    r_ch = 25
    ws.row_breaks.append(Break(id=24))
    add_section_banner(ws, r_ch, "3. Biểu đồ tóm tắt II đạt được (Ô trống = Hết RAM / Chưa chạy, tuyệt đối không quy về 0)", 7)
    ws.cell(r_ch + 1, 1, "Benchmark").font = FONT_HDR_SUB
    for col, lbl in enumerate(["Original (R=4)", "Research Full-RA (R=4)", "Lite (Pre-RA)", "Research (Pre-RA)"], start=2):
        style_cell(ws.cell(r_ch + 1, col, lbl), font=FONT_HDR, fill=FILL_HDR, align="center", border=BORDER_HDR)
    style_cell(ws.cell(r_ch + 1, 1, "Benchmark"), font=FONT_HDR, fill=FILL_HDR, align="center", border=BORDER_HDR)
    ws.merge_cells(f"F{r_ch+1}:G{r_ch+1}")
    style_cell(ws.cell(r_ch + 1, 6, "Ghi chú biểu đồ"), font=FONT_HDR, fill=FILL_HDR, align="center", border=BORDER_HDR)

    for idx, (bm, *_) in enumerate(BM_META, start=r_ch + 2):
        st_l = stats[("INDEPENDENT_EVALUATION (production)", bm, None, "lite")]
        st_rp = stats[("INDEPENDENT_EVALUATION (production)", bm, None, "research")]
        st_o4 = stats[("INDEPENDENT_EVALUATION (production, full-RA)", bm, 4, "original")]
        st_r4 = stats[("INDEPENDENT_EVALUATION (production, full-RA)", bm, 4, "research")]
        style_cell(ws.cell(idx, 1, bm), font=FONT_BODY_B, fill=FILL_SUBGRP)
        for col, val in [(2, st_o4["ii"]), (3, st_r4["ii"]), (4, st_l["ii"]), (5, st_rp["ii"])]:
            style_cell(ws.cell(idx, col, val), font=FONT_BODY, fill=FILL_WHITE if val is not None else FILL_NOT_RUN, align="center")
        ws.merge_cells(f"F{idx}:G{idx}")
        note = "Đủ 4 giá trị" if None not in (st_o4["ii"], st_r4["ii"], st_l["ii"], st_rp["ii"]) else "Ô trống = OOM hoặc Chưa chạy"
        style_cell(ws.cell(idx, 6, note), font=FONT_NOTE, fill=FILL_ZEBRA)

    data_ref = Reference(ws, min_col=2, min_row=r_ch + 1, max_col=5, max_row=r_ch + 7)
    cats_ref = Reference(ws, min_col=1, min_row=r_ch + 2, max_row=r_ch + 7)
    make_bar_chart(
        ws, f"A{r_ch + 9}", "Biểu đồ tổng quan II đạt được (Chu kỳ — thấp hơn là tốt hơn)",
        "II (chu kỳ)", data_ref, cats_ref, width=19, height=9.5,
        palette=["233B50", "275317", "5B9BD4", "70AD47"],
    )

    auto_fit_rows(ws, [26, 26, 17, 19, 20, 20, 48])


def build_a3_original(wb, stats):
    ws = setup_sheet(
        wb,
        "A3_So_Sanh_Original",
        "SO SÁNH VỚI SAT-MAPIT ORIGINAL (FULL REGISTER ALLOCATION — R = 4 VÀ R = 10)",
        "Cảnh báo H-01: Original ép lệnh nhánh (beq) ở chu kỳ cuối II-1 + thanh ghi vật lý + hợp ngữ; Research (M_abstract) không ép nhánh cuối. Do đó chênh lệch bit-count1 là quan sát khác hợp đồng.",
        16,
        freeze="B6",
    )

    # Two-tier group headers on rows 4-5
    groups = [
        (1, 5, "Thông tin Benchmark", "5B9BD4"),
        (6, 9, "Phương pháp Tác giả (SAT-MapIt Original 4c2b0945)", "233B50"),
        (10, 13, "Phương pháp Chúng ta (Research Stage 4 Full-RA)", "2F6FA3"),
        (14, 16, "Đánh giá & Nhận xét khoa học", "336B87"),
    ]
    for s_c, e_c, lbl, hex_c in groups:
        ws.merge_cells(start_row=4, start_column=s_c, end_row=4, end_column=e_c)
        c = ws.cell(4, s_c, lbl)
        c.font = FONT_HDR
        c.fill = PatternFill("solid", fgColor=hex_c)
        c.alignment = Alignment(horizontal="center", vertical="center")
        for col in range(s_c, e_c + 1):
            ws.cell(4, col).border = BORDER_HDR
    ws.row_dimensions[4].height = 24

    sub_hdrs = [
        "Benchmark", "Nodes", "Edges", "Kiến trúc", "Thanh ghi (R)",
        "II", "Thời gian (s)", "RAM đỉnh (MiB)", "Trạng thái (Đạt/Tổng)",
        "II", "Thời gian (s)", "RAM đỉnh (MiB)", "Trạng thái (Đạt/Tổng)",
        "Chênh lệch II\n(Orig − Res)", "% Giảm II", "Nhận xét ý nghĩa",
    ]
    for c, h in enumerate(sub_hdrs, 1):
        style_cell(ws.cell(5, c, h), font=FONT_HDR_SUB, fill=FILL_SEC, align="center", border=BORDER_HDR)
    ws.row_dimensions[5].height = 30

    r = 6
    chart_rows = []
    for bm, _, nodes, edges, _, _, mii, _, _ in BM_META:
        for reg in (4, 10):
            bg = FILL_WHITE if r % 2 == 0 else FILL_ZEBRA
            o = stats[("INDEPENDENT_EVALUATION (production, full-RA)", bm, reg, "original")]
            res = stats[("INDEPENDENT_EVALUATION (production, full-RA)", bm, reg, "research")]

            style_cell(ws.cell(r, 1, bm), font=FONT_BODY_B, fill=FILL_SUBGRP)
            style_cell(ws.cell(r, 2, nodes), font=FONT_BODY, fill=bg, align="center")
            style_cell(ws.cell(r, 3, edges), font=FONT_BODY, fill=bg, align="center")
            style_cell(ws.cell(r, 4, "4×4 Torus"), font=FONT_BODY, fill=bg, align="center")
            style_cell(ws.cell(r, 5, reg), font=FONT_BODY_B, fill=bg, align="center")

            # Original
            style_cell(ws.cell(r, 6, o["ii"]), font=FONT_BODY_B, fill=bg, align="center")
            style_cell(ws.cell(r, 7, o["med_s"]), font=FONT_BODY, fill=bg, align="right", num_format="0.000")
            style_cell(ws.cell(r, 8, o["med_mib"]), font=FONT_BODY, fill=bg, align="right", num_format="#,##0.00")
            style_status_cell(ws.cell(r, 9, f"Đạt ({o['val']}/{o['tot']})"), "Đạt")

            # Research
            if res["ii"] is not None:
                is_win = res["ii"] < o["ii"]
                style_cell(ws.cell(r, 10, res["ii"]), font=FONT_WARN if is_win else FONT_BODY_B, fill=FILL_WARN if is_win else FILL_TIE, align="center")
                style_cell(ws.cell(r, 11, res["med_s"]), font=FONT_BODY, fill=bg, align="right", num_format="0.000")
                style_cell(ws.cell(r, 12, res["med_mib"]), font=FONT_WARN if (res["med_mib"] or 0) > 1000 else FONT_BODY, fill=FILL_WARN if (res["med_mib"] or 0) > 1000 else bg, align="right", num_format="#,##0.00")
                style_status_cell(ws.cell(r, 13, f"Đạt ({res['val']}/{res['tot']})"), "Đạt")
            elif "OOM" in res["status"]:
                style_status_cell(ws.cell(r, 10, "Hết RAM (OOM)"), "OOM")
                style_cell(ws.cell(r, 11, res["med_s"]), font=FONT_OOM, fill=FILL_OOM, align="right", num_format="0.000")
                style_cell(ws.cell(r, 12, res["med_mib"]), font=FONT_OOM, fill=FILL_OOM, align="right", num_format="#,##0.00")
                style_status_cell(ws.cell(r, 13, f"Hết RAM ({res['ex']}/{res['tot']})"), "OOM")
            else:
                style_status_cell(ws.cell(r, 10, "Chưa chạy"), "NOT_RUN")
                style_cell(ws.cell(r, 11, "—"), font=FONT_NOT_RUN, fill=FILL_NOT_RUN, align="center")
                style_cell(ws.cell(r, 12, "—"), font=FONT_NOT_RUN, fill=FILL_NOT_RUN, align="center")
                style_status_cell(ws.cell(r, 13, f"Chưa chạy (0/{res['tot']})"), "NOT_RUN")

            # Evaluation
            if res["ii"] is not None:
                delta = o["ii"] - res["ii"]
                pct = delta / o["ii"]
                style_cell(ws.cell(r, 14, delta), font=FONT_WARN if delta > 0 else FONT_BODY_B, fill=FILL_WARN if delta > 0 else FILL_TIE, align="center", num_format="+0;-0;0")
                style_cell(ws.cell(r, 15, pct), font=FONT_WARN if delta > 0 else FONT_BODY_B, fill=FILL_WARN if delta > 0 else FILL_TIE, align="center", num_format="0.0%")
                if delta > 0:
                    cmt = f"Quan sát khác hợp đồng (−25% số học): Res M_abstract đạt II=3 (beq cyc=1, mappings_blocked=0); Orig loại II=3 ở C3 trước Z3 (beq cyc=II-1). Chưa kết luận ưu thế vật lý."
                elif bm == "reverse-bits1":
                    cmt = f"Hòa II=3 (đạt cả beq cyc=II-1); profiler xác nhận nhánh legacy (H=31, 6,91M clauses) khiến RAM đạt {res['med_mib']:.0f} MiB."
                else:
                    cmt = f"Hòa II=3 (Research chứng minh II=2 UNSAT, nhưng đặt beq cyc≠II-1); RAM ~{res['med_mib']:.0f} MiB."
                style_cell(ws.cell(r, 16, cmt), font=FONT_BODY, fill=FILL_WARN if delta > 0 else bg)
            elif "OOM" in res["status"]:
                style_cell(ws.cell(r, 14, "—"), font=FONT_OOM, fill=FILL_OOM, align="center")
                style_cell(ws.cell(r, 15, "—"), font=FONT_OOM, fill=FILL_OOM, align="center")
                cmt = (
                    "Chưa tìm được nghiệm do chạm trần 8 GiB RAM (~71s; suy đoán rơi nhánh Stage 2 qua ngưỡng 20.000)."
                    if bm == "stringsearch1"
                    else "Chưa tìm được nghiệm do chạm trần 8 GiB RAM (~76,5s; off_H=88 tại RecMII=8)."
                )
                style_cell(ws.cell(r, 16, cmt), font=FONT_BODY, fill=FILL_OOM)
            else:
                style_cell(ws.cell(r, 14, "—"), font=FONT_NOT_RUN, fill=FILL_NOT_RUN, align="center")
                style_cell(ws.cell(r, 15, "—"), font=FONT_NOT_RUN, fill=FILL_NOT_RUN, align="center")
                style_cell(ws.cell(r, 16, "Chưa chạy ở Full-RA trong cửa sổ 270 phút (Pre-RA mất ~896,5s/lượt)."), font=FONT_BODY, fill=FILL_NOT_RUN)

            chart_rows.append((f"{bm} (R={reg})", o["ii"], res["ii"]))
            r += 1

    # Notes & Terms footer
    r += 1
    add_section_banner(ws, r, "Giải thích thuật ngữ & Quy tắc đọc bảng Full-RA", 16)
    ws.merge_cells(f"A{r+1}:P{r+1}")
    style_cell(
        ws.cell(r + 1, 1,
                "• Original (4c2b0945) giải đặt vị trí bằng Z3 và cấp phát R thanh ghi vật lý rồi sinh hợp ngữ; Research Stage 4 (120fe154) giải bằng PySAT (g3) và kiểm tra thanh ghi dưới mô hình M_abstract kèm vòng lặp blocking clause.\n"
                "• Chú ý: runtime_comparable = FALSE nên không có cột tỷ lệ tăng tốc (Speedup). Các ô 'Hết RAM (OOM)' và 'Chưa chạy' giữ nguyên định dạng chữ, tuyệt đối không đổi thành số 0."),
        font=FONT_NOTE, fill=FILL_SUBGRP,
    )

    # Clean chart source below notes so Chart only gets pure numbers or blank
    rc = r + 3
    style_cell(ws.cell(rc, 1, "Cấu hình (Benchmark + R)"), font=FONT_HDR, fill=FILL_HDR, align="center", border=BORDER_HDR)
    style_cell(ws.cell(rc, 2, "Original II"), font=FONT_HDR, fill=FILL_HDR, align="center", border=BORDER_HDR)
    style_cell(ws.cell(rc, 3, "Research Full-RA II"), font=FONT_HDR, fill=FILL_HDR, align="center", border=BORDER_HDR)
    for idx, (lbl, oii, rii) in enumerate(chart_rows, start=rc + 1):
        style_cell(ws.cell(idx, 1, lbl), font=FONT_BODY, fill=FILL_SUBGRP)
        style_cell(ws.cell(idx, 2, oii), font=FONT_BODY, fill=FILL_WHITE, align="center")
        style_cell(ws.cell(idx, 3, rii), font=FONT_BODY, fill=FILL_WHITE if rii is not None else FILL_NOT_RUN, align="center")

    data_ref = Reference(ws, min_col=2, min_row=rc, max_col=3, max_row=rc + len(chart_rows))
    cats_ref = Reference(ws, min_col=1, min_row=rc + 1, max_row=rc + len(chart_rows))
    make_bar_chart(
        ws, f"E{rc}", "So sánh II đạt được: SAT-MapIt Original vs. Research Stage 4 (Full-RA)",
        "II đạt được (chu kỳ, ô trống = OOM/NOT_RUN)", data_ref, cats_ref,
        width=20, height=11, palette=["233B50", "275317"],
    )

    auto_fit_rows(ws, [16, 8, 8, 12, 11, 14, 13, 15, 18, 15, 13, 15, 18, 13, 11, 44])


def build_a4_lite(wb, stats):
    ws = setup_sheet(
        wb,
        "A4_So_Sanh_Lite",
        "SO SÁNH VỚI SAT-MAPIT-LITE (PRE-RA — KHÔNG GIỚI HẠN THANH GHI)",
        "So sánh song song hai tầng: SAT-MapIt-Lite (65f042e4, Z3 + KMS không RA) vs. Research Stage 4 (120fe154, offset_time_domains Pre-RA)",
        16,
        freeze="B6",
    )

    groups = [
        (1, 5, "Thông tin Benchmark", "5B9BD4"),
        (6, 9, "Phương pháp Tác giả (SAT-MapIt-Lite 65f042e4)", "233B50"),
        (10, 13, "Phương pháp Chúng ta (Research Stage 4 Pre-RA)", "2F6FA3"),
        (14, 16, "Đánh giá & Nhận xét khoa học", "336B87"),
    ]
    for s_c, e_c, lbl, hex_c in groups:
        ws.merge_cells(start_row=4, start_column=s_c, end_row=4, end_column=e_c)
        c = ws.cell(4, s_c, lbl)
        c.font = FONT_HDR
        c.fill = PatternFill("solid", fgColor=hex_c)
        c.alignment = Alignment(horizontal="center", vertical="center")
        for col in range(s_c, e_c + 1):
            ws.cell(4, col).border = BORDER_HDR
    ws.row_dimensions[4].height = 24

    sub_hdrs = [
        "Benchmark", "Nodes", "Edges", "Kiến trúc", "MII nền",
        "II", "Thời gian (s)", "RAM đỉnh (MiB)", "Trạng thái (Đạt/Hàng đợi)",
        "II", "Thời gian (s)", "RAM đỉnh (MiB)", "Trạng thái (Đạt/Hàng đợi)",
        "Chênh lệch II\n(Lite − Res)", "% Giảm II", "Nhận xét ý nghĩa",
    ]
    for c, h in enumerate(sub_hdrs, 1):
        style_cell(ws.cell(5, c, h), font=FONT_HDR_SUB, fill=FILL_SEC, align="center", border=BORDER_HDR)
    ws.row_dimensions[5].height = 30

    r = 6
    for bm, _, nodes, edges, _, _, mii, _, _ in BM_META:
        bg = FILL_WHITE if r % 2 == 0 else FILL_ZEBRA
        lt = stats[("INDEPENDENT_EVALUATION (production)", bm, None, "lite")]
        rs = stats[("INDEPENDENT_EVALUATION (production)", bm, None, "research")]

        style_cell(ws.cell(r, 1, bm), font=FONT_BODY_B, fill=FILL_SUBGRP)
        style_cell(ws.cell(r, 2, nodes), font=FONT_BODY, fill=bg, align="center")
        style_cell(ws.cell(r, 3, edges), font=FONT_BODY, fill=bg, align="center")
        style_cell(ws.cell(r, 4, "4×4 Torus"), font=FONT_BODY, fill=bg, align="center")
        style_cell(ws.cell(r, 5, mii), font=FONT_BODY_B, fill=bg, align="center")

        style_cell(ws.cell(r, 6, lt["ii"]), font=FONT_BODY_B, fill=bg, align="center")
        style_cell(ws.cell(r, 7, lt["med_s"]), font=FONT_BODY, fill=bg, align="right", num_format="0.000")
        style_cell(ws.cell(r, 8, lt["med_mib"]), font=FONT_BODY, fill=bg, align="right", num_format="#,##0.00")
        style_status_cell(ws.cell(r, 9, f"Đạt ({lt['val']}/{lt['tot']})"), "Đạt")

        if rs["ii"] is not None:
            style_cell(ws.cell(r, 10, rs["ii"]), font=FONT_BODY_B, fill=FILL_TIE, align="center")
            style_cell(ws.cell(r, 11, rs["med_s"]), font=FONT_WARN if rs["med_s"] > 100 else FONT_BODY, fill=FILL_WARN if rs["med_s"] > 100 else bg, align="right", num_format="0.000")
            style_cell(ws.cell(r, 12, rs["med_mib"]), font=FONT_WARN if rs["med_mib"] > 1000 else FONT_BODY, fill=FILL_WARN if rs["med_mib"] > 1000 else bg, align="right", num_format="#,##0.00")
            style_status_cell(ws.cell(r, 13, f"Đạt ({rs['val']}/{rs['tot']})"), "Đạt")
            delta = lt["ii"] - rs["ii"]
            style_cell(ws.cell(r, 14, delta), font=FONT_BODY_B, fill=FILL_TIE, align="center", num_format="+0;-0;0")
            style_cell(ws.cell(r, 15, delta / lt["ii"]), font=FONT_BODY_B, fill=FILL_TIE, align="center", num_format="0.0%")
            if bm == "gsm1":
                cmt = "Hòa II=4 (chứng minh II=3 UNSAT); nhưng Research cần 6,02 triệu mệnh đề nên mất 896,54s vs 4,37s."
            elif bm == "stringsearch1":
                cmt = "Hòa II=2; nhờ offset_time_domains (H=16), Research Stage 4 chạy chỉ 1,21s (Stage 2 cũ từng OOM)."
            else:
                cmt = f"Hòa II={rs['ii']}; hai thuật toán đồng nhất độ tối ưu ở tầng không giới hạn thanh ghi."
            style_cell(ws.cell(r, 16, cmt), font=FONT_BODY, fill=bg)
        else:
            style_status_cell(ws.cell(r, 10, "Hết RAM (OOM)"), "OOM")
            style_cell(ws.cell(r, 11, rs["med_s"]), font=FONT_OOM, fill=FILL_OOM, align="right", num_format="0.000")
            style_cell(ws.cell(r, 12, rs["med_mib"]), font=FONT_OOM, fill=FILL_OOM, align="right", num_format="#,##0.00")
            style_status_cell(ws.cell(r, 13, f"Hết RAM ({rs['ex']}/{rs['tot']})"), "OOM")
            style_cell(ws.cell(r, 14, "—"), font=FONT_OOM, fill=FILL_OOM, align="center")
            style_cell(ws.cell(r, 15, "—"), font=FONT_OOM, fill=FILL_OOM, align="center")
            style_cell(ws.cell(r, 16, "Lite đạt II=8 (9,23s); Research chạm trần 8 GiB RAM ở 76,86s do off_H=88 tại MII=8."), font=FONT_BODY, fill=FILL_OOM)
        r += 1

    # Add Pilot reference row cleanly separated
    r += 1
    add_section_banner(ws, r, "Đối chiếu Pilot (stringsearch1: Stage 2 cũ vs Stage 4 mới)", 16)
    p_s2 = stats[("INDEPENDENT_EVALUATION (pilot)", "stringsearch1", None, "research")]
    style_cell(ws.cell(r + 1, 1, "Pilot (Stage 2 cũ vs Stage 4)"), font=FONT_BODY_B, fill=FILL_SUBGRP)
    ws.merge_cells(f"B{r+1}:P{r+1}")
    style_cell(
        ws.cell(r + 1, 2,
                f"Pilot Stage 2 (hàm cũ solve_fixed_ii): OOM sau {p_s2['med_s']:.3f}s (8.192 MiB) trong khi Lite đạt II=2 (3,268s). Pilot Stage 4 (offset_time_domains): Đạt II=2 trong 1,218s (142,76 MiB)."),
        font=FONT_NOTE, fill=FILL_WARN,
    )

    rc = r + 3
    style_cell(ws.cell(rc, 1, "Benchmark"), font=FONT_HDR, fill=FILL_HDR, align="center", border=BORDER_HDR)
    style_cell(ws.cell(rc, 2, "Lite II"), font=FONT_HDR, fill=FILL_HDR, align="center", border=BORDER_HDR)
    style_cell(ws.cell(rc, 3, "Research II"), font=FONT_HDR, fill=FILL_HDR, align="center", border=BORDER_HDR)
    for idx, (bm, *_) in enumerate(BM_META, start=rc + 1):
        lt = stats[("INDEPENDENT_EVALUATION (production)", bm, None, "lite")]
        rs = stats[("INDEPENDENT_EVALUATION (production)", bm, None, "research")]
        style_cell(ws.cell(idx, 1, bm), font=FONT_BODY_B, fill=FILL_SUBGRP)
        style_cell(ws.cell(idx, 2, lt["ii"]), font=FONT_BODY, fill=FILL_WHITE, align="center")
        style_cell(ws.cell(idx, 3, rs["ii"]), font=FONT_BODY, fill=FILL_WHITE if rs["ii"] is not None else FILL_OOM, align="center")

    data_ref = Reference(ws, min_col=2, min_row=rc, max_col=3, max_row=rc + 6)
    cats_ref = Reference(ws, min_col=1, min_row=rc + 1, max_row=rc + 6)
    make_bar_chart(
        ws, f"E{rc}", "So sánh II đạt được: SAT-MapIt-Lite vs. Research Stage 4 (Pre-RA)",
        "II đạt được (chu kỳ, ô trống = OOM)", data_ref, cats_ref,
        width=18.5, height=9.5, palette=["5B9BD4", "70AD47"],
    )

    auto_fit_rows(ws, [18, 12, 12, 12, 10, 14, 13, 15, 19, 15, 13, 15, 19, 13, 11, 46])


def build_a5_ii_quality(wb, stats):
    ws = setup_sheet(
        wb,
        "A5_Chat_Luong_Nghiem_II",
        "PHÂN TÍCH CHẤT LƯỢNG NGHIỆM (II), THÔNG LƯỢNG LÝ THUYẾT VÀ TỶ LỆ THÀNH CÔNG",
        "Đánh giá toàn diện 18 cặp cấu hình thực nghiệm: cận dưới MII, II đạt được, % tăng thông lượng lý thuyết và tỷ lệ giải được",
        11,
        freeze="C5",
    )
    headers = [
        "Tầng thực nghiệm", "Benchmark", "R", "MII nền", "Author II", "Research II",
        "ΔII (Auth−Res)", "% Giảm II", "% Tăng thông lượng\nlý thuyết (cùng tần số)",
        "Tỷ lệ đạt Research\n(Đạt / Đã chạy)", "Kết luận chuyên môn",
    ]
    for c, h in enumerate(headers, 1):
        style_cell(ws.cell(4, c, h), font=FONT_HDR, fill=FILL_HDR, align="center", border=BORDER_HDR)
    ws.row_dimensions[4].height = 30

    configs = []
    for bm, _, _, _, _, _, mii, _, _ in BM_META:
        configs.append(("Pre-RA (vs Lite)", bm, "Không GH", mii,
                        stats[("INDEPENDENT_EVALUATION (production)", bm, None, "lite")],
                        stats[("INDEPENDENT_EVALUATION (production)", bm, None, "research")]))
    for bm, _, _, _, _, _, mii, _, _ in BM_META:
        for reg in (4, 10):
            configs.append((f"Full-RA (vs Original)", bm, reg, mii,
                            stats[("INDEPENDENT_EVALUATION (production, full-RA)", bm, reg, "original")],
                            stats[("INDEPENDENT_EVALUATION (production, full-RA)", bm, reg, "research")]))

    r = 5
    for cohort_lbl, bm, reg, mii, au, rs in configs:
        bg = FILL_WHITE if r % 2 == 0 else FILL_ZEBRA
        style_cell(ws.cell(r, 1, cohort_lbl), font=FONT_BODY_B, fill=FILL_SUBGRP)
        style_cell(ws.cell(r, 2, bm), font=FONT_BODY_B, fill=FILL_SUBGRP)
        style_cell(ws.cell(r, 3, reg), font=FONT_BODY, fill=bg, align="center")
        style_cell(ws.cell(r, 4, mii), font=FONT_BODY, fill=bg, align="center")
        style_cell(ws.cell(r, 5, au["ii"]), font=FONT_BODY_B, fill=bg, align="center")

        rate = f"{rs['val']}/{rs['ex']}" if rs["ex"] > 0 else "0/0 (NOT_RUN)"
        if rs["ii"] is not None:
            delta = au["ii"] - rs["ii"]
            pct_red = delta / au["ii"]
            tp_gain = (au["ii"] / rs["ii"]) - 1.0
            is_win = delta > 0
            style_cell(ws.cell(r, 6, rs["ii"]), font=FONT_WARN if is_win else FONT_BODY_B, fill=FILL_WARN if is_win else FILL_TIE, align="center")
            style_cell(ws.cell(r, 7, delta), font=FONT_WARN if is_win else FONT_BODY_B, fill=FILL_WARN if is_win else FILL_TIE, align="center", num_format="+0;-0;0")
            style_cell(ws.cell(r, 8, pct_red), font=FONT_WARN if is_win else FONT_BODY_B, fill=FILL_WARN if is_win else FILL_TIE, align="center", num_format="0.0%")
            style_cell(ws.cell(r, 9, tp_gain), font=FONT_WARN if is_win else FONT_BODY_B, fill=FILL_WARN if is_win else FILL_TIE, align="center", num_format="+0.00%;-0.00%;0.00%")
            style_status_cell(ws.cell(r, 10, f"100% ({rate})"), "Đạt")
            concl = "Quan sát khác hợp đồng (M_abstract, beq cyc=1 ≠ 2 — chưa chứng minh cùng ISA)" if is_win else "Hòa II — Hai bên trả về cùng giá trị II trong hợp đồng riêng"
            style_cell(ws.cell(r, 11, concl), font=FONT_WARN if is_win else FONT_BODY, fill=FILL_WARN if is_win else bg)
        elif "OOM" in rs["status"]:
            style_status_cell(ws.cell(r, 6, "Hết RAM (OOM)"), "OOM")
            style_cell(ws.cell(r, 7, "—"), font=FONT_OOM, fill=FILL_OOM, align="center")
            style_cell(ws.cell(r, 8, "—"), font=FONT_OOM, fill=FILL_OOM, align="center")
            style_cell(ws.cell(r, 9, "—"), font=FONT_OOM, fill=FILL_OOM, align="center")
            style_status_cell(ws.cell(r, 10, f"0% ({rate}) — OOM"), "OOM")
            style_cell(ws.cell(r, 11, "Thất bại bộ nhớ 8 GiB — cần tối ưu encoding ở v2"), font=FONT_BODY, fill=FILL_OOM)
        else:
            style_status_cell(ws.cell(r, 6, "Chưa chạy"), "NOT_RUN")
            style_cell(ws.cell(r, 7, "—"), font=FONT_NOT_RUN, fill=FILL_NOT_RUN, align="center")
            style_cell(ws.cell(r, 8, "—"), font=FONT_NOT_RUN, fill=FILL_NOT_RUN, align="center")
            style_cell(ws.cell(r, 9, "—"), font=FONT_NOT_RUN, fill=FILL_NOT_RUN, align="center")
            style_status_cell(ws.cell(r, 10, rate), "NOT_RUN")
            style_cell(ws.cell(r, 11, "Chưa chạy (dự kiến >15 phút/lượt nếu không tối ưu C3)"), font=FONT_BODY, fill=FILL_NOT_RUN)
        r += 1

    # Summary success rate table for chart
    rs = r + 1
    add_section_banner(ws, rs, "Tỷ lệ cấu hình giải thành công theo phương pháp", 11)
    style_cell(ws.cell(rs + 1, 1, "Phương pháp"), font=FONT_HDR, fill=FILL_HDR, align="center", border=BORDER_HDR)
    style_cell(ws.cell(rs + 1, 2, "Số cấu hình đạt"), font=FONT_HDR, fill=FILL_HDR, align="center", border=BORDER_HDR)
    style_cell(ws.cell(rs + 1, 3, "Tổng cấu hình thử"), font=FONT_HDR, fill=FILL_HDR, align="center", border=BORDER_HDR)
    style_cell(ws.cell(rs + 1, 4, "Tỷ lệ đạt (%)"), font=FONT_HDR, fill=FILL_HDR, align="center", border=BORDER_HDR)
    succ_rows = [
        ("SAT-MapIt Original (Full-RA R=4, 10)", 12, 12, 1.0),
        ("Research Stage 4 (Full-RA R=4, 10 đã chạy)", 6, 10, 0.6),
        ("SAT-MapIt-Lite (Pre-RA)", 6, 6, 1.0),
        ("Research Stage 4 (Pre-RA)", 5, 6, 5 / 6),
    ]
    for idx, (m, ok, tot, pct) in enumerate(succ_rows, start=rs + 2):
        style_cell(ws.cell(idx, 1, m), font=FONT_BODY_B, fill=FILL_SUBGRP)
        style_cell(ws.cell(idx, 2, ok), font=FONT_BODY, fill=FILL_WHITE, align="center")
        style_cell(ws.cell(idx, 3, tot), font=FONT_BODY, fill=FILL_WHITE, align="center")
        style_cell(ws.cell(idx, 4, pct), font=FONT_BODY_B, fill=FILL_WIN if pct == 1.0 else FILL_WARN, align="center", num_format="0.0%")

    data_ref = Reference(ws, min_col=4, min_row=rs + 1, max_col=4, max_row=rs + 5)
    cats_ref = Reference(ws, min_col=1, min_row=rs + 2, max_row=rs + 5)
    make_bar_chart(
        ws, f"F{rs+1}", "Tỷ lệ giải thành công trên nhóm cấu hình đã chạy (%)",
        "Tỷ lệ đạt (%)", data_ref, cats_ref, width=16, height=8, palette=["5B9BD4"],
    )

    auto_fit_rows(ws, [22, 16, 11, 10, 12, 14, 13, 12, 19, 17, 42])


def build_a6_runtime(wb, stats):
    ws = setup_sheet(
        wb,
        "A6_Thoi_Gian_Tinh_Toan",
        "THỜI GIAN TÍNH TOÁN QUAN SÁT ĐƯỢC (KHÔNG SUY DIỄN SPEEDUP)",
        "Cảnh báo khoa học: runtime_comparable = FALSE — Cột Speedup giữ trống cố ý vì khác biệt họ bộ giải (Z3 đơn nghiệm vs PySAT chứng minh UNSAT)",
        10,
        freeze="C6",
    )
    ws.merge_cells("A4:J4")
    style_cell(
        ws.cell(4, 1, "Lưu ý đọc bảng: Khi Research gặp OOM, con số giây ghi nhận là thời điểm tiến trình bị nhân Linux ngắt (70,9s–76,9s), KHÔNG phải thời gian giải xong."),
        font=FONT_OOM, fill=FILL_OOM,
    )
    headers = [
        "Tầng so sánh", "Benchmark", "R", "Author Trung vị (s)", "Author IQR (s)",
        "Research Trung vị (s)", "Research IQR (s)", "Trạng thái Research", "Tỷ lệ Speedup\n(Bắt buộc trống)", "Giải thích chi phí thời gian",
    ]
    for c, h in enumerate(headers, 1):
        style_cell(ws.cell(5, c, h), font=FONT_HDR, fill=FILL_HDR, align="center", border=BORDER_HDR)
    ws.row_dimensions[5].height = 30

    r = 6
    rows_for_chart = []
    for cohort_lbl, cohort_key, au_m in [("Pre-RA (Lite)", "INDEPENDENT_EVALUATION (production)", "lite"),
                                        ("Full-RA (Original)", "INDEPENDENT_EVALUATION (production, full-RA)", "original")]:
        regs = [None] if au_m == "lite" else [4, 10]
        for bm, *_ in BM_META:
            for reg in regs:
                bg = FILL_WHITE if r % 2 == 0 else FILL_ZEBRA
                au = stats[(cohort_key, bm, reg, au_m)]
                rs = stats[(cohort_key, bm, reg, "research")]
                style_cell(ws.cell(r, 1, cohort_lbl), font=FONT_BODY_B, fill=FILL_SUBGRP)
                style_cell(ws.cell(r, 2, bm), font=FONT_BODY_B, fill=FILL_SUBGRP)
                style_cell(ws.cell(r, 3, reg if reg is not None else "Pre-RA"), font=FONT_BODY, fill=bg, align="center")
                style_cell(ws.cell(r, 4, au["med_s"]), font=FONT_BODY, fill=bg, align="right", num_format="0.000")
                style_cell(ws.cell(r, 5, au["iqr_s"]), font=FONT_BODY, fill=bg, align="right", num_format="0.000")
                if rs["med_s"] is not None:
                    is_slow = rs["med_s"] > 100
                    is_oom = "OOM" in rs["status"]
                    style_cell(ws.cell(r, 6, rs["med_s"]), font=FONT_OOM if is_oom else FONT_BODY_B, fill=FILL_OOM if is_oom else (FILL_WARN if is_slow else bg), align="right", num_format="0.000")
                    style_cell(ws.cell(r, 7, rs["iqr_s"]), font=FONT_BODY, fill=FILL_OOM if is_oom else bg, align="right", num_format="0.000")
                else:
                    style_cell(ws.cell(r, 6, "Chưa chạy"), font=FONT_NOT_RUN, fill=FILL_NOT_RUN, align="center")
                    style_cell(ws.cell(r, 7, "—"), font=FONT_NOT_RUN, fill=FILL_NOT_RUN, align="center")
                style_status_cell(ws.cell(r, 8, status_vi(rs["status"])), status_vi(rs["status"]))
                style_cell(ws.cell(r, 9, None), font=FONT_NOT_RUN, fill=FILL_NOT_RUN, align="center")

                if "OOM" in rs["status"]:
                    note = f"Tiến trình bị ngắt ở ~{rs['med_s']:.1f}s do vượt trần 8 GiB RAM."
                elif rs["status"] == "NOT_RUN":
                    note = "Chưa chạy ở Full-RA trong cửa sổ 270 phút."
                elif bm == "gsm1":
                    note = "Chứng minh II=3 UNSAT + tạo 6,02M danh sách mệnh đề bằng Python thuần khiến tốn ~14,9 phút."
                elif bm == "reverse-bits1" and reg is not None:
                    note = "Profiler đo trực tiếp (R=4): nhánh legacy_build_fixed_ii_problem (H=31) dựng 6,91M clauses mất 11,38s; giải SAT 0,59s; tổng 14,35s."
                elif bm == "sha-transform1":
                    note = "Chạy nhánh offset gọn; thời gian ~10,5–11,0s (gồm ~3,6s giải SAT, 0,0002s RA)."
                else:
                    note = "Giải nhanh (<4s) trên đồ thị kích thước nhỏ."
                style_cell(ws.cell(r, 10, note), font=FONT_BODY, fill=bg)
                if reg in (None, 4) and rs["med_s"] is not None and "OOM" not in rs["status"]:
                    rows_for_chart.append((f"{bm} ({'Pre' if reg is None else 'R4'})", au["med_s"], rs["med_s"]))
                r += 1

    rc = r + 1
    ws.row_breaks.append(Break(id=rc - 1))
    add_section_banner(ws, rc, "Biểu đồ đối chiếu thời gian tường trung vị trên các cặp giải thành công (giây)", 10)
    style_cell(ws.cell(rc + 1, 1, "Cấu hình"), font=FONT_HDR, fill=FILL_HDR, align="center", border=BORDER_HDR)
    style_cell(ws.cell(rc + 1, 2, "Author (s)"), font=FONT_HDR, fill=FILL_HDR, align="center", border=BORDER_HDR)
    style_cell(ws.cell(rc + 1, 3, "Research (s)"), font=FONT_HDR, fill=FILL_HDR, align="center", border=BORDER_HDR)
    for idx, (lbl, a_s, r_s) in enumerate(rows_for_chart, start=rc + 2):
        style_cell(ws.cell(idx, 1, lbl), font=FONT_BODY, fill=FILL_SUBGRP)
        style_cell(ws.cell(idx, 2, a_s), font=FONT_BODY, fill=FILL_WHITE, align="right", num_format="0.000")
        style_cell(ws.cell(idx, 3, r_s), font=FONT_BODY, fill=FILL_WHITE, align="right", num_format="0.000")

    data_ref = Reference(ws, min_col=2, min_row=rc + 1, max_col=3, max_row=rc + 1 + len(rows_for_chart))
    cats_ref = Reference(ws, min_col=1, min_row=rc + 2, max_row=rc + 1 + len(rows_for_chart))
    make_bar_chart(
        ws, f"E{rc + 1}", "Thời gian tường trung vị (giây) — chỉ mang tính tham khảo (runtime_comparable=false)",
        "Thời gian (giây)", data_ref, cats_ref, width=18, height=9.5, palette=["233B50", "C07B16"],
    )

    auto_fit_rows(ws, [18, 16, 10, 15, 13, 16, 13, 21, 16, 46])


def build_a7_memory(wb, stats):
    ws = setup_sheet(
        wb,
        "A7_Su_Dung_Bo_Nho",
        "MỨC SỬ DỤNG BỘ NHỚ RAM ĐỈNH SO VỚI TRẦN CỨNG 8 GiB (8.192 MiB)",
        "Số liệu cgroup v2 memory.peak đo trực tiếp (không swap); profiler xác nhận legacy_build_fixed_ii_problem trên reverse-bits1 & stringsearch1 R=4.",
        10,
        freeze="C5",
    )
    headers = [
        "Benchmark", "Original (R=4)\nMiB", "Research (R=4)\nMiB", "Original (R=10)\nMiB", "Research (R=10)\nMiB",
        "Lite (Pre-RA)\nMiB", "Research (Pre-RA)\nMiB", "Tỷ lệ Full/Pre-RA\n(Research)", "Giới hạn trần", "Giải thích hành vi bộ nhớ",
    ]
    for c, h in enumerate(headers, 1):
        style_cell(ws.cell(4, c, h), font=FONT_HDR, fill=FILL_HDR, align="center", border=BORDER_HDR)
    ws.row_dimensions[4].height = 30

    mem_notes = {
        "bit-count1": "Profiler xác nhận đi vào nhánh legacy (H=21, 1,49M clauses, tích 2.016 ≤ 20.000), RAM tăng từ 25,7 lên 354,6 MiB nhưng vẫn giải nhanh.",
        "reverse-bits1": "Profiler xác nhận đi vào nhánh legacy (H=31, 6,91M clauses, 11,38s dựng), đẩy RAM tăng 23,5 lần lên 1.603 MiB.",
        "stringsearch1": "Pre-RA gọn nhẹ (142,9 MiB, H=16); profiler ghi log trực tiếp Full-RA R=4 đi vào nhánh legacy (H=58, tích 13.920 ≤ 20.000) trước khi OOM 8 GiB.",
        "sha-transform1": "Tích 39.200 > 20.000 nên Full-RA giữ được nhánh offset (H=21), RAM ổn định ~724,6 MiB (xấp xỉ Pre-RA 744,1 MiB).",
        "gsm1": "Pre-RA dựng 6,02M mệnh đề tiêu tốn 1.500,5 MiB (~1,46 GiB); Full-RA chưa chạy trong phiên này.",
        "sha11": "off_H=88 và 18.096 biến vị trí làm bùng nổ bộ nhớ vượt 8.192 MiB ở cả Pre-RA và Full-RA.",
    }
    r = 5
    for bm, *_ in BM_META:
        bg = FILL_WHITE if r % 2 == 0 else FILL_ZEBRA
        o4 = stats[("INDEPENDENT_EVALUATION (production, full-RA)", bm, 4, "original")]["med_mib"]
        r4 = stats[("INDEPENDENT_EVALUATION (production, full-RA)", bm, 4, "research")]["med_mib"]
        o10 = stats[("INDEPENDENT_EVALUATION (production, full-RA)", bm, 10, "original")]["med_mib"]
        r10 = stats[("INDEPENDENT_EVALUATION (production, full-RA)", bm, 10, "research")]["med_mib"]
        lt = stats[("INDEPENDENT_EVALUATION (production)", bm, None, "lite")]["med_mib"]
        rp = stats[("INDEPENDENT_EVALUATION (production)", bm, None, "research")]["med_mib"]

        style_cell(ws.cell(r, 1, bm), font=FONT_BODY_B, fill=FILL_SUBGRP)
        for col, val in [(2, o4), (3, r4), (4, o10), (5, r10), (6, lt), (7, rp)]:
            if val is None:
                style_cell(ws.cell(r, col, "Chưa chạy"), font=FONT_NOT_RUN, fill=FILL_NOT_RUN, align="center")
            elif val >= 8190:
                style_cell(ws.cell(r, col, val), font=FONT_OOM, fill=FILL_OOM, align="right", num_format="#,##0.00")
            elif val >= 1000:
                style_cell(ws.cell(r, col, val), font=FONT_BODY_B, fill=FILL_WARN, align="right", num_format="#,##0.00")
            else:
                style_cell(ws.cell(r, col, val), font=FONT_BODY, fill=bg, align="right", num_format="#,##0.00")

        ratio = round(r4 / rp, 1) if (r4 is not None and rp is not None) else None
        style_cell(ws.cell(r, 8, f"{ratio:.1f}×" if ratio is not None else "—"), font=FONT_BODY_B if ratio and ratio > 5 else FONT_BODY, fill=FILL_WARN if ratio and ratio > 5 else bg, align="center")
        style_cell(ws.cell(r, 9, 8192), font=FONT_BODY, fill=bg, align="right", num_format="#,##0")
        style_cell(ws.cell(r, 10, mem_notes[bm]), font=FONT_BODY, fill=bg)
        r += 1

    # Helper numeric block below row 12 for BarChart so chart NEVER points at text cells like "Chưa chạy"
    rc = 13
    ws.row_breaks.append(Break(id=12))
    add_section_banner(ws, rc, "Biểu đồ RAM đỉnh (MiB) — 8.192 MiB là ngưỡng ngắt OOM (ô trống = Chưa chạy)", 10)
    chart_hdrs = ["Benchmark", "Original (R=4)", "Research (R=4)", "Original (R=10)", "Research (R=10)", "Lite (Pre-RA)", "Research (Pre-RA)"]
    for col, ch in enumerate(chart_hdrs, 1):
        style_cell(ws.cell(rc + 1, col, ch), font=FONT_HDR, fill=FILL_HDR, align="center", border=BORDER_HDR)
    for idx, (bm, *_) in enumerate(BM_META, start=rc + 2):
        o4 = stats[("INDEPENDENT_EVALUATION (production, full-RA)", bm, 4, "original")]["med_mib"]
        r4 = stats[("INDEPENDENT_EVALUATION (production, full-RA)", bm, 4, "research")]["med_mib"]
        o10 = stats[("INDEPENDENT_EVALUATION (production, full-RA)", bm, 10, "original")]["med_mib"]
        r10 = stats[("INDEPENDENT_EVALUATION (production, full-RA)", bm, 10, "research")]["med_mib"]
        lt = stats[("INDEPENDENT_EVALUATION (production)", bm, None, "lite")]["med_mib"]
        rp = stats[("INDEPENDENT_EVALUATION (production)", bm, None, "research")]["med_mib"]
        style_cell(ws.cell(idx, 1, bm), font=FONT_BODY_B, fill=FILL_SUBGRP)
        for col, val in [(2, o4), (3, r4), (4, o10), (5, r10), (6, lt), (7, rp)]:
            style_cell(ws.cell(idx, col, val), font=FONT_BODY, fill=FILL_WHITE if val is not None else FILL_NOT_RUN, align="right", num_format="#,##0.00")

    data_ref = Reference(ws, min_col=2, min_row=rc + 1, max_col=7, max_row=rc + 7)
    cats_ref = Reference(ws, min_col=1, min_row=rc + 2, max_row=rc + 7)
    make_bar_chart(
        ws, f"A{rc + 9}", "Đỉnh RAM tiêu thụ (MiB) — Cột cao 8.192 là bị ngắt OOM; ô trống là Chưa chạy",
        "Đỉnh RAM (MiB)", data_ref, cats_ref, width=20, height=10,
        palette=["233B50", "C07B16", "4A5C6A", "D99B26", "5B9BD4", "70AD47"],
    )
    ws._charts[-1].y_axis.scaling.min = 0
    ws._charts[-1].y_axis.scaling.max = 9000

    auto_fit_rows(ws, [16, 14, 15, 14, 15, 14, 16, 16, 13, 46])


def build_a8_per_benchmark(wb, stats):
    ws = setup_sheet(
        wb,
        "A8_Phan_Tich_Tung_Benchmark",
        "PHÂN TÍCH CẤU TRÚC & QUY MÔ SAT CHO TỪNG BENCHMARK",
        "Giải thích mối liên hệ giữa cấu trúc đồ thị (|V|, |E|, RecMII), chân trời thời gian (Horizon), quy mô CNF và khả năng giải",
        13,
        freeze="B5",
    )
    headers = [
        "Benchmark", "Bài toán đại diện", "Nodes", "Edges", "ResMII", "RecMII", "MII",
        "Legacy H\n(Stage 2)", "Offset H\n(Stage 4)", "Tích kích hoạt\n(legH×N×16)",
        "Biến SAT\n(Pre-RA)", "Mệnh đề CNF\n(Pre-RA)", "Tổng kết đặc điểm kỹ thuật",
    ]
    for c, h in enumerate(headers, 1):
        style_cell(ws.cell(4, c, h), font=FONT_HDR, fill=FILL_HDR, align="center", border=BORDER_HDR)
    ws.row_dimensions[4].height = 32

    summaries = {
        "bit-count1": "Quan sát khác hợp đồng: Res II=3 (M_abstract, beq cyc=1, mappings_blocked=0) vs Orig II=4 (C3 chặn beq ở II=3 trước Z3).",
        "reverse-bits1": "Profiler Full-RA xác nhận nhánh legacy (H=31, 6,91M clauses) và RAM 1.603 MiB; thỏa điều kiện nhánh cuối trên cả 6/6 lượt.",
        "stringsearch1": "Stage 4 Pre-RA hoàn thành 1,21s (Pilot Stage 2 cũ OOM); profiler xác nhận Full-RA R=4 vào nhánh legacy (H=58 ≤ 20.000) trước OOM.",
        "sha-transform1": "Vượt ngưỡng 20.000 (39.200) nên dùng offset ở cả hai tầng; giải mượt tại II=3 (~10,5–11,0s) và chứng minh II=2 UNSAT.",
        "gsm1": "Tạo 6,02M mệnh đề ở II=4 khiến thời gian giải kéo dài 896,54s (~14,9 phút).",
        "sha11": "RecMII=8 kéo off_H lên 88; 18.096 biến vị trí dẫn tới ngắt OOM 8 GiB ở cả Pre-RA và Full-RA.",
    }
    r = 5
    for bm, desc, nodes, edges, res_mii, rec_mii, mii, leg_h, off_h in BM_META:
        bg = FILL_WHITE if r % 2 == 0 else FILL_ZEBRA
        st_rp = stats[("INDEPENDENT_EVALUATION (production)", bm, None, "research")]
        prod = leg_h * nodes * 16
        pvars = st_rp["vars"] if st_rp["vars"] is not None else 18096
        clauses = st_rp["clauses"]

        style_cell(ws.cell(r, 1, bm), font=FONT_BODY_B, fill=FILL_SUBGRP)
        style_cell(ws.cell(r, 2, desc), font=FONT_BODY, fill=bg)
        style_cell(ws.cell(r, 3, nodes), font=FONT_BODY, fill=bg, align="center")
        style_cell(ws.cell(r, 4, edges), font=FONT_BODY, fill=bg, align="center")
        style_cell(ws.cell(r, 5, res_mii), font=FONT_BODY, fill=bg, align="center")
        style_cell(ws.cell(r, 6, rec_mii), font=FONT_BODY_B, fill=bg, align="center")
        style_cell(ws.cell(r, 7, mii), font=FONT_BODY_B, fill=FILL_SUBGRP, align="center")
        style_cell(ws.cell(r, 8, leg_h), font=FONT_BODY, fill=bg, align="center")
        style_cell(ws.cell(r, 9, off_h), font=FONT_BODY_B, fill=bg, align="center")
        style_cell(ws.cell(r, 10, prod), font=FONT_BODY_B, fill=FILL_WIN if prod > 20000 else FILL_WARN, align="right", num_format="#,##0")
        style_cell(ws.cell(r, 11, pvars), font=FONT_BODY, fill=bg, align="right", num_format="#,##0")
        if clauses is not None:
            style_cell(ws.cell(r, 12, clauses), font=FONT_BODY_B if clauses > 1_000_000 else FONT_BODY, fill=FILL_WARN if clauses > 1_000_000 else bg, align="right", num_format="#,##0")
        else:
            style_status_cell(ws.cell(r, 12, "Không kịp xuất (OOM)"), "OOM")
        style_cell(ws.cell(r, 13, summaries[bm]), font=FONT_BODY, fill=bg)
        r += 1

    # Excluded isqrt321 disclosure row
    style_cell(ws.cell(r, 1, "isqrt321 (Loại trừ)"), font=FONT_OOM, fill=FILL_OOM)
    ws.merge_cells(f"B{r}:M{r}")
    style_cell(ws.cell(r, 2, "Bị loại trừ hợp lệ theo hợp đồng: đồ thị chứa 1 cặp cạnh có hướng trùng lặp (dup = 1), không thỏa giả định đơn đồ thị để so sánh công bằng."), font=FONT_BODY, fill=FILL_OOM)

    # BarChart of CNF Clauses on solved rows cleanly on next page
    rc = r + 2
    ws.row_breaks.append(Break(id=rc - 1))
    add_section_banner(ws, rc, "Biểu đồ quy mô mệnh đề CNF (Clauses) trên 5 benchmark giải được ở Pre-RA Stage 4", 13)
    data_ref = Reference(ws, min_col=12, min_row=4, max_col=12, max_row=9)
    cats_ref = Reference(ws, min_col=1, min_row=5, max_row=9)
    make_bar_chart(
        ws, f"A{rc + 1}", "Số mệnh đề CNF của Research Stage 4 (gsm1 đạt 6,02 triệu mệnh đề tại II=4)",
        "Số mệnh đề CNF", data_ref, cats_ref, width=18, height=9, palette=["2F6FA3"],
    )

    auto_fit_rows(ws, [18, 28, 8, 8, 8, 8, 8, 11, 11, 16, 13, 18, 44])


def build_a9_conclusions(wb):
    ws = setup_sheet(
        wb,
        "A9_Ket_Luan_Han_Che",
        "KẾT LUẬN KHOA HỌC, HẠN CHẾ VÀ ĐỊNH HƯỚNG NGHIÊN CỨU TIẾP THEO",
        "Tổng hợp khách quan: tốt hơn ở đâu, tương đương ở đâu, kém hơn ở đâu, điểm nào thiếu bằng chứng và lộ trình v2",
        4,
        freeze="A5",
    )
    add_section_banner(ws, 4, "1. Đánh giá cân bằng vị thế của Research Stage 4 (Commit 120fe154)", 4)
    for c, h in enumerate(["Khía cạnh", "Trạng thái tổng hợp", "Bằng chứng cụ thể từ thực nghiệm 14/12/2026", "Phạm vi áp dụng / Lưu ý"], 1):
        style_cell(ws.cell(5, c, h), font=FONT_HDR, fill=FILL_HDR, align="center", border=BORDER_HDR)

    concl_rows = [
        ("Quan sát khác hợp đồng (Cần kiểm chứng thêm)", "Chưa đủ bằng chứng kết luận vượt trội cùng mô hình vật lý trên bit-count1",
         "bit-count1 Full-RA (R=4,10): Res II=3 (M_abstract, beq cyc=1) vs Orig II=4 (Original loại II=3 ở C3 trước Z3 do ép beq ở II-1).",
         "Chỉ là quan sát khác hợp đồng; cần kiểm chứng chung với beq cuối + ISA đích đơn.", FILL_WARN),
        ("Điểm tương đương tác giả", "Trả về cùng giá trị II trên phần lớn đồ thị giải được (9/18 nhóm sản xuất)",
         "Hòa II ở 5/5 benchmark Pre-RA (II=2..4) và 4 nhóm Full-RA (reverse-bits1 & sha-transform1 ở R=4,10).",
         "Research xuất UNSAT II=2 trên sha-transform1; chỉ reverse-bits1 Full-RA đạt nhánh cuối.", FILL_TIE),
        ("Điểm kém hơn tác giả", "Khả năng mở rộng RAM (OOM) & tốc độ giải ở đồ thị dày",
         "Original/Lite giải 100% (6/6 bài) chỉ trong 0,3–9,6s và ≤142 MiB. Research gặp OOM 8 GiB ở sha11 & stringsearch1 Full-RA (~71–77s) và mất 896,54s ở gsm1 Pre-RA.",
         "Phản ánh chi phí dựng mệnh đề C3 bậc ba bằng Python thuần.", FILL_OOM),
        ("Điểm chưa đủ bằng chứng / Tạm khóa", "Không kết luận vượt quá phạm vi số liệu hiện có",
         "• gsm1 Full-RA (Research) ở trạng thái NOT_RUN.\n• Không tính tỷ số tăng tốc (runtime_comparable = False).\n• Toàn bộ 44 cấu hình lịch sử DATE 2023 & PathSeeker giữ nguyên BLOCKED.",
         "Tuân thủ nguyên tắc không điền số giả hay trộn cohort cũ.", FILL_NOT_RUN),
    ]
    for idx, (k, st, ev, scope, fl) in enumerate(concl_rows, start=6):
        style_cell(ws.cell(idx, 1, k), font=FONT_BODY_B, fill=FILL_SUBGRP)
        style_cell(ws.cell(idx, 2, st), font=FONT_BODY_B, fill=fl)
        style_cell(ws.cell(idx, 3, ev), font=FONT_BODY, fill=FILL_WHITE)
        style_cell(ws.cell(idx, 4, scope), font=FONT_BODY, fill=FILL_ZEBRA)

    r2 = 11
    ws.row_breaks.append(Break(id=10))
    add_section_banner(ws, r2, "2. Đề xuất thứ tự ưu tiên nghiên cứu cho phiên bản v2 (giữ nguyên Stage 4 làm mốc chuẩn)", 4)
    for c, h in enumerate(["Thứ tự ưu tiên", "Mục tiêu kỹ thuật (Giả thuyết cần kiểm nghiệm)", "Tác động kỳ vọng trực tiếp", "Phạm vi sửa đổi"], 1):
        style_cell(ws.cell(r2 + 1, c, h), font=FONT_HDR, fill=FILL_HDR, align="center", border=BORDER_HDR)

    roadmap = [
        ("Ưu tiên 1 (Bắt buộc trước tối ưu v2)", "Kiểm chứng Research với ràng buộc nhánh beq ở chu kỳ cuối II-1, mô hình ISA đích đơn và sinh hợp ngữ trên bit-count1.", "Xác định dứt khoát liệu II=3 trên bit-count1 có giữ được khi chung hợp đồng vật lý với Original hay không.", "Giữ nguyên Stage 4 (120fe154); đánh giá trên nhánh kiểm chứng chung."),
        ("Ưu tiên 2 (Nhánh v2 tách riêng)", "Hạ LEGACY_DOMAIN_PLACEMENTS từ 20.000 xuống 0 trong nhánh v2 để bật offset_time_domains vô điều kiện.", "Giải phóng stringsearch1 Full-RA khỏi nhánh legacy H=58 và giảm RAM reverse-bits1 Full-RA.", "Chỉ thực hiện sau Ưu tiên 1 trên nhánh research-v2 riêng."),
        ("Ưu tiên 3 (Trọng tâm kiến trúc v2)", "Thay mã hóa C3 bậc ba bằng biến phụ trợ trạng thái sống (Tseitin) + streaming PySAT và thu hẹp off_H bằng ASAP/ALAP chặt.", "Giảm bậc bộ nhớ để xử lý OOM sha11, tăng tốc gsm1 và chạy bù gsm1 Full-RA.", "Phải qua bộ kiểm thử hồi quy 256 unit tests + strict_ra_validator."),
        ("Ưu tiên 4 (Mở rộng chuẩn đối chiếu)", "Tích hợp chuẩn đồ thị mới từ RAMP (CCF v1.00/v2.0) sau khi thống nhất bộ chuyển đổi LLVM-IR.", "Mở rộng tập đánh giá ngoài 6 benchmark kế thừa.", "Xây dựng hợp đồng so sánh độc lập mới."),
    ]
    for idx, row in enumerate(roadmap, start=r2 + 2):
        bg = FILL_WHITE if idx % 2 == 0 else FILL_ZEBRA
        for c, val in enumerate(row, 1):
            style_cell(ws.cell(idx, c, val), font=FONT_BODY_B if c == 1 else FONT_BODY, fill=FILL_SUBGRP if c == 1 else bg)

    auto_fit_rows(ws, [26, 36, 48, 36])


def reorder_and_style_group_b(wb):
    # Preserve all 19 original Group B sheets verbatim (including tab colors, view flags, AutoFilters, Hyperlinks, Formulas, Fonts)
    # Move all 9 newly created Group A sheets to positions 0..8 without mutating Group B sheets.
    orig_count = 19
    group_a_sheets = wb._sheets[orig_count:]
    group_b_sheets = wb._sheets[:orig_count]
    wb._sheets = group_a_sheets + group_b_sheets


def main():
    recs, _, _, stats = load_empirical_data()
    # Start directly from the immutable 19-sheet technical workbook so ZERO AutoFilters,
    # hyperlinks, formulas, comments, or Group B formatting can ever be lost!
    wb = openpyxl.load_workbook(ORIG_XLSX, data_only=False)

    build_a1_guide(wb)
    build_a2_dashboard(wb, recs, stats)
    build_a3_original(wb, stats)
    build_a4_lite(wb, stats)
    build_a5_ii_quality(wb, stats)
    build_a6_runtime(wb, stats)
    build_a7_memory(wb, stats)
    build_a8_per_benchmark(wb, stats)
    build_a9_conclusions(wb)

    reorder_and_style_group_b(wb)

    wb.save(OUT_XLSX)
    print("WROTE:", OUT_XLSX, "sheets=", len(wb.sheetnames), "names=", wb.sheetnames[:11], "...", wb.sheetnames[-2:])


if __name__ == "__main__":
    main()

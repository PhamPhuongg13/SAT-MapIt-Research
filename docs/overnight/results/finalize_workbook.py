"""Add native links and filters, then verify the saved workbook against its data model."""

import argparse
import json
import math
from pathlib import Path
from datetime import datetime
import xml.etree.ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

X = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
REL = "http://schemas.openxmlformats.org/package/2006/relationships"
ET.register_namespace("x", X)
ET.register_namespace("r", R)


def tag(name):
    return f"{{{X}}}{name}"


def xml(tree):
    return ET.tostring(tree, encoding="utf-8", xml_declaration=True)


def column(index):
    value = ""
    while index > 0:
        index, remainder = divmod(index - 1, 26)
        value = chr(65 + remainder) + value
    return value


def insert_before(tree, element, followers):
    for i, child in enumerate(tree):
        if child.tag.rsplit("}", 1)[-1] in followers:
            tree.insert(i, element)
            return
    tree.append(element)


def read_value(cell, shared):
    if cell is None:
        return None
    kind = cell.get("t")
    value = cell.findtext(tag("v"))
    if kind == "s" and value is not None:
        return shared[int(value)]
    if kind == "inlineStr":
        return "".join(text.text or "" for text in cell.iter(tag("t")))
    if kind == "b":
        return value == "1"
    if kind == "e":
        raise ValueError(f"Excel error at {cell.get('r')}: {value}")
    if value is None or value == "":
        return None
    if kind == "d":
        return datetime.fromisoformat(value.replace("Z", "+00:00")).isoformat().replace("+00:00", "Z")
    return value if kind == "str" else float(value)


def sheet_features(entries, index, table):
    sheet_name = f"xl/worksheets/sheet{index}.xml"
    sheet = ET.fromstring(entries[sheet_name])
    first_data = 8 if table.get("groups") else 7
    if index != 1:
        pane = sheet.find(f".//{tag('pane')}")
        assert pane is not None and pane.get("xSplit") == "2" and pane.get("ySplit") == str(first_data - 1)

    if index != 1:
        right = column(len(table["headers"]) + 1)
        last_row = max(first_data, first_data + len(table["rows"]) - 1)
        assert sheet.find(tag("autoFilter")) is None
        insert_before(sheet, ET.Element(tag("autoFilter"), ref=f"B{first_data - 1}:{right}{last_row}"),
                      {"sortState", "dataConsolidate", "customSheetViews", "mergeCells", "phoneticPr",
                       "conditionalFormatting", "dataValidations", "hyperlinks", "printOptions",
                       "pageMargins", "pageSetup", "headerFooter", "drawing", "extLst"})

    shared = []
    if "xl/sharedStrings.xml" in entries:
        shared = ["".join(t.text or "" for t in item.iter(tag("t")))
                  for item in ET.fromstring(entries["xl/sharedStrings.xml"])]
    cells = {cell.get("r"): cell for cell in sheet.iter(tag("c"))}
    for cell in cells.values():
        if cell.get("t") == "e":
            read_value(cell, shared)
    relationship_path = f"xl/worksheets/_rels/sheet{index}.xml.rels"
    relations = (ET.fromstring(entries[relationship_path]) if relationship_path in entries
                 else ET.Element(f"{{{REL}}}Relationships"))
    links = ET.Element(tag("hyperlinks"))
    for ri, row in enumerate(table["rows"], first_data):
        for ci, expected in enumerate(row, 2):
            address = f"{column(ci)}{ri}"
            actual = read_value(cells.get(address), shared)
            if type(expected) in {float, int}:
                assert type(actual) is float and math.isclose(actual, expected, abs_tol=1e-12), (table["name"], address, expected, actual)
            else:
                assert actual == expected, (table["name"], address, expected, actual)
            if isinstance(expected, str) and expected.startswith("https://"):
                rel_id = f"rSource{ri}c{ci}"
                ET.SubElement(relations, f"{{{REL}}}Relationship",
                              Id=rel_id, Type=f"{R}/hyperlink", Target=expected, TargetMode="External")
                ET.SubElement(links, tag("hyperlink"), {"ref": address, f"{{{R}}}id": rel_id})
    if len(links):
        assert sheet.find(tag("hyperlinks")) is None
        insert_before(sheet, links, {"printOptions", "pageMargins", "pageSetup", "headerFooter",
                                     "rowBreaks", "colBreaks", "drawing", "legacyDrawing", "extLst"})
        entries[relationship_path] = xml(relations)
    entries[sheet_name] = xml(sheet)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    tables = json.loads(args.model.read_text())
    with ZipFile(args.input) as bundle:
        entries = {name: bundle.read(name) for name in bundle.namelist()}
    workbook = ET.fromstring(entries["xl/workbook.xml"])
    assert [s.get("name") for s in workbook.iter(tag("sheet"))] == [t["name"] for t in tables]
    assert len(tables) == 19
    assert len(tables[2]["rows"]) == 44
    assert sum(r[0] == "DATE" for r in tables[14]["rows"]) == 44
    assert len(tables[11]["rows"]) > 0, "11_Raw_Trials must contain recorded trials"
    for index, table in enumerate(tables, 1):
        sheet_features(entries, index, table)
    with ZipFile(args.output, "w", compression=ZIP_DEFLATED, compresslevel=9) as bundle:
        for name, content in sorted(entries.items()):
            info = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            bundle.writestr(info, content)
    with ZipFile(args.output) as bundle:
        assert bundle.testzip() is None
    print(f"Saved workbook verified: 19 tabs, 44 published rows, 44 DATE blockers, {len(tables[11]['rows'])} raw trial rows, {len(tables[12]['rows'])} witness checks.")


if __name__ == "__main__":
    main()

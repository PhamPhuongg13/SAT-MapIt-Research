import fs from "node:fs/promises";
import path from "node:path";
import { SpreadsheetFile, Workbook } from "@oai/artifact-tool";

const [modelPath, outputPath, previewDir] = process.argv.slice(2);
const tables = JSON.parse(await fs.readFile(modelPath, "utf8"));
const workbook = Workbook.create();
const font = "Helvetica Neue";
const palette = {
  dark: "#233B50", secondary: "#336B87", heads: "#EFF3F6", ruled: "#BBCDD9",
  muted: "#546878", ink: "#192B37", white: "#FFFFFF", pale: "#F7FAFC",
  blocked: "#FBECD5", trouble: "#902D2A", link: "#1B5778",
};

function width(field) {
  if (/(?:^revision$|^input_sha$|^variant_sha$)/.test(field)) return 49;
  if (/(?:^sha256$|^\w+_sha256$)/.test(field)) return 72;
  if (/(?:blocked_by|^scope$|^definition$)/.test(field)) return 50;
  if (/(?:remaining_|interpretation|evidence_gap|next_action|definition|transformation|compiler_note|paper_locator)/.test(field)) return 48;
  if (/(?:url|_sha|_hash|path|candidate_id)/.test(field)) return 38;
  if (/(?:status|decision|state|scope|series|group|reason|published)/.test(field)) return 22;
  return 17;
}

function wraps(field) {
  return !/(?:hash|url|_sha|path|^revision$)/.test(field);
}

function label(field) {
  return field.replaceAll("_", " ").replace(/^./, s => s.toUpperCase())
    .replace(/\b(sha256|ii|lb|ub|sat|cnf|cgra|soa|ra|iqr|rss|utc|pe|pct)\b/gi, s =>
      s.toLowerCase() === "pct" ? "(%)" : s.toUpperCase());
}

function applyTable(table) {
  const sheet = workbook.worksheets.add(table.name);
  sheet.showGridLines = false;
  const columnCount = table.headers.length;
  const grouped = Boolean(table.groups);
  const headerIndex = grouped ? 6 : 5;
  const firstData = headerIndex + 1;
  const totalRows = Math.max(firstData, firstData + table.rows.length);
  const grid = sheet.getRangeByIndexes(1, 1, totalRows - 1, columnCount);
  grid.format.font = { name: font, size: 10, color: palette.ink };
  grid.format.verticalAlignment = "center";
  const gutter = sheet.getRange("A1:A8");
  gutter.format.columnWidth = 2.83203125;
  sheet.getRange("A2").values = [["x"]];
  sheet.getRange("A2").format.font = { name: font, size: 10, color: palette.ruled };
  const title = sheet.getRangeByIndexes(1, 1, 1, columnCount);
  title.format.borders = { bottom: { style: "thin", color: palette.ruled } };
  sheet.getRange("B2").values = [[table.title]];
  sheet.getRange("B2").format.font = { name: font, color: palette.dark, size: 14, bold: true };
  sheet.getRange("B2").format.rowHeight = 22;
  sheet.getRange("B3").values = [[table.name]];
  sheet.getRange("B3").format.font = { name: font, size: 10, color: palette.muted };
  const note = sheet.getRangeByIndexes(4, 1, 1, Math.min(columnCount, 5));
  if (columnCount > 1) note.merge();
  sheet.getRange("B5").values = [[table.note]];
  note.format.font = { name: font, size: 10, color: palette.dark, italic: true };
  note.format.fill = palette.pale;
  note.format.wrapText = true;
  note.format.rowHeight = table.name === "00_Dashboard" ? 32 : 23;

  const widths = table.name === "00_Dashboard" ? [34, 31, 56] : table.headers.map(width);
  for (const [index] of table.headers.entries()) {
    const col = sheet.getRangeByIndexes(0, index + 1, Math.max(totalRows, 8), 1);
    col.format.columnWidth = widths[index];
  }
  if (grouped) {
    let offset = 1;
    for (const [groupIndex, [name, count]] of table.groups.entries()) {
      const span = sheet.getRangeByIndexes(5, offset, 1, count);
      span.merge();
      sheet.getCell(5, offset).values = [[name]];
      span.format.font = { name: font, size: 10, bold: true, color: palette.white };
      span.format.fill = groupIndex % 2 === 0 ? palette.dark : palette.secondary;
      span.format.horizontalAlignment = "center";
      span.format.rowHeight = 19;
      offset += count;
    }
  }

  const header = sheet.getRangeByIndexes(headerIndex, 1, 1, columnCount);
  header.values = [table.headers.map(label)];
  header.format.fill = grouped ? palette.heads : palette.dark;
  header.format.font = { name: font, size: 10, bold: true, color: grouped ? palette.dark : palette.white };
  header.format.horizontalAlignment = "center";
  header.format.wrapText = true;
  header.format.rowHeight = 35;
  if (table.rows.length) {
    const body = sheet.getRangeByIndexes(firstData, 1, table.rows.length, columnCount);
    body.values = table.rows;
    for (const [index, row] of table.rows.entries()) {
      const line = sheet.getRangeByIndexes(firstData + index, 1, 1, columnCount);
      const maxLines = Math.max(1, ...row.map((value, col) => typeof value === "string" && wraps(table.headers[col])
        ? Math.ceil(value.length / Math.max(1, widths[col] * 0.88)) : 1));
      line.format.rowHeight = 14 * Math.min(6, maxLines);
      if (index % 2) line.format.fill = palette.pale;
      for (const [col, value] of row.entries()) {
        const field = table.headers[col];
        const cell = sheet.getCell(firstData + index, col + 1);
        if (typeof value === "number") {
          cell.format.horizontalAlignment = "right";
          const decimals = table.decimals?.[index][col] ?? 0;
          cell.setNumberFormat(decimals > 0 ? `0.${"0".repeat(decimals)}` : "#,##0");
        }
        if (typeof value === "string" && value.startsWith("https://")) {
          cell.format.font = { name: font, size: 10, color: palette.link, underline: "single" };
        } else if (typeof value === "string" && wraps(field)) {
          cell.format.wrapText = true;
          if (/^\d{4}-\d{2}-\d{2}T.+Z$/.test(value)) cell.setNumberFormat("yyyy-mm-dd hh:mm:ss");
        }
      }
    }
  }
  for (const [col, field] of table.headers.entries()) {
    if (!/^(?:status|decision|state|.*_status|exact_DATE_input)$/.test(field) || !table.rows.length) continue;
    const colRange = sheet.getRangeByIndexes(firstData, col + 1, table.rows.length, 1);
    for (const status of ["BLOCKED", "UNVERIFIED", "CHANGES_REQUIRED", "II_LIMIT_REACHED", "TIMEOUT"]) {
      colRange.conditionalFormats.add("containsText", {
        text: status, format: { fill: palette.blocked, font: { color: palette.trouble } },
      });
    }
  }
  if (table.name !== "00_Dashboard") {
    sheet.freezePanes.freezeRows(firstData);
    sheet.freezePanes.freezeColumns(2);
  }
}

for (const table of tables) applyTable(table);
workbook.recalculate();
const xlsx = await SpreadsheetFile.exportXlsx(workbook);
await xlsx.save(outputPath);

if (previewDir) {
  await fs.mkdir(previewDir, { recursive: true });
  for (const table of tables) {
    const endColumn = String.fromCharCode(65 + Math.min(table.headers.length, 7));
    const preview = await workbook.render({
      sheetName: table.name, range: `A1:${endColumn}${Math.min(table.rows.length + 8, 14)}`,
      scale: 1, format: "png",
    });
    await fs.writeFile(path.join(previewDir, `${table.name}.png`), new Uint8Array(await preview.arrayBuffer()));
  }
}

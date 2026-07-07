import fs from "node:fs/promises";
import path from "node:path";
import { SpreadsheetFile, Workbook } from "@oai/artifact-tool";

const rootDir = process.cwd();
const outputDir = path.join(rootDir, "output");
const artifactsDir = path.join(outputDir, "fmea_artifacts");

const inputFiles = process.argv.slice(2);
const jsonFiles = inputFiles.length
  ? inputFiles
  : (await fs.readdir(outputDir))
      .filter((name) => name.endsWith("_llm_output.json"))
      .map((name) => path.join(outputDir, name));

if (!jsonFiles.length) {
  throw new Error("No Graph RAG LLM output JSON files found. Pass file paths or place *_llm_output.json in output/.");
}

await fs.mkdir(artifactsDir, { recursive: true });

const cases = [];
for (const file of jsonFiles) {
  const absPath = path.resolve(file);
  const payload = JSON.parse(await fs.readFile(absPath, "utf8"));
  cases.push({ file: absPath, payload });
}

const workbook = Workbook.create();
const summary = workbook.worksheets.add("Summary");
const fmea = workbook.worksheets.add("FMEA");
const paths = workbook.worksheets.add("Graph Paths");
const evidence = workbook.worksheets.add("Evidence");
const answer = workbook.worksheets.add("LLM Answer");

for (const sheet of [summary, fmea, paths, evidence, answer]) {
  sheet.showGridLines = false;
}

writeSummary(summary, cases);
writeFmea(fmea, cases);
writePaths(paths, cases);
writeEvidence(evidence, cases);
writeAnswers(answer, cases);

for (const item of cases) {
  await writeTraversalHtml(item);
}

const preview = await workbook.render({
  sheetName: "FMEA",
  autoCrop: "all",
  scale: 1,
  format: "png",
});
await fs.writeFile(
  path.join(artifactsDir, "fmea_preview.png"),
  new Uint8Array(await preview.arrayBuffer()),
);

const xlsx = await SpreadsheetFile.exportXlsx(workbook);
await xlsx.save(path.join(artifactsDir, "iwm_graph_rag_fmea.xlsx"));

console.log(JSON.stringify({
  workbook: path.join(artifactsDir, "iwm_graph_rag_fmea.xlsx"),
  preview: path.join(artifactsDir, "fmea_preview.png"),
  traversals: cases.map((item) => traversalPath(item)),
}, null, 2));

function writeSummary(sheet, cases) {
  sheet.getRange("A1:H1").merge();
  sheet.getRange("A1").values = [["IWM Graph RAG - FMEA Export"]];
  sheet.getRange("A1").format = titleFormat();

  sheet.getRange("A3:B8").values = [
    ["Cases exported", cases.length],
    ["Purpose", "Convert Graph RAG retrieval + LLM answer into an auditable Pre-FMEA sheet."],
    ["Scope", "Demo / pre-FMEA seed; not a validated production FMEA."],
    ["Primary output", "FMEA sheet"],
    ["Graph output", "HTML/SVG traversal files in output/fmea_artifacts"],
    ["Generated from", "Graph RAG JSON payloads"],
  ];
  sheet.getRange("A3:A8").format = labelFormat();
  sheet.getRange("B3:B8").format = bodyFormat();

  const rows = [["Case", "Matched Node", "Confidence", "FMEA Rows", "Evidence Items", "Model"]];
  for (const item of cases) {
    rows.push([
      caseName(item),
      item.payload.matched_node?.label ?? "",
      item.payload.matched_node?.confidence ?? "",
      item.payload.fmea_rows?.length ?? 0,
      item.payload.evidence?.length ?? 0,
      item.payload.generator?.model ?? "",
    ]);
  }
  sheet.getRangeByIndexes(10, 0, rows.length, rows[0].length).values = rows;
  styleTable(sheet, `A11:F${10 + rows.length}`);
  setWidths(sheet, [24, 30, 18, 12, 14, 16]);
}

function writeFmea(sheet, cases) {
  const headers = [
    "Case ID",
    "Item",
    "Function",
    "Failure Mode",
    "Potential Effect(s)",
    "S",
    "Potential Cause(s)",
    "O",
    "Current Detection / Controls",
    "D",
    "RPN",
    "Recommended Action / Mitigation",
    "Confidence",
    "Evidence Path",
    "Synthetic Notes",
  ];
  const rows = [headers];
  for (const item of cases) {
    for (const row of item.payload.fmea_rows ?? []) {
      rows.push([
        row.case_id ?? "",
        row.item ?? "",
        row.function ?? "",
        row.failure_mode ?? "",
        row.effect ?? "",
        numberOrBlank(row.s),
        row.cause ?? "",
        numberOrBlank(row.o),
        row.detection ?? "",
        numberOrBlank(row.d),
        null,
        row.mitigation ?? "",
        row.confidence ?? "",
        row.evidence_path ?? "",
        row.synthetic_notes ?? "",
      ]);
    }
  }
  sheet.getRangeByIndexes(0, 0, rows.length, headers.length).values = rows;
  if (rows.length > 1) {
    sheet.getRange(`K2:K${rows.length}`).formulasR1C1 = Array.from({ length: rows.length - 1 }, () => ["=RC[-5]*RC[-3]*RC[-1]"]);
  }
  styleTable(sheet, `A1:O${rows.length}`);
  sheet.getRange(`F2:F${Math.max(rows.length, 2)}`).format.numberFormat = "0";
  sheet.getRange(`H2:H${Math.max(rows.length, 2)}`).format.numberFormat = "0";
  sheet.getRange(`J2:K${Math.max(rows.length, 2)}`).format.numberFormat = "0";
  sheet.freezePanes.freezeRows(1);
  setWidths(sheet, [18, 24, 34, 24, 40, 7, 40, 7, 40, 7, 10, 48, 24, 48, 40]);
}

function writePaths(sheet, cases) {
  const rows = [["Case", "Source", "Relation", "Target", "Confidence"]];
  for (const item of cases) {
    for (const edge of item.payload.graph_paths ?? []) {
      rows.push([caseName(item), edge.source, edge.relation, edge.target, edge.confidence]);
    }
  }
  sheet.getRangeByIndexes(0, 0, rows.length, rows[0].length).values = rows;
  styleTable(sheet, `A1:E${rows.length}`);
  sheet.freezePanes.freezeRows(1);
  setWidths(sheet, [24, 34, 22, 34, 18]);
}

function writeEvidence(sheet, cases) {
  const rows = [["Case", "Project", "Document", "Location", "Confidence", "Evidence Summary"]];
  for (const item of cases) {
    for (const ev of item.payload.evidence ?? []) {
      rows.push([
        caseName(item),
        ev.project ?? "",
        ev.document ?? "",
        ev.location ?? "",
        ev.confidence ?? "",
        ev.evidence_summary ?? "",
      ]);
    }
  }
  sheet.getRangeByIndexes(0, 0, rows.length, rows[0].length).values = rows;
  styleTable(sheet, `A1:F${rows.length}`);
  sheet.freezePanes.freezeRows(1);
  setWidths(sheet, [24, 16, 34, 22, 18, 70]);
}

function writeAnswers(sheet, cases) {
  const rows = [["Case", "Question", "Matched Node", "Generated Answer"]];
  for (const item of cases) {
    rows.push([
      caseName(item),
      item.payload.question ?? "",
      item.payload.matched_node?.label ?? "",
      item.payload.generated_answer ?? item.payload.answer ?? "",
    ]);
  }
  sheet.getRangeByIndexes(0, 0, rows.length, rows[0].length).values = rows;
  styleTable(sheet, `A1:D${rows.length}`);
  sheet.getRange(`D2:D${Math.max(rows.length, 2)}`).format.wrapText = true;
  sheet.freezePanes.freezeRows(1);
  setWidths(sheet, [24, 40, 28, 110]);
}

async function writeTraversalHtml(item) {
  const payload = item.payload;
  const graphPaths = payload.graph_paths ?? [];
  const nodeNames = [...new Set(graphPaths.flatMap((edge) => [edge.source, edge.target]))];
  const nodeIndex = new Map(nodeNames.map((name, index) => [name, index]));
  const width = 1100;
  const height = Math.max(520, nodeNames.length * 52);
  const centerX = width / 2;
  const centerY = height / 2;
  const radius = Math.min(390, Math.max(180, nodeNames.length * 32));
  const positions = new Map();
  nodeNames.forEach((name, index) => {
    const angle = (Math.PI * 2 * index) / Math.max(nodeNames.length, 1) - Math.PI / 2;
    const isMatched = name === payload.matched_node?.label;
    positions.set(name, {
      x: isMatched ? centerX : centerX + Math.cos(angle) * radius,
      y: isMatched ? centerY : centerY + Math.sin(angle) * radius,
    });
  });

  const edgeSvg = graphPaths.map((edge) => {
    const a = positions.get(edge.source);
    const b = positions.get(edge.target);
    return `<line x1="${a.x}" y1="${a.y}" x2="${b.x}" y2="${b.y}" class="edge ${edge.confidence}" marker-end="url(#arrow)" />
      <text x="${(a.x + b.x) / 2}" y="${(a.y + b.y) / 2 - 6}" class="edge-label">${escapeHtml(edge.relation)}</text>`;
  }).join("\n");

  const nodeSvg = nodeNames.map((name) => {
    const pos = positions.get(name);
    const related = graphPaths.find((edge) => edge.source === name || edge.target === name);
    const conf = name === payload.matched_node?.label ? payload.matched_node?.confidence : related?.confidence;
    return `<g class="node ${conf ?? "unknown"}">
      <circle cx="${pos.x}" cy="${pos.y}" r="${name === payload.matched_node?.label ? 52 : 42}"></circle>
      <text x="${pos.x}" y="${pos.y - 4}">${escapeHtml(wrapLabel(name)[0])}</text>
      <text x="${pos.x}" y="${pos.y + 12}">${escapeHtml(wrapLabel(name)[1] ?? "")}</text>
      <title>${escapeHtml(name)} [${escapeHtml(conf ?? "unknown")}]</title>
    </g>`;
  }).join("\n");

  const evidenceList = (payload.evidence ?? []).map((ev) =>
    `<li><b>${escapeHtml(ev.project ?? "")}</b> | ${escapeHtml(ev.document ?? "")} | ${escapeHtml(ev.confidence ?? "")}<br>${escapeHtml(ev.evidence_summary ?? "")}</li>`
  ).join("\n");

  const html = `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>${escapeHtml(caseName(item))} Traversal</title>
<style>
body{font-family:Arial,sans-serif;margin:0;color:#1f2937;background:#f8fafc}
header{padding:18px 28px;background:#0b5c5a;color:white}
h1{font-size:22px;margin:0 0 4px}
main{display:grid;grid-template-columns:minmax(700px,1fr) 380px;gap:20px;padding:20px}
section{background:white;border:1px solid #d9e2ec;border-radius:8px;padding:16px}
svg{width:100%;height:auto;background:#fbfdff;border:1px solid #d9e2ec;border-radius:6px}
.edge{stroke:#64748b;stroke-width:1.6;opacity:.78}
.edge.observed{stroke:#0f766e}.edge.observed_presumed{stroke:#2563eb}.edge.simulated{stroke:#7c3aed}.edge.synthetic_demo{stroke:#d97706}
.edge-label{font-size:12px;fill:#475569;text-anchor:middle}
.node circle{stroke:#334155;stroke-width:1.5;fill:#e2e8f0}.node text{text-anchor:middle;font-size:11px;fill:#111827;font-weight:600}
.node.observed circle{fill:#b7efe5}.node.observed_presumed circle{fill:#bfdbfe}.node.simulated circle{fill:#ddd6fe}.node.synthetic_demo circle{fill:#fed7aa}
.legend span{display:inline-block;margin:4px 8px 4px 0;padding:4px 8px;border-radius:999px;font-size:12px}
.observed-pill{background:#b7efe5}.presumed-pill{background:#bfdbfe}.sim-pill{background:#ddd6fe}.syn-pill{background:#fed7aa}
li{margin:0 0 10px;line-height:1.35}
pre{white-space:pre-wrap;background:#f1f5f9;padding:12px;border-radius:6px;max-height:360px;overflow:auto}
</style>
</head>
<body>
<header>
  <h1>${escapeHtml(payload.matched_node?.label ?? caseName(item))}</h1>
  <div>Question: ${escapeHtml(payload.question ?? "")}</div>
</header>
<main>
  <section>
    <div class="legend">
      <span class="observed-pill">observed</span>
      <span class="presumed-pill">observed_presumed</span>
      <span class="sim-pill">simulated</span>
      <span class="syn-pill">synthetic_demo</span>
    </div>
    <svg viewBox="0 0 ${width} ${height}" role="img" aria-label="Knowledge graph traversal">
      <defs><marker id="arrow" markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto"><path d="M0,0 L0,6 L9,3 z" fill="#64748b"/></marker></defs>
      ${edgeSvg}
      ${nodeSvg}
    </svg>
  </section>
  <section>
    <h2>Evidence</h2>
    <ul>${evidenceList}</ul>
    <h2>Generated Answer</h2>
    <pre>${escapeHtml(payload.generated_answer ?? payload.answer ?? "")}</pre>
  </section>
</main>
</body>
</html>`;
  await fs.writeFile(traversalPath(item), html, "utf8");
}

function traversalPath(item) {
  return path.join(artifactsDir, `${caseSlug(item)}_traversal.html`);
}

function styleTable(sheet, rangeAddress) {
  const range = sheet.getRange(rangeAddress);
  range.format = {
    font: { name: "Aptos", size: 10 },
    borders: { preset: "inside", style: "thin", color: "#E2E8F0" },
    wrapText: true,
    verticalAlignment: "top",
  };
  const header = sheet.getRange(rangeAddress.replace(/\d+:.*/, "1:" + rangeAddress.split(":")[1].replace(/\d+$/, "1")));
  header.format = {
    fill: "#0F766E",
    font: { bold: true, color: "#FFFFFF", name: "Aptos", size: 10 },
    verticalAlignment: "middle",
    wrapText: true,
  };
  header.format.rowHeight = 32;
  range.format.borders = { preset: "all", style: "thin", color: "#CBD5E1" };
  range.format.autofitRows();
}

function setWidths(sheet, widths) {
  widths.forEach((width, index) => {
    sheet.getRangeByIndexes(0, index, 200, 1).format.columnWidth = width;
  });
}

function titleFormat() {
  return {
    fill: "#0F766E",
    font: { bold: true, color: "#FFFFFF", size: 16, name: "Aptos Display" },
    verticalAlignment: "middle",
  };
}

function labelFormat() {
  return {
    fill: "#E0F2F1",
    font: { bold: true, color: "#134E4A", name: "Aptos" },
    borders: { preset: "all", style: "thin", color: "#B2DFDB" },
  };
}

function bodyFormat() {
  return {
    font: { color: "#1F2937", name: "Aptos" },
    wrapText: true,
    borders: { preset: "all", style: "thin", color: "#E2E8F0" },
  };
}

function numberOrBlank(value) {
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : null;
}

function caseName(item) {
  return item.payload.fmea_rows?.[0]?.case_id ?? item.payload.matched_node?.label ?? path.basename(item.file, ".json");
}

function caseSlug(item) {
  return caseName(item).toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_|_$/g, "");
}

function wrapLabel(value) {
  const words = String(value).split(/\s+/);
  const first = [];
  const second = [];
  for (const word of words) {
    (first.join(" ").length < 14 ? first : second).push(word);
  }
  return [first.join(" "), second.join(" ")];
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

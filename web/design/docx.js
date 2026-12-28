// strumenti-design 2.0.0 · docx.js
// Writes a Word document in the browser with no library: a .docx is a zip of XML files, like the .xlsx.
//
//   word({ ink, soft, line, fill }) -> { writeDocx, toHtml }          a tool's colours: headings, small print, rules, first row
//   writeDocx(blocks, { title, lang }) -> Uint8Array                  toHtml(blocks) -> the same content for the page
//   blocks: { h1 } { h2 } { p } { small } { li } { table: [[cell, ...], ...], widths? }   text may carry **bold**
import { zip } from "./xlsx.js";

const NS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"';
const xml = (s) => String(s ?? "").replace(/[<>&"]/g, (c) => ({ "<": "&lt;", ">": "&gt;", "&": "&amp;", '"': "&quot;" })[c])
  .replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/g, "");
const pieces = (text) => String(text ?? "").split(/(\*\*[^*]+\*\*)/).filter(Boolean)
  .map((s) => (/^\*\*[^*]+\*\*$/.test(s) ? [s.slice(2, -2), true] : [s, false]));
// A figure, its unit or a range of them ("€1,200", "3.4 pts", "12–18%"): it goes to the right of its column.
const isNumber = (s) => /^[−+-]?[€$£]?\s?\d[\d.,\s]*(%|€|pts|punti)?(\s?[–-]\s?[\d.,]+\s?%)?$/.test(String(s).replace(/\*\*/g, "").trim());

const run = ([text, bold]) => String(text).split("\n").map((line, i) =>
  `<w:r>${bold ? "<w:rPr><w:b/></w:rPr>" : ""}${i ? "<w:br/>" : ""}<w:t xml:space="preserve">${xml(line)}</w:t></w:r>`).join("");
const par = (text, style, extra = "") => `<w:p><w:pPr>${style ? `<w:pStyle w:val="${style}"/>` : ""}${extra}</w:pPr>${pieces(text).map(run).join("")}</w:p>`;

function table(rows, share, C) {
  const n = Math.max(...rows.map((r) => r.length)), wide = 9600;
  // each column's share follows its longest text, within limits, so a sentence gets room and a figure does not
  const need = share || Array.from({ length: n }, (_, i) => Math.min(38, Math.max(13, ...rows.map((r) => String(r[i] ?? "").length))));
  const widths = need.map((x) => Math.floor((wide * x) / need.reduce((s, y) => s + y, 0)));
  const edge = (k, c) => `<w:${k} w:val="single" w:sz="4" w:space="0" w:color="${c}"/>`;
  const borders = `<w:tblBorders>${["top", "bottom", "insideH"].map((k) => edge(k, C.line)).join("")}</w:tblBorders>`;
  return `<w:tbl><w:tblPr><w:tblW w:w="${wide}" w:type="dxa"/>${borders}<w:tblLayout w:type="fixed"/><w:tblCellMar><w:top w:w="60" w:type="dxa"/><w:left w:w="80" w:type="dxa"/><w:bottom w:w="60" w:type="dxa"/><w:right w:w="80" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid>${widths.map((w) => `<w:gridCol w:w="${w}"/>`).join("")}</w:tblGrid>${
    rows.map((r, i) => `<w:tr><w:trPr><w:cantSplit/>${i ? "" : "<w:tblHeader/>"}</w:trPr>${widths.map((w, c) => {
      const cell = r[c] ?? "", right = c > 0 && (i ? isNumber(cell) : rows.slice(1).some((x) => isNumber(x[c] ?? "")));
      return `<w:tc><w:tcPr><w:tcW w:w="${w}" w:type="dxa"/>${i ? "" : `<w:shd w:val="clear" w:color="auto" w:fill="${C.fill}"/>`}</w:tcPr>${
        par(i || !cell ? cell : `**${String(cell).replace(/\*\*/g, "")}**`, "Cell", right ? '<w:jc w:val="right"/>' : "")}</w:tc>`;
    }).join("")}</w:tr>`).join("")}</w:tbl>${par("", "Cell")}`;
}

const styles = (C, lang) => `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles ${NS}><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri"/><w:sz w:val="22"/><w:lang w:val="${lang}"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="140" w:line="276" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>
<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>
<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:spacing w:before="0" w:after="200"/><w:outlineLvl w:val="0"/></w:pPr><w:rPr><w:b/><w:color w:val="${C.ink}"/><w:sz w:val="34"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/><w:pPr><w:keepNext/><w:spacing w:before="280" w:after="100"/><w:outlineLvl w:val="1"/></w:pPr><w:rPr><w:b/><w:color w:val="${C.ink}"/><w:sz w:val="26"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Small"><w:name w:val="Small"/><w:basedOn w:val="Normal"/><w:rPr><w:color w:val="${C.soft}"/><w:sz w:val="18"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="Cell"><w:name w:val="Cell"/><w:basedOn w:val="Normal"/><w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr><w:rPr><w:sz w:val="19"/></w:rPr></w:style>
<w:style w:type="paragraph" w:styleId="ListParagraph"><w:name w:val="List Paragraph"/><w:basedOn w:val="Normal"/><w:pPr><w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr><w:spacing w:after="80"/></w:pPr></w:style></w:styles>`;
const NUMBERING = `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:numbering ${NS}><w:abstractNum w:abstractNumId="0"><w:multiLevelType w:val="hybridMultilevel"/><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="•"/><w:lvlJc w:val="left"/><w:pPr><w:ind w:left="425" w:hanging="283"/></w:pPr></w:lvl></w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num></w:numbering>`;

function writeDocx(C, blocks, { title = "", lang = "en-GB" } = {}) {
  const body = blocks.map((b, i) => (b.h1 !== undefined ? par(b.h1, "Heading1") : b.h2 !== undefined ? par(b.h2, "Heading2")
    : b.li !== undefined ? par(b.li, "ListParagraph") : b.small !== undefined ? par(b.small, "Small")
      : b.table ? table(b.table, b.widths, C) : par(b.p ?? "", "", blocks[i + 1]?.table ? "<w:keepNext/>" : ""))).join("");
  const type = "application/vnd.openxmlformats-officedocument.wordprocessingml", rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships";
  return zip([
    ["[Content_Types].xml", `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="${type}.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="${type}.styles+xml"/><Override PartName="/word/numbering.xml" ContentType="${type}.numbering+xml"/><Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/></Types>`],
    ["_rels/.rels", `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="${rel}/officeDocument" Target="word/document.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/></Relationships>`],
    ["docProps/core.xml", `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>${xml(title)}</dc:title><dc:language>${lang}</dc:language></cp:coreProperties>`],
    ["word/_rels/document.xml.rels", `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="${rel}/styles" Target="styles.xml"/><Relationship Id="rId2" Type="${rel}/numbering" Target="numbering.xml"/></Relationships>`],
    ["word/styles.xml", styles(C, lang)],
    ["word/numbering.xml", NUMBERING],
    ["word/document.xml", `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document ${NS}><w:body>${body}<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" w:header="708" w:footer="708" w:gutter="0"/></w:sectPr></w:body></w:document>`],
  ]);
}

function toHtml(blocks) {
  const rich = (s) => pieces(s).map(([t, b]) => (b ? `<b>${xml(t)}</b>` : xml(t))).join("").replace(/\n/g, "<br>");
  return blocks.map((b) => (b.h1 !== undefined ? `<h3>${rich(b.h1)}</h3>` : b.h2 !== undefined ? `<h4>${rich(b.h2)}</h4>`
    : b.li !== undefined ? `<p class="li">${rich(b.li)}</p>` : b.small !== undefined ? `<p class="note">${rich(b.small)}</p>`
      : b.table ? `<div class="s-table-wrap"><table class="s-table">${b.table.map((r, i) => `<tr>${r.map((c, j) =>
        `<${i ? "td" : "th"}${j && (i ? isNumber(c) : b.table.slice(1).some((x) => isNumber(x[j] ?? ""))) ? "" : ' class="l"'}>${rich(c)}</${i ? "td" : "th"}>`).join("")}</tr>`).join("")}</table></div>`
        : `<p>${rich(b.p)}</p>`)).join("");
}

export const word = (colours) => ({ writeDocx: (blocks, how) => writeDocx(colours, blocks, how), toHtml });

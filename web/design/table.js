// strumenti-design 1.2.0 · table.js
// Turns a file the user picked (CSV or Excel) into rows of objects, and matches its columns to the ones a tool
// needs. Everything runs in the page: the file is read with the browser's own File API and never uploaded.
//
//   readTable(file, { fields })           -> { headers, rows, decimalComma, sheet }   fields: the columns a tool looks for
//   parseCsv(text, fields)                -> { headers, rows, decimalComma }
//   matchColumns(headers, fields, saved)  -> { mapping, missing }
//   rememberMapping(key, headers, mapping) / savedMapping(key, headers)

import { readXlsx } from "./xlsx.js";

export const normalise = (s) => String(s ?? "").normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[łŁ]/g, "l").toLowerCase()
  .replace(/[^a-z0-9]+/g, "_").replace(/^_+|_+$/g, "");

// The bytes of a text file as text. Excel saves "CSV" in the computer's own encoding, not in UTF-8: read as UTF-8 the
// accents are lost, and with them the headers and roles that carry one.
export function decodeText(buffer) {
  const b = new Uint8Array(buffer);
  if (b[0] === 0xff && b[1] === 0xfe) return new TextDecoder("utf-16le").decode(b);
  if (b[0] === 0xfe && b[1] === 0xff) return new TextDecoder("utf-16be").decode(b);
  try { return new TextDecoder("utf-8", { fatal: true }).decode(b); } catch { /* not UTF-8 */ }
  const western = new TextDecoder("windows-1252").decode(b);
  // in Polish text read as Western, ą ł ż turn into ¹ ³ ¿ inside words
  return /\p{L}[¹³¿]\p{L}/u.test(western) ? new TextDecoder("windows-1250").decode(b) : western;
}

const filled = (row) => row.some((v) => v !== "" && v !== null && v !== undefined);
const recognised = (row, fields = []) => {
  const names = new Set(row.map(normalise).filter(Boolean));
  return fields.filter((f) => [f.key, ...(f.aliases || [])].some((n) => names.has(normalise(n)))).length;
};

// A title can stand above the columns: the header is the line, among the first thirty, that names the most of them. One
// name alone proves nothing (a cell can say "team" too), so below two the first line stays the header.
function headerLine(rows, fields) {
  let best = 0, most = 0;
  rows.slice(0, 30).forEach((r, i) => { const n = recognised(r, fields); if (n > most && (n > 1 || i === 0)) { best = i; most = n; } });
  return { at: best, recognised: most };
}

// Rows of objects need one name per column: a repeated header becomes "Comment (2)", a nameless column with data in it
// "Column 5". Otherwise the last of two columns with the same name would silently replace the first.
function toTable(all, fields) {
  const rows = all.filter(filled), [head = [], ...body] = rows.slice(headerLine(rows, fields).at);
  const taken = new Set(), width = body.reduce((n, r) => Math.max(n, r.length), head.length);
  const headers = [];
  for (let i = 0; i < width; i++) {
    let name = String(head[i] ?? "").trim();
    if (!name && body.some((r) => filled([r[i]]))) name = `Column ${i + 1}`;
    const base = name;
    for (let n = 2; name && taken.has(name); n++) name = `${base} (${n})`;
    taken.add(name); headers.push(name);
  }
  const clean = (v) => (typeof v === "string" ? v.trim() : v ?? "");
  const named = headers.map((h, i) => [h, i]).filter(([h]) => h);
  return { headers: named.map(([h]) => h), rows: body.map((r) => Object.fromEntries(named.map(([h, i]) => [h, clean(r[i])]))) };
}

// The separator that finds the most known columns in the first lines; when none is known, the first line decides.
function separator(text, fields) {
  const first = text.split(/\r?\n/, 1)[0], count = (c) => first.split(c).length - 1;
  const guess = [",", ";", "\t"].reduce((a, c) => (count(c) > count(a) ? c : a));
  if (!fields?.length) return guess;
  const head = text.split(/\r?\n/, 30).join("\n");
  const found = (c) => Math.max(0, ...records(head, c).map((r) => recognised(r, fields)));
  return [",", ";", "\t"].reduce((a, c) => (found(c) > found(a) ? c : a), guess);
}

export function parseCsv(text, fields) {
  text = text.replace(/^\uFEFF/, "");
  const sep = separator(text, fields), table = toTable(records(text, sep), fields);
  return { ...table, decimalComma: decimalMark(table.rows, sep === ";") };
}

function records(text, sep) {
  const out = [];
  let row = [], field = "", quoted = false;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (quoted) {
      if (ch === '"' && text[i + 1] === '"') { field += '"'; i++; }
      else if (ch === '"') quoted = false;
      else field += ch;
    } else if (ch === '"') quoted = true;
    else if (ch === sep) { row.push(field); field = ""; }
    else if (ch === "\n" || ch === "\r") {
      if (ch === "\r" && text[i + 1] === "\n") i++;
      row.push(field); field = "";
      out.push(row);
      row = [];
    } else field += ch;
  }
  row.push(field);
  out.push(row);
  return out;
}

// Is the decimal mark a comma? Read it from the numbers themselves: a semicolon file can still write 1539.70,
// and a comma file can write "1539,70" in quotes. Only when the numbers do not tell (no decimals at all) does
// the separator decide: semicolon files come from Italian, Polish or German Excel, which use the comma.
export function decimalMark(rows, fallback) {
  let comma = 0, dot = 0;
  for (const r of rows.slice(0, 500)) {
    for (const v of Object.values(r)) {
      const s = String(v).trim().replace(/[\s€$£%]/g, "");
      if (/^-?\d{1,3}(\.\d{3})+,\d+$/.test(s) || /^-?\d+,\d+$/.test(s) && !/^-?\d{1,3}(,\d{3})+$/.test(s)) comma++;
      else if (/^-?\d{1,3}(,\d{3})+\.\d+$/.test(s) || /^-?\d+\.\d+$/.test(s) && !/^-?\d{1,3}(\.\d{3})+$/.test(s)) dot++;
    }
  }
  return comma === dot ? fallback : comma > dot;
}

export async function readTable(file, { fields } = {}) {
  const name = (file.name || "").toLowerCase();
  if (name.endsWith(".xlsx") || name.endsWith(".xlsm")) {
    const sheets = (await readXlsx(await file.arrayBuffer())).map((s) => ({ ...s, rows: s.rows.filter(filled) })).filter((s) => s.rows.length);
    const visible = sheets.filter((s) => s.state === "visible"), pool = visible.length ? visible : sheets;
    if (!pool.length) throw new Error("empty workbook");
    // the sheet that names the most of the tool's columns; when none does, the first with more than one row
    const score = (s) => headerLine(s.rows, fields).recognised;
    const best = pool.reduce((a, s) => (score(s) > score(a) ? s : a));
    const chosen = score(best) ? best : pool.find((s) => s.rows.length > 1) || pool[0];
    const table = toTable(chosen.rows, fields);
    // figures stored as text keep the mark they were typed with; real numbers need no reading
    const typed = table.rows.map((r) => Object.fromEntries(Object.entries(r).filter(([, v]) => typeof v === "string")));
    return { ...table, decimalComma: decimalMark(typed, false), sheet: chosen.name, sheets: sheets.map((s) => s.name) };
  }
  if (name.endsWith(".xls")) throw new Error("old .xls format: save the file as .xlsx or CSV");
  return { ...parseCsv(decodeText(await file.arrayBuffer()), fields), sheet: null, sheets: [] };
}

// fields: [{ key, required, aliases: [...] }]. A header matches a field when its normalised form equals the key or
// one of the aliases. Saved choices win over guesses.
export function matchColumns(headers, fields, saved = {}) {
  const byNorm = new Map(headers.map((h) => [normalise(h), h]));
  const mapping = {};
  for (const f of fields) {
    if (saved[f.key] && headers.includes(saved[f.key])) { mapping[f.key] = saved[f.key]; continue; }
    const hit = [f.key, ...(f.aliases || [])].map(normalise).find((n) => byNorm.has(n));
    if (hit) mapping[f.key] = byNorm.get(hit);
  }
  const missing = fields.filter((f) => f.required && !mapping[f.key]).map((f) => f.key);
  return { mapping, missing };
}

// Renames each row's columns to the tool's own keys; fields left unmapped are simply absent.
export const applyMapping = (rows, mapping) => rows.map((r) =>
  Object.fromEntries(Object.entries(mapping).filter(([, h]) => h).map(([k, h]) => [k, r[h]])));

const storageKey = (key, headers) => `strumenti.colonne.${key}.${normalise([...headers].sort().join("|")).slice(0, 180)}`;
export function savedMapping(key, headers) {
  try { return JSON.parse(localStorage.getItem(storageKey(key, headers)) || "{}"); } catch { return {}; }
}
export function rememberMapping(key, headers, mapping) {
  try { localStorage.setItem(storageKey(key, headers), JSON.stringify(mapping)); } catch { /* private mode: fine */ }
}

export function download(bytes, filename, type) {
  const url = URL.createObjectURL(new Blob([bytes], { type }));
  const a = Object.assign(document.createElement("a"), { href: url, download: filename });
  document.body.append(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

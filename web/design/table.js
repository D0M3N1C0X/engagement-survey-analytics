// strumenti-design 2.0.0 · table.js
// Turns a file the user picked (CSV or Excel) into rows of objects, and matches its columns to the ones a tool
// needs. Everything runs in the page: the file is read with the browser's own File API and never uploaded.
//
//   readTable(file, { fields, loose })            -> { headers, rows, lines, decimalComma, sheet, sheets }
//   parseCsv(text, fields, { loose })             -> { headers, rows, lines, decimalComma }   lines: each row's line in the file
//   matchColumns(headers, fields, saved, { loose }) -> { mapping, missing, ambiguous, recognized }
//   rememberMapping(key, headers, mapping, { device }) / savedMapping(key, headers) / clearMappings()
//
// fields: the columns a tool looks for, [{ key, required, aliases: [...] }].
// A payroll must not be guessed: two columns with one name, two sheets that fit, two columns for one field all stop, and
// the person decides. A survey export repeats "Comment" ten times and that is fine: with loose, repeated names are
// numbered, the first sheet that fits is read, and the alias listed first wins.
// The choices of columns stay in memory; with device they are kept on this device for the next file like this one.

import { readXlsx } from "./xlsx.js";
import { numbers, plain } from "./values.js";

export const normalise = (s) => plain(s).replaceAll(" ", "_");
const has = (v) => String(v ?? "").trim() !== "";
const filled = (row) => row.some(has);

// How many of the tool's columns a line names.
function recognised(row, known) {
  const seen = new Set();
  for (const v of row) for (const key of known.get(normalise(v)) || []) seen.add(key);
  return seen.size;
}
function namesOf(fields = []) {
  const known = new Map();
  for (const f of fields) for (const n of new Set([f.key, ...(f.aliases || [])].map(normalise))) if (n) known.set(n, [...(known.get(n) || []), f.key]);
  return known;
}

// A title can stand above the columns: the header is the line, among the first hundred with something in them, that names
// the most columns, and the widest of those. One name alone proves little (a cell can say "team" too): it counts only
// when the first line is a single cell the tool does not know, as a title is.
function findHeader(rows, known) {
  let best = null, first = null, examined = 0;
  for (let at = 0; at < rows.length && examined < 100; at++) {
    if (!filled(rows[at])) continue;
    examined++;
    const x = { at, recognized: known.size ? recognised(rows[at], known) : 0, width: rows[at].filter((v) => normalise(v)).length };
    first ||= x;
    if (!best || x.recognized > best.recognized || (x.recognized === best.recognized && x.width > best.width)) best = x;
  }
  if (!best) return null;
  return best.recognized > 1 || (first.width < 2 && !first.recognized && best.recognized) ? best : first;
}

// Rows of objects need one name per column: otherwise the last of two columns with the same name silently replaces the first.
function toTable(rows, at, loose) {
  const body = [], width = rows.slice(at).reduce((n, r) => Math.max(n, r.length), 0);
  rows.forEach((r, i) => { if (i > at && filled(r)) body.push([r, i + 1]); });
  const names = [], seen = new Map(), issues = [];
  for (let i = 0; i < width; i++) {
    let name = String(rows[at][i] ?? "").trim();
    if (!normalise(name) && body.some(([r]) => has(r[i]))) {
      if (!loose) issues.push(`blank column header at position ${i + 1} contains data`);
      name ||= `Column ${i + 1}`;
    }
    const key = normalise(name) || name;
    if (key && seen.has(key)) {
      if (!loose) issues.push(`duplicate or ambiguous column headers: "${seen.get(key)}" and "${name}" normalize to the same name`);
      else if (names.includes(name)) { const base = name; for (let n = 2; names.includes(name); n++) name = `${base} (${n})`; }
    } else if (key) seen.set(key, name);
    names.push(name);
  }
  if (issues.length) throw new Error(issues.join("; "));
  const used = names.map((h, i) => [h, i]).filter(([h]) => h), clean = (v) => (typeof v === "string" ? v.trim() : v ?? "");
  return { headers: used.map(([h]) => h), lines: body.map(([, line]) => line), rows: body.map(([r]) => Object.fromEntries(used.map(([h, i]) => [h, clean(r[i])]))) };
}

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

// The separator that finds the most known columns in the first lines; when none is known, the first line decides.
function separator(text, known) {
  const first = text.split(/\r?\n/, 1)[0], count = (c) => first.split(c).length - 1;
  const guess = [",", ";", "\t", "|"].reduce((a, c) => (count(c) > count(a) ? c : a));
  if (!known.size) return guess;
  const head = text.split(/\r?\n/, 30).join("\n");
  const found = (c) => Math.max(0, ...records(head, c).map((r) => recognised(r, known)));
  return [",", ";", "\t", "|"].reduce((a, c) => (found(c) > found(a) ? c : a), guess);
}

export function parseCsv(text, fields, { loose = false } = {}) {
  text = text.replace(/^\uFEFF/, "");
  // Excel's own first line, "sep=;", names the separator and is not a row
  const told = text.match(/^sep=([,;|\t])\r?\n/i), known = namesOf(fields), sep = told ? told[1] : separator(text, known);
  const all = records(told ? text.slice(told[0].length) : text, sep), head = findHeader(all, known);
  if (all.open) throw new Error("a quotation mark is opened and never closed: the rows after it cannot be told apart");
  const table = head ? toTable(all, head.at, loose) : { headers: [], rows: [], lines: [] };
  if (told) table.lines = table.lines.map((n) => n + 1);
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
    } else if (ch === '"' && field.trim() === "") { quoted = true; field = ""; }      // a quote inside a cell (12" monitor) is only a character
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
  return Object.assign(out, { open: quoted });
}

// Is the decimal mark a comma? Read it from the numbers themselves: a semicolon file can still write 1539.70,
// and a comma file can write "1539,70" in quotes. Only when the numbers do not tell (no decimals at all) does
// the separator decide: semicolon files come from Italian, Polish or German Excel, which use the comma.
export function decimalMark(rows, fallback) {
  return numbers(rows.slice(0, 500).flatMap((r) => Object.values(r)), fallback).comma;
}

export async function readTable(file, { sheet, fields, loose = false } = {}) {
  const name = (file.name || "").toLowerCase();
  if (name.endsWith(".xlsx") || name.endsWith(".xlsm")) {
    const sheets = await readXlsx(await file.arrayBuffer()), known = namesOf(fields);
    const { sheet: from, at } = chooseSheet(sheets.map((s) => ({ sheet: s, ...findHeader(s.rows, known) })), { sheet, known, loose });
    const table = toTable(from.rows, at, loose);
    // figures stored as text keep the mark they were typed with; real numbers need no reading
    const typed = table.rows.map((r) => Object.fromEntries(Object.entries(r).filter(([, v]) => typeof v === "string")));
    return { ...table, decimalComma: decimalMark(typed, false), sheet: from.name, sheets: sheets.map((s) => s.name) };
  }
  if (name.endsWith(".xls")) throw new Error("old .xls format: save the file as .xlsx or CSV");
  return { ...parseCsv(decodeText(await file.arrayBuffer()), fields, { loose }), sheet: null, sheets: [] };
}

// The sheet that names the most of the tool's columns. A hidden sheet is never read without saying so.
function chooseSheet(all, { sheet, known, loose }) {
  if (sheet) {
    const x = all.find((c) => c.sheet.name === sheet);
    if (!x) throw new Error(`worksheet "${sheet}" not found`);
    if (x.at === undefined) throw new Error(`worksheet "${sheet}" is empty`);
    return x;
  }
  const full = all.filter((c) => c.at !== undefined), seen = full.filter((c) => c.sheet.state === "visible"), hidden = full.filter((c) => c.sheet.state !== "visible");
  const most = (xs, k) => Math.max(0, ...xs.map((c) => c[k]));
  if (most(hidden, "recognized") > most(seen, "recognized")) throw new Error("the columns this page needs are in a hidden worksheet; unhide it and retry");
  if (!seen.length) throw new Error("empty workbook");
  const rowsFirst = seen.find((c) => c.sheet.rows.length > 1) || seen[0];
  if (!known.size) return rowsFirst;
  const top = most(seen, "recognized"), k = top ? "recognized" : "width", fit = seen.filter((c) => c[k] === most(seen, k));
  if (fit.length === 1) return fit[0];
  if (loose) return top ? fit[0] : rowsFirst;
  const names = fit.map((c) => c.sheet.name).join(", ");
  throw new Error(top ? `multiple worksheets match the file's expected columns: ${names}; keep only the worksheet you want to import and retry`
    : `multiple worksheets have equally plausible headers: ${names}; keep one data worksheet`);
}

// A header matches a field when its normalised form equals the key or one of the aliases. Saved choices win over guesses.
export function matchColumns(headers, fields, saved = {}, { loose = false } = {}) {
  const mapping = {}, ambiguous = {};
  let recognized = 0;
  for (const f of fields) {
    const names = [f.key, ...(f.aliases || [])].map(normalise).filter(Boolean), hits = headers.filter((h) => names.includes(normalise(h)));
    if (hits.length) recognized++;
    if (Object.hasOwn(saved, f.key) && saved[f.key] === "") continue;
    if (saved[f.key] && headers.includes(saved[f.key])) mapping[f.key] = saved[f.key];
    else if (hits.length === 1) mapping[f.key] = hits[0];
    else if (hits.length && loose) mapping[f.key] = hits.reduce((a, h) => (names.indexOf(normalise(h)) < names.indexOf(normalise(a)) ? h : a));
    else if (hits.length) ambiguous[f.key] = hits;
  }
  return { mapping, missing: fields.filter((f) => f.required && !mapping[f.key]).map((f) => f.key), ambiguous, recognized };
}

// Renames each row's columns to the tool's own keys; fields left unmapped are simply absent.
export const applyMapping = (rows, mapping) => rows.map((r) =>
  Object.fromEntries(Object.entries(mapping).filter(([, h]) => h).map(([k, h]) => [k, r[h]])));

const mappings = new Map();
const mappingKey = (key, headers) => `strumenti.colonne.${key}.${normalise([...headers].sort().join("|")).slice(0, 180)}`;
export function savedMapping(key, headers) {
  const k = mappingKey(key, headers);
  if (mappings.has(k)) return mappings.get(k);
  try { return JSON.parse(localStorage.getItem(k) || "{}"); } catch { return {}; }
}
export function rememberMapping(key, headers, mapping, { device = false } = {}) {
  const k = mappingKey(key, headers);
  mappings.set(k, { ...mapping });
  if (device) try { localStorage.setItem(k, JSON.stringify(mapping)); } catch { /* private mode: fine */ }
}
export function clearMappings() { mappings.clear(); }

export function download(bytes, filename, type) {
  const url = URL.createObjectURL(new Blob([bytes], { type }));
  const a = Object.assign(document.createElement("a"), { href: url, download: filename });
  document.body.append(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

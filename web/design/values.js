// strumenti-design 2.0.0 · values.js
// What a cell of a company's file means: figures, dates, women and men, countries. Every tool reads them here, so the
// same file gives the same people and the same pay everywhere.
//
//   numbers(cells, comma) -> read(cell)   a number
//   dates(cells, how)     -> read(cell)   "YYYY-MM-DD"
//   genders(cells)        -> read(cell)   "F" or "M"
//   number(cell, comma), country(cell), plain(text), median(numbers)
//
// Give a reader the whole column, not one cell: 1.234 can be a thousand or little more than one, 03/04/2026 can be March
// or April, M can be mujer or male, and only the other cells tell. A reader answers null for an empty cell and
// undefined for something it cannot read, never a guess; the tool decides what to do with each.

export const plain = (s) => String(s ?? "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[łŁ]/g, "l").replace(/ß/g, "ss")
  .toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();
export const median = (xs) => { const s = [...xs].sort((a, b) => a - b), k = s.length >> 1; return s.length ? (s.length % 2 ? s[k] : (s[k - 1] + s[k]) / 2) : NaN; };

// ---- figures ----------------------------------------------------------------------------------------------------------
// The digits and marks alone, with the sign in front: software also writes (120), 120- and a longer minus. Excel's
// accounting format shows zero as a dash, so a dash alone is an empty cell.
function digits(v) {
  const t = String(v ?? "").replace(/[\s'’€$£%]|zł|PLN|EUR/gi, "").replace(/[−–—]/g, "-").replace(/^\((.+)\)$/, "-$1").replace(/^([^-].*)-$/, "-$1");
  return t === "-" ? "" : t;
}
// What the marks of one figure say: true for a decimal comma, false for a decimal point, null when both readings hold.
function commaIn(t) {
  const m = t.match(/^-?(\d+)([.,])(\d+)$/);
  if (m) return m[3].length === 3 && /^[1-9]\d{0,2}$/.test(m[1]) ? null : m[2] === ",";
  if (/^-?\d{1,3}([.,]\d{3}){2,}$/.test(t) && !(t.includes(",") && t.includes("."))) return t.includes(".");    // 1.234.567
  if (/^-?\d{1,3}(\.\d{3})+,\d+$/.test(t)) return true;
  if (/^-?\d{1,3}(,\d{3})+\.\d+$/.test(t)) return false;
  return null;
}
export function number(v, comma = false) {
  if (typeof v === "number") return Number.isFinite(v) ? v : undefined;
  let t = digits(v);
  if (t === "") return null;
  const power = t.match(/^(.*\d)(e[+-]?\d{1,2})$/i);                       // 4.5E+04, as Excel writes long figures in a CSV
  if (power) { const n = number(power[1], comma); return typeof n === "number" ? Number(n + power[2]) : undefined; }
  const says = commaIn(t) ?? comma;
  t = says ? t.replace(/^(-?\d{1,3})((?:\.\d{3})+)(?=,|$)/, (_, a, b) => a + b.replaceAll(".", "")).replace(",", ".")
    : t.replace(/^(-?\d{1,3})((?:,\d{3})+)(?=\.|$)/, (_, a, b) => a + b.replaceAll(",", ""));
  return /^-?(\d+(\.\d+)?|\.\d+)$/.test(t) ? Number(t) : undefined;
}
// comma: the mark the file uses, for a column whose own cells do not tell. One column can differ from the file: hours
// written 37.5 beside pay written 1.234,56.
export function numbers(cells, comma = false) {
  let yes = 0, no = 0;
  for (const c of cells) if (typeof c === "string") { const says = commaIn(digits(c)); if (says === true) yes++; else if (says === false) no++; }
  const mark = yes === no ? comma : yes > no;
  return Object.assign((v) => number(v, mark), { comma: mark });
}

// ---- dates ------------------------------------------------------------------------------------------------------------
const YMD = /^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})(?!\d)/, DMY = /^(\d{1,2})[-/.](\d{1,2})[-/.](\d{4}|\d{2})(?!\d)/, PACKED = /^((?:19|20)\d\d)(\d\d)(\d\d)$/;
const MONTHS = ["jan gen ene sty", "feb lut fev", "mar", "apr abr kwi avr", "may mag mai maj", "jun giu cze juin", "jul lug lip juil", "aug ago sie aou",
  "sep set wrz", "oct ott okt paz", "nov lis", "dec dic dez gru"].map((m) => m.split(" "));
const monthOf = (word) => MONTHS.findIndex((names) => names.some((n) => word.startsWith(n))) + 1;
const pad = (n) => String(n).padStart(2, "0");

// how.latest: no date can be later than this day, so a birth date of 12/05/62 is in 1962. Otherwise years 00 to 50 are
// this century. The year 9999 is how software writes "no end", and reads as an empty cell.
export function dates(cells, { latest = "" } = {}) {
  const parts = cells.map((v) => String(v ?? "").trim().match(DMY)).filter(Boolean);
  const day = parts.some((p) => +p[1] > 12), month = parts.some((p) => +p[2] > 12), monthFirst = month && !day;
  const make = (y, m, d) => {
    if (y >= 2090 || y === 1) return null;
    const t = new Date(Date.UTC(y, m - 1, d));
    return y >= 1900 && t.getUTCMonth() === m - 1 && t.getUTCDate() === d ? t.toISOString().slice(0, 10) : undefined;
  };
  const short = (text, m, d) => {
    if (text.length === 4) return +text;
    const y = +text + (+text > 50 ? 1900 : 2000);
    return latest && `${y}-${pad(m)}-${pad(d)}` > latest ? y - 100 : y;
  };
  const read = (v) => {
    if (v === null || v === undefined || String(v).trim() === "") return null;
    const s = String(v).trim();
    let p;
    if (/^\d{5}(\.\d+)?$/.test(s)) return +s >= 10000 && +s < 80000 ? new Date((Math.floor(+s) - 25569) * 864e5).toISOString().slice(0, 10) : undefined;   // Excel's day number
    if ((p = s.match(YMD) || s.match(PACKED))) return make(+p[1], +p[2], +p[3]);
    if ((p = s.match(DMY))) { const [d, m] = monthFirst ? [+p[2], +p[1]] : [+p[1], +p[2]]; return make(short(p[3], m, d), m, d); }
    const words = plain(s).replace(/\b(de|del)\b/g, "").replace(/ +/g, " ");
    if ((p = words.match(/^(\d{1,2}) ?([a-z]{3,}) ?(\d{4}|\d{2})\b/))) { const m = monthOf(p[2]); return m ? make(short(p[3], m, +p[1]), m, +p[1]) : undefined; }
    if ((p = words.match(/^([a-z]{3,}) (\d{1,2}) (\d{4})\b/))) { const m = monthOf(p[1]); return m ? make(+p[3], m, +p[2]) : undefined; }
    return undefined;
  };
  // which part came first, for a page that wants to say so: "either" when every date of the column can be read both ways
  return Object.assign(read, { first: !parts.length ? "" : monthFirst ? "month" : day ? "day" : parts.some((p) => p[1] !== p[2]) ? "either" : "" });
}

// ---- women and men ----------------------------------------------------------------------------------------------------
const WOMAN = new Set(("f w k female woman women femmina femminile donna donne kobieta kobiety zenska zenski weiblich frau frauen mujer mujeres femenino femenina "
  + "femme feminin").split(" "));
const MAN = new Set(("m male man men maschio maschile uomo uomini mezczyzna mezczyzni meski mannlich mann manner herr hombre hombres varon masculino homme masculin").split(" "));
// A letter means what the letters beside it let it mean: M is a woman beside H (mujer, hombre) and a man beside F; D is
// a woman beside U (donna, uomo) and neither in German files, where it stands for divers. H and U alone are men.
export function genders(cells) {
  const codes = new Set(cells.map(plain).filter(Boolean)), has = (c) => codes.has(c);
  const own = has("h") && !has("f") ? { m: "F", h: "M" } : has("d") && has("u") ? { d: "F", u: "M" } : { h: "M", u: "M" };
  const read = (v) => { const p = plain(v); return p === "" ? null : own[p] ?? (WOMAN.has(p) ? "F" : MAN.has(p) ? "M" : undefined); };
  const seen = new Set([...codes].map(read));
  return Object.assign(read, { both: seen.has("F") && seen.has("M") });
}

// ---- countries --------------------------------------------------------------------------------------------------------
const NAMES = {
  AT: "aut, austria, osterreich", BE: "bel, belgium, belgio, belgica, belgien, belgia, belgique", BG: "bgr, bulgaria, bulgarien",
  CH: "che, switzerland, svizzera, suiza, schweiz, szwajcaria, suisse", CY: "cyp, cyprus, cipro, chipre, zypern, cypr",
  CZ: "cze, czechia, czech republic, repubblica ceca, cechia, republica checa, chequia, tschechien, czechy",
  DE: "deu, ger, germany, germania, alemania, deutschland, niemcy, allemagne", DK: "dnk, denmark, danimarca, dinamarca, danemark, dania",
  EE: "est, estonia, estland", ES: "esp, spain, spagna, espana, spanien, hiszpania, espagne", FI: "fin, finland, finlandia, finnland",
  FR: "fra, france, francia, frankreich, francja", GB: "gbr, uk, united kingdom, great britain, regno unito, reino unido, vereinigtes konigreich, grossbritannien, wielka brytania",
  GR: "grc, el, greece, grecia, griechenland, grecja", HR: "hrv, croatia, croazia, croacia, kroatien, chorwacja", HU: "hun, hungary, ungheria, hungria, ungarn, wegry",
  IE: "irl, ireland, irlanda, irland, irlandia", IT: "ita, italy, italia, italien, wlochy, italie", LT: "ltu, lithuania, lituania, litauen, litwa",
  LU: "lux, luxembourg, lussemburgo, luxemburgo, luxemburg, luksemburg", LV: "lva, latvia, lettonia, letonia, lettland, lotwa", MT: "mlt, malta",
  NL: "nld, netherlands, the netherlands, holland, olanda, paesi bassi, paises bajos, holanda, niederlande, holandia", NO: "nor, norway, norvegia, noruega, norwegen, norwegia",
  PL: "pol, poland, polonia, polen, polska, pologne", PT: "prt, portugal, portogallo, portugalia", RO: "rou, romania, rumania, rumanien, rumunia",
  SE: "swe, sweden, svezia, suecia, schweden, szwecja", SI: "svn, slovenia, eslovenia, slowenien, slowenia", SK: "svk, slovakia, slovacchia, eslovaquia, slowakei, slowacja",
};
const CODE = new Map(Object.entries(NAMES).flatMap(([code, names]) => [code.toLowerCase(), ...names.split(", ")].map((n) => [n, code])));
// "Italia", "ITA", "it", "Italy (HQ)" and "IT - Milano" are all IT. A name it does not know comes back as it was written.
export function country(v) {
  const s = String(v ?? "").trim(), p = plain(s), first = p.split(" ")[0];
  return CODE.get(p) || (/^[a-z]{2}$/.test(p) ? p.toUpperCase() : first.length > 2 || /^[A-Z]{2}\b/.test(s) ? CODE.get(first) : "") || s;
}

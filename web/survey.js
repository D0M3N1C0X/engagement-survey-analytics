// From the company's own files to the rows the engine reads: which columns are questions, how their answers are written,
// what each question is about. Everything it guesses is shown on the page and can be changed there.
import { normalise } from "./design/table.js";
import { plain, themesOf } from "./comments.js";

// Five-point answers written out in words, in the five languages, from 1 to 5. Compared without accents or punctuation.
const LABELS = [
  ["strongly disagree", "completely disagree", "totally disagree", "very dissatisfied", "per niente d accordo", "per nulla d accordo", "completamente in disaccordo", "totalmente in disaccordo", "fortemente in disaccordo", "del tutto in disaccordo", "molto insoddisfatto", "zdecydowanie nie", "zdecydowanie sie nie zgadzam", "zdecydowanie nie zgadzam sie", "stimme uberhaupt nicht zu", "stimme gar nicht zu", "trifft uberhaupt nicht zu", "trifft gar nicht zu", "totalmente en desacuerdo", "muy en desacuerdo", "completamente en desacuerdo"],
  ["disagree", "somewhat disagree", "dissatisfied", "in disaccordo", "poco d accordo", "non d accordo", "insoddisfatto", "raczej nie", "nie zgadzam sie", "raczej sie nie zgadzam", "raczej nie zgadzam sie", "stimme nicht zu", "stimme eher nicht zu", "trifft nicht zu", "trifft eher nicht zu", "en desacuerdo", "algo en desacuerdo"],
  ["neutral", "neither agree nor disagree", "neither agree or disagree", "undecided", "neutro", "neutrale", "ne d accordo ne in disaccordo", "ne in accordo ne in disaccordo", "indifferente", "ani tak ani nie", "nie mam zdania", "trudno powiedziec", "ani sie zgadzam ani nie zgadzam", "weder noch", "teils teils", "unentschieden", "ni de acuerdo ni en desacuerdo", "indiferente"],
  ["agree", "somewhat agree", "satisfied", "d accordo", "abbastanza d accordo", "soddisfatto", "raczej tak", "zgadzam sie", "raczej sie zgadzam", "raczej zgadzam sie", "stimme zu", "stimme eher zu", "trifft zu", "trifft eher zu", "de acuerdo", "algo de acuerdo", "bastante de acuerdo"],
  ["strongly agree", "completely agree", "totally agree", "very satisfied", "molto d accordo", "completamente d accordo", "totalmente d accordo", "fortemente d accordo", "del tutto d accordo", "pienamente d accordo", "molto soddisfatto", "zdecydowanie tak", "zdecydowanie sie zgadzam", "zdecydowanie zgadzam sie", "stimme voll zu", "stimme voll und ganz zu", "stimme vollig zu", "trifft voll zu", "trifft voll und ganz zu", "totalmente de acuerdo", "muy de acuerdo", "completamente de acuerdo"],
];
const WORDS = new Map(LABELS.flatMap((l, i) => l.map((w) => [w, i + 1])));
const SKIP = new Set(["", "n a", "na", "nd", "n d", "none", "null", "non so", "don t know", "not applicable", "non applicabile", "nie wiem", "nie dotyczy", "weiss nicht", "keine angabe", "k a", "no se", "no aplica"]);

// 1 to 5, null for no answer, undefined for something that is not an answer on this scale.
export function readAnswer(v) {
  const s = String(v ?? "").trim(), w = plain(s);
  if (/^[1-5](\.0+|,0+)?$/.test(s)) return +s[0];
  if (SKIP.has(w)) return null;
  return WORDS.get(w) ?? WORDS.get(w.replace(/^[1-5] /, "")) ?? WORDS.get(w.replace(/ [1-5]$/, ""));
}
const number = (v) => { const s = String(v ?? "").trim().replace(",", "."); return s !== "" && Number.isFinite(+s) ? +s : null; };
export const truthy = (v) => /^(1|1\.0|yes|y|true|si|sì|vero|x|tak|ja|wahr|sí|completed|complete|completato)$/i.test(String(v ?? "").trim());

export const FIELDS = [
  { key: "team_id", aliases: ["team", "team name", "group", "gruppo", "squadra", "unit", "unita", "ufficio", "zespol", "equipo", "abteilung", "business unit", "orgunit"] },
  { key: "department", aliases: ["reparto", "dept", "dipartimento", "funzione", "dzial", "bereich", "departamento", "area"] },
  { key: "country", aliases: ["paese", "kraj", "land", "pais", "sede", "site", "location"] },
  { key: "response_id", aliases: ["id", "respondent id", "respondent", "employee id", "matricola", "id risposta", "id odpowiedzi", "id respuesta", "token", "codice"] },
  { key: "responded", aliases: ["risposto", "ha risposto", "response", "answered", "completed", "status", "stato", "odpowiedzial", "beantwortet", "respondio"] },
  { key: "enps", aliases: ["nps", "e nps", "employee net promoter score"] },
  { key: "submitted_date", aliases: ["timestamp", "informazioni cronologiche", "date", "data", "sygnatura czasowa", "zeitstempel", "marca temporal"] },
];
export const COMMENT_FIELDS = [
  { key: "comment_text", required: true, aliases: ["comment", "comments", "commento", "commenti", "testo", "text", "answer", "risposta", "verbatim", "komentarz", "kommentar", "comentario", "open answer", "risposta aperta"] },
  { key: "response_id", aliases: ["id", "respondent id", "respondent", "employee id", "id risposta", "person", "persona"] },
  { key: "question", aliases: ["domanda", "pytanie", "frage", "pregunta"] },
];
export const PLAN_FIELDS = [
  { key: "team_id", required: true, aliases: ["team", "team name", "group", "gruppo", "reparto", "zespol", "equipo"] },
  { key: "action", required: true, aliases: ["started", "plan", "avviato", "piano", "iniziato", "status", "stato"] },
  { key: "eligible", aliases: ["idoneo", "candidato", "ammesso"] },
  { key: "plan_name", aliases: ["nome piano", "name", "nome"] },
  { key: "dimension", aliases: ["dimensione", "tema", "topic"] },
];
export const QUESTION_FIELDS = [
  { key: "item_id", required: true, aliases: ["item", "id", "question id", "codice", "code", "domanda", "question"] },
  { key: "dimension", required: true, aliases: ["dimensione", "category", "categoria", "tema", "topic", "wymiar", "dimension name"] },
  { key: "wording", aliases: ["testo", "text", "question text", "domanda testo", "label"] },
  { key: "reverse", aliases: ["reversed", "negative", "inversa", "invertita"] },
];

const RECOMMEND = /enps|\bnps\b|recommend|consigli|raccomand|polec|empfehl|recomend/i;
const ENGAGED = /engag|coinvolg|outcome|proud|orgogli|stolz|dumn|orgullos|recommend|consigli|raccomand|polec|empfehl|recomend|motivat|motywuj|motivier/i;
const LEVEL = /\b(level|grade|livello|inquadramento|floor|piano|age|eta|tenure|anzianita|size|stufe|poziom|nivel)\b/;

// What each column of an answer file holds: { questions, wide, enps, unread: { question: n } }.
export function readColumns({ headers, rows }, roles = {}) {
  const taken = new Set(Object.values(roles).filter(Boolean)), out = { questions: [], wide: [], enps: roles.enps || "", unread: {} };
  for (const h of headers) {
    if (taken.has(h)) continue;
    let read = 0, blank = 0, wide = 0, other = 0;
    const seen = new Set();
    for (const r of rows) {
      const a = readAnswer(r[h]), n = number(r[h]);
      if (a === null) blank++;
      else if (a !== undefined) { read++; seen.add(a); }
      else if (n !== null && Number.isInteger(n) && n >= 0 && n <= 10) wide++;
      else other++;
    }
    const filled = read + wide + other;
    if (!filled || other > filled * 0.1) continue;
    if (wide > filled * 0.02 && (read + wide) / filled > 0.9) {                  // a 0-10 column: the eNPS, or a scale not read here
      const max = rows.reduce((m, r) => Math.max(m, number(r[h]) ?? 0), 0);
      if (!out.enps && RECOMMEND.test(h)) out.enps = h; else if (max > 5) out.wide.push(h);
      continue;
    }
    if (seen.size < 2 || (LEVEL.test(plain(h)) && plain(h).split(" ").length < 4)) continue;
    out.questions.push(h);
    if (other + wide) out.unread[h] = other + wide;
  }
  return out;
}

const prefix = (h) => (String(h).match(/^([A-Za-z]{2,})[_\s.-]?\d+$/) || [])[1] || null;
// { question: { dim, wording, turned, use } }: from the questionnaire when there is one, then from names like mgr_01, then from
// the words of the question itself.
export function describe(questions, questionnaire, lexicon, themeName, engagement) {
  const known = new Map((questionnaire || []).map((r) => [normalise(r.item_id), r]));
  const out = {};
  for (const q of questions) {
    const k = known.get(normalise(q));
    let dim = k?.dimension ? String(k.dimension).trim() : prefix(q);
    if (!dim) { const th = themesOf(q, null, lexicon)[0]; dim = ENGAGED.test(q) ? engagement : th ? themeName(th) : q; }
    out[q] = { dim, wording: k?.wording ? String(k.wording).trim() : "", turned: k ? truthy(k.reverse) : false, use: true };
  }
  return out;
}
export const guessOutcome = (dims) => dims.find((d) => ENGAGED.test(d) || /^eng$/i.test(d)) || "";

// The rows the engine reads. A row with no answer at all counts as invited and silent.
// alias: the name each question has in this file, when it is not the same.
export function toRows(file, roles, items, alias = {}) {
  const used = Object.entries(items).filter(([, i]) => i.use && i.dim);
  return file.rows.map((r) => {
    const answers = {};
    let any = false;
    for (const [q, i] of used) { const a = readAnswer(r[alias[q] ?? q]); answers[q] = a == null ? null : i.turned ? 6 - a : a; any ||= a != null; }
    const e = roles.enps ? number(r[roles.enps]) : null, enps = e !== null && Number.isInteger(e) && e >= 0 && e <= 10 ? e : null;
    return { group: String(r[roles.team] ?? "").trim() || "—", responded: any || enps != null, enps, items: answers, source: r };
  });
}
// [[dimension, [questions]], ...] in the order of the file.
export function dimensions(items, among) {
  const out = new Map();
  for (const [q, i] of Object.entries(items)) if (i.use && i.dim && (!among || among.has(q))) { if (!out.has(i.dim)) out.set(i.dim, []); out.get(i.dim).push(q); }
  return [...out];
}
// Columns the results can be split by: few values, not a question, not an identifier.
export function splits(file, roles, items, team) {
  return file.headers.filter((h) => {
    if (h === team || h === roles.enps || h === roles.responded || h in items) return false;
    const seen = new Set(file.rows.map((r) => String(r[h] ?? "").trim()).filter(Boolean));
    return seen.size >= 2 && seen.size <= 40 && seen.size < file.rows.length / 5;
  });
}
// The plans of a table: one per plan name, { name, dimension, role: { team: "plan" | "waiting" } }.
export function readPlans(rows, fallback) {
  const plans = new Map();
  for (const r of rows) {
    const team = String(r.team_id ?? "").trim(), word = plain(r.action ?? "");
    if (!team) continue;
    const on = truthy(r.action) || /^(plan|piano|started|avviato|in corso|iniziato|done|fatto)/.test(word);
    const waits = /^(wait|attesa|in attesa|dopo|later)/.test(word) || (!on && (r.eligible === undefined || truthy(r.eligible)));
    if (!on && !waits) continue;
    const name = String(r.plan_name ?? "").trim() || fallback;
    if (!plans.has(name)) plans.set(name, { name, dimension: String(r.dimension ?? "").trim(), role: {} });
    plans.get(name).role[team] = on ? "plan" : "waiting";
  }
  return [...plans.values()];
}
// Where each question of one survey sits in another: { question: column }.
export function sameQuestions(items, headers) {
  const by = new Map(headers.map((h) => [normalise(h), h]));
  return Object.fromEntries(Object.keys(items).filter((q) => by.has(normalise(q))).map((q) => [q, by.get(normalise(q))]));
}

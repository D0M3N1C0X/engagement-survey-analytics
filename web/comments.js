// Themes and tone of open comments in five languages, the same as src/comment_themes.py (tests/js/check_comments.mjs).
// Word lists, no model: lexicon.json is compiled from data/comments/lexicon.txt, where anyone can read and argue with it.
export const THEMES = ["workload", "manager", "career", "recognition", "pay", "leadership", "tools", "hybrid", "inclusion", "onboarding"];
const WINDOW = 3, BARE = 0.5, CUT = 0.2;

export const plain = (text) => (String(text).toLowerCase().replace(/ł/g, "l").replace(/ß/g, "ss").normalize("NFD").replace(/\p{M}/gu, "").match(/[a-z0-9]+/g) || []).join(" ");
// A word typed by the user, in the lists' own form: "parcheggi*" matches any ending.
export const entry = (word) => { const w = word.trim(); return (w.startsWith("*") ? "" : " ") + plain(w.replace(/\*/g, "")) + (w.endsWith("*") ? "" : " "); };

export function language(text, lexicon) {
  const count = new Map();
  for (const w of plain(text).split(" ")) count.set(w, (count.get(w) || 0) + 1);
  const score = Object.entries(lexicon).map(([l, x]) => [l, x.function.reduce((s, w) => s + (count.get(w.trim()) || 0), 0)]);
  const best = Math.max(...score.map(([, n]) => n)), top = score.filter(([, n]) => n === best);
  return best && top.length === 1 ? top[0][0] : null;
}
export function themesOf(text, lang, lexicon, own = []) {
  const padded = ` ${plain(text)} `, lists = lang ? [lexicon[lang]] : Object.values(lexicon);
  const found = THEMES.filter((t) => lists.some((x) => x.themes[t].some((e) => padded.includes(e))));
  return [...found, ...own.filter((o) => o.words.some((w) => plain(w) && padded.includes(entry(w)))).map((o) => o.name)];
}
export function toneOf(text, lang, lexicon) {
  if (!lang) return "mixed";
  const words = lexicon[lang], tokens = plain(text).split(" "), marks = new Map();
  for (const [polarity, name] of [[1, "positive"], [-1, "negative"]]) tokens.forEach((_, i) => {
    const tail = ` ${tokens.slice(i, i + 4).join(" ")} `;
    if (!marks.has(i) && words[name].some((e) => tail.startsWith(e))) marks.set(i, polarity);
  });
  const negators = new Set(tokens.map((_, i) => i).filter((i) => words.negators.some((e) => ` ${tokens[i]} `.startsWith(e))));
  const used = new Set();
  let plus = 0, minus = 0;
  for (const [i, polarity] of marks) {
    const near = [i - 3, i - 2, i - 1].slice(3 - WINDOW).filter((j) => negators.has(j));
    near.forEach((j) => used.add(j));
    if ((near.length ? -polarity : polarity) > 0) plus++; else minus++;
  }
  for (const j of negators) if (!used.has(j) && !marks.has(j)) minus += BARE;
  const score = plus + minus ? (plus - minus) / (plus + minus) : 0;
  return score > CUT ? "positive" : score < -CUT ? "negative" : "mixed";
}
export function readComments(texts, lexicon, own = []) {
  const langs = texts.map((t) => language(t, lexicon)), count = {};
  for (const l of langs) if (l) count[l] = (count[l] || 0) + 1;
  const usual = Object.keys(count).sort((a, b) => count[b] - count[a] || (a < b ? -1 : 1))[0] ?? null;
  return texts.map((t, i) => { const lang = langs[i] || usual; return { language: lang, themes: themesOf(t, lang, lexicon, own), tone: toneOf(t, lang, lexicon) }; });
}

// Names, addresses and numbers out before anyone reads a comment aloud. It catches the obvious ones only.
export function redact(text) {
  return String(text).replace(/[\w.-]+@[\w.-]+/g, "[…]").replace(/\+?\d[\d\s().-]{6,}\d/g, "[…]")
    .replace(/(?<!\p{L})(Mr|Mrs|Ms|Dr|Sig|Sig\.ra|Sigra|Dott|Dott\.ssa|Ing|Pan|Pani|Herr|Herrn|Frau|Sr|Sra|Don|Doña)(\.?\s+)\p{Lu}\p{Ll}+/gu, "$1$2[…]");
}

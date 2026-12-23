// Section 4: what people wrote, by theme and tone, in five languages. A theme raised by fewer than five people is not shown.
import { THEMES, redact } from "../comments.js";

let theme = "", question = "", untagged = false;
export const nameOf = (A, k) => (THEMES.includes(k) ? A.t(`th_${k}`) : k);

export function summary(A, only = "") {
  const all = A.talk().filter((c) => !only || c.question === only), people = new Set(all.map((c) => c.who)), rows = [], hidden = [];
  for (const k of [...THEMES, ...A.S.words.map((w) => w.name)]) {
    const mine = all.filter((c) => c.themes.includes(k)), who = new Set(mine.map((c) => c.who));
    if (!mine.length) continue;
    if (who.size < A.MIN) { hidden.push(k); continue; }
    const tone = (x) => mine.filter((c) => c.tone === x).length;
    rows.push({ key: k, people: who.size, share: who.size / people.size, comments: mine.length, negative: tone("negative"), mixed: tone("mixed"), positive: tone("positive") });
  }
  const langs = Object.entries(all.reduce((m, c) => { if (c.language) m[c.language] = (m[c.language] || 0) + 1; return m; }, {})).sort((a, b) => b[1] - a[1]);
  return { all, people: people.size, rows: rows.sort((a, b) => b.people - a.people), hidden, langs, none: all.filter((c) => !c.themes.length) };
}
export function render(A) {
  const { t, esc, $, S } = A, box = $("view-comments");
  if (!A.talk()) {
    box.innerHTML = `<h1 class="view-title">${esc(t("coTitle"))}</h1><div class="s-card empty"><p>${esc(t("coEmpty"))}</p><button type="button" class="s-btn" data-go="data">${esc(t("toData"))}</button></div>`;
    return;
  }
  const questions = [...new Set(A.talk().map((c) => c.question))].filter(Boolean);
  if (question && !questions.includes(question)) question = "";
  const s = summary(A, question), max = Math.max(...s.rows.map((r) => r.share), 0.01), few = s.people < A.MIN;
  if (!s.rows.some((r) => r.key === theme)) theme = "";
  const picked = untagged ? s.none : s.all.filter((c) => c.themes.includes(theme)), step = Math.max(1, Math.floor(picked.length / 8)), quotes = picked.filter((_, i) => i % step === 0).slice(0, 8);
  const enough = new Set(picked.map((c) => c.who)).size >= A.MIN;
  box.innerHTML = `<h1 class="view-title">${esc(t("coTitle"))}</h1>
  <div class="s-kpis"><div class="s-kpi is-lead"><div class="k">${esc(t("coCount"))}</div><div class="v">${A.n(s.all.length)}</div><small>${esc(t("coPeople", { n: A.n(s.people) }))}</small></div>
    <div class="s-kpi"><div class="k">${esc(t("coLangs"))}</div><div class="v">${A.n(s.langs.length)}</div><small>${esc(s.langs.map(([l, n]) => `${t(`lang_${l}`)} ${A.n(n)}`).join(", "))}</small></div>
    <div class="s-kpi"><div class="k">${esc(t("coNone"))}</div><div class="v">${A.pct(s.none.length / (s.all.length || 1))}</div><small>${esc(t("coNoneSub"))}</small></div></div>
  <div class="s-card"><h2>${esc(t("coThemes"))}</h2><p class="s-sub">${esc(t("coThemesSub"))}</p>
    ${questions.length > 1 ? `<div class="s-field" style="max-width:320px"><label for="co-q">${esc(t("rQuestion"))}</label><select id="co-q"><option value="">${esc(t("allQ"))}</option>${questions.map((q) => `<option value="${esc(q)}" ${q === question ? "selected" : ""}>${esc(q.replace(/_/g, " "))}</option>`).join("")}</select></div>` : ""}
    <div class="legend"><span><i class="t-negative"></i>${esc(t("negative"))}</span><span><i class="t-mixed"></i>${esc(t("mixed"))}</span><span><i class="t-positive"></i>${esc(t("positive"))}</span></div>
    ${few ? `<p class="warn">${esc(t("coFew", { m: A.MIN }))}</p>` : `<div class="themes">${s.rows.map((r) => `<button type="button" data-theme="${esc(r.key)}" aria-pressed="${r.key === theme}" data-tip="${esc(`${nameOf(A, r.key)}\n${t("coPeople", { n: A.n(r.people) })}\n${t("negative")}: ${r.negative}\n${t("mixed")}: ${r.mixed}\n${t("positive")}: ${r.positive}`)}"><span>${esc(nameOf(A, r.key))}</span><span class="track" style="width:${(100 * r.share / max).toFixed(1)}%">${["negative", "mixed", "positive"].map((k) => (r[k] ? `<i class="t-${k}" style="flex:${r[k]}"></i>` : "")).join("")}</span><b>${A.pct(r.share)}</b></button>`).join("")}</div>`}
    ${s.hidden.length ? `<p class="note">${esc(t("coHidden", { m: A.MIN, d: s.hidden.map((k) => nameOf(A, k)).join(", ") }))}</p>` : ""}
    <details class="more"><summary>${esc(t("asTable"))}</summary><div class="s-table-wrap"><table class="s-table"><tr><th class="l">${esc(t("theme"))}</th><th>${esc(t("people"))}</th><th>${esc(t("coCount"))}</th><th>${esc(t("negative"))}</th><th>${esc(t("mixed"))}</th><th>${esc(t("positive"))}</th></tr>${s.rows.map((r) => `<tr><td class="l">${esc(nameOf(A, r.key))}</td><td>${A.n(r.people)}</td><td>${A.n(r.comments)}</td><td>${A.n(r.negative)}</td><td>${A.n(r.mixed)}</td><td>${A.n(r.positive)}</td></tr>`).join("")}</table></div></details>
    <p class="note">${esc(t("coMethod"))}</p></div>
  <div class="s-card" id="co-read"><h2>${esc(theme || untagged ? t("coRead", { d: untagged ? t("coNone") : nameOf(A, theme) }) : t("coReadAny"))}</h2><p class="s-sub">${esc(t("coReadSub"))}</p>
    <div class="s-actions" style="margin-top:0"><button type="button" class="s-btn is-small" id="co-none" aria-pressed="${untagged}" ${s.none.length ? "" : "disabled"}>${esc(t("coReadNone", { n: A.n(s.none.length) }))}</button></div>
    ${theme || untagged ? (enough ? `<ul class="quotes">${quotes.map((c) => `<li>${esc(redact(c.text))}<small>${esc([c.language ? t(`lang_${c.language}`) : "", t(c.tone)].filter(Boolean).join(" · "))}</small></li>`).join("")}</ul>` : `<p class="warn">${esc(t("coFew", { m: A.MIN }))}</p>`) : ""}</div>
  <div class="s-card no-print"><h2>${esc(t("coOwn"))}</h2><p class="s-sub">${esc(t("coOwnSub"))}</p>
    ${S.words.length ? `<ul class="checks">${S.words.map((w, i) => `<li><span class="s-pill is-ok">${esc(w.name)}</span><p>${esc(w.words.join(", "))} <button type="button" class="s-btn is-link" data-drop="${i}">${esc(t("remove"))}</button></p></li>`).join("")}</ul>` : ""}
    <form class="row" id="co-form"><div class="s-field"><label for="co-name">${esc(t("coName"))}</label><input id="co-name" required maxlength="40" placeholder="${esc(t("coNamePh"))}"></div><div class="s-field" style="flex:1 1 320px"><label for="co-words">${esc(t("coWords"))}</label><input id="co-words" required placeholder="${esc(t("coWordsPh"))}"></div><button type="submit" class="s-btn">${esc(t("add"))}</button></form></div>`;
  $("co-q")?.addEventListener("change", (e) => { question = e.target.value; render(A); $("co-q").focus(); });
  box.querySelectorAll("[data-theme]").forEach((b) => b.addEventListener("click", () => { theme = b.dataset.theme; untagged = false; render(A); $("co-read").scrollIntoView({ block: "nearest", behavior: "smooth" }); }));
  $("co-none").addEventListener("click", () => { untagged = !untagged; theme = ""; render(A); $("co-none").focus(); });
  box.querySelectorAll("[data-drop]").forEach((b) => b.addEventListener("click", () => { S.words.splice(+b.dataset.drop, 1); A.changed(); render(A); }));
  $("co-form").addEventListener("submit", (e) => {
    e.preventDefault();
    const name = $("co-name").value.trim(), words = $("co-words").value.split(/[,;]/).map((w) => w.trim()).filter((w) => w.replace(/\*/g, "").length > 2);
    if (!name || !words.length || THEMES.includes(name) || S.words.some((w) => w.name === name)) return A.fail(t("coBad"));
    A.fail(""); S.words.push({ name, words }); A.changed(); render(A);
  });
}

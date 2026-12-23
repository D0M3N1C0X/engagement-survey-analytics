// Section 3: team by team, or by any other column of the file, never below five answers.
import { standing } from "../followup.js";
import { splits } from "../survey.js";

let by = "", sort = "engagement", find = "", open = "", many = false;
// Colour for a score against the company's: orange below, blue above, nothing near it.
const shade = (gap) => { const k = Math.min(1, Math.abs(gap) / 0.35); return k < 0.12 ? "" : `--c:color-mix(in srgb, var(--${gap > 0 ? "main" : "other"}) ${Math.round(10 + k * 45)}%, var(--surface))`; };

export function sheet(A, team, split = "") {
  const rows = standing(A.rows(split), team, A.named()), w = A.res().drivers?.weights || {}, dims = rows.filter((r) => r.measure !== "engagement");
  const first = [...dims].sort((a, b) => (w[b.measure] ?? 1) * (Math.max(0, -b.gap) + 0.15 * (1 - b.score)) - (w[a.measure] ?? 1) * (Math.max(0, -a.gap) + 0.15 * (1 - a.score))).slice(0, 2);
  return { rows, keep: dims.filter((r) => r.stands === "above").sort((a, b) => b.gap - a.gap).slice(0, 2), first };
}
export function render(A) {
  const { t, esc, $, S } = A, options = splits(S.now, S.roles.now, S.items, S.roles.now.team);
  if (by && !options.includes(by)) by = "";
  if (!S.roles.now.team && !by) by = options[0] || "";
  const r = A.res(by), names = A.named().map(([d]) => d), company = A.res();
  if (!names.includes(sort)) sort = "engagement";
  const total = (n) => (n === "engagement" ? company.engagement.score : company.dimensions.find((d) => d.dimension === n)?.score);
  const shown = r.groups.filter((g) => g.respondents != null && g.group.toLowerCase().includes(find.toLowerCase())).sort((a, b) => (a[sort] ?? 2) - (b[sort] ?? 2)), hidden = r.groups.filter((g) => g.respondents == null).length;
  if (!r.groups.some((g) => g.group === open && g.respondents != null)) open = "";
  const list = many ? shown : shown.slice(0, 25), cell = (g, n) => { const v = g[n]; return `<td class="h"><span style="${v == null ? "" : shade(v - total(n))}">${A.pct(v)}</span></td>`; };
  $("view-teams").innerHTML = `<h1 class="view-title">${esc(t("teTitle"))}</h1>
  ${open ? card(A) : ""}
  <div class="s-card"><p class="s-sub">${esc(t("teSub"))}</p>
    <div class="row"><div class="s-field"><label for="te-by">${esc(t("teBy"))}</label><select id="te-by">${S.roles.now.team ? `<option value="">${esc(S.roles.now.team)}</option>` : ""}${options.map((o) => `<option ${o === by ? "selected" : ""}>${esc(o)}</option>`).join("")}</select></div>
      <div class="s-field"><label for="te-sort">${esc(t("teSort"))}</label><select id="te-sort">${names.map((n) => `<option value="${esc(n)}" ${n === sort ? "selected" : ""}>${esc(A.dim(n))}</option>`).join("")}</select></div>
      <div class="s-field"><label for="te-find">${esc(t("teFind"))}</label><input id="te-find" type="search" value="${esc(find)}"></div></div>
    <div class="legend"><span><i style="background:color-mix(in srgb, var(--other) 45%, var(--surface))"></i>${esc(t("teBelow"))}</span><span><i style="background:color-mix(in srgb, var(--main) 45%, var(--surface))"></i>${esc(t("teAbove"))}</span></div>
    <div class="s-table-wrap"><table class="s-table heat"><tr><th class="l sticky">${esc(by || S.roles.now.team || "")}</th><th>${esc(t("people"))}</th>${names.map((n) => `<th style="text-align:center">${esc(A.dim(n))}</th>`).join("")}</tr>
      <tr class="all"><td class="l sticky">${esc(t("company"))}</td><td>${A.n(company.respondents)}</td>${names.map((n) => `<td class="h">${A.pct(total(n))}</td>`).join("")}</tr>
      ${list.map((g) => `<tr data-team="${esc(g.group)}"><td class="l sticky"><button type="button" class="open">${esc(g.group)}</button></td><td>${A.n(g.respondents)}</td>${names.map((n) => cell(g, n)).join("")}</tr>`).join("") || `<tr><td class="l" colspan="${names.length + 2}">${esc(t("nobody"))}</td></tr>`}</table></div>
    <p class="note">${esc(t("teShown", { a: A.n(list.length), b: A.n(shown.length) }))} ${hidden ? esc(t(hidden === 1 ? "teHidden1" : "teHidden", { n: A.n(hidden), m: A.MIN })) : ""}</p>
    ${shown.length > list.length ? `<div class="s-actions"><button type="button" class="s-btn is-small" id="te-all">${esc(t("showAll", { n: A.n(shown.length) }))}</button></div>` : ""}</div>`;
  $("te-by").addEventListener("change", (e) => { by = e.target.value; open = ""; many = false; render(A); $("te-by").focus(); });
  $("te-sort").addEventListener("change", (e) => { sort = e.target.value; render(A); $("te-sort").focus(); });
  $("te-find").addEventListener("input", (e) => { find = e.target.value; const at = e.target.selectionStart; render(A); $("te-find").focus(); try { $("te-find").setSelectionRange(at, at); } catch { /* type=search in some browsers */ } });
  $("te-all")?.addEventListener("click", () => { many = true; render(A); });
  $("view-teams").querySelectorAll("[data-team]").forEach((row) => row.addEventListener("click", () => { open = row.dataset.team; render(A); $("team-card").scrollIntoView({ block: "start", behavior: "smooth" }); }));
  $("te-close")?.addEventListener("click", () => { open = ""; render(A); });
}
function card(A) {
  const { t, esc } = A, { rows, keep, first } = sheet(A, open, by), names = (xs) => xs.map((x) => x.measure).join(", ");
  const change = !by && A.S.before && A.pair().sets.length ? A.teamChanges("engagement").find((x) => x.group === open) : null;
  const plan = by ? null : A.S.plans.find((p) => p.role[open]);
  return `<div class="s-card team-sheet" id="team-card"><div class="top row" style="justify-content:space-between"><h2>${esc(open)}</h2><button type="button" class="s-btn is-small no-print" id="te-close">${esc(t("close"))}</button></div>
    <p class="say">${esc(rows.some((r) => r.stands !== "none") ? "" : t("tsNone"))} ${keep.length ? esc(t("tsKeep", { d: names(keep) })) : ""} ${first.length ? esc(t("tsFirst", { d: names(first) })) : ""}</p>
    ${change ? `<p>${esc(t(change.moved ? "tsMoved" : "tsStill", { b: A.name("before"), x: A.points(change.change) }))}</p>` : ""}
    ${plan ? `<p>${esc(t(plan.role[open] === "plan" ? "tsPlan" : "tsWaiting", { p: plan.name }))}</p>` : ""}
    <div class="s-table-wrap"><table class="s-table"><tr><th class="l">${esc(t("qDim"))}</th><th>${esc(t("team"))}</th><th>${esc(t("company"))}</th><th>${esc(t("gap"))}</th><th class="l"></th></tr>${rows.map((r) => `<tr><td class="l">${esc(A.dim(r.measure))}</td><td>${A.pct(r.score)}</td><td>${A.pct(r.company)}</td><td>${esc(A.points(r.gap))}</td><td class="l"><span class="s-pill pill-${{ above: "up", below: "down", none: "none" }[r.stands]}">${esc(t(`st_${r.stands}`))}</span></td></tr>`).join("")}</table></div><p class="note">${esc(t("tsNote"))}</p></div>`;
}

// Section 5: this survey against the previous one, on the questions they share.
import { cloud, pairs } from "../charts.js";

let measure = "", many = false;
export const counts = (list) => ({ up: list.filter((x) => x.moved && x.change > 0).length, down: list.filter((x) => x.moved && x.change < 0).length });
export const same = (A) => A.once("same", () => { const p = A.pair(), c = A.changes().filter((x) => x.before != null); return { c, news: c.filter((x) => x.verdict === "clear"), maybe: c.filter((x) => x.verdict === "possible"), p }; });
const value = (A, x, k) => (x.measure === "enps" ? A.enps(x[k]) : A.pct(x[k], 1));
const delta = (A, x, v = x.change) => (x.measure === "enps" ? A.enps(v) : A.points(v));

export function sentence(A) {
  const { t } = A, { c, news, maybe } = same(A), names = (xs) => xs.map((x) => `${A.dim(x.measure)} (${delta(A, x)})`).join(", ");
  if (!c.some((x) => x.verdict)) return t("cmRough");
  if (!news.length && !maybe.length) return t("cmStill", { b: A.name("before") });
  return [news.length ? t("cmNews", { d: names(news) }) : t("cmNoNews"), maybe.length ? t("cmMaybe", { d: names(maybe) }) : ""].join(" ").trim();
}
export function render(A) {
  const { t, esc, $ } = A, box = $("view-compare"), head = `<h1 class="view-title">${esc(A.S.before ? t("cmTitle", { a: A.name("now"), b: A.name("before") }) : t("vCompare"))}</h1>`;
  if (!A.S.before || !A.pair().sets.length) {
    box.innerHTML = `${head}<div class="s-card empty"><p>${esc(t(A.S.before ? "k_nothing" : "cmEmpty"))}</p><button type="button" class="s-btn" data-go="data">${esc(t("toData"))}</button></div>`;
    return;
  }
  const { c, p } = same(A), names = p.sets.map(([d]) => d);
  if (!names.includes(measure)) measure = A.S.plans.find((x) => x.base === "before" && names.includes(x.dimension))?.dimension || names[0];
  const list = A.teamChanges(measure), moved = list.filter((x) => x.moved).sort((a, b) => b.change - a.change), n = counts(list), role = {};
  for (const plan of A.S.plans) if (plan.base === "before") for (const [g, r] of Object.entries(plan.role)) if (plan.dimension === measure || !plan.dimension) role[g] = r;
  const planned = new Set(Object.keys(role).filter((g) => role[g] === "plan")), thirds = A.follow.rebound(list, planned), rate = (rows) => rows.filter((r) => r.responded).length / rows.length;
  const dims = c.filter((x) => x.measure !== "enps"), rated = Boolean(A.S.roles.now.responded && A.S.roles.before.responded), few = c[0]?.teams < 10;
  const row = (x) => `<tr class="${x.measure === "engagement" ? "tot" : ""}"><td class="l">${esc(A.dim(x.measure))}</td><td>${value(A, x, "before")}</td><td>${value(A, x, "after")}</td><td>${esc(delta(A, x))}</td><td>${x.ci ? esc(A.range(x.ci)) : "–"}</td><td>${x.same_teams == null ? "–" : esc(delta(A, x, x.same_teams))}</td><td class="l"><span class="s-pill pill-${x.verdict === "clear" ? (x.change > 0 ? "up" : "down") : x.verdict === "possible" ? "maybe" : "none"}">${esc(t(`cv_${x.verdict || "rough"}`))}</span></td></tr>`;
  box.innerHTML = `${head}
  <div class="s-card"><p class="say">${esc(sentence(A))}</p>${rated ? `<p>${esc(t("cmRate", { a: A.pct(rate(p.first)), b: A.pct(rate(p.second)) }))}</p>` : ""}${few ? `<p class="warn">${esc(t("cmFew"))}</p>` : ""}</div>
  <div class="s-card"><h2>${esc(t("cmChart"))}</h2><div class="legend"><span>○ ${esc(A.name("before"))}</span><span>● ${esc(A.name("now"))}</span><span><i style="background:var(--main)"></i>${esc(t("cmMovedL"))}</span><span><i style="background:var(--quiet)"></i>${esc(t("cv_none"))}</span></div>
    ${pairs({ rows: dims.map((x) => ({ label: A.dim(x.measure), before: x.before, after: x.after, moved: x.verdict === "clear" || x.verdict === "possible", lead: x.measure === "engagement", tip: `${A.dim(x.measure)}\n${A.name("before")}: ${A.pct(x.before, 1)}\n${A.name("now")}: ${A.pct(x.after, 1)}\n${x.ci ? `${t("interval")}: ${A.range(x.ci)}` : ""}` })), fmt: (v) => A.pct(v), delta: (v) => A.points(v), title: t("cmChart"), esc })}
    <div class="s-table-wrap"><table class="s-table"><tr><th class="l"></th><th>${esc(A.name("before"))}</th><th>${esc(A.name("now"))}</th><th>${esc(t("change"))}</th><th>${esc(t("interval"))}</th><th>${esc(t("sameTeams"))}</th><th class="l"></th></tr>${c.map(row).join("")}</table></div>
    <p class="note">${esc(t("cmNote"))}</p>${p.missing.length ? `<p class="note">${esc(t("k_missing", { q: p.missing.join(", ") }))}</p>` : ""}</div>
  <div class="split"><div class="s-card"><h2>${esc(t("cmTeams"))}</h2>
      <div class="s-field" style="max-width:320px"><label for="cm-m">${esc(t("qDim"))}</label><select id="cm-m">${names.map((d) => `<option value="${esc(d)}" ${d === measure ? "selected" : ""}>${esc(A.dim(d))}</option>`).join("")}</select></div>
      ${list.length ? `<div class="legend" style="margin-top:12px">${planned.size ? `<span><i style="background:var(--main);border-radius:50%"></i>${esc(t("withPlan"))}</span><span><i style="background:var(--other);border-radius:50%"></i>${esc(t("waiting"))}</span>` : ""}<span><i style="background:var(--quiet);border-radius:50%"></i>${esc(t(planned.size ? "otherTeams" : "teamsL"))}</span></div>${cloud({ points: list.map((x) => ({ x: x.before, y: x.after, role: role[x.group], tip: `${x.group}\n${A.name("before")}: ${A.pct(x.before)}\n${A.name("now")}: ${A.pct(x.after)}\n${A.points(x.change)}` })), fmt: (v) => A.pct(v), title: t("cmTeams"), xName: A.name("before"), yName: A.name("now"), esc })}` : `<p>${esc(t("cmNoTeams"))}</p>`}</div>
    <div class="s-card"><h2>${esc(t("cmMoved"))}</h2><p class="s-sub">${esc(t("cmMovedSub"))}</p>
      <p class="say">${esc(n.up + n.down ? t("cmMovedSay", { u: A.n(n.up), d: A.n(n.down), n: A.n(list.length) }) : t("cmMovedNone", { n: A.n(list.length) }))}</p>
      ${moved.length ? `<div class="s-table-wrap"><table class="s-table"><tr><th class="l">${esc(t("team"))}</th><th>${esc(A.name("before"))}</th><th>${esc(A.name("now"))}</th><th>${esc(t("change"))}</th></tr>${(many ? moved : moved.slice(0, 10)).map((x) => `<tr><td class="l">${esc(x.group)}</td><td>${A.pct(x.before)}</td><td>${A.pct(x.after)}</td><td>${esc(A.points(x.change))}</td></tr>`).join("")}</table></div>${moved.length > 10 && !many ? `<div class="s-actions"><button type="button" class="s-btn is-small" id="cm-all">${esc(t("showAll", { n: A.n(moved.length) }))}</button></div>` : ""}` : ""}
      ${thirds ? `<h3>${esc(t("rbTitle"))}</h3><p class="s-sub">${esc(t("rbSub"))}</p><div class="s-table-wrap"><table class="s-table"><tr><th class="l">${esc(t("rbWho"))}</th><th>${esc(t("teamsL"))}</th><th>${esc(A.name("before"))}</th><th>${esc(t("change"))}</th></tr>${thirds.map((x, i) => `<tr><td class="l">${esc(t(`rb_${i}`))}</td><td>${A.n(x.teams)}</td><td>${A.pct(x.before)}</td><td>${esc(A.points(x.change))}</td></tr>`).join("")}</table></div>` : ""}</div></div>
  <div class="s-actions no-print"><button type="button" class="s-btn is-primary" data-go="plans">${esc(t("toEval"))}</button></div>`;
  $("cm-m").addEventListener("change", (e) => { measure = e.target.value; many = false; render(A); $("cm-m").focus(); });
  $("cm-all")?.addEventListener("click", () => { many = true; render(A); });
}

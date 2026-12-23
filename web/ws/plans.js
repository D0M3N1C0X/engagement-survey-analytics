// Section 6: the action plans. Before the next survey: who gets the plan now and who waits. After it: did it work?
import { effectBar, slopes } from "../charts.js";

const N = { dim: "", part: 3, how: "draw", name: "", seed: 0 };
const seed = () => 1 + (crypto.getRandomValues(new Uint32Array(1))[0] % 99999);
const teamsIn = (plan, k) => Object.keys(plan.role).filter((g) => plan.role[g] === k).sort();

// The lowest teams on a dimension, among those that can be shown and are on no other plan for it.
function lowest(A) {
  const busy = new Set(A.S.plans.filter((p) => p.base === "now" && p.dimension === N.dim).flatMap((p) => Object.keys(p.role)));
  const ranked = A.res().groups.filter((g) => g.respondents != null && g[N.dim] != null).sort((a, b) => a[N.dim] - b[N.dim] || (a.group < b.group ? -1 : 1));
  return ranked.slice(0, Math.floor(ranked.length / N.part)).map((g) => g.group).filter((g) => !busy.has(g));
}
export function verdict(A, plan, e) {
  const { t } = A;
  if (!e) return { head: t("pvPending"), text: t(plan.dimension ? (plan.base === "now" ? "pvNext" : "pvNoData") : "pvDim") };
  if (e.verdict === "too_few") return { head: t("pvFew"), text: t("pvFewP", { x: e.all_plan ? A.points(e.all_plan.change) : "–", m: A.follow.MIN_SIDE }) };
  const v = { x: A.points(e.effect), r: A.range(e.ci), p: A.points(e.plan.change), c: A.points(e.comparison.change), d: plan.dimension };
  const fair = e.against === "waiting" && plan.how === "draw";
  return { head: t(`pv_${e.verdict}`, v), text: `${t("pvSay", v)} ${t(fair ? "pvFair" : e.against === "waiting" ? "pvChosen" : "pvSimilar", { n: A.n(e.plan.teams), a: A.n(e.all_plan.teams) })}` };
}
function card(A, plan) {
  const { t, esc } = A, e = A.evaluate(plan), v = verdict(A, plan, e), now = teamsIn(plan, "plan"), wait = teamsIn(plan, "waiting"), id = plan.id, done = Boolean(e?.ci);
  const dims = A.sets().dims.map(([d]) => d), names = [A.name("before"), A.name("now")];
  return `<div class="s-card plan" data-plan="${esc(id)}"><div class="top"><h2>${esc(plan.name)}</h2><span class="s-pill pill-${done ? { better: "up", worse: "down", unclear: "maybe" }[e.verdict] : "none"}">${esc(t(done ? `ps_${e.verdict}` : "ps_open"))}</span></div>
    <p class="s-sub">${esc([plan.dimension, plan.owner && t("ownedBy", { o: plan.owner }), plan.start && t("since", { d: A.date(plan.start) })].filter(Boolean).join(" · "))}</p>
    <p class="verdict">${esc(v.head)}</p><p>${esc(v.text)}</p>
    ${done ? `<div class="split" style="margin-top:16px"><div><h3 style="margin-top:0">${esc(plan.dimension)}</h3><div class="legend"><span><i class="ln" style="border-color:var(--main)"></i>${esc(t("withPlan"))} (${A.n(e.plan.teams)})</span><span><i class="ln is-1" style="border-color:var(--other)"></i>${esc(t(e.against === "waiting" ? "waiting" : "similar"))} (${A.n(e.comparison.teams)})</span></div>${slopes({ a: e.plan, b: e.comparison, names, fmt: (x) => A.pct(x, 1), title: t("pvChart"), esc })}</div>
      <div><h3 style="margin-top:0">${esc(t("effect"))}</h3>${effectBar({ value: e.effect, lo: e.ci[0], hi: e.ci[1], fmt: (x) => A.points(x), title: t("effect"), esc })}
      <div class="s-table-wrap"><table class="s-table"><tr><th class="l"></th><th>${esc(names[0])}</th><th>${esc(names[1])}</th><th>${esc(t("change"))}</th></tr>${[[t("withPlan"), e.plan], [t(e.against === "waiting" ? "waiting" : "similar"), e.comparison]].map(([k, s]) => `<tr><td class="l">${esc(k)}</td><td>${A.pct(s.before, 1)}</td><td>${A.pct(s.after, 1)}</td><td>${esc(A.points(s.change))}</td></tr>`).join("")}<tr class="tot"><td class="l">${esc(t("effect"))}</td><td></td><td></td><td>${esc(A.points(e.effect))}</td></tr></table></div>
      ${e.engagement.effect != null && e.engagement.ci ? `<p class="note">${esc(t("pvEng", { x: A.points(e.engagement.effect), r: A.range(e.engagement.ci) }))}</p>` : ""}</div></div>${e.uneven ? `<p class="warn">${esc(t("pvUneven"))}</p>` : ""}` : ""}
    <div class="who"><div><h4>${esc(t(plan.base === "now" ? "startNow" : "withPlan"))} (${A.n(now.length)})</h4><p>${esc(now.join(", ") || "–")}</p></div><div><h4>${esc(t(plan.base === "now" ? "startLater" : "waiting"))} (${A.n(wait.length)})</h4><p>${esc(wait.join(", ") || t("noneWaits"))}</p></div></div>
    <details class="more" ${plan.actions.length || plan.base === "now" ? "open" : ""}><summary>${esc(t("actions"))} (${A.n(plan.actions.length)})</summary><div class="s-table-wrap"><table class="s-table act cards"><tr><th class="l">${esc(t("aWhat"))}</th><th class="l">${esc(t("aWho"))}</th><th class="l">${esc(t("aBy"))}</th><th>${esc(t("aDone"))}</th><th></th></tr>${plan.actions.map((a, i) => `<tr><td class="l wide" data-l="${esc(t("aWhat"))}"><input type="text" data-a="${i}.what" value="${esc(a.what)}" aria-label="${esc(t("aWhat"))}"></td><td class="l" data-l="${esc(t("aWho"))}"><input type="text" style="min-width:0" data-a="${i}.who" value="${esc(a.who)}" aria-label="${esc(t("aWho"))}"></td><td class="l" data-l="${esc(t("aBy"))}"><input type="date" data-a="${i}.by" value="${esc(a.by)}" aria-label="${esc(t("aBy"))}"></td><td data-l="${esc(t("aDone"))}"><input type="checkbox" data-a="${i}.done" ${a.done ? "checked" : ""} aria-label="${esc(t("aDone"))}"></td><td><button type="button" class="s-btn is-link" data-cut="${i}">${esc(t("remove"))}</button></td></tr>`).join("")}</table></div><div class="s-actions"><button type="button" class="s-btn is-small" data-more>${esc(t("addAction"))}</button></div></details>
    <details class="more"><summary>${esc(t("editPlan"))}</summary><div class="s-fields"><div class="s-field"><label for="p-${id}-n">${esc(t("pName"))}</label><input id="p-${id}-n" data-p="name" value="${esc(plan.name)}"></div><div class="s-field"><label for="p-${id}-d">${esc(t("qDim"))}</label><select id="p-${id}-d" data-p="dimension"><option value="">${esc(t("choose"))}</option>${dims.map((d) => `<option ${d === plan.dimension ? "selected" : ""}>${esc(d)}</option>`).join("")}</select></div>
      <div class="s-field"><label for="p-${id}-h">${esc(t("pHow"))}</label><select id="p-${id}-h" data-p="how">${["draw", "chosen"].map((h) => `<option value="${h}" ${h === plan.how ? "selected" : ""}>${esc(t(`how_${h}`))}</option>`).join("")}</select></div><div class="s-field"><label for="p-${id}-o">${esc(t("aWho"))}</label><input id="p-${id}-o" data-p="owner" value="${esc(plan.owner)}"></div><div class="s-field"><label for="p-${id}-s">${esc(t("pStart"))}</label><input type="date" id="p-${id}-s" data-p="start" value="${esc(plan.start)}"></div></div>
      ${plan.seed ? `<p class="note">${esc(t("drawnWith", { s: plan.seed }))}</p>` : ""}<div class="s-actions"><button type="button" class="s-btn is-small" data-kill>${esc(t("dropPlan"))}</button></div></details></div>`;
}
function builder(A) {
  const { t, esc } = A, dims = A.sets().dims, top = A.priorities();
  if (!dims.length || A.shown().size < 2) return `<div class="s-card"><h2>${esc(t("newPlan"))}</h2><p>${esc(t("npNoTeams"))}</p></div>`;
  if (!dims.some(([d]) => d === N.dim)) N.dim = top ? top[0].name : dims[0][0];
  N.seed ||= seed();
  const all = lowest(A), d = N.how === "draw" ? A.follow.draw(all, N.seed) : { plan: all, waiting: [] };
  const least = N.how === "draw" ? A.follow.smallestEffect(A.rows(), N.dim, dims.find(([x]) => x === N.dim)[1], d.plan.length, d.waiting.length) : null;
  return `<div class="s-card" id="np"><h2>${esc(t("newPlan"))}</h2><p class="s-sub">${esc(t("npSub"))}</p>
    <div class="s-fields"><div class="s-field"><label for="np-dim">${esc(t("npDim"))}</label><select id="np-dim">${dims.map(([x]) => `<option ${x === N.dim ? "selected" : ""}>${esc(x)}</option>`).join("")}</select>${top && top[0].name === N.dim ? `<small>${esc(t("npTop"))}</small>` : ""}</div>
      <div class="s-field"><label for="np-part">${esc(t("npWho"))}</label><select id="np-part">${[4, 3, 2].map((k) => `<option value="${k}" ${k === N.part ? "selected" : ""}>${esc(t(`part_${k}`))}</option>`).join("")}</select></div>
      <div class="s-field"><label for="np-how">${esc(t("npHow"))}</label><select id="np-how">${["draw", "all"].map((k) => `<option value="${k}" ${k === N.how ? "selected" : ""}>${esc(t(`np_${k}`))}</option>`).join("")}</select></div>
      <div class="s-field"><label for="np-name">${esc(t("pName"))}</label><input id="np-name" value="${esc(N.name)}" maxlength="60" placeholder="${esc(t("npNamePh"))}"></div></div>
    <p class="${N.how === "all" || least == null ? "warn" : ""}" style="margin-top:18px">${esc(N.how === "all" ? t("npAll") : least == null ? t("npFew", { n: A.n(all.length) }) : t("npSees", { x: A.points(least).replace("+", ""), a: A.n(d.plan.length), b: A.n(d.waiting.length) }))}</p>
    <div class="who"><div><h4>${esc(t("startNow"))} (${A.n(d.plan.length)})</h4><p>${esc(d.plan.join(", ") || "–")}</p></div>${N.how === "draw" ? `<div><h4>${esc(t("startLater"))} (${A.n(d.waiting.length)})</h4><p>${esc(d.waiting.join(", ") || "–")}</p></div>` : ""}</div>
    <div class="s-actions"><button type="button" class="s-btn is-primary" id="np-add" ${all.length ? "" : "disabled"}>${esc(t("npAdd"))}</button>${N.how === "draw" ? `<span class="s-why">${esc(t("drawnWith", { s: N.seed }))}</span>` : ""}</div></div>`;
}
export function render(A) {
  const { t, esc, $, S } = A, box = $("view-plans"), past = S.plans.filter((p) => p.base === "before"), next = S.plans.filter((p) => p.base === "now");
  box.innerHTML = `<h1 class="view-title">${esc(t("plTitle"))}</h1>
  ${S.before ? `<h2 class="group">${esc(t("plPast", { b: A.name("before") }))}</h2>${past.map((p) => card(A, p)).join("") || `<div class="s-card empty"><p>${esc(t("plNoPast"))}</p><button type="button" class="s-btn" data-go="data">${esc(t("toData"))}</button></div>`}<h2 class="group">${esc(t("plNext", { a: A.name("now") }))}</h2>` : ""}
  ${next.map((p) => card(A, p)).join("")}${builder(A)}`;
  const redo = (id) => { A.changed(); render(A); if (id) $(id)?.focus(); };
  for (const [id, k] of [["np-dim", "dim"], ["np-part", "part"], ["np-how", "how"]]) $(id)?.addEventListener("change", (e) => { N[k] = k === "part" ? +e.target.value : e.target.value; render(A); $(id).focus(); });
  $("np-name")?.addEventListener("input", (e) => { N.name = e.target.value; });
  $("np-add")?.addEventListener("click", () => {
    const all = lowest(A), d = N.how === "draw" ? A.follow.draw(all, N.seed) : { plan: all, waiting: [] };
    S.plans.push({ id: `p${Date.now()}`, name: N.name.trim() || N.dim, dimension: N.dim, how: N.how === "draw" ? "draw" : "chosen", seed: N.how === "draw" ? N.seed : null, base: "now", owner: "", start: A.today(), actions: [], role: Object.fromEntries([...d.plan.map((g) => [g, "plan"]), ...d.waiting.map((g) => [g, "waiting"])]) });
    N.name = ""; N.seed = 0; redo();
    box.querySelector(`[data-plan="${S.plans.at(-1).id}"]`).scrollIntoView({ block: "start", behavior: "smooth" });
  });
  box.querySelectorAll("[data-plan]").forEach((el) => {
    const plan = S.plans.find((p) => p.id === el.dataset.plan);
    el.querySelectorAll("[data-p]").forEach((x) => x.addEventListener("change", () => { plan[x.dataset.p] = x.value.trim(); redo(); }));
    el.querySelectorAll("[data-a]").forEach((x) => x.addEventListener("change", () => { const [i, k] = x.dataset.a.split("."); plan.actions[i][k] = x.type === "checkbox" ? x.checked : x.value.trim(); A.touched(); }));
    el.querySelectorAll("[data-cut]").forEach((x) => x.addEventListener("click", () => { plan.actions.splice(+x.dataset.cut, 1); redo(); }));
    el.querySelector("[data-more]").addEventListener("click", () => { plan.actions.push({ what: "", who: "", by: "", done: false }); redo(); [...box.querySelectorAll(`[data-plan="${plan.id}"] [data-a$=".what"]`)].at(-1)?.focus(); });
    el.querySelector("[data-kill]").addEventListener("click", () => { if (confirm(t("dropAsk", { p: plan.name }))) { S.plans.splice(S.plans.indexOf(plan), 1); redo(); } });
  });
}

// Section 2: what this survey says, and where acting would matter most.
import { intervals, quadrant } from "../charts.js";

export const sentence = (A) => {
  const { t } = A, r = A.res(), top = A.priorities(), sorted = r.dimensions.filter((d) => d.score != null).sort((a, b) => b.score - a.score), out = [];
  out.push(t("say1", { e: A.pct(r.engagement.score), a: A.pct(r.engagement.ci?.[0]), b: A.pct(r.engagement.ci?.[1]) }));
  if (sorted.length > 1) out.push(t("say2", { h: sorted[0].dimension, hs: A.pct(sorted[0].score), l: sorted.at(-1).dimension, ls: A.pct(sorted.at(-1).score) }));
  if (top) out.push(t("say3", { d: top[0].name, w: A.pct(top[0].weight), s: A.pct(top[0].score) }));
  return out.join(" ");
};
export function kpis(A) {
  const { t } = A, r = A.res(), c = A.S.before && A.pair().sets.length ? A.changes() : [], vs = (k) => { const x = c.find((m) => m.measure === k); return x?.change == null ? "" : t("vsBefore", { x: k === "enps" ? A.enps(x.change) : A.points(x.change), b: A.name("before") }); };
  const known = A.known(), guess = A.estimate();
  return [[t("engagement"), A.pct(r.engagement.score), vs("engagement") || t("favourable"), true],
    [t("kResp"), known ? A.pct(r.response_rate) : guess?.rate ? `≈ ${A.pct(guess.rate)}` : "–", known ? t("kRespSub", { a: A.n(r.respondents), b: A.n(r.invited) }) : guess?.rate ? t("kRespStaff", { b: A.n(guess.people), d: A.date(guess.asOf) }) : t("kRespNone")],
    ["eNPS", r.enps ? A.signed(r.enps.score, 0) : "–", r.enps ? vs("enps") || t("kEnpsSub", { p: A.pct(r.enps.promoters / r.enps.rated), d: A.pct(r.enps.detractors / r.enps.rated) }) : t("kEnpsNone")],
    [t("kPeople"), A.n(r.respondents), t("kTeams", { n: A.n(A.shown().size) })]];
}
export function render(A) {
  const { t, esc, $ } = A, r = A.res(), top = A.priorities(), lead = { dimension: "engagement", ...r.engagement };
  const rows = [lead, ...r.dimensions.filter((d) => d.score != null).sort((a, b) => b.score - a.score)], ci = (d) => (d.ci ? `${A.pct(d.ci[0])}–${A.pct(d.ci[1])}` : "–");
  const known = A.known(), rate = known ? r.response_rate : A.estimate()?.rate, act = top?.slice(0, 2).map((d) => d.name) || [];
  const cx = top ? top.reduce((s, d) => s + d.score, 0) / top.length : 0, cy = top ? 1 / top.length : 0;
  $("view-results").innerHTML = `<h1 class="view-title">${esc(t("reTitle", { s: A.name("now") }))}</h1>
  <div class="s-kpis">${kpis(A).map(([k, v, s, on]) => `<div class="s-kpi ${on ? "is-lead" : ""}"><div class="k">${esc(k)}</div><div class="v">${esc(v)}</div><small>${esc(s)}</small></div>`).join("")}</div>
  <div class="s-card"><p class="say">${esc(sentence(A))}</p>${rate != null && rate < 0.6 ? `<p class="warn">${esc(t("lowResponse", { r: `${known ? "" : "≈ "}${A.pct(rate)}` }))}</p>` : ""}</div>
  <div class="split"><div class="s-card"><h2>${esc(t("dimTitle"))}</h2><p class="s-sub">${esc(t("dimSub"))}</p>${intervals({ rows: rows.map((d, i) => ({ label: A.dim(d.dimension), value: d.score, lo: (d.ci || [d.score])[0], hi: (d.ci || [0, d.score])[1], lead: !i, tip: `${A.dim(d.dimension)}: ${A.pct(d.score, 1)}\n${t("interval")}: ${ci(d)}\n${t("peopleN", { n: A.n(d.people) })}` })), fmt: (v) => A.pct(v), title: t("dimTitle"), esc })}</div>
    <div class="s-card"><h2>${esc(t("actTitle"))}</h2>${top ? `<p class="s-sub">${esc(t("actSub"))}</p>${quadrant({ points: top.map((d) => ({ label: d.name, x: d.score, y: d.weight, first: act.includes(d.name), tip: `${d.name}\n${t("scoreIs", { x: A.pct(d.score) })}\n${t("weightIs", { x: A.pct(d.weight) })}` })), cx, cy, fmt: (v) => A.pct(v), title: t("actTitle"), xName: t("axScore"), yName: t("axWeight"), corner: t("actCorner"), esc })}` : `<p class="s-sub">${esc(t("drvNone"))}</p>`}</div></div>
  <div class="s-card"><h2>${esc(t("tableTitle"))}</h2><div class="s-table-wrap"><table class="s-table"><tr><th class="l">${esc(t("qDim"))}</th><th>${esc(t("favourable"))}</th><th>${esc(t("interval"))}</th><th>${esc(t("people"))}</th>${top ? `<th>${esc(t("weight"))}</th>` : ""}</tr>${rows.map((d, i) => `<tr class="${i ? "" : "tot"}"><td class="l">${esc(A.dim(d.dimension))}</td><td>${A.pct(d.score, 1)}</td><td>${ci(d)}</td><td>${A.n(d.people)}</td>${top ? `<td>${i ? A.pct(r.drivers.weights[d.dimension]) : ""}</td>` : ""}</tr>`).join("")}</table></div>
    ${top ? `<p class="note">${esc(t("drvNote", { n: A.n(r.drivers.n), r: A.pct(r.drivers.r2) }))}</p>` : ""}
    <div class="s-actions no-print"><button type="button" class="s-btn" data-go="plans">${esc(t("toPlans"))}</button><button type="button" class="s-btn" data-go="teams">${esc(t("toTeams"))}</button></div></div>`;
}

// Section 7: the note for management, the workbook, one page per team, the list of the plans.
import { writeXlsx, zip } from "../design/xlsx.js";
import { writeDocx, toHtml } from "../docx.js";
import { plain } from "../comments.js";
import { sentence as resultsSay } from "./results.js";
import { sheet } from "./teams.js";
import { nameOf, summary } from "./comments.js";
import { sentence as compareSay } from "./compare.js";
import { verdict } from "./plans.js";

let open = false;
const r4 = (x) => (x == null ? null : Math.round(x * 1e4) / 1e4), DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document", XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet";
const paired = (A) => Boolean(A.S.before && A.pair().sets.length);
const val = (A, x, k) => (x.measure === "enps" ? A.enps(x[k]) : A.pct(x[k])), chg = (A, x) => (x.measure === "enps" ? A.enps(x.change) : A.points(x.change));

export function note(A) {
  const { t, S } = A, r = A.res(), out = [{ h1: `${t("nTitle", { s: A.name("now") })}${S.company ? `: ${S.company}` : ""}` }, { small: t("nDraft", { d: A.date(A.today()) }) }];
  out.push({ h2: t("nSays") }, { p: resultsSay(A) });
  if (S.roles.now.responded) out.push({ p: t("nResp", { a: A.n(r.respondents), b: A.n(r.invited), r: A.pct(r.response_rate) }) });
  out.push({ table: [[t("qDim"), t("favourable"), t("interval"), ...(r.drivers ? [t("weight")] : [])], ...[{ dimension: "engagement", ...r.engagement }, ...r.dimensions].map((d, i) => [A.dim(d.dimension), A.pct(d.score), d.ci ? `${A.pct(d.ci[0])}–${A.pct(d.ci[1])}` : "–", ...(r.drivers ? [i ? A.pct(r.drivers.weights[d.dimension]) : ""] : [])])] });
  if (paired(A)) out.push({ h2: t("cmTitle", { a: A.name("now"), b: A.name("before") }) }, { p: compareSay(A) }, { table: [["", A.name("before"), A.name("now"), t("change"), ""], ...A.changes().filter((x) => x.before != null).map((x) => [A.dim(x.measure), val(A, x, "before"), val(A, x, "after"), chg(A, x), t(`cv_${x.verdict || "rough"}`)])] });
  if (S.plans.length) {
    out.push({ h2: t("plTitle") });
    for (const p of S.plans) { const v = verdict(A, p, A.evaluate(p)); out.push({ p: `**${p.name}.** ${v.head} ${v.text}` }); for (const a of p.actions.filter((x) => x.what)) out.push({ li: [a.what, a.who, a.by && A.date(a.by), a.done && t("aDone")].filter(Boolean).join(" · ") }); }
  }
  if (A.talk()) { const s = summary(A); if (s.people >= A.MIN) out.push({ h2: t("coTitle") }, { p: t("nTalk", { n: A.n(s.all.length), p: A.n(s.people) }) }, { table: [[t("theme"), t("coShare"), t("negative"), t("positive")], ...s.rows.map((x) => [nameOf(A, x.key), A.pct(x.share), A.n(x.negative), A.n(x.positive)])] }); }
  out.push({ h2: t("nLimits") }, { li: t("nLimit1", { m: A.MIN }) }, { li: t("nLimit2") }, { li: t("nLimit3") });
  if (paired(A) && A.pair().missing.length) out.push({ li: t("k_missing", { q: A.pair().missing.join(", ") }) });
  return out;
}
export function teamPage(A, team) {
  const { t, S } = A, { rows, keep, first } = sheet(A, team), out = [{ h1: t("tpTitle", { t: team }) }, { small: `${[S.company, A.name("now")].filter(Boolean).join(" · ")}. ${t("tpFor")}` }];
  out.push({ h2: t("tpWhere") }, { table: [[t("qDim"), t("team"), t("company"), ""], ...rows.map((r) => [A.dim(r.measure), A.pct(r.score), A.pct(r.company), t(`st_${r.stands}`)])] }, { small: t("tsNote") });
  if (keep.length) out.push({ h2: t("tpKeep") }, ...keep.map((r) => ({ li: r.measure })));
  if (first.length) out.push({ h2: t("tpFirst") }, ...first.map((r) => ({ li: r.measure })));
  if (paired(A)) { const c = A.teamChanges("engagement").find((x) => x.group === team); if (c) out.push({ h2: t("tpSince", { b: A.name("before") }) }, { p: t(c.moved ? "tsMoved" : "tsStill", { b: A.name("before"), x: A.points(c.change) }) }); }
  out.push({ h2: t("tpTalk") }, { li: t("tpQ1", { d: first[0]?.measure || t("engagement") }) }, { li: t("tpQ2") }, { li: t("tpQ3") });
  const plan = S.plans.find((p) => p.role[team] === "plan");
  if (plan) { out.push({ h2: t("tpPlan") }, { p: plan.name }); for (const a of plan.actions.filter((x) => x.what)) out.push({ li: [a.what, a.who, a.by && A.date(a.by)].filter(Boolean).join(" · ") }); }
  out.push({ h2: t("tpAgree") }, { table: [[t("aWhat"), t("aWho"), t("aBy")], ["", "", ""], ["", "", ""], ["", "", ""]] });
  return out;
}
export function workbook(A) {
  const { t, S } = A, r = A.res(), names = A.named().map(([d]) => d), head = names.map((n) => A.dim(n));
  const sheets = [
    { name: t("x_results"), widths: [34, 14, 14, 14, 12, 14], rows: [[t("qDim"), t("favourable"), t("low"), t("high"), t("people"), t("weight")], ...[{ dimension: "engagement", ...r.engagement }, ...r.dimensions].map((d, i) => [A.dim(d.dimension), r4(d.score), r4(d.ci?.[0]), r4(d.ci?.[1]), d.people, i && r.drivers ? r4(r.drivers.weights[d.dimension]) : null]), ["eNPS", r.enps ? Math.round(r.enps.score * 10) / 10 : null, null, null, r.enps?.rated ?? null, null], [t("kResp"), S.roles.now.responded ? r4(r.response_rate) : null, null, null, r.respondents, null]] },
    { name: t("x_teams"), widths: [28, 12, ...names.map(() => 16)], rows: [[S.roles.now.team || t("team"), t("people"), ...head], ...r.groups.map((g) => (g.respondents == null ? [g.group, t("notShown")] : [g.group, g.respondents, ...names.map((n) => r4(g[n]))]))] },
  ];
  if (paired(A)) {
    sheets.push({ name: t("x_compare"), widths: [34, 14, 14, 14, 14, 14, 30], rows: [["", A.name("before"), A.name("now"), t("change"), t("low"), t("high"), ""], ...A.changes().filter((x) => x.before != null).map((x) => [A.dim(x.measure), r4(x.before), r4(x.after), r4(x.change), r4(x.ci?.[0]), r4(x.ci?.[1]), t(`cv_${x.verdict || "rough"}`)])] });
    sheets.push({ name: t("x_teamchange"), widths: [28, 28, 14, 14, 14, 12], rows: [[t("team"), t("qDim"), A.name("before"), A.name("now"), t("change"), t("cmMovedL")], ...A.pair().sets.flatMap(([d]) => A.teamChanges(d).map((x) => [x.group, A.dim(d), r4(x.before), r4(x.after), r4(x.change), x.moved ? t("yes") : ""]))] });
  }
  if (S.plans.length) {
    sheets.push({ name: t("x_plans"), widths: [30, 26, 14, 14, 14, 60], rows: [[t("pName"), t("qDim"), t("effect"), t("low"), t("high"), ""], ...S.plans.map((p) => { const e = A.evaluate(p); return [p.name, p.dimension, r4(e?.effect), r4(e?.ci?.[0]), r4(e?.ci?.[1]), verdict(A, p, e).head]; })] });
    sheets.push({ name: t("x_actions"), widths: [30, 60, 22, 14, 10], rows: [[t("pName"), t("aWhat"), t("aWho"), t("aBy"), t("aDone")], ...S.plans.flatMap((p) => p.actions.map((a) => [p.name, a.what, a.who, a.by, a.done ? t("yes") : ""]))] });
  }
  if (A.talk()) { const s = summary(A); if (s.people >= A.MIN) sheets.push({ name: t("x_comments"), widths: [32, 12, 12, 12, 12, 12], rows: [[t("theme"), t("people"), t("coCount"), t("negative"), t("mixed"), t("positive")], ...s.rows.map((x) => [nameOf(A, x.key), x.people, x.comments, x.negative, x.mixed, x.positive])] }); }
  return sheets;
}
// The teams of every plan, in the form the page reads back beside the next survey.
export function planCsv(A) {
  const sep = A.i18n.lang === "it" ? ";" : ",", cell = (s) => { const v = /^[=+\-@\t]/.test(s) ? `'${s}` : String(s); return /[",;\n]/.test(v) ? `"${v.replace(/"/g, '""')}"` : v; };
  return `\ufeff${["team_id", "eligible", "action", "plan_name", "dimension"].join(sep)}\r\n${A.S.plans.flatMap((p) => Object.keys(p.role).sort().map((g) => [cell(g), 1, p.role[g] === "plan" ? 1 : 0, cell(p.name), cell(p.dimension)].join(sep))).join("\r\n")}\r\n`;
}
export function render(A) {
  const { t, esc, $ } = A, it = A.i18n.lang === "it", lang = it ? "it-IT" : "en-GB", base = `${t("fileName")}_${plain(A.name("now")).replace(/ /g, "-")}`, teams = [...A.shown()].sort(), byTeam = Boolean(A.S.roles.now.team && teams.length);
  const box = (k, buttons) => `<div class="doc"><h3>${esc(t(k))}</h3><p>${esc(t(`${k}Sub`, { n: A.n(teams.length) }))}</p><div class="s-actions">${buttons.map(([id, label, off]) => `<button type="button" class="s-btn is-small" id="${id}" ${off ? "disabled" : ""}>${esc(t(label))}</button>`).join("")}</div></div>`;
  $("view-documents").innerHTML = `<h1 class="view-title">${esc(t("vDocuments"))}</h1><div class="s-card"><p class="s-sub">${esc(t("doSub"))}</p>
    <div class="docs">${box("dNote", [["d-read", "read"], ["d-word", "word"]])}${box("dTeams", [["d-teams", "download", !byTeam]])}${box("dExcel", [["d-excel", "download"]])}${box("dPlans", [["d-plans", "download", !A.S.plans.length]])}${box("dPrint", [["d-print", "print"]])}</div>
    <div class="sheet" id="sheet" ${open ? "" : "hidden"}>${open ? toHtml(note(A)) : ""}</div></div>`;
  $("d-read").setAttribute("aria-expanded", String(open));
  $("d-read").addEventListener("click", () => { open = !open; render(A); $("d-read").focus(); if (open) $("sheet").scrollIntoView({ block: "start", behavior: "smooth" }); });
  $("d-word").addEventListener("click", () => A.download(writeDocx(note(A), { title: t("nTitle", { s: A.name("now") }), lang }), `${base}.docx`, DOCX));
  $("d-excel").addEventListener("click", () => A.download(writeXlsx(workbook(A)), `${base}.xlsx`, XLSX));
  $("d-plans").addEventListener("click", () => A.download(new TextEncoder().encode(planCsv(A)), `${t("planFile")}.csv`, "text/csv"));
  $("d-teams").addEventListener("click", () => {
    const used = new Set();
    A.download(zip(teams.map((g) => { let n = plain(g).replace(/ /g, "-") || "team"; for (let k = 2; used.has(n); k++) n = `${n.replace(/_\d+$/, "")}_${k}`; used.add(n); return [`${n}.docx`, writeDocx(teamPage(A, g), { title: t("tpTitle", { t: g }), lang })]; })), `${base}_team.zip`, "application/zip");
  });
  $("d-print").addEventListener("click", () => { A.go("results"); setTimeout(() => print(), 60); });
}

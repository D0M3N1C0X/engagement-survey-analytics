// The page: what the user loaded and decided, kept in one object, and the seven sections that show it. The arithmetic is
// in engine.js, followup.js and comments.js, each checked against its Python twin. Nothing here talks to a server.
import { createI18n } from "./design/i18n.js";
import { download } from "./design/table.js";
import { MIN_GROUP, analyse, shownGroups } from "./engine.js";
import * as follow from "./followup.js";
import { readComments } from "./comments.js";
import { dimensions, sameQuestions, toRows } from "./survey.js";
import { TEXT } from "./text.js";
import { onChange, peek } from "./shelf/peek.js";
import * as wf from "./workfile.js";
import * as data from "./ws/data.js";
import * as results from "./ws/results.js";
import * as teams from "./ws/teams.js";
import * as comments from "./ws/comments.js";
import * as compare from "./ws/compare.js";
import * as plans from "./ws/plans.js";
import * as documents from "./ws/documents.js";

const VIEWS = { data, results, teams, comments, compare, plans, documents };
const i18n = createI18n(TEXT, "en"), t = i18n.t, $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

// now, before, talk: { name, headers, rows }. items: what each question is. plans: base says which survey they start from.
const fresh = () => ({ company: "", sample: false, names: { now: "", before: "" }, now: null, before: null, quest: null, talk: null,
  roles: { now: {}, before: {}, talk: {} }, items: {}, outcome: "", plans: [], words: [] });
const A = { i18n, t, $, esc, download, fresh, S: fresh(), view: "data", MIN: MIN_GROUP, lexicon: await fetch("./lexicon.json").then((r) => r.json()) };

// ---- words and figures ------------------------------------------------------------------------------------------
const nb = (s) => s.replace(/ /g, "\u00a0");
A.pct = (x, d = 0) => (x == null ? "–" : nb(i18n.percent(Math.abs(x) < 0.5 * 10 ** (-d - 2) ? 0 : x, d)).replace("-", "−"));
A.n = (x, d = 0) => i18n.number(Math.abs(x) < 0.5 * 10 ** -d ? 0 : x, d).replace("-", "−");
A.signed = (x, d = 1) => { const v = Math.round(x * 10 ** d) / 10 ** d; return `${v > 0 ? "+" : v < 0 ? "−" : ""}${i18n.number(Math.abs(v), d)}`; };
A.points = (x) => t("points", { x: A.signed(x * 100) }).replace(/ /g, "\u00a0");
A.enps = (x) => (x == null ? "–" : A.signed(x * 100, 0));
A.range = ([a, b]) => t("range", { a: A.signed(a * 100), b: A.signed(b * 100) });
A.dim = (name) => (name === "engagement" ? t("engagement") : name === "enps" ? "eNPS" : name);
A.name = (k) => A.S.names[k] || t(k === "now" ? "nowName" : "beforeName");
A.date = (iso) => new Date(`${iso}T00:00:00Z`).toLocaleDateString(i18n.lang === "it" ? "it-IT" : "en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });
A.today = () => new Date().toISOString().slice(0, 10);
A.fail = (text) => { const m = $("error"); m.textContent = text || ""; m.className = `s-msg is-error${text ? " is-shown" : ""}`; if (text) m.scrollIntoView({ block: "center" }); };

// ---- the figures, computed once until something changes -----------------------------------------------------------
let memo = new Map();
A.once = (key, make) => { if (!memo.has(key)) memo.set(key, make()); return memo.get(key); };
A.sets = () => A.once("sets", () => { const all = dimensions(A.S.items); return { outcome: (all.find(([d]) => d === A.S.outcome) || [0, []])[1], dims: all.filter(([d]) => d !== A.S.outcome) }; });
A.named = () => [["engagement", A.sets().outcome], ...A.sets().dims];
A.rows = (split) => A.once(`rows ${split || ""}`, () => { const rows = A.once("rows", () => toRows(A.S.now, A.S.roles.now, A.S.items)); return split ? rows.map((r) => ({ ...r, group: String(r.source[split] ?? "").trim() || "—" })) : rows; });
A.res = (split) => A.once(`res ${split || ""}`, () => analyse(A.rows(split), A.sets().dims, A.sets().outcome));
A.priorities = () => A.once("priorities", () => {
  const r = A.res(); if (!r.drivers) return null;
  return r.dimensions.map((d) => ({ name: d.dimension, score: d.score, weight: r.drivers.weights[d.dimension] })).filter((d) => d.score != null).sort((a, b) => b.weight * (1 - b.score) - a.weight * (1 - a.score));
});
// The two surveys on the questions they share.
A.pair = () => A.once("pair", () => {
  if (!A.S.before) return null;
  const alias = sameQuestions(A.S.items, A.S.before.headers), among = new Set(Object.keys(alias)), all = dimensions(A.S.items, among);
  const first = toRows(A.S.before, A.S.roles.before, Object.fromEntries(Object.entries(A.S.items).filter(([q]) => among.has(q))), alias), second = A.rows();
  const sets = [["engagement", (all.find(([d]) => d === A.S.outcome) || [0, []])[1]], ...all.filter(([d]) => d !== A.S.outcome)].filter(([, i]) => i.length && [first, second].every((rows) => rows.filter((r) => r.responded && i.some((q) => r.items[q] != null)).length >= A.MIN));
  const missing = Object.entries(A.S.items).filter(([q, i]) => i.use && i.dim && !among.has(q)).map(([q]) => q);
  const g1 = new Set(first.map((r) => r.group)), g2 = new Set(second.map((r) => r.group));
  return { first, second, sets, enps: Boolean(A.S.roles.before.enps && A.S.roles.now.enps), missing, gone: [...g1].filter((g) => !g2.has(g)), born: [...g2].filter((g) => !g1.has(g)), both: [...g1].filter((g) => g2.has(g)) };
});
A.changes = () => A.once("changes", () => { const p = A.pair(); return follow.changes(p.first, p.second, p.enps ? [...p.sets, ["enps", []]] : p.sets); });
A.teamChanges = (name) => A.once(`tc ${name}`, () => { const p = A.pair(), set = p.sets.find(([d]) => d === name); return set ? follow.teamChanges(p.first, p.second, name, set[1]) : []; });
A.rolesOf = (plan) => {
  const role = { ...plan.role };
  for (const o of A.S.plans) if (o !== plan && o.base === plan.base && o.dimension === plan.dimension) for (const [g, r] of Object.entries(o.role)) if (r === "plan" && !role[g]) role[g] = "other_plan";
  return role;
};
A.evaluate = (plan) => A.once(`plan ${plan.id}`, () => {
  if (plan.base !== "before" || !A.S.before || !plan.dimension) return null;
  const teamsOf = A.teamChanges(plan.dimension);
  if (!teamsOf.length) return null;
  const role = A.rolesOf(plan), e = follow.evaluatePlan(teamsOf, role), other = follow.evaluatePlan(A.teamChanges("engagement"), role, e.against);
  const p = A.pair(), rate = (rows, k) => { const r = rows.filter((x) => role[x.group] === k); return r.length ? r.filter((x) => x.responded).length / r.length : null; };
  const drop = ["plan", "waiting"].map((k) => rate(p.second, k) - rate(p.first, k));
  return { ...e, engagement: other, uneven: e.against === "waiting" && Math.abs(drop[0] - drop[1]) > 0.1 };
});
A.follow = follow;
A.shown = () => A.once("shown", () => shownGroups(A.rows()));
A.talk = () => A.once("talk", () => {
  const S = A.S, m = S.roles.talk;
  if (!S.talk || !m.comment_text) return null;
  const rows = S.talk.rows.map((r, i) => ({ text: String(r[m.comment_text] ?? "").trim(), who: m.response_id ? String(r[m.response_id] ?? "").trim() || `row ${i}` : `row ${i}`, question: m.question ? String(r[m.question] ?? "").trim() : "" })).filter((r) => r.text);
  return readComments(rows.map((r) => r.text), A.lexicon, S.words).map((x, i) => ({ ...rows[i], ...x }));
});

// The staff list another HR tool may have kept on this device. This page reads only how many people it counts and on which
// day, never the list: with a file that holds only the people who answered, that is enough to estimate the response rate.
let staff = null;
const lookAtStaff = async () => { const x = await peek(); staff = x && x.people >= A.MIN ? { people: x.people, asOf: x.asOf } : null; };
A.known = () => Boolean(A.S.roles.now.responded) || A.res().respondents < A.res().invited;
A.estimate = () => (staff && A.S.now && !A.S.sample && !A.known() ? { ...staff, rate: A.res().respondents <= staff.people ? A.res().respondents / staff.people : null } : null);

// ---- what the page shows ------------------------------------------------------------------------------------------
let dirty = false, fileName = "";
A.ready = () => Boolean(A.S.now && A.res().engagement.score != null);
A.changed = () => { memo = new Map(); dirty = true; chrome(); };
A.touched = () => { dirty = true; chrome(); };
A.render = () => { VIEWS[A.view].render(A); chrome(); };
function chrome() {
  const ok = A.ready();
  document.querySelectorAll("#line button").forEach((b) => {
    b.disabled = b.dataset.v !== "data" && !ok;
    if (b.dataset.v === A.view) b.setAttribute("aria-current", "page"); else b.removeAttribute("aria-current");
  });
  document.querySelectorAll("[data-view]").forEach((v) => { v.hidden = v.dataset.view !== A.view; });
  const any = Boolean(A.S.now || A.S.before);
  $("save").disabled = $("clear").disabled = !any;
  $("save-state").textContent = !any || A.S.sample ? "" : dirty ? t("unsaved") : fileName ? t("saved") : "";
  document.title = A.S.company ? `${A.S.company} · ${t("docTitle")}` : t("docTitle");
}
A.go = (view, push = true) => {
  if (!VIEWS[view] || (view !== "data" && !A.ready())) view = "data";
  A.view = view;
  A.render();
  if (push) { history.pushState({ view }, "", `#${view}`); scrollTo({ top: 0 }); }
  document.querySelector(`#line [data-v="${view}"]`).scrollIntoView({ block: "nearest", inline: "center" });
};
// Buttons that lead to another section, wherever a section draws them.
document.addEventListener("click", (e) => { const b = e.target.closest?.("[data-go]"); if (b) A.go(b.dataset.go); });
document.querySelectorAll("#line button").forEach((b) => b.addEventListener("click", () => A.go(b.dataset.v)));
addEventListener("popstate", () => A.go(location.hash.slice(1) || "data", false));
$("company").addEventListener("input", (e) => { A.S.company = e.target.value.trim(); A.touched(); });

// a small label beside the pointer, for the charts
const tip = $("tip");
document.addEventListener("pointermove", (e) => {
  const at = e.target.closest?.("[data-tip]");
  tip.hidden = !at;
  if (!at) return;
  tip.textContent = at.dataset.tip;
  const r = tip.getBoundingClientRect();
  tip.style.left = `${Math.min(innerWidth - r.width - 8, e.clientX + 14)}px`;
  tip.style.top = `${e.clientY + 20 + r.height > innerHeight ? e.clientY - r.height - 12 : e.clientY + 20}px`;
});

// ---- the working file ---------------------------------------------------------------------------------------------
const dialog = $("dialog");
let onPassword = null;
function ask(title, text, twice, action) {
  $("dialog-title").textContent = $("dialog-ok").textContent = title;
  $("dialog-text").textContent = text;
  $("twice").hidden = $("password-help").hidden = !twice;
  $("password").value = $("password-2").value = "";
  $("password").autocomplete = twice ? "new-password" : "current-password";
  $("dialog-error").className = "s-msg is-error";
  onPassword = action;
  dialog.showModal();
}
$("dialog-cancel").addEventListener("click", () => dialog.close());
$("dialog-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  $("dialog-ok").disabled = true;
  try { await onPassword($("password").value); dialog.close(); } catch (err) {
    $("dialog-error").textContent = { short: t("eShort"), different: t("eDifferent"), format: t("e_format"), version: t("e_version"), password: t("e_password") }[err.message] || err.message;
    $("dialog-error").className = "s-msg is-error is-shown";
  } finally { $("dialog-ok").disabled = false; }
});
$("save").addEventListener("click", () => ask(t("lSaveT"), t("lSaveP"), true, async (pw) => {
  if (pw.length < wf.MIN_PASSWORD) throw new Error("short");
  if (pw !== $("password-2").value) throw new Error("different");
  fileName = `${t("fileName")}_${A.today()}.survey`;
  download(await wf.lock({ state: A.S }, pw), fileName, "application/json");
  dirty = false;
  chrome();
}));
$("open").addEventListener("click", () => $("file-work").click());
$("file-work").addEventListener("change", async (e) => {
  const f = e.target.files[0];
  e.target.value = "";
  if (!f) return;
  const text = await f.text();
  ask(t("lOpenT"), t("lOpenP"), false, async (pw) => {
    const { state } = await wf.unlock(text, pw);
    A.S = { ...fresh(), ...state };
    fileName = f.name;
    A.fail("");
    A.changed();
    dirty = false;
    $("company").value = A.S.company;
    A.go(A.ready() ? "results" : "data");
  });
});
A.reset = () => { A.S = { ...fresh(), company: A.S.company }; fileName = ""; memo = new Map(); };
$("clear").addEventListener("click", () => {
  if (!confirm(t("clearAsk"))) return;
  A.S.company = $("company").value = "";
  A.reset(); A.fail(""); dirty = false;
  A.go("data");
});
addEventListener("beforeunload", (e) => { if (dirty && (A.S.now || A.S.before) && !A.S.sample) e.preventDefault(); });

// ---- start --------------------------------------------------------------------------------------------------------
i18n.apply();
i18n.onChange(() => A.render());
matchMedia("(max-width: 599px)").addEventListener("change", () => A.render());
data.start(A);
onChange(() => lookAtStaff().then(A.render));
lookAtStaff().then(() => { if (staff) A.render(); });
document.querySelectorAll("[data-wait]").forEach((b) => { b.disabled = false; });
A.render();
if (location.protocol === "https:" && "serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(() => {});

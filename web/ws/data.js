// Section 1: the files, the columns, the questions and what the check found.
import { matchColumns, normalise, readTable } from "../design/table.js";
import { turnedQuestions } from "../followup.js";
import { COMMENT_FIELDS, FIELDS, PLAN_FIELDS, QUESTION_FIELDS, describe, dimensions, guessOutcome, readColumns, readPlans } from "../survey.js";

const KNOWN = { now: FIELDS, before: FIELDS, quest: QUESTION_FIELDS, talk: COMMENT_FIELDS, acts: PLAN_FIELDS };
const PERSONAL = /^(nome|cognome|name|surname|first_name|last_name|full_name|nome_e_cognome|email|e_mail|indirizzo_email|email_address|mail|telefono|phone|imie|nazwisko|vorname|nachname|nombre|apellidos?|codice_fiscale|pesel)$/;
let A, allQuestions = false;

function rolesFor(file) {
  const { mapping: m } = matchColumns(file.headers, FIELDS, undefined, { loose: true }), team = m.team_id || m.department || "";
  return { team, responded: m.responded || "", enps: m.enps || "", id: m.response_id || "" };
}

function columnsOf(file, roles) {
  const c = readColumns(file, { team: roles.team, responded: roles.responded, enps: roles.enps, id: roles.id });
  roles.enps ||= c.enps;
  return c;
}
// Read the questions again, keeping every choice already made on a question of the same name.
function questions() {
  const S = A.S;
  if (!S.now) return;
  const kept = new Map(Object.entries(S.items).map(([q, i]) => [normalise(q), i]));
  const { questions: found } = columnsOf(S.now, S.roles.now);
  const read = describe(found, S.quest, A.lexicon, (k) => A.t(`th_${k}`), A.t("engagement"));
  S.items = Object.fromEntries(found.map((q) => [q, kept.get(normalise(q)) || read[q]]));
  const dims = dimensions(S.items).map(([d]) => d);
  if (!dims.includes(S.outcome)) S.outcome = guessOutcome(dims);
}
export async function load(kind, file, quiet) {
  const S = A.S, t = A.t;
  try {
    const table = await readTable(file, { fields: KNOWN[kind], loose: true });
    if (!table.rows.length) throw new Error(t("eEmpty"));
    const f = { name: file.name, headers: table.headers, rows: table.rows };
    if (!quiet && S.sample) { A.reset(); }
    const Z = A.S;
    if (kind === "now" || kind === "before") {
      Z.roles[kind] = rolesFor(f);
      if (!columnsOf(f, Z.roles[kind]).questions.length) throw new Error(t("eQuestions"));
      Z[kind] = f;
      if (kind === "now") questions();
    } else if (kind === "quest") {
      const { mapping, missing } = matchColumns(f.headers, QUESTION_FIELDS, undefined, { loose: true });
      if (missing.length) throw new Error(t("eQuest"));
      Z.quest = f.rows.map((r) => Object.fromEntries(Object.entries(mapping).map(([k, h]) => [k, r[h]])));
      Z.questName = f.name;
      Z.items = {}; Z.outcome = "";
      questions();
    } else if (kind === "talk") {
      const { mapping } = matchColumns(f.headers, COMMENT_FIELDS, undefined, { loose: true });
      // without a known name, the column with the longest texts
      const long = (h) => f.rows.reduce((s, r) => s + String(r[h] ?? "").length, 0);
      mapping.comment_text ||= [...f.headers].sort((a, b) => long(b) - long(a))[0];
      Z.talk = f; Z.roles.talk = mapping;
    } else {
      const { mapping, missing } = matchColumns(f.headers, PLAN_FIELDS, undefined, { loose: true });
      if (missing.length) throw new Error(t("ePlans"));
      const plans = readPlans(f.rows.map((r) => Object.fromEntries(Object.entries(mapping).map(([k, h]) => [k, r[h]]))), t("planOne"));
      if (!plans.length) throw new Error(t("ePlans"));
      Z.plans = [...Z.plans.filter((p) => !p.file), ...plans.map((p, i) => ({ id: `f${Date.now()}${i}`, how: "chosen", seed: null, base: "before", owner: "", start: "", actions: [], file: f.name, ...p }))];
    }
    A.fail("");
    A.changed();
    if (!quiet) A.render();
    return true;
  } catch (e) { A.fail(t("eFile", { f: file.name, e: e.message })); return false; }
}

async function sample() {
  A.reset();
  const S = A.S;
  $("company").value = S.company = "Velatura";
  const get = async (n) => { const r = await fetch(n); if (!r.ok) throw new Error(`${n} ${r.status}`); return new File([await r.blob()], n.replace("sample_", "")); };
  try {
    const [q, now, before, talk, acts] = await Promise.all(["sample_survey_instrument.csv", "sample_survey_responses_wave2.csv", "sample_survey_responses.csv", "sample_survey_comments.csv", "sample_team_actions.csv"].map(get));
    for (const [k, f] of [["quest", q], ["now", now], ["before", before], ["talk", talk], ["acts", acts]]) if (!(await load(k, f, true))) return;
  } catch (e) { return A.fail(A.t("eFile", { f: "", e: e.message })); }
  S.sample = true; S.names = { now: "2027", before: "2026" };
  S.plans[0] = { ...S.plans[0], how: "draw", dimension: "Manager Support", name: A.t("samplePlan"), owner: "HR", start: "2026-09-01", actions: [{ what: A.t("sampleAct"), who: "HR", by: "2026-10-31", done: true }] };
  A.changed(); A.go("results");
}
const $ = (id) => document.getElementById(id);

export function start(app) {
  A = app;
  for (const kind of ["now", "before", "quest", "talk", "acts"]) {
    const drop = $(`drop-${kind}`), input = $(`file-${kind}`);
    input.addEventListener("change", (e) => { const f = e.target.files[0]; e.target.value = ""; if (f) load(kind, f); });
    drop.addEventListener("dragover", (e) => { e.preventDefault(); drop.classList.add("is-over"); });
    drop.addEventListener("dragleave", () => drop.classList.remove("is-over"));
    drop.addEventListener("drop", (e) => { e.preventDefault(); drop.classList.remove("is-over"); if (e.dataTransfer.files[0]) load(kind, e.dataTransfer.files[0]); });
  }
  $("sample").addEventListener("click", sample);
}

// ---- the check ------------------------------------------------------------------------------------------------------
function check() {
  const { S, t } = A, out = [], add = (level, text, more = "") => out.push({ level, text, more }), list = (xs, n = 6) => xs.slice(0, n).join(", ") + (xs.length > n ? ` ${t("andMore", { n: A.n(xs.length - n) })}` : "");
  const c = columnsOf(S.now, { ...S.roles.now });
  if (!A.sets().outcome.length) add("stop", t("k_outcome"));
  else if (A.res().engagement.score == null) add("stop", t("k_few", { m: A.MIN }));
  if (!A.sets().dims.length) add("look", t("k_dims"));
  if (!S.roles.now.team) add("look", t("k_team"));
  const guess = A.sets().outcome.length ? A.estimate() : null;
  if (guess) add(guess.rate ? "ok" : "look", t(guess.rate ? "k_staff" : "k_staffOver", { a: A.n(A.res().respondents), b: A.n(guess.people), d: A.date(guess.asOf) }));
  for (const h of S.now.headers.filter((x) => PERSONAL.test(normalise(x)))) add("look", t("k_personal", { d: h }));
  if (S.roles.now.id) {
    const seen = new Map(); for (const r of S.now.rows) { const v = String(r[S.roles.now.id] ?? "").trim(); if (v) seen.set(v, (seen.get(v) || 0) + 1); }
    const twice = [...seen.values()].filter((n) => n > 1).length; if (twice) add("look", t("k_twice", { n: A.n(twice) }));
  }
  if (c.wide.length) add("look", t("k_wide", { q: list(c.wide) }));
  const unread = Object.entries(c.unread).filter(([q]) => S.items[q]?.use); if (unread.length) add("look", t("k_unread", { q: list(unread.map(([q, n]) => `${q} (${n})`)) }));
  if (A.sets().outcome.length) for (const q of turnedQuestions(A.rows(), A.named(), A.sets().outcome)) if (!S.items[q].turned) add("look", t("k_turned", { q }), `<button type="button" class="s-btn is-small" data-turn="${A.esc(q)}">${A.esc(t("turnIt"))}</button>`);
  const groups = new Set(A.rows().map((r) => r.group)), hidden = groups.size - A.shown().size;
  if (S.roles.now.team && hidden) add("ok", t("k_hidden", { n: A.n(hidden), m: A.MIN }));
  if (S.before) {
    const p = A.pair(), answersOf = (rows) => JSON.stringify(rows.map((r) => [r.group, Object.values(r.items)]));
    if (S.now.rows.length === S.before.rows.length && !p.missing.length && answersOf(p.first) === answersOf(p.second)) add("look", t("k_same"));
    if (!p.sets.length) add("look", t("k_nothing"));
    else if (p.missing.length) add("look", t("k_missing", { q: list(p.missing) }));
    if (!p.both.length) add("look", t("k_noteams"));
    else if (p.gone.length || p.born.length) add("look", t("k_teams", { a: A.n(p.gone.length), b: A.n(p.born.length) }));
  }
  if (S.before && S.plans.length) {
    const known = new Set(A.pair().both), lost = [...new Set(S.plans.filter((p) => p.base === "before").flatMap((p) => Object.keys(p.role)))].filter((g) => !known.has(g));
    if (lost.length) add("look", t("k_planteams", { q: list(lost) }));
  }
  if (!out.some((x) => x.level !== "ok")) add("ok", t("k_fine"));
  return out;
}

export function render() {
  const { S, t, esc } = A, box = $("data-steps");
  for (const [k, name] of [["now", S.now?.name], ["before", S.before?.name], ["quest", S.questName], ["talk", S.talk?.name], ["acts", S.plans.find((p) => p.file)?.file]]) { $(`name-${k}`).textContent = name || ""; $(`drop-${k}`).classList.toggle("is-done", Boolean(name)); }
  $("sample-note").hidden = !S.sample;
  if (!S.now) {
    box.innerHTML = S.before ? `<div class="s-card"><p class="say">${esc(t("waitNext", { b: A.name("before") }))}</p></div>` : "";
    return;
  }
  const R = S.roles, opt = (hs, v, none) => `<option value="">${esc(none)}</option>${hs.map((h) => `<option ${h === v ? "selected" : ""}>${esc(h)}</option>`).join("")}`;
  const field = (which, key, label, none = t("notInFile")) => `<div class="s-field"><label for="r-${which}-${key}">${esc(label)}</label><select id="r-${which}-${key}" data-role="${which}.${key}">${opt((which === "talk" ? S.talk : S[which]).headers, R[which][key], none)}</select></div>`;
  const entries = Object.entries(S.items), dims = dimensions(S.items).map(([d]) => d), show = allQuestions ? entries : entries.slice(0, 12), found = check();
  box.innerHTML = `
  <div class="s-card"><h2><span class="s-step">2</span>${esc(t("s2"))}</h2><p class="s-sub">${esc(t("s2sub"))}</p>
    <div class="s-fields">${field("now", "team", t("rTeam"))}${field("now", "responded", t("rResponded"), t("allAnswered"))}${field("now", "enps", t("rEnps"))}
      <div class="s-field"><label for="r-outcome">${esc(t("rOutcome"))}</label><select id="r-outcome">${opt(dims, S.outcome, t("choose"))}</select></div>
      <div class="s-field"><label for="n-now">${esc(t("nName"))}</label><input id="n-now" data-name="now" value="${esc(S.names.now)}" placeholder="${esc(t("nNamePh"))}" maxlength="40"></div></div>
    ${S.before ? `<h3>${esc(t("beforeName"))}</h3><div class="s-fields">${field("before", "team", t("rTeam"))}${field("before", "responded", t("rResponded"), t("allAnswered"))}${field("before", "enps", t("rEnps"))}<div class="s-field"><label for="n-before">${esc(t("nName"))}</label><input id="n-before" data-name="before" value="${esc(S.names.before)}" maxlength="40"></div></div>` : ""}
    ${S.talk ? `<h3>${esc(t("vComments"))}</h3><div class="s-fields">${field("talk", "comment_text", t("rComment"))}${field("talk", "response_id", t("rWho"))}${field("talk", "question", t("rQuestion"))}</div>` : ""}</div>
  <div class="s-card"><h2><span class="s-step">3</span>${esc(t("s3", { n: A.n(entries.length) }))}</h2><p class="s-sub">${esc(t("s3sub"))}</p>
    <datalist id="dims">${dims.map((d) => `<option value="${esc(d)}">`).join("")}</datalist>
    <div class="s-table-wrap"><table class="s-table q-table cards"><tr><th class="l">${esc(t("qQuestion"))}</th><th class="l">${esc(t("qDim"))}</th><th>${esc(t("qTurned"))}</th><th>${esc(t("qUse"))}</th></tr>${show.map(([q, i]) => `<tr class="${i.use ? "" : "is-off"}"><td class="l" data-l="${esc(t("qQuestion"))}">${esc(i.wording || q)}${i.wording ? `<small>${esc(q)}</small>` : ""}</td><td class="l" data-l="${esc(t("qDim"))}"><input type="text" list="dims" data-dim="${esc(q)}" value="${esc(i.dim)}" aria-label="${esc(`${t("qDim")}: ${q}`)}"></td><td data-l="${esc(t("qTurned"))}"><input type="checkbox" data-turned="${esc(q)}" ${i.turned ? "checked" : ""} aria-label="${esc(`${t("qTurned")}: ${q}`)}"></td><td data-l="${esc(t("qUse"))}"><input type="checkbox" data-use="${esc(q)}" ${i.use ? "checked" : ""} aria-label="${esc(`${t("qUse")}: ${q}`)}"></td></tr>`).join("")}</table></div>
    ${entries.length > show.length ? `<div class="s-actions"><button type="button" class="s-btn is-small" id="all-q">${esc(t("showAll", { n: A.n(entries.length) }))}</button></div>` : ""}</div>
  <div class="s-card"><h2><span class="s-step">4</span>${esc(t("s4"))}</h2><ul class="checks">${found.map((x) => `<li><span class="s-pill is-${{ stop: "high", look: "medium", ok: "ok" }[x.level]}">${esc(t(`l_${x.level}`))}</span><p>${esc(x.text)} ${x.more}</p></li>`).join("")}</ul></div>
  <div class="s-card no-print"><h2>${esc(t("nextTitle"))}</h2><p class="s-sub">${esc(t("nextSub"))}</p><div class="s-actions"><button type="button" class="s-btn" id="next">${esc(t("nextBtn"))}</button></div></div>
  <div class="run"><button type="button" class="s-btn is-primary" data-go="results" ${A.ready() ? "" : "disabled"}>${esc(t("go"))}</button></div>`;

  const again = () => { A.changed(); render(); };
  box.querySelectorAll("[data-role]").forEach((s) => s.addEventListener("change", () => { const [w, k] = s.dataset.role.split("."); S.roles[w][k] = s.value; if (w === "now") questions(); again(); $(s.id)?.focus(); }));
  box.querySelectorAll("[data-name]").forEach((s) => s.addEventListener("change", () => { S.names[s.dataset.name] = s.value.trim(); A.changed(); }));
  $("r-outcome").addEventListener("change", (e) => { S.outcome = e.target.value; again(); });
  box.querySelectorAll("[data-dim]").forEach((s) => s.addEventListener("change", () => {
    const old = S.items[s.dataset.dim].dim; S.items[s.dataset.dim].dim = s.value.trim();
    if (old === S.outcome && !dimensions(S.items).some(([d]) => d === old)) S.outcome = s.value.trim();
    again();
  }));
  box.querySelectorAll("[data-turned]").forEach((s) => s.addEventListener("change", () => { S.items[s.dataset.turned].turned = s.checked; again(); }));
  box.querySelectorAll("[data-use]").forEach((s) => s.addEventListener("change", () => { S.items[s.dataset.use].use = s.checked; again(); }));
  box.querySelectorAll("[data-turn]").forEach((s) => s.addEventListener("click", () => { S.items[s.dataset.turn].turned = true; again(); }));
  $("all-q")?.addEventListener("click", () => { allQuestions = true; render(); });
  $("next").addEventListener("click", () => {
    if (!confirm(t("nextAsk"))) return;
    A.S = { ...S, sample: false, before: S.now, now: null, talk: null, names: { before: S.names.now, now: "" }, roles: { before: S.roles.now, now: {}, talk: {} },
      plans: S.plans.filter((p) => p.base === "now").map((p) => ({ ...p, base: "before" })) };
    A.changed(); render(); scrollTo({ top: 0 });
  });
}

// Recomputes with web/followup.js every case src/survey_followup.py computed, and fails at the first difference.
import { readFileSync } from "node:fs";
import * as f from "../../web/followup.js";
import { shownGroups } from "../../web/engine.js";
import { parseCsv } from "../../web/design/table.js";

const root = new URL("../../", import.meta.url);
const V = JSON.parse(readFileSync(new URL("tests/fixtures/followup_vectors.json", root)));
let checks = 0, failures = 0;
const fail = (w) => { failures++; if (failures <= 25) console.error("difference:", w); };
function compare(a, b, path) {
  if (b === null || typeof b !== "object") {
    checks++;
    if (typeof b === "number" && typeof a === "number") { if (!(Math.abs(a - b) <= 1e-9 * Math.max(1, Math.abs(b)))) fail(`${path}: ${a} vs ${b}`); }
    else if (a !== b) fail(`${path}: ${JSON.stringify(a)} vs ${JSON.stringify(b)}`);
    return;
  }
  if (a === null || typeof a !== "object") { checks++; fail(`${path}: ${JSON.stringify(a)} vs object`); return; }
  for (const k of new Set([...Object.keys(a), ...Object.keys(b)])) compare(a[k], b[k], `${path}.${k}`);
}
const load = (name, items) => parseCsv(readFileSync(new URL(`data/${name}`, root), "utf8")).rows.map((r) => ({
  group: r.team_id, responded: r.responded === "1", enps: r.enps === "" ? null : Number(r.enps),
  items: Object.fromEntries(items.map((i) => [i, r[i] === "" ? null : Number(r[i])])) }));
for (const c of V.cases) {
  const items = [...new Set(c.sets.flatMap(([, i]) => i))], set = Object.fromEntries(c.sets);
  const [a, b] = c.source ? [load("survey_responses.csv", items), load("survey_responses_wave2.csv", items)] : [c.first, c.second];
  const teams = f.teamChanges(a, b, c.target, set[c.target]), eligible = Object.keys(c.role).filter((t) => c.role[t] !== "other_plan").sort();
  const n = Object.values(c.role).filter((r) => r === "plan").length;
  compare({ changes: f.changes(a, b, c.sets), teams, rebound: f.rebound(teams, new Set(Object.keys(c.role).filter((t) => c.role[t] === "plan"))),
    plan: f.evaluatePlan(teams, c.role), similar: f.evaluatePlan(teams, c.role, "similar"),
    smallest: f.smallestEffect(a, c.target, set[c.target], n, eligible.length - n), draw: f.draw(eligible, 2026),
    turned: f.turnedQuestions(a, c.sets, set.engagement),
    standing: Object.fromEntries([...shownGroups(b)].sort().slice(0, 6).map((t) => [t, f.standing(b, t, c.sets)])) }, c.result, c.name);
}
console.log(`${checks - failures} of ${checks} values agree with Python in ${V.cases.length} cases`);
process.exit(failures ? 1 : 0);

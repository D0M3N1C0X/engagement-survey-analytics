// Two surveys side by side and the effect of a plan, the same as src/survey_followup.py: tests/js/check_followup.mjs
// recomputes every Python case and fails at the first difference. Teams are compared, never people.
import { MIN_GROUP, answers, generator, mean, share, shownGroups } from "./engine.js";

const REPS = 1000, SEED = 31, FALSE_FLAGS = 0.10, CALIPER = 0.10;
export const MIN_SIDE = 3;
const sum = (xs) => xs.reduce((s, x) => s + x, 0);
const byName = (a, b) => (a < b ? -1 : a > b ? 1 : 0);

// ---------------------------------------------------------------- distributions (statlib.py)
function erfc(x) {                                     // continued fraction and series, to double precision
  const z = Math.abs(x);
  let v;
  if (z < 2.5) { let t = z, s = z; for (let n = 1; n < 200 && Math.abs(t) > 1e-17 * Math.abs(s); n++) { t *= (-z * z) / n; s += t / (2 * n + 1); } v = 1 - (2 / Math.sqrt(Math.PI)) * s; }
  else { let f = 0; for (let k = 120; k > 0; k--) f = k / 2 / (z + f); v = Math.exp(-z * z) / Math.sqrt(Math.PI) / (z + f); }
  return x < 0 ? 2 - v : v;
}
const twoSidedP = (z) => erfc(Math.abs(z) / Math.SQRT2);
function lgamma(x) {
  if (x < 12) return lgamma(x + 1) - Math.log(x);
  const i = 1 / x, q = i * i;
  return (x - 0.5) * Math.log(x) - x + 0.5 * Math.log(2 * Math.PI) + i * (1 / 12 - q * (1 / 360 - q * (1 / 1260 - q * (1 / 1680 - q * (1 / 1188 - (q * 691) / 360360)))));
}
function betacf(a, b, x) {
  const tiny = 1e-300, qab = a + b, qap = a + 1, qam = a - 1, safe = (v) => (Math.abs(v) > tiny ? v : tiny);
  let c = 1, d = 1 / safe(1 - (qab * x) / qap), h = d;
  for (let m = 1; m < 300; m++) {
    const m2 = 2 * m;
    for (const aa of [(m * (b - m) * x) / ((qam + m2) * (a + m2)), (-(a + m) * (qab + m) * x) / ((a + m2) * (qap + m2))]) {
      d = 1 / safe(1 + aa * d); c = safe(1 + aa / c); h *= d * c;
    }
    if (Math.abs(d * c - 1) < 1e-14) break;
  }
  return h;
}
function tCdf(t, df) {
  if (t === 0) return 0.5;
  const x = df / (df + t * t), a = df / 2, b = 0.5;
  const front = Math.exp(lgamma(a + b) - lgamma(a) - lgamma(b) + a * Math.log(x) + b * Math.log(1 - x));
  const ib = x < (a + 1) / (a + b + 2) ? (front * betacf(a, b, x)) / a : 1 - (front * betacf(b, a, 1 - x)) / b;
  return t > 0 ? 1 - ib / 2 : ib / 2;
}
export function tQuantile(p, df) {
  let lo = -1e3, hi = 1e3;
  for (let i = 0; i < 200; i++) { const mid = (lo + hi) / 2; if (tCdf(mid, df) < p) lo = mid; else hi = mid; }
  return (lo + hi) / 2;
}

// ---------------------------------------------------------------- the company
function value(r, name, items) {
  if (name === "enps") return r.enps == null ? null : r.enps >= 9 ? 1 : r.enps <= 6 ? -1 : 0;
  return share(answers(r, items));
}
function byTeam(rows, name, items) {
  const out = new Map();
  for (const r of rows) {
    if (!r.responded) continue;
    const v = value(r, name, items);
    if (v == null) continue;
    if (!out.has(r.group)) out.set(r.group, []);
    out.get(r.group).push(v);
  }
  return out;
}
const pOf = (change, se) => (se > 1e-12 ? twoSidedP(change / se) : Math.abs(change) < 1e-12 ? 1 : 0);

function difference(a, b) {
  if (!a.size || !b.size) return null;
  const cell = (m, t) => { const xs = m.get(t) || []; return [sum(xs), xs.length]; };
  const cells = [...new Set([...a.keys(), ...b.keys()])].sort(byName).map((t) => [...cell(a, t), ...cell(b, t)]);
  const col = (i) => sum(cells.map((c) => c[i])), before = col(0) / col(1), after = col(2) / col(3);
  const out = { before, after, change: after - before, people: [col(1), col(3)], teams: cells.length, ci: null, p: null };
  if (cells.length < 2) return out;
  const index = generator(SEED), draws = [];
  for (let r = 0; r < REPS; r++) {
    let s1 = 0, n1 = 0, s2 = 0, n2 = 0;
    for (let i = 0; i < cells.length; i++) { const c = cells[index(cells.length)]; s1 += c[0]; n1 += c[1]; s2 += c[2]; n2 += c[3]; }
    if (n1 && n2) draws.push(s2 / n2 - s1 / n1);
  }
  draws.sort((x, y) => x - y);
  const m = mean(draws), se = Math.sqrt(sum(draws.map((d) => (d - m) ** 2)) / (draws.length - 1));
  out.ci = [draws[Math.floor(0.025 * (draws.length - 1))], draws[Math.ceil(0.975 * (draws.length - 1))]];
  out.p = pOf(out.change, se);
  return out;
}
function holm(ps) {
  const order = ps.map((_, i) => i).sort((a, b) => ps[a] - ps[b]), out = [];
  let worst = 0;
  order.forEach((i, rank) => { worst = Math.max(worst, Math.min(1, ps[i] * (ps.length - rank))); out[i] = worst; });
  return out;
}
export function changes(first, second, sets) {
  const only = (m, keys) => new Map([...m].filter(([t]) => keys.has(t)));
  const out = sets.map(([name, items]) => {
    const a = byTeam(first, name, items), b = byTeam(second, name, items), d = difference(a, b);
    if (!d) return { measure: name, before: null, after: null };
    const both = new Set([...a.keys()].filter((t) => b.has(t))), same = both.size ? difference(only(a, both), only(b, both)) : null;
    return { measure: name, ...d, same_teams: same ? same.change : null, teams_in_both: both.size };
  });
  const tested = out.filter((r) => r.p != null), adjusted = holm(tested.map((r) => r.p));
  tested.forEach((r, i) => {
    const outside = r.ci[0] > 0 || r.ci[1] < 0;
    r.p_adjusted = adjusted[i];
    r.verdict = r.p_adjusted < 0.05 && outside ? "clear" : outside ? "possible" : "none";
  });
  return out;
}

// ---------------------------------------------------------------- the teams
function withinVariance(waves) {
  let ss = 0, df = 0;
  for (const w of waves) for (const xs of w.values()) if (xs.length > 1) { const m = mean(xs); ss += sum(xs.map((x) => (x - m) ** 2)); df += xs.length - 1; }
  return df ? ss / df : null;
}
export function teamChanges(first, second, name, items) {
  const a = byTeam(first, name, items), b = byTeam(second, name, items), s2 = shownGroups(second), v = withinVariance([a, b]);
  const out = [];
  for (const t of [...shownGroups(first)].filter((g) => s2.has(g)).sort(byName)) {
    const xs = a.get(t) || [], ys = b.get(t) || [];
    if (xs.length < MIN_GROUP || ys.length < MIN_GROUP) continue;
    const before = mean(xs), after = mean(ys), change = after - before, se = Math.sqrt(v * (1 / xs.length + 1 / ys.length));
    out.push({ group: t, before, after, change, se, p: pOf(change, se), people: [xs.length, ys.length] });
  }
  const order = out.map((_, i) => i).sort((x, y) => out[x].p - out[y].p);
  let last = -1;
  order.forEach((i, k) => { if (out[i].p <= (FALSE_FLAGS * (k + 1)) / out.length) last = k; });
  const keep = new Set(order.slice(0, last + 1));
  out.forEach((r, i) => { r.moved = keep.has(i); });
  return out;
}
const byStart = (a, b) => a.before - b.before || byName(a.group, b.group);
export function rebound(teams, leaveOut = new Set()) {
  const ranked = teams.filter((t) => !leaveOut.has(t.group)).sort(byStart), n = ranked.length, k = Math.floor(n / 3);
  if (n < 9) return null;
  return [[0, k], [k, n - k], [n - k, n]].map(([lo, hi]) => { const g = ranked.slice(lo, hi); return { teams: g.length, before: mean(g.map((t) => t.before)), change: mean(g.map((t) => t.change)) }; });
}

// One team against the company: above or below only when the gap is larger than chance explains, allowing for how many
// measures the page shows.
export function standing(rows, team, sets) {
  const out = [];
  for (const [name, items] of sets) {
    const scores = byTeam(rows, name, items), mine = scores.get(team) || [];
    if (mine.length < MIN_GROUP) continue;
    const company = mean([...scores.values()].flat()), score = mean(mine), gap = score - company;
    out.push({ measure: name, score, company, gap, p: pOf(gap, Math.sqrt(withinVariance([scores]) / mine.length)) });
  }
  for (const r of out) r.stands = r.p * out.length >= 0.05 ? "none" : r.gap > 0 ? "above" : "below";
  return out;
}

// ---------------------------------------------------------------- the plan
function matched(plan, others) {
  const left = [...others].sort((a, b) => byName(a.group, b.group)), kept = [], out = [], gap = (t, p) => Math.abs(t.before - p.before);
  for (const p of [...plan].sort(byStart)) {
    if (!left.length) break;
    const best = left.reduce((x, t) => (gap(t, p) < gap(x, p) ? t : x));
    if (gap(best, p) <= CALIPER) { kept.push(p); out.push(best); left.splice(left.indexOf(best), 1); }
  }
  return [kept, out];
}
const side = (ts) => (ts.length ? { teams: ts.length, before: mean(ts.map((t) => t.before)), after: mean(ts.map((t) => t.after)), change: mean(ts.map((t) => t.change)) } : null);

// role: { team: "plan" | "waiting" | "other_plan" }. Against the waiting teams when there are enough, otherwise against
// teams that started from a similar score: weaker, because nobody drew who got the plan.
export function evaluatePlan(teams, role, against) {
  const is = (k) => teams.filter((t) => role[t.group] === k), waiting = is("waiting"), all = is("plan");
  const kind = against || (waiting.length >= MIN_SIDE ? "waiting" : "similar");
  const [plan, other] = kind === "similar" ? matched(all, teams.filter((t) => !role[t.group])) : [all, waiting];
  const out = { against: kind, all_plan: side(all), plan: side(plan), comparison: side(other), effect: null, ci: null, verdict: "too_few" };
  if (plan.length < MIN_SIDE || other.length < MIN_SIDE) return out;
  out.effect = out.plan.change - out.comparison.change;
  const parts = [plan, other].map((s) => { const m = mean(s.map((t) => t.change)); return [sum(s.map((t) => (t.change - m) ** 2)) / (s.length - 1) / s.length, s.length - 1]; });
  const se = Math.sqrt(parts[0][0] + parts[1][0]);
  if (se < 1e-12) return out;
  const half = tQuantile(0.975, se ** 4 / sum(parts.map(([v, d]) => (v * v) / d))) * se;
  out.ci = [out.effect - half, out.effect + half];
  out.verdict = out.ci[0] > 0 ? "better" : out.ci[1] < 0 ? "worse" : "unclear";
  return out;
}
// The true effect a pilot of this size would detect four times in five, from the noise of the survey alone.
export function smallestEffect(rows, name, items, plan, waiting) {
  if (Math.min(plan, waiting) < MIN_SIDE) return null;
  const scores = byTeam(rows, name, items), v = withinVariance([scores]);
  const sizes = [...shownGroups(rows)].map((t) => (scores.get(t) || []).length).filter((n) => n >= MIN_GROUP);
  if (v == null || !sizes.length) return null;
  return (1.959963984540054 + 0.8416212335729143) * Math.sqrt(2 * v * mean(sizes.map((n) => 1 / n)) * (1 / plan + 1 / waiting));
}
// The eligible teams in a fixed order, shuffled from a seed anyone can repeat; the first half starts now.
export function draw(teams, seed) {
  const order = [...teams].sort(byName), index = generator(seed);
  for (let i = order.length - 1; i > 0; i--) { const j = index(i + 1); [order[i], order[j]] = [order[j], order[i]]; }
  const half = Math.ceil(order.length / 2);
  return { plan: order.slice(0, half).sort(byName), waiting: order.slice(half).sort(byName) };
}
// Questions whose answers run against engagement: usually worded the other way round. The page asks before turning them.
export function turnedQuestions(rows, sets, outcome) {
  const out = [];
  for (const [, items] of sets) for (const i of items) {
    const xs = [], ys = [], rest = outcome.filter((o) => o !== i);
    for (const r of rows) { if (!r.responded || !r.items[i]) continue; const e = answers(r, rest); if (e.length) { xs.push(r.items[i]); ys.push(mean(e)); } }
    if (xs.length < 30) continue;
    const mx = mean(xs), my = mean(ys), den = Math.sqrt(sum(xs.map((x) => (x - mx) ** 2)) * sum(ys.map((y) => (y - my) ** 2)));
    if (den && sum(xs.map((x, k) => (x - mx) * (ys[k] - my))) / den < -0.10) out.push(i);
  }
  return out;
}

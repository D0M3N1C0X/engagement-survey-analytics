"""
Two surveys set side by side, and whether an action plan worked: the reference for web/followup.js.

  changes()        what moved between two surveys, company-wide, with an interval that resamples whole teams
  team_changes()   which teams moved more than chance explains
  evaluate_plan()  the plan's teams against teams that had none: the only comparison that says anything about the plan
  smallest_effect() and draw()   for the year before: how big an effect a pilot could see, and which teams start first

Teams are compared, never people: nobody is followed from one survey to the next. The module 5 read-out makes the same
comparison with a bootstrap over teams; here the interval is Welch's t, which needs no random numbers, holds up better
with few teams, and which anyone can redo in Excel with T.TEST.

    python3 src/survey_followup.py    writes tests/fixtures/followup_vectors.json
"""

from __future__ import annotations

import csv
import json
import math
import random

from statlib import mean, t_quantile, two_sided_p
from surveylib import DATA, MIN_GROUP, ROOT
from tool_reference import repo_case, share, shown_groups

VECTORS = ROOT / "tests" / "fixtures" / "followup_vectors.json"
REPS, SEED = 1000, 31
FALSE_FLAGS = 0.10          # of the teams flagged as moved, the share allowed to be chance (Benjamini-Hochberg)
MIN_SIDE = 3                # teams on each side below which a plan is not evaluated
CALIPER = 0.10              # how far apart the starting scores of a matched pair may be


def generator(seed: int):
    """xorshift32, the generator the page uses: index(n) is a whole number below n."""
    state = (seed & 0xFFFFFFFF) or SEED

    def index(n: int) -> int:
        nonlocal state
        state ^= (state << 13) & 0xFFFFFFFF
        state ^= state >> 17
        state ^= (state << 5) & 0xFFFFFFFF
        return state % n
    return index


def answers(row: dict, items: list[str]) -> float | None:
    return share([row["items"][i] for i in items if row["items"].get(i)])


def value(row: dict, name: str, items: list[str]) -> float | None:
    """One respondent's score: the favourable share of a set of questions, or their weight in the eNPS (+1, 0, -1)."""
    if name == "enps":
        e = row.get("enps")
        return None if e is None else 1.0 if e >= 9 else -1.0 if e <= 6 else 0.0
    return answers(row, items)


def by_team(rows: list[dict], name: str, items: list[str]) -> dict[str, list[float]]:
    out: dict[str, list[float]] = {}
    for r in rows:
        if r["responded"] and (v := value(r, name, items)) is not None:
            out.setdefault(r["group"], []).append(v)
    return out


# ------------------------------------------------------------------ the company

def _difference(a: dict[str, list[float]], b: dict[str, list[float]]) -> dict | None:
    """Mean of b minus mean of a, resampling teams: a team drawn brings its answers to both surveys."""
    if not a or not b:
        return None
    teams = sorted(set(a) | set(b))
    cells = [(sum(a.get(t, [])), len(a.get(t, [])), sum(b.get(t, [])), len(b.get(t, []))) for t in teams]
    before = sum(c[0] for c in cells) / sum(c[1] for c in cells)
    after = sum(c[2] for c in cells) / sum(c[3] for c in cells)
    out = {"before": before, "after": after, "change": after - before, "people": [sum(c[1] for c in cells), sum(c[3] for c in cells)],
           "teams": len(teams), "ci": None, "p": None}
    if len(teams) < 2:
        return out
    index, draws = generator(SEED), []
    for _ in range(REPS):
        s1 = n1 = s2 = n2 = 0.0
        for _ in range(len(cells)):
            c = cells[index(len(cells))]
            s1, n1, s2, n2 = s1 + c[0], n1 + c[1], s2 + c[2], n2 + c[3]
        if n1 and n2:
            draws.append(s2 / n2 - s1 / n1)
    draws.sort()
    m = mean(draws)
    se = math.sqrt(sum((d - m) ** 2 for d in draws) / (len(draws) - 1))
    out["ci"] = [draws[math.floor(0.025 * (len(draws) - 1))], draws[math.ceil(0.975 * (len(draws) - 1))]]
    out["p"] = two_sided_p(out["change"] / se) if se > 1e-12 else 1.0 if abs(out["change"]) < 1e-12 else 0.0
    return out


def holm(ps: list[float]) -> list[float]:
    """Holm's adjustment: with nine questions asked at once, one in nine should not count as news by luck."""
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    out, worst = [0.0] * len(ps), 0.0
    for rank, i in enumerate(order):
        worst = max(worst, min(1.0, ps[i] * (len(ps) - rank)))
        out[i] = worst
    return out


def changes(first: list[dict], second: list[dict], sets: list[tuple[str, list[str]]]) -> list[dict]:
    """One line per measure. clear: beyond chance also after allowing for how many measures were looked at; possible:
    the interval leaves zero out but the allowance does not; none: chance explains it."""
    out = []
    for name, items in sets:
        a, b = by_team(first, name, items), by_team(second, name, items)
        d = _difference(a, b)
        if d is None:
            out.append({"measure": name, "before": None, "after": None})
            continue
        both = set(a) & set(b)
        same = _difference({t: a[t] for t in both}, {t: b[t] for t in both}) if both else None
        out.append({"measure": name, **d, "same_teams": same["change"] if same else None, "teams_in_both": len(both)})
    tested = [r for r in out if r.get("p") is not None]
    for r, p in zip(tested, holm([r["p"] for r in tested]), strict=True):
        r["p_adjusted"] = p
        outside = r["ci"][0] > 0 or r["ci"][1] < 0
        r["verdict"] = "clear" if p < 0.05 and outside else "possible" if outside else "none"
    return out


# ------------------------------------------------------------------ the teams

def within_variance(waves: list[dict[str, list[float]]]) -> float | None:
    """How much people in the same team differ, pooled over every team of both surveys: one team's own spread, from five
    or ten answers, is too rough to judge its change by."""
    ss, df = 0.0, 0
    for wave in waves:
        for xs in wave.values():
            if len(xs) > 1:
                m = mean(xs)
                ss += sum((x - m) ** 2 for x in xs)
                df += len(xs) - 1
    return ss / df if df else None


def benjamini_hochberg(ps: list[float], q: float) -> list[bool]:
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    last = max((k for k, i in enumerate(order) if ps[i] <= q * (k + 1) / len(ps)), default=-1)
    keep = set(order[:last + 1])
    return [i in keep for i in range(len(ps))]


def team_changes(first: list[dict], second: list[dict], name: str, items: list[str]) -> list[dict]:
    """Every team shown in both surveys: its score in each, the change, and whether it moved more than chance explains."""
    a, b = by_team(first, name, items), by_team(second, name, items)
    shown = shown_groups(first) & shown_groups(second)
    var = within_variance([a, b])
    out = []
    for t in sorted(shown):
        xs, ys = a.get(t, []), b.get(t, [])
        if len(xs) < MIN_GROUP or len(ys) < MIN_GROUP:
            continue
        change = mean(ys) - mean(xs)
        se = math.sqrt(var * (1 / len(xs) + 1 / len(ys)))
        p = two_sided_p(change / se) if se > 1e-12 else 1.0 if abs(change) < 1e-12 else 0.0
        out.append({"group": t, "before": mean(xs), "after": mean(ys), "change": change, "se": se, "p": p,
                    "people": [len(xs), len(ys)]})
    for r, moved in zip(out, benjamini_hochberg([r["p"] for r in out], FALSE_FLAGS), strict=True):
        r["moved"] = moved
    return out


def rebound(teams: list[dict], leave_out: set[str] = frozenset()) -> list[dict] | None:
    """Average change of the lowest, middle and highest third by the first survey's score. Where the lowest rise and the
    highest fall with nothing done, a part of every low score was bad luck."""
    ranked = sorted((t for t in teams if t["group"] not in leave_out), key=lambda t: (t["before"], t["group"]))
    n = len(ranked)
    if n < 9:
        return None
    cut = [0, n // 3, n - n // 3, n]
    return [{"teams": hi - lo, "before": mean([t["before"] for t in ranked[lo:hi]]),
             "change": mean([t["change"] for t in ranked[lo:hi]])} for lo, hi in zip(cut, cut[1:], strict=False)]


def standing(rows: list[dict], team: str, sets: list[tuple[str, list[str]]]) -> list[dict]:
    """One team against the company, measure by measure. above or below only when the gap is larger than chance explains
    after allowing for how many measures the page shows; otherwise none, and the page says so."""
    out = []
    for name, items in sets:
        scores = by_team(rows, name, items)
        mine, every = scores.get(team, []), [x for xs in scores.values() for x in xs]
        if len(mine) < MIN_GROUP:
            continue
        gap, se = mean(mine) - mean(every), math.sqrt(within_variance([scores]) / len(mine))
        p = two_sided_p(gap / se) if se > 1e-12 else 1.0 if abs(gap) < 1e-12 else 0.0
        out.append({"measure": name, "score": mean(mine), "company": mean(every), "gap": gap, "p": p})
    for r in out:
        r["stands"] = "none" if r["p"] * len(out) >= 0.05 else "above" if r["gap"] > 0 else "below"
    return out


# ------------------------------------------------------------------ the plan

def matched(plan: list[dict], others: list[dict]) -> tuple[list[dict], list[dict]]:
    """Pairs of teams: each plan team with the unused team without a plan whose starting score is nearest, if near
    enough. A plan team with no such partner is left out of the comparison, not compared with whoever is left."""
    left, kept, out = sorted(others, key=lambda t: t["group"]), [], []
    for p in sorted(plan, key=lambda t: (t["before"], t["group"])):
        if not left:
            break
        best = min(left, key=lambda t: abs(t["before"] - p["before"]))
        if abs(best["before"] - p["before"]) <= CALIPER:
            kept.append(p)
            out.append(best)
            left.remove(best)
    return kept, out


def _side(teams: list[dict]) -> dict | None:
    if not teams:
        return None
    return {"teams": len(teams), "before": mean([t["before"] for t in teams]), "after": mean([t["after"] for t in teams]),
            "change": mean([t["change"] for t in teams])}


def evaluate_plan(teams: list[dict], role: dict[str, str], against: str | None = None) -> dict:
    """role: team -> "plan", "waiting" (would have had it too, and has not yet) or "other_plan" (on another plan for the
    same thing: neither side). Against the waiting teams when there are enough; otherwise against teams that started
    from a similar score, which is weaker and says so."""
    plan = [t for t in teams if role.get(t["group"]) == "plan"]
    waiting = [t for t in teams if role.get(t["group"]) == "waiting"]
    others = [t for t in teams if role.get(t["group"]) is None]
    kind = against or ("waiting" if len(waiting) >= MIN_SIDE else "similar")
    every, side = _side(plan), waiting
    if kind == "similar":
        plan, side = matched(plan, others)
    out = {"against": kind, "all_plan": every, "plan": _side(plan), "comparison": _side(side), "effect": None, "ci": None, "verdict": "too_few"}
    if len(plan) < MIN_SIDE or len(side) < MIN_SIDE:
        return out
    out["effect"] = out["plan"]["change"] - out["comparison"]["change"]
    parts = []
    for s in (plan, side):
        m = mean([t["change"] for t in s])
        parts.append((sum((t["change"] - m) ** 2 for t in s) / (len(s) - 1) / len(s), len(s) - 1))
    se = math.sqrt(sum(v for v, _ in parts))
    if se < 1e-12:
        return out
    df = se ** 4 / sum(v * v / d for v, d in parts)
    half = t_quantile(0.975, df) * se
    out["ci"] = [out["effect"] - half, out["effect"] + half]
    out["verdict"] = "better" if out["ci"][0] > 0 else "worse" if out["ci"][1] < 0 else "unclear"
    return out


def smallest_effect(rows: list[dict], name: str, items: list[str], plan: int, waiting: int) -> float | None:
    """The true effect a pilot of this size would detect four times in five, from the noise of the first survey alone.
    Teams also change for their own reasons, so the real figure is higher."""
    if min(plan, waiting) < MIN_SIDE:
        return None
    scores = by_team(rows, name, items)
    var = within_variance([scores])
    sizes = [len(scores[t]) for t in shown_groups(rows) if len(scores.get(t, [])) >= MIN_GROUP]
    if var is None or not sizes:
        return None
    one = 2 * var * mean([1 / n for n in sizes])
    return (1.959963984540054 + 0.8416212335729143) * math.sqrt(one * (1 / plan + 1 / waiting))


def draw(teams: list[str], seed: int) -> dict:
    """The eligible teams in a fixed order, shuffled from a seed anyone can repeat; the first half starts now."""
    order, index = sorted(teams), generator(seed)
    for i in range(len(order) - 1, 0, -1):
        j = index(i + 1)
        order[i], order[j] = order[j], order[i]
    half = (len(order) + 1) // 2
    return {"plan": sorted(order[:half]), "waiting": sorted(order[half:])}


def turned_questions(rows: list[dict], sets: list[tuple[str, list[str]]], outcome: list[str]) -> list[str]:
    """Questions whose answers run against engagement: usually worded the other way round ("I often think of leaving"),
    and then a high answer is bad news. The page asks before turning them."""
    out = []
    for _name, items in sets:
        for i in items:
            pairs = [(r["items"][i], mean(e)) for r in rows if r["responded"] and r["items"].get(i)
                     and (e := [r["items"][o] for o in outcome if o != i and r["items"].get(o)])]
            if len(pairs) < 30:
                continue
            mx, my = mean([p[0] for p in pairs]), mean([p[1] for p in pairs])
            sxy = sum((x - mx) * (y - my) for x, y in pairs)
            den = math.sqrt(sum((x - mx) ** 2 for x, _ in pairs) * sum((y - my) ** 2 for _, y in pairs))
            if den and sxy / den < -0.10:
                out.append(i)
    return out


# ------------------------------------------------------------------ vectors

def second_wave(dims: dict[str, list[str]], outcome: list[str]) -> list[dict]:
    items = [*sum(dims.values(), []), *outcome]
    with (DATA / "survey_responses_wave2.csv").open(encoding="utf-8", newline="") as fh:
        return [{"group": r["team_id"], "responded": r["responded"] == "1", "enps": int(r["enps"]) if r["enps"] else None,
                 "items": {i: int(r[i]) if r[i] else None for i in items}} for r in csv.DictReader(fh)]


def roles() -> dict[str, str]:
    with (DATA / "team_actions.csv").open(encoding="utf-8", newline="") as fh:
        return {r["team_id"]: "plan" if r["action"] == "1" else "waiting" for r in csv.DictReader(fh) if r["eligible"] == "1"}


def everything(first, second, sets, role, target) -> dict:
    items = dict(sets)[target]
    teams = team_changes(first, second, target, items)
    outcome = dict(sets)["engagement"]
    eligible = sorted(t for t, r in role.items() if r in ("plan", "waiting"))
    n = sum(1 for r in role.values() if r == "plan")
    return {"changes": changes(first, second, sets), "teams": teams, "rebound": rebound(teams, {t for t, r in role.items() if r == "plan"}),
            "plan": evaluate_plan(teams, role), "similar": evaluate_plan(teams, role, "similar"),
            "smallest": smallest_effect(first, target, items, n, len(eligible) - n), "draw": draw(eligible, 2026),
            "turned": turned_questions(first, sets, outcome),
            "standing": {t: standing(second, t, sets) for t in sorted(shown_groups(second))[:6]}}


def random_case(rng: random.Random, k: int):
    teams = [f"T{t:02d}" for t in range([1, 4, 14, 30, 45][k % 5])]
    sets = [("engagement", ["e1", "e2"]), ("D1", ["a1", "a2", "a3"]), ("D2", ["b1"]), ("enps", [])]
    size, role = [9, 16, 4][k % 3], {}
    level = {t: rng.gauss(0, 0.5) for t in teams}
    for t in teams:
        role[t] = rng.choice(["plan", "waiting", "other_plan", None, None])
    role = {t: r for t, r in role.items() if r}

    def wave(shift):
        rows = []
        for t in teams:
            if rng.random() < 0.07:
                continue
            for _ in range(max(1, size + rng.randint(-3, 3))):
                here = rng.random() < 0.8
                x = level[t] + rng.gauss(0, 0.7) + (shift if role.get(t) == "plan" else 0)
                pick = lambda s, x=x, here=here: max(1, min(5, round(3.2 + s * x + rng.gauss(0, 0.8)))) if here and rng.random() > 0.04 else None
                rows.append({"group": t, "responded": here, "enps": max(0, min(10, round(7 + 2 * x))) if here else None,
                             "items": {"e1": pick(1), "e2": pick(1), "a1": pick(1), "a2": pick(1), "a3": pick(1), "b1": pick(-1)}})
        return rows
    return wave(0), wave(0.6), sets, role


def settled(x):
    """Ten significant digits: the last ones depend on the processor and on how each Python version adds."""
    if isinstance(x, float):
        return float(f"{x:.10g}") if abs(x) > 1e-12 else 0.0
    if isinstance(x, dict):
        return {k: settled(v) for k, v in x.items()}
    return [settled(v) for v in x] if isinstance(x, (list, tuple)) else x


def write_vectors() -> int:
    first, dims, outcome = repo_case()
    second = second_wave(dims, outcome)
    sets = [("engagement", outcome), *dims.items(), ("enps", [])]
    cases = [{"name": "repository data", "source": "data", "sets": sets, "role": roles(), "target": "Manager Support",
              "result": settled(everything(first, second, sets, roles(), "Manager Support"))}]
    rng = random.Random(2027)
    for k in range(25):
        a, b, sets, role = random_case(rng, k)
        cases.append({"name": f"random {k + 1}", "first": a, "second": b, "sets": sets, "role": role, "target": "D1",
                      "result": settled(everything(a, b, sets, role, "D1"))})
    VECTORS.write_text(json.dumps({"cases": cases}, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8")
    return len(cases)


if __name__ == "__main__":
    print(f"     tests/fixtures/followup_vectors.json ({write_vectors()} cases)")

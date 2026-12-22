"""
Module 7 - The same claims on a real survey.

Everything before this section runs on synthetic answers, where the truth is known because it was planted. That
grades the method; it cannot show that real surveys behave this way. This module puts four claims of the read-out
to a survey nobody here designed: the UK Civil Service People Survey, 2009 to 2024, published by organisation by
the Cabinet Office under the Open Government Licence.

The unit is the organisation (a department or an agency), never a person: the published file has no individual
answers, so reliability, structure and translation checks (section 6) cannot be repeated on it. Figures are read
from a snapshot in data/public/csps, built and checked by src/fetch_csps.py; its checksum is pinned below and the
pipeline refuses a file that does not match.
"""

from __future__ import annotations

import csv
import hashlib
import random
from math import fsum

import viz
from analysis_drivers import build_matrix
from analysis_nonresponse import estimate
from analysis_waves import evaluate
from statlib import mean, pearson, quantile, relative_weights
from surveylib import (
    DATA,
    DIMENSION_ORDER,
    FIGURES,
    driver_items,
    load_instrument,
    load_responses,
    md_table,
    outcome_items,
    respondents,
)

SOURCE = DATA / "public" / "csps" / "organisations.csv"
SHA256 = "913dc20e3f54e2998c1e46f4d27a34c3826b51849a3a4b2d63327f0ecd395f0c"

THEMES = {"leadership_change": "Leadership and managing change", "my_work": "My work",
          "objectives_purpose": "Objectives and purpose", "resources_workload": "Resources and workload",
          "inclusion_treatment": "Inclusion and fair treatment", "learning_development": "Learning and development",
          "my_team": "My team", "my_manager": "My manager", "pay_benefits": "Pay and benefits"}
REPS, WEIGHT_REPS, SEED = 1000, 120, 53
BIG_MOVE = 10                    # points of engagement in a year: re-read the link between changes without them


def load(path=SOURCE) -> list[dict]:
    """One row per organisation and year; empty where a year did not publish the measure."""
    if hashlib.sha256(path.read_bytes()).hexdigest() != SHA256:
        raise ValueError(f"{path.name} is not the snapshot the read-out was written on: rebuild it with fetch_csps.py")
    with path.open(encoding="utf-8", newline="") as fh:
        rows = [{k: v if k in ("org", "organisation") else int(v) if k == "year" else float(v) if v else None
                 for k, v in r.items()} for r in csv.DictReader(fh)]
    for r in rows:
        r["leave"] = None if r["leave_asap"] is None else r["leave_asap"] + r["leave_12m"]
    return rows


def within_year(rows: list[dict], key: str) -> list[float]:
    """Each value less that year's average organisation, so that no result is just the whole service moving."""
    years: dict[int, list[float]] = {}
    for r in rows:
        years.setdefault(r["year"], []).append(r[key])
    centre = {y: fsum(v) / len(v) for y, v in years.items()}
    return [r[key] - centre[r["year"]] for r in rows]


def resample(rows: list[dict], statistic, reps: int = REPS) -> list[float]:
    """`statistic` recomputed on resampled organisations, each with all its years, as rows of the original list."""
    rng = random.Random(SEED)
    members: dict[str, list[int]] = {}
    for i, r in enumerate(rows):
        members.setdefault(r["org"], []).append(i)
    orgs = list(members)
    return [statistic([i for o in rng.choices(orgs, k=len(orgs)) for i in members[o]]) for _ in range(reps)]


def interval(draws: list[float], tail: float = 0.025) -> tuple[float, float]:
    return quantile(sorted(draws), tail), quantile(sorted(draws), 1 - tail)


def drivers(rows: list[dict]) -> dict:
    """Section 2's method on the nine themes, all years pooled, each organisation against its year's average."""
    columns, y = [within_year(rows, t) for t in THEMES], within_year(rows, "engagement")
    weights, r2 = relative_weights(columns, y)
    draws = resample(rows, lambda idx: relative_weights([[c[i] for i in idx] for c in columns], [y[i] for i in idx])[0],
                     WEIGHT_REPS)
    ranks = [[sorted(d, reverse=True).index(w) + 1 for w in d] for d in draws]
    table = []
    for k, (theme, label) in enumerate(THEMES.items()):
        table.append({"theme": theme, "label": label, "weight": weights[k],
                      "ci": interval([d[k] for d in draws], 0.05),
                      "rank": (min(r[k] for r in ranks), max(r[k] for r in ranks)),
                      "r": pearson(columns[k], y),
                      "score": mean([r[theme] for r in rows if r["year"] == rows[-1]["year"]])})
    pay_last = 0
    for year in {r["year"] for r in rows}:
        group = [r for r in rows if r["year"] == year]
        shares, _ = relative_weights([[r[t] for r in group] for t in THEMES], [r["engagement"] for r in group])
        pay_last += min(shares) == shares[list(THEMES).index("pay_benefits")]
    return {"pay_last": pay_last, "r2": r2, "table": sorted(table, key=lambda t: -t["weight"])}


def silence(rows: list[dict]) -> dict:
    """Section 1's second check: do the organisations that answer least score lowest among those who did answer?"""
    known = [r for r in rows if r["response_rate"] is not None]
    by_year = {}
    for y in sorted({r["year"] for r in known}):
        group = [r for r in known if r["year"] == y]
        by_year[y] = pearson([r["response_rate"] for r in group], [r["engagement"] for r in group])
    latest = sorted((r for r in known if r["year"] == max(by_year)), key=lambda r: (r["response_rate"], r["org"]))
    third = len(latest) // 3
    return {"by_year": by_year, "low": mean([r["engagement"] for r in latest[:third]]),
            "high": mean([r["engagement"] for r in latest[-third:]])}


def pairs(rows: list[dict]) -> list[dict]:
    """The same organisation in two consecutive surveys."""
    at = {(r["org"], r["year"]): r for r in rows}
    return [{"org": r["org"], "year": r["year"], "now": r, "next": at[r["org"], r["year"] + 1]}
            for r in rows if (r["org"], r["year"] + 1) in at]


def leaving(rows: list[dict]) -> dict:
    """Engagement against the share who want to leave within a year: the level, then the change in one organisation."""
    asked = [r for r in rows if r["leave"] is not None]
    years = sorted({r["year"] for r in asked})
    by_year = {}
    quarter: list[list[dict]] = [[], [], [], []]
    for y in years:
        group = sorted((r for r in asked if r["year"] == y), key=lambda r: (r["engagement"], r["org"]))
        by_year[y] = pearson([r["engagement"] for r in group], [r["leave"] for r in group])
        for i, r in enumerate(group):
            quarter[4 * i // len(group)].append(r)
    moves = [{"org": p["org"], "year": p["year"], "engagement": p["next"]["engagement"] - p["now"]["engagement"],
              "leave": p["next"]["leave"] - p["now"]["leave"]}
             for p in pairs(rows) if p["now"]["leave"] is not None and p["next"]["leave"] is not None]
    x, y = within_year(moves, "engagement"), within_year(moves, "leave")
    slope = lambda idx: fsum(x[i] * y[i] for i in idx) / fsum(x[i] ** 2 for i in idx)
    corr = lambda idx: pearson([x[i] for i in idx], [y[i] for i in idx])
    every, usual = range(len(x)), [i for i in range(len(x)) if abs(x[i]) < BIG_MOVE]
    return {"years": years, "n": len(asked), "by_year": by_year,
            "quarters": [{"n": len(q), "engagement": mean([r["engagement"] for r in q]),
                          "leave": mean([r["leave"] for r in q])} for q in quarter],
            "moves": len(moves), "x": x, "y": y, "r": corr(every), "r_ci": interval(resample(moves, corr)),
            "slope": slope(every), "slope_ci": interval(resample(moves, slope)), "slope_usual": slope(usual),
            "big": len(x) - len(usual)}


def rebound(rows: list[dict], key: str) -> dict:
    """Section 5's trap: pick a third of organisations on one year's score and look at them a year later."""
    chain = [{"org": p["org"], "year": p["year"], "score": p["now"][key], "raw": p["next"][key] - p["now"][key]}
             for p in pairs(rows)]
    gap, relative = within_year(chain, "score"), within_year(chain, "raw")
    position: dict[int, int] = {}
    for y in {p["year"] for p in chain}:
        group = sorted((i for i, p in enumerate(chain) if p["year"] == y), key=lambda i: (chain[i]["score"], chain[i]["org"]))
        position.update({i: 3 * k // len(group) for k, i in enumerate(group)})
    out = {"n": len(chain), "years": len({p["year"] for p in chain}), "thirds": []}
    for third in range(3):
        idx = [i for i in range(len(chain)) if position[i] == third]
        average = lambda sample, want=third: mean([relative[i] for i in sample if position[i] == want])
        yearly = [mean([relative[i] for i in idx if chain[i]["year"] == y]) for y in sorted({p["year"] for p in chain})]
        out["thirds"].append({"n": len(idx), "gap": mean([gap[i] for i in idx]), "raw": mean([chain[i]["raw"] for i in idx]),
                              "relative": mean([relative[i] for i in idx]), "ci": interval(resample(chain, average)),
                              "up": sum(v > 0 for v in yearly), "down": sum(v < 0 for v in yearly)})
    return out


def analyse() -> dict:
    rows = load()
    return {"rows": rows, "orgs": len({r["org"] for r in rows}), "years": sorted({r["year"] for r in rows}),
            "drivers": drivers(rows), "silence": silence(rows), "leaving": leaving(rows),
            "manager": rebound(rows, "my_manager"), "engagement": rebound(rows, "engagement")}


def velatura_weights() -> dict[str, float]:
    """Section 2's impact shares, to set beside the real ones."""
    instrument = load_instrument()
    columns, y, _teams = build_matrix(respondents(load_responses()), driver_items(instrument), outcome_items(instrument))
    return dict(zip(DIMENSION_ORDER, relative_weights(columns, y)[0], strict=True))


def signed(x: float, digits: int = 1) -> str:
    return f"{x:+.{digits}f}"


def run() -> str:
    a = analyse()
    d, s, lv, mgr, eng = a["drivers"], a["silence"], a["leaving"], a["manager"], a["engagement"]
    own_weight, own_silence, own_plan = velatura_weights(), estimate(), evaluate()
    first, last = a["years"][0], a["years"][-1]
    top, second, bottom = d["table"][0], d["table"][1], d["table"][-1]
    weight = {t["theme"]: t for t in d["table"]}
    manager_rank = [t["theme"] for t in d["table"]].index("my_manager") + 1
    low_r, high_r = min(s["by_year"].values()), max(s["by_year"].values())
    weakest, strongest = max(lv["by_year"].values()), min(lv["by_year"].values())
    bounce, top_third = mgr["thirds"][0], mgr["thirds"][2]
    ebounce, etop = eng["thirds"][0], eng["thirds"][2]

    viz.dot_plot_ci(FIGURES / "11_real_drivers.svg", [t["label"] for t in d["table"]], [t["weight"] for t in d["table"]],
                    [t["ci"][0] for t in d["table"]], [t["ci"][1] for t in d["table"]],
                    "In a real survey too, pay is last. The manager is not first",
                    f"Share of explained engagement, UK Civil Service organisations, {first}-{last}, 90% intervals")
    viz.change_scatter(FIGURES / "12_real_leaving.svg", lv["x"], lv["y"], lv["slope"],
                       "When an organisation's engagement falls, more of its people want to go",
                       f"{lv['moves']} year-on-year changes, UK Civil Service, {lv['years'][0]}-{lv['years'][-1]}, "
                       "each against that year's average",
                       "change in engagement index, points", "change in share wanting to leave within a year, points")

    md = [
        "## 7. Do these findings hold in a real survey?",
        "",
        "Everything above runs on synthetic answers: the truth is known, so the method can be graded, but the patterns "
        "are there because they were planted. This section takes four of them to a survey nobody here designed. The "
        "**UK Civil Service People Survey** publishes its results by organisation every year: "
        f"**{len(a['rows']):,} results from {a['orgs']} departments and agencies, {first} to {last}**, with an engagement "
        "index, nine themes, the response rate and, since 2019, whether people want to leave.",
        "",
        "Two differences to keep in mind. The unit is an organisation, not a person or a team. And its engagement index "
        "is an average on a 0-100 scale, not a share of favourable answers, so its level does not compare with the "
        "57% of section 1; the patterns do.",
        "",
        "| Claim in this read-out | Velatura (synthetic) | UK Civil Service (real) | Holds? |",
        "| :--- | :--- | :--- | :--- |",
        f"| Where fewer people answer, those who do are less engaged (section 1) | correlation {own_silence['team_corr']:.2f} "
        f"across teams | {low_r:.2f} to {high_r:.2f}, every one of {len(s['by_year'])} years | **Yes** |",
        f"| Pay scores low but moves engagement little (section 2) | {own_weight['Pay & Benefits']:.0%} of explained variance | "
        f"{weight['pay_benefits']['weight']:.0%}, last of nine | **Yes** |",
        f"| The manager is the first driver (section 2) | {own_weight['Manager Support']:.0%}, first of eight | "
        f"{weight['my_manager']['weight']:.0%}, {ordinal(manager_rank)} of nine | **Not between organisations** |",
        "| Low engagement goes with people leaving (section 4) | resignations, team by team | intention to leave: weak "
        "on levels, strong on changes | **Yes, for changes** |",
        "| The lowest scorers rise with nothing done (section 5) | "
        f"{signed(own_plan['rtm'] * 100)} points on Manager Support | {signed(bounce['raw'])} on My manager, "
        f"{signed(bounce['relative'])} more than everyone else | **Yes** |",
        "",
        "### Silence and disengagement travel together, every year",
        "",
        f"In each of the {len(s['by_year'])} surveys that publish a response rate, organisations where fewer people answer "
        f"score lower among those who did: the correlation runs from {low_r:.2f} to {high_r:.2f}. In {max(s['by_year'])} the "
        f"third that answered least averages {s['low']:.0f} on the engagement index, the third that answered most "
        f"{s['high']:.0f}. Size may be part of it, if small organisations both answer more and score higher; the file "
        "gives no headcounts to separate the two. It is still the pattern a weighting on HRIS fields cannot see, and the reason "
        "to quote engagement as a range.",
        "",
        "### What separates engaged organisations: not pay, and not the line manager",
        "",
        "![Drivers in a real survey](figures/11_real_drivers.svg)",
        "",
        md_table(["Theme", "Impact", "90% bootstrap range", "Rank range", "Correlation", f"Score in {last}"],
                 [[t["label"], f"**{t['weight']:.0%}**", f"{t['ci'][0]:.0%}-{t['ci'][1]:.0%}",
                   f"{t['rank'][0]}-{t['rank'][1]}" if t["rank"][0] != t["rank"][1] else str(t["rank"][0]), f"{t['r']:.2f}", f"{t['score']:.0f}"]
                  for t in d["table"]], align="lrrrrr"),
        "",
        f"The same method as section 2, organisations resampled with all their years; the nine themes explain "
        f"{d['r2']:.0%} of the differences between organisations. **{top['label']}** ({top['weight']:.0%}) and "
        f"**{second['label']}** ({second['weight']:.0%}) lead. **{bottom['label']} is last at {bottom['weight']:.0%}**: "
        "the finding that is hardest to present in section 2, and there true by construction, shows up in a real survey, "
        f"where pay is last in {d['pay_last']} of the {len(a['years'])} years taken one at a time.",
        "",
        f"**The manager is where the two disagree**: {own_weight['Manager Support']:.0%} and first in Velatura, "
        f"{weight['my_manager']['weight']:.0%} and {ordinal(manager_rank)} here. The likeliest reason is the unit. Good and "
        "poor managers sit side by side in every organisation, so they average out between organisations, while "
        "leadership and the work itself do not. This file cannot test that, because it has no teams in it. The practical "
        "reading: look for the manager's effect between teams, and for leadership's between organisations. And a driver "
        "ranking belongs to the survey it came from; do not import one, this one included.",
        "",
        "### Who wants to leave: watch the change, not the level",
        "",
        "![Change in engagement against change in wanting to leave](figures/12_real_leaving.svg)",
        "",
        md_table(["Organisations by engagement, within each year", "Results", "Engagement index", "Want to leave within a year"],
                 [[n, q["n"], f"{q['engagement']:.0f}", f"{q['leave']:.1f}%"] for n, q in
                  zip(["Lowest quarter", "Second", "Third", "Highest quarter"], lv["quarters"], strict=True)], align="lrrr"),
        "",
        f"On levels the link is there but weak: from {lv['quarters'][0]['leave']:.1f}% wanting to leave in the lowest quarter "
        f"to {lv['quarters'][3]['leave']:.1f}% in the highest, with a correlation between {weakest:.2f} and {strongest:.2f} "
        "depending on the year. A place can be enjoyable and still be one people pass through.",
        "",
        f"**On changes it is strong.** Following each organisation from one year to the next ({lv['moves']} changes), "
        f"those whose engagement fell are those where more people started wanting to go: correlation **{lv['r']:.2f}** "
        f"(95% interval {lv['r_ci'][0]:.2f} to {lv['r_ci'][1]:.2f}). Each point of engagement lost goes with "
        f"{-lv['slope']:.1f} points more ({-lv['slope_ci'][1]:.1f} to {-lv['slope_ci'][0]:.1f}); without the {lv['big']} "
        f"changes of {BIG_MOVE} points or more, {-lv['slope_usual']:.1f}. Comparing an organisation with itself removes "
        "what is permanently different about it, its pay, its location, its trade.",
        "",
        "These are intentions, not resignations, and the same people answer both questions in the same sitting, which "
        "makes them move together more than engagement and actual exits would. It supports watching a team's trend; it "
        "does not size the exits.",
        "",
        "### The worst scorers improve on their own",
        "",
        f"Each year, take the third of organisations lowest on one theme and look at them again a year later, "
        f"{mgr['n']:,} pairs over {mgr['years']} years:",
        "",
        md_table(["Picked on", "Third", "Distance from average", "Change a year later", "Less everyone's change", "95% interval"],
                 [[name, label, signed(t["gap"]), signed(t["raw"]), f"**{signed(t['relative'])}**",
                   f"{signed(t['ci'][0])} to {signed(t['ci'][1])}"]
                  for name, r in (("My manager", mgr), ("Engagement index", eng))
                  for label, t in (("Lowest", r["thirds"][0]), ("Highest", r["thirds"][2]))], align="llrrrr"),
        "",
        f"The lowest third on My manager rose **{signed(bounce['raw'])} points** a year later. Had one "
        f"programme run in all of them, a before-and-after would have credited it. {signed(bounce['raw'] - bounce['relative'])} is what the "
        f"average organisation gained; the other **{signed(bounce['relative'])}** is the rebound, and it appeared in {bounce['up']} of "
        f"{mgr['years']} years. The mirror image gives it away: the highest third fell back by a similar "
        f"{signed(top_third['relative'])}, and nobody runs a programme to lower scores. On engagement it is "
        f"{signed(ebounce['relative'])} and {signed(etop['relative'])}.",
        "",
        f"It is about {bounce['relative'] / -bounce['gap']:.0%} of the distance from the average: most organisations have "
        "hundreds or thousands of respondents, so little of a low score is luck. Teams have a dozen, and more of theirs is. "
        "Some organisations may have acted on their scores, so the rebound need not be all luck either; that is the reason for a "
        "comparison group, and no published table can stand in for one.",
        "",
        "### What this check cannot say",
        "",
        "The file has no individual answers, so the checks of section 6 (reliability, structure, translation) and the "
        "free text of section 3 are not tested on real data. Organisations are counted equally, whatever their size, "
        "because headcounts are not in the file. Mergers and renamings change what an organisation is between surveys. "
        "And one public service in one country is one case, not a benchmark for a private company.",
        "",
        "*Source: Civil Service People Survey, Cabinet Office, © Crown copyright, Open Government Licence v3.0; "
        "harmonised by M. Kerlogue (CC BY 4.0). All "
        f"{len(a['rows']):,} rows were checked against the government's own files "
        "([`data/public/csps`](../data/public/csps/)).*",
    ]
    return "\n".join(md)


def ordinal(n: int) -> str:
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"

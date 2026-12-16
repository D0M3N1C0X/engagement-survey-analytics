"""
Module 1b - Is 54% the workforce, or only the people who answered?

Section 1 shows who answered less (shift workers, Operations) and says the company score describes respondents. A
leadership team will still quote it as "our engagement", so this module asks how far that can be wrong, three ways:

- **Weighting.** Respondents are reweighted so that, on every characteristic the invite list records for everyone
  (department, country, level, tenure, work model, shift work), they look like the people invited. Raking
  (iterative proportional fitting) matches each margin in turn until all hold at once; it needs only the margins,
  so no cell has to be large. Weighting corrects for *who* answered as far as the HRIS can see it.
- **The trend inside the data.** Within each team, everyone faced the same manager and the same survey. If teams
  with lower response rates also score lower among those who did answer, disengagement and silence travel
  together, and weighting on HRIS fields cannot fully correct it.
- **Sensitivity.** What remains is how different the non-respondents are from respondents *like them*. The table
  gives the workforce figure if they were 0, 5, 10, 15 or 20 points less favourable: the range a careful reader
  should carry, since no survey can measure it.

On the synthetic data the generator knows what every invitee would have answered (data/response_truth.csv), so the
module also says which of those rows is the truth. A real survey has no such file; the module then reports the first
three parts only.
"""

from __future__ import annotations

import csv

from statlib import mean, pearson
from surveylib import (
    DATA,
    MIN_GROUP,
    load_instrument,
    load_responses,
    md_table,
    outcome_items,
    pct,
    respondent_favourable,
)

TRUTH = DATA / "response_truth.csv"
MARGINS = ["department", "country", "job_level", "tenure_band", "work_model", "shift_worker"]
SHIFTS = (0.0, 0.05, 0.10, 0.15, 0.20)     # non-respondents this much less favourable than respondents like them
MIN_TEAM = 10


def rake(invited: list[dict], answered: list[dict], margins: list[str] = MARGINS,
         iterations: int = 100, tolerance: float = 1e-10) -> list[float]:
    """Weights for `answered` whose totals match `invited` on every margin. Standard library only."""
    keep = [m for m in margins if all(r.get(m) not in (None, "") for r in invited)]
    target = {m: {} for m in keep}
    for r in invited:
        for m in keep:
            target[m][r[m]] = target[m].get(r[m], 0) + 1
    w = [len(invited) / len(answered)] * len(answered)
    for _ in range(iterations):
        biggest = 0.0
        for m in keep:
            total = {}
            for wi, r in zip(w, answered, strict=True):
                total[r[m]] = total.get(r[m], 0.0) + wi
            factor = {k: target[m][k] / total[k] for k in total}
            biggest = max(biggest, max(abs(f - 1) for f in factor.values()))
            w = [wi * factor[r[m]] for wi, r in zip(w, answered, strict=True)]
        if biggest < tolerance:
            break
    return w


def estimate() -> dict:
    rows = load_responses()
    outcome = outcome_items(load_instrument())
    answered = [r for r in rows if r["responded"]]
    scored = [(r, respondent_favourable(r, outcome)) for r in answered]
    scored = [(r, v) for r, v in scored if v is not None]
    people = [r for r, _ in scored]
    values = [v for _, v in scored]
    observed = mean(values)
    w = rake(rows, people)
    weighted = sum(wi * v for wi, v in zip(w, values, strict=True)) / sum(w)
    rate = len(people) / len(rows)
    ess = sum(w) ** 2 / sum(wi * wi for wi in w)              # Kish effective sample size

    teams: dict[str, list] = {}
    for r in rows:
        teams.setdefault(r["team_id"], []).append(r)
    team_rate, team_score = [], []
    for members in teams.values():
        vals = [respondent_favourable(r, outcome) for r in members if r["responded"]]
        vals = [v for v in vals if v is not None]
        if len(vals) >= MIN_TEAM:
            team_rate.append(len(vals) / len(members))
            team_score.append(mean(vals))
    ranked = sorted(zip(team_rate, team_score, strict=True))
    third = len(ranked) // 3
    low_rate = mean([s for _, s in ranked[:third]])
    high_rate = mean([s for _, s in ranked[-third:]])

    sensitivity = [(d, rate * weighted + (1 - rate) * (weighted - d)) for d in SHIFTS]
    truth = None
    if TRUTH.exists():
        with TRUTH.open(encoding="utf-8") as fh:
            truth = {r["population"]: float(r["true_favourable"]) for r in csv.DictReader(fh)}
    return {"invited": len(rows), "answered": len(people), "rate": rate, "observed": observed, "weighted": weighted,
            "ess": ess, "max_weight": max(w) / (sum(w) / len(w)), "teams": len(team_rate),
            "team_corr": pearson(team_rate, team_score), "low_rate_score": low_rate, "high_rate_score": high_rate,
            "sensitivity": sensitivity, "truth": truth}


def run() -> str:
    e = estimate()
    if e["answered"] < MIN_GROUP:
        return ""
    if e["answered"] == e["invited"]:
        return ("### Is it the workforce, or only the people who answered?\n\n"
                "The file holds respondents only, so the people who did not answer cannot be compared with those who "
                "did. Include the whole invite list, with `responded` set to 0 for non-respondents, to get this check.")
    md = [
        "### Is it the workforce, or only the people who answered?",
        "",
        f"The engagement index describes the {e['answered']:,} people who answered. Three checks on how far it can be "
        "read as the workforce's:",
        "",
        f"**1. Weighted to the invite list.** Reweighting respondents so that department, country, level, tenure, "
        f"work model and shift work match everyone invited moves the index from **{pct(e['observed'], 1)}** to "
        f"**{pct(e['weighted'], 1)}**. The weights cost little precision (effective sample "
        f"{e['ess']:,.0f} of {e['answered']:,}; largest weight {e['max_weight']:.1f} times the average).",
        "",
        f"**2. Silence and disengagement travel together.** Across {e['teams']} teams with at least {MIN_TEAM} "
        f"respondents, the third with the lowest response rates score **{pct(e['low_rate_score'])}** among those who "
        f"did answer, the third with the highest **{pct(e['high_rate_score'])}** (correlation "
        f"{e['team_corr']:.2f}). Inside a team everyone has the same manager and the same survey, so the likeliest "
        "reading is that the least engaged answer least - and weighting on HRIS fields cannot see that.",
        "",
        "**3. What the non-respondents would need to say.** The workforce index if the "
        f"{e['invited'] - e['answered']:,} people who did not answer were less favourable than respondents like them "
        "by:",
        "",
        md_table(["Non-respondents less favourable by", "Workforce engagement index"],
                 [[f"{100 * d:.0f} points" if d else "nothing (weighting is enough)", pct(v, 1)]
                  for d, v in e["sensitivity"]], "lr"),
        "",
    ]
    t = e["truth"]
    if t:
        gap = t["respondents"] - t["non-respondents"]
        md += [
            f"**Against the truth (synthetic data only).** The generator knows what every invitee would have answered: "
            f"**{pct(t['invited'], 1)}** for the whole invite list, {pct(t['respondents'], 1)} for respondents and "
            f"{pct(t['non-respondents'], 1)} for non-respondents, {100 * gap:.0f} points apart. Weighting moved the "
            f"estimate {100 * abs(e['weighted'] - e['observed']):.1f} points of the "
            f"{100 * abs(e['observed'] - t['invited']):.1f} needed: the part of the bias the HRIS can see. The rest "
            "is the people who did not answer because they are disengaged. In the table's terms the truth is "
            f"non-respondents about {100 * (e['weighted'] - t['invited']) / (1 - e['rate']):.0f} points less "
            "favourable than respondents like them: "
            + ("inside the range above." if e["sensitivity"][-1][1] <= t["invited"] <= e["sensitivity"][0][1]
               else "outside the range above, which is why it has to be wide."),
            "",
        ]
    md += [
        f"**How to quote it.** Not \"engagement is {pct(e['observed'])}\" but \"{pct(e['observed'])} of the people "
        f"who answered are engaged; across the workforce it is probably lower, between "
        f"{pct(e['sensitivity'][-1][1])} and {pct(e['sensitivity'][0][1])}\". Raising the response rate among shift "
        "workers and in Operations, where it is lowest, is worth more to the next survey's accuracy than any "
        "weighting.",
    ]
    return "\n".join(md)


if __name__ == "__main__":
    print(run())

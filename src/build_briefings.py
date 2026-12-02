"""
The manager briefing pack: one page per team, ready to print, for the conversation after the survey.

A manager needs three answers, not a dashboard: where the team stands against the company, what to keep, and what to
work on first. Each page gives them, with the care the numbers need:

- **Only differences the data can carry.** A team's favourable share comes with an interval sized so that the whole
  page, nine lines, calls a difference by chance at most one time in ten (a t interval on the respondents, Bonferroni
  over the nine). A line is called above or below the company only when its interval leaves the company figure out;
  otherwise it is "in line", however the point estimate looks. Shuffling respondents across teams at random, which
  removes every real difference, checks the promise (module `null_check`).
- **Priorities that matter for engagement.** What to work on is the gap to the company weighted by how much that
  dimension drives engagement across the organisation (the relative weights of section 2), so a small gap on
  something that matters ranks above a large one on something that does not.
- **Confidentiality first.** No item-level results and no comments, which in a small team can point at a person;
  teams with fewer than MIN_GROUP respondents get a page that says so and shows nothing.

Every figure is computed from the same responses as the report; the pack is deterministic.
"""

from __future__ import annotations

import html
import random

from analysis_drivers import build_matrix
from statlib import mean, relative_weights, sd, t_quantile
from surveylib import (
    DIMENSION_ORDER,
    MIN_GROUP,
    ROOT,
    SURVEY_NAME,
    dimension_score,
    driver_items,
    load_instrument,
    load_responses,
    load_teams,
    outcome_items,
    respondent_favourable,
    respondents,
)

OUT = ROOT / "deliverables" / "manager_briefings.html"
LEVEL = 0.90                           # for the whole page: nine lines, so each is read at 1 - 0.10 / 9
LINES = 1 + len(DIMENSION_ORDER)

# Two questions per dimension to open the team conversation: open, about the work, never about who answered what.
PROMPTS = {
    "Manager Support": ["What would make our one-to-ones more useful to you?",
                        "When did feedback from me last help you, and when did it not?"],
    "Career Growth": ["What would you like to be doing in a year that you are not doing now?",
                      "Which skill would you most like to build here, and what is in the way?"],
    "Recognition": ["What good work in the team has gone unnoticed lately?",
                    "How do you prefer to hear that something went well?"],
    "Workload & Wellbeing": ["Which part of the work takes more time than it should?",
                             "What could we stop doing, or do less of, without anyone missing it?"],
    "Leadership & Direction": ["How clear is it how our work connects to the company's priorities?",
                               "What would you want to hear more about from leadership?"],
    "Pay & Benefits": ["What do you understand about how pay is set here, and what is unclear?",
                       "Which benefit matters most to you, and is it working as it should?"],
    "Inclusion & Belonging": ["When is it easy to speak up in this team, and when is it hard?",
                              "Whose views do we hear less in meetings, and how could we change that?"],
    "Tools & Process": ["Which tool or step slows you down most in a normal week?",
                        "If you could fix one process tomorrow, which would it be?"],
}


def _interval(values: list[float]) -> tuple[float, float]:
    """A t interval for the team's mean favourable share, wide enough that the page as a whole (nine lines) calls a
    difference by chance at most one time in ten (Bonferroni). A bootstrap over five to twelve respondents is too
    narrow: on teams shuffled at random it flagged seven in ten."""
    n = len(values)
    half = t_quantile(1 - (1 - LEVEL) / (2 * LINES), n - 1) * sd(values) / n ** 0.5
    m = mean(values)
    return m - half, m + half


def company_view() -> dict:
    rows = load_responses()
    answered = respondents(rows)
    instrument = load_instrument()
    items = driver_items(instrument)
    outcome = outcome_items(instrument)
    columns, y, _clusters = build_matrix(answered, items, outcome)
    weights, _r2 = relative_weights(columns, y)
    company = {d: dimension_score(answered, items[d])["favourable"] for d in DIMENSION_ORDER}
    company["Engagement"] = dimension_score(answered, outcome)["favourable"]
    return {"rows": rows, "answered": answered, "items": items, "outcome": outcome, "company": company,
            "weight": dict(zip(DIMENSION_ORDER, weights, strict=True)), "teams": load_teams()}


def team_briefing(team_id: str, view: dict) -> dict:
    team = view["teams"][team_id]
    members = [r for r in view["rows"] if r["team_id"] == team_id]
    answered = [r for r in members if r["responded"]]
    base = {"team_id": team_id, "name": team["team_name"], "department": team["department"],
            "country": team["country"], "invited": len(members), "answered": len(answered),
            "rate": len(answered) / len(members) if members else 0.0}
    if len(answered) < MIN_GROUP:
        return {**base, "reported": False}
    lines = {}
    for dim, its in [("Engagement", view["outcome"])] + [(d, view["items"][d]) for d in DIMENSION_ORDER]:
        vals = [v for r in answered if (v := respondent_favourable(r, its)) is not None]
        score = mean(vals)
        lo, hi = _interval(vals)
        c = view["company"][dim]
        status = "above" if lo > c else "below" if hi < c else "in line"
        lines[dim] = {"score": score, "lo": lo, "hi": hi, "company": c, "gap": score - c, "status": status}
    dims = {d: lines[d] for d in DIMENSION_ORDER}
    priority = sorted(dims, key=lambda d: -(view["company"][d] - dims[d]["score"]) * view["weight"][d])
    work_on = [d for d in priority if dims[d]["status"] == "below"][:2] or \
              [d for d in priority if dims[d]["gap"] < 0][:1]
    keep = sorted((d for d in dims if dims[d]["status"] == "above"), key=lambda d: -dims[d]["gap"])[:2] or \
           sorted(dims, key=lambda d: -dims[d]["gap"])[:1]
    return {**base, "reported": True, "lines": lines, "work_on": work_on, "keep": keep,
            "firm": any(dims[d]["status"] != "in line" for d in dims)}


def null_check(seed: int = 7) -> dict:
    """Shuffle respondents across teams, so no team differs from the company except by chance, and count the pages
    that still call a difference. The intervals promise one page in ten at most."""
    view = company_view()
    teams = [r["team_id"] for r in view["rows"]]
    random.Random(seed).shuffle(teams)
    shuffled = {**view, "rows": [{**r, "team_id": t} for r, t in zip(view["rows"], teams, strict=True)]}
    pages = [b for b in (team_briefing(t, shuffled) for t in sorted(view["teams"])) if b["reported"]]
    return {"pages": len(pages), "flagged": sum(b["firm"] for b in pages)}


def briefings() -> list[dict]:
    view = company_view()
    return [team_briefing(t, view) for t in sorted(view["teams"])]


CSS = """
:root{--ink:#1d1d1f;--muted:#6e6e73;--line:#e8e8ed;--blue:#0071e3;--good:#1a7f37;--bad:#c4321b;--soft:#f5f5f7}
*{box-sizing:border-box}body{font:14px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,Arial,sans-serif;
color:var(--ink);margin:0;background:#fff}
main{max-width:820px;margin:0 auto;padding:32px 24px}
h1{font-size:26px;margin:0 0 4px}h2{font-size:21px;margin:0}h3{font-size:15px;margin:18px 0 6px}
.muted{color:var(--muted)}.page{border-top:2px solid var(--ink);padding-top:18px;margin-top:40px}
table{border-collapse:collapse;width:100%;margin:8px 0}th,td{text-align:left;padding:5px 8px;border-bottom:1px solid var(--line)}
th{font-weight:600;font-size:12px;color:var(--muted)}td.n{text-align:right;font-variant-numeric:tabular-nums}
.bar{position:relative;height:10px;background:var(--soft);border-radius:5px;min-width:160px}
.bar i{position:absolute;top:0;height:10px;background:#9ac2f5;border-radius:5px}
.bar b{position:absolute;top:-3px;width:2px;height:16px;background:var(--ink)}
.bar u{position:absolute;top:1px;width:8px;height:8px;margin-left:-4px;border-radius:50%;background:var(--blue)}
.above{color:var(--good);font-weight:600}.below{color:var(--bad);font-weight:600}.in{color:var(--muted)}
.box{background:var(--soft);border-radius:10px;padding:10px 14px;margin:8px 0}
ul{margin:4px 0 4px 18px;padding:0}.legend{font-size:12px}
.scroll{overflow-x:auto}
@media print{main{padding:0;max-width:none}.page{page-break-before:always;margin-top:0;border-top:none}
.index{page-break-after:always}a{color:inherit;text-decoration:none}}
"""


def _bar(line: dict) -> str:
    pos = lambda v: f"{max(0.0, min(1.0, v)) * 100:.1f}%"  # noqa: E731
    return (f'<div class="bar" role="img" aria-label="team {line["score"]:.0%}, interval {line["lo"]:.0%} to '
            f'{line["hi"]:.0%}, company {line["company"]:.0%}"><i style="left:{pos(line["lo"])};'
            f'width:calc({pos(line["hi"])} - {pos(line["lo"])})"></i><b style="left:{pos(line["company"])}"></b>'
            f'<u style="left:{pos(line["score"])}"></u></div>')


def _status(s: str) -> str:
    return {"above": '<span class="above">Above the company</span>',
            "below": '<span class="below">Below the company</span>'}.get(s, '<span class="in">In line</span>')


def page(b: dict) -> str:
    e = html.escape
    head = (f'<section class="page" id="{e(b["team_id"])}"><h2>{e(b["name"])}</h2>'
            f'<p class="muted">{e(b["department"])} · {e(b["country"])} · {b["answered"]} of {b["invited"]} answered '
            f'({b["rate"]:.0%}) · {e(SURVEY_NAME)}</p>')
    if not b["reported"]:
        return (head + f'<div class="box">Fewer than {MIN_GROUP} people answered, so this team has no results: with so '
                "few answers they could point at a person. It is counted in the department and company figures. "
                "A useful conversation is still possible without them: what would make it worth answering next "
                "time?</div></section>")
    eng = b["lines"]["Engagement"]
    rows = "".join(
        f'<tr><td>{e(d)}</td><td class="n">{b["lines"][d]["score"]:.0%}</td><td>{_bar(b["lines"][d])}</td>'
        f'<td class="n">{b["lines"][d]["company"]:.0%}</td><td>{_status(b["lines"][d]["status"])}</td></tr>'
        for d in ["Engagement"] + DIMENSION_ORDER)
    keep = "".join(f"<li><b>{e(d)}</b>: {b['lines'][d]['score']:.0%} favourable against {b['lines'][d]['company']:.0%}"
                   "</li>" for d in b["keep"])
    work = "".join(f"<li><b>{e(d)}</b>: {b['lines'][d]['score']:.0%} against {b['lines'][d]['company']:.0%}. Ask: "
                   + " ".join(f"“{e(q)}”" for q in PROMPTS[d]) + "</li>" for d in b["work_on"])
    caution = ("" if b["firm"] else
               '<p class="muted">No dimension differs from the company by more than the team\'s size can show: the '
               "points below are the largest gaps, to discuss, not verdicts.</p>")
    return (head +
            f'<p><b>Engagement: {eng["score"]:.0%} favourable</b> (interval {eng["lo"]:.0%} to {eng["hi"]:.0%}), '
            f'company {eng["company"]:.0%}: {_status(eng["status"]).lower()}.</p>'
            '<div class="scroll" tabindex="0" role="region" aria-label="Dimensions against the company"><table><thead><tr><th>Dimension</th><th>Team</th><th>Interval · ● team · | company</th>'
            '<th>Company</th><th>Reading</th></tr></thead><tbody>' + rows + "</tbody></table></div>" + caution +
            f'<h3>Keep doing</h3><ul>{keep}</ul><h3>Work on first</h3><ul>{work}</ul>'
            '<h3>Agreed with the team</h3><div class="box">Action: ______________________ · Owner: __________ · '
            "By: __________ · How we will know: ______________________</div></section>")


def build() -> dict:
    bs = briefings()
    shown = [b for b in bs if b["reported"]]
    index = "".join(
        f'<tr><td><a href="#{b["team_id"]}">{html.escape(b["name"])}</a></td><td>{html.escape(b["department"])}</td>'
        f'<td>{html.escape(b["country"])}</td><td class="n">{b["answered"]}</td>'
        + (f'<td class="n">{b["lines"]["Engagement"]["score"]:.0%}</td><td>{_status(b["lines"]["Engagement"]["status"])}'
           "</td>" if b["reported"] else '<td class="n">—</td><td class="in">Not reported</td>') + "</tr>" for b in bs)
    firm = sum(b["firm"] for b in shown)
    doc = (
        f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" '
        f'content="width=device-width,initial-scale=1"><title>Manager briefings · {html.escape(SURVEY_NAME)}</title>'
        f"<style>{CSS}</style></head><body><main><section class=\"index\"><h1>Manager briefings</h1>"
        f'<p class="muted">{html.escape(SURVEY_NAME)} · one page per team · synthetic data</p>'
        f"<p>{len(shown)} of {len(bs)} teams have results; {len(bs) - len(shown)} had fewer than {MIN_GROUP} answers "
        f"and show none. In {firm} of the {len(shown)}, at least one dimension differs from the company by more than "
        "the team's size can explain; in the others every difference is within what chance alone would produce, and "
        "each page says so.</p>"
        '<p class="legend muted">Each bar is the team\'s interval, sized so that a page calls a difference by chance '
        "at most one time in ten: ● the team, | the company. “Above” or “below” only when the interval leaves the "
        "company out. "
        "Priorities weigh each gap by how much the dimension drives engagement across the company. No item-level "
        "results and no comments are shown.</p>"
        '<div class="scroll" tabindex="0" role="region" aria-label="All teams"><table><thead><tr><th>Team</th>'
        '<th>Department</th><th>Country</th><th>Answered</th><th>Engagement</th>'
        f"<th>Reading</th></tr></thead><tbody>{index}</tbody></table></div></section>"
        + "".join(page(b) for b in bs) + "</main></body></html>\n")
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(doc, encoding="utf-8")
    return {"teams": len(bs), "shown": len(shown), "firm": firm, "path": OUT}


if __name__ == "__main__":
    r = build()
    print(f"{r['path'].relative_to(ROOT)}: {r['shown']} of {r['teams']} teams, {r['firm']} with a firm difference")

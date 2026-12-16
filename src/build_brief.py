"""
The one-page brief for the leadership team: deliverables/brief.html, every figure computed by the same functions as
the read-out, so the two cannot disagree.

Four decisions, the caveat each needs, and what the survey cannot say. Built for A4; tools/render_brief.py renders
the PDF and refuses to write it if it runs past one page. Standard library only. Synthetic demo only: a local run
on real data does not build it, because it names no teams but quotes company figures the owner should check first.
"""

from __future__ import annotations

import html

import analysis_nonresponse
import analysis_turnover
import analysis_waves
from analysis_drivers import build_matrix
from statlib import relative_weights
from surveylib import (
    DIMENSION_ORDER,
    ROOT,
    SURVEY_NAME,
    dimension_score,
    driver_items,
    enps,
    load_instrument,
    load_responses,
    outcome_items,
    respondents,
)

OUT = ROOT / "deliverables" / "brief.html"
SITE = "https://d0m3n1c0x.github.io/engagement-survey-analytics/"


def figures() -> dict:
    rows = load_responses()
    answered = respondents(rows)
    instrument = load_instrument()
    dims, outcome = driver_items(instrument), outcome_items(instrument)
    columns, y, _ = build_matrix(answered, dims, outcome)
    weights, r2 = relative_weights(columns, y)
    share = {d: w / sum(weights) for d, w in zip(DIMENSION_ORDER, weights, strict=True)}
    fav = {d: dimension_score(answered, dims[d])["favourable"] for d in DIMENSION_ORDER}
    net = enps([int(r["enps"]) for r in answered if r.get("enps") not in (None, "")])
    frame, _ = analysis_turnover.team_frame()
    q = analysis_turnover.quartiles(frame)
    rr = {d: analysis_turnover.rate_ratio(frame, [f"dim:{d}"], per_sd=True)["terms"][f"dim:{d}"]["rr"]
          for d in DIMENSION_ORDER}
    return {"leavers_dims": sorted(DIMENSION_ORDER, key=lambda d: rr[d])[:3], "nr": analysis_nonresponse.estimate(), "share": share, "fav": fav, "r2": r2, "enps": net,
            "quartiles": q, "waves": analysis_waves.evaluate()}


def build() -> str:
    f = figures()
    nr, share, fav, w = f["nr"], f["share"], f["fav"], f["waves"]
    ranked = sorted(DIMENSION_ORDER, key=lambda d: -share[d])
    top = ranked[0]
    quadrant = [d for d in ranked[:4] if fav[d] < 0.5]
    rows = "\n".join(
        f"<tr><td>{html.escape(d)}</td><td>{share[d]:.0%}</td><td>{fav[d]:.0%}</td>"
        f"<td>{'<b>act</b>' if d in quadrant else ('protect' if d == top else '')}</td></tr>"
        for d in ranked)
    q = f["quartiles"]
    sens = nr["sensitivity"]
    pay = "Pay & Benefits"
    net = f["enps"]

    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(SURVEY_NAME)} brief</title>
<style>
@page {{ size: A4; margin: 10mm 12mm; }}
:root {{ --ink:#1d1d1f; --soft:#424245; --muted:#6e6e73; --line:#d2d2d7; --wash:#f5f5f7; --accent:#0066cc;
  --flag:#c4000f; --flagwash:#fdeceb; }}
* {{ box-sizing: border-box; }}
html {{ -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
body {{ margin: 0 auto; max-width: 186mm; color: var(--ink); background: #fff;
  font: 9pt/1.34 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif; }}
header {{ display: flex; justify-content: space-between; align-items: baseline; border-bottom: 2px solid var(--ink);
  padding-bottom: 2mm; margin-bottom: 3mm; }}
h1 {{ font-size: 16pt; margin: 0; letter-spacing: -.01em; }}
.meta {{ color: var(--muted); font-size: 8pt; text-align: right; }}
.kpis {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: 2mm; margin-bottom: 2.4mm; }}
.kpi {{ background: var(--wash); border-radius: 2mm; padding: 2mm 2.5mm; }}
.kpi b {{ display: block; font-size: 13pt; letter-spacing: -.01em; }}
.kpi span {{ color: var(--soft); font-size: 7.6pt; }}
h2 {{ font-size: 10.5pt; margin: 2.6mm 0 1mm; display: flex; gap: 2mm; align-items: baseline; }}
h2 .no {{ background: var(--ink); color: #fff; border-radius: 50%; width: 5mm; height: 5mm; font-size: 8pt;
  display: inline-flex; align-items: center; justify-content: center; flex: none; }}
p {{ margin: 0 0 1.3mm; }}
.do {{ border-left: 3px solid var(--accent); padding-left: 2.5mm; }}
.flag {{ background: var(--flagwash); border-left: 3px solid var(--flag); padding: 1.6mm 2.5mm; border-radius: 0 2mm 2mm 0; }}
.cols {{ display: grid; grid-template-columns: 1fr 1fr; gap: 5mm; }}
table {{ border-collapse: collapse; width: 100%; font-size: 8.2pt; margin: .8mm 0 1.3mm; }}
th, td {{ padding: .5mm 1.2mm; border-bottom: 1px solid var(--line); text-align: right; }}
th:first-child, td:first-child {{ text-align: left; }}
th {{ color: var(--muted); font-weight: 600; font-size: 7.4pt; }}
.cant {{ background: var(--wash); border-radius: 2mm; padding: 1.6mm 3mm; margin-top: 2.4mm; }}
.cant ul {{ margin: .6mm 0 0; padding-left: 4mm; }}
footer {{ margin-top: 3mm; padding-top: 1.6mm; border-top: 1px solid var(--line); color: var(--muted); font-size: 7.2pt; }}
a {{ color: var(--accent); text-decoration: none; }}
</style>
</head>
<body>
<main>
<header>
  <h1>{html.escape(SURVEY_NAME)}: four decisions</h1>
  <div class="meta">{nr["invited"]:,} invited · {nr["answered"]:,} answered<br>For the leadership team</div>
</header>

<div class="kpis">
  <div class="kpi"><b>{nr["rate"]:.1%}</b><span>response rate</span></div>
  <div class="kpi"><b>{nr["observed"]:.0%}</b><span>of respondents engaged</span></div>
  <div class="kpi"><b>{sens[-1][1]:.0%}-{sens[0][1]:.0%}</b><span>likely across the workforce</span></div>
  <div class="kpi"><b>{net["enps"]:+.0f}</b><span>eNPS</span></div>
  <div class="kpi"><b>{q[0]["rate"]:.1%}</b><span>resigned in the weakest-climate teams; {q[-1]["rate"]:.1%} in the strongest</span></div>
</div>

<h2><span class="no">1</span>Quote engagement as a range, and fix who is not answering</h2>
<p>{nr["observed"]:.0%} of the people who answered are engaged. Weighted to everyone invited it is {nr["weighted"]:.1%}, and
teams with the lowest response rates score {nr["low_rate_score"]:.0%} among those who did answer, against
{nr["high_rate_score"]:.0%} where most answered: the least engaged answer least. Across the workforce engagement is probably
between {sens[-1][1]:.0%} and {sens[0][1]:.0%}.</p>
<p class="do"><b>Decide:</b> report the range, not the respondent figure; before the next survey, give shift workers and
Operations the time and access to answer. That improves accuracy more than any weighting.</p>

<div class="cols">
<section>
<h2><span class="no">2</span>Invest where impact is high and scores low</h2>
<table>
<thead><tr><th>Dimension</th><th>Share of impact</th><th>Favourable</th><th></th></tr></thead>
<tbody>
{rows}
</tbody>
</table>
</section>
<section>
<p style="margin-top:7mm">The eight dimensions explain {f["r2"]:.0%} of the differences in engagement between people.
<b>{html.escape(top)}</b> carries {share[top]:.0%} of it, first in every resample.
{html.escape(pay)} is a loud complaint ({fav[pay]:.0%} favourable) with {share[pay]:.0%} of the impact: a pay review buys
goodwill, not engagement.</p>
<p class="do"><b>Decide:</b> two or three company priorities -
{", ".join(html.escape(d) for d in quadrant)} - with manager development behind them; not eight plans.</p>
</section>
</div>

<h2><span class="no">3</span>Put retention effort where team climate is weakest</h2>
<p>The quarter of teams with the lowest engagement lost <b>{q[0]["rate"]:.1%}</b> of their people in the next twelve
months; the highest quarter <b>{q[-1]["rate"]:.1%}</b>. {", ".join(html.escape(d) for d in f["leavers_dims"][:2])} and
{html.escape(f["leavers_dims"][2])} go with resignations most closely.</p>
<p class="do"><b>Decide:</b> HRBP support and stay conversations in the weakest-climate teams. Team level only: the
survey is confidential, and using it to guess who will leave would cost the next survey its answers.</p>

<h2><span class="no">4</span>Prove the action plans work: stagger them</h2>
<p>Where half the eligible teams had a manager-support plan, drawn at random, their Manager Support rose
{100 * w["naive"]:+.1f} points; the eligible teams that waited moved {100 * w["rtm"]:+.1f} with nothing done. The
plan's effect is the difference, <b>{100 * w["est"]:+.1f} points</b> (95% interval {100 * w["lo"]:+.1f} to
{100 * w["hi"]:+.1f}).</p>
<p class="do"><b>Decide:</b> start every new plan in a random half of eligible teams and the rest after the next
survey. Everyone gets it; only the comparison can show it worked.</p>

<div class="flag"><b>Never:</b> rank managers on team scores, join answers to people, or report a cell below five
respondents. The survey works only while people believe this.</div>

<div class="cant"><b>What the survey cannot say</b>
<ul>
<li>What the people who did not answer think: only a range, and it is probably lower.</li>
<li>That improving a driver <i>causes</i> engagement to rise: the ranking is an association. The staggered start is
how to find out.</li>
<li>Which individuals will leave: team climate predicts team resignations, not people.</li>
</ul></div>

<footer>Synthetic survey of Velatura, the portfolio's fictional company, generated with a fixed seed. Full read-out, method and templates:
<a href="{SITE}">{SITE.removeprefix("https://")}</a> · github.com/D0M3N1C0X/engagement-survey-analytics. Not legal advice.</footer>
</main>
</body>
</html>
"""
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(page, encoding="utf-8")
    return page


if __name__ == "__main__":
    build()

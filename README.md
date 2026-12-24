<a href="https://d0m3n1c0x.github.io/engagement-survey-analytics/"><img src="site-assets/cover.svg" alt="Do unhappy teams lose more people? 15 of 100 people quit the lowest-scoring teams in a year, 7 of 100 the highest." width="100%"></a>

<p align="center">
  <a href="https://d0m3n1c0x.github.io/engagement-survey-analytics/"><b>Open the live dashboard</b></a> ·
  <a href="https://d0m3n1c0x.github.io/engagement-survey-analytics/tool/"><b>Try it on your own survey</b></a> ·
  <a href="reports/survey_report.md">Read the read-out</a> ·
  <a href="deliverables/engagement_survey.xlsx">The workbook</a> ·
  <a href="deliverables/brief.pdf">One-page brief</a>
</p>

<p align="center"><sub>Runs on <b>Velatura</b>, the fictional company this portfolio's HR projects share: 4,000 people in Milan, Kraków, Munich and Barcelona, one employee file, one org chart (<a href="https://github.com/D0M3N1C0X/hr-people-analytics/tree/main/data#org---the-organisation-the-portfolio-shares">the register</a>). <a href="https://d0m3n1c0x.github.io/cases/one-organisation.html">Read them as one story</a>.</sub></p>

<p align="center">
  <a href="https://github.com/D0M3N1C0X/engagement-survey-analytics/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/D0M3N1C0X/engagement-survey-analytics/actions/workflows/ci.yml/badge.svg"></a>
  <img alt="Python 3.10+" src="https://img.shields.io/badge/python-3.10%2B-0071e3">
  <img alt="No dependencies" src="https://img.shields.io/badge/dependencies-none-5e5ce6">
  <img alt="MIT licence" src="https://img.shields.io/badge/licence-MIT-6e6e73">
</p>

<!-- portfolio-status:start · generated from d0m3n1c0x.github.io/map/portfolio.json by tools/map.py; edit there, not here -->
> **Status: synthetic demo.** The pipeline rebuilds from its seed and 286 workbook figures match Python. The answers are generated, so the effects it finds are not evidence about real teams. Last checked: 21 December 2026.
<!-- portfolio-status:end -->

## Why this matters

An engagement survey is the one time a year a whole workforce answers the same questions, and most
read-outs stop at a table of scores. This one answers what an HR director needs from it: whether the
people who answered speak for those who did not, which dimensions move engagement and how sure the order
is, whether low-scoring teams lose more people, whether last year's action plan worked against a
comparison group, and whether the questionnaire measures what it claims. Each answer is checked against
what the generator planted, so the method is judged and not only shown. Then four of the findings are put to
[a real survey](#and-on-a-real-survey): sixteen years of the UK Civil Service People Survey. A separate
local-only workflow runs the same read-out on a real export; it is an analysis tool, not a hosted HR service.

> **Synthetic data.** The survey, the answers and the comments are generated with a fixed
> seed by [`src/generate_survey.py`](src/generate_survey.py). No real employee wrote any of
> this. What is meant to be judged is the method. The one exception is section 7 of the read-out, which uses
> published results of a real survey ([`data/public/csps/`](data/public/csps/)).
>
> **One company.** The 3,483 people invited are Velatura's, the fictional group the portfolio shares: everyone in
> post on 4 May 2026 in the frozen employee file and org chart of
> [hr-people-analytics](https://github.com/D0M3N1C0X/hr-people-analytics/tree/main/data#org---the-organisation-the-portfolio-shares)
> (copied into [`data/source/`](data/source/), checksums in its manifest), in its 207 teams. Each person's
> engagement leans on their score in that file, and the exits in May and June 2026 are the file's own; only the
> answers and the ten months after June are drawn here.

---

## For the people who will use it

| If you are | Start with |
|---|---|
| An HR director with five minutes | [The one-page brief](deliverables/brief.pdf): four decisions - how to quote engagement, where to invest, where retention effort goes, how to test whether action plans work - and what the survey cannot say. Rebuilt from the same functions as the read-out; printable on A4 |
| Anyone about to quote "our engagement" | [Is it the workforce, or only the people who answered?](reports/survey_report.md#is-it-the-workforce-or-only-the-people-who-answered): raking to the invite list, the team-level trace of disengaged people not answering, and a sensitivity range. 57% of respondents are engaged; across the workforce probably 52-56%, and the generator's truth (52.9%) sits inside |
| The person who runs the survey cycle | [The playbook](docs/playbook.md): the cycle week by week, how to read each result, the questions leaders ask, eight pitfalls |
| A people analytics colleague | [The methodology](docs/methodology.md): every choice, the alternative rejected, the limits |
| Putting it into practice | [Templates in English and Italian](templates/): a confidentiality standard, a facilitator guide for the team session, a one-page team action plan, and an evaluation design that staggers plans so their effect can be measured |

## The interactive part

`dashboard.html` is the synthetic demo: filter by department, country, level, tenure or work
model, and the scores, confidence intervals, eNPS and themes recompute in the browser. It is
self-contained, with no server, libraries or build step.

```bash
python3 src/run_all.py && open dashboard.html
```

It also enforces a minimum group size of five for reported scores and hides the exact count
when a filter falls below that threshold. The demo is synthetic; this interface safeguard
does not make a real-data HTML file anonymous or prevent access to its embedded payload.

## Try it on your own survey

**[Employee survey](https://d0m3n1c0x.github.io/engagement-survey-analytics/tool/)** follows a company from one survey
to the next, in the browser, in English or Italian. Load the answers in Excel or CSV, one row per person; the file never
leaves the computer.

| Section | What it answers |
|---|---|
| **Data** | Which question belongs to which topic, which are worded the other way round, and what looks wrong in the file |
| **Results** | Scores with intervals, eNPS, and where acting would matter most (Johnson's relative weights) |
| **Teams** | Which teams are far from the company beyond chance, with a page for each manager |
| **Comments** | What people wrote in English, Italian, Polish, German and Spanish, by theme and tone; you can add your own themes |
| **Compare** | What moved since the previous survey, and what chance alone could explain |
| **Plans** | Draws which teams start now and which wait, says how small an effect the next survey could see, then **tells whether the plan worked** against the teams that waited |
| **Documents** | A Word note for management, an Excel workbook, one Word page per team |

No figure comes from fewer than five answers, and when hiding one team would let you work it out from the total, a second
is hidden too. The work can be saved in one file encrypted with your password. When the file holds only the people who
answered and another HR tool keeps your [staff list](https://d0m3n1c0x.github.io/staff/) on the device, the response rate is
estimated from its number of people, the only thing this page can read of it.

Every calculation has a twin in Python and CI compares the two on this repository's data and on random surveys:
[`src/tool_reference.py`](src/tool_reference.py) for the scores (3,782 values), [`src/survey_followup.py`](src/survey_followup.py)
for the comparison and the plans (9,276), [`src/comment_themes.py`](src/comment_themes.py) for 1,147 comments. How often
the method cries wolf, and where it is weak, is in [the methodology](docs/methodology.md#11-the-browser-tool-two-surveys-the-plans-five-languages-web).
It has been tried on invented files only, not yet on a real company's.

## The workbook

[`deliverables/engagement_survey.xlsx`](deliverables/engagement_survey.xlsx) holds the read-out's core
figures as live formulas over the 3,483 invitee rows: each respondent's favourable share per dimension is a
formula, and the other sheets average them into the dimension scores by department, the response rates, the
eNPS and the team table that sets engagement against resignations by quartile. Its Reconciliation sheet sets
286 figures against the Python values; CI recalculates the file with LibreOffice and fails if one disagrees,
through [excel-twin](https://github.com/D0M3N1C0X/excel-twin). The pipeline stays standard-library only:

```bash
pip install -r tools/requirements.txt
python3 tools/build_workbook.py
excel-twin recalc deliverables/engagement_survey.xlsx build/ && excel-twin check build/engagement_survey.xlsx
```

## The manager briefing pack

[`deliverables/manager_briefings.html`](deliverables/manager_briefings.html): one printable page per team for the
conversation after the survey. Each page answers the three questions a manager has: where the team stands against
the company, what to keep, and what to work on first, with two questions to open the discussion for each priority.

- **Only differences the data can carry.** A line says *above* or *below* the company only when the team's interval
  leaves the company figure out; the intervals are sized for the whole page, so chance alone calls a difference on
  about one page in ten. Shuffling respondents across teams checks it: about one in seven, which the page's limits
  say. 146 of the 207 teams differ from the company somewhere; the rest are told so plainly.
- **Priorities that matter.** What to work on weighs each gap by how much that dimension drives engagement across
  the company (the relative weights of section 2).
- **Confidentiality.** No item-level results and no comments; a team with fewer than five answers gets a page
  that shows nothing and says why (none in this survey: Velatura's teams have 14 to 19 people).

## Analyse a survey locally

The public workflow above regenerates only the synthetic demo. For a private CSV export,
run the separate local entry point. It reads files on your computer and makes no network
requests:

```bash
python3 src/local_run.py \
  --data-dir /secure/path/survey-csv \
  --output-dir /secure/path/new-analysis-folder \
  --survey-name "Employee survey" \
  --field-window "1-30 September 2026"
```

The input follows the schemas in [`data/README.md`](data/README.md): one row per invitee in
`survey_responses.csv`, matching survey instrument and team roster files, and the eight
supported driver dimensions. `survey_comments.csv` is optional. The optional
`comment_themes_truth.csv` is only for an independently labelled reference set. The tool
checks IDs, joins, score ranges and team sizes, then applies the minimum group size to
reported results. The eight-driver model runs only when at least 50 complete responses span
five or more teams; otherwise the report explains why it was skipped.
Use pseudonymous response IDs and keep both source and output folders outside this repository.
The output folder must be new or empty.

Local mode writes an aggregate Markdown report, SVG charts and an optional offline HTML
dashboard. The report omits raw comments and team identifiers. The dashboard omits free text
and rare filter labels, but embeds respondent-level scores and segment indexes to make its
filters work. It is confidential data, not anonymised data or an access-control mechanism;
store it only in an approved, access-controlled location. To avoid creating the dashboard,
add `--report-only`.

The five-person suppression rule is a product safeguard, not a GDPR guarantee. Review lawful
basis, purpose, retention, access and small-group disclosure risks with the organisation's
privacy specialist before using employee data.

---

## What the analysis found

**Participation is the first finding, not a footnote.** 77.1% responded — but 67% in
Operations against 85% in Finance, and 59% among shift workers against 83% everywhere else.
Those gaps show who is represented; they do not tell us what non-respondents would have said.

**The headline is an engagement index of 57% favourable and an eNPS of −6.** Career Growth
scores lowest at 33% favourable, Inclusion & Belonging highest at 80%.

![Dimension scores](reports/figures/01_dimension_scores.svg)

**But what scores badly and what matters are different questions.** A relative weight
analysis (Johnson's method — the drivers are far too correlated for raw regression
coefficients) splits the 33% of explained variance across the eight dimensions:

![Impact against performance](reports/figures/04_impact_vs_performance.svg)

- **Manager Support carries 33% of the explained variance** — about twice the bottom four
  dimensions combined (17%) — and came first in *every one* of 120 bootstrap resamples.
- **Recognition (22% impact, 42% favourable) and Career Growth (18%, 33%)** sit in the
  fix-first quadrant: high impact, low score.
- **Pay & Benefits scores 42% favourable and carries 3% impact.** Pay is near the bottom of the
  scores, and it still is not what separates an engaged employee from a disengaged one here (in the
  comments it comes ninth of ten themes). That is by construction, the generator gives pay
  6% of the weight, and the analysis finds it; on a real survey it would be an uncomfortable finding,
  which is why it ships with a bootstrap behind it. Set against the planted weights, the ranking puts 6
  of 8 dimensions in place and swaps only Recognition and Career Growth, which the bootstrap already could
  not order.

**The company average hides the teams.** Across 56 teams with at least 15 respondents, the
respondent-level engagement index runs from 24% to 93%; its bottom decile is 35% against 83%
at the top. Eight teams have a 95% bootstrap interval below the observed company mean. This is an
exploratory screen, without multiplicity adjustment, and the company mean includes those
teams. Teams in the top quartile on Manager Support score 72% against 39% in the bottom
quartile, a 33-point descriptive gap inside this synthetic company.

**The free-text pattern is exploratory.** Across 44 eligible department-and-theme
combinations, the share of distinct commenters raising a theme correlates **r = −0.62** with
the favourable score on the mapped dimension. This is a descriptive cross-check, not
independent validation or evidence that commenters represent the workforce.

![Theme sentiment](reports/figures/05_theme_sentiment.svg)

---

## Does the survey tell us who will leave? Only team by team

The survey is confidential, so no answer can be traced to a person, and resignations sit in the HRIS.
The only honest join is the team: each team's scores at fieldwork against its resignations over the
next twelve months ([`data/team_followup.csv`](data/team_followup.csv), team totals only). That answers
the question leadership asks, *do low-scoring teams lose more people?*, and refuses the one it
sometimes asks, *which of the people who answered badly will leave?* The first two months of that year are
Velatura's recorded exits, from the employee file; the ten after the June snapshot are simulated.

**The lowest-scoring quarter of teams lost 15.2% of its people in a year; the highest, 6.8%.** Every
10 points of team engagement go with 0.87 times the resignation rate (0.82-0.92, Poisson with headcount
as exposure, departments held constant). Career Growth, Manager Support, Recognition and Workload & Wellbeing
lead and cannot be told apart.

![Team engagement against resignations](reports/figures/07_team_engagement_vs_exits.svg)

In local mode, add an optional `team_followup.csv` (team, headcount, resignations) and the read-out
gains this section; without it, it says so and skips it.

## Did the action plan work? Two waves, and the trap between them

A year after the first survey, half of the teams in the bottom third on Manager Support had a
manager-support action plan, that half drawn at random. The action teams rose **+9.0 points**; the
eligible teams with no plan moved +2.3 with nothing done, and the strongest teams fell 1.1: teams
picked for a low score were partly unlucky, and a before-and-after comparison credits the bounce to
the plan. Against the comparison group the plan is worth **+6.8 points** (95% interval +0.4 to
+13.1, resampling teams). The generator knows the truth, **+8.3**: the interval covers it, and with
34 teams on the plan and 35 waiting the interval is wide, which is what an honest estimate looks like.
The lesson for a real organisation is the design, not the number: pilot a plan on part of the eligible
teams, and the second survey becomes evidence.

![Manager Support a year apart](reports/figures/09_action_plan_waves.svg)

## Does the questionnaire measure what it claims?

Every number above assumes that each of the eight dimensions measures one thing, reliably, the same way in four
translations, and precisely enough to rank a team. Most survey read-outs never check; this one does, and grades each
check against what the generator knows each scale really measures
([`data/measurement_truth.csv`](data/measurement_truth.csv)):

- **Reliability.** Cronbach's alpha runs from 0.73 to 0.89, within 0.06 of the true reliability on every scale. Where
  it runs high, the five-point rounding of similar questions errs the same way and alpha counts it as signal: on a
  coarse scale alpha is an upper bound.
- **Eight scales, eight things.** Every item sits with its own scale (154 of 154 comparisons); the scales are distinct
  (HTMT at most 0.43, against a 0.85 warning line); parallel analysis keeps 8 factors from 22 items. Corrected for
  unreliability, the correlations between scales land within 0.01 of the true ones, against 0.06 uncorrected.
- **Same meaning in every country.** A differential item functioning screen, 44 tests by country and by shift work:
  no item flagged. Nothing was planted, so the screen raises no false alarm.
- **Can a team be ranked?** Team means are most reliable for Manager Support (ICC(2) 0.93) and least for Leadership &
  Direction (0.57); a team needs 12 respondents for its engagement index to be ranked with reliability 0.70.
- **A 12-question pulse**, chosen on half the teams and tested on the other half: driver ranking 0.93 against the
  full survey's with the same top three, team engagement means 0.98.

![Scale distinctness](reports/figures/10_scale_distinctness.svg)

## And on a real survey?

Synthetic data can grade a method; it cannot show that real surveys behave this way. So
[section 7 of the read-out](reports/survey_report.md#7-do-these-findings-hold-in-a-real-survey) puts four findings to
the UK Civil Service People Survey: 1,601 published results from 172 departments and agencies, 2009 to 2024, every
row checked against the government's own files.

| Finding | Here | In the real survey |
|---|---|---|
| Where fewer people answer, those who do are less engaged | correlation 0.39 | **holds**: 0.36 to 0.54, in each of 12 years |
| Pay scores low and moves engagement little | 3% of the explained variance | **holds**: 3%, last of nine themes |
| The manager is the first driver | 33%, first of eight | **does not hold between organisations**: 7%, eighth of nine; the work and the leadership lead |
| Low engagement goes with leaving | 15.2% against 6.8% resigned | **holds for changes**: when an organisation's engagement falls, more of its people want to go (correlation -0.72); the level alone says little |
| The worst scorers rise with nothing done | +2.3 points | **holds**: +2.3 a year later, 1.3 more than everyone else, in 15 years of 15 |

The disagreement is the useful line: a driver ranking belongs to the survey, and to the unit, it came from.
Published tables have no individual answers, so the questionnaire checks and the text pipeline are not tested on
real data here, and the read-out says so.

![Change in engagement against change in wanting to leave](reports/figures/12_real_leaving.svg)

## The part most survey projects skip: scoring the text pipeline

Themes come from a keyword lexicon and sentiment from a word list with negation handling —
both in [`src/textlib.py`](src/textlib.py), both readable and arguable, because anything an
HR team publishes from free text has to survive the question *"how did you decide that?"*.

Neither is trusted without a measurement. The generator writes out which themes each comment
was built from, and the analysis scores itself against those labels before quoting anything:

| Measure | Result |
|---|---|
| Comments tagged with at least one theme | 98% of 1,154 verbatims |
| Macro F1 across ten themes | **0.94** |
| Weakest theme (Manager relationship) | comments that mention a manager in passing get pulled in |
| Sentiment vs the labelled tone | 68% of negative, 74% of positive comments correct |
| Respondent's average comment sentiment vs their own eNPS (descriptive) | **r = 0.34** |

That correlation is descriptive and not an external validation. The text pipeline does not
judge an individual employee or comment.

And the F1 has a ceiling of its own worth stating: the verbatims are assembled from a
template bank, so a keyword lexicon has an easier job here than it would on real free text.
The evaluation proves the pipeline is *measured* and that its weak spot is known — not that
0.94 would survive contact with a real corpus.

---

## Method notes

- **Team-cluster bootstrap intervals** for company and department means when multiple teams
  contribute; one-team subsets fall back to resampling respondents. Team scores resample people
  within the team. Each person contributes one mean score per measure, so a respondent with more
  answered items does not count as more independent evidence.
- **Descriptive group comparisons** for departments and teams. No significance claim is
  made, and the team intervals are not adjusted for multiple comparisons.
- **Johnson's relative weights** for driver impact, plus **120 team-cluster bootstrap resamples**
  to show which parts of the ranking are stable. The report says explicitly which dimensions swap
  places and should not be argued about.
- **A five-respondent reporting threshold** for score cells and theme contributors. The
  public dashboard embeds synthetic row-level answers. Local mode omits text and rare filter
  labels, but its HTML still embeds respondent-level scores; this is confidential data, not
  anonymised data or an access-control mechanism.
- **Association, not causation.** Cross-sectional survey data cannot prove that improving a
  driver raises engagement; the report says so wherever a number could be read as a promise.

Everything is implemented from scratch in [`src/statlib.py`](src/statlib.py) — including a
Jacobi eigenvalue solver, since relative weight analysis needs to decompose the predictor
correlation matrix.

---

## What's inside

```
├── dashboard.html                one self-contained interactive file
├── src/
│   ├── generate_survey.py        synthetic survey: instrument, answers, verbatims
│   ├── surveylib.py              favourable scoring, eNPS, segments, the confidentiality gate
│   ├── statlib.py                cluster bootstrap, OLS, Jacobi eigen, relative weights
│   ├── textlib.py                tokeniser, theme lexicon, sentiment, TF-IDF, redaction
│   ├── viz.py                    dot plot with CIs, heatmap, quadrant, diverging bars
│   ├── analysis_scores.py        module 1 - participation and scores
│   ├── analysis_drivers.py       module 2 - key driver analysis
│   ├── analysis_text.py          module 3 - free text, scored before it is believed
│   ├── analysis_measurement.py   module 6 - reliability, structure, invariance, team reliability, a pulse
│   ├── analysis_public.py        module 7 - four findings put to a real survey
│   ├── tool_reference.py         the browser tool's scores, checked against web/engine.js
│   ├── survey_followup.py        two surveys and the action plans, checked against web/followup.js
│   ├── comment_themes.py         comments in five languages, checked against web/comments.js
│   ├── fetch_csps.py             builds and checks the real-survey snapshot (by hand; the pipeline is offline)
│   ├── build_dashboard.py        payload + HTML + JS for the dashboard
│   ├── build_briefings.py        one printable page per team: deliverables/manager_briefings.html
│   ├── run_all.py                synthetic demo pipeline
│   └── local_run.py              validated local CSV workflow
├── data/                         generated CSVs + data dictionary; source/ = Velatura, copied from hr-people-analytics;
│                                 public/ = the UK Civil Service People Survey, published results
├── web/                          the Employee survey tool: no libraries, nothing sent anywhere
├── tools/build_site.py           assembles the published site, tool and samples included
└── reports/
    ├── survey_report.md          the written read-out
    └── figures/                  12 SVG charts
```

Four tables: the invite list with every answer, the free-text verbatims, the team roster and
the questionnaire itself. Column-by-column definitions — and an honest list of the effects
deliberately planted in the generator — are in [`data/README.md`](data/README.md).

## Run it

```bash
python3 src/run_all.py
```

Regenerates the data, runs the eight analyses, writes twelve charts, assembles the read-out and
builds the dashboard. It takes less than a minute. **No packages to
install** — Python 3.10 or newer and nothing else.

```bash
python3 -m unittest discover -s tests
```

runs the tests, also with no packages: bootstrap reproducibility, respondent-level scoring,
local CSV validation, the hand-written statistics against known values and their defining
properties, and every figure in the findings above against the read-out. The browser tool has its own:

```bash
for f in tests/js/check_*.mjs; do node "$f"; done      # the same figures as Python
npm ci && npx playwright install chromium
python3 tools/build_site.py && npm run test:e2e         # the page in a real browser
```

To publish the dashboard as a live page, enable GitHub Pages with "GitHub Actions" as the
source; [`.github/workflows/pages.yml`](.github/workflows/pages.yml) deploys it on every
push to `main`.

<!-- portfolio-map:start · generated from d0m3n1c0x.github.io/map/portfolio.json by tools/map.py; edit there, not here -->
## Part of one system

<a href="https://d0m3n1c0x.github.io/map/#map-engagement-survey-analytics"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://d0m3n1c0x.github.io/map/img/engagement-survey-analytics-dark.svg">
  <img alt="Map of the portfolio with engagement-survey-analytics highlighted: takes from hr-people-analytics, excel-twin; gives to nothing, it is where the chain ends." src="https://d0m3n1c0x.github.io/map/img/engagement-survey-analytics-light.svg" width="100%">
</picture></a>

**On its own:** A survey analysed end to end: non-response bias, key drivers with bootstrap stability, a text pipeline scored against labelled data, a dashboard that hides groups under five respondents, and a browser tool that compares two surveys and tells whether the action plans worked.
**In the system:** It surveys Velatura's own people, team by team in the org chart of hr-people-analytics, and the link it finds there holds in the employee file too: low engagement goes with 1.77 times the odds of resigning.

| | |
|---|---|
| **Takes from** | [hr-people-analytics](https://github.com/D0M3N1C0X/hr-people-analytics) (employee file and org chart) · [excel-twin](https://github.com/D0M3N1C0X/excel-twin) (the check that every Excel figure matches Python) |
| **Gives to** | the reader: it is where the chain ends |

[See the whole map →](https://d0m3n1c0x.github.io/map/) · every arrow checked against the code
<!-- portfolio-map:end -->

## About

Built by **Domenico Perroni** — HR advisory, people analytics and media education, based in Kraków.
[GitHub profile](https://github.com/D0M3N1C0X) · [LinkedIn](https://www.linkedin.com/in/domenico-perroni)

MIT licensed. Reuse anything here.

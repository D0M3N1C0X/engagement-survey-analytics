<picture>
  <source media="(prefers-color-scheme: dark)" srcset="site-assets/cover-dark.png">
  <img alt="What the survey says, and whether acting on it worked: 16.8% resigned in the lowest-scoring quarter of teams against 7.3% in the highest; the action plan worth +14.0 points against its comparison group, truth +8.2; 223 figures reconciled with Excel." src="site-assets/cover-light.png">
</picture>

<p align="center">
  <a href="https://d0m3n1c0x.github.io/engagement-survey-analytics/"><b>Open the live dashboard</b></a> ·
  <a href="https://d0m3n1c0x.github.io/engagement-survey-analytics/tool/"><b>Try it on your own survey</b></a> ·
  <a href="reports/survey_report.md">Read the read-out</a> ·
  <a href="deliverables/engagement_survey.xlsx">The workbook</a> ·
  <a href="deliverables/brief.pdf">One-page brief</a>
</p>

<p align="center"><sub>Part of a portfolio on HR questions: <a href="https://d0m3n1c0x.github.io/cases/one-organisation.html">read it as one story</a>. This survey runs on a synthetic organisation of its own.</sub></p>

<p align="center">
  <a href="https://github.com/D0M3N1C0X/engagement-survey-analytics/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/D0M3N1C0X/engagement-survey-analytics/actions/workflows/ci.yml/badge.svg"></a>
  <img alt="Python 3.10+" src="https://img.shields.io/badge/python-3.10%2B-0071e3">
  <img alt="No dependencies" src="https://img.shields.io/badge/dependencies-none-5e5ce6">
  <img alt="MIT licence" src="https://img.shields.io/badge/licence-MIT-6e6e73">
</p>

## Why this matters

This repository now has two clear paths: a reproducible synthetic demo and a separate local-only
CSV analysis workflow. The read-out covers participation, respondent-level scores, exploratory
key-driver analysis and measured free-text methods. It remains an analysis prototype, not a
hosted or validated production HR service.

> **Synthetic data.** The survey, the answers and the comments are generated with a fixed
> seed by [`src/generate_survey.py`](src/generate_survey.py). No real employee wrote any of
> this. What is meant to be judged is the method.

---

## For the people who will use it

| If you are | Start with |
|---|---|
| An HR director with five minutes | [The one-page brief](deliverables/brief.pdf): four decisions - how to quote engagement, where to invest, where retention effort goes, how to prove action plans work - and what the survey cannot say. Rebuilt from the same functions as the read-out; printable on A4 |
| Anyone about to quote "our engagement" | [Is it the workforce, or only the people who answered?](reports/survey_report.md#is-it-the-workforce-or-only-the-people-who-answered): raking to the invite list, the team-level trace of disengaged people not answering, and a sensitivity range. 54% of respondents are engaged; across the workforce probably 50-53%, and the generator's truth (50.7%) sits inside |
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

**[The survey check](https://d0m3n1c0x.github.io/engagement-survey-analytics/tool/)** runs the core of this
read-out on any survey export, in the browser: load the answers (one row per person, a team column, questions
scored 1 to 5) and, optionally, the questionnaire. You get each dimension's favourable score with a
team-clustered bootstrap interval, the eNPS, what drives engagement (Johnson's relative weights, only with 50
complete respondents in five or more teams) and results by team, with every team under five respondents
hidden, not even its count shown. Results export to Excel; the file never leaves the computer.

Its engine, [`web/engine.js`](web/engine.js), is checked on every change against
[`src/tool_reference.py`](src/tool_reference.py) on this repository's data and 25 random surveys: 3,111 values
agree. Building that check found a real bug in the read-out's loader: an eNPS of 0, the strongest detractor,
was read as no answer. It is fixed; the headline eNPS stays −12.

## The workbook

[`deliverables/engagement_survey.xlsx`](deliverables/engagement_survey.xlsx) holds the read-out's core
figures as live formulas over the 3,800 invitee rows: each respondent's favourable share per dimension is a
formula, and the other sheets average them into the dimension scores by department, the response rates, the
eNPS and the team table that sets engagement against resignations by quartile. Its Reconciliation sheet sets
223 figures against the Python values; CI recalculates the file with LibreOffice and fails if one disagrees,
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
  say. 114 of the 144 teams with results differ from the company somewhere; the rest are told so plainly.
- **Priorities that matter.** What to work on weighs each gap by how much that dimension drives engagement across
  the company (the relative weights of section 2).
- **Confidentiality.** No item-level results and no comments; the 5 teams with fewer than five answers get a page
  that shows nothing and says why.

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

**Participation is the first finding, not a footnote.** 72.4% responded — but 61% in
Operations against 83% in Finance & Legal, and 57% among shift workers against 79% at a desk.
Those gaps show who is represented; they do not tell us what non-respondents would have said.

**The headline is an engagement index of 54% favourable and an eNPS of −12.** Career Growth
scores lowest at 32% favourable, Inclusion & Belonging highest at 79%.

![Dimension scores](reports/figures/01_dimension_scores.svg)

**But what scores badly and what matters are different questions.** A relative weight
analysis (Johnson's method — the drivers are far too correlated for raw regression
coefficients) splits the 38% of explained variance across the eight dimensions:

![Impact against performance](reports/figures/04_impact_vs_performance.svg)

- **Manager Support carries 40% of the explained variance** — nearly three times the
  bottom four dimensions combined (14%) — and came first in *every one* of 120 bootstrap
  resamples.
- **Career Growth (19% impact, 32% favourable) and Recognition (14%, 40%)** sit in the
  fix-first quadrant: high impact, low score.
- **Pay & Benefits scores 41% favourable and carries 4% impact.** Pay is the loudest theme
  in the free text and near the bottom of the scores, and it still is not what separates an
  engaged employee from a disengaged one here. That is an uncomfortable finding to present,
  which is exactly why it ships with a bootstrap behind it.

**The company average hides the teams.** Across 86 teams with at least 15 respondents, the
respondent-level engagement index runs from 18% to 94%; its bottom decile is 29% against 80%
at the top. Nineteen teams have a 95% bootstrap interval below the observed company mean. This is an
exploratory screen, without multiplicity adjustment, and the company mean includes those
teams. Teams in the top quartile on Manager Support score 72% against 36% in the bottom
quartile, a 37-point descriptive gap inside this synthetic company.

**The free-text pattern is exploratory.** Across 44 eligible department-and-theme
combinations, the share of distinct commenters raising a theme correlates **r = −0.55** with
the favourable score on the mapped dimension. This is a descriptive cross-check, not
independent validation or evidence that commenters represent the workforce.

![Theme sentiment](reports/figures/05_theme_sentiment.svg)

---

## Does the survey tell us who will leave? Only team by team

The survey is confidential, so no answer can be traced to a person, and resignations sit in the HRIS.
The only honest join is the team: each team's scores at fieldwork against its resignations over the
next twelve months ([`data/team_followup.csv`](data/team_followup.csv), team totals only). That answers
the question leadership asks, *do low-scoring teams lose more people?*, and refuses the one it
sometimes asks, *which of the people who answered badly will leave?*

**The lowest-scoring quarter of teams lost 16.8% of its people in a year; the highest, 7.3%.** Every
10 points of team engagement go with 0.85 times the resignation rate (0.80-0.90, Poisson with headcount
as exposure, departments held constant). Recognition, Career Growth and Manager Support lead and cannot
be told apart; Pay & Benefits, the loudest theme in the comments, has the weakest link to who stays.

![Team engagement against resignations](reports/figures/07_team_engagement_vs_exits.svg)

In local mode, add an optional `team_followup.csv` (team, headcount, resignations) and the read-out
gains this section; without it, it says so and skips it.

## Did the action plan work? Two waves, and the trap between them

A year after the first survey, half of the teams in the bottom third on Manager Support had a
manager-support action plan, that half drawn at random. The action teams rose **+15.2 points**; the
eligible teams with no plan moved +1.2 with nothing done, and the strongest teams fell 3.8: teams
picked for a low score were partly unlucky, and a before-and-after comparison credits the bounce to
the plan. Against the comparison group the plan is worth **+14.0 points** (95% interval +7.8 to
+20.4, resampling teams). The generator knows the truth, **+8.2**: the interval covers it, and the
estimate lands above it by chance, which with 23 teams a side is what an honest estimate looks like.
The lesson for a real organisation is the design, not the number: pilot a plan on part of the eligible
teams, and the second survey becomes evidence.

![Manager Support a year apart](reports/figures/09_action_plan_waves.svg)

## Does the questionnaire measure what it claims?

Every number above assumes that each of the eight dimensions measures one thing, reliably, the same way in four
translations, and precisely enough to rank a team. Most survey read-outs never check; this one does, and grades each
check against what the generator knows each scale really measures
([`data/measurement_truth.csv`](data/measurement_truth.csv)):

- **Reliability.** Cronbach's alpha runs from 0.72 to 0.87, within 0.06 of the true reliability on every scale. Where
  it runs high, the five-point rounding of similar questions errs the same way and alpha counts it as signal: on a
  coarse scale alpha is an upper bound.
- **Eight scales, eight things.** Every item sits with its own scale (154 of 154 comparisons); the scales are distinct
  (HTMT at most 0.39, against a 0.85 warning line); parallel analysis keeps 8 factors from 22 items. Corrected for
  unreliability, the correlations between scales land within 0.02 of the true ones, against 0.06 uncorrected.
- **Same meaning in every country.** A differential item functioning screen, 44 tests by country and by shift work:
  no item flagged. Nothing was planted, so the screen raises no false alarm.
- **Can a team be ranked?** Team means are most reliable for Manager Support (ICC(2) 0.93) and least for Leadership &
  Direction (0.68); a team needs 9 respondents for its engagement index to be ranked with reliability 0.70.
- **A 12-question pulse**, chosen on half the teams and tested on the other half: driver ranking 0.98 against the
  full survey's, team engagement means 0.99.

![Scale distinctness](reports/figures/10_scale_distinctness.svg)

## The part most survey projects skip: scoring the text pipeline

Themes come from a keyword lexicon and sentiment from a word list with negation handling —
both in [`src/textlib.py`](src/textlib.py), both readable and arguable, because anything an
HR team publishes from free text has to survive the question *"how did you decide that?"*.

Neither is trusted without a measurement. The generator writes out which themes each comment
was built from, and the analysis scores itself against those labels before quoting anything:

| Measure | Result |
|---|---|
| Comments tagged with at least one theme | 97% of 1,234 verbatims |
| Macro F1 across ten themes | **0.93** |
| Weakest theme (Manager relationship) | comments that mention a manager in passing get pulled in |
| Sentiment vs the labelled tone | 67% of negative, 71% of positive comments correct |
| Respondent's average comment sentiment vs their own eNPS (descriptive) | **r = 0.28** |

That correlation is descriptive and not an external validation. The text pipeline does not
judge an individual employee or comment.

And the F1 has a ceiling of its own worth stating: the verbatims are assembled from a
template bank, so a keyword lexicon has an easier job here than it would on real free text.
The evaluation proves the pipeline is *measured* and that its weak spot is known — not that
0.93 would survive contact with a real corpus.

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
│   ├── build_dashboard.py        payload + HTML + JS for the dashboard
│   ├── build_briefings.py        one printable page per team: deliverables/manager_briefings.html
│   ├── run_all.py                synthetic demo pipeline
│   └── local_run.py              validated local CSV workflow
├── data/                         generated CSVs + data dictionary
└── reports/
    ├── survey_report.md          the written read-out
    └── figures/                  10 SVG charts
```

Four tables: the invite list with every answer, the free-text verbatims, the team roster and
the questionnaire itself. Column-by-column definitions — and an honest list of the effects
deliberately planted in the generator — are in [`data/README.md`](data/README.md).

## Run it

```bash
python3 src/run_all.py
```

Regenerates the data, runs the six analyses, writes ten charts, assembles the read-out and
builds the dashboard. It took about 17 seconds in the tested environment. **No packages to
install** — Python 3.10 or newer and nothing else.

```bash
python3 -m unittest discover -s tests
```

runs the tests, also with no packages: bootstrap reproducibility, respondent-level scoring,
local CSV validation, the hand-written statistics against known values and their defining
properties, and every figure in the findings above against the read-out.

To publish the dashboard as a live page, enable GitHub Pages with "GitHub Actions" as the
source; [`.github/workflows/pages.yml`](.github/workflows/pages.yml) deploys it on every
push to `main`.

<!-- portfolio-map:start · generated from d0m3n1c0x.github.io/map/portfolio.json by tools/map.py; edit there, not here -->
## Part of one system

<a href="https://d0m3n1c0x.github.io/map/#map-engagement-survey-analytics"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://d0m3n1c0x.github.io/map/img/engagement-survey-analytics-dark.svg">
  <img alt="Map of the portfolio with engagement-survey-analytics highlighted: takes from excel-twin; gives to nothing, it is where the chain ends." src="https://d0m3n1c0x.github.io/map/img/engagement-survey-analytics-light.svg" width="100%">
</picture></a>

**On its own:** A survey analysed end to end: non-response bias, key drivers with bootstrap stability, a text pipeline scored against labelled data, and a dashboard that hides groups under five respondents.
**In the system:** It shares the engine and the look; within the shared organisation, the link it points to holds: low engagement goes with 1.77 times the odds of resigning.

| | |
|---|---|
| **Takes from** | [excel-twin](https://github.com/D0M3N1C0X/excel-twin) (the check that every Excel figure matches Python) |
| **Gives to** | the reader: it is where the chain ends |

[See the whole map →](https://d0m3n1c0x.github.io/map/) · every arrow checked against the code
<!-- portfolio-map:end -->

## About

Built by **Domenico Perroni** — HR advisory, people analytics and media education, based in Kraków.
[GitHub profile](https://github.com/D0M3N1C0X) · [LinkedIn](https://www.linkedin.com/in/domenico-perroni)

MIT licensed. Reuse anything here.

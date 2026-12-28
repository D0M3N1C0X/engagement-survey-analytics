# Changelog

What changed in the analysis, newest first. Figures move only when the data or the method does, and every change
that moves a published number says so here.

## [Unreleased]

- **Files are read by the same code in every HR tool** ([design/](https://github.com/D0M3N1C0X/d0m3n1c0x.github.io/tree/main/design)): figures, dates, women and men, countries. CI
  checks that the copy here is the original.
- A CSV with a quotation mark never closed swallowed the rows after it; it is now refused, with the line. Empty shared texts in an Excel file shifted the ones after them.
- **An estimated response rate** for files that hold only the people who answered, when another HR tool of the site keeps
  the staff list on the device. Only the number of people comes through, never the list.

## [3.0.0] - 2026-12-24: from one survey to the next

**The browser tool becomes a product: Employee survey.** Seven sections in English and Italian, on the same address.
No figure already published in the read-out moves.

- **Two surveys compared**: what moved for the company, topic by topic, which teams moved, and what chance alone
  could explain, with corrections for looking at many topics and teams at once.
- **Action plans that can be judged.** The page draws which teams start now and which wait, says how small an effect the
  next survey could see, keeps owners and actions, and at the next survey gives the verdict against the teams that waited.
  On Velatura: +6.8 points on Manager Support, as in the read-out.
- **Comments in five languages** (English, Italian, Polish, German, Spanish), by theme and tone, with the company's own themes.
  Names, emails and phone numbers are covered and no team is shown.
- **A page per team, a Word note, an Excel workbook, an encrypted working file**, and a check of the files: personal data, duplicates, scales
  other than 1 to 5, questions worded the other way round, the same file loaded twice.
- **Stronger confidentiality**: when the hidden teams together have fewer than five answers, a further team is hidden, because
  the total would give them away. A topic, eNPS or company score from fewer than five answers is hidden too.
- [`src/survey_followup.py`](src/survey_followup.py), [`src/comment_themes.py`](src/comment_themes.py): the references in Python;
  `tests/e2e/`: the page in a real browser; `tools/build_site.py`: the site that is tested is the one published.
- New data: `survey_comments_wave2.csv` with its labels, and `data/comments/`. The other files are unchanged.

Fixed: the playbook, the methodology and the evaluation template still quoted the action plan and the exits as they were before 2.0.0
(+15 and +14 points instead of +9.0 and +6.8; 1.9 times the true effect instead of 1.1; dispersion 0.95 instead of 0.71).

### Four findings put to a real survey

Added, without changing any earlier number:

- **Section 7 of the read-out** ([src/analysis_public.py](src/analysis_public.py)): sixteen years of the UK Civil
  Service People Survey, 172 organisations. The link between silence and disengagement holds in every year, pay is
  the last driver there too, and the lowest scorers rebound in 15 years of 15. The manager as first driver does not
  hold between organisations. Leaving follows the change in engagement far more than its level. Two figures, 11 and 12.
- **`data/public/csps/`**: the snapshot, built by [src/fetch_csps.py](src/fetch_csps.py), with every row checked
  against the government's own file for its year and the checksum pinned.
- **Methodology section 10** (the old 10 is now 11) and `tests/test_public.py`.

Fixed, without changing any published number:

- **Pay is not the loudest theme in the comments**, as the read-out, the README and the brief said: it is ninth of ten (15%
  of commenters); the relationship with the manager is first (30%). It is one of the lowest scores, and the text now
  says only that.
- The comment references come from the generator, not from a hand-labelled sample; the table of the lowest teams counts
  the teams it lists (8, not ten); two sentences on the bootstrap ranks read as English.
- **The browser tool reads files as Excel saves them**: a tab-separated "Unicode text" file, a title above the columns or a
  workbook whose first sheet is a cover note stopped the page. `tests/js/check_table.mjs` checks each in CI. An empty file
  now says so instead of showing nothing.

## [2.0.0] - 2026-12-21: the survey moves to Velatura, the portfolio's shared company

**Every published figure moves**, because the invite list does. The survey no longer runs on an organisation of its
own (3,800 invented people in 149 teams): it runs on Velatura's people, the 3,483 in post on 4 May 2026 in the frozen
employee file and org chart of hr-people-analytics, copied into `data/source/` and checked against that
repository's manifest (`tests/test_source.py`). Departments take Velatura's names (Sales, Tech, Finance, HR),
teams are the org chart's 207, each person's engagement leans on their score in the employee file, and the exits
of May and June 2026 in the follow-up are the file's own; the ten months after June are still simulated.

The method is unchanged and so are the planted effects: the driver weights, the manager effect, non-response,
the comment mix, the action plan and the eight-factor instrument. Every test that grades the analysis against
the truth still passes. Headlines, old to new: response 72.4% to 77.1%; engagement 54% to 57%, eNPS -12 to -6;
lowest against highest quarter of teams 16.8% to 15.2% and 7.3% to 6.8% resigned in a year; the action plan's
effect +14.0 (truth +8.2) to +6.8 (truth +8.3), with 34 teams on the plan.

Fixed on the way:
- **The workforce range now covers the whole sensitivity table** (0 to 20 points less favourable) and says whether
  the truth falls inside it, instead of always saying so. On the old data the 0 to 10 point range held the truth;
  on Velatura's, where non-response follows engagement more strongly, it did not.
- **The workbook cut quartiles differently from Python when the number of teams is not a multiple of four** (144
  was, 207 is not), and broke ties on unrounded averages. Both now follow the read-out: 286 of 286 figures agree.

- **For contributors and first-time readers**: a status line in the README that says how far the project has been
  tested, [CONTRIBUTING.md](CONTRIBUTING.md), issue forms and a pull request template.

## 2026-12-15: does the questionnaire measure what it claims?

Added, without changing any earlier number (the truth file is derived from answers already drawn and uses no random
numbers):

- **Section 6 of the read-out** ([src/analysis_measurement.py](src/analysis_measurement.py)): Cronbach's alpha per
  scale with team-bootstrap intervals; scaling success; HTMT and disattenuated correlations between scales; parallel
  analysis; a differential item functioning screen by country (four translations) and shift work; ICC(1) and ICC(2)
  for team scores and the team size each scale needs; a 12-question pulse chosen on half the teams and tested on
  the other half. One figure, `reports/figures/10_scale_distinctness.svg`.
- **`data/measurement_truth.csv`**: each scale's true reliability and the true correlations between dimensions, so
  every check is graded against what the generator planted.
- **Methodology section 9**, a pulse question and a pitfall in the playbook, 12 tests.
- `viz.heatmap` takes an optional fixed colour domain; existing charts are unchanged.

## Before

Participation and non-response, key drivers, free text scored against labels, survey to turnover, two waves and the
action plan, the manager briefings, the dashboard and the local tool: see the commit history.

# Changelog

What changed in the analysis, newest first. Figures move only when the data or the method does, and every change
that moves a published number says so here.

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

# Methodology

Every number in [the read-out](../reports/survey_report.md) is produced by `src/`. The report's "Method, assumptions
and limits" section states the formulas; this note gives the reasoning a people analytics colleague would ask for:
each choice, the alternative rejected, and where the result stops being trustworthy.

## 1. Why the data is built this way

The survey, answers and comments are synthetic, from a generator with a fixed seed. Four effects are planted so the
analysis can be graded against the truth rather than on style: **non-response** that depends on engagement and shift
work; **drivers** with known weights; **team climate** that drives resignations; an **action plan** with a known
effect. The generator writes the truth for each to `data/*_truth.csv`; the analysis never reads them except to
report how close it came.

## 2. Scoring

| Choice | Why | Alternative rejected |
|---|---|---|
| **Favourable share** (4-5 on a 5-point scale) per respondent, then averaged | Leaders read "% favourable"; it is robust to how people use the middle of the scale | Item-level favourable pooled across answers: someone who answered more items would count as more evidence |
| **Intervals resample teams** when several teams contribute | Answers within a team are correlated (same manager, same work); resampling people would understate the uncertainty | Respondent-level bootstrap or a binomial interval: too narrow |
| **Minimum 5 respondents** for any reported cell | Below that, a result can point at a person | Lower thresholds for "trusted" audiences: thresholds that bend for seniority are not thresholds |

## 3. Who answered ([src/analysis_scores.py](../src/analysis_scores.py), [src/analysis_nonresponse.py](../src/analysis_nonresponse.py))

Response rates by group, and the representation gap (share of respondents minus share invited), come first because
everything after depends on them. Then three checks on whether the company score describes the workforce:

1. **Raking** respondents to the invite list on department, country, level, tenure, work model and shift work.
   Iterative proportional fitting matches each margin in turn; it needs only margins, so no cell has to be large.
   *Alternative:* cell weighting on the full cross-classification, which leaves empty cells at this size. The cost
   of weighting is reported as the Kish effective sample size.
2. **Team response rate against team score among respondents.** Within a team everyone has the same manager and
   survey, so a positive correlation is the visible trace of disengaged people not answering - the part no HRIS
   weighting can correct.
3. **A sensitivity table**: the workforce figure if non-respondents were 0-20 points less favourable than
   respondents like them. Non-response on an unobserved trait cannot be estimated, only bounded; the table is the
   honest form of that.

On this data, weighting recovers about a third of the gap to the true workforce figure; the truth sits at roughly
7 points in the sensitivity table. That is the pattern to expect on real surveys too: weighting helps, and it is not
enough.

## 4. Drivers ([src/analysis_drivers.py](../src/analysis_drivers.py))

**Johnson's relative weights**, with a **team-cluster bootstrap** of the ranking. Survey dimensions are correlated
(0.08 to 0.30 between respondents' dimension means here); ordinary regression hands their shared variance to
whichever wins a near-tie, and the ranking can flip between samples. Relative weights split the explained variance, and the bootstrap's rank ranges show which places in the
ranking are real (Manager Support first in every resample) and which are noise (second to fourth trade places).
Correlations and standardised betas are shown alongside.

*Alternatives rejected:* stated importance ("what matters most to you?"), which measures what people say rather
than what moves engagement; Shapley (dominance) analysis, which relative weights approximate closely at a fraction of the computation; machine-learning importance, opaque
to the audience that has to act.

**Limit.** Cross-sectional associations. The driver ranking says where engagement and a dimension move together,
not what changing the dimension would do. Section 5 is how to find that out.

## 5. Free text ([src/analysis_text.py](../src/analysis_text.py), [src/textlib.py](../src/textlib.py))

A keyword lexicon for themes and a word list with negation for sentiment, both readable. **Measured before used:**
precision, recall and F1 per theme against the themes the generator built each comment from (hand labels, on real data), and sentiment accuracy by tone, are reported before any
theme count. *Alternative:* a language model, which would tag better on real text but cannot be read, argued with,
or run inside the HR team's own machine without sending comments elsewhere. The demo comments come from a template
bank, so the measured scores flatter a keyword approach; the report says so.

Comment participation differs by eNPS group (detractors write twice as often), so theme frequencies describe the
comments, not the workforce.

## 6. Survey to turnover ([src/analysis_turnover.py](../src/analysis_turnover.py))

**Team level only.** The survey is confidential; resignations sit in the HRIS. Joining them person by person would
break the promise that makes people answer. Team scores at fieldwork against resignations in the next twelve
months, in a Poisson model with team headcount as exposure and department held constant; dispersion is checked
(0.71, so no widening needed).

## 7. Did the action plan work? ([src/analysis_waves.py](../src/analysis_waves.py))

**Difference in differences on teams**, with a comparison group of eligible teams that had no plan, drawn at
random. Teams chosen for a low score bounce back with nothing done (regression to the mean); a before-and-after
comparison credits the bounce to the plan. Here the naive before-and-after is 1.1 times the true effect, and the
difference in differences covers the truth with an interval wide enough to say how little 34 teams a side can
settle.

## 8. Manager briefings ([src/build_briefings.py](../src/build_briefings.py))

The one exception to "group comparisons are descriptive": a page tells a manager where the team differs from the
company, so its intervals are adjusted (t intervals on the team's respondents, Bonferroni over the nine lines). A
shuffle of respondents across teams, which leaves only chance, checks how often a page flags something by chance.

## 9. Does the questionnaire measure what it claims? ([src/analysis_measurement.py](../src/analysis_measurement.py))

| Check | Method | Why this one | Alternative considered |
|---|---|---|---|
| Reliability | Cronbach's alpha per scale, 200 team-bootstrap resamples, item-rest correlations | The figure every survey vendor quotes, so the one a reader can compare | McDonald's omega: better when items load unequally, but on two- and three-item scales the one-factor model behind it is barely identified |
| Items sit with their scale | Scaling success: corrected item-own-scale correlation above every item-other-scale correlation by two standard errors | Item by item, readable without a factor model | A confirmatory factor analysis: the standard in journals, but it needs a fitting routine this repository would have to write from scratch, and with eight correlated factors its fit indices would add little the three checks here do not already show |
| Scales are distinct | HTMT (Henseler, Ringle & Sarstedt 2015) with a 0.85 limit; correlations disattenuated by the two alphas | HTMT detects overlapping scales far more reliably than the Fornell-Larcker criterion | Fornell-Larcker: still common, but shown by Henseler and others to miss most overlaps |
| Number of factors | Parallel analysis (Horn 1965), 95th percentile of 20 random datasets | Eigenvalue above one keeps too many factors with 22 items | Scree plot: a judgement call |
| Same meaning by group | Item on the rest of its scale, then add group and group x rest (uniform and non-uniform DIF), F test, Holm over 44 tests, flag only with a change in R² of 0.035 or more (Jodoin & Gierl 2001) | With 2,000+ answers, a p-value alone flags trivial differences | Ordinal logistic DIF: the textbook model for five-point items; the linear version is a close approximation on five points and needs no new solver. Multi-group CFA (configural, metric, scalar invariance): the journal standard, out of scope for the same reason as CFA |
| Team scores | ICC(1) and ICC(2) from a one-way ANOVA (Bliese 2000); respondents needed for ICC(2) = 0.70 by Spearman-Brown | It answers the manager's question: is my team's number about my team? | Reporting team scores with intervals only: done in the briefings, but it does not tell the HR team how large a team must be before ranking makes sense |
| Pulse | Best item per dimension by item-rest correlation, two for the two heaviest drivers, two engagement items; chosen on half the teams, judged on the other half | Choosing and judging on the same answers flatters the short form | Choosing by factor loadings: equivalent here; by wording: worth doing on a real survey, with the people who will answer it |

**Where alpha misleads.** Alpha assumes the items of a scale measure it equally well and that their errors are
unrelated. On a five-point scale the second assumption fails a little: questions that measure the same thing round in
the same direction, and alpha reads that shared rounding as signal. The truth file shows the size of it here.

## 10. Four findings on a real survey ([src/analysis_public.py](../src/analysis_public.py))

**Why this survey.** What was wanted is a real engagement survey, repeated, with a response rate and a question on
leaving, that anyone can download. The European Working Conditions Survey has individual answers but its licence is
personal; the US federal survey (FEVS) has them too, but its site refuses automated downloads. The UK Civil Service
People Survey publishes organisation results only, under an open licence, for sixteen years. The panel is worth more
here than individual answers would be: three of the four checks need the same unit seen twice or many units at once.

**Within the year.** Every figure is taken against that year's average organisation, so a result cannot be the whole
service moving (it did: the index rose about 7 points from 2009 to 2024). Intervals resample organisations with all
their years, because an organisation's results in two years are not two independent facts.

**Drivers.** Section 2's method, unchanged, on nine themes. With organisations as the unit this is a between-organisation
ranking; reading it as "what matters to people" is the ecological fallacy, and the report's paragraph on the manager is
about exactly that.

**Leaving.** Levels first, then first differences: each organisation against itself a year earlier. Differencing removes
whatever is fixed about an organisation; it does not remove what changes at the same time (a reorganisation can lower
engagement and make people want to go), and both answers come from the same people on the same day. The slope is also
given without moves of 10 points or more, since a few small organisations make the largest ones.

**Regression to the mean.** Thirds are cut within each year on one score, and followed for one year. The highest third
is the control the argument needs: a programme could explain why the lowest rose, not why the highest fell. The test
suite checks the function on pure noise (the rebound is the whole distance) and on fixed scores (there is none).

**Rejected.** Weighting by size: the file has no headcounts. Comparing Velatura's scores with the Civil Service's: the
index is built differently and the questions are not the same; only the patterns are set side by side.

## 11. The browser tool: two surveys, the plans, five languages ([web/](../web/))

Each calculation of the page has a twin in Python, and CI fails if one figure differs: `engine.js` and
[tool_reference.py](../src/tool_reference.py), `followup.js` and [survey_followup.py](../src/survey_followup.py),
`comments.js` and [comment_themes.py](../src/comment_themes.py).

**What moved for the company.** The change of each score, with an interval that resamples whole teams in both surveys.
A change is called "moved" only if it survives Holm's correction for the number of topics on the page; an interval that
excludes zero without surviving it is "perhaps". With nothing changing, 9% of 150 simulated pairs of surveys had at
least one topic flagged, "perhaps" included.

**Which teams moved.** The change over its standard error, with one variance pooled over all teams, because eight
answers are too few to estimate one's own. Flags follow Benjamini-Hochberg at 10%. With nothing changing, 13% of 800
simulated surveys flagged some team.

**Did the plan work?** Mean change of the plan's teams minus that of the waiting teams, with Welch's t interval. The
read-out (section 7) resamples teams instead: +0.4 to +13.1 against Welch's +0.1 to +13.5 on the same data. The page uses
Welch because it needs no random numbers and Excel can repeat it. With a useless plan given to the lowest teams, it
was wrongly called better or worse in 6% of 800 simulations. When no team waited, each plan team is matched to one that
started within ten points of it. That is weaker, and the page says so: in the same simulations 1.2 of the 6.9 points of
pure bounce were left in the effect. Fewer than three teams on a side get no verdict.

**Before a plan starts.** The teams are drawn from a numbered seed, so anyone can repeat the draw. The page shows the smallest
effect such a pilot would see four times in five, counting only the noise of the survey; teams also change for their
own reasons, so the real figure is somewhat larger.

**Who is hidden.** No figure from fewer than five answers, for a team, a topic or the company. When the hidden teams
together have fewer than five answers, their score could be worked out from the total, so the next smallest is hidden
too. This does not protect against someone who combines several splits of the same file by hand.

**Comments.** Word lists in English, Italian, Polish, German and Spanish
([lexicon.txt](../data/comments/lexicon.txt)), the language told by its small words. On 180 invented comments written
for this purpose the themes reach F1 0.93 (between 0.93 and 0.99 by language); on the example company's 1,144, precision is 0.85 and
recall 0.98. **These figures flatter the method**: the same author wrote the comments and the lists, with the
comments in view. On real comments expect less, above all on recall: label a sample before quoting a share. A tone is given to 72% and
84% of the comments, and is right for 95% and 89% of those.

## 12. What changes on real data

| Here | In a real survey |
|---|---|
| The whole invite list with HRIS attributes | Often only respondents are exported; ask for the invite list, or the non-response check cannot run |
| The generator's own label for every comment | Label a random 200 before trusting a theme count |
| A planted action effect | No truth: the comparison group is what stands in for it, so plan it before the plans start |
| Clean team mapping | Re-orgs between waves break team comparisons; freeze a mapping at fieldwork |
| A truth file for the scales | None: the measurement checks are the evidence, and a scale that fails them is reworded before its score is reported |
| The same wording in every country | Translations drift; run the DIF screen on the first wave of any new translation, and back-translate any item it flags |

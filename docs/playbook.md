# Playbook: from survey to action, and proof that the action worked

For the HR business partner or employee-listening lead who runs the survey cycle. It turns the read-out into a
calendar, says who does what with each result, and lists the mistakes that make a survey worse than no survey: the
ones that cost the next survey its honesty. The reasoning behind each method is in [methodology.md](methodology.md);
the forms are in [templates/](../templates/).

## The cycle

| When | Step | Owner | Output |
|---|---|---|---|
| 6 weeks before | Agree the [confidentiality standard](../templates/en/confidentiality-standard.md); inform workers' representatives where required | HR director | Signed standard; reporting threshold fixed at 5 |
| 4 weeks before | Freeze the invite list **with HRIS attributes for everyone**, and the team mapping | HRIS | The file the non-response check needs |
| Fieldwork (3 weeks) | Response rates by department and shift twice a week; push where it is lowest | HRBPs | Response rate by group; no individual chasing |
| Week 1 after | Run the pipeline; check representation and non-response before quoting anything | People analytics | Read-out; weighted figure and sensitivity range |
| Week 2 | Leadership read-out: the company figure as a range, the drivers, the teams | HR director | Two or three company priorities, not eight |
| Weeks 3-6 | [Team sessions](../templates/en/action-planning-session.md) with the manager briefing page | Managers, HRBP support | One [team action plan](../templates/en/team-action-plan.md) per team |
| Before plans start | Decide which plans will be [evaluated](../templates/en/action-evaluation-design.md), and draw the comparison group: the [Employee survey tool](https://d0m3n1c0x.github.io/engagement-survey-analytics/tool/) does the draw and says how small an effect it could see | People analytics + HR director | A list of teams starting now and teams starting later |
| Next wave | Compare action and comparison teams | People analytics | The effect, with its interval |

## Reading the results

| Result | What it means | Do |
|---|---|---|
| Company engagement 57% favourable | 57% of **respondents**; the workforce is probably 52-56% | Quote it as a range. The weighted figure and the sensitivity table are in section 1 |
| Response rate lowest among shift workers and Operations | Their experience is under-weighted, and likely worse | Fix access (time, devices, language) before the next wave; it is worth more than weighting |
| Manager Support the top driver in every resample | Where engagement and the dimension move together, robustly | Make it a company priority; manager development, not a campaign |
| Pay & Benefits low score, low impact | A real grievance that does not separate engaged from disengaged here | Address it through the pay process; do not expect it to move engagement |
| A team with a low score and an interval below the company | A team to support, not a manager to blame: the report is descriptive | HRBP conversation first; the briefing page is for the manager, not for their boss |
| Lowest-quarter teams lose 15.2% a year, highest 6.8% | Team climate and resignations travel together | Put retention resources where team climate is weakest; never use the survey to guess individuals |
| Action teams +9.0 points, comparison teams +2.3 | The plan's effect is the difference, +6.8, with a wide interval | Report the difference and the interval, never the before-and-after alone |

## Questions leaders will ask

| Question | The answer the analysis supports |
|---|---|
| "What is our engagement?" | 57% of the people who answered; across the workforce probably between 52% and 56%, because the least engaged answer least. |
| "Should we raise pay to fix engagement?" | Pay is a real complaint and a weak driver. A pay review buys goodwill; Manager Support, Career Growth and Recognition are what move engagement and retention here. |
| "Which managers are the problem?" | The survey says which teams need support and on what. Scores are not adjusted for the team's work, size or history, and using them to rank managers is the fastest way to lose honest answers. |
| "Did last year's action plans work?" | Only where some eligible teams waited. Here, +6.8 points on Manager Support where the plan ran, against teams that waited; a before-and-after alone would have claimed +9.0. |
| "Can we replace the annual survey with a short pulse?" | For tracking between annual surveys, yes: 12 questions chosen on half the teams keep the driver ranking (0.98 against the full survey's) and the team engagement means (0.99). Not as the only survey: single-question dimensions lose precision, and a team needs more respondents for its pulse score to mean the same. |
| "Can the survey tell us who will leave?" | Which teams, yes. Which people, no, and it must not be tried. |

## Pitfalls

1. **Quoting the respondent figure as the workforce's.** Non-response is not random; report the range.
2. **Exporting respondents only.** Without the invite list, nobody can see who did not answer.
3. **Eight priorities.** Every dimension gets a plan and none gets resourced. Two or three, chosen from the
   high-impact, low-score quadrant.
4. **Reading the comment counts as prevalence.** Detractors write twice as often; themes describe the comments.
5. **Ranking managers on team scores.** It turns a listening tool into a performance measure, and next year's
   answers change to match.
6. **Before-and-after as evidence.** Teams picked for a low score bounce back with nothing done.
7. **Giving every weak team the plan at once.** It feels fair and destroys the only way to know whether it worked.
   A staggered start, drawn at random, is fair and informative.
8. **Joining survey answers to people.** Confidential means confidential, including from analysis.
9. **Changing a question, or a translation, without checking it.** A reworded item is a new item: its trend breaks.
   Run the measurement checks (report section 6) on the first wave of any new wording or language before comparing
   it with the old one.

## Adapting it to your organisation

- **Your own survey.** `python3 src/local_run.py` runs the pipeline on your files with local-only safeguards (see
  the README); the [browser tool](https://d0m3n1c0x.github.io/engagement-survey-analytics/tool/) follows the whole cycle from an Excel or CSV
  export, one survey to the next, without sending it anywhere.
- **Your instrument.** `data/survey_instrument.csv` maps items to dimensions; replace it with yours.
- **Threshold.** `MIN_GROUP` in `src/surveylib.py`. Do not lower it below 5.

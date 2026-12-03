# Action evaluation design

Teams picked for a low score improve at the next survey with nothing done: part of the low score was luck, and luck
does not repeat. A before-and-after comparison credits that bounce to the plan. In the report's two-wave example the
before-and-after claimed +15 points where the plan's true effect was +8. The only defence is a comparison group of
teams that were eligible and had not yet started. This form decides which teams those are, **before** any plan
starts.

## 1. Which plans are evaluated

| | |
|---|---|
| Plan | [e.g. manager-support coaching] |
| Outcome it should move | [dimension, % favourable] and engagement |
| Eligible teams | [rule, e.g. bottom third on Manager Support, at least 5 respondents] |
| Number eligible | [n] |

## 2. The draw

Eligible teams are listed in a fixed order (team ID), then split at random: half start now, half start after the
next survey. Everyone gets the plan; the draw decides only when.

| | |
|---|---|
| Method | [random number generator with seed [n] / sealed draw] |
| Done by, witnessed by | [name], [name] |
| Date | [date] |
| Start now | [list or file] |
| Start after the next survey | [list or file] |

Why at random: if managers choose, the keenest start first, and their teams would have improved anyway.

## 3. What is compared

At the next survey, for teams with at least 5 respondents in both waves:

    effect = (change in the plan teams) − (change in the waiting teams)

with an interval from resampling teams, as in section 5 of the report. Response rates in both groups are reported
alongside: if one group's response rate fell, the comparison is weaker.

## 4. How big a difference can it see?

With 20-25 teams a side, the report's example had an interval about ±6 points wide around its estimate. A plan
expected to move a dimension by 2-3 points will not be distinguishable from none at that size; pool more teams,
or wait two waves.

| Teams per side | Expected effect | Can it be seen? |
|---|---|---|
| [n] | [points] | [yes / only if large / no: pool or extend] |

## 5. Decision rule, written now

| Result | Decision |
|---|---|
| Effect positive, interval above zero | Roll out; the waiting teams start |
| Interval includes zero | The waiting teams still start (they were promised); do not claim the plan works; redesign before extending elsewhere |
| Response rate fell sharply in one group | Do not read the result |

## Sign-off

| Role | Name | Date |
|---|---|---|
| People analytics | | |
| HR director | | |

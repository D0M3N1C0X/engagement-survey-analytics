"""Two surveys compared: the figures of the read-out, the hidden groups, and how often the method cries wolf."""
import csv
import json
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import survey_followup as F  # noqa: E402
from tool_reference import analyse, repo_case, shown_groups  # noqa: E402

FIRST, DIMS, OUTCOME = repo_case()
SECOND = F.second_wave(DIMS, OUTCOME)
SETS = [("engagement", OUTCOME), *DIMS.items(), ("enps", [])]


class Velatura(unittest.TestCase):
    def test_the_plan_moved_manager_support_and_nothing_moved_the_company(self):
        teams = F.team_changes(FIRST, SECOND, "Manager Support", DIMS["Manager Support"])
        e = F.evaluate_plan(teams, F.roles())
        self.assertEqual((e["plan"]["teams"], e["comparison"]["teams"], e["against"]), (34, 35, "waiting"))
        self.assertAlmostEqual(e["effect"], 0.068, places=3)
        self.assertEqual(e["verdict"], "better")
        self.assertEqual({c["verdict"] for c in F.changes(FIRST, SECOND, SETS)}, {"none"})

    def test_the_interval_holds_the_true_effect(self):
        with (ROOT / "data" / "action_truth.csv").open(encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        self.assertTrue(rows)
        teams = F.team_changes(FIRST, SECOND, "Manager Support", DIMS["Manager Support"])
        lo, hi = F.evaluate_plan(teams, F.roles())["ci"]
        self.assertTrue(lo < 0.083 < hi)           # the effect the read-out reports from the generator's truth

    def test_the_committed_cases_are_current(self):
        cases = json.loads(F.VECTORS.read_text(encoding="utf-8"))["cases"]
        case = cases[3]
        sets = [(n, i) for n, i in case["sets"]]
        now = F.everything(case["first"], case["second"], sets, case["role"], case["target"])
        self.assertEqual(json.loads(json.dumps(F.settled(now))), case["result"])


class Chance(unittest.TestCase):
    """Teams that differ and never change, a plan that does nothing, and the lowest third picked for it."""

    def test_a_useless_plan_is_rarely_called_a_success(self):
        rng, wrong, runs, naive = random.Random(7), 0, 300, 0.0
        for _ in range(runs):
            level = {f"T{i:02d}": rng.gauss(0.5, 0.12) for i in range(60)}
            score = {t: v + rng.gauss(0, 0.1) for t, v in level.items()}
            low = sorted(score, key=score.get)[:20]
            drawn = F.draw(low, rng.randrange(1, 99999))
            role = {t: side for side, names in drawn.items() for t in names}
            after = {t: level[t] + rng.gauss(0, 0.1) for t in level}
            teams = [{"group": t, "before": score[t], "after": after[t], "change": after[t] - score[t]} for t in level]
            e = F.evaluate_plan(teams, role)
            wrong += e["verdict"] != "unclear"
            naive += e["plan"]["change"] / runs
        self.assertLess(wrong / runs, 0.10)
        self.assertGreater(naive, 0.04)            # the bounce anyone would take for a success without the waiting teams


class Rules(unittest.TestCase):
    def test_a_draw_can_be_repeated_and_splits_in_half(self):
        teams = [f"T{i}" for i in range(11)]
        a, b = F.draw(teams, 42), F.draw(list(reversed(teams)), 42)
        self.assertEqual(a, b)
        self.assertEqual((len(a["plan"]), len(a["waiting"])), (6, 5))
        self.assertEqual(sorted(a["plan"] + a["waiting"]), sorted(teams))

    def test_too_few_teams_get_no_verdict(self):
        teams = [{"group": f"T{i}", "before": 0.4, "after": 0.5, "change": 0.1} for i in range(4)]
        e = F.evaluate_plan(teams, {"T0": "plan", "T1": "plan", "T2": "waiting", "T3": "waiting"})
        self.assertEqual((e["verdict"], e["effect"]), ("too_few", None))

    def test_hidden_people_are_never_fewer_than_five(self):
        rng = random.Random(3)
        for _ in range(200):
            sizes = {f"G{i}": rng.randint(1, 9) for i in range(rng.randint(2, 12))}
            rows = [{"group": g, "responded": True, "enps": None, "items": {"q": 4}} for g, n in sizes.items() for _ in range(n)]
            shown = shown_groups(rows)
            hidden = sum(sizes[g] for g in set(sizes) - shown)
            self.assertTrue(not shown or hidden == 0 or hidden >= 5, sizes)
            total = analyse(rows, {}, ["q"])["engagement"]["score"]
            self.assertEqual(total is None, sum(sizes.values()) < 5)


if __name__ == "__main__":
    unittest.main()

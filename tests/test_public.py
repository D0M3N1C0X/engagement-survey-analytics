"""Section 7: the real survey. The snapshot is the pinned one, the statistics are right, the words follow the numbers."""
import csv
import hashlib
import random
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import analysis_public as P  # noqa: E402

REPORT = (ROOT / "reports" / "survey_report.md").read_text(encoding="utf-8")
SECTION = REPORT[REPORT.index("## 7."):REPORT.index("## Method, assumptions")]


class Snapshot(unittest.TestCase):
    def test_a_changed_file_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / "organisations.csv"
            copy.write_bytes(P.SOURCE.read_bytes().replace(b"63,71", b"73,71", 1))
            self.assertNotEqual(hashlib.sha256(copy.read_bytes()).hexdigest(), P.SHA256)
            with self.assertRaises(ValueError):
                P.load(copy)

    def test_every_row_matched_the_official_file(self):
        with (P.SOURCE.parent / "CHECKED.csv").open(encoding="utf-8") as fh:
            checked = list(csv.DictReader(fh))
        self.assertEqual([int(r["year"]) for r in checked], list(range(2009, 2025)))
        for r in checked:
            self.assertEqual(r["organisations"], r["match_official_file"], r["year"])
        self.assertEqual(sum(int(r["organisations"]) for r in checked), len(P.load()))

    def test_no_aggregates_and_no_repeated_organisation(self):
        rows = P.load()
        self.assertEqual(len(rows), len({(r["org"], r["year"]) for r in rows}))
        self.assertFalse({r["org"] for r in rows} & {"CSBNCH", "CSMEAN", "HOFGRP", "JSTGRP", "CMTGRP", "STATGP"})


class Statistics(unittest.TestCase):
    def test_pure_noise_rebounds_all_the_way_and_a_fixed_score_not_at_all(self):
        rng = random.Random(3)
        fixed = {i: rng.gauss(60, 8) for i in range(90)}
        noise = [{"org": i, "year": y, "x": rng.gauss(60, 8), "f": fixed[i] + y} for y in range(12) for i in range(90)]
        low = P.rebound(noise, "x")["thirds"][0]
        self.assertAlmostEqual(low["relative"], -low["gap"], delta=0.8)
        for third in P.rebound(noise, "f")["thirds"]:
            self.assertAlmostEqual(third["relative"], 0, places=9)
            self.assertAlmostEqual(third["raw"], 1, places=9)

    def test_changes_recover_a_known_slope_that_levels_hide(self):
        rng = random.Random(4)
        rows = []
        for i in range(80):
            base, leave = rng.gauss(60, 7), rng.gauss(30, 8)
            for y in range(6):
                move = rng.gauss(0, 3)
                rows.append({"org": i, "year": y, "engagement": base + move, "leave": leave - 1.5 * move})
        out = P.leaving(rows)
        self.assertAlmostEqual(out["slope"], -1.5, places=6)
        self.assertLess(abs(out["by_year"][0]), 0.7)
        self.assertAlmostEqual(out["r"], -1, places=6)

    def test_only_consecutive_years_are_paired(self):
        rows = [{"org": "A", "year": y} for y in (2010, 2011, 2013)]
        self.assertEqual([(p["now"]["year"], p["next"]["year"]) for p in P.pairs(rows)], [(2010, 2011)])


class Words(unittest.TestCase):
    """The prose makes claims in words; each must still be true of the numbers it sits beside."""
    @classmethod
    def setUpClass(cls):
        rows = P.load()
        cls.d, cls.s, cls.lv = P.drivers(rows), P.silence(rows), P.leaving(rows)
        cls.back = [P.rebound(rows, k) for k in ("my_manager", "engagement")]

    def test_pay_is_last_and_the_manager_is_not_first(self):
        order = [t["theme"] for t in self.d["table"]]
        self.assertEqual(order[-1], "pay_benefits")
        self.assertGreater(order.index("my_manager"), 4)
        self.assertAlmostEqual(sum(t["weight"] for t in self.d["table"]), 1, places=9)
        lowest = min(self.d["table"], key=lambda t: t["score"])
        self.assertEqual(lowest["theme"], "pay_benefits")

    def test_silence_goes_with_lower_scores_every_year(self):
        self.assertTrue(all(r > 0.3 for r in self.s["by_year"].values()))

    def test_changes_say_more_than_levels(self):
        self.assertLess(self.lv["r_ci"][1], min(self.lv["by_year"].values()))
        leave = [q["leave"] for q in self.lv["quarters"]]
        self.assertEqual(leave, sorted(leave, reverse=True))

    def test_both_ends_come_back(self):
        for r in self.back:
            self.assertGreater(r["thirds"][0]["ci"][0], 0)
            self.assertLess(r["thirds"][2]["ci"][1], 0)

    def test_the_report_keeps_its_caveats(self):
        for words in ("intentions, not resignations", "no individual answers", "Open Government Licence",
                      "does not compare with the 57%", "This file cannot test that"):
            self.assertIn(words, SECTION)


if __name__ == "__main__":
    unittest.main()

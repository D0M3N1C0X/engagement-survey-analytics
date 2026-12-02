"""The manager briefing pack: confidentiality, adjusted intervals, a page for every team."""
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import build_briefings as B  # noqa: E402
from surveylib import MIN_GROUP  # noqa: E402


class TestBriefings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = B.briefings()
        cls.html = B.OUT.read_text(encoding="utf-8") if B.OUT.exists() else ""

    def test_every_team_has_a_page_and_small_teams_show_nothing(self):
        self.assertEqual(len(self.pages), len(B.load_teams()))
        for b in self.pages:
            self.assertEqual(b["reported"], b["answered"] >= MIN_GROUP)
            if not b["reported"]:
                self.assertNotIn("lines", b)

    def test_a_reading_follows_its_interval(self):
        for b in (p for p in self.pages if p["reported"]):
            for line in b["lines"].values():
                expected = ("above" if line["lo"] > line["company"] else
                            "below" if line["hi"] < line["company"] else "in line")
                self.assertEqual(line["status"], expected)

    def test_no_item_level_results_or_comments(self):
        if not self.html:
            self.skipTest("run src/run_all.py first")
        self.assertIsNone(re.search(r"\b(mgr|grw|rec|wlb|ldr|pay|inc|tls|eng)_0\d\b", self.html))
        self.assertNotIn("comment_text", self.html)

    def test_chance_alone_rarely_fills_a_page(self):
        # Respondents shuffled across teams: only chance differences are left. The intervals aim at one page in ten;
        # with five to twelve answers they reach about one in seven, which the documentation says.
        r = B.null_check(seed=1)
        self.assertLess(r["flagged"] / r["pages"], 0.2)


if __name__ == "__main__":
    unittest.main()

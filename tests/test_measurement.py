"""The measurement checks: their statistics against closed forms, and the report against the generator's truth.
Run after python3 src/run_all.py."""
import math
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import analysis_measurement as M  # noqa: E402


class Statistics(unittest.TestCase):
    def test_alpha_of_parallel_items_matches_spearman_brown(self):
        rng = random.Random(1)
        n, k, rel_item = 20000, 4, 0.5                 # each item: true score + error of equal variance
        t = [rng.gauss(0, 1) for _ in range(n)]
        cols = [[x + rng.gauss(0, 1) for x in t] for _ in range(k)]
        expected = k * rel_item / (1 + (k - 1) * rel_item)
        self.assertAlmostEqual(M.alpha(cols), expected, delta=0.01)

    def test_alpha_of_identical_items_is_one(self):
        col = [1.0, 2.0, 3.0, 4.0, 5.0]
        self.assertAlmostEqual(M.alpha([col, col, col]), 1.0)

    def test_f_upper_tail_reference_values(self):
        self.assertAlmostEqual(M.f_sf(3.0, 2, 30), 0.0649, places=4)     # scipy.stats.f.sf(3, 2, 30)
        self.assertAlmostEqual(M.f_sf(1.0, 5, 100), 0.4218, places=4)  # scipy.stats.f.sf
        self.assertEqual(M.f_sf(0.0, 3, 10), 1.0)

    def test_icc_of_pure_noise_is_near_zero_and_of_pure_groups_is_one(self):
        rng = random.Random(2)
        noise = [[rng.gauss(0, 1) for _ in range(20)] for _ in range(200)]
        icc1, icc2, size = M.icc(noise)
        self.assertLess(abs(icc1), 0.02)
        self.assertEqual(size, 20)
        groups = [[float(g)] * 10 for g in range(30)]
        groups = [[v + 1e-9 * i for i, v in enumerate(g)] for g in groups]
        self.assertAlmostEqual(M.icc(groups)[0], 1.0, places=6)

    def test_spearman_brown_size_inverts_icc2(self):
        icc1 = 0.2
        n = M.spearman_brown_size(icc1, 0.7)
        self.assertAlmostEqual(n * icc1 / (1 + (n - 1) * icc1), 0.7)

    def test_holm_is_monotone_and_capped(self):
        self.assertEqual(M.holm([0.01, 0.04, 0.03]), [0.03, 0.06, 0.06])
        self.assertEqual(M.holm([0.9, 0.8]), [1.0, 1.0])


class AgainstTheTruth(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = M.evaluate()

    def test_alpha_is_close_to_the_true_reliability(self):
        truth = self.m["truth"]["reliability"]
        for x in self.m["reliability"]:
            self.assertLess(abs(x["alpha"] - truth[x["scale"]]), 0.08, x["scale"])

    def test_the_eight_scales_are_found_distinct_and_eight(self):
        st = self.m["structure"]
        self.assertEqual(st["factors"], 8)
        self.assertEqual(st["success"], st["tests"])
        self.assertTrue(all(p["htmt"] < M.HTMT_LIMIT for p in st["pairs"]))

    def test_disattenuation_moves_toward_the_true_correlations(self):
        lat = self.m["truth"]["latent"]
        pairs = self.m["structure"]["pairs"]
        raw = sum(abs(p["r"] - lat[frozenset((p["a"], p["b"]))]) for p in pairs)
        fixed = sum(abs(p["disattenuated"] - lat[frozenset((p["a"], p["b"]))]) for p in pairs)
        self.assertLess(fixed, raw)

    def test_no_item_is_flagged_when_none_was_planted(self):
        self.assertEqual([x["item"] for x in self.m["dif"] if x["flag"]], [])

    def test_pulse_has_twelve_items_and_keeps_the_ranking(self):
        pl = self.m["pulse"]
        self.assertEqual(pl["n_items"], 12)
        self.assertGreater(pl["rank_rho"], 0.9)
        self.assertGreater(pl["team_r"], 0.95)

    def test_report_section_quotes_the_computed_values(self):
        report = (ROOT / "reports" / "survey_report.md").read_text(encoding="utf-8")
        section = report[report.index("## 6. Does the questionnaire measure what it claims?"):]
        eng = next(x for x in self.m["teams"] if x["scale"] == M.ENGAGEMENT)
        self.assertIn(f"A team needs {math.ceil(eng['needed'])} respondents", section)
        self.assertIn(f"In {self.m['structure']['success']} of {self.m['structure']['tests']} comparisons", section)
        self.assertTrue((ROOT / "reports" / "figures" / "10_scale_distinctness.svg").exists())


if __name__ == "__main__":
    unittest.main()

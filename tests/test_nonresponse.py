"""Non-response: the weights match the invite list, and the reading moves the way the data says it must."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import analysis_nonresponse as N  # noqa: E402
from surveylib import load_responses  # noqa: E402


class Raking(unittest.TestCase):
    def test_weights_reproduce_every_margin(self):
        rows = load_responses()
        answered = [r for r in rows if r["responded"]]
        w = N.rake(rows, answered)
        for m in N.MARGINS:
            want, got = {}, {}
            for r in rows:
                want[r[m]] = want.get(r[m], 0) + 1
            for wi, r in zip(w, answered, strict=True):
                got[r[m]] = got.get(r[m], 0) + wi
            for k in want:
                self.assertAlmostEqual(got[k], want[k], delta=1e-6)

    def test_toy_example(self):
        invited = [{"g": "a"}] * 50 + [{"g": "b"}] * 50
        answered = [{"g": "a"}] * 40 + [{"g": "b"}] * 10
        w = N.rake(invited, answered, ["g"])
        self.assertAlmostEqual(w[0], 50 / 40)
        self.assertAlmostEqual(w[-1], 5.0)


class Reading(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.e = N.estimate()

    def test_weighting_moves_toward_the_truth_but_not_all_the_way(self):
        t = self.e["truth"]["invited"]
        self.assertLess(abs(self.e["weighted"] - t), abs(self.e["observed"] - t))
        self.assertGreater(abs(self.e["weighted"] - t), 0.01)       # the latent part HRIS fields cannot see

    def test_low_response_teams_score_lower(self):
        self.assertLess(self.e["low_rate_score"], self.e["high_rate_score"])

    def test_sensitivity_brackets_the_truth(self):
        values = [v for _, v in self.e["sensitivity"]]
        self.assertEqual(values, sorted(values, reverse=True))
        self.assertTrue(values[-1] < self.e["truth"]["invited"] < values[0])


if __name__ == "__main__":
    unittest.main()

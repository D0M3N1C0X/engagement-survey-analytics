"""The statistics are written from scratch (no dependencies), so they are checked here against known
values and the properties that define them. Run with: python3 -m unittest discover -s tests"""
import math
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import statlib  # noqa: E402


class Proportions(unittest.TestCase):
    def test_wilson_reference_values(self):
        lo, hi = statlib.wilson_interval(50, 100)
        self.assertAlmostEqual(lo, 0.4038, places=4)
        self.assertAlmostEqual(hi, 0.5962, places=4)
        lo, hi = statlib.wilson_interval(0, 10)            # never below zero, unlike the normal interval
        self.assertEqual(lo, 0.0)
        self.assertAlmostEqual(hi, 0.2775, places=4)

    def test_two_proportion_z_matches_its_definition(self):
        z, p = statlib.two_proportion_z(60, 100, 45, 100)
        pooled = 105 / 200
        self.assertAlmostEqual(z, (0.60 - 0.45) / math.sqrt(pooled * (1 - pooled) * (2 / 100)))
        self.assertAlmostEqual(p, math.erfc(abs(z) / math.sqrt(2)))

    def test_respondent_bootstrap_is_reproducible_and_handles_boundaries(self):
        xs = [0.0, 0.25, 0.75, 1.0]
        first = statlib.bootstrap_mean_interval(xs, reps=500, seed=7)
        second = statlib.bootstrap_mean_interval(xs, reps=500, seed=7)
        self.assertEqual(first, second)
        self.assertLessEqual(first[0], sum(xs) / len(xs))
        self.assertGreaterEqual(first[1], sum(xs) / len(xs))
        self.assertEqual(statlib.bootstrap_mean_interval([0.4]), (0.4, 0.4))
        self.assertTrue(all(math.isnan(v) for v in statlib.bootstrap_mean_interval([])))
        with self.assertRaises(ValueError):
            statlib.bootstrap_mean_interval(xs, confidence=1.0)

    def test_cluster_bootstrap_preserves_within_team_dependence(self):
        xs = [0.0] * 10 + [1.0] * 10
        clusters = ["team-a"] * 10 + ["team-b"] * 10
        person_interval = statlib.bootstrap_mean_interval(xs, reps=500, seed=3)
        team_interval = statlib.bootstrap_mean_interval(xs, reps=500, seed=3, clusters=clusters)
        self.assertEqual(team_interval,
                         statlib.bootstrap_mean_interval(xs, reps=500, seed=3, clusters=clusters))
        self.assertLess(team_interval[0], person_interval[0])
        self.assertGreater(team_interval[1], person_interval[1])
        with self.assertRaisesRegex(ValueError, "one label per value"):
            statlib.bootstrap_mean_interval(xs, clusters=["one"])


class LinearAlgebra(unittest.TestCase):
    def test_jacobi_eigen_reconstructs_the_matrix(self):
        a = [[4.0, 1.0, 0.5], [1.0, 3.0, 0.2], [0.5, 0.2, 2.0]]
        values, vectors = statlib.jacobi_eigen(a)
        lam = [[values[i] if i == j else 0.0 for j in range(3)] for i in range(3)]
        back = statlib.matmul(statlib.matmul(vectors, lam), [list(r) for r in zip(*vectors, strict=True)])
        for i in range(3):
            for j in range(3):
                self.assertAlmostEqual(back[i][j], a[i][j], places=9)


class RelativeWeights(unittest.TestCase):
    def setUp(self):
        rng = random.Random(3)
        n = 400
        manager = [rng.gauss(0, 1) for _ in range(n)]
        recognition = [0.7 * m + 0.7 * rng.gauss(0, 1) for m in manager]      # correlated drivers
        pay = [rng.gauss(0, 1) for _ in range(n)]
        self.X = [manager, recognition, pay]
        self.y = [0.6 * m + 0.3 * r + 0.1 * p + rng.gauss(0, 1) for m, r, p in zip(manager, recognition, pay, strict=True)]

    def test_weights_sum_to_one_and_r2_is_the_regression_r2(self):
        w, r2 = statlib.relative_weights(self.X, self.y)
        _, r2_ols = statlib.ols_standardised(self.X, self.y)
        self.assertAlmostEqual(sum(w), 1.0, places=12)
        self.assertAlmostEqual(r2, r2_ols, places=9)
        self.assertEqual(max(range(3), key=lambda i: w[i]), 0)              # the strongest driver ranks first

    def test_orthogonal_drivers_get_their_squared_correlation(self):
        h1 = [1, 1, 1, 1, -1, -1, -1, -1]
        h2 = [1, 1, -1, -1, 1, 1, -1, -1]
        h3 = [1, -1, 1, -1, 1, -1, 1, -1]
        y = [2 * a + b + 0.5 * c + e for a, b, c, e in zip(h1, h2, h3, [0.3, -0.1, 0.2, 0.0, -0.4, 0.1, 0.05, -0.15], strict=True)]
        w, r2 = statlib.relative_weights([h1, h2, h3], y)
        r = [statlib.pearson(h, y) for h in (h1, h2, h3)]
        for wi, ri in zip(w, r, strict=True):
            self.assertAlmostEqual(wi * r2, ri ** 2, places=9)


if __name__ == "__main__":
    unittest.main()


class PoissonRates(unittest.TestCase):
    def test_one_binary_predictor_returns_the_ratio_of_rates(self):
        # two groups of teams: 30 exits in 400 person-years against 12 in 300
        X = [[1.0, 1.0], [1.0, 1.0], [1.0, 0.0], [1.0, 0.0]]
        counts, exposure = [18, 12, 5, 7], [250.0, 150.0, 120.0, 180.0]
        fit = statlib.poisson_regression(X, counts, exposure)
        self.assertAlmostEqual(math.exp(fit["coef"][0]), 12 / 300, places=9)
        self.assertAlmostEqual(math.exp(fit["coef"][1]), (30 / 400) / (12 / 300), places=9)
        # the standard error of a log rate ratio is sqrt(1/a + 1/b), widened only if overdispersed
        se = math.sqrt(1 / 30 + 1 / 12) * math.sqrt(max(1.0, fit["dispersion"]))
        self.assertAlmostEqual(fit["se"][1], se, places=6)

    def test_recovers_a_known_rate_ratio(self):
        rng = random.Random(5)
        X, counts, exposure = [], [], []
        for _ in range(3000):
            x = rng.gauss(0, 1)
            e = rng.randint(5, 40)
            lam = e * 0.1 * math.exp(-0.4 * x)
            # Poisson draw by inversion
            k, p, u = 0, math.exp(-lam), rng.random()
            c = p
            while u > c:
                k += 1
                p *= lam / k
                c += p
            X.append([1.0, x])
            counts.append(k)
            exposure.append(float(e))
        fit = statlib.poisson_regression(X, counts, exposure)
        self.assertLess(abs(fit["coef"][1] + 0.4), 3 * fit["se"][1])     # within sampling error
        self.assertAlmostEqual(fit["dispersion"], 1.0, delta=0.1)

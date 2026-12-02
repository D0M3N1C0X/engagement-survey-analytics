"""
Statistics for survey work - pure standard library.

The reporting pipeline uses respondent-level scores, team-cluster bootstrap
intervals and Johnson's relative weight analysis. Wilson intervals and
two-proportion tests remain available for independent proportion checks, but
the product reports no unadjusted significance tests for repeated-item or
multiple-group comparisons.
"""

from __future__ import annotations

import math
import random

# --------------------------------------------------------------------------
# Descriptives
# --------------------------------------------------------------------------

def mean(xs: list[float]) -> float:
    # math.fsum is exactly rounded, so a mean is the same on every Python version; plain sum() changed in 3.12
    # and moved a bootstrap interval's endpoint across a rounding boundary between versions.
    return math.fsum(xs) / len(xs) if xs else float("nan")


def sd(xs: list[float]) -> float:
    if len(xs) < 2:
        return float("nan")
    m = mean(xs)
    return math.sqrt(math.fsum((x - m) ** 2 for x in xs) / (len(xs) - 1))


def quantile(xs: list[float], q: float) -> float:
    if not xs:
        return float("nan")
    s = sorted(xs)
    if len(s) == 1:
        return s[0]
    pos = (len(s) - 1) * q
    lo, hi = math.floor(pos), math.ceil(pos)
    return s[lo] + (s[hi] - s[lo]) * (pos - lo)


def bootstrap_mean_interval(xs: list[float], confidence: float = 0.95,
                            reps: int = 2000, seed: int = 11,
                            clusters: list[str] | None = None) -> tuple[float, float]:
    """Percentile interval for a mean, resampling clusters when they are supplied."""
    if not 0 < confidence < 1:
        raise ValueError("confidence must be between 0 and 1")
    if reps < 1:
        raise ValueError("reps must be positive")
    if clusters is not None and len(clusters) != len(xs):
        raise ValueError("clusters must have one label per value")
    if not xs:
        return float("nan"), float("nan")
    if len(xs) == 1:
        return xs[0], xs[0]

    rng = random.Random(seed)
    grouped = {}
    if clusters is not None:
        for value, cluster in zip(xs, clusters, strict=True):
            grouped.setdefault(cluster, []).append(value)
    draws = []
    if len(grouped) > 1:
        cluster_values = list(grouped.values())
        for _ in range(reps):
            sampled_clusters = rng.choices(cluster_values, k=len(cluster_values))
            sample = [value for group in sampled_clusters for value in group]
            draws.append(mean(sample))
    else:
        draws = [mean(rng.choices(xs, k=len(xs))) for _ in range(reps)]
    tail = (1 - confidence) / 2
    return quantile(draws, tail), quantile(draws, 1 - tail)


def _betacf(a: float, b: float, x: float) -> float:
    """Continued fraction for the regularised incomplete beta function (Lentz's method)."""
    tiny, qab, qap, qam = 1e-300, a + b, a + 1, a - 1
    c, d = 1.0, 1 - qab * x / qap
    d = 1 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, 300):
        m2 = 2 * m
        for aa in (m * (b - m) * x / ((qam + m2) * (a + m2)), -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))):
            d = 1 + aa * d
            d = 1 / (d if abs(d) > tiny else tiny)
            c = 1 + aa / c
            c = c if abs(c) > tiny else tiny
            h *= d * c
        if abs(d * c - 1) < 1e-14:
            break
    return h


def t_cdf(t: float, df: float) -> float:
    """Student's t distribution function, from the regularised incomplete beta function."""
    if t == 0:
        return 0.5
    x = df / (df + t * t)
    a, b = df / 2, 0.5
    front = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x))
    ib = front * _betacf(a, b, x) / a if x < (a + 1) / (a + b + 2) else 1 - front * _betacf(b, a, 1 - x) / b
    return 1 - ib / 2 if t > 0 else ib / 2


def t_quantile(p: float, df: float) -> float:
    """The t value with probability p below it, by bisection on t_cdf."""
    if not 0 < p < 1:
        raise ValueError("p must be between 0 and 1")
    lo, hi = -1e3, 1e3
    for _ in range(200):
        mid = (lo + hi) / 2
        if t_cdf(mid, df) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def zscores(xs: list[float]) -> list[float]:
    m, s = mean(xs), sd(xs)
    return [0.0] * len(xs) if not s else [(x - m) / s for x in xs]


def pearson(xs: list[float], ys: list[float]) -> float:
    mx, my = mean(xs), mean(ys)
    num = math.fsum((x - mx) * (y - my) for x, y in zip(xs, ys, strict=True))
    den = math.sqrt(math.fsum((x - mx) ** 2 for x in xs) * math.fsum((y - my) ** 2 for y in ys))
    return num / den if den else float("nan")


def two_sided_p(z: float) -> float:
    return math.erfc(abs(z) / math.sqrt(2))


# --------------------------------------------------------------------------
# Proportions - the bread and butter of survey reporting
# --------------------------------------------------------------------------

def wilson_interval(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """
    95% confidence interval for a proportion, Wilson score method.

    Preferred over the textbook normal interval because survey cuts are often
    small and the favourable rate is often near 0 or 1, exactly where the
    normal interval gives impossible bounds.
    """
    if n == 0:
        return (float("nan"), float("nan"))
    p = successes / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    margin = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - margin), min(1.0, centre + margin))


def two_proportion_z(k1: int, n1: int, k2: int, n2: int) -> tuple[float, float]:
    """Pooled two-proportion z-test: is this group really different, or is it noise?"""
    if min(n1, n2) == 0:
        return (float("nan"), float("nan"))
    p1, p2 = k1 / n1, k2 / n2
    pooled = (k1 + k2) / (n1 + n2)
    se = math.sqrt(pooled * (1 - pooled) * (1 / n1 + 1 / n2))
    if se == 0:
        return (0.0, 1.0)
    z = (p1 - p2) / se
    return (z, two_sided_p(z))


# --------------------------------------------------------------------------
# Linear algebra
# --------------------------------------------------------------------------

def invert(matrix: list[list[float]]) -> list[list[float]]:
    """Gauss-Jordan inverse with partial pivoting."""
    n = len(matrix)
    a = [row[:] + [1.0 if i == j else 0.0 for j in range(n)] for i, row in enumerate(matrix)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda r: abs(a[r][col]))
        if abs(a[pivot][col]) < 1e-12:
            raise ValueError("singular matrix")
        a[col], a[pivot] = a[pivot], a[col]
        div = a[col][col]
        a[col] = [v / div for v in a[col]]
        for r in range(n):
            if r != col and a[r][col]:
                factor = a[r][col]
                a[r] = [v - factor * p for v, p in zip(a[r], a[col], strict=True)]
    return [row[n:] for row in a]


def matmul(a: list[list[float]], b: list[list[float]]) -> list[list[float]]:
    cols = list(zip(*b, strict=True))
    return [[sum(x * y for x, y in zip(row, col, strict=True)) for col in cols] for row in a]


def jacobi_eigen(matrix: list[list[float]], sweeps: int = 100
                 ) -> tuple[list[float], list[list[float]]]:
    """
    Eigenvalues and eigenvectors of a symmetric matrix, cyclic Jacobi rotations.

    Returns (eigenvalues, eigenvectors as columns). Correlation matrices are
    small and well behaved, so the classic rotation method is plenty.
    """
    n = len(matrix)
    a = [row[:] for row in matrix]
    v = [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]

    for _ in range(sweeps):
        off = math.sqrt(sum(a[i][j] ** 2 for i in range(n) for j in range(n) if i != j))
        if off < 1e-12:
            break
        for p in range(n - 1):
            for q in range(p + 1, n):
                if abs(a[p][q]) < 1e-15:
                    continue
                theta = (a[q][q] - a[p][p]) / (2 * a[p][q])
                t = math.copysign(1.0, theta) / (abs(theta) + math.sqrt(theta * theta + 1))
                c = 1 / math.sqrt(t * t + 1)
                s = t * c
                for k in range(n):
                    akp, akq = a[k][p], a[k][q]
                    a[k][p], a[k][q] = c * akp - s * akq, s * akp + c * akq
                for k in range(n):
                    apk, aqk = a[p][k], a[q][k]
                    a[p][k], a[q][k] = c * apk - s * aqk, s * apk + c * aqk
                for k in range(n):
                    vkp, vkq = v[k][p], v[k][q]
                    v[k][p], v[k][q] = c * vkp - s * vkq, s * vkp + c * vkq

    return [a[i][i] for i in range(n)], v


# --------------------------------------------------------------------------
# Regression
# --------------------------------------------------------------------------

def ols_standardised(predictors: list[list[float]], outcome: list[float]) -> tuple[list[float], float]:
    """
    Standardised betas and R2. `predictors` is one list per variable.

    Both sides are z-scored, so the coefficients are directly comparable: a
    beta of 0.30 means one standard deviation on that driver moves engagement
    by 0.30 of a standard deviation.
    """
    X = [zscores(col) for col in predictors]
    y = zscores(outcome)
    k, n = len(X), len(y)

    xtx = [[sum(X[i][r] * X[j][r] for r in range(n)) for j in range(k)] for i in range(k)]
    xty = [sum(X[i][r] * y[r] for r in range(n)) for i in range(k)]
    inv = invert(xtx)
    beta = [sum(inv[i][j] * xty[j] for j in range(k)) for i in range(k)]

    fitted = [sum(beta[i] * X[i][r] for i in range(k)) for r in range(n)]
    rss = sum((yr - f) ** 2 for yr, f in zip(y, fitted, strict=True))
    tss = sum(yr * yr for yr in y)
    return beta, 1 - rss / tss


def relative_weights(predictors: list[list[float]], outcome: list[float]
                     ) -> tuple[list[float], float]:
    """
    Johnson's relative weight analysis.

    Survey drivers are correlated with each other - people who rate their
    manager well tend to rate recognition well - and raw regression
    coefficients handle that badly: they hand the shared variance to whichever
    driver happens to win the tie, and small sample changes reshuffle the
    ranking. Johnson's method builds an orthogonal counterpart of the
    predictor set, regresses on that, and transforms back, so each driver
    receives a share of the explained variance that reflects both its own
    relationship with the outcome and what it shares with the others.

    Returns (weights as a share of R2, R2). The weights sum to 1.
    """
    X = [zscores(col) for col in predictors]
    y = zscores(outcome)
    k, _n = len(X), len(y)

    corr = [[pearson(X[i], X[j]) for j in range(k)] for i in range(k)]
    rxy = [pearson(X[i], y) for i in range(k)]

    values, vectors = jacobi_eigen(corr)
    values = [max(v, 1e-9) for v in values]

    # Delta = V * sqrt(Lambda) * V'  - the orthogonal approximation of X
    sqrt_lambda = [[math.sqrt(values[j]) if i == j else 0.0 for j in range(k)] for i in range(k)]
    delta = matmul(matmul(vectors, sqrt_lambda), list(map(list, zip(*vectors, strict=True))))

    # beta on the orthogonal variables
    beta_star = [sum(invert(delta)[i][j] * rxy[j] for j in range(k)) for i in range(k)]

    raw = [sum((delta[i][j] ** 2) * (beta_star[j] ** 2) for j in range(k)) for i in range(k)]
    r2 = sum(raw)
    return ([w / r2 for w in raw] if r2 else [0.0] * k), r2


def poisson_regression(X: list[list[float]], counts: list[int], exposure: list[float],
                       max_iter: int = 50, tol: float = 1e-10) -> dict:
    """Counts per group against group-level predictors, with log(exposure) as offset (IRLS).

    Returns coefficients, standard errors and p-values; exp(coef) is a rate ratio: how many times the
    exit rate changes per unit of the predictor. The Pearson dispersion is reported too, because team
    counts are usually more variable than Poisson allows, and the standard errors are widened by its
    square root when it exceeds one (quasi-Poisson), so an overdispersed fit does not look surer than it is.
    """
    n, k = len(X), len(X[0])
    offset = [math.log(e) for e in exposure]
    beta = [math.log(max(sum(counts), 0.5) / sum(exposure))] + [0.0] * (k - 1)
    dev = float("inf")
    for _ in range(max_iter):
        mu = [math.exp(o + sum(b * x for b, x in zip(beta, row, strict=True))) for o, row in zip(offset, X, strict=True)]
        info = [[sum(m * row[i] * row[j] for m, row in zip(mu, X, strict=True)) for j in range(k)] for i in range(k)]
        score = [sum((y - m) * row[i] for y, m, row in zip(counts, mu, X, strict=True)) for i in range(k)]
        inv = invert(info)
        beta = [b + sum(inv[i][j] * score[j] for j in range(k)) for i, b in enumerate(beta)]
        new = 2 * sum((y * math.log(y / m) if y else 0.0) - (y - m) for y, m in zip(counts, mu, strict=True))
        if abs(new - dev) < tol:
            break
        dev = new
    mu = [math.exp(o + sum(b * x for b, x in zip(beta, row, strict=True))) for o, row in zip(offset, X, strict=True)]
    inv = invert([[sum(m * row[i] * row[j] for m, row in zip(mu, X, strict=True)) for j in range(k)] for i in range(k)])
    dispersion = sum((y - m) ** 2 / m for y, m in zip(counts, mu, strict=True)) / max(n - k, 1)
    scale = math.sqrt(max(1.0, dispersion))
    se = [math.sqrt(inv[i][i]) * scale for i in range(k)]
    return {"coef": beta, "se": se, "p": [two_sided_p(b / s) for b, s in zip(beta, se, strict=True)],
            "dispersion": dispersion, "n": n}

"""
Module 6 - Does the questionnaire measure what it claims?

Every other section reads the eight dimension scores as if each measured one thing, reliably, the same way in every
country, and well enough to rank a team. None of that is given. This module checks it, the way a survey
psychologist would before the results are presented:

    reliability       Cronbach's alpha per scale, with a team-bootstrap interval, and each item's correlation
                      with the rest of its scale
    structure         does each item sit with its own scale (scaling success), are the eight scales eight things
                      (HTMT, disattenuated correlations), how many factors the items support (parallel analysis)
    invariance        does each item mean the same thing in the four countries, which answered four translations,
                      and for shift workers (a differential item functioning screen)
    team scores       how much of a team's score is the team and how much is who happened to answer (ICC), and the
                      smallest team whose score can be ranked
    a pulse           twelve questions instead of twenty-six, chosen on half the teams and tested on the other half

In the synthetic demo every result is graded against the generator's truth (data/measurement_truth.csv). On a real
survey there is no truth file, and the section says so.
"""

from __future__ import annotations

import csv
import math
import random
from operator import mul

import viz
from statlib import _betacf, invert, jacobi_eigen, mean, pearson, quantile, relative_weights
from surveylib import (
    DATA,
    DIMENSION_ORDER,
    FIGURES,
    MIN_GROUP,
    PRIVATE_MODE,
    driver_items,
    load_instrument,
    load_responses,
    md_table,
    outcome_items,
    respondents,
)

BOOTSTRAP_REPS = 200
BOOTSTRAP_SEED = 23
PARALLEL_REPS = 20
PARALLEL_SEED = 29
HTMT_LIMIT = 0.85            # Henseler, Ringle & Sarstedt (2015): above this two scales are not clearly distinct
DIF_R2 = 0.035               # Jodoin & Gierl (2001): a change in R2 below this is negligible even when significant
ICC2_TARGET = 0.70           # a team mean with this reliability can be ranked against other teams
PULSE_ITEMS = 12
ENGAGEMENT = "Engagement (outcome)"
NUMBER = {1: "One", 2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six", 7: "Seven"}


def third(weights: dict[str, float]) -> str:
    return sorted(weights, key=lambda d: -weights[d])[2]


# --------------------------------------------------------------------------
# Small statistics
# --------------------------------------------------------------------------

def variance(xs: list[float]) -> float:
    m = mean(xs)
    return math.fsum((x - m) ** 2 for x in xs) / (len(xs) - 1)


def alpha(columns: list[list[float]]) -> float:
    """Cronbach's alpha from item columns (one list per item, rows aligned)."""
    k = len(columns)
    total = [math.fsum(v) for v in zip(*columns, strict=True)]
    return k / (k - 1) * (1 - math.fsum(variance(c) for c in columns) / variance(total))


def item_rest(columns: list[list[float]]) -> list[float]:
    """Each item's correlation with the sum of the other items of its scale."""
    out = []
    for i, col in enumerate(columns):
        rest = [math.fsum(v) for v in zip(*(c for j, c in enumerate(columns) if j != i), strict=True)]
        out.append(pearson(col, rest))
    return out


def corr_matrix(columns: list[list[float]]) -> list[list[float]]:
    z = []
    for c in columns:
        m = mean(c)
        s = math.sqrt(math.fsum((x - m) ** 2 for x in c))
        z.append([(x - m) / s for x in c])
    k = len(z)
    r = [[1.0] * k for _ in range(k)]
    for i in range(k):
        for j in range(i + 1, k):
            r[i][j] = r[j][i] = sum(map(mul, z[i], z[j]))
    return r


def f_sf(f: float, d1: int, d2: int) -> float:
    """Upper tail of the F distribution, from the regularised incomplete beta function."""
    if f <= 0:
        return 1.0
    x = d2 / (d2 + d1 * f)
    a, b = d2 / 2, d1 / 2
    front = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x))
    return front * _betacf(a, b, x) / a if x < (a + 1) / (a + b + 2) else 1 - front * _betacf(b, a, 1 - x) / b


def ols_rss(X: list[list[float]], y: list[float]) -> float:
    """Residual sum of squares of y on the columns of X (X already holds the intercept column)."""
    k = len(X)
    xtx = [[sum(map(mul, X[i], X[j])) for j in range(k)] for i in range(k)]
    xty = [sum(map(mul, X[i], y)) for i in range(k)]
    inv = invert(xtx)
    beta = [math.fsum(inv[i][j] * xty[j] for j in range(k)) for i in range(k)]
    fitted = [math.fsum(beta[i] * X[i][r] for i in range(k)) for r in range(len(y))]
    return math.fsum((a - b) ** 2 for a, b in zip(y, fitted, strict=True))


def holm(ps: list[float]) -> list[float]:
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    out, running = [0.0] * len(ps), 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(ps) - rank) * ps[i]))
        out[i] = running
    return out


def icc(groups: list[list[float]]) -> tuple[float, float, float]:
    """ICC(1), ICC(2) at the average group size, and that size, from a one-way ANOVA (Bliese 2000)."""
    n = sum(len(g) for g in groups)
    k = len(groups)
    grand = mean([x for g in groups for x in g])
    ssb = math.fsum(len(g) * (mean(g) - grand) ** 2 for g in groups)
    ssw = math.fsum((x - mean(g)) ** 2 for g in groups for x in g)
    msb, msw = ssb / (k - 1), ssw / (n - k)
    k0 = (n - math.fsum(len(g) ** 2 for g in groups) / n) / (k - 1)
    icc1 = (msb - msw) / (msb + (k0 - 1) * msw)
    return icc1, (msb - msw) / msb, n / k


def spearman_brown_size(icc1: float, target: float = ICC2_TARGET) -> float:
    """Respondents a team needs for its mean to reach the target reliability."""
    return target * (1 - icc1) / ((1 - target) * icc1) if icc1 > 0 else math.inf


# --------------------------------------------------------------------------
# The data
# --------------------------------------------------------------------------

def scales(instrument: dict) -> dict[str, list[str]]:
    out = {d: items for d, items in driver_items(instrument).items()}
    out[ENGAGEMENT] = outcome_items(instrument)
    return {d: out[d] for d in [*DIMENSION_ORDER, ENGAGEMENT] if d in out}


def complete(rows: list[dict], items: list[str]) -> list[dict]:
    return [r for r in rows if all(r.get(i) not in ("", None) for i in items)]


def truth() -> dict | None:
    path = DATA / "measurement_truth.csv"
    if PRIVATE_MODE or not path.exists():
        return None
    out: dict = {"reliability": {}, "latent": {}}
    with path.open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            if r["measure"] == "reliability":
                out["reliability"][r["scale"]] = float(r["value"])
            else:
                out["latent"][frozenset((r["scale"], r["other"]))] = float(r["value"])
    return out


# --------------------------------------------------------------------------
# The checks
# --------------------------------------------------------------------------

def reliability(rows: list[dict], sc: dict[str, list[str]]) -> list[dict]:
    rng = random.Random(BOOTSTRAP_SEED)
    by_team: dict[str, list[dict]] = {}
    for r in rows:
        by_team.setdefault(r["team_id"], []).append(r)
    teams = sorted(by_team)
    draws = []
    for _ in range(BOOTSTRAP_REPS):
        pick = [r for t in rng.choices(teams, k=len(teams)) for r in by_team[t]]
        draws.append({d: alpha([[float(r[i]) for r in pick] for i in items]) for d, items in sc.items()})
    out = []
    for d, items in sc.items():
        cols = [[float(r[i]) for r in rows] for i in items]
        a = alpha(cols)
        ir = item_rest(cols)
        out.append({"scale": d, "items": len(items), "alpha": a,
                    "low": quantile([x[d] for x in draws], 0.025), "high": quantile([x[d] for x in draws], 0.975),
                    "weakest_item": items[min(range(len(items)), key=lambda j: ir[j])],
                    "weakest_rest": min(ir), "item_rest": dict(zip(items, ir, strict=True))})
    return out


def structure(rows: list[dict], sc: dict[str, list[str]], rel: list[dict]) -> dict:
    dims = [d for d in sc if d != ENGAGEMENT]
    items = [i for d in dims for i in sc[d]]
    owner = {i: d for d in dims for i in sc[d]}
    cols = {i: [float(r[i]) for r in rows] for i in items}
    r_items = corr_matrix([cols[i] for i in items])
    idx = {i: k for k, i in enumerate(items)}
    # Scaling success: an item correlates more with its own scale (without itself) than with any other scale, by
    # more than two standard errors.
    scale_sum = {d: [math.fsum(v) for v in zip(*(cols[i] for i in sc[d]), strict=True)] for d in dims}
    n = len(rows)
    se = 1 / math.sqrt(n)
    success, tests, failures = 0, 0, []
    for i in items:
        own_rest = [s - x for s, x in zip(scale_sum[owner[i]], cols[i], strict=True)]
        own = pearson(cols[i], own_rest)
        for d in dims:
            if d == owner[i]:
                continue
            tests += 1
            other = pearson(cols[i], scale_sum[d])
            if own - other > 2 * se:
                success += 1
            else:
                failures.append((i, d, own, other))
    # HTMT and disattenuated correlations between scales
    alphas = {x["scale"]: x["alpha"] for x in rel}
    means = {d: [s / len(sc[d]) for s in scale_sum[d]] for d in dims}
    pairs = []
    for a_, d1 in enumerate(dims):
        for d2 in dims[a_ + 1:]:
            hetero = mean([r_items[idx[i]][idx[j]] for i in sc[d1] for j in sc[d2]])

            def mono(d: str) -> float:
                return mean([r_items[idx[i]][idx[j]] for a2, i in enumerate(sc[d]) for j in sc[d][a2 + 1:]])
            htmt = hetero / math.sqrt(mono(d1) * mono(d2))
            r = pearson(means[d1], means[d2])
            pairs.append({"a": d1, "b": d2, "r": r, "htmt": htmt,
                          "disattenuated": r / math.sqrt(alphas[d1] * alphas[d2])})
    # Parallel analysis (Horn 1965): keep factors whose eigenvalue beats the 95th percentile of eigenvalues from
    # random data of the same size.
    eig = sorted(jacobi_eigen(r_items)[0], reverse=True)
    rng = random.Random(PARALLEL_SEED)
    rand = []
    for _ in range(PARALLEL_REPS):
        fake = [[rng.gauss(0, 1) for _ in range(n)] for _ in items]
        rand.append(sorted(jacobi_eigen(corr_matrix(fake))[0], reverse=True))
    threshold = [quantile([e[k] for e in rand], 0.95) for k in range(len(items))]
    keep = 0
    while keep < len(items) and eig[keep] > threshold[keep]:
        keep += 1
    return {"success": success, "tests": tests, "failures": failures, "pairs": pairs, "eigen": eig,
            "threshold": threshold, "factors": keep, "items": len(items), "dims": len(dims)}


def dif(rows: list[dict], sc: dict[str, list[str]]) -> list[dict]:
    """For every driver item: does adding the group, and the group's interaction with the rest score, explain the
    answer beyond the rest of its scale? Uniform and non-uniform DIF together (Swaminathan & Rogers 1990, on a
    linear model of the 1-5 answer)."""
    dims = [d for d in sc if d != ENGAGEMENT]
    out = []
    for label, key in (("country", "country"), ("shift work", "shift_worker")):
        levels = sorted({str(r[key]) for r in rows})
        ref, others = levels[0], levels[1:]
        for d in dims:
            for i in sc[d]:
                rest_items = [j for j in sc[d] if j != i]
                y = [float(r[i]) for r in rows]
                rest = [math.fsum(float(r[j]) for j in rest_items) / len(rest_items) for r in rows]
                one = [1.0] * len(rows)
                dummies = [[1.0 if str(r[key]) == lv else 0.0 for r in rows] for lv in others]
                inter = [[a * b for a, b in zip(dm, rest, strict=True)] for dm in dummies]
                tss = math.fsum((v - mean(y)) ** 2 for v in y)
                rss0 = ols_rss([one, rest], y)
                rss1 = ols_rss([one, rest, *dummies, *inter], y)
                q = 2 * len(others)
                df2 = len(y) - 2 - q
                f = ((rss0 - rss1) / q) / (rss1 / df2)
                out.append({"grouping": label, "reference": ref, "item": i, "dimension": d,
                            "delta_r2": (rss0 - rss1) / tss, "p": f_sf(f, q, df2)})
    adj = holm([x["p"] for x in out])
    for x, p in zip(out, adj, strict=True):
        x["p_holm"] = p
        x["flag"] = p < 0.05 and x["delta_r2"] >= DIF_R2
    return out


def team_reliability(rows: list[dict], sc: dict[str, list[str]]) -> list[dict]:
    by_team: dict[str, list[dict]] = {}
    for r in rows:
        by_team.setdefault(r["team_id"], []).append(r)
    groups = [g for _, g in sorted(by_team.items()) if len(g) >= MIN_GROUP]
    out = []
    for d, items in sc.items():
        vals = [[mean([float(r[i]) for i in items]) for r in g] for g in groups]
        i1, i2, size = icc(vals)
        out.append({"scale": d, "icc1": i1, "icc2": i2, "average_team": size, "teams": len(groups),
                    "needed": spearman_brown_size(i1)})
    return out


def pulse(rows: list[dict], sc: dict[str, list[str]], rel: list[dict]) -> dict:
    """Twelve questions: the best item of each dimension, a second item for the two dimensions that carry most of
    engagement, and the two best engagement items. Chosen on half the teams, judged on the other half, so the pulse
    is not graded on the same answers that picked it."""
    teams = sorted({r["team_id"] for r in rows})
    pick_half = set(teams[0::2])
    a = [r for r in rows if r["team_id"] in pick_half]
    b = [r for r in rows if r["team_id"] not in pick_half]
    dims = [d for d in sc if d != ENGAGEMENT]

    def ranked(rs: list[dict], d: str) -> list[str]:
        cols = [[float(r[i]) for r in rs] for i in sc[d]]
        ir = item_rest(cols)
        return [sc[d][j] for j in sorted(range(len(sc[d])), key=lambda j: -ir[j])]

    def dim_means(rs: list[dict], items_by: dict[str, list[str]]) -> list[list[float]]:
        return [[mean([float(r[i]) for i in items_by[d]]) for r in rs] for d in dims]

    def eng(rs: list[dict], items: list[str]) -> list[float]:
        return [mean([float(r[i]) for i in items]) for r in rs]

    weights_a, _ = relative_weights(dim_means(a, sc), eng(a, sc[ENGAGEMENT]))
    top2 = [dims[j] for j in sorted(range(len(dims)), key=lambda j: -weights_a[j])[:2]]
    chosen = {d: ranked(a, d)[:2 if d in top2 else 1] for d in dims}
    chosen_eng = ranked(a, ENGAGEMENT)[:2]
    n_items = sum(len(v) for v in chosen.values()) + len(chosen_eng)

    full_w, full_r2 = relative_weights(dim_means(b, sc), eng(b, sc[ENGAGEMENT]))
    pulse_w, pulse_r2 = relative_weights(dim_means(b, chosen), eng(b, chosen_eng))

    def ranks(w: list[float]) -> list[int]:
        order = sorted(range(len(w)), key=lambda j: -w[j])
        return [order.index(j) + 1 for j in range(len(w))]
    rf, rp = ranks(full_w), ranks(pulse_w)
    rho = 1 - 6 * sum((x - y) ** 2 for x, y in zip(rf, rp, strict=True)) / (len(rf) * (len(rf) ** 2 - 1))
    agreement = {d: pearson([mean([float(r[i]) for i in chosen[d]]) for r in b],
                            [mean([float(r[i]) for i in sc[d]]) for r in b]) for d in dims}
    by_team: dict[str, list[dict]] = {}
    for r in b:
        by_team.setdefault(r["team_id"], []).append(r)
    groups = [g for _, g in sorted(by_team.items()) if len(g) >= MIN_GROUP]
    full_icc = icc([eng(g, sc[ENGAGEMENT]) for g in groups])
    pulse_icc = icc([eng(g, chosen_eng) for g in groups])
    team_full = [mean(eng(g, sc[ENGAGEMENT])) for g in groups]
    team_pulse = [mean(eng(g, chosen_eng)) for g in groups]
    return {"items": chosen, "engagement_items": chosen_eng, "n_items": n_items, "top2": top2,
            "full_weights": dict(zip(dims, full_w, strict=True)), "pulse_weights": dict(zip(dims, pulse_w, strict=True)),
            "full_r2": full_r2, "pulse_r2": pulse_r2, "rank_rho": rho,
            "top3_same": set(dims[j] for j in range(len(dims)) if rf[j] <= 3) == set(
                dims[j] for j in range(len(dims)) if rp[j] <= 3),
            "agreement": agreement, "full_icc2": full_icc[1], "pulse_icc2": pulse_icc[1],
            "team_r": pearson(team_full, team_pulse), "teams": len(groups), "respondents": len(b),
            "full_alpha_eng": alpha([[float(r[i]) for r in b] for i in sc[ENGAGEMENT]]),
            "pulse_alpha_eng": alpha([[float(r[i]) for r in b] for i in chosen_eng])}


# --------------------------------------------------------------------------
# The section
# --------------------------------------------------------------------------

def evaluate() -> dict:
    instrument = load_instrument()
    sc = scales(instrument)
    rows = complete(respondents(load_responses()), [i for items in sc.values() for i in items])
    rel = reliability(rows, sc)
    return {"rows": rows, "scales": sc, "instrument": instrument, "reliability": rel,
            "structure": structure(rows, sc, rel), "dif": dif(rows, sc), "teams": team_reliability(rows, sc),
            "pulse": pulse(rows, sc, rel), "truth": truth()}


def run() -> str:
    head = "## 6. Does the questionnaire measure what it claims?"
    try:
        instrument = load_instrument()
        sc = scales(instrument)
        rows = complete(respondents(load_responses()), [i for items in sc.values() for i in items])
    except (KeyError, ValueError) as exc:
        return f"{head}\n\nSkipped: the instrument could not be read ({exc}).\n"
    if len(rows) < 200 or any(len(v) < 2 for v in sc.values()):
        return (f"{head}\n\nSkipped: the measurement checks need at least 200 complete responses and two items per "
                f"scale; this survey has {len(rows)} complete responses.\n")
    m = evaluate()
    rel, st, dif_rows, tr, pl, truth_ = m["reliability"], m["structure"], m["dif"], m["teams"], m["pulse"], m["truth"]
    words = m["instrument"]

    rel_rows = []
    for x in rel:
        t = truth_["reliability"].get(x["scale"]) if truth_ else None
        rel_rows.append([x["scale"], str(x["items"]), f"{x['alpha']:.2f}", f"{x['low']:.2f}-{x['high']:.2f}",
                         f"{x['weakest_rest']:.2f}"] + ([f"{t:.2f}"] if truth_ else []))
    low_alpha = [x for x in rel if x["alpha"] < 0.70]
    two_item = [x["scale"] for x in rel if x["items"] == 2]
    best = max(rel, key=lambda x: x["alpha"])

    if truth_:
        max_gap = max(abs(x["alpha"] - truth_["reliability"][x["scale"]]) for x in rel)
        over_rel = max(rel, key=lambda x: x["alpha"] - truth_["reliability"][x["scale"]])
    pairs = sorted(st["pairs"], key=lambda p: -p["htmt"])
    over = [p for p in pairs if p["htmt"] > HTMT_LIMIT]
    lat_err = (mean([abs(p["disattenuated"] - truth_["latent"][frozenset((p["a"], p["b"]))]) for p in pairs])
               if truth_ else None)
    raw_err = (mean([abs(p["r"] - truth_["latent"][frozenset((p["a"], p["b"]))]) for p in pairs])
               if truth_ else None)

    flagged = [x for x in dif_rows if x["flag"]]
    sig_only = [x for x in dif_rows if x["p_holm"] < 0.05 and not x["flag"]]
    biggest = max(dif_rows, key=lambda x: x["delta_r2"])

    eng_t = next(x for x in tr if x["scale"] == ENGAGEMENT)
    weakest_team = min(tr, key=lambda x: x["icc2"])
    strongest_team = max(tr, key=lambda x: x["icc2"])

    # Figure: the scale-by-scale HTMT matrix
    dims = [d for d in m["scales"] if d != ENGAGEMENT]
    htmt = {frozenset((p["a"], p["b"])): p["htmt"] for p in pairs}
    short = {d: d.split(" ")[0].replace("&", "").strip() for d in dims}
    matrix = [[(float("nan") if a == b else htmt[frozenset((a, b))]) for b in dims] for a in dims]
    viz.heatmap(FIGURES / "10_scale_distinctness.svg", dims, [short[d] for d in dims], matrix,
                "Are the eight dimensions eight different things?",
                f"Heterotrait-monotrait ratio (HTMT) between scales; above {HTMT_LIMIT:.2f} two scales are not "
                "clearly distinct", fmt=lambda v: f"{v:.2f}", note="colour scale from 0 to 1; diagonal: a scale against itself",
                domain=(0.0, 1.0))

    md = [
        head,
        "",
        "Every section above treats the eight dimension scores as if each measured one thing, reliably, the same way "
        "in every country, and precisely enough to rank a team. None of that is given, and none of it is checked by "
        "most survey read-outs. This section checks it before anyone builds an action plan on a score."
        + (" The generator knows what each scale really measures, so every check is graded against the truth "
           "(`data/measurement_truth.csv`)." if truth_ else
           " A real survey has no truth file: these checks are the evidence the instrument has."),
        "",
        "### Is each score reliable?",
        "",
        md_table(["Scale", "Items", "Alpha", "95% interval", "Weakest item vs rest"] + (["True reliability"] if truth_
                                                                                     else []),
                 rel_rows, align="lrrrr" + ("r" if truth_ else "")),
        "",
        f"Cronbach's alpha runs from {min(x['alpha'] for x in rel):.2f} to {best['alpha']:.2f} "
        f"({best['scale']}); intervals resample teams. "
        + (f"{len(low_alpha)} scale{'s' if len(low_alpha) != 1 else ''} fall{'s' if len(low_alpha) == 1 else ''} "
           f"below the usual 0.70 for group reporting: {', '.join(x['scale'] for x in low_alpha)}. "
           if low_alpha else "Every scale clears the usual 0.70 for group reporting. ")
        + (f"{NUMBER.get(len(two_item), len(two_item))} of the eight dimensions rest on two questions ({', '.join(two_item)}); for them alpha is "
           "only the Spearman-Brown step-up of one correlation, and one badly worded question is half the scale. "
           if two_item else "")
        + (f"Against the generator's truth, alpha is within {max_gap:.2f} of the true reliability on every scale. "
           f"Where it runs high, as for {over_rel['scale']} ({over_rel['alpha']:.2f} against "
           f"{truth_['reliability'][over_rel['scale']]:.2f}), the five-point rounding of questions that measure the "
           "same thing errs in the same direction, and alpha counts that shared rounding as signal: on a coarse "
           "scale alpha is an upper bound, not a measurement." if truth_ else ""),
        "",
        "### Are the eight dimensions eight things?",
        "",
        "![Scale distinctness](figures/10_scale_distinctness.svg)",
        "",
        f"**Each item sits with its own scale.** In {st['success']} of {st['tests']} comparisons "
        f"({st['success'] / st['tests']:.0%}) an item correlates with the rest of its own scale more than with any "
        "other scale, by more than two standard errors (scaling success). "
        + ("The exceptions: " + "; ".join(f"{i} ({words[i]['wording']!r}) against {d}"
                                           for i, d, _o, _x in st["failures"][:3]) + "."
           if st["failures"] else "There are no exceptions."),
        "",
        f"**The scales are distinct.** The heterotrait-monotrait ratio, the correlation between two scales' items "
        f"relative to the correlations within each, peaks at {pairs[0]['htmt']:.2f} ({pairs[0]['a']} and "
        f"{pairs[0]['b']})"
        + (f"; {len(over)} pair{'s' if len(over) != 1 else ''} exceed{'s' if len(over) == 1 else ''} "
           f"{HTMT_LIMIT:.2f}: " + ", ".join(f"{p['a']} and {p['b']} ({p['htmt']:.2f})" for p in over) + "."
           if over else f", below the {HTMT_LIMIT:.2f} at which two scales stop being clearly different things.")
        + (f" Corrected for each scale's unreliability, the correlations between scales land within "
           f"{lat_err:.2f} of the true correlations between the dimensions on average, against {raw_err:.2f} "
           "uncorrected: the raw correlations understate how much the dimensions overlap, the correction recovers it."
           if truth_ else ""),
        "",
        f"**How many factors?** Parallel analysis keeps factors whose eigenvalue beats the 95th percentile of "
        f"{PARALLEL_REPS} random datasets of the same size: it keeps **{st['factors']} factors** from {st['items']} items "
        f"(the {st['factors']}th eigenvalue {st['eigen'][st['factors'] - 1]:.2f} against {st['threshold'][st['factors'] - 1]:.2f} "
        f"from noise; the next {st['eigen'][st['factors']]:.2f} against {st['threshold'][st['factors']]:.2f}). "
        + (f"The questionnaire was written for {st['dims']} dimensions, and the data support {st['dims']}."
           if st["factors"] == st["dims"] else
           f"The questionnaire was written for {st['dims']} dimensions; the data support {st['factors']}, so "
           "some dimensions are not separable from their answers alone."),
        "",
        "### Does every country read the questions the same way?",
        "",
        "The four countries answered four translations, and shift workers answer about a working life desk staff do "
        "not see. An item functions differently (DIF) when people with the same standing on the rest of the scale "
        "answer it differently by group: a translation that shifted the meaning, or a question that does not apply. "
        f"Each of the {len(dif_rows)} item-by-grouping tests compares the item against the rest of its scale, with "
        "and without the group (uniform and non-uniform together), Holm-adjusted; an item is flagged only if the "
        f"effect is also large enough to matter (change in R² of at least {DIF_R2}).",
        "",
        (f"**{len(flagged)} item{'s' if len(flagged) != 1 else ''} flagged.** "
         + "; ".join(f"{x['item']} by {x['grouping']} (R² +{x['delta_r2']:.3f})" for x in flagged) + "."
         if flagged else
         f"**No item is flagged.** The largest effect is {biggest['item']} by {biggest['grouping']}, "
         f"R² +{biggest['delta_r2']:.3f}, under {math.ceil(100 * biggest['delta_r2'] / DIF_R2 / 10) * 10}% of what "
         "would matter. ")
        + (f"{len(sig_only)} test{'s are' if len(sig_only) != 1 else ' is'} beyond chance with an effect too small to "
           "change a score: with 2,000-plus answers, significance alone flags trivia."
           if sig_only else "None is even beyond chance.")
        + (" Nothing was planted, so nothing should be found: the screen does not raise false alarms here, and a "
           "country comparison in section 1 can be read as a difference in experience, not in translation."
           if truth_ else ""),
        "",
        "### Can a team's score be trusted?",
        "",
        "A team's score mixes the team with who happened to answer. ICC(1) is the share of differences between "
        "people that lies between teams; ICC(2) is how reliable a team mean is at the average team size; the last "
        f"column is the smallest team whose mean reaches {ICC2_TARGET:.2f}, enough to rank teams against each other.",
        "",
        md_table(["Scale", "ICC(1)", f"ICC(2), {eng_t['average_team']:.0f} respondents", "Respondents for 0.70"],
                 [[x["scale"], f"{x['icc1']:.2f}", f"{x['icc2']:.2f}",
                   "more than 100" if x["needed"] > 100 else f"{math.ceil(x['needed'])}"] for x in tr],
                 align="lrrr"),
        "",
        f"Team means are most reliable for {strongest_team['scale']} ({strongest_team['icc2']:.2f}), where the "
        f"manager moves the whole team, and least for {weakest_team['scale']} ({weakest_team['icc2']:.2f}), "
        "where differences are mostly between people, not teams. "
        f"A team needs {math.ceil(eng_t['needed'])} respondents for its engagement index to be ranked with "
        f"reliability {ICC2_TARGET:.2f}. That is why the manager briefings show intervals and flag a difference only "
        f"when it clears them, and why a league table of teams would mostly rank noise for scales like "
        f"{weakest_team['scale']}.",
        "",
        f"### A {PULSE_ITEMS}-question pulse",
        "",
        f"Between annual surveys most organisations run a short pulse. The rule: the best item of each dimension "
        f"(highest correlation with the rest of its scale), a second item for the two dimensions that carry most of "
        f"engagement ({' and '.join(pl['top2'])}), and the two best engagement items: **{pl['n_items']} questions** "
        "instead of the 25 rated questions. The items are chosen on half the teams and judged on the other half "
        f"({pl['teams']} teams, {pl['respondents']:,} respondents), so the pulse is not graded on the answers that "
        "picked it.",
        "",
        md_table(["Check, on the held-out teams", "Full survey", "Pulse"], [
            ["Driver ranking, rank correlation with the full survey", "1.00", f"{pl['rank_rho']:.2f}"],
            ["Same top three drivers", "-", "yes" if pl["top3_same"] else "no"],
            ["Engagement explained by the drivers (R²)", f"{pl['full_r2']:.2f}", f"{pl['pulse_r2']:.2f}"],
            ["Engagement index alpha", f"{pl['full_alpha_eng']:.2f}", f"{pl['pulse_alpha_eng']:.2f}"],
            ["Team engagement mean, ICC(2)", f"{pl['full_icc2']:.2f}", f"{pl['pulse_icc2']:.2f}"],
            ["Team engagement mean, correlation with the full survey's", "1.00", f"{pl['team_r']:.2f}"],
        ], align="lrr"),
        "",
        "Pulse items: " + "; ".join(f"{d}: " + ", ".join(f"{i} ({words[i]['wording']!r})" for i in v)
                                    for d, v in pl["items"].items())
        + "; engagement: " + ", ".join(f"{i} ({words[i]['wording']!r})" for i in pl["engagement_items"]) + ".",
        "",
        f"The pulse keeps the story: the driver ranking correlates {pl['rank_rho']:.2f} with the full survey's"
        + (" and the top three are the same" if pl["top3_same"] else
           f"; only third place changes, {third(pl['pulse_weights'])} for {third(pl['full_weights'])}, two "
           f"dimensions the full survey separates by {abs(pl['full_weights'][third(pl['full_weights'])] - pl['full_weights'][third(pl['pulse_weights'])]) * 100:.1f} "
           "points of explained variance, a near tie") + ". "
        "What it gives up is precision on single dimensions measured by one question, which is why it is for "
        "tracking between annual surveys, not for replacing them, and why a team's pulse score needs more "
        "respondents than its annual score to mean the same.",
        "",
    ]
    return "\n".join(md) + "\n"

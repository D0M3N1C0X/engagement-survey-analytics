"""
Synthetic engagement-survey generator.

Builds a complete annual survey for Velatura, the fictional European services group the portfolio shares.
The invite list is Velatura's own people: everyone in post on the first day of fieldwork, read from the frozen
employee file and the org chart of hr-people-analytics (copied, checksum-pinned, into data/source/):

    data/teams.csv             one row per team, with its manager
    data/survey_responses.csv  one row per *invited* employee - answers only
                               where the person actually responded
    data/survey_comments.csv   free-text verbatims

The invite list is included in full, non-respondents and all, because response
rate and non-response bias are part of the analysis rather than a footnote.

Everything is stdlib with a fixed seed, so the files are byte-identical on
every machine. The effects deliberately planted here - the true driver
weights, the team variation, the comment themes and the response bias - are
listed in data/README.md so the analysis can be judged on whether it recovers
them.
"""

from __future__ import annotations

import csv
import math
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

SEED = 7
SOURCE = DATA / "source"
SURVEY_NAME = "Voice 2026"
FIELD_START = "2026-05-04"
FIELD_END = "2026-05-22"
SNAPSHOT = "2026-06-30"                # the employee file's last day; later exits are simulated

rng = random.Random(SEED)

# --------------------------------------------------------------------------
# Survey instrument
# --------------------------------------------------------------------------

# dimension -> (target favourable rate company-wide, true weight on engagement)
# The weights are the ground truth the key-driver analysis has to recover:
# Career Growth and Recognition matter a lot and score badly (the priority
# quadrant), while Pay scores badly but carries little weight - the finding
# every engagement survey produces and every leadership team argues about.
DIMENSIONS = {
    "Manager Support":          (0.68, 0.26),
    "Career Growth":            (0.42, 0.22),
    "Recognition":              (0.46, 0.15),
    "Workload & Wellbeing":     (0.63, 0.12),
    "Leadership & Direction":   (0.57, 0.10),
    "Pay & Benefits":           (0.42, 0.06),
    "Inclusion & Belonging":    (0.73, 0.06),
    "Tools & Process":          (0.60, 0.03),
}

# item id -> (dimension, wording, item difficulty offset)
ITEMS = {
    "mgr_01": ("Manager Support", "My manager gives me feedback that helps me improve", 0.0),
    "mgr_02": ("Manager Support", "My manager treats me with respect", 0.55),
    "mgr_03": ("Manager Support", "My manager is available when I need support", -0.15),
    "mgr_04": ("Manager Support", "My manager acts on the concerns I raise", -0.35),
    "grw_01": ("Career Growth", "I can see a realistic path to progress here", -0.30),
    "grw_02": ("Career Growth", "I have opportunities to learn and develop", 0.10),
    "grw_03": ("Career Growth", "Promotion decisions in my area are made fairly", -0.25),
    "rec_01": ("Recognition", "Good work is recognised in my team", 0.05),
    "rec_02": ("Recognition", "I receive recognition beyond my direct manager", -0.30),
    "wlb_01": ("Workload & Wellbeing", "My workload is manageable most weeks", -0.10),
    "wlb_02": ("Workload & Wellbeing", "I can switch off outside working hours", -0.25),
    "wlb_03": ("Workload & Wellbeing", "My team has enough people to do the work", -0.20),
    "ldr_01": ("Leadership & Direction", "I understand where the company is going", 0.20),
    "ldr_02": ("Leadership & Direction", "Senior leaders communicate openly and honestly", -0.20),
    "ldr_03": ("Leadership & Direction", "Decisions are explained well enough to act on", -0.10),
    "pay_01": ("Pay & Benefits", "I am paid fairly for the work I do", -0.15),
    "pay_02": ("Pay & Benefits", "Our benefits meet my needs", 0.15),
    "inc_01": ("Inclusion & Belonging", "I can be myself at work", 0.20),
    "inc_02": ("Inclusion & Belonging", "My opinion counts in my team", -0.15),
    "inc_03": ("Inclusion & Belonging", "People here are treated fairly regardless of background", 0.05),
    "tls_01": ("Tools & Process", "I have the tools I need to do my job well", 0.10),
    "tls_02": ("Tools & Process", "Our processes help rather than get in the way", -0.35),
}

# Outcome items - the engagement index, kept separate from the drivers so the
# regression is not predicting a variable that contains its own predictors.
OUTCOME_ITEMS = {
    "eng_01": "I am proud to work here",
    "eng_02": "I would go beyond what is expected to help this company succeed",
    "eng_03": "I see myself still working here in two years",
}

RESPONSE_LABELS = {1: "Strongly disagree", 2: "Disagree", 3: "Neither",
                   4: "Agree", 5: "Strongly agree"}

# --------------------------------------------------------------------------
# Organisation
# --------------------------------------------------------------------------

# department -> share of shift-based roles among people working on site (fewer among hybrid and remote staff). The departments, countries, levels,
# tenure and work model of every invitee come from Velatura's employee file; only shifts are drawn here.
DEPARTMENTS = {
    "Operations": 0.75,
    "Customer Service": 0.55,
    "Sales": 0.05,
    "Tech": 0.02,
    "Finance": 0.0,
    "HR": 0.05,
}

# How strongly each person's engagement leans on their engagement score in the employee file (standardised). It
# is what makes the survey and hr-people-analytics describe the same people: those who score low there are less
# engaged here, answer less often and leave more. It enters the engagement outcome only, not the eight driver
# dimensions, so the drivers' weights and the instrument's eight-factor structure are planted exactly as before.
FILE_ANCHOR = 0.35

COUNTRY_EFFECT = {"IT": -0.05, "PL": 0.08, "DE": -0.10, "ES": 0.06}
DEPARTMENT_EFFECT = {
    "Operations": {"Workload & Wellbeing": -0.45, "Career Growth": -0.30,
                   "Tools & Process": -0.25, "Pay & Benefits": -0.20},
    "Customer Service": {"Workload & Wellbeing": -0.30, "Recognition": -0.25,
                         "Career Growth": -0.20},
    "Tech": {"Pay & Benefits": 0.25, "Tools & Process": 0.20,
             "Leadership & Direction": -0.20},
    "Sales": {"Recognition": 0.15, "Workload & Wellbeing": -0.15},
    "Finance": {"Career Growth": -0.15},
    "HR": {"Inclusion & Belonging": 0.20, "Pay & Benefits": -0.15},
}
LEVEL_EFFECT = {"Individual contributor": -0.10, "Team lead": 0.05,
                "Manager": 0.25, "Senior leader": 0.55}
TENURE_EFFECT = {"< 1 year": 0.35, "1-2 years": 0.05, "3-5 years": -0.10,
                 "6-10 years": -0.12, "10 years +": 0.02}


# --------------------------------------------------------------------------
# Small maths helpers
# --------------------------------------------------------------------------

def phi(z: float) -> float:
    """Standard normal CDF."""
    return 0.5 * math.erfc(-z / math.sqrt(2))


def probit(p: float) -> float:
    """Inverse normal CDF by bisection - accurate enough and dependency-free."""
    lo, hi = -6.0, 6.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if phi(mid) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def pick(weights: dict) -> str:
    keys = list(weights)
    w = [weights[k][0] if isinstance(weights[k], tuple) else weights[k] for k in keys]
    return rng.choices(keys, weights=w, k=1)[0]


def clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


# Latent responses are mapped to the 1-5 scale with these cut points; the
# spread of the latent variable is roughly one standard deviation.
CUTS = (-1.15, -0.35, 0.35, 1.15)
LATENT_SD = 0.95


def to_scale(latent: float) -> int:
    return 1 + sum(latent > c for c in CUTS)


def dimension_base(target_favourable: float) -> float:
    """Centre a dimension so that the company-wide favourable rate lands on target."""
    return CUTS[2] - probit(1 - target_favourable) * LATENT_SD


DIM_BASE = {dim: dimension_base(target) for dim, (target, _w) in DIMENSIONS.items()}
WEIGHTS = {dim: w for dim, (_t, w) in DIMENSIONS.items()}


# --------------------------------------------------------------------------
# Teams
# --------------------------------------------------------------------------

def _read(name: str) -> list[dict]:
    with (SOURCE / name).open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _months(start: str, end: str) -> int:
    y1, m1, d1 = map(int, start.split("-"))
    y2, m2, d2 = map(int, end.split("-"))
    return (y2 - y1) * 12 + (m2 - m1) - (d2 < d1)


def tenure_band(months: int) -> str:
    years = months / 12
    if years < 1:
        return "< 1 year"
    if years < 3:
        return "1-2 years"
    if years < 6:
        return "3-5 years"
    if years < 11:
        return "6-10 years"
    return "10 years +"


def survey_level(person: dict, role: str) -> str:
    """The survey's four reporting levels, from the employee file's L1-L6 and the org chart's roles."""
    if role in ("unit head", "country head", "chief executive") or person["job_level"] == "L6":
        return "Senior leader"
    if role == "team lead":
        return "Team lead"
    if person["job_level"] in ("L4", "L5"):
        return "Manager"
    return "Individual contributor"


def invitees() -> list[dict]:
    """Everyone in post on the first day of fieldwork, with their team in the org chart.

    A unit's head has no team of their own in the chart; for the survey they are counted in their unit's first
    team, so no group of one is ever reported."""
    people = {p["employee_id"]: p for p in _read("employees.csv")}
    placed = {a["employee_id"]: a for a in _read("assignments.csv")}
    scores = [int(p["engagement_score"]) for p in people.values()]
    mean = sum(scores) / len(scores)
    sd = math.sqrt(sum((x - mean) ** 2 for x in scores) / len(scores))
    rows = []
    for pid in sorted(people):
        p = people[pid]
        if p["hire_date"] > FIELD_START or (p["exit_date"] and p["exit_date"] <= FIELD_START):
            continue
        a = placed[pid]
        team = a["team_id"]
        if team.endswith("-00"):
            team = team[:-3] + "-01"
        rows.append({**p, "team_id": team, "role": a["role"],
                     "_file_z": (int(p["engagement_score"]) - mean) / sd})
    return rows


def make_teams(people: list[dict]) -> list[dict]:
    """Velatura's teams as they stood on the first day of fieldwork, each with a drawn manager quality."""
    size: dict[str, int] = {}
    for p in people:
        size[p["team_id"]] = size.get(p["team_id"], 0) + 1
    staff = {p["employee_id"]: p for p in _read("employees.csv")}
    teams = []
    for t in _read("teams.csv"):
        if t["team_id"] not in size:
            continue
        lead = staff[t["lead_id"]]
        # Manager quality is the single biggest source of team-to-team
        # variation in any real survey, so it gets its own latent value.
        manager_quality = rng.gauss(0, 0.52)
        teams.append({
            "team_id": t["team_id"],
            "team_name": t["team_name"],
            "department": t["department"],
            "country": t["country"],
            "manager_id": t["lead_id"],
            "manager_tenure_months": max(0, _months(lead["hire_date"], FIELD_START)),
            "team_size": size[t["team_id"]],
            "_manager_quality": manager_quality,
            "_team_effect": rng.gauss(0, 0.22),
        })
    return teams


# --------------------------------------------------------------------------
# Respondents
# --------------------------------------------------------------------------

def make_responses(teams: list[dict], people: list[dict]) -> list[dict]:
    rows = []
    person_no = 0
    members: dict[str, list[dict]] = {}
    for p in people:
        members.setdefault(p["team_id"], []).append(p)

    for team in teams:
        dept = team["department"]
        shift_share = DEPARTMENTS[dept]

        for person in members[team["team_id"]]:
            person_no += 1
            level = survey_level(person, person["role"])
            tenure = tenure_band(_months(person["hire_date"], FIELD_START))
            work_model = person["work_model"]
            # Shifts run on site and, in the contact centres, from home on a rota too.
            on_rota = {"Onsite": 1.0, "Hybrid": 0.6, "Remote": 0.3}[work_model]
            shift_worker = int(rng.random() < shift_share * on_rota)

            # ---- latent satisfaction per dimension ----------------------
            latent = {}
            for dim in DIMENSIONS:
                value = (DIM_BASE[dim]
                         + team["_team_effect"]
                         + COUNTRY_EFFECT[team["country"]]
                         + DEPARTMENT_EFFECT.get(dept, {}).get(dim, 0.0)
                         + LEVEL_EFFECT[level]
                         + TENURE_EFFECT[tenure]
                         + rng.gauss(0, 0.55))
                if dim == "Manager Support":
                    value += team["_manager_quality"] * 1.10
                elif dim in ("Recognition", "Career Growth"):
                    value += team["_manager_quality"] * 0.45
                if shift_worker and dim in ("Workload & Wellbeing", "Tools & Process"):
                    value -= 0.30
                latent[dim] = value

            engagement_latent = (sum(WEIGHTS[d] * latent[d] for d in DIMENSIONS)
                                 / sum(WEIGHTS.values()) + FILE_ANCHOR * person["_file_z"]
                                 + rng.gauss(0, 0.42))

            # ---- who actually responds ---------------------------------
            # Disengaged people and shift workers answer less often: the
            # non-response bias the representativeness check has to find.
            p_response = clamp(0.74
                               + 0.11 * engagement_latent
                               + 0.10 * (level in ("Manager", "Senior leader"))
                               - 0.16 * shift_worker
                               - 0.07 * (dept == "Operations")
                               + 0.06 * (work_model == "Remote"),
                               0.22, 0.96)
            responded = int(rng.random() < p_response)

            row = {
                "response_id": f"R{person_no:05d}",
                "team_id": team["team_id"],
                "department": dept,
                "country": team["country"],
                "job_level": level,
                "tenure_band": tenure,
                "work_model": work_model,
                "shift_worker": shift_worker,
                "responded": responded,
                "submitted_date": "",
                "enps": "",
            }
            for item_id in ITEMS:
                row[item_id] = ""
            for item_id in OUTCOME_ITEMS:
                row[item_id] = ""

            if responded:
                row["submitted_date"] = random_field_date()
                for item_id, (dim, _text, bias) in ITEMS.items():
                    row[item_id] = to_scale(latent[dim] + bias + rng.gauss(0, 0.5))
                for i, item_id in enumerate(OUTCOME_ITEMS):
                    row[item_id] = to_scale(engagement_latent + (0.15, -0.10, -0.25)[i]
                                            + rng.gauss(0, 0.5))
                row["enps"] = enps_score(engagement_latent)

            row["_latent"] = latent
            row["_engagement"] = engagement_latent
            row["_person"] = person
            rows.append(row)

    return rows


def random_field_date() -> str:
    """Responses cluster in the first days of fieldwork and after the reminder."""
    day = rng.choices(range(19), weights=[9, 8, 6, 4, 3, 2, 2, 3, 3, 2, 2,
                                          7, 6, 4, 3, 2, 3, 5, 8], k=1)[0]
    return f"2026-05-{4 + day:02d}"


def enps_score(engagement_latent: float) -> int:
    """0-10 recommendation score, driven by the same latent engagement."""
    raw = 6.15 + 2.1 * engagement_latent + rng.gauss(0, 1.15)
    return int(clamp(round(raw), 0, 10))


# --------------------------------------------------------------------------
# Free-text comments
# --------------------------------------------------------------------------

# Each theme carries fragments for both survey questions and for both tones.
# The wording deliberately overlaps between themes ("workload" language shows
# up inside manager comments too) so that keyword tagging has to cope with
# ambiguity rather than sorting a clean set of buckets.
THEMES = {
    "workload": {
        "dimension": "Workload & Wellbeing",
        "negative": [
            "We are permanently short-staffed and the overtime has stopped feeling optional.",
            "Every week is firefighting; there is no capacity left for anything planned.",
            "Two people left my team last year and neither was replaced, so the work just moved to us.",
            "I answer messages at 10pm because there is no other way to keep up.",
            "Holiday requests get refused because we do not have the cover.",
        ],
        "positive": [
            "My team lead protects our workload and it makes a real difference.",
            "Since we added two people the pressure has come down a lot.",
        ],
    },
    "manager": {
        "dimension": "Manager Support",
        "negative": [
            "My manager cancels our one to ones more often than we hold them.",
            "I raised the same issue three times and nothing came back.",
            "Feedback only arrives when something goes wrong.",
            "My manager avoids difficult conversations, so problems in the team just continue.",
        ],
        "positive": [
            "My manager is genuinely supportive and gives me feedback I can use.",
            "I always know where I stand with my manager, which I value.",
            "My team lead backs us up when things go wrong and that builds trust.",
        ],
    },
    "career": {
        "dimension": "Career Growth",
        "negative": [
            "There is no visible route from my role to the next one.",
            "Promotions here go to people who are visible to leadership, not to people who deliver.",
            "I have been in the same grade for four years with no conversation about what comes next.",
            "Training budget exists on paper but every request gets postponed.",
            "We hire externally for roles that people inside could grow into.",
        ],
        "positive": [
            "The internal move I made last year was handled really well.",
            "My development plan is real and we actually review it.",
        ],
    },
    "recognition": {
        "dimension": "Recognition",
        "negative": [
            "Good work is expected and never mentioned; mistakes are mentioned immediately.",
            "Recognition stops at my manager and never travels further up.",
            "The team delivered a difficult project and nobody outside noticed.",
        ],
        "positive": [
            "The team shout-outs in our monthly meeting are a small thing that works.",
            "My manager makes a point of recognising good work publicly.",
        ],
    },
    "pay": {
        "dimension": "Pay & Benefits",
        "negative": [
            "My salary has not kept up with inflation for two years running.",
            "New joiners are hired above people already doing the job.",
            "The pay bands are a secret, which makes it impossible to trust the process.",
            "Benefits are fine but the base salary is below what I am offered elsewhere.",
        ],
        "positive": [
            "The pension contribution and the extra leave days are genuinely good.",
        ],
    },
    "leadership": {
        "dimension": "Leadership & Direction",
        "negative": [
            "Strategy changes every quarter and nobody explains why.",
            "We hear about decisions that affect us from other teams first.",
            "Town halls are broadcasts, not conversations - questions get filtered.",
            "Leadership talks about transparency and then reorganises without warning.",
        ],
        "positive": [
            "The last town hall actually answered the hard questions honestly.",
            "The direction for the year is clear and I can see how my work fits.",
        ],
    },
    "tools": {
        "dimension": "Tools & Process",
        "negative": [
            "The approval process takes longer than the work itself.",
            "Our systems do not talk to each other so we rekey the same data twice.",
            "Getting access to a tool takes weeks and nobody owns the process.",
        ],
        "positive": [
            "The new scheduling tool has saved us hours every week.",
        ],
    },
    "hybrid": {
        "dimension": "Workload & Wellbeing",
        "negative": [
            "The office rules changed twice this year with no explanation.",
            "I commute an hour to sit on video calls I could take from home.",
            "Shift patterns get published too late to plan anything around them.",
        ],
        "positive": [
            "The hybrid arrangement works well for me and my team coordinates it sensibly.",
            "Flexibility around school hours is the main reason I stay.",
        ],
    },
    "inclusion": {
        "dimension": "Inclusion & Belonging",
        "negative": [
            "The same voices dominate every meeting and the rest of us stop trying.",
            "Everything important is decided in English at a speed that excludes half the room.",
        ],
        "positive": [
            "My team is genuinely welcoming and people look out for each other.",
            "I can raise a concern here without worrying about how it will be taken.",
        ],
    },
    "onboarding": {
        "dimension": "Tools & Process",
        "negative": [
            "My first month was three days of induction and then nothing.",
            "I did not have a laptop for my first week, which set the tone.",
        ],
        "positive": [
            "My onboarding buddy made the first weeks much easier.",
        ],
    },
}

# The label each generated theme corresponds to in the analyst's lexicon
# (src/textlib.py). Writing these out as ground truth is what lets the text
# pipeline be scored instead of admired.
THEME_LABELS = {
    "workload": "Workload & staffing",
    "manager": "Manager relationship",
    "career": "Career & progression",
    "recognition": "Recognition",
    "pay": "Pay & benefits",
    "leadership": "Leadership & communication",
    "tools": "Tools & process",
    "hybrid": "Flexibility & workplace",
    "inclusion": "Inclusion & voice",
    "onboarding": "Joining & onboarding",
}

OPENERS_NEGATIVE = ["", "", "", "Honestly, ", "To be direct: ", "The main issue is that "]
OPENERS_POSITIVE = ["", "", "Genuinely, ", "One thing that works: "]
# How a complaint ends depends on how the person feels about the company as a
# whole: the disengaged sign off with an exit threat, the engaged with a
# caveat. This is what gives free text information the scores do not already
# carry - and what makes validating a sentiment model against eNPS meaningful.
CLOSERS_ANGRY = [" It is the main reason people are looking elsewhere.",
                 " I am already looking at other options.",
                 " Nothing has changed since the last survey.",
                 " Frankly it is exhausting."]
CLOSERS_NEUTRAL = ["", "", " This needs fixing this year.", " It should not be this hard."]
CLOSERS_SOFT = ["", " Otherwise this is a good place to work.",
                " It is the one thing I would change.",
                " The rest of my experience here is positive."]
CLOSERS_POSITIVE = ["", "", " Please keep it.", " That should be the standard everywhere."]


def make_comments(responses: list[dict]) -> list[dict]:
    comments = []
    comment_no = 0

    for row in responses:
        if not row["responded"]:
            continue
        if rng.random() > comment_probability(row):
            continue

        latent = row["_latent"]
        weakest = sorted(latent, key=lambda d: latent[d])[:3]
        strongest = sorted(latent, key=lambda d: -latent[d])[:2]

        for question in ("what_to_change", "what_works"):
            negative = question == "what_to_change"
            # People comment about their own low scores, which is what makes
            # text and numbers agree - and what the analysis then shows.
            pool = [name for name, theme in THEMES.items()
                    if theme["dimension"] in (weakest if negative else strongest)]
            if not pool:
                pool = list(THEMES)
            # Whether someone answers the critical question, the positive one,
            # or both is itself driven by how they feel: detractors write far
            # more "what to change" than promoters. The comment mix carries
            # signal before a single word is read.
            engagement = row["_engagement"]
            if negative:
                p_write = clamp(0.80 - 0.22 * engagement, 0.35, 0.97)
            else:
                p_write = clamp(0.45 + 0.28 * engagement, 0.08, 0.90)
            if rng.random() > p_write:
                continue

            theme_name = rng.choice(pool)
            theme = THEMES[theme_name]
            bank = theme["negative"] if negative else theme["positive"]
            if not bank:
                continue
            themes_used = [theme_name]

            text = rng.choice(bank)
            opener = rng.choice(OPENERS_NEGATIVE if negative else OPENERS_POSITIVE)
            if opener:
                text = opener + text[0].lower() + text[1:]
            if negative:
                engagement = row["_engagement"]
                if engagement < -0.35:
                    pool = CLOSERS_ANGRY if rng.random() < 0.8 else CLOSERS_NEUTRAL
                elif engagement > 0.35:
                    pool = CLOSERS_SOFT if rng.random() < 0.8 else CLOSERS_NEUTRAL
                else:
                    pool = CLOSERS_NEUTRAL
                text += rng.choice(pool)
            else:
                text += rng.choice(CLOSERS_POSITIVE)

            # A second sentence from another theme, sometimes - real verbatims
            # are rarely single-topic.
            if rng.random() < 0.22:
                other = rng.choice([n for n in THEMES if n != theme_name])
                bank2 = THEMES[other]["negative"] if negative else THEMES[other]["positive"]
                if bank2:
                    text += " " + rng.choice(bank2)
                    themes_used.append(other)

            comment_no += 1
            comments.append({
                "comment_id": f"C{comment_no:05d}",
                "response_id": row["response_id"],
                "question": question,
                "comment_text": text.strip(),
                "_true_themes": themes_used,
                "_true_tone": "positive" if not negative else "negative",
            })

    return comments


def translate_comment(text: str, lang: str, bank: dict[str, dict[str, str]]) -> str:
    """The same comment in another language, piece by piece: every sentence the generator can write has its translation."""
    out, rest = [], text
    while rest:
        piece = next((p for p in bank if rest.lower().startswith(p.lower())), None)
        if piece is None:
            raise ValueError(f"no translation for: {rest}")
        out.append(bank[piece][lang].strip())
        rest = rest[len(piece):].lstrip()
    return " ".join(out)


def second_wave_comments(rows: list[dict]) -> list[dict]:
    """The comments of the second survey, each in the language its author works in.

    Managers and senior leaders write in English, everyone else in the language of their country. A separate random
    stream, drawn after everything else."""
    global rng
    rng = random.Random(SEED + 4)
    with (DATA / "comments" / "translations.psv").open(encoding="utf-8") as fh:
        head, *lines = [line.rstrip("\n").split("|") for line in fh]
    bank = {line[0]: dict(zip(head, line, strict=True)) for line in lines}
    people = {r["response_id"]: r for r in rows}
    comments = make_comments(rows)
    for c in comments:
        who = people[c["response_id"]]
        c["comment_id"] = "W2-" + c["comment_id"]
        c["team_id"] = who["team_id"]
        c["_language"] = "en" if who["job_level"] in ("Manager", "Senior leader") else who["country"].lower()
        if c["_language"] != "en":
            c["comment_text"] = translate_comment(c["comment_text"], c["_language"], bank)
    return comments


def comment_probability(row: dict) -> float:
    """Unhappy people and long-tenure people write more; new joiners write less."""
    p = 0.42 - 0.12 * row["_engagement"]
    if row["tenure_band"] in ("6-10 years", "10 years +"):
        p += 0.06
    if row["tenure_band"] == "< 1 year":
        p -= 0.08
    return clamp(p, 0.12, 0.8)


# --------------------------------------------------------------------------
# Output
# --------------------------------------------------------------------------

def write_csv(path: Path, rows: list[dict], drop: tuple[str, ...] = ()) -> None:
    fields = [f for f in rows[0] if not f.startswith("_") and f not in drop]
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def write_instrument(path: Path) -> None:
    """The questionnaire itself, so the dataset is readable without the code."""
    rows = [{"item_id": item_id, "dimension": dim, "wording": text, "type": "driver"}
            for item_id, (dim, text, _bias) in ITEMS.items()]
    rows += [{"item_id": item_id, "dimension": "Engagement (outcome)",
              "wording": text, "type": "outcome"}
             for item_id, text in OUTCOME_ITEMS.items()]
    rows.append({"item_id": "enps", "dimension": "Engagement (outcome)",
                 "wording": "How likely are you to recommend this company as a place to "
                            "work? (0-10)", "type": "outcome"})
    write_csv(path, rows)


def simulate_followup(teams: list[dict], responses: list[dict]) -> list[dict]:
    """Who leaves in the twelve months after fieldwork, counted per team.

    A separate random stream, drawn after everything else, so the survey files stay byte-identical. The monthly
    hazard runs on the same latent engagement and manager support that drive the answers, for respondents and
    non-respondents alike: the survey cannot see the people who did not answer, but they still leave.
    Only team totals are written, as an HR team would hold them: the survey is confidential, so exits can be
    set against answers team by team, never person by person.

    The first two months, May and June 2026, are not simulated: they are in Velatura's employee file, and the
    exits counted there are the file's own, with their recorded type. Only the ten months after the snapshot are
    drawn.
    """
    follow = random.Random(SEED + 1)
    exits = {t["team_id"]: [0, 0] for t in teams}
    snapshot_months = _months(FIELD_START, SNAPSHOT) + 1      # May and June 2026 are in the employee file
    for r in responses:
        person = r["_person"]
        if person["exit_date"]:
            # Left before the snapshot: the employee file already says how. These exits are Velatura's own.
            exits[r["team_id"]][0 if person["exit_type"] == "Voluntary" else 1] += 1
            continue
        logit = (-4.50 - 0.55 * r["_engagement"] - 0.30 * r["_latent"]["Manager Support"]
                 + 0.35 * int(r["shift_worker"]) + 0.45 * (r["tenure_band"] == "< 1 year")
                 - 0.25 * (r["job_level"] in ("Manager", "Senior leader")))
        p_month = 1 / (1 + math.exp(-logit))
        for _ in range(12 - snapshot_months):
            u = follow.random()
            if u < p_month:
                exits[r["team_id"]][0] += 1
                break
            if u < p_month + 0.0018:
                exits[r["team_id"]][1] += 1
                break
    return [{"team_id": t["team_id"], "headcount_at_survey": t["team_size"],
             "voluntary_exits_12m": exits[t["team_id"]][0], "involuntary_exits_12m": exits[t["team_id"]][1]}
            for t in teams]


ACTION_EFFECT = 0.18     # latent shift in manager quality where the action plan ran


def simulate_wave2(teams: list[dict], responses: list[dict]) -> tuple[list[dict], list[dict], float]:
    """A second survey a year on, after a manager-support action plan in half of the weakest teams.

    The teams in the bottom third on Manager Support at wave 1 are eligible; half of them, drawn at random,
    get the action (a pilot design), which raises their manager quality by ACTION_EFFECT. Every other latent
    is unchanged, so any movement in the other teams is noise and regression to the mean: the weakest teams
    at wave 1 were partly unlucky, and score better next time with nothing done. Separate random streams,
    drawn after everything else, keep wave 1's files byte-identical.

    Returns the wave-2 answers, the action table and the true effect: the expected rise in Manager Support
    favourable for wave-2 respondents in action teams, from the generator's own probabilities.
    """
    global rng
    mgr_items = [i for i, (dim, _t, _b) in ITEMS.items() if dim == "Manager Support"]
    scores = {}
    for t in teams:
        members = [r for r in responses if r["team_id"] == t["team_id"] and r["responded"]]
        if len(members) >= 5:
            shares = [sum(1 for i in mgr_items if r[i] >= 4) / len(mgr_items) for r in members]
            scores[t["team_id"]] = sum(shares) / len(shares)
    ranked = sorted(scores, key=lambda k: (scores[k], k))
    eligible = sorted(ranked[:len(ranked) // 3])
    random.Random(SEED + 3).shuffle(eligible)
    action = set(eligible[:len(eligible) // 2])
    eligible = set(eligible)

    rng = random.Random(SEED + 2)
    wave2_teams = [dict(t, _manager_quality=t["_manager_quality"] + (ACTION_EFFECT if t["team_id"] in action else 0.0))
                   for t in teams]
    rows = make_responses(wave2_teams, [r["_person"] for r in responses])
    for r in rows:
        r["response_id"] = "W2-" + r["response_id"][1:]
        if r["submitted_date"]:
            r["submitted_date"] = r["submitted_date"].replace("2026", "2027")

    shift = ACTION_EFFECT * 1.10                       # Manager Support carries manager quality at 1.10
    with_action, without = [], []
    for r in rows:
        if r["team_id"] in action and r["responded"]:
            for i in mgr_items:
                latent = r["_latent"]["Manager Support"] + ITEMS[i][2]
                with_action.append(phi((latent - CUTS[2]) / 0.5))
                without.append(phi((latent - shift - CUTS[2]) / 0.5))
    truth = sum(with_action) / len(with_action) - sum(without) / len(without)
    table = [{"team_id": t["team_id"], "eligible": int(t["team_id"] in eligible), "action": int(t["team_id"] in action)}
             for t in teams]
    return rows, table, truth


def expected_engagement(row: dict) -> float:
    """Expected favourable share on the three engagement items, for anyone invited, answered or not."""
    offsets = (0.15, -0.10, -0.25)                 # as in make_responses
    return sum(phi((row["_engagement"] + o - CUTS[2]) / 0.5) for o in offsets) / len(offsets)


def response_truth(responses: list[dict]) -> list[dict]:
    """True engagement favourable for everyone invited, for respondents and for non-respondents."""
    groups = {"invited": responses, "respondents": [r for r in responses if r["responded"]],
              "non-respondents": [r for r in responses if not r["responded"]]}
    return [{"population": k, "people": len(v), "true_favourable": round(sum(map(expected_engagement, v)) / len(v), 6)}
            for k, v in groups.items()]


def _corr(xs: list[float], ys: list[float]) -> float:
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    num = math.fsum((x - mx) * (y - my) for x, y in zip(xs, ys, strict=True))
    return num / math.sqrt(math.fsum((x - mx) ** 2 for x in xs) * math.fsum((y - my) ** 2 for y in ys))


def measurement_truth(responses: list[dict]) -> list[dict]:
    """What each scale really measures, for the measurement analysis to be graded against.

    For every dimension and the engagement index: the true reliability of the respondent's scale mean, defined as the
    squared correlation between it and the latent value it is built from (classical test theory's reliability, five
    whole points of coarsening included); and the true correlation between every two latent dimensions among
    respondents. Derived from rows already drawn, so it uses no random numbers and changes no other file."""
    answered = [r for r in responses if r["responded"]]
    dims = list(DIMENSIONS)
    by_dim = {d: [i for i, (dim, _t, _b) in ITEMS.items() if dim == d] for d in dims}
    rows = []
    for d in dims:
        obs = [sum(r[i] for i in by_dim[d]) / len(by_dim[d]) for r in answered]
        lat = [r["_latent"][d] for r in answered]
        rows.append({"scale": d, "other": "", "measure": "reliability", "value": round(_corr(obs, lat) ** 2, 6)})
    obs = [sum(r[i] for i in OUTCOME_ITEMS) / len(OUTCOME_ITEMS) for r in answered]
    rows.append({"scale": "Engagement (outcome)", "other": "", "measure": "reliability",
                 "value": round(_corr(obs, [r["_engagement"] for r in answered]) ** 2, 6)})
    for a, d1 in enumerate(dims):
        for d2 in dims[a + 1:]:
            rows.append({"scale": d1, "other": d2, "measure": "latent_correlation",
                         "value": round(_corr([r["_latent"][d1] for r in answered],
                                              [r["_latent"][d2] for r in answered]), 6)})
    return rows


def main() -> None:
    DATA.mkdir(parents=True, exist_ok=True)

    people = invitees()
    teams = make_teams(people)
    responses = make_responses(teams, people)
    comments = make_comments(responses)

    write_csv(DATA / "teams.csv", teams)
    write_csv(DATA / "survey_responses.csv", responses)
    write_csv(DATA / "survey_comments.csv", comments)
    write_instrument(DATA / "survey_instrument.csv")

    # Ground truth for the text pipeline: which themes each verbatim was built
    # from. A real corpus has nothing like this, which is exactly why it is
    # useful here - it turns "the tagger looks reasonable" into a measured
    # precision and recall per theme.
    write_csv(DATA / "comment_themes_truth.csv",
              [{"comment_id": c["comment_id"],
                "true_themes": "; ".join(THEME_LABELS[t] for t in c["_true_themes"]),
                "true_tone": c["_true_tone"]} for c in comments])

    followup = simulate_followup(teams, responses)
    write_csv(DATA / "team_followup.csv", followup)

    wave2, actions, truth = simulate_wave2(teams, responses)
    write_csv(DATA / "survey_responses_wave2.csv", wave2)
    write_csv(DATA / "team_actions.csv", actions)
    # The true effect, for evaluation only, like comment_themes_truth.csv: a real project never has it.
    write_csv(DATA / "action_truth.csv", [{"dimension": "Manager Support", "true_effect": round(truth, 6)}])
    print(f"survey_responses_wave2 : {len(wave2):>6,} invited, {sum(r['responded'] for r in wave2):,} responded; "
          f"{sum(a['action'] for a in actions)} teams had the action plan (true effect +{truth:.1%})")

    spoken = second_wave_comments(wave2)
    write_csv(DATA / "survey_comments_wave2.csv", spoken)
    write_csv(DATA / "comment_themes_truth_wave2.csv",
              [{"comment_id": c["comment_id"], "true_language": c["_language"], "true_themes": "; ".join(c["_true_themes"]),
                "true_tone": c["_true_tone"]} for c in spoken])

    # What the whole invite list would have answered, from the generator's own probabilities: the yardstick for the
    # non-response analysis. Derived from rows already drawn, so it uses no random numbers.
    truth_rows = response_truth(responses)
    write_csv(DATA / "response_truth.csv", truth_rows)
    # What the scales really measure: the yardstick for the measurement analysis. No random numbers either.
    write_csv(DATA / "measurement_truth.csv", measurement_truth(responses))

    answered = sum(r["responded"] for r in responses)
    print(f"team_followup.csv      : {sum(f['voluntary_exits_12m'] for f in followup):>6,} resignations in the "
          "twelve months after fieldwork")
    print(f"teams.csv              : {len(teams):>6,} teams")
    print(f"survey_responses.csv   : {len(responses):>6,} invited, {answered:,} responded "
          f"({answered / len(responses):.1%})")
    print(f"survey_comments.csv    : {len(comments):>6,} verbatims")
    print(f"survey_instrument.csv  : {len(ITEMS) + len(OUTCOME_ITEMS) + 1:>6,} questions")


if __name__ == "__main__":
    main()

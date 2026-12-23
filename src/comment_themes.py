"""
Themes and tone of open comments in five languages, the reference for web/comments.js.

The same idea as textlib.py, made to travel: word lists anyone can read, no model. The language of each comment is told
by its function words, then that language's lists say which themes it touches and in what tone. A comment can carry
several themes or none.

Neither set the lists are checked on is independent of them: the comments of examples.psv and the word lists have the
same author, who had the first in view when writing the second, and the example company's comments come from a bank of
fifty sentences. The scores show that the lists do what they say, not how they would do on another company's comments.

Nothing is inferred about a person: a theme raised by fewer than five people is not reported.

    python3 src/comment_themes.py    checks the lists on two sets of labelled comments
"""

from __future__ import annotations

import csv
import json
import re
import unicodedata
from collections import Counter
from functools import lru_cache

from surveylib import DATA, ROOT

THEMES = ["workload", "manager", "career", "recognition", "pay", "leadership", "tools", "hybrid", "inclusion",
          "onboarding"]
NEGATION_WINDOW = 3
BARE_NEGATION_WEIGHT = 0.5
TONE_CUT = 0.2


@lru_cache(maxsize=1)
def lexicon() -> dict:
    return json.loads((ROOT / "web" / "lexicon.json").read_text(encoding="utf-8"))


def plain(text: str) -> str:
    """Lower case, no accents, words separated by single spaces: the form both sides are compared in."""
    text = text.lower().replace("ł", "l").replace("ß", "ss")
    text = "".join(c for c in unicodedata.normalize("NFD", text) if not unicodedata.combining(c))
    return " ".join(re.findall(r"[a-z0-9]+", text))


def language(text: str, fallback: str | None = None) -> str | None:
    """The language whose function words appear most often; the fallback when none does or two tie."""
    words = Counter(plain(text).split())
    score = {lang: sum(words[w.strip()] for w in lists["function"]) for lang, lists in lexicon().items()}
    best = max(score.values(), default=0)
    top = [lang for lang, n in score.items() if n == best]
    return top[0] if best and len(top) == 1 else fallback


def themes(text: str, lang: str | None) -> list[str]:
    padded = f" {plain(text)} "
    lists = [lexicon()[lang]] if lang else list(lexicon().values())
    return [t for t in THEMES if any(e in padded for words in lists for e in words["themes"][t])]


def tone(text: str, lang: str | None) -> str:
    """Positive, negative or mixed, from the balance of tone words; a negator turns the word that follows it."""
    if not lang:
        return "mixed"
    words, tokens = lexicon()[lang], plain(text).split()
    marks: dict[int, int] = {}
    for polarity, name in ((1, "positive"), (-1, "negative")):
        for i in range(len(tokens)):
            tail = " " + " ".join(tokens[i:i + 4]) + " "
            if i not in marks and any(tail.startswith(e) for e in words[name]):
                marks[i] = polarity
    negators = {i for i, t in enumerate(tokens) if any(f" {t} ".startswith(e) for e in words["negators"])}
    plus = minus = 0.0
    used: set[int] = set()
    for i, polarity in marks.items():
        near = [j for j in range(max(0, i - NEGATION_WINDOW), i) if j in negators]
        used.update(near)
        if near:
            polarity = -polarity
        plus, minus = (plus + 1, minus) if polarity > 0 else (plus, minus + 1)
    minus += BARE_NEGATION_WEIGHT * len(negators - used - set(marks))
    score = (plus - minus) / (plus + minus) if plus + minus else 0.0
    return "positive" if score > TONE_CUT else "negative" if score < -TONE_CUT else "mixed"


def read_comments(texts: list[str]) -> list[dict]:
    """Language, themes and tone of each comment. One too short to place takes the most common language of the rest."""
    langs = [language(t) for t in texts]
    known = Counter(x for x in langs if x)
    usual = min(known, key=lambda k: (-known[k], k)) if known else None
    langs = [x or usual for x in langs]
    return [{"language": x, "themes": themes(t, x), "tone": tone(t, x)} for t, x in zip(texts, langs, strict=True)]


# ------------------------------------------------------------------ grading

def grade(rows: list[dict]) -> dict:
    """rows: text, themes (set), tone, language. Precision, recall and F1 over all theme labels, and the tone."""
    found = read_comments([r["text"] for r in rows])
    tp = sum(len(r["themes"] & set(f["themes"])) for r, f in zip(rows, found, strict=True))
    said = sum(len(f["themes"]) for f in found)
    true = sum(len(r["themes"]) for r in rows)
    p, r_ = tp / said if said else 0.0, tp / true if true else 0.0
    clear = [(r["tone"], f["tone"]) for r, f in zip(rows, found, strict=True) if f["tone"] != "mixed"]
    return {"comments": len(rows), "precision": p, "recall": r_, "f1": 2 * p * r_ / (p + r_) if p + r_ else 0.0,
            "language": sum(f["language"] == r["language"] for r, f in zip(rows, found, strict=True)) / len(rows),
            "tone_called": len(clear) / len(rows),
            "tone_right": sum(a == b for a, b in clear) / len(clear) if clear else 0.0,
            "tone_opposite": sum(a != b for a, b in clear) / len(rows)}


def written() -> list[dict]:
    lines = (DATA / "comments" / "examples.psv").read_text(encoding="utf-8").splitlines()[1:]
    out = []
    for line in lines:
        lang, labels, mood, text = line.split("|", 3)
        out.append({"language": lang, "themes": set(labels.split(", ")) - {"none"}, "tone": mood, "text": text})
    return out


def example() -> list[dict]:
    with (DATA / "survey_comments_wave2.csv").open(encoding="utf-8", newline="") as fh:
        texts = {r["comment_id"]: r["comment_text"] for r in csv.DictReader(fh)}
    with (DATA / "comment_themes_truth_wave2.csv").open(encoding="utf-8", newline="") as fh:
        return [{"language": r["true_language"], "themes": set(r["true_themes"].split("; ")), "tone": r["true_tone"],
                 "text": texts[r["comment_id"]]} for r in csv.DictReader(fh)]


def table(rows: list[dict]) -> dict[str, dict]:
    langs = sorted({r["language"] for r in rows})
    return {**{x: grade([r for r in rows if r["language"] == x]) for x in langs}, "all": grade(rows)}


def write_vectors() -> int:
    """Every labelled comment as read here, for the page to be checked against. The example's texts repeat a small bank,
    so each is kept once."""
    sets = []
    for texts in ([r["text"] for r in written()], sorted({r["text"] for r in example()}), ["42", "", "OK", "Mensa"]):
        sets.append({"texts": texts, "read": [[f["language"], f["themes"], f["tone"]] for f in read_comments(texts)]})
    path = ROOT / "tests" / "fixtures" / "comment_vectors.json"
    path.write_text(json.dumps({"sets": sets}, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    return sum(len(s["texts"]) for s in sets)


if __name__ == "__main__":
    print(f"     tests/fixtures/comment_vectors.json ({write_vectors()} comments)")
    for name, rows in (("written", written()), ("example", example())):
        for lang, g in table(rows).items():
            print(f"{name:9} {lang:4} n={g['comments']:5}  F1 {g['f1']:.2f} (precision {g['precision']:.2f}, recall "
                  f"{g['recall']:.2f})  language {g['language']:.0%}  tone called {g['tone_called']:.0%}, right "
                  f"{g['tone_right']:.0%}")

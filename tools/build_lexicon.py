"""Compile the word lists of data/comments/lexicon.txt into web/lexicon.json, the one file Python and the page read.

An entry is a word or a "quoted phrase"; a star at the end matches any ending (salar* finds salary and salaries), a
star at the start any beginning (*gehalt* finds Grundgehalt). Accents are dropped here as they are in the comments.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from comment_themes import plain  # noqa: E402


def compile_lexicon(text: str) -> dict:
    out: dict[str, dict] = {}
    lang = ""
    for line in text.splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        if line.startswith("@"):
            lang = line[1:].strip()
            out[lang] = {"themes": {}}
            continue
        name, entries = line.split(":", 1)
        words = sorted({entry(q or w) for q, w in re.findall(r'"([^"]+)"|(\S+)', entries)})
        if name in ("function", "positive", "negative", "negators"):
            out[lang][name] = words
        else:
            out[lang]["themes"][name] = words
    return out


def entry(word: str) -> str:
    start, end = word.startswith("*"), word.endswith("*")
    return ("" if start else " ") + plain(word.strip("*")) + ("" if end else " ")


if __name__ == "__main__":
    lexicon = compile_lexicon((ROOT / "data" / "comments" / "lexicon.txt").read_text(encoding="utf-8"))
    (ROOT / "web" / "lexicon.json").write_text(
        json.dumps(lexicon, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"     web/lexicon.json ({', '.join(lexicon)})")

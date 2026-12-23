"""The comments in five languages: accuracy against the labels, and the rules of the word lists."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

import comment_themes as T  # noqa: E402
from build_lexicon import compile_lexicon  # noqa: E402


class Accuracy(unittest.TestCase):
    def test_both_labelled_sets(self):
        for rows, floor in ((T.written(), 0.90), (T.example(), 0.88)):
            g = T.table(rows)
            self.assertEqual(set(g), {"de", "en", "es", "it", "pl", "all"})
            self.assertGreater(g["all"]["f1"], floor)
            for name in ("de", "en", "es", "it", "pl"):
                self.assertGreater(g[name]["f1"], floor - 0.08, name)
            self.assertGreater(g["all"]["tone_right"], 0.85)


class Reading(unittest.TestCase):
    def read(self, text):
        return T.read_comments([text])[0]

    def test_negation_turns_the_tone(self):
        self.assertEqual(self.read("Il mio responsabile non è disponibile e non mi ascolta")["themes"], ["manager"])
        self.assertNotEqual(self.read("My manager is not supportive")["tone"], "positive")

    def test_empty_or_unknown_text_is_not_guessed(self):
        for text in ("", "42", "…"):
            r = self.read(text)
            self.assertEqual((r["language"], r["themes"], r["tone"]), (None, [], "mixed"))

    def test_the_page_reads_the_committed_lists(self):
        source = (ROOT / "data" / "comments" / "lexicon.txt").read_text(encoding="utf-8")
        self.assertEqual(compile_lexicon(source), json.loads((ROOT / "web" / "lexicon.json").read_text(encoding="utf-8")))


if __name__ == "__main__":
    unittest.main()

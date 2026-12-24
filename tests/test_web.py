"""The page in web/: every text in both languages, a complete offline copy, and nothing loaded from or sent to outside."""
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"
sys.path.insert(0, str(ROOT / "tools"))

import build_site  # noqa: E402

WORDS = (WEB / "text.js").read_text(encoding="utf-8")
PAGE = (WEB / "index.html").read_text(encoding="utf-8")


def dictionary(lang):
    body = WORDS.split(f"\n  {lang}: {{", 1)[1].split("\n  },", 1)[0]
    return dict(re.findall(r'(?:^|[\s,{])(\w+): "((?:[^"\\]|\\.)*)"', body))


class Texts(unittest.TestCase):
    def test_the_two_languages_have_the_same_keys_and_figures(self):
        en, it = dictionary("en"), dictionary("it")
        self.assertGreater(len(en), 250)
        self.assertEqual(set(en), set(it))
        for k in en:
            self.assertEqual(set(re.findall(r"\{\w+\}", en[k])), set(re.findall(r"\{\w+\}", it[k])), k)

    def test_every_key_used_exists(self):
        en = dictionary("en")
        used = set(re.findall(r'data-i18n="(\w+)"', PAGE)) | {k for a in re.findall(r'data-i18n-attr="([^"]+)"', PAGE) for k in re.findall(r":(\w+)", a)}
        for p in [WEB / "app.js", *(WEB / "ws").glob("*.js")]:
            used |= set(re.findall(r'\bt\("(\w+)"', p.read_text(encoding="utf-8")))
        self.assertEqual(sorted(used - set(en)), [])


class Site(unittest.TestCase):
    def test_the_offline_copy_holds_every_file(self):
        listed = set(re.findall(r'"([\w./-]+\.\w+)"', (WEB / "sw.js").read_text(encoding="utf-8")))
        with tempfile.TemporaryDirectory() as d:
            build_site.build(Path(d) / "site")
            tool = Path(d) / "site" / "tool"
            files = {p.relative_to(tool).as_posix() for p in tool.rglob("*.*") if p.is_file() and p.suffix not in (".txt", ".md")}
        self.assertEqual(sorted(files - {"sw.js"} - listed), [])
        self.assertEqual(sorted(listed - files), [])

    def test_the_staff_list_cannot_be_opened_from_here(self):
        self.assertEqual([p.name for p in (WEB / "shelf").iterdir()], ["peek.js"])
        text = (WEB / "shelf" / "peek.js").read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"decrypt|deriveKey|crypto", text))
        imports = re.findall(r'import \{([^}]*)\} from "\./shelf/', (WEB / "app.js").read_text(encoding="utf-8"))
        self.assertEqual(imports, [" onChange, peek "])

    def test_nothing_comes_from_or_goes_outside(self):
        self.assertIsNone(re.search(r'(src|href)="https?://(?!github\.com/D0M3N1C0X/)', PAGE))
        self.assertIn("connect-src 'self'", PAGE)
        for js in WEB.rglob("*.js"):
            text = js.read_text(encoding="utf-8")
            self.assertIsNone(re.search(r"fetch\(\s*[\"'`]https?:|sendBeacon|XMLHttpRequest|WebSocket", text), js.name)


if __name__ == "__main__":
    unittest.main()

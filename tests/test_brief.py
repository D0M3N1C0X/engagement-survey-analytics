"""The one-page brief is current, one page, and carries the read-out's figures. Run after python3 src/run_all.py."""
import hashlib
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DELIV = ROOT / "deliverables"
REPORT = (ROOT / "reports" / "survey_report.md").read_text(encoding="utf-8")


class Brief(unittest.TestCase):
    def test_pdf_was_rendered_from_the_current_brief(self):
        recorded = (DELIV / "brief.pdf.sha256").read_text().split()[0]
        self.assertEqual(recorded, hashlib.sha256((DELIV / "brief.html").read_bytes()).hexdigest(),
                         "deliverables/brief.html changed: run python tools/render_brief.py")

    def test_pdf_is_one_page(self):
        pdf = (DELIV / "brief.pdf").read_bytes()
        self.assertEqual(len(re.findall(rb"/Type\s*/Page(?!s)", pdf)), 1)

    def test_figures_match_the_read_out(self):
        page = (DELIV / "brief.html").read_text(encoding="utf-8")
        for figure in ("72.4%", "16.8%", "7.3%", "+14.0 points", "52.7%"):
            self.assertIn(figure, page)
            self.assertIn(figure.replace(" points", ""), REPORT)


if __name__ == "__main__":
    unittest.main()

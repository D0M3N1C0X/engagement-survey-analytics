"""
Render deliverables/brief.html to deliverables/brief.pdf (A4), and refuse if it runs past one page.

Run locally after the pipeline; CI does not install a browser. The PDF is committed with brief.pdf.sha256, the
SHA-256 of the HTML it was rendered from, so tests/test_brief.py fails if the brief changes and the PDF is not
re-rendered.

    python tools/render_brief.py        # needs playwright and a Chromium
    CHROMIUM=/path/to/chrome python tools/render_brief.py   # a browser Playwright did not install
"""
import hashlib
import os
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
HTML = ROOT / "deliverables" / "brief.html"
PDF = ROOT / "deliverables" / "brief.pdf"


def pages(pdf: bytes) -> int:
    return len(re.findall(rb"/Type\s*/Page(?!s)", pdf))


def main() -> None:
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get("CHROMIUM") or None)
        page = b.new_page()
        page.goto(HTML.as_uri())
        pdf = page.pdf(prefer_css_page_size=True, print_background=True)
        b.close()
    n = pages(pdf)
    if n != 1:
        sys.exit(f"brief.pdf would run to {n} pages; shorten deliverables/brief.html")
    PDF.write_bytes(pdf)
    PDF.with_suffix(".pdf.sha256").write_text(hashlib.sha256(HTML.read_bytes()).hexdigest() + "  brief.html\n")
    print(f"{PDF.relative_to(ROOT)}: 1 page, {len(pdf):,} bytes")


if __name__ == "__main__":
    main()

"""Builds the published site in site/: the dashboard, the report, the brief and the browser tool with its sample files.

    python3 tools/build_site.py [folder]

The page publishes from it, and the browser tests run against it, so what is tested is what goes online.
"""
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SAMPLES = {
    "sample_survey_responses.csv": "survey_responses.csv",
    "sample_survey_responses_wave2.csv": "survey_responses_wave2.csv",
    "sample_survey_instrument.csv": "survey_instrument.csv",
    "sample_survey_comments.csv": "survey_comments_wave2.csv",
    "sample_team_actions.csv": "team_actions.csv",
}


def build(site):
    if site.exists():
        shutil.rmtree(site)
    site.mkdir(parents=True)
    html = (ROOT / "dashboard.html").read_text(encoding="utf-8")
    if html.count("<head>") != 1:
        raise SystemExit("dashboard.html: expected one <head> tag")
    meta = (ROOT / "site-assets" / "og-meta.html").read_text(encoding="utf-8")
    (site / "index.html").write_text(html.replace("<head>", "<head>\n" + meta, 1), encoding="utf-8")
    shutil.copy(ROOT / "site-assets" / "og.png", site / "og.png")
    for name in ("brief.pdf", "brief.html"):
        shutil.copy(ROOT / "deliverables" / name, site / name)
    shutil.copytree(ROOT / "reports", site / "reports")
    shutil.copytree(ROOT / "web", site / "tool")
    for name, source in SAMPLES.items():
        shutil.copy(ROOT / "data" / source, site / "tool" / name)


if __name__ == "__main__":
    target = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "site"
    if target != ROOT / "site" and target.exists():
        raise SystemExit(f"{target} exists: choose a new folder")
    subprocess.run([sys.executable, str(ROOT / "src" / "build_dashboard.py")], check=True)
    build(target)
    print(f"Site in {target}")

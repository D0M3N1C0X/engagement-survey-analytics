"""
Build the real-survey snapshot used by section 7 of the read-out: the UK Civil Service People Survey, 2009-2024.

    git clone --depth 1 https://github.com/mattkerlogue/csps-data /tmp/csps-data
    python3 src/fetch_csps.py /tmp/csps-data

The Cabinet Office publishes each year's results by organisation, in a different file and layout every year. The
clone holds those original files and a harmonised table made from them. This script takes the harmonised table,
keeps the measures the read-out uses, drops rows that repeat other rows, and checks every organisation it keeps
against the government's own file for that year. It is run by hand: the pipeline reads the committed snapshot and
never touches the network.
"""

from __future__ import annotations

import csv
import hashlib
import io
import re
import subprocess
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree

OUT = Path(__file__).resolve().parent.parent / "data" / "public" / "csps"

THEMES = ["my_work", "objectives_purpose", "my_manager", "my_team", "learning_development", "inclusion_treatment",
          "resources_workload", "pay_benefits", "leadership_change"]
MEASURES = {"000.engagement_index": "engagement", **{f"000.{t}": t for t in THEMES},
            "meta.response_rate": "response_rate", "int.leave_asap": "leave_asap", "int.leave_next_12m": "leave_12m"}

# Not organisations: the benchmark (the median) and the mean of all staff, and the totals of groups whose members
# are also listed one by one.
AGGREGATES = {"CSBNCH", "CSMEAN", "HOFGRP", "JSTGRP", "CMTGRP", "STATGP"}

NS = {"t": "urn:oasis:names:tc:opendocument:xmlns:table:1.0", "o": "urn:oasis:names:tc:opendocument:xmlns:office:1.0"}


def ods_rows(path: Path):
    """Every row of every sheet of an .ods file, as strings. Standard library only."""
    root = ElementTree.fromstring(zipfile.ZipFile(path).read("content.xml"))
    for row in root.iterfind(".//t:table-row", NS):
        cells: list[str] = []
        for cell in row:
            if not cell.tag.endswith("table-cell"):
                continue
            value = cell.get(f"{{{NS['o']}}}value") or "".join(cell.itertext())
            repeat = int(cell.get(f"{{{NS['t']}}}number-columns-repeated", 1))
            cells += [value] * min(repeat, 300)
        yield cells


def number(text: str) -> float | None:
    try:
        return float(text.strip().rstrip("%"))
    except ValueError:
        return None


def close(a: float, b: float) -> bool:
    """Equal as published, whether the file holds 63, 0.63 or 63.217."""
    return abs(a - b) < 0.0051 or abs(a - b * 100) < 0.0051 or abs(a - round(b * 100)) < 1e-9 or abs(a - round(b)) < 1e-9


def official(clone: Path, year: int) -> list[Path]:
    """The government's results-by-organisation file for a year (from 2021 a sheet of the benchmark workbook)."""
    found = [p for p in sorted((clone / "raw-data" / str(year)).iterdir())
             if re.search(r"organisation|all_org", p.name, re.I) and p.suffix == ".csv"]
    return found or [p for p in sorted((clone / "raw-data" / str(year)).glob("*.ods"))
                     if re.search(r"organisation|benchmark", p.name, re.I)]


def check(clone: Path, year: int, rows: list[dict]) -> tuple[int, str]:
    """How many of the year's rows agree with the official file: the nine theme scores side by side in one row, and
    every other measure kept for that year in a row of the same organisation (some years use several sheets)."""
    windows: list[tuple[list[float], tuple]] = []
    values_of: dict[tuple, list[float]] = {}
    files = official(clone, year)
    for path in files:
        if path.suffix == ".csv":
            raw = path.read_bytes()
            try:
                text = raw.decode("utf-8-sig")
            except UnicodeDecodeError:
                text = raw.decode("cp1252")
            lines = csv.reader(io.StringIO(text, newline=""))
        else:
            lines = ods_rows(path)
        for line in lines:
            values = [number(c) for c in line]
            unit = tuple(line[:3])
            values_of.setdefault(unit, []).extend(v for v in values if v is not None)
            for i in range(min(len(values), 20) - len(THEMES) + 1):
                window = values[i:i + len(THEMES)]
                if None not in window:
                    windows.append((window, unit))
    ok = 0
    for r in rows:
        themes = [float(r[t]) for t in THEMES]
        others = [float(r[c]) for c in ("engagement", "response_rate", "leave_asap", "leave_12m") if r.get(c)]
        ok += any(all(close(a, b) for a, b in zip(themes, w, strict=True))
                  and all(any(close(o, b) for b in values_of[unit]) for o in others) for w, unit in windows)
    return ok, "; ".join(p.name for p in files)


def main(clone: Path) -> None:
    source, = (clone / "data" / "02-organisations").glob("csps_organisations_2009-2024_*.csv")
    commit = subprocess.run(["git", "-C", str(clone), "rev-parse", "HEAD"], check=True, capture_output=True,
                            text=True).stdout.strip()
    table: dict[tuple[int, str], dict] = {}
    with source.open(encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh):
            column = MEASURES.get(r["uid_qm_txt"])
            if column and r["uid_org_txt"] not in AGGREGATES:
                table.setdefault((int(r["year"]), r["uid_org_txt"]), {})[column] = f"{float(r['value']):.3f}".rstrip("0").rstrip(".")

    names: dict[tuple[int, str], str] = {}
    with (clone / "proc" / "02-organisations_ref" / "02_02-org_history.csv").open(encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh):
            for year in range(int(r["year_from"]), int(r["year_to"]) + 1):
                names.setdefault((year, r["uid_org_txt"]), r["organisation"])

    OUT.mkdir(parents=True, exist_ok=True)
    columns = ["year", "org", "organisation", *MEASURES.values()]
    target = OUT / "organisations.csv"
    rows = [{"year": y, "org": o, "organisation": names.get((y, o), o), **v} for (y, o), v in sorted(table.items())]
    with target.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, columns, lineterminator="\n", restval="")
        writer.writeheader()
        writer.writerows(rows)

    report = []
    for year in sorted({r["year"] for r in rows}):
        mine = [r for r in rows if r["year"] == year]
        ok, files = check(clone, year, mine)
        print(f"{year}: {ok} of {len(mine)} organisations match {files}")
        report.append([year, len(mine), ok, files])
    with (OUT / "CHECKED.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["year", "organisations", "match_official_file", "official_file"])
        writer.writerows(report)
    print(f"commit {commit}\n{target.name} sha256 {hashlib.sha256(target.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))

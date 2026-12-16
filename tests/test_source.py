"""The invite list is Velatura's: the source files are byte-identical to hr-people-analytics' and agree with it."""

import csv
import hashlib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "data" / "source"

# From hr-people-analytics data/org/manifest.json. A change there is a change of company: copy the files again
# and update these, in the same commit.
MANIFEST = {
    "employees.csv": "372723241e92aa3d233c9298f8a0d2e713e72ff8f0c989e24a7bf743fc7da79c",
    "teams.csv": "0052e929535c60cbc739b45acbfb994a83ec1937a65325c304e43e769534000a",
    "assignments.csv": "8a4a9ac9ff86109e13bbe59d56685e3344569d75f83d94c52017809dc80d36f7",
}


class SourceFiles(unittest.TestCase):
    def test_copies_match_the_manifest(self):
        for name, digest in MANIFEST.items():
            self.assertEqual(hashlib.sha256((SOURCE / name).read_bytes()).hexdigest(), digest, name)

    def test_invitees_are_the_people_in_post_on_the_first_day(self):
        with (SOURCE / "employees.csv").open(encoding="utf-8") as fh:
            staff = list(csv.DictReader(fh))
        in_post = sum(1 for p in staff if p["hire_date"] <= "2026-05-04"
                      and (not p["exit_date"] or p["exit_date"] > "2026-05-04"))
        with (ROOT / "data" / "survey_responses.csv").open(encoding="utf-8") as fh:
            invited = sum(1 for _ in csv.DictReader(fh))
        self.assertEqual(invited, in_post)

    def test_teams_are_the_org_chart_teams(self):
        with (SOURCE / "teams.csv").open(encoding="utf-8") as fh:
            chart = {t["team_id"]: t["lead_id"] for t in csv.DictReader(fh)}
        with (ROOT / "data" / "teams.csv").open(encoding="utf-8") as fh:
            survey = {t["team_id"]: t["manager_id"] for t in csv.DictReader(fh)}
        self.assertTrue(set(survey) <= set(chart))
        self.assertTrue(all(chart[k] == v for k, v in survey.items()))


if __name__ == "__main__":
    unittest.main()

import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from xml.dom import minidom

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import build_dashboard as bd  # noqa: E402

NOW = datetime(2026, 12, 3, 12, 0, tzinfo=timezone.utc)
REPORT = """# Restore test report – 2026-11-30

**Result: PASS**

| Item | Value |
|---|---|
| RPO (age of newest recovery point) | 412 min (target 1440 min) |
| RTO (restore duration) | 38 min (target 120 min) |
"""


class DashboardTests(unittest.TestCase):
    def test_parses_restore_report(self):
        r = bd.parse_restore_report(REPORT, "restore-test-2026-11-30.md")
        self.assertEqual(r, {"date": "2026-11-30", "result": "PASS", "rto_min": 38, "rpo_min": 412})

    def test_age_wording(self):
        self.assertEqual(bd.ago(NOW, NOW), "today")
        self.assertEqual(bd.ago(NOW - timedelta(days=1), NOW), "1 day ago")
        self.assertEqual(bd.ago(None, NOW), "no commits")

    def test_render_is_valid_svg_with_no_published_projects(self):
        data = {"generated": NOW, "public_repos": 1, "weekly_commits": [0] * bd.WEEKS,
                "prs_merged_90d": 0, "dr": None,
                "projects": []}
        for theme in bd.THEMES:
            svg = bd.render(data, theme)
            minidom.parseString(svg)
            self.assertIn("Projects appear here once their pipelines pass.", svg)
            self.assertIn("first drill pending", svg)
            self.assertIn("first project in build", svg)

    def test_pipeline_tile_counts_green_repos(self):
        data = {"generated": NOW, "public_repos": 3, "weekly_commits": [1] * bd.WEEKS,
                "prs_merged_90d": 2, "dr": None,
                "projects": [{"name": "a", "exists": True, "ci": "success", "last_commit": NOW, "release": None},
                             {"name": "b", "exists": True, "ci": "failure", "last_commit": NOW, "release": "v1.0.0"}]}
        self.assertIn(">1/2<", bd.render(data, "dark"))


if __name__ == "__main__":
    unittest.main()

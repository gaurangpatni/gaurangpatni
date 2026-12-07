import sys
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from xml.dom import minidom

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import build_dashboard as bd  # noqa: E402
from themes import PALETTES  # noqa: E402

NOW = datetime(2026, 12, 3, 12, 0, tzinfo=timezone.utc)
REPORT = """# Restore test report – 2026-11-30

**Result: PASS**

| Item | Value |
|---|---|
| RPO (age of newest recovery point) | 412 min (target 1440 min) |
| RTO (restore duration) | 38 min (target 120 min) |
"""


def empty(**over):
    data = {"generated": NOW, "contributions": None, "days": [], "streak": 0, "longest": 0,
            "prs_merged_90d": 0, "dr": None, "projects": []}
    data.update(over)
    return data


class DashboardTests(unittest.TestCase):
    def test_parses_restore_report(self):
        r = bd.parse_restore_report(REPORT, "restore-test-2026-11-30.md")
        self.assertEqual(r, {"date": "2026-11-30", "result": "PASS", "rto_min": 38, "rpo_min": 412})

    def test_age_wording(self):
        self.assertEqual(bd.ago(NOW, NOW), "today")
        self.assertEqual(bd.ago(NOW - timedelta(days=1), NOW), "1 day ago")
        self.assertEqual(bd.ago(None, NOW), "no commits")

    def test_streaks(self):
        today = date(2026, 12, 3)
        days = [("2026-11-28", 1), ("2026-11-29", 2), ("2026-11-30", 0), ("2026-12-01", 1), ("2026-12-02", 3), ("2026-12-03", 0)]
        self.assertEqual(bd.streaks(days, today), (2, 2))   # today empty: streak counts up to yesterday
        days[-1] = ("2026-12-03", 1)
        self.assertEqual(bd.streaks(days, today), (3, 3))

    def test_every_theme_renders_valid_svg_when_nothing_is_published(self):
        for name, palette in PALETTES.items():
            svg = bd.render(empty(), palette, name)
            minidom.parseString(svg)
            self.assertIn("Projects appear here once their pipelines pass.", svg)
            self.assertIn("first drill pending", svg)
            self.assertIn("first project in build", svg)

    def test_pipeline_tile_counts_green_repos(self):
        data = empty(projects=[{"name": "a", "ci": "success", "last_commit": NOW, "release": None},
                               {"name": "b", "ci": "failure", "last_commit": NOW, "release": "v1.0.0"}])
        self.assertIn(">1/2<", bd.render(data, PALETTES["dark"], "auto"))

    def test_heatmap_last_column_always_holds_today(self):
        for offset in range(7):
            end = date(2026, 11, 29) + timedelta(days=offset)
            start = bd.heat_start(end)
            self.assertEqual(start.weekday(), 6)  # Sunday
            self.assertTrue(start + timedelta(days=7 * (bd.HEAT_WEEKS - 1)) <= end <= start + timedelta(days=7 * bd.HEAT_WEEKS - 1))

    def test_status_comes_from_the_projects_own_workflow(self):
        self.assertEqual(bd.runs_path("u", "r", "ci.yml"), "/repos/u/r/actions/workflows/ci.yml/runs")
        self.assertEqual(bd.runs_path("u", "r", None), "/repos/u/r/actions/runs")

    def test_heat_levels(self):
        self.assertEqual(bd.heat_level(0, 10), 0)
        self.assertEqual(bd.heat_level(1, 10), 1)
        self.assertEqual(bd.heat_level(10, 10), 4)


if __name__ == "__main__":
    unittest.main()

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import build_theme_pages as tp  # noqa: E402
from themes import LABELS  # noqa: E402

README = """<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/banner-light.svg">
  <img alt="Banner" src="assets/banner-dark.svg" width="100%">
</picture>

<!-- themes:start -->
<!-- themes:end -->

</div>

<!-- dashboard:start -->
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/dashboard-dark.svg">
  <img alt="Dashboard" src="assets/dashboard-dark.svg" width="100%">
</picture>
<!-- dashboard:end -->
"""


class ThemePageTests(unittest.TestCase):
    def test_pictures_become_themed_images(self):
        page = tp.theme_page(README, "u", "nord")
        self.assertIn('<img alt="Banner" src="../assets/themes/nord/banner.svg" width="100%">', page)
        self.assertNotIn("<picture>", page)

    def test_dashboard_points_to_the_main_profile(self):
        page = tp.theme_page(README, "u", "nord")
        self.assertIn("main profile](https://github.com/u)", page)
        self.assertNotIn("dashboard-dark.svg", page)

    def test_switcher_marks_the_current_theme_only(self):
        row = tp.switcher("u", "dracula", "../")
        self.assertEqual(row.count("-active.svg"), 1)
        self.assertIn("chips/dracula-active.svg", row)
        self.assertEqual(row.count("<a href="), len(LABELS) + 1)
        self.assertIn('href="https://github.com/u"', row)

    def test_readme_switcher_marks_auto(self):
        out = tp.replace(README, tp.switcher("u", "auto", ""))
        self.assertIn('src="assets/themes/chips/auto-active.svg"', out)
        self.assertIn("blob/main/themes/rosepine.md", out)

    def test_missing_markers_are_reported(self):
        with self.assertRaises(SystemExit):
            tp.replace("no markers here", "x")


if __name__ == "__main__":
    unittest.main()

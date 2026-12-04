import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import build_theme_pages as tp  # noqa: E402

README = """<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/banner-light.svg">
  <img alt="Banner" src="assets/banner-dark.svg" width="100%">
</picture>

</div>

<!-- dashboard:start -->
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/dashboard-dark.svg">
  <img alt="Dashboard" src="assets/dashboard-dark.svg" width="100%">
</picture>
<!-- dashboard:end -->

<!-- themes:start -->
<!-- themes:end -->
"""
MAIN = "github"


class ThemePageTests(unittest.TestCase):
    def test_pictures_become_themed_images(self):
        page = tp.theme_page(README, "u", "tokyonight", MAIN)
        self.assertIn('<img alt="Banner" src="../assets/themes/tokyonight/banner.svg" width="100%">', page)
        self.assertNotIn("<picture>", page)

    def test_dashboard_points_to_the_main_profile(self):
        page = tp.theme_page(README, "u", "tokyonight", MAIN)
        self.assertIn("main profile](https://github.com/u)", page)
        self.assertNotIn("dashboard-dark.svg", page)
        self.assertIn("## Live engineering dashboard", page)

    def test_theme_page_marks_its_theme_and_links_back(self):
        page = tp.theme_page(README, "u", "tokyonight", MAIN)
        self.assertIn("chips/tokyonight-active.svg", page)
        self.assertEqual(page.count("-active.svg"), 1)
        self.assertIn('<a href="https://github.com/u"><img src="../assets/themes/chips/github.svg"', page)
        self.assertIn("you are viewing the Tokyo Night theme", page)

    def test_readme_chips_mark_the_main_theme(self):
        out = tp.replace(README, tp.gallery("u", MAIN, MAIN))
        self.assertIn('src="assets/themes/chips/github-active.svg"', out)
        self.assertIn("blob/main/themes/rosepine.md", out)
        self.assertEqual(out.count("<a href="), len(tp.LABELS))
        self.assertIn("preview this profile in other colour themes", out)

    def test_missing_markers_are_reported(self):
        with self.assertRaises(SystemExit):
            tp.replace("no markers here", "x")


if __name__ == "__main__":
    unittest.main()

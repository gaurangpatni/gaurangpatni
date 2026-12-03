import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock
from xml.dom import minidom

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import build_assets as ba  # noqa: E402
from themes import THEME_NAMES, variants  # noqa: E402

CFG = json.loads((ROOT / "profile.json").read_text(encoding="utf-8"))


class AssetTests(unittest.TestCase):
    def test_all_images_are_valid_svg_in_every_theme(self):
        for theme in ["auto", *THEME_NAMES]:
            cfg = dict(CFG, theme=theme)
            with tempfile.TemporaryDirectory() as tmp:
                written = ba.build(cfg, Path(tmp), date(2026, 12, 3))
                self.assertEqual(len(written), 16)
                for name in written:
                    minidom.parse(str(Path(tmp) / name))

    def test_quote_rotates_daily_and_is_attributed(self):
        a = ba.pick_quote(CFG, date(2026, 12, 3))
        b = ba.pick_quote(CFG, date(2026, 12, 4))
        self.assertNotEqual(a, b)
        for q in CFG["quotes"]:
            self.assertTrue(q["text"] and q["author"] and q["source"])

    def test_unknown_theme_is_refused(self):
        with self.assertRaises(SystemExit):
            variants("neon-pink")

    def test_every_stack_icon_exists(self):
        for group in CFG["stack"]:
            for name, _ in group["items"]:
                self.assertTrue(name in ba.GLYPHS or name in ba.BRANDS, name)

    def test_impact_numbers_are_consistent(self):
        for item in CFG["impact"]:
            if item["kind"] == "reduce":
                self.assertLess(item["after"], item["before"])
            else:
                self.assertLessEqual(item["value"], 100)


class PortraitTests(unittest.TestCase):
    def test_banner_has_portrait_and_stays_valid(self):
        for name in ("dark", "light"):
            svg = ba.banner(CFG, variants("auto")[name])
            minidom.parseString(svg)
            self.assertIn('class="pl"', svg)

    def test_banner_without_portrait_file(self):
        with mock.patch.object(ba, "PORTRAIT", ROOT / "missing.txt"):
            svg = ba.banner(CFG, variants("auto")["dark"])
        minidom.parseString(svg)
        self.assertNotIn('class="pl"', svg)


if __name__ == "__main__":
    unittest.main()

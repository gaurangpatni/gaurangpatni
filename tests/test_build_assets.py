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
from themes import LABELS, PALETTES, THEME_NAMES, variants  # noqa: E402

CFG = json.loads((ROOT / "profile.json").read_text(encoding="utf-8"))


class AssetTests(unittest.TestCase):
    def test_all_images_are_valid_svg_in_every_theme(self):
        for theme in ["auto", *THEME_NAMES]:
            cfg = dict(CFG, theme=theme)
            with tempfile.TemporaryDirectory() as tmp:
                written = ba.build(cfg, Path(tmp), date(2026, 12, 3), all_themes=False)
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

    def test_every_theme_gets_a_full_valid_set_and_chips(self):
        with tempfile.TemporaryDirectory() as tmp:
            written = ba.build(CFG, Path(tmp), date(2026, 12, 3))
            self.assertEqual(len(written), 16 + 2 * (len(LABELS) + 1) + 8 * len(LABELS))
            for name in written:
                minidom.parse(str(Path(tmp) / name))

    def test_every_palette_has_the_same_keys_and_a_label(self):
        keys = set(PALETTES["dark"])
        for name, palette in PALETTES.items():
            self.assertEqual(set(palette), keys, name)
            self.assertIn(palette["scheme"], ("dark", "light"))
        self.assertEqual(set(LABELS), set(PALETTES))


class PortraitTests(unittest.TestCase):
    def test_banner_has_portrait_and_stays_valid(self):
        for name in ("dark", "light"):
            svg = ba.banner(CFG, variants("auto")[name])
            minidom.parseString(svg)
            self.assertIn('class="pl"', svg)

    def test_light_themes_use_the_light_portrait(self):
        dark_rows = ba.PORTRAIT.read_text(encoding="utf-8").split("\n")[10].strip()
        light_rows = ba.PORTRAIT_LIGHT.read_text(encoding="utf-8").split("\n")[10].strip()
        self.assertNotEqual(dark_rows, light_rows)
        self.assertIn(light_rows[:20], ba.banner(CFG, PALETTES["rosepine"]))
        self.assertIn(dark_rows[:20], ba.banner(CFG, PALETTES["dracula"]))

    def test_banner_without_portrait_file(self):
        with mock.patch.object(ba, "PORTRAIT", ROOT / "missing.txt"):
            svg = ba.banner(CFG, variants("auto")["dark"])
        minidom.parseString(svg)
        self.assertNotIn('class="pl"', svg)


if __name__ == "__main__":
    unittest.main()

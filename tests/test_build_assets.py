import json
import re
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
from themes import LABELS, PALETTES, THEME_NAMES, gallery_themes, variants  # noqa: E402

CFG = json.loads((ROOT / "profile.json").read_text(encoding="utf-8"))


class AssetTests(unittest.TestCase):
    def test_all_images_are_valid_svg_in_every_theme(self):
        for theme in ["auto", *THEME_NAMES]:
            cfg = dict(CFG, theme=theme)
            with tempfile.TemporaryDirectory() as tmp:
                written = ba.build(cfg, Path(tmp), date(2026, 12, 3), all_themes=False)
                self.assertEqual(len(written), 2 * (len(ba.all_makers()) + 1))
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

    def test_every_gallery_theme_gets_a_full_valid_set(self):
        per_theme = len(ba.all_makers()) + 1
        with tempfile.TemporaryDirectory() as tmp:
            written = ba.build(CFG, Path(tmp), date(2026, 12, 3))
            self.assertEqual(len(written), 2 * per_theme + per_theme * len(gallery_themes(CFG)) + 2 * len(LABELS))
            for name in written:
                minidom.parse(str(Path(tmp) / name))

    def test_themes_dropped_from_the_gallery_are_cleaned_up(self):
        with tempfile.TemporaryDirectory() as tmp:
            stale = Path(tmp) / "themes" / "nord"
            stale.mkdir(parents=True)
            ba.build(CFG, Path(tmp), date(2026, 12, 3))
            self.assertFalse(stale.exists())
            self.assertEqual(sorted(p.name for p in (Path(tmp) / "themes").iterdir()), sorted([*gallery_themes(CFG), "chips"]))
            chips = sorted(p.name for p in (Path(tmp) / "themes" / "chips").iterdir())
            self.assertEqual(chips, sorted(f"{t}{s}.svg" for t in LABELS for s in ("", "-active")))

    def test_every_palette_has_the_same_keys_and_labels_are_known(self):
        keys = set(PALETTES["dark"])
        for name, palette in PALETTES.items():
            self.assertEqual(set(palette), keys, name)
            self.assertIn(palette["scheme"], ("dark", "light"))
        self.assertTrue(set(LABELS) <= set(PALETTES))
        self.assertIn(CFG["theme"], LABELS)


class DiagramTests(unittest.TestCase):
    def test_diagrams_are_valid_in_a_dark_and_a_light_theme(self):
        from build_diagrams import DIAGRAMS
        for name, fn in DIAGRAMS.items():
            for theme in ("github", "rosepine"):
                minidom.parseString(fn(CFG, PALETTES[theme]))

    def test_every_smil_timeline_runs_from_0_to_1(self):
        # an animation whose keyTimes don't end at 1 is ignored by browsers and shows its frames all at once
        from build_diagrams import DIAGRAMS
        makers = {**ba.MAKERS, **DIAGRAMS}
        for name, fn in makers.items():
            svg = fn(CFG, PALETTES["github"])
            for m in re.finditer(r'values="([^"]+)" keyTimes="([^"]+)"', svg):
                values, times = m.group(1).split(";"), [float(t) for t in m.group(2).split(";")]
                self.assertEqual(len(values), len(times), name)
                self.assertEqual((times[0], times[-1]), (0, 1), name)
                self.assertEqual(times, sorted(times), name)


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

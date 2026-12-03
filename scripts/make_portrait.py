"""Turn a cut-out portrait (PNG with transparent background) into ASCII art.

Run once, locally, whenever the photo changes:
    rembg i photo.jpg photo-cutout.png          # remove the background (pip install "rembg[cli]")
    python scripts/make_portrait.py photo-cutout.png

Only the resulting text files are committed; the photo is not:
  scripts/portrait.txt        brighter areas get denser characters (light on a dark screen)
  scripts/portrait-light.txt  darker areas get denser characters (dark on a light screen)
Needs Pillow (pip install pillow); the daily workflow does not run this script.
"""
import argparse
from pathlib import Path

from PIL import Image, ImageFilter, ImageOps

RAMP = " .:-=+*#%@"
CHAR_ASPECT = 0.6 / 1.0  # monospace glyph width / line height


def to_ascii(img: Image.Image, rows: int, invert: bool = False) -> list[str]:
    img = img.convert("RGBA")
    alpha = img.getchannel("A")
    img = img.crop(alpha.point(lambda a: 255 if a > 40 else 0).getbbox())
    alpha = img.getchannel("A")
    cols = round(rows * img.width / img.height / CHAR_ASPECT)
    gray = ImageOps.grayscale(img.convert("RGB"))
    gray = gray.filter(ImageFilter.UnsharpMask(radius=30, percent=220, threshold=0))  # local contrast: eyes, beard
    gray = ImageOps.autocontrast(gray, cutoff=1, mask=alpha.point(lambda a: 255 if a > 128 else 0))
    g = gray.resize((cols, rows), Image.LANCZOS).load()
    a = alpha.resize((cols, rows), Image.LANCZOS).load()
    top = len(RAMP) - 1

    def char(x: int, y: int) -> str:
        if a[x, y] < 110:
            return " "
        level = g[x, y] / 255
        return RAMP[max(1, round((1 - level if invert else level) * top))]

    return ["".join(char(x, y) for x in range(cols)).rstrip() for y in range(rows)]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cutout", type=Path)
    ap.add_argument("--rows", type=int, default=58)
    ap.add_argument("--out-dir", type=Path, default=Path(__file__).resolve().parent)
    args = ap.parse_args()
    img = Image.open(args.cutout)
    for name, invert in (("portrait.txt", False), ("portrait-light.txt", True)):
        lines = to_ascii(img, args.rows, invert)
        (args.out_dir / name).write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"wrote {name} ({len(lines)} rows x {max(map(len, lines))} cols)")


if __name__ == "__main__":
    main()

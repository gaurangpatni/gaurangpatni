"""Turn a cut-out portrait (PNG with transparent background) into ASCII art.

Run once, locally, whenever the photo changes:
    rembg i photo.jpg photo-cutout.png          # remove the background (pip install "rembg[cli]")
    python scripts/make_portrait.py photo-cutout.png

Only the resulting text file (scripts/portrait.txt) is committed; the photo is not.
Brighter areas get denser characters, so the art reads as light on a dark screen.
Needs Pillow (pip install pillow); the daily workflow does not run this script.
"""
import argparse
from pathlib import Path

from PIL import Image, ImageFilter, ImageOps

RAMP = " .:-=+*#%@"
CHAR_ASPECT = 0.6 / 1.0  # monospace glyph width / line height


def to_ascii(img: Image.Image, rows: int) -> list[str]:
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
    return ["".join(" " if a[x, y] < 110 else RAMP[max(1, round(g[x, y] / 255 * top))] for x in range(cols)).rstrip()
            for y in range(rows)]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cutout", type=Path)
    ap.add_argument("--rows", type=int, default=58)
    ap.add_argument("--out", type=Path, default=Path(__file__).with_name("portrait.txt"))
    args = ap.parse_args()
    lines = to_ascii(Image.open(args.cutout), args.rows)
    args.out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {args.out} ({len(lines)} rows x {max(map(len, lines))} cols)")


if __name__ == "__main__":
    main()

"""Generate every animated image on the profile (dark and light versions).

Run:  python scripts/build_assets.py
All text comes from profile.json (identity, whoami, impact, stack, education,
quotes) and all colours from scripts/themes.py, so the profile is edited in
one place. Everything is self-hosted in this repo: no third-party image
service that can rate-limit or go offline.

Images written to assets/:
  banner       name, title and rotating skill lines
  value        how DevOps turns a commit into business value (animated flow)
  whoami       terminal card with the at-a-glance profile
  impact       measured results from real work, with animated bars
  stack        technology stack grouped by area, with icons
  pipeline     the delivery loop every project follows
  education    degrees
  quote        engineering quote, rotates daily
"""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape

sys.path.insert(0, str(Path(__file__).resolve().parent))
from themes import FONT, LABELS, MONO, PALETTES, variants  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
W = 1200

# ---------------------------------------------------------------- icons
# Neutral line icons (24x24, drawn as strokes) for services and ideas, plus
# brand marks from Simple Icons (CC0) where the brand allows it.
GLYPHS = {
    "cloud": "M7 18h10a4 4 0 0 0 .5-7.97A6 6 0 0 0 6.1 9.1 4.5 4.5 0 0 0 7 18z",
    "network": "M12 3.5a2 2 0 1 0 0 .01M5 18a2 2 0 1 0 0 .01M19 18a2 2 0 1 0 0 .01M12 6v5M12 11l-6 5M12 11l6 5",
    "server": "M4 4h16v6H4zM4 14h16v6H4zM8 7h.01M8 17h.01",
    "database": "M4 6c0-1.7 3.6-3 8-3s8 1.3 8 3-3.6 3-8 3-8-1.3-8-3zM4 6v12c0 1.7 3.6 3 8 3s8-1.3 8-3V6M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3",
    "key": "M8 16a4 4 0 1 1 3.5-6H21v3h-2v3h-3v-3h-4.5A4 4 0 0 1 8 16zM7 12h.01",
    "module": "M12 2l9 5v10l-9 5-9-5V7zM12 12l9-5M12 12v10M12 12L3 7",
    "layers": "M12 3l9 5-9 5-9-5zM3 13l9 5 9-5M3 17.5l9 5 9-5",
    "pipeline": "M3 12h4l3-6 4 12 3-6h4",
    "shield": "M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6zM9 12l2 2 4-4",
    "lock": "M6 11h12v10H6zM8 11V7a4 4 0 0 1 8 0v4",
    "eye": "M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12zM12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6z",
    "chart": "M4 20V10M10 20V4M16 20v-7M22 20H2",
    "search": "M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM21 21l-5-5",
    "backup": "M4 6c0-1.7 3.6-3 8-3s8 1.3 8 3-3.6 3-8 3-8-1.3-8-3zM4 6v6c0 1.7 3.6 3 8 3M20 6v4M17 14v7M14 18l3 3 3-3",
    "recover": "M20 12a8 8 0 1 1-2.3-5.7M20 4v4h-4",
    "rocket": "M5 15c-1.5 1-2 4-2 6 2 0 5-.5 6-2M14 4c3-1 7-1 7-1s0 4-1 7l-8 7-5-5zM15.5 8.5h.01",
    "bolt": "M13 2L4 14h7l-1 8 9-12h-7z",
    "heart": "M3 12h4l2-5 4 10 2-5h6",
    "code": "M8 7l-5 5 5 5M16 7l5 5-5 5M14 4l-4 16",
    "check": "M4 12l5 5L20 6",
    "grad": "M2 9l10-5 10 5-10 5zM6 11v5c3 2 9 2 12 0v-5M22 9v6",
    "flame": "M12 2c1 4 6 6 6 12a6 6 0 0 1-12 0c0-3 2-5 3-6 0 3 2 4 3 4-1-3 0-7 0-10z",
    "merge": "M6 6a2 2 0 1 0 0 .01M6 20a2 2 0 1 0 0 .01M18 14a2 2 0 1 0 0 .01M6 8v10M6 8c0 4 6 6 10 6",
    "calendar": "M4 6h16v14H4zM4 10h16M8 3v4M16 3v4",
    "money": "M3 6h18v12H3zM12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6zM6 9v.01M18 15v.01",
    "gauge": "M4 17a8 8 0 1 1 16 0M12 17l4-6",
}
BRANDS = json.loads((Path(__file__).resolve().parent / "brand_icons.json").read_text(encoding="utf-8"))["icons"]


def icon(name: str, x: float, y: float, size: float, color: str, stroke: float = 2.0) -> str:
    if name in BRANDS:
        return (f'<svg x="{x:.1f}" y="{y:.1f}" width="{size}" height="{size}" viewBox="0 0 24 24">'
                f'<path d="{BRANDS[name]["path"]}" fill="{color}"/></svg>')
    d = GLYPHS.get(name, GLYPHS["check"])
    return (f'<svg x="{x:.1f}" y="{y:.1f}" width="{size}" height="{size}" viewBox="0 0 24 24">'
            f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{stroke}" stroke-linecap="round" stroke-linejoin="round"/></svg>')


def frame(w: int, h: int, c: dict, label: str, body: str, style: str = "", radius: int = 18) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(label, {chr(34): "&quot;"})}">\n'
            f'<title>{escape(label)}</title>\n'
            f'<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{c["bg1"]}"/>'
            f'<stop offset="1" stop-color="{c["bg2"]}"/></linearGradient>'
            f'<linearGradient id="shine" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{c["accent"]}"/>'
            f'<stop offset="0.5" stop-color="{c["accent2"]}"/><stop offset="1" stop-color="{c["accent3"]}"/></linearGradient></defs>\n'
            f'<style>{style}\n  @media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; }} .rm-hide {{ display: none; }} }}</style>\n'
            f'<rect width="{w}" height="{h}" rx="{radius}" fill="url(#bg)"/>\n'
            f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="{radius}" fill="none" stroke="{c["stroke"]}" opacity="0.7"/>\n'
            f'{body}\n</svg>\n')


def heading(c: dict, text: str, sub: str = "", y: int = 34) -> str:
    out = f'<text x="30" y="{y}" font-family="{FONT}" font-size="14" font-weight="700" fill="{c["muted"]}" letter-spacing="1.2">{escape(text.upper())}</text>'
    if sub:
        out += f'<text x="{W - 30}" y="{y}" text-anchor="end" font-family="{FONT}" font-size="12.5" fill="{c["muted"]}">{escape(sub)}</text>'
    return out


def orbit(x: float, y: float, w: float, h: float, rx: float, offset: float = 0, seconds: float = 6.4) -> str:
    """A short bright segment that travels round a card's border.

    SMIL, not CSS: CSS can't animate stroke-dashoffset by a computed length inside an <img> SVG.
    Hidden for visitors who ask for reduced motion.
    """
    perim = 2 * (w + h) - (8 - 2 * 3.1416) * rx
    return (f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="none" stroke="url(#shine)" stroke-width="2" '
            f'stroke-linecap="round" stroke-dasharray="90 {perim - 90:.0f}" class="rm-hide">'
            f'<animate attributeName="stroke-dashoffset" from="0" to="{-perim:.0f}" dur="{seconds}s" begin="{-offset:.1f}s" repeatCount="indefinite"/></rect>')


# ---------------------------------------------------------------- banner
PORTRAIT = Path(__file__).with_name("portrait.txt")              # light characters, for dark themes
PORTRAIT_LIGHT = Path(__file__).with_name("portrait-light.txt")  # dark characters, for light themes


def portrait(c: dict, x: int, y: int, w: int, h: int) -> tuple[str, str]:
    """ASCII portrait on a small dark screen: rows fade in, colours sweep, a scan line passes."""
    light = c.get("scheme") == "light"
    source = PORTRAIT_LIGHT if light and PORTRAIT_LIGHT.exists() else PORTRAIT
    if not source.exists():
        return "", ""
    lines = source.read_text(encoding="utf-8").rstrip("\n").split("\n")
    cols = max(map(len, lines))
    pad = 12
    fs = (h - 2 * pad) / len(lines)
    cw = fs * 0.6
    tw = cols * cw
    tx = x + (w - tw) / 2
    body = (f'<defs><linearGradient id="pg" gradientUnits="userSpaceOnUse" x1="{x}" y1="{y}" x2="{x + w * .55:.0f}" y2="{y + h * .55:.0f}" spreadMethod="reflect">'
            f'<stop offset="0" stop-color="{c["accent"]}"/><stop offset="0.5" stop-color="{c["accent2"]}"/><stop offset="1" stop-color="{c["accent3"]}"/>'
            f'<animateTransform attributeName="gradientTransform" type="translate" values="0 0;{w * 1.1:.0f} {h * 1.1:.0f}" dur="10s" repeatCount="indefinite"/></linearGradient>'
            f'<filter id="glow" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="1.2" result="b"/>'
            f'<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
            f'<clipPath id="scr"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14"/></clipPath>'
            f'<linearGradient id="scan" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{c["accent2"]}" stop-opacity="0"/>'
            f'<stop offset="1" stop-color="{c["accent2"]}" stop-opacity="0.16"/></linearGradient></defs>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{c["card"] if light else c["bg1"]}" stroke="{c["stroke"]}" stroke-width="1.5"/>')
    # corner brackets, like a camera viewfinder
    k = 14
    for cx, cy, dx, dy in ((x + 8, y + 8, 1, 1), (x + w - 8, y + 8, -1, 1), (x + 8, y + h - 8, 1, -1), (x + w - 8, y + h - 8, -1, -1)):
        body += f'<path d="M{cx},{cy + dy * k} V{cy} H{cx + dx * k}" stroke="{c["accent2"]}" stroke-width="2" fill="none" opacity="0.8"/>'
    rows = "".join(
        f'<text x="{tx:.1f}" y="{y + pad + (i + 0.82) * fs:.2f}" textLength="{tw:.1f}" lengthAdjust="spacingAndGlyphs" class="pl" '
        f'style="animation-delay:{i * 0.03:.2f}s" xml:space="preserve">{escape(line.ljust(cols))}</text>'
        for i, line in enumerate(lines))
    body += (f'<g clip-path="url(#scr)"><g class="glow"{' stroke="url(#pg)" stroke-width="0.35"' if light else ' filter="url(#glow)"'} font-family="{MONO}" font-size="{fs:.2f}" font-weight="700" fill="url(#pg)">{rows}</g>'
             f'<rect x="{x}" y="{y - 28}" width="{w}" height="28" fill="url(#scan)" class="scan rm-hide"/></g>')
    style = f"""
  .pl {{ animation: rowin .5s ease-out both; }}
  @keyframes rowin {{ from {{ opacity:.2; }} to {{ opacity:1; }} }}
  .glow {{ animation: breathe 4s ease-in-out infinite; }}
  @keyframes breathe {{ 0%,100% {{ opacity:.88; }} 50% {{ opacity:1; }} }}
  .scan {{ animation: scan 5s linear infinite; }}
  @keyframes scan {{ from {{ transform: translateY(0); }} to {{ transform: translateY({h + 28}px); }} }}"""
    return body, style


def banner(cfg: dict, c: dict) -> str:
    p = cfg["identity"]
    h = 300
    CX = 700  # text block centred between the portrait and the right-hand nodes
    nodes = [(1150, 46), (1112, 112), (1166, 170), (1124, 246)]
    links = [(0, 1), (1, 2), (2, 3), (1, 3)]
    body = "".join(f'<line x1="{nodes[a][0]}" y1="{nodes[a][1]}" x2="{nodes[b][0]}" y2="{nodes[b][1]}" stroke="{c["grid"]}" stroke-width="1.5"/>' for a, b in links)
    body += "".join(f'<circle cx="{x}" cy="{y}" r="4" fill="{c["accent2"]}" class="node" style="animation-delay:{i * 0.35:.2f}s"/>' for i, (x, y) in enumerate(nodes))
    face, face_style = portrait(c, 34, 20, 236, 260)
    body += face
    n = len(p["rotating"])
    cycle = 4 * n
    for i, line in enumerate(p["rotating"]):
        body += (f'<text x="{CX}" y="258" text-anchor="middle" class="rot{" r0" if i == 0 else ""}" style="animation-delay:{4 * i}s" '
                 f'font-family="{MONO}" font-size="19" fill="{c["accent2"]}">{escape(line)}</text>')
    body += (f'<text x="{CX}" y="96" text-anchor="middle" class="fade" style="animation-delay:.2s" font-family="{FONT}" font-size="52" font-weight="700" fill="{c["text"]}">{escape(p["name"])}</text>'
             f'<rect x="{CX - 150}" y="114" width="300" height="4" rx="2" fill="url(#shine)" class="bar"/>'
             f'<text x="{CX}" y="156" text-anchor="middle" class="fade" style="animation-delay:.7s" font-family="{FONT}" font-size="27" font-weight="600" fill="{c["muted"]}">{escape(p["title"])}</text>'
             f'<text x="{CX}" y="202" text-anchor="middle" class="fade" style="animation-delay:.7s" font-family="{FONT}" font-size="17" font-style="italic" fill="{c["text"]}">{escape(p["value"])}</text>')
    show = 100 / n
    style = f"""
  .node {{ animation: pulse 2.8s ease-in-out infinite; transform-box: fill-box; transform-origin: center; }}
  @keyframes pulse {{ 0%,100% {{ opacity:.35; transform: scale(1); }} 50% {{ opacity:1; transform: scale(1.8); }} }}
  .fade {{ animation: fadeup 1s ease-out both; }}
  @keyframes fadeup {{ from {{ opacity:.2; transform: translateY(12px); }} to {{ opacity:1; transform: translateY(0); }} }}
  .rot {{ opacity:0; animation: cycle {cycle}s linear infinite; }}
  .r0 {{ opacity:1; }}
  @keyframes cycle {{ 0% {{ opacity:0; }} {show * 0.09:.1f}% {{ opacity:1; }} {show * 0.9:.1f}% {{ opacity:1; }} {show:.1f}% {{ opacity:0; }} 100% {{ opacity:0; }} }}
  .bar {{ animation: grow 1.4s ease-out; transform-box: fill-box; transform-origin: center; }}
  @keyframes grow {{ from {{ transform: scaleX(0); }} to {{ transform: scaleX(1); }} }}""" + face_style
    return frame(W, h, c, f'{p["name"]} – {p["title"]}. {p["value"]}', body, style)


# ---------------------------------------------------------------- value flow
VALUE_STAGES = [
    ("code", "Plan & code", "small, reviewed changes"),
    ("check", "Build & test", "every commit verified"),
    ("shield", "Secure & approve", "scans, gates, sign-off"),
    ("cloud", "Deploy & operate", "as code, monitored"),
]
VALUE_OUTCOMES = [
    ("rocket", "Faster time to market", "features reach customers sooner"),
    ("heart", "Higher availability", "monitored, backed up, recoverable"),
    ("money", "Controlled cloud cost", "cost seen before it is spent"),
    ("lock", "Security & compliance", "every change scanned and approved"),
]


def value_flow(cfg: dict, c: dict) -> str:
    h = 400
    track_y, x_start, x_end = 200, 50, 790
    dur, packets = 6.0, 3
    gap = dur / packets
    body = heading(c, "From commit to business value", "the delivery loop, in business terms")
    # track
    body += f'<path d="M{x_start},{track_y} H{x_end}" stroke="{c["grid"]}" stroke-width="4" fill="none" stroke-linecap="round"/>'
    body += f'<path d="M{x_start},{track_y} H{x_end}" class="flow" stroke="{c["accent2"]}" stroke-width="4" fill="none" stroke-linecap="round"/>'
    # feedback loop under the stages
    body += (f'<path d="M{x_end - 20},{track_y + 98} H{x_start + 40}" class="back" stroke="{c["muted"]}" stroke-width="2" fill="none" marker-end="url(#arrow)"/>'
             f'<defs><marker id="arrow" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
             f'<path d="M0,0 L10,5 L0,10 z" fill="{c["muted"]}"/></marker></defs>'
             f'<text x="{(x_start + x_end) / 2}" y="{track_y + 122}" text-anchor="middle" font-family="{FONT}" font-size="12.5" fill="{c["muted"]}">'
             f'feedback: monitoring and incidents shape the next change</text>')
    # stages
    for i, (ic, name, sub) in enumerate(VALUE_STAGES):
        cx = 140 + i * 190
        delay = (cx - x_start) / (x_end - x_start) * dur % gap
        body += (f'<circle cx="{cx}" cy="{track_y}" r="44" fill="{c["card"]}" stroke="{c["stroke"]}" stroke-width="2"/>'
                 f'<circle cx="{cx}" cy="{track_y}" r="44" fill="none" stroke="{c["accent2"]}" stroke-width="3" class="ping" style="animation-delay:{delay:.2f}s"/>'
                 + icon(ic, cx - 17, track_y - 17, 34, c["accent2"])
                 + f'<text x="{cx}" y="{track_y - 62}" text-anchor="middle" font-family="{FONT}" font-size="15.5" font-weight="700" fill="{c["text"]}">{escape(name)}</text>'
                 f'<text x="{cx}" y="{track_y + 64}" text-anchor="middle" font-family="{FONT}" font-size="12.5" fill="{c["muted"]}">{escape(sub)}</text>')
    # packets
    for k in range(packets):
        body += (f'<circle r="7" fill="{c["accent"]}" class="rm-hide"><animateMotion dur="{dur}s" begin="{k * gap:.2f}s" repeatCount="indefinite" '
                 f'path="M{x_start},{track_y} H{x_end + 40}"/></circle>')
    # business value panel
    px, py, pw, ph = 830, 62, 340, 310
    body += (f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="16" fill="{c["card"]}" stroke="url(#shine)" stroke-width="2"/>'
             + orbit(px, py, pw, ph, 16, seconds=5)
             + f'<text x="{px + 22}" y="{py + 32}" font-family="{FONT}" font-size="13" font-weight="700" fill="{c["accent2"]}" letter-spacing="1.2">WHAT THE BUSINESS GETS</text>')
    for j, (ic, name, sub) in enumerate(VALUE_OUTCOMES):
        ry = py + 56 + j * 62
        delay = (dur - gap) / len(VALUE_OUTCOMES) * j
        body += (f'<g class="out" style="animation-delay:{delay:.2f}s">'
                 f'<rect x="{px + 14}" y="{ry}" width="{pw - 28}" height="52" rx="10" fill="{c["bg1"]}" stroke="{c["stroke"]}"/>'
                 + icon(ic, px + 28, ry + 14, 24, c["accent"])
                 + f'<text x="{px + 66}" y="{ry + 23}" font-family="{FONT}" font-size="14.5" font-weight="700" fill="{c["text"]}">{escape(name)}</text>'
                 f'<text x="{px + 66}" y="{ry + 41}" font-family="{FONT}" font-size="12" fill="{c["muted"]}">{escape(sub)}</text></g>')
    style = f"""
  .flow {{ stroke-dasharray: 10 12; animation: dash 1s linear infinite; }}
  .back {{ stroke-dasharray: 4 8; animation: dashback 1.6s linear infinite; }}
  @keyframes dash {{ to {{ stroke-dashoffset: -22; }} }}
  @keyframes dashback {{ to {{ stroke-dashoffset: 12; }} }}
  .ping {{ opacity: 0; animation: ping {gap}s ease-out infinite; transform-box: fill-box; transform-origin: center; }}
  @keyframes ping {{ 0% {{ opacity: .95; transform: scale(1); }} 45% {{ opacity: 0; transform: scale(1.25); }} 100% {{ opacity: 0; }} }}
  .out {{ animation: glow {dur}s ease-in-out infinite; }}
  @keyframes glow {{ 0%,100% {{ opacity: .55; }} 12%,40% {{ opacity: 1; }} 60% {{ opacity: .55; }} }}"""
    return frame(W, h, c, "From commit to business value: plan and code, build and test, secure and approve, deploy and operate, "
                 "leading to faster time to market, higher availability, controlled cloud cost, security and compliance", body, style)


# ---------------------------------------------------------------- whoami terminal
ASCII = [
    "    .-~~~-.        .-~~~-.   ",
    "  /         \\    /         \\ ",
    " |           \\  /           |",
    " |            \\/            |",
    " |            /\\            |",
    " |           /  \\           |",
    "  \\         /    \\         / ",
    "    `-...-'        `-...-'   ",
    "                             ",
    "   build · run · improve     ",
]


def whoami(cfg: dict, c: dict) -> str:
    rows = cfg["whoami"]
    user = cfg["username"]
    line_h = 22
    top = 92
    h = max(top + len(rows) * line_h + 70, 380)
    body = (f'<line x1="0" y1="38" x2="{W}" y2="38" stroke="{c["stroke"]}"/>'
            f'<circle cx="24" cy="19" r="6" fill="#FF5F56"/><circle cx="44" cy="19" r="6" fill="#FFBD2E"/><circle cx="64" cy="19" r="6" fill="#27C93F"/>'
            f'<text x="{W / 2}" y="24" text-anchor="middle" font-family="{MONO}" font-size="13" fill="{c["muted"]}">{escape(user)}@devops: ~</text>')
    # typed command
    cmd = "whoami --verbose"
    body += (f'<text x="30" y="68" font-family="{MONO}" font-size="16" fill="{c["ok"]}">{escape(user)}@devops</text>'
             f'<text x="{30 + 9.6 * (len(user) + 7)}" y="68" font-family="{MONO}" font-size="16" fill="{c["text"]}">:~$ </text>'
             f'<clipPath id="cmd"><rect x="{30 + 9.6 * (len(user) + 11)}" y="50" height="26" width="0">'
             f'<animate attributeName="width" from="0" to="{9.6 * len(cmd) + 4}" begin="0.3s" dur="0.9s" fill="freeze"/></rect></clipPath>'
             f'<text x="{30 + 9.6 * (len(user) + 11)}" y="68" clip-path="url(#cmd)" font-family="{MONO}" font-size="16" fill="{c["accent2"]}">{escape(cmd)}</text>')
    # ascii art
    art = "".join(f'<text x="40" y="{top + 14 + i * 20}" xml:space="preserve" font-family="{MONO}" font-size="15" fill="url(#shine)">{escape(l)}</text>'
                  for i, l in enumerate(ASCII))
    body += f'<g class="fade" style="animation-delay:1.2s">{art}</g>'
    # key: value lines appear one by one
    kx = 380
    for i, (k, v) in enumerate(rows):
        y = top + 14 + i * line_h
        body += (f'<g class="line" style="animation-delay:{1.3 + i * 0.12:.2f}s">'
                 f'<text x="{kx}" y="{y}" font-family="{MONO}" font-size="15" font-weight="700" fill="{c["accent"]}">{escape(k)}</text>'
                 f'<text x="{kx + 130}" y="{y}" font-family="{MONO}" font-size="15" fill="{c["text"]}">{escape(v)}</text></g>')
    # neofetch colour blocks
    by = top + 14 + len(rows) * line_h + 4
    sw = [c["bad"], c["warn"], c["ok"], c["accent2"], c["accent"], c["accent3"], c["text"], c["muted"]]
    body += "".join(f'<rect x="{kx + i * 30}" y="{by}" width="26" height="14" rx="3" fill="{s}" class="line" style="animation-delay:{1.3 + len(rows) * 0.12:.2f}s"/>' for i, s in enumerate(sw))
    body += f'<rect x="{kx + len(sw) * 30 + 8}" y="{by}" width="10" height="16" fill="{c["text"]}" class="cursor"/>'
    style = """
  .fade { animation: fadein .8s ease-out both; }
  .line { animation: fadein .35s ease-out both; }
  @keyframes fadein { from { opacity: .2; } to { opacity: 1; } }
  .cursor { animation: blink 1s steps(1) infinite; }
  @keyframes blink { 50% { opacity: 0; } }"""
    return frame(W, h, c, "whoami: " + "; ".join(f"{k}: {v}" for k, v in rows), body, style, radius=14)


# ---------------------------------------------------------------- impact cards
COUNT_FRAMES = 6      # the big number counts up in this many steps
COUNT_SECONDS = 1.2


def count_up(x: float, y: float, values: list[str], delay: float, color: str) -> str:
    """Big number that counts up once: one <text> per step, shown in turn; the last one stays.

    Without animation (reduced motion) only the final value is visible.
    """
    out = ""
    last = len(values) - 1
    for k, v in enumerate(values):
        out += (f'<text x="{x:.1f}" y="{y}" font-family="{FONT}" font-size="40" font-weight="800" fill="{color}" '
                f'opacity="{1 if k == last else 0}" class="n{k}" style="animation-delay:{delay:.2f}s">{escape(v)}</text>')
    return out


def count_keyframes() -> str:
    step = 100 / COUNT_FRAMES
    css = ""
    for k in range(COUNT_FRAMES):
        s, e = k * step, (k + 1) * step
        if k == COUNT_FRAMES - 1:
            frames = f"0%,{s - 0.01:.2f}% {{ opacity:0; }} {s:.2f}%,100% {{ opacity:1; }}"
        elif k == 0:
            frames = f"0%,{e - 0.01:.2f}% {{ opacity:1; }} {e:.2f}%,100% {{ opacity:0; }}"
        else:
            frames = f"0%,{s - 0.01:.2f}% {{ opacity:0; }} {s:.2f}%,{e - 0.01:.2f}% {{ opacity:1; }} {e:.2f}%,100% {{ opacity:0; }}"
        css += f"\n  .n{k} {{ animation: n{k} {COUNT_SECONDS}s linear both; }} @keyframes n{k} {{ {frames} }}"
    return css


def steps(final: float, fmt) -> list[str]:
    return [fmt(final * k / (COUNT_FRAMES - 1)) for k in range(COUNT_FRAMES)]


def impact(cfg: dict, c: dict) -> str:
    items = cfg["impact"]
    n = len(items)
    gap, x0, y0 = 16, 30, 54
    cw = (W - 2 * x0 - gap * (n - 1)) / n
    ch = 236
    h = y0 + ch + 26
    body = heading(c, "Measured results from real work", "before → after, from production and test data")
    defs = ('<linearGradient id="gloss" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#FFFFFF" stop-opacity="0"/>'
            '<stop offset="0.5" stop-color="#FFFFFF" stop-opacity="0.55"/><stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/></linearGradient>')
    for i, it in enumerate(items):
        x = x0 + i * (cw + gap)
        d = 0.15 + i * 0.18
        body += (f'<g class="card" style="animation-delay:{d:.2f}s">'
                 f'<rect x="{x:.1f}" y="{y0}" width="{cw:.1f}" height="{ch}" rx="14" fill="{c["card"]}" stroke="{c["stroke"]}"/>'
                 + orbit(x, y0, cw, ch, 14, offset=i * 1.6)
                 + f'<circle cx="{x + 34:.1f}" cy="{y0 + 34}" r="20" fill="{c["bg1"]}" stroke="{c["accent"]}" stroke-width="1.5"/>'
                 f'<circle cx="{x + 34:.1f}" cy="{y0 + 34}" r="20" fill="none" stroke="{c["accent2"]}" stroke-width="2" class="ping rm-hide" style="animation-delay:{d + 1.6:.2f}s"/>'
                 + icon(it["icon"], x + 22, y0 + 22, 24, c["accent2"])
                 + f'<text x="{x + 64:.1f}" y="{y0 + 39}" font-family="{FONT}" font-size="15" font-weight="700" fill="{c["text"]}">{escape(it["title"])}</text>')
        bx, bw = x + 20, cw - 40
        if it["kind"] == "reduce":
            pct = round((1 - it["after"] / it["before"]) * 100)
            frac = it["after"] / it["before"]
            label = it.get("label") or f'{it["before"]} → {it["after"]} {it["unit"]}'
            ratio = it["before"] / it["after"]
            pill = f'{ratio:.0f}× {"faster" if it["unit"] in ("min", "h") else "less"}'
            pw = 18 + 7.2 * len(pill)
            body += (count_up(x + 20, y0 + 100, steps(pct, lambda v: f"−{round(v)}%"), d + 0.3, c["ok"])
                     + f'<rect x="{x + cw - 20 - pw:.1f}" y="{y0 + 70}" width="{pw:.1f}" height="24" rx="12" fill="{c["bg1"]}" stroke="{c["ok"]}" class="pop" style="animation-delay:{d + 1.5:.2f}s"/>'
                     f'<text x="{x + cw - 20 - pw / 2:.1f}" y="{y0 + 86.5}" text-anchor="middle" font-family="{FONT}" font-size="12" font-weight="700" fill="{c["ok"]}" class="pop" style="animation-delay:{d + 1.5:.2f}s">{escape(pill)}</text>'
                     f'<text x="{x + 20:.1f}" y="{y0 + 124}" font-family="{FONT}" font-size="13.5" font-weight="600" fill="{c["text"]}">{escape(label)}</text>'
                     # before: full bar; after: starts as long as "before" and shrinks to its real length
                     f'<text x="{bx:.1f}" y="{y0 + 146}" font-family="{FONT}" font-size="10.5" fill="{c["muted"]}">before</text>'
                     f'<rect x="{bx + 40:.1f}" y="{y0 + 138}" width="{bw - 40:.1f}" height="9" rx="4.5" fill="{c["grid"]}"/>'
                     f'<text x="{bx:.1f}" y="{y0 + 165}" font-family="{FONT}" font-size="10.5" fill="{c["muted"]}">after</text>'
                     f'<clipPath id="bar{i}"><rect x="{bx + 40:.1f}" y="{y0 + 157}" width="{(bw - 40) * frac:.1f}" height="9" rx="4.5"/></clipPath>'
                     f'<rect x="{bx + 40:.1f}" y="{y0 + 157}" width="{(bw - 40) * frac:.1f}" height="9" rx="4.5" fill="url(#shine)" class="shrink" '
                     f'style="animation-delay:{d + 0.3:.2f}s;--from:{1 / frac:.3f}"/>'
                     f'<g clip-path="url(#bar{i})"><rect x="{bx + 40:.1f}" y="{y0 + 157}" width="30" height="9" fill="url(#gloss)" class="gloss rm-hide" style="animation-delay:{d + 2:.2f}s;--w:{(bw - 40) * frac + 30:.0f}px"/></g>')
        else:
            v = it["value"]
            body += (count_up(x + 20, y0 + 100, steps(v, lambda t: f"{t:.1f}{it['unit']}" if t else f"0{it['unit']}"), d + 0.3, c["ok"])
                     + f'<text x="{x + 20:.1f}" y="{y0 + 124}" font-family="{FONT}" font-size="13.5" font-weight="600" fill="{c["text"]}">measured in a 200-hour test</text>')
            # heartbeat line: the service is alive and monitored
            mid, top = y0 + 152, y0 + 138
            seg = bw / 4
            pts = []
            for k in range(4):
                sx = bx + k * seg
                pts += [f"{sx:.1f},{mid}", f"{sx + seg * .35:.1f},{mid}", f"{sx + seg * .45:.1f},{top}",
                        f"{sx + seg * .55:.1f},{mid + 12}", f"{sx + seg * .65:.1f},{mid}"]
            pts.append(f"{bx + bw:.1f},{mid}")
            path = "M" + " L".join(pts)
            xy = [tuple(map(float, q.split(","))) for q in pts]
            length = sum(((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5 for (x1, y1), (x2, y2) in zip(xy, xy[1:]))
            pulse = 70  # length of the bright pulse that runs along the line
            body += (f'<path d="{path}" fill="none" stroke="{c["grid"]}" stroke-width="2" stroke-linejoin="round"/>'
                     f'<path d="{path}" fill="none" stroke="{c["ok"]}" stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round" '
                     f'stroke-dasharray="{pulse} {length:.0f}" class="rm-hide">'
                     f'<animate attributeName="stroke-dashoffset" from="{pulse}" to="{-length:.0f}" dur="2.4s" repeatCount="indefinite"/></path>'
                     f'<rect x="{bx:.1f}" y="{y0 + 168}" width="{bw:.1f}" height="5" rx="2.5" fill="{c["grid"]}"/>'
                     f'<rect x="{bx:.1f}" y="{y0 + 168}" width="{bw * v / 100:.1f}" height="5" rx="2.5" fill="url(#shine)" class="grow" style="animation-delay:{d + 0.3:.2f}s"/>')
        body += (f'<text x="{x + 20:.1f}" y="{y0 + 198}" font-family="{FONT}" font-size="12" font-weight="600" fill="{c["accent2"]}">{escape(it["where"])}</text>'
                 + "".join(f'<text x="{x + 20:.1f}" y="{y0 + 216 + k * 14}" font-family="{FONT}" font-size="11.5" fill="{c["muted"]}">{escape(t)}</text>'
                           for k, t in enumerate(wrap(it["how"], 40)[:2]))
                 + '</g>')
    body = f"<defs>{defs}</defs>" + body
    style = """
  .card { animation: up .7s ease-out both; }
  @keyframes up { from { opacity: .2; transform: translateY(14px); } to { opacity: 1; transform: translateY(0); } }
  .shrink { animation: shrink 1.4s cubic-bezier(.3,.6,.2,1) both; transform-box: fill-box; transform-origin: left center; }
  @keyframes shrink { from { transform: scaleX(var(--from)); } to { transform: scaleX(1); } }
  .grow { animation: grow 1.4s cubic-bezier(.2,.7,.2,1) both; transform-box: fill-box; transform-origin: left center; }
  @keyframes grow { from { transform: scaleX(0); } to { transform: scaleX(1); } }
  .pop { animation: pop .5s ease-out both; transform-box: fill-box; transform-origin: center; }
  @keyframes pop { from { opacity: .2; transform: scale(.6); } to { opacity: 1; transform: scale(1); } }
  .ping { opacity: 0; animation: ping 3.2s ease-out infinite; transform-box: fill-box; transform-origin: center; }
  @keyframes ping { 0% { opacity: .8; transform: scale(1); } 40% { opacity: 0; transform: scale(1.45); } 100% { opacity: 0; } }
  .gloss { animation: gloss 3s ease-in-out infinite; }
  @keyframes gloss { 0% { transform: translateX(-30px); } 60%,100% { transform: translateX(var(--w)); } }
""" + count_keyframes()
    alt = "Measured results: " + "; ".join(
        f'{i["title"]} {i.get("label") or (str(i["before"]) + " to " + str(i["after"]) + " " + i["unit"]) if i["kind"] == "reduce" else str(i["value"]) + i["unit"]} ({i["where"]})'
        for i in items)
    return frame(W, h, c, alt, body, style)


# ---------------------------------------------------------------- tech stack
def stack(cfg: dict, c: dict) -> str:
    groups = cfg["stack"]
    cols = 3
    gap, x0, y0 = 16, 30, 54
    cw = (W - 2 * x0 - gap * (cols - 1)) / cols
    rows_per = [len(g["items"]) for g in groups]
    ch = 58 + max(rows_per) * 34
    nrows = (len(groups) + cols - 1) // cols
    h = y0 + nrows * (ch + gap) + 10
    body = heading(c, "Technology stack", "grouped by area")
    for gi, g in enumerate(groups):
        r, col = divmod(gi, cols)
        x = x0 + col * (cw + gap)
        y = y0 + r * (ch + gap)
        d = 0.1 + gi * 0.12
        body += (f'<g class="card" style="animation-delay:{d:.2f}s">'
                 f'<rect x="{x:.1f}" y="{y}" width="{cw:.1f}" height="{ch}" rx="14" fill="{c["card"]}" stroke="{c["stroke"]}"/>'
                 + orbit(x, y, cw, ch, 14, offset=gi * 1.3, seconds=7.8)
                 + f'<rect x="{x:.1f}" y="{y}" width="{cw:.1f}" height="4" rx="2" fill="url(#shine)"/>'
                 f'<text x="{x + 20:.1f}" y="{y + 34}" font-family="{FONT}" font-size="15" font-weight="700" fill="{c["text"]}">{escape(g["group"])}</text>')
        for ii, (ic, label) in enumerate(g["items"]):
            iy = y + 50 + ii * 34
            body += (f'<rect x="{x + 16:.1f}" y="{iy}" width="{cw - 32:.1f}" height="28" rx="8" fill="{c["bg1"]}" stroke="{c["grid"]}"/>'
                     + icon(ic, x + 26, iy + 5, 18, c["accent2"])
                     + f'<text x="{x + 54:.1f}" y="{iy + 19}" font-family="{FONT}" font-size="13.5" fill="{c["text"]}">{escape(label)}</text>')
        body += "</g>"
    style = """
  .card { animation: up .7s ease-out both; }
  @keyframes up { from { opacity: .2; transform: translateY(14px); } to { opacity: 1; transform: translateY(0); } }"""
    alt = "Technology stack: " + "; ".join(f'{g["group"]}: ' + ", ".join(l for _, l in g["items"]) for g in groups)
    return frame(W, h, c, alt, body, style)


# ---------------------------------------------------------------- pipeline
STAGES = [
    ("Commit", ("feature branch,", "pull request")),
    ("PR checks", ("fmt · validate", "Checkov · tests")),
    ("Plan", ("Terraform plan", "dev + prod")),
    ("Approval", ("human gate", "before apply")),
    ("Apply", ("OIDC login,", "no stored secrets")),
    ("Monitor", ("metrics, logs", "alerts to owner")),
    ("Recover", ("backup + DR", "drill, RPO/RTO")),
]


def pipeline(cfg: dict, c: dict) -> str:
    h = 238
    n = len(STAGES)
    gap = 16
    box_w = (W - 60 - gap * (n - 1)) / n
    box_h, top = 92, 46
    y_fwd = top + box_h + 30
    y_back = y_fwd + 44
    x0, x1 = 30, W - 30
    fwd_len = x1 - x0
    arc_len = 3.1416 * (y_back - y_fwd) / 2
    total_len = 2 * fwd_len + 2 * arc_len
    dur = 9.0
    fwd_share = fwd_len / total_len
    boxes = ""
    for i, (name, sub) in enumerate(STAGES):
        x = x0 + i * (box_w + gap)
        centre = x + box_w / 2
        delay = (centre - x0) / fwd_len * fwd_share * dur
        boxes += (f'<rect x="{x:.1f}" y="{top}" width="{box_w:.1f}" height="{box_h}" rx="12" fill="{c["card"]}" stroke="{c["stroke"]}" stroke-width="1.5"/>'
                  f'<rect x="{x:.1f}" y="{top}" width="{box_w:.1f}" height="{box_h}" rx="12" fill="none" stroke="{c["accent2"]}" stroke-width="2.5" class="glow" style="animation-delay:{delay:.2f}s"/>'
                  f'<circle cx="{x + 20:.1f}" cy="{top + 22}" r="9" fill="{c["accent"]}"/>'
                  f'<text x="{x + 20:.1f}" y="{top + 26.5}" text-anchor="middle" font-family="{FONT}" font-size="11" font-weight="700" fill="#FFFFFF">{i + 1}</text>'
                  f'<text x="{x + 36:.1f}" y="{top + 27}" font-family="{FONT}" font-size="15" font-weight="700" fill="{c["text"]}">{escape(name)}</text>'
                  f'<text font-family="{FONT}" font-size="12.5" fill="{c["muted"]}"><tspan x="{x + 14:.1f}" y="{top + 56}">{escape(sub[0])}</tspan><tspan x="{x + 14:.1f}" y="{top + 74}">{escape(sub[1])}</tspan></text>'
                  f'<line x1="{centre:.1f}" y1="{top + box_h}" x2="{centre:.1f}" y2="{y_fwd}" stroke="{c["grid"]}" stroke-width="2"/>')
    r = (y_back - y_fwd) / 2
    loop = f"M{x0},{y_fwd} H{x1} A{r},{r} 0 0 1 {x1},{y_back} H{x0} A{r},{r} 0 0 1 {x0},{y_fwd}"
    body = (heading(c, "How I ship infrastructure  ·  one loop, every change", y=30) + boxes
            + f'<path d="M{x0},{y_fwd} H{x1}" stroke="{c["grid"]}" stroke-width="3" fill="none"/>'
            f'<path d="M{x0},{y_fwd} H{x1}" class="flow" stroke="{c["accent2"]}" stroke-width="3" fill="none"/>'
            f'<path d="M{x1},{y_fwd} A{r},{r} 0 0 1 {x1},{y_back}" stroke="{c["grid"]}" stroke-width="2" fill="none"/>'
            f'<path d="M{x0},{y_back} A{r},{r} 0 0 1 {x0},{y_fwd}" stroke="{c["grid"]}" stroke-width="2" fill="none"/>'
            f'<path d="M{x1},{y_back} H{x0}" class="back" stroke="{c["muted"]}" stroke-width="2" fill="none"/>'
            f'<text x="{W / 2}" y="{y_back - 9}" text-anchor="middle" font-family="{FONT}" font-size="12" fill="{c["muted"]}">feedback: alerts and DR-drill results shape the next change ↺</text>'
            f'<circle r="7" fill="{c["accent"]}" class="rm-hide"><animateMotion dur="{dur}s" repeatCount="indefinite" path="{loop}"/></circle>')
    style = f"""
  .glow {{ opacity:0; animation: glow {dur}s linear infinite; }}
  @keyframes glow {{ 0% {{ opacity:1; }} 9% {{ opacity:0; }} 100% {{ opacity:0; }} }}
  .flow {{ stroke-dasharray: 8 10; animation: dash 1.2s linear infinite; }}
  .back {{ stroke-dasharray: 4 8; animation: dashback 1.6s linear infinite; }}
  @keyframes dash {{ to {{ stroke-dashoffset: -18; }} }}
  @keyframes dashback {{ to {{ stroke-dashoffset: 12; }} }}"""
    return frame(W, h, c, "Delivery loop: " + ", ".join(s[0] for s in STAGES) + ", then feedback to the next commit", body, style)


# ---------------------------------------------------------------- education
def education(cfg: dict, c: dict) -> str:
    items = cfg["education"]
    n = len(items)
    gap, x0, y0 = 16, 30, 54
    cw = (W - 2 * x0 - gap * (n - 1)) / n
    ch = 92
    h = y0 + ch + 24
    body = heading(c, "Education")
    for i, e in enumerate(items):
        x = x0 + i * (cw + gap)
        body += (f'<g class="card" style="animation-delay:{0.1 + i * 0.15:.2f}s">'
                 f'<rect x="{x:.1f}" y="{y0}" width="{cw:.1f}" height="{ch}" rx="14" fill="{c["card"]}" stroke="{c["stroke"]}"/>'
                 + orbit(x, y0, cw, ch, 14, offset=i * 3, seconds=7)
                 + f'<circle cx="{x + 46:.1f}" cy="{y0 + ch / 2}" r="26" fill="{c["bg1"]}" stroke="url(#shine)" stroke-width="2"/>'
                 + icon("grad", x + 32, y0 + ch / 2 - 14, 28, c["accent2"])
                 + f'<text x="{x + 90:.1f}" y="{y0 + 36}" font-family="{FONT}" font-size="20" font-weight="800" fill="{c["text"]}">{escape(e["degree"])}</text>'
                 f'<text x="{x + 90:.1f}" y="{y0 + 58}" font-family="{FONT}" font-size="14.5" font-weight="600" fill="{c["text"]}">{escape(e["school"])}</text>'
                 f'<text x="{x + 90:.1f}" y="{y0 + 77}" font-family="{FONT}" font-size="12.5" fill="{c["muted"]}">{escape(e["place"])} · {escape(e["years"])}</text></g>')
    style = """
  .card { animation: up .7s ease-out both; }
  @keyframes up { from { opacity: .2; transform: translateY(14px); } to { opacity: 1; transform: translateY(0); } }"""
    return frame(W, h, c, "Education: " + "; ".join(f'{e["degree"]}, {e["school"]}, {e["place"]}, {e["years"]}' for e in items), body, style)


# ---------------------------------------------------------------- quote
def wrap(text: str, width: int) -> list[str]:
    words, lines, cur = text.split(), [], ""
    for wd in words:
        if len(cur) + len(wd) + 1 > width and cur:
            lines.append(cur)
            cur = wd
        else:
            cur = f"{cur} {wd}".strip()
    return lines + [cur]


def pick_quote(cfg: dict, today: date) -> dict:
    quotes = cfg["quotes"]
    return quotes[today.toordinal() % len(quotes)]


def quote(cfg: dict, c: dict, today: date) -> str:
    q = pick_quote(cfg, today)
    lines = wrap(q["text"], 70)
    h = 92 + len(lines) * 32
    body = (f'<text x="46" y="92" font-family="Georgia, serif" font-size="96" fill="{c["accent"]}" opacity="0.35">“</text>'
            + "".join(f'<text x="{W / 2}" y="{58 + i * 32}" text-anchor="middle" class="q" font-family="{FONT}" font-size="23" '
                      f'font-style="italic" fill="{c["text"]}">{escape(l)}</text>' for i, l in enumerate(lines))
            + f'<text x="{W / 2}" y="{58 + len(lines) * 32 + 8}" text-anchor="middle" class="a" font-family="{FONT}" font-size="14.5" '
              f'fill="{c["accent2"]}">— {escape(q["author"])} · {escape(q["source"])}</text>'
            + f'<text x="{W - 30}" y="{h - 14}" text-anchor="end" font-family="{FONT}" font-size="11" fill="{c["muted"]}">quote of the day · changes daily</text>')
    style = """
  .q { animation: fadein 1.2s ease-out both; }
  .a { animation: fadein 1.2s ease-out .8s both; }
  @keyframes fadein { from { opacity: .2; } to { opacity: 1; } }"""
    return frame(W, h, c, f'"{q["text"]}" — {q["author"]}, {q["source"]}', body, style)


# ---------------------------------------------------------------- theme switcher chips
def chip(name: str, active: bool = False) -> str:
    """Small pill for the README theme switcher: three accent dots and the theme name."""
    auto = name == "auto"
    c = PALETTES["dark" if auto else name]
    label = "Auto" if auto else LABELS[name]
    w, h = round(52 + 7.6 * len(label)), 28
    dots = ""
    if auto:  # half dark, half light: follows the viewer's setting
        dots = (f'<circle cx="16" cy="14" r="6.5" fill="{PALETTES["light"]["bg1"]}" stroke="{c["muted"]}"/>'
                f'<path d="M16,7.5 A6.5,6.5 0 0 1 16,20.5 z" fill="{c["grid"]}"/>'
                f'<circle cx="30" cy="14" r="4" fill="{c["accent"]}"/>')
    else:
        dots = "".join(f'<circle cx="{12 + i * 9}" cy="14" r="4" fill="{c[k]}"/>' for i, k in enumerate(("accent", "accent2", "accent3")))
    ring = c["accent2"] if active else c["stroke"]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" '
            f'aria-label="{escape(label)} theme{" (current)" if active else ""}"><title>{escape(label)} theme</title>'
            f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="13" fill="{c["bg1"]}" stroke="{ring}" stroke-width="{2 if active else 1}"/>'
            f'{dots}<text x="40" y="18.5" font-family="{FONT}" font-size="12.5" font-weight="{700 if active else 600}" fill="{c["text"]}">{escape(label)}</text></svg>\n')


# ---------------------------------------------------------------- main
MAKERS = {"banner": banner, "value": value_flow, "whoami": whoami, "impact": impact,
          "stack": stack, "pipeline": pipeline, "education": education}


def build(cfg: dict, out: Path, today: date | None = None, all_themes: bool = True) -> list[str]:
    """Write the README images (-dark/-light) and, with all_themes, one full set per theme for the theme pages."""
    today = today or date.today()
    out.mkdir(exist_ok=True)
    written = []
    for mode, palette in variants(cfg.get("theme", "auto")).items():
        for name, fn in MAKERS.items():
            (out / f"{name}-{mode}.svg").write_text(fn(cfg, palette), encoding="utf-8")
            written.append(f"{name}-{mode}.svg")
        (out / f"quote-{mode}.svg").write_text(quote(cfg, palette, today), encoding="utf-8")
        written.append(f"quote-{mode}.svg")
    if not all_themes:
        return written
    chips = out / "themes" / "chips"
    chips.mkdir(parents=True, exist_ok=True)
    for theme in ["auto", *LABELS]:
        for active in (False, True):
            rel = f"themes/chips/{theme}{'-active' if active else ''}.svg"
            (out / rel).write_text(chip(theme, active), encoding="utf-8")
            written.append(rel)
    for theme in LABELS:
        folder = out / "themes" / theme
        folder.mkdir(parents=True, exist_ok=True)
        palette = PALETTES[theme]
        for name, fn in MAKERS.items():
            (folder / f"{name}.svg").write_text(fn(cfg, palette), encoding="utf-8")
            written.append(f"themes/{theme}/{name}.svg")
        (folder / "quote.svg").write_text(quote(cfg, palette, today), encoding="utf-8")
        written.append(f"themes/{theme}/quote.svg")
    return written


def main() -> None:
    cfg = json.loads((ROOT / "profile.json").read_text(encoding="utf-8"))
    written = build(cfg, ROOT / "assets")
    print(f"Wrote {len(written)} images to assets/ (theme: {cfg.get('theme', 'auto')})")


if __name__ == "__main__":
    main()

"""Generate the animated banner and pipeline SVGs (dark and light) for the profile README.

Run:  python scripts/build_assets.py
Edit the PROFILE block below, re-run, commit the files in assets/.
Everything is self-hosted in this repo: no third-party image services that can
rate-limit or go offline.
"""

from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape

PROFILE = {
    "name": "Gaurang Patni",
    "title": "DevOps Engineer",
    "value": "Turning code into business value with reliable, cost-effective, highly available applications",
    "rotating": [
        "Terraform  ·  Cloud infrastructure as code  ·  Git",
        "CI/CD: Azure DevOps & GitHub Actions  ·  DevSecOps",
        "Python automation  ·  Monitoring  ·  Backup & DR",
    ],
}

THEMES = {
    "dark": {
        "bg1": "#0B1220", "bg2": "#0F2A4A", "text": "#F5F8FF", "muted": "#9FB3C8",
        "accent": "#2F9BFF", "accent2": "#22D3EE", "ok": "#3FB950", "grid": "#1E3A5F",
        "card": "#111C2E", "stroke": "#24486F",
    },
    "light": {
        "bg1": "#F4F8FF", "bg2": "#DCEBFF", "text": "#0B1F33", "muted": "#47607A",
        "accent": "#0A66C2", "accent2": "#0891B2", "ok": "#1A7F37", "grid": "#C4D9F2",
        "card": "#FFFFFF", "stroke": "#9CC3EE",
    },
}

FONT = "'Segoe UI', 'Helvetica Neue', Helvetica, Arial, sans-serif"
MONO = "'Cascadia Code', 'SFMono-Regular', Consolas, 'Liberation Mono', monospace"


def banner(theme: str) -> str:
    c = THEMES[theme]
    w, h = 1200, 300
    # Faint network grid with nodes that pulse: reads as "cloud infrastructure".
    nodes = [(80, 60), (190, 140), (120, 250), (320, 70), (1060, 50), (1150, 120), (930, 60), (1080, 190)]
    links = [(0, 1), (1, 2), (1, 3), (4, 5), (5, 6), (6, 7), (5, 7)]
    link_svg = "".join(
        f'<line x1="{nodes[a][0]}" y1="{nodes[a][1]}" x2="{nodes[b][0]}" y2="{nodes[b][1]}" '
        f'stroke="{c["grid"]}" stroke-width="1.5"/>' for a, b in links
    )
    node_svg = "".join(
        f'<circle cx="{x}" cy="{y}" r="4" fill="{c["accent2"]}" class="node" style="animation-delay:{i * 0.35:.2f}s"/>'
        for i, (x, y) in enumerate(nodes)
    )
    lines = PROFILE["rotating"]
    rot = ""
    for i, line in enumerate(lines):
        rot += (
            f'<text x="600" y="258" text-anchor="middle" class="rot r{i}" '
            f'font-family="{MONO}" font-size="19" fill="{c["accent2"]}">{escape(line)}</text>'
        )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(PROFILE['name'])}, {escape(PROFILE['title'])}. {escape(PROFILE['value'])}">
<title>{escape(PROFILE['name'])} – {escape(PROFILE['title'])}</title>
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="{c['bg1']}"/><stop offset="1" stop-color="{c['bg2']}"/>
  </linearGradient>
  <linearGradient id="shine" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="{c['accent']}"/><stop offset="0.5" stop-color="{c['accent2']}"/><stop offset="1" stop-color="{c['accent']}"/>
  </linearGradient>
</defs>
<style>
  .node {{ animation: pulse 2.8s ease-in-out infinite; transform-box: fill-box; transform-origin: center; }}
  @keyframes pulse {{ 0%,100% {{ opacity:.35; transform: scale(1); }} 50% {{ opacity:1; transform: scale(1.8); }} }}
  .fade {{ animation: fadeup 1s ease-out; }}
  .d1 {{ animation-delay:.2s; }} .d2 {{ animation-delay:.7s; }}
  @keyframes fadeup {{ from {{ opacity:0; transform: translateY(12px); }} to {{ opacity:1; transform: translateY(0); }} }}
  .rot {{ opacity:0; animation: cycle 12s linear infinite; }}
  .r0 {{ opacity:1; }}
  .r0 {{ animation-delay: 0s; }} .r1 {{ animation-delay: 4s; }} .r2 {{ animation-delay: 8s; }}
  @keyframes cycle {{ 0% {{ opacity:0; }} 3% {{ opacity:1; }} 30% {{ opacity:1; }} 33.3% {{ opacity:0; }} 100% {{ opacity:0; }} }}
  .bar {{ animation: grow 1.4s ease-out; transform-box: fill-box; transform-origin: center; }}
  @keyframes grow {{ from {{ transform: scaleX(0); }} to {{ transform: scaleX(1); }} }}
  @media (prefers-reduced-motion: reduce) {{ .node,.fade,.rot,.bar {{ animation:none; }} }}
</style>
<rect width="{w}" height="{h}" rx="18" fill="url(#bg)"/>
<g>{link_svg}{node_svg}</g>
<text x="600" y="96" text-anchor="middle" class="fade d1" font-family="{FONT}" font-size="52" font-weight="700" fill="{c['text']}">{escape(PROFILE['name'])}</text>
<rect x="450" y="114" width="300" height="4" rx="2" fill="url(#shine)" class="bar"/>
<text x="600" y="156" text-anchor="middle" class="fade d2" font-family="{FONT}" font-size="27" font-weight="600" fill="{c['muted']}">{escape(PROFILE['title'])}</text>
<text x="600" y="202" text-anchor="middle" class="fade d2" font-family="{FONT}" font-size="18" font-style="italic" fill="{c['text']}">{escape(PROFILE['value'])}</text>
{rot}
</svg>
"""


STAGES = [
    ("Commit", ("feature branch,", "pull request")),
    ("PR checks", ("fmt · validate", "Checkov · tests")),
    ("Plan", ("Terraform plan", "dev + prod")),
    ("Approval", ("human gate", "before apply")),
    ("Apply", ("OIDC login,", "no stored secrets")),
    ("Monitor", ("Azure Monitor", "alerts to email")),
    ("Recover", ("backup + DR", "drill, RPO/RTO")),
]


def pipeline(theme: str) -> str:
    c = THEMES[theme]
    w, h = 1200, 238
    n = len(STAGES)
    gap = 16
    box_w = (w - 60 - gap * (n - 1)) / n
    box_h = 92
    top = 46
    y_fwd = top + box_h + 30          # forward track under the stages
    y_back = y_fwd + 44               # feedback track back to the start
    x0, x1 = 30, w - 30
    fwd_len = x1 - x0
    back_len = fwd_len
    arc_len = 3.1416 * (y_back - y_fwd) / 2
    total_len = fwd_len + back_len + 2 * arc_len
    dur = 9.0                          # seconds for one full loop
    fwd_share = fwd_len / total_len    # fraction of the loop spent going forward

    boxes = ""
    for i, (name, sub) in enumerate(STAGES):
        x = x0 + i * (box_w + gap)
        centre = x + box_w / 2
        # light each stage exactly when the pulse passes under it
        delay = (centre - x0) / fwd_len * fwd_share * dur
        boxes += f"""
<g class="stage" style="animation-delay:{delay:.2f}s">
  <rect x="{x:.1f}" y="{top}" width="{box_w:.1f}" height="{box_h}" rx="12" fill="{c['card']}" stroke="{c['stroke']}" stroke-width="1.5"/>
  <rect x="{x:.1f}" y="{top}" width="{box_w:.1f}" height="{box_h}" rx="12" fill="none" stroke="{c['accent2']}" stroke-width="2.5" class="glow" style="animation-delay:{delay:.2f}s"/>
  <circle cx="{x + 20:.1f}" cy="{top + 22}" r="9" fill="{c['accent']}"/>
  <text x="{x + 20:.1f}" y="{top + 26.5}" text-anchor="middle" font-family="{FONT}" font-size="11" font-weight="700" fill="#FFFFFF">{i + 1}</text>
  <text x="{x + 36:.1f}" y="{top + 27}" font-family="{FONT}" font-size="15" font-weight="700" fill="{c['text']}">{escape(name)}</text>
  <text font-family="{FONT}" font-size="12.5" fill="{c['muted']}"><tspan x="{x + 14:.1f}" y="{top + 56}">{escape(sub[0])}</tspan><tspan x="{x + 14:.1f}" y="{top + 74}">{escape(sub[1])}</tspan></text>
  <line x1="{centre:.1f}" y1="{top + box_h}" x2="{centre:.1f}" y2="{y_fwd}" stroke="{c['grid']}" stroke-width="2"/>
</g>"""
    r = (y_back - y_fwd) / 2
    loop = (f"M{x0},{y_fwd} H{x1} A{r},{r} 0 0 1 {x1},{y_back} "
            f"H{x0} A{r},{r} 0 0 1 {x0},{y_fwd}")
    fwd = f"M{x0},{y_fwd} H{x1}"
    back = f"M{x1},{y_back} H{x0}"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Delivery loop: {', '.join(s[0] for s in STAGES)}, then feedback to the next commit">
<title>How I ship infrastructure: {' → '.join(s[0] for s in STAGES)} → feedback</title>
<style>
  .glow {{ opacity:0; animation: glow {dur}s linear infinite; }}
  @keyframes glow {{ 0% {{ opacity:1; }} 9% {{ opacity:0; }} 100% {{ opacity:0; }} }}
  .flow {{ stroke-dasharray: 8 10; animation: dash 1.2s linear infinite; }}
  .back {{ stroke-dasharray: 4 8; animation: dashback 1.6s linear infinite; }}
  @keyframes dash {{ to {{ stroke-dashoffset: -18; }} }}
  @keyframes dashback {{ to {{ stroke-dashoffset: 12; }} }}
  @media (prefers-reduced-motion: reduce) {{ .glow,.flow,.back {{ animation:none; }} .pulse {{ display:none; }} }}
</style>
<rect width="{w}" height="{h}" rx="18" fill="{c['bg1']}"/>
<text x="30" y="30" font-family="{FONT}" font-size="15" font-weight="700" fill="{c['muted']}">HOW I SHIP INFRASTRUCTURE  ·  one loop, every change</text>
{boxes}
<path d="{fwd}" stroke="{c['grid']}" stroke-width="3" fill="none"/>
<path d="{fwd}" class="flow" stroke="{c['accent2']}" stroke-width="3" fill="none"/>
<path d="M{x1},{y_fwd} A{r},{r} 0 0 1 {x1},{y_back}" stroke="{c['grid']}" stroke-width="2" fill="none"/>
<path d="M{x0},{y_back} A{r},{r} 0 0 1 {x0},{y_fwd}" stroke="{c['grid']}" stroke-width="2" fill="none"/>
<path d="{back}" class="back" stroke="{c['muted']}" stroke-width="2" fill="none"/>
<text x="{w / 2}" y="{y_back - 9}" text-anchor="middle" font-family="{FONT}" font-size="12" fill="{c['muted']}">feedback: alerts and DR-drill results shape the next change ↺</text>
<circle r="7" fill="{c['accent']}" class="pulse">
  <animateMotion dur="{dur}s" repeatCount="indefinite" path="{loop}"/>
</circle>
</svg>
"""


def main() -> None:
    out = Path(__file__).resolve().parents[1] / "assets"
    out.mkdir(exist_ok=True)
    for theme in THEMES:
        (out / f"banner-{theme}.svg").write_text(banner(theme), encoding="utf-8")
        (out / f"pipeline-{theme}.svg").write_text(pipeline(theme), encoding="utf-8")
    print(f"Wrote banner and pipeline SVGs to {out}")


if __name__ == "__main__":
    main()

"""Build the live engineering dashboard (dark and light SVG) from public GitHub data.

Runs daily in GitHub Actions (.github/workflows/dashboard.yml) with the
workflow's own GITHUB_TOKEN: no personal token, no third-party stats service,
no rate-limited public instance. Every number is fetched, never typed by hand.
Colours follow profile.json -> "theme" (see scripts/themes.py).
Standard library only.

Local test without network:  python scripts/build_dashboard.py --sample
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from xml.sax.saxutils import escape

sys.path.insert(0, str(Path(__file__).resolve().parent))
from themes import FONT, variants  # noqa: E402
from build_assets import icon  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
API = "https://api.github.com"
HEAT_WEEKS = 20


# ---------------------------------------------------------------- GitHub API
class GitHub:
    def __init__(self, token: str | None):
        self.token = token
        self.calls = 0

    def _headers(self) -> dict:
        return {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "profile-dashboard",
            **({"Authorization": f"Bearer {self.token}"} if self.token else {}),
        }

    def get(self, path: str, params: dict | None = None) -> tuple[int, object]:
        url = API + path + ("?" + urllib.parse.urlencode(params) if params else "")
        self.calls += 1
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=self._headers()), timeout=30) as resp:
                return resp.status, json.loads(resp.read().decode() or "null")
        except urllib.error.HTTPError as err:
            if err.code in (404, 409):  # missing repo/file, or empty repo
                return err.code, None
            raise

    def graphql(self, query: str, variables: dict) -> dict | None:
        """GraphQL needs a token; returns None without one or on any error."""
        if not self.token:
            return None
        self.calls += 1
        req = urllib.request.Request(API + "/graphql", data=json.dumps({"query": query, "variables": variables}).encode(),
                                     headers={**self._headers(), "Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                body = json.loads(resp.read().decode())
                return None if body.get("errors") else body.get("data")
        except (urllib.error.URLError, ValueError):
            return None


CALENDAR = """query($login: String!) { user(login: $login) { contributionsCollection {
  contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } } } } }"""


def dashboard_repos(cfg: dict) -> list[str]:
    """Every project that build_projects.py has published (pipeline passed once), in profile.json order."""
    live_file = ROOT / "assets" / "projects-live.json"
    live = set(json.loads(live_file.read_text(encoding="utf-8"))) if live_file.exists() else set()
    return [p["repo"] for p in cfg["projects"] if p["repo"] in live]


def runs_path(user: str, repo: str, workflow: str | None) -> str:
    """Runs of the project's own pipeline, so a skipped deploy run can't hide it."""
    if workflow:
        return f"/repos/{user}/{repo}/actions/workflows/{workflow}/runs"
    return f"/repos/{user}/{repo}/actions/runs"


def parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def streaks(days: list[tuple[str, int]], today: date) -> tuple[int, int]:
    """(current, longest) streak of days with at least one contribution.

    The current streak may end yesterday: a streak isn't broken until today is over.
    """
    counts = {d: n for d, n in days}
    longest = run = 0
    for _, n in sorted(days):
        run = run + 1 if n > 0 else 0
        longest = max(longest, run)
    current = 0
    day = today if counts.get(today.isoformat(), 0) > 0 else today - timedelta(days=1)
    while counts.get(day.isoformat(), 0) > 0:
        current += 1
        day -= timedelta(days=1)
    return current, longest


def collect(gh: GitHub, cfg: dict, now: datetime) -> dict:
    user = cfg["username"]
    data: dict = {"generated": now}

    workflows = {p["repo"]: p.get("workflow") for p in cfg["projects"]}
    projects = []
    for repo in dashboard_repos(cfg):
        status, info = gh.get(f"/repos/{user}/{repo}")
        if status != 200:
            continue
        branch = info.get("default_branch", "main")
        _, runs = gh.get(runs_path(user, repo, workflows.get(repo)), {"branch": branch, "per_page": 1})
        run = (runs or {}).get("workflow_runs") or [{}]
        _, commits = gh.get(f"/repos/{user}/{repo}/commits", {"per_page": 1})
        _, release = gh.get(f"/repos/{user}/{repo}/releases/latest")
        projects.append({
            "name": repo,
            "ci": run[0].get("conclusion") or run[0].get("status") or "no runs",
            "last_commit": parse_time(commits[0]["commit"]["committer"]["date"]) if commits else None,
            "release": (release or {}).get("tag_name"),
        })
    data["projects"] = projects

    cal = gh.graphql(CALENDAR, {"login": user})
    days: list[tuple[str, int]] = []
    if cal and cal.get("user"):
        c = cal["user"]["contributionsCollection"]["contributionCalendar"]
        data["contributions"] = c["totalContributions"]
        days = [(d["date"], d["contributionCount"]) for w in c["weeks"] for d in w["contributionDays"]]
    else:
        data["contributions"] = None
    data["days"] = days
    data["streak"], data["longest"] = streaks(days, now.date()) if days else (0, 0)

    merged_since = (now - timedelta(days=90)).date().isoformat()
    _, search = gh.get("/search/issues", {"q": f"author:{user} is:pr is:merged merged:>={merged_since}"})
    data["prs_merged_90d"] = (search or {}).get("total_count", 0)

    data["dr"] = latest_restore_report(gh, user, cfg["dr_repo"])
    return data


def latest_restore_report(gh: GitHub, user: str, repo: str) -> dict | None:
    _, files = gh.get(f"/repos/{user}/{repo}/contents/reports")
    reports = sorted(f["name"] for f in files or [] if re.match(r"restore-test-\d{4}-\d{2}-\d{2}\.md$", f.get("name", "")))
    if not reports:
        return None
    _, file = gh.get(f"/repos/{user}/{repo}/contents/reports/{reports[-1]}")
    text = base64.b64decode(file["content"]).decode("utf-8") if file else ""
    return parse_restore_report(text, reports[-1])


def parse_restore_report(text: str, filename: str) -> dict:
    result = re.search(r"Result:\s*(PASS|FAIL)", text)
    rto = re.search(r"RTO[^|]*\|\s*(\d+)\s*min", text)
    rpo = re.search(r"RPO[^|]*\|\s*(\d+)\s*min", text)
    return {
        "date": filename[len("restore-test-"):-3],
        "result": result.group(1) if result else "UNKNOWN",
        "rto_min": int(rto.group(1)) if rto else None,
        "rpo_min": int(rpo.group(1)) if rpo else None,
    }


# ---------------------------------------------------------------- rendering
def ago(when: datetime | None, now: datetime) -> str:
    if not when:
        return "no commits"
    days = (now - when).days
    return "today" if days == 0 else "1 day ago" if days == 1 else f"{days} days ago"


def ci_pill(state: str, c: dict) -> tuple[str, str]:
    return {
        "success": ("passing", c["ok"]),
        "failure": ("failing", c["bad"]),
        "cancelled": ("cancelled", c["warn"]),
        "in_progress": ("running", c["warn"]),
        "queued": ("queued", c["warn"]),
    }.get(state, (state, c["none"]))


def tile(i: int, x: float, y: int, w: float, ic: str, label: str, value: str, note: str, c: dict, color: str | None = None,
         ring: float | None = None) -> str:
    d = 0.15 + i * 0.12
    out = (f'<g class="tile" style="animation-delay:{d:.2f}s">'
           f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="112" rx="14" fill="{c["card"]}" stroke="{c["stroke"]}"/>'
           f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="3" rx="1.5" fill="url(#shine)" opacity="0.9"/>'
           f'<circle cx="{x + 30:.1f}" cy="{y + 32}" r="16" fill="{c["bg1"]}" stroke="{c["stroke"]}"/>'
           + icon(ic, x + 20, y + 22, 20, c["accent2"])
           + f'<text x="{x + 54:.1f}" y="{y + 37}" font-family="{FONT}" font-size="11.5" font-weight="700" fill="{c["muted"]}" letter-spacing="0.8">{escape(label.upper())}</text>'
           f'<text x="{x + 18:.1f}" y="{y + 80}" font-family="{FONT}" font-size="32" font-weight="800" fill="{color or c["text"]}">{escape(value)}</text>'
           f'<text x="{x + 18:.1f}" y="{y + 101}" font-family="{FONT}" font-size="11.5" fill="{c["muted"]}">{escape(note)}</text>')
    if ring is not None:
        cx, cy, r = x + w - 38, y + 70, 22
        circ = 2 * 3.1416 * r
        out += (f'<circle cx="{cx:.1f}" cy="{cy}" r="{r}" fill="none" stroke="{c["grid"]}" stroke-width="6"/>'
                f'<circle cx="{cx:.1f}" cy="{cy}" r="{r}" fill="none" stroke="{color or c["ok"]}" stroke-width="6" stroke-linecap="round" '
                f'stroke-dasharray="{circ * ring:.1f} {circ:.1f}" transform="rotate(-90 {cx:.1f} {cy})" class="ring" style="--len:{circ * ring:.1f}"/>')
    return out + "</g>"


def heat_start(end: date) -> date:
    """Sunday that starts the first column, so the last column holds `end`."""
    return end - timedelta(days=(end.weekday() + 1) % 7 + 7 * (HEAT_WEEKS - 1))


def heat_level(n: int, peak: int) -> int:
    if n <= 0:
        return 0
    return min(4, 1 + int(3 * n / max(peak, 1)))


def render(data: dict, c: dict, theme_name: str) -> str:
    now = data["generated"]
    w = 1200
    body = ""
    # header
    stamp = now.strftime("%d %b %Y, %H:%M UTC")
    body += (f'<circle cx="40" cy="34" r="6" fill="{c["ok"]}" class="live"/><circle cx="40" cy="34" r="6" fill="none" stroke="{c["ok"]}" class="halo"/>'
             f'<text x="56" y="39" font-family="{FONT}" font-size="15" font-weight="800" fill="{c["text"]}" letter-spacing="0.6">LIVE ENGINEERING DASHBOARD</text>'
             f'<text x="{w - 30}" y="39" text-anchor="end" font-family="{FONT}" font-size="12" fill="{c["muted"]}">'
             f'updated {stamp} · built by GitHub Actions from public data</text>'
             f'<rect x="30" y="54" width="{w - 60}" height="2" fill="url(#shine)" class="sweep"/>')

    # tiles
    projects = data["projects"]
    green = sum(1 for p in projects if p["ci"] == "success")
    if projects:
        pipe = (f"{green}/{len(projects)}", "repos passing", c["ok"] if green == len(projects) else c["bad"], green / len(projects))
    else:
        pipe = ("—", "first project in build", c["none"], None)
    contrib = data.get("contributions")
    dr = data.get("dr")
    if dr:
        dr_note = " · ".join(b for b in [f"RTO {dr['rto_min']} min" if dr["rto_min"] is not None else "", f"on {dr['date']}"] if b)
        dr_t = (dr["result"], dr_note, c["ok"] if dr["result"] == "PASS" else c["bad"])
    else:
        dr_t = ("—", "first drill pending", c["none"])
    tiles = [
        ("pipeline", "Pipelines", pipe[0], pipe[1], pipe[2], pipe[3]),
        ("calendar", "Contributions", "—" if contrib is None else str(contrib), "last 12 months", None, None),
        ("flame", "Current streak", f'{data.get("streak", 0)} d', f'longest {data.get("longest", 0)} days', c["warn"] if data.get("streak") else None, None),
        ("merge", "PRs merged", str(data["prs_merged_90d"]), "last 90 days", None, None),
        ("shield", "Last DR drill", dr_t[0], dr_t[1], dr_t[2], None),
    ]
    gap, x0, y0 = 15, 30, 72
    tw = (w - 2 * x0 - gap * 4) / 5
    for i, (ic, label, value, note, color, ring) in enumerate(tiles):
        body += tile(i, x0 + i * (tw + gap), y0, tw, ic, label, value, note, c, color, ring)

    # projects
    y = 222
    body += f'<text x="30" y="{y}" font-family="{FONT}" font-size="12.5" font-weight="700" fill="{c["muted"]}" letter-spacing="0.8">PROJECTS</text>'
    if not projects:
        body += (f'<g class="tile" style="animation-delay:.8s"><rect x="30" y="{y + 14}" width="640" height="56" rx="12" fill="{c["card"]}" stroke="{c["stroke"]}" stroke-dasharray="5 5"/>'
                 + icon("rocket", 48, y + 30, 22, c["accent2"])
                 + f'<text x="82" y="{y + 39}" font-family="{FONT}" font-size="13.5" font-weight="600" fill="{c["text"]}">Projects appear here once their pipelines pass.</text>'
                 f'<text x="82" y="{y + 57}" font-family="{FONT}" font-size="12" fill="{c["muted"]}">Each one is checked daily: CI status, last commit and latest release.</text></g>')
    rh = 36 if len(projects) <= 6 else 28        # rows get tighter once the list grows past six
    pitch = rh + 8
    mid = rh / 2
    for i, p in enumerate(projects):
        ry = y + 14 + i * pitch
        label, color = ci_pill(p["ci"], c)
        body += (f'<g class="tile" style="animation-delay:{0.8 + i * 0.08:.2f}s">'
                 f'<rect x="30" y="{ry}" width="640" height="{rh}" rx="10" fill="{c["card"]}" stroke="{c["stroke"]}"/>'
                 f'<circle cx="48" cy="{ry + mid:g}" r="4.5" fill="{color}"/>'
                 f'<text x="62" y="{ry + mid + 5:g}" font-family="{FONT}" font-size="14" font-weight="600" fill="{c["text"]}">{escape(p["name"])}</text>'
                 f'<rect x="366" y="{ry + mid - 10:g}" width="92" height="20" rx="10" fill="{color}"/>'
                 f'<text x="412" y="{ry + mid + 4:g}" text-anchor="middle" font-family="{FONT}" font-size="11.5" font-weight="700" fill="{c["bg1"]}">CI {escape(label)}</text>'
                 f'<text x="474" y="{ry + mid + 5:g}" font-family="{FONT}" font-size="12" fill="{c["muted"]}">{escape(ago(p["last_commit"], now))}</text>'
                 f'<text x="654" y="{ry + mid + 5:g}" text-anchor="end" font-family="{FONT}" font-size="12" font-weight="600" fill="{c["accent"]}">{escape(p["release"] or "no release yet")}</text></g>')

    # contribution heatmap, last HEAT_WEEKS weeks
    hx, hy, cell, cg = 700, y + 14, 18, 4
    body += f'<text x="{hx}" y="{y}" font-family="{FONT}" font-size="12.5" font-weight="700" fill="{c["muted"]}" letter-spacing="0.8">CONTRIBUTIONS · LAST {HEAT_WEEKS} WEEKS</text>'
    days = data.get("days") or []
    counts = dict(days)
    end = now.date()
    start = heat_start(end)
    peak = max([n for _, n in days] or [1])
    for wk in range(HEAT_WEEKS):
        for dow in range(7):
            day = start + timedelta(days=wk * 7 + dow)
            if day > end:
                continue
            lvl = heat_level(counts.get(day.isoformat(), 0), peak)
            body += (f'<rect x="{hx + wk * (cell + cg)}" y="{hy + dow * (cell + cg)}" width="{cell}" height="{cell}" rx="4" '
                     f'fill="{c[f"heat{lvl}"]}" class="cell" style="animation-delay:{0.9 + wk * 0.04 + dow * 0.01:.2f}s">'
                     f'<title>{day.isoformat()}: {counts.get(day.isoformat(), 0)}</title></rect>')
    ly = hy + 7 * (cell + cg) + 14
    body += f'<text x="{hx}" y="{ly}" font-family="{FONT}" font-size="11" fill="{c["muted"]}">less</text>'
    for lvl in range(5):
        body += f'<rect x="{hx + 32 + lvl * 16}" y="{ly - 10}" width="12" height="12" rx="3" fill="{c[f"heat{lvl}"]}"/>'
    body += f'<text x="{hx + 116}" y="{ly}" font-family="{FONT}" font-size="11" fill="{c["muted"]}">more</text>'

    rows = max(len(projects), 2)
    h = max(y + 14 + rows * pitch + 30, ly + 24)
    style = f"""
  .live {{ animation: blink 1.6s ease-in-out infinite; }}
  .halo {{ animation: halo 1.6s ease-out infinite; transform-box: fill-box; transform-origin: center; }}
  @keyframes blink {{ 50% {{ opacity:.35; }} }}
  @keyframes halo {{ 0% {{ opacity:.8; transform: scale(1); }} 100% {{ opacity:0; transform: scale(2.6); }} }}
  .tile {{ animation: up .7s ease-out both; }}
  @keyframes up {{ from {{ opacity:.2; transform: translateY(12px); }} to {{ opacity:1; transform: translateY(0); }} }}
  .ring {{ stroke-dashoffset: 0; animation: draw 1.6s ease-out .6s both; }}
  @keyframes draw {{ from {{ stroke-dashoffset: var(--len); }} to {{ stroke-dashoffset: 0; }} }}
  .cell {{ animation: pop .5s ease-out both; transform-box: fill-box; transform-origin: center; }}
  @keyframes pop {{ 0% {{ opacity:.2; transform: scale(.3); }} 70% {{ opacity:1; transform: scale(1.12); }} 100% {{ transform: scale(1); }} }}
  .sweep {{ animation: sweep 4s ease-in-out infinite; }}
  @keyframes sweep {{ 0%,100% {{ opacity:.35; }} 50% {{ opacity:1; }} }}
  @media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; }} }}"""
    label = (f"Live engineering dashboard, updated {stamp}: pipelines {pipe[0]}, contributions {tiles[1][2]}, "
             f"current streak {tiles[2][2]}, PRs merged {tiles[3][2]}, last DR drill {dr_t[0]}")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(label, {chr(34): "&quot;"})}">
<title>{escape(label)}</title>
<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{c['bg1']}"/><stop offset="1" stop-color="{c['bg2']}"/></linearGradient>
<linearGradient id="shine" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{c['accent']}"/><stop offset="0.5" stop-color="{c['accent2']}"/><stop offset="1" stop-color="{c['accent3']}"/></linearGradient></defs>
<style>{style}</style>
<rect width="{w}" height="{h}" rx="18" fill="url(#bg)"/>
<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="18" fill="none" stroke="{c['stroke']}" opacity="0.7"/>
{body}
</svg>
"""


def sample_data(cfg: dict, now: datetime) -> dict:
    import random
    rnd = random.Random(7)
    days = [((now.date() - timedelta(days=i)).isoformat(), rnd.choice([0, 0, 1, 2, 3, 5, 8])) for i in range(365)]
    cur, longest = streaks(days, now.date())
    return {"generated": now, "contributions": sum(n for _, n in days), "days": days, "streak": cur, "longest": longest,
            "prs_merged_90d": 14, "dr": {"date": "2026-11-30", "result": "PASS", "rto_min": 38, "rpo_min": 412},
            "projects": [{"name": p["repo"], "ci": "success", "last_commit": now - timedelta(days=2 + i), "release": "v1.0.0"}
                         for i, p in enumerate(cfg["projects"][:6])]}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample", action="store_true", help="render with sample data, no network")
    args = parser.parse_args()
    now = datetime.now(timezone.utc).replace(second=0, microsecond=0)
    cfg = json.loads((ROOT / "profile.json").read_text(encoding="utf-8"))
    if args.sample:
        data = sample_data(cfg, now)
    else:
        gh = GitHub(os.environ.get("GITHUB_TOKEN"))
        data = collect(gh, cfg, now)
        print(f"GitHub API calls: {gh.calls}")
    theme = cfg.get("theme", "auto")
    out = ROOT / "assets"
    out.mkdir(exist_ok=True)
    for mode, palette in variants(theme).items():
        (out / f"dashboard-{mode}.svg").write_text(render(data, palette, theme), encoding="utf-8")
    print("Dashboard written:", json.dumps({k: v for k, v in data.items() if k not in ("generated", "projects", "days")}, default=str))


if __name__ == "__main__":
    sys.exit(main())

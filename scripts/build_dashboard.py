"""Build the live engineering dashboard (dark and light SVG) from public GitHub data.

Runs daily in GitHub Actions (.github/workflows/dashboard.yml) with the
workflow's own GITHUB_TOKEN, so there is no personal token, no third-party
service and no rate-limited public instance. Every number is fetched, never
typed by hand. Standard library only.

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
from datetime import datetime, timedelta, timezone
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
API = "https://api.github.com"
WEEKS = 12

THEMES = {
    "dark": {"bg": "#0B1220", "card": "#111C2E", "stroke": "#24486F", "text": "#F5F8FF",
             "muted": "#9FB3C8", "accent": "#2F9BFF", "accent2": "#22D3EE",
             "ok": "#3FB950", "bad": "#F85149", "warn": "#D29922", "none": "#6E7F94"},
    "light": {"bg": "#F4F8FF", "card": "#FFFFFF", "stroke": "#9CC3EE", "text": "#0B1F33",
              "muted": "#47607A", "accent": "#0A66C2", "accent2": "#0891B2",
              "ok": "#1A7F37", "bad": "#CF222E", "warn": "#9A6700", "none": "#6E7781"},
}
FONT = "'Segoe UI', 'Helvetica Neue', Helvetica, Arial, sans-serif"


# ---------------------------------------------------------------- GitHub API
class GitHub:
    def __init__(self, token: str | None):
        self.token = token
        self.calls = 0

    def get(self, path: str, params: dict | None = None) -> tuple[int, object]:
        url = API + path + ("?" + urllib.parse.urlencode(params) if params else "")
        req = urllib.request.Request(url, headers={
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "profile-dashboard",
            **({"Authorization": f"Bearer {self.token}"} if self.token else {}),
        })
        self.calls += 1
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return resp.status, json.loads(resp.read().decode() or "null")
        except urllib.error.HTTPError as err:
            if err.code in (404, 409):  # missing repo/file, or empty repo
                return err.code, None
            raise


def dashboard_repos(cfg: dict) -> list[str]:
    """Featured projects that build_projects.py has published (pipeline passed once)."""
    live_file = ROOT / "assets" / "projects-live.json"
    live = set(json.loads(live_file.read_text(encoding="utf-8"))) if live_file.exists() else set()
    return [p["repo"] for p in cfg["projects"] if p.get("featured") and p["repo"] in live]


def parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def collect(gh: GitHub, cfg: dict, now: datetime) -> dict:
    user = cfg["username"]
    _, profile = gh.get(f"/users/{user}")
    data: dict = {"generated": now, "public_repos": (profile or {}).get("public_repos", 0)}

    projects = []
    for repo in dashboard_repos(cfg):
        status, info = gh.get(f"/repos/{user}/{repo}")
        if status != 200:
            projects.append({"name": repo, "exists": False})
            continue
        branch = info.get("default_branch", "main")
        _, runs = gh.get(f"/repos/{user}/{repo}/actions/runs", {"branch": branch, "per_page": 1})
        run = (runs or {}).get("workflow_runs") or [{}]
        _, commits = gh.get(f"/repos/{user}/{repo}/commits", {"per_page": 1})
        _, release = gh.get(f"/repos/{user}/{repo}/releases/latest")
        projects.append({
            "name": repo,
            "exists": True,
            "ci": run[0].get("conclusion") or run[0].get("status") or "no runs",
            "last_commit": parse_time(commits[0]["commit"]["committer"]["date"]) if commits else None,
            "release": (release or {}).get("tag_name"),
        })
    data["projects"] = projects

    since = now - timedelta(weeks=WEEKS)
    weekly = [0] * WEEKS
    _, repos = gh.get(f"/users/{user}/repos", {"type": "owner", "per_page": 100})
    for repo in repos or []:
        if repo.get("fork") or repo["name"] == user:
            continue  # skip forks and the profile repo (bot updates)
        for page in (1, 2, 3):
            _, commits = gh.get(f"/repos/{user}/{repo['name']}/commits",
                                {"author": user, "since": since.isoformat(), "per_page": 100, "page": page})
            for c in commits or []:
                age_weeks = (now - parse_time(c["commit"]["author"]["date"])).days // 7
                if 0 <= age_weeks < WEEKS:
                    weekly[WEEKS - 1 - age_weeks] += 1
            if not commits or len(commits) < 100:
                break
    data["weekly_commits"] = weekly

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


def tile(x: int, y: int, w: int, label: str, value: str, note: str, c: dict, color: str | None = None) -> str:
    return f"""
  <rect x="{x}" y="{y}" width="{w}" height="96" rx="12" fill="{c['card']}" stroke="{c['stroke']}"/>
  <text x="{x + 16}" y="{y + 26}" font-family="{FONT}" font-size="12" font-weight="600" fill="{c['muted']}" letter-spacing="0.6">{escape(label.upper())}</text>
  <text x="{x + 16}" y="{y + 62}" font-family="{FONT}" font-size="30" font-weight="700" fill="{color or c['text']}">{escape(value)}</text>
  <text x="{x + 16}" y="{y + 84}" font-family="{FONT}" font-size="12" fill="{c['muted']}">{escape(note)}</text>"""


def render(data: dict, theme: str) -> str:
    c = THEMES[theme]
    now = data["generated"]
    w = 1200
    dr = data.get("dr")
    if dr:
        dr_value = dr["result"]
        dr_color = c["ok"] if dr["result"] == "PASS" else c["bad"]
        bits = [f"RTO {dr['rto_min']} min" if dr["rto_min"] is not None else "", f"on {dr['date']}"]
        dr_note = " · ".join(b for b in bits if b)
    else:
        dr_value, dr_color, dr_note = "—", c["none"], "first drill pending"

    live = [p for p in data["projects"] if p["exists"]]
    green = sum(1 for p in live if p["ci"] == "success")
    if live:
        pipe_value = f"{green}/{len(live)}"
        pipe_color = c["ok"] if green == len(live) else c["bad"]
        pipe_note = "featured repos green"
    else:
        pipe_value, pipe_color, pipe_note = "—", c["none"], "first project in build"
    tiles = [
        ("Pipelines", pipe_value, pipe_note, pipe_color),
        ("Commits", str(sum(data["weekly_commits"])), f"last {WEEKS} weeks", None),
        ("PRs merged", str(data["prs_merged_90d"]), "last 90 days", None),
        ("Last DR drill", dr_value, dr_note, dr_color),
    ]
    tw, gap, x0, y0 = 276, 12, 30, 58
    body = "".join(tile(x0 + i * (tw + gap), y0, tw, *t[:3], c, t[3]) for i, t in enumerate(tiles))

    # Project status table
    y = 186
    body += f'<text x="30" y="{y}" font-family="{FONT}" font-size="13" font-weight="700" fill="{c["muted"]}" letter-spacing="0.6">FEATURED PROJECTS</text>'
    if not data["projects"]:
        body += (f'<rect x="30" y="{y + 14}" width="700" height="36" rx="10" fill="{c["card"]}" stroke="{c["stroke"]}"/>'
                 f'<text x="46" y="{y + 37}" font-family="{FONT}" font-size="13" fill="{c["muted"]}">'
                 f'Projects appear here once their pipelines pass.</text>')
    for i, p in enumerate(data["projects"]):
        ry = y + 14 + i * 44
        body += f'<rect x="30" y="{ry}" width="700" height="36" rx="10" fill="{c["card"]}" stroke="{c["stroke"]}"/>'
        body += f'<text x="46" y="{ry + 23}" font-family="{FONT}" font-size="14" font-weight="600" fill="{c["text"]}">{escape(p["name"])}</text>'
        if not p["exists"]:
            body += f'<text x="714" y="{ry + 23}" text-anchor="end" font-family="{FONT}" font-size="12" fill="{c["muted"]}">coming soon</text>'
            continue
        label, color = ci_pill(p["ci"], c)
        body += (f'<rect x="388" y="{ry + 8}" width="92" height="20" rx="10" fill="{color}"/>'
                 f'<text x="434" y="{ry + 22}" text-anchor="middle" font-family="{FONT}" font-size="11.5" font-weight="700" fill="#FFFFFF">CI {escape(label)}</text>')
        body += f'<text x="496" y="{ry + 23}" font-family="{FONT}" font-size="12" fill="{c["muted"]}">{escape(ago(p["last_commit"], now))}</text>'
        body += f'<text x="714" y="{ry + 23}" text-anchor="end" font-family="{FONT}" font-size="12" font-weight="600" fill="{c["accent"]}">{escape(p["release"] or "no release yet")}</text>'

    # Weekly activity bars
    bx, by, bw, bh = 760, 200, 410, 96
    peak = max(data["weekly_commits"]) or 1
    body += f'<text x="{bx}" y="186" font-family="{FONT}" font-size="13" font-weight="700" fill="{c["muted"]}" letter-spacing="0.6">COMMITS PER WEEK · LAST {WEEKS} WEEKS</text>'
    slot = bw / WEEKS
    for i, n in enumerate(data["weekly_commits"]):
        hgt = max(3, n / peak * bh)
        x = bx + i * slot + 4
        body += (f'<rect x="{x:.1f}" y="{by + bh - hgt:.1f}" width="{slot - 8:.1f}" height="{hgt:.1f}" rx="4" fill="{c["accent2"]}">'
                 f'<title>{n} commits</title></rect>')
    rows = max(len(data["projects"]), 1)
    h = max(y + 14 + rows * 44 + 34, by + bh + 46)
    stamp = now.strftime("%d %b %Y, %H:%M UTC")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Live engineering dashboard, updated {stamp}">
<title>Live engineering dashboard – updated {stamp}</title>
<style>
  .live {{ animation: blink 1.6s ease-in-out infinite; }}
  @keyframes blink {{ 50% {{ opacity:.25; }} }}
  @media (prefers-reduced-motion: reduce) {{ .live {{ animation:none; }} }}
</style>
<rect width="{w}" height="{h}" rx="18" fill="{c['bg']}"/>
<circle cx="40" cy="32" r="6" fill="{c['ok']}" class="live"/>
<text x="54" y="37" font-family="{FONT}" font-size="15" font-weight="700" fill="{c['text']}">LIVE ENGINEERING DASHBOARD</text>
<text x="{w - 30}" y="37" text-anchor="end" font-family="{FONT}" font-size="12" fill="{c['muted']}">updated {stamp} by GitHub Actions · public GitHub data only</text>
{body}
</svg>
"""


SAMPLE = {
    "weekly_commits": [0, 2, 5, 3, 8, 6, 4, 9, 7, 5, 11, 6],
    "prs_merged_90d": 14,
    "dr": {"date": "2026-11-30", "result": "PASS", "rto_min": 38, "rpo_min": 412},
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample", action="store_true", help="render with sample data, no network")
    args = parser.parse_args()
    now = datetime.now(timezone.utc).replace(second=0, microsecond=0)
    cfg = json.loads((ROOT / "profile.json").read_text(encoding="utf-8"))

    if args.sample:
        data = dict(SAMPLE, generated=now, projects=[
            {"name": p["repo"], "exists": True, "ci": "success",
             "last_commit": now - timedelta(days=2 + i), "release": "v1.0.0"}
            for i, p in enumerate(q for q in cfg["projects"] if q.get("featured"))
        ])
    else:
        gh = GitHub(os.environ.get("GITHUB_TOKEN"))
        data = collect(gh, cfg, now)
        print(f"GitHub API calls: {gh.calls}")

    out = ROOT / "assets"
    out.mkdir(exist_ok=True)
    for theme in THEMES:
        (out / f"dashboard-{theme}.svg").write_text(render(data, theme), encoding="utf-8")
    print("Dashboard written:", json.dumps({k: v for k, v in data.items() if k not in ("generated", "projects")}, default=str))


if __name__ == "__main__":
    sys.exit(main())

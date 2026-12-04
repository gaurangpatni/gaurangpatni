"""Animated diagrams for the expandable README sections.

  gates        Engineering standards: two changes meet the same gates; one reaches main, one is stopped
  capability   Capability map: which job delivered which capability (evidence, not self-rating)
  caf          Cloud Adoption Framework: the four phases and the three continuous disciplines
  landing      Landing zone hierarchy: management groups, with policy flowing down
  network      Hub-and-spoke network: where traffic is allowed to go
  waf          Well-Architected pillars and what I check for each

Imported by build_assets.py, which writes every diagram in every theme.
Moving parts use SMIL (works inside GitHub's <img> SVGs) and carry the
rm-hide class, so visitors who ask for reduced motion get a still diagram.
"""

from __future__ import annotations

from xml.sax.saxutils import escape

from build_assets import FONT, W, frame, heading, icon, orbit

LOOP = 9.0  # seconds for one pass of the gates animation


def text(x: float, y: float, s: str, c: dict, size: float = 13, color: str = "text", weight: int = 400,
         anchor: str = "start", extra: str = "") -> str:
    return (f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" font-family="{FONT}" font-size="{size}" '
            f'font-weight="{weight}" fill="{c[color] if color in c else color}"{extra}>{escape(s)}</text>')


def box(x: float, y: float, w: float, h: float, c: dict, fill: str = "card", stroke: str = "stroke", rx: int = 10, extra: str = "") -> str:
    return (f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="{c[fill]}" '
            f'stroke="{c[stroke] if stroke in c else stroke}"{extra}/>')


def at(t: float) -> float:
    """Clamp a keyTime into (0, 1)."""
    return min(max(t, 0.001), 0.999)


def packet(path: str, c: dict, dur: float, begin: float = 0, color: str = "accent2", r: float = 5) -> str:
    return (f'<circle r="{r}" fill="{c[color]}" class="rm-hide"><animateMotion dur="{dur}s" begin="{begin:.2f}s" '
            f'repeatCount="indefinite" path="{path}"/></circle>')


# ---------------------------------------------------------------- engineering standards
GATES = [
    ("lock", "Branch rules", "no direct push"),
    ("check", "fmt · validate", "Terraform hygiene"),
    ("shield", "Checkov · Trivy", "security scan"),
    ("money", "Cost estimate", "before merge"),
    ("eye", "Secret scan", "push protection"),
    ("key", "Approval", "a person signs off"),
]


def gates(cfg: dict, c: dict) -> str:
    h = 330
    x0, x1 = 120, 1040
    lanes = (175, 255)
    gx = [x0 + 110 + i * 135 for i in range(len(GATES))]
    blocked_at = 2  # the risky change stops at the security scan
    body = heading(c, "Every change passes the same gates")
    # start and end
    body += (box(30, 145, 150, 140, c, rx=14) + icon("merge", 46, 160, 22, c["accent2"])
             + text(76, 177, "Pull request", c, 14, weight=700)
             + text(46, 205, "compliant change", c, 11.5, "ok") + text(46, 285 - 26, "risky change", c, 11.5, "bad")
             + box(1050, 145, 120, 140, c, rx=14, stroke="ok") + icon("cloud", 1066, 160, 22, c["ok"])
             + text(1096, 177, "main", c, 14, weight=700)
             + text(1066, 205, "deployed with", c, 11.5, "muted") + text(1066, 222, "OIDC, no stored", c, 11.5, "muted")
             + text(1066, 239, "secrets", c, 11.5, "muted"))
    # lanes
    for y, col in zip(lanes, ("ok", "bad")):
        body += f'<line x1="{180}" y1="{y}" x2="{1050}" y2="{y}" stroke="{c["grid"]}" stroke-width="3" stroke-linecap="round"/>'
    # gates
    for i, ((ic, name, sub), x) in enumerate(zip(GATES, gx)):
        body += (f'<rect x="{x - 2}" y="120" width="4" height="170" rx="2" fill="{c["stroke"]}"/>'
                 + f'<circle cx="{x}" cy="102" r="17" fill="{c["bg1"]}" stroke="{c["accent"]}" stroke-width="1.5"/>'
                 + icon(ic, x - 10, 92, 20, c["accent2"])
                 + text(x, 72, name, c, 12.5, weight=700, anchor="middle")
                 + text(x, 306, sub, c, 11, "muted", anchor="middle"))
        # green tick on the upper lane when the good change passes
        t = 0.08 + 0.72 * (x - x0) / (x1 - x0)
        body += (f'<g opacity="1"><circle cx="{x}" cy="{lanes[0]}" r="10" fill="{c["ok"]}"/>'
                 f'<path d="M{x - 4.5},{lanes[0]} l3,3 l6,-6.5" stroke="{c["bg1"]}" stroke-width="2.2" fill="none" stroke-linecap="round"/>'
                 f'<animate attributeName="opacity" values="0;0;1;1;0" keyTimes="0;{at(t):.3f};{at(t + 0.02):.3f};0.96;1" dur="{LOOP}s" repeatCount="indefinite"/></g>')
    # the good change: start -> main
    tg = 0.8
    body += (f'<circle cy="{lanes[0]}" r="9" fill="{c["ok"]}" stroke="{c["bg1"]}" stroke-width="2" class="rm-hide">'
             f'<animate attributeName="cx" values="{x0};{x1};{x1}" keyTimes="0;{tg};1" dur="{LOOP}s" repeatCount="indefinite"/>'
             f'<animate attributeName="opacity" values="1;1;0" keyTimes="0;0.9;1" dur="{LOOP}s" repeatCount="indefinite"/></circle>')
    # the risky change: stopped at the security scan
    xb = gx[blocked_at]
    tb = 0.08 + 0.72 * (xb - x0) / (x1 - x0) + 0.1
    body += (f'<circle cy="{lanes[1]}" r="9" fill="{c["bad"]}" stroke="{c["bg1"]}" stroke-width="2" class="rm-hide">'
             f'<animate attributeName="cx" values="{x0};{xb - 16};{xb - 26};{xb - 26}" keyTimes="0;{at(tb):.3f};{at(tb + 0.04):.3f};1" dur="{LOOP}s" repeatCount="indefinite"/>'
             f'<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;0.75;0.85;1" dur="{LOOP}s" repeatCount="indefinite"/></circle>')
    body += (f'<g><circle cx="{xb}" cy="{lanes[1]}" r="10" fill="{c["bad"]}"/>'
             f'<path d="M{xb - 4},{lanes[1] - 4} l8,8 M{xb + 4},{lanes[1] - 4} l-8,8" stroke="{c["bg1"]}" stroke-width="2.2" stroke-linecap="round"/>'
             + text(xb + 20, lanes[1] + 4, "blocked: storage account open to the internet", c, 12, "bad", 600)
             + f'<animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;{at(tb):.3f};{at(tb + 0.02):.3f};0.85;0.9;1" dur="{LOOP}s" repeatCount="indefinite"/></g>')
    return frame(W, h, c, "Engineering standards: every change passes branch rules, fmt and validate, Checkov and Trivy, a cost "
                 "estimate, secret scanning and a human approval before it reaches main; a risky change is blocked at the security scan",
                 body)


# ---------------------------------------------------------------- capability map
WORK = [
    ("server", "Manufacturing", "India · 2018–2020"),
    ("rocket", "Autonomous mobility", "Berlin · 2022–2025"),
    ("shield", "US legal-services platform", "2025–now"),
]
CAPS = [
    ("layers", "Infrastructure design & build", "Dev · QA · Prod on Azure in Terraform", (0, 1, 2)),
    ("network", "Cloud architecture & landing zones", "shared Terraform foundation, HLD/LLD", (1,)),
    ("pipeline", "DevSecOps & IaC pipelines", "PR-gated plans, approvals, traceability", (1, 2)),
    ("cloud", "Migration & modernisation", "plant telemetry moved to Azure", (0,)),
    ("heart", "Monitoring & reliability", "alerts on 4 apps · 98.5% availability", (0, 2)),
]


def capability(cfg: dict, c: dict) -> str:
    h = 420
    lx, lw, lh = 40, 300, 72
    rx, rw, rh = 760, 400, 58
    ly = [95 + i * 105 for i in range(len(WORK))]
    ry = [70 + i * 68 for i in range(len(CAPS))]
    body = heading(c, "Where each capability was delivered")
    links = ""
    for ci, (_, _, _, sources) in enumerate(CAPS):
        for k, wi in enumerate(sources):
            sx, sy = lx + lw, ly[wi] + lh / 2
            ex, ey = rx, ry[ci] + rh / 2
            path = f"M{sx},{sy:.0f} C{sx + 200},{sy:.0f} {ex - 200},{ey:.0f} {ex},{ey:.0f}"
            links += (f'<path d="{path}" fill="none" stroke="url(#shine)" stroke-width="2" opacity="0.45"/>'
                      + packet(path, c, 3.2, begin=(ci * 0.5 + k * 0.9) % 3.2, color="accent2", r=4))
    body += links
    for i, ((ic, name, when), y) in enumerate(zip(WORK, ly)):
        body += (box(lx, y, lw, lh, c, rx=12) + orbit(lx, y, lw, lh, 12, offset=i * 2, seconds=7)
                 + f'<circle cx="{lx + 34}" cy="{y + lh / 2}" r="19" fill="{c["bg1"]}" stroke="{c["accent"]}" stroke-width="1.5"/>'
                 + icon(ic, lx + 23, y + lh / 2 - 11, 22, c["accent2"])
                 + text(lx + 64, y + 31, name, c, 15, weight=700) + text(lx + 64, y + 51, when, c, 12, "muted"))
    for ci, ((ic, name, proof, _), y) in enumerate(zip(CAPS, ry)):
        body += (box(rx, y, rw, rh, c, rx=12)
                 + icon(ic, rx + 16, y + 17, 22, c["accent"])
                 + text(rx + 50, y + 25, name, c, 14, weight=700) + text(rx + 50, y + 44, proof, c, 12, "muted"))
    body += text((lx + lw + rx) / 2, h - 18, "work experience → capability, from my roles since 2018", c, 11.5, "muted", anchor="middle")
    alt = "Capability map: " + "; ".join(f"{n} ({p}) delivered in " + ", ".join(WORK[w][1] for w in src) for _, n, p, src in CAPS)
    return frame(W, h, c, alt, body)


# ---------------------------------------------------------------- cloud adoption framework
PHASES = [
    ("chart", "Strategy", "business outcomes", "and motivation"),
    ("calendar", "Plan", "rationalise the estate,", "skills and backlog"),
    ("layers", "Ready", "landing zone built", "as code"),
    ("rocket", "Adopt", "migrate, modernise,", "innovate"),
]


def caf(cfg: dict, c: dict) -> str:
    h = 300
    body = heading(c, "Cloud Adoption Framework: how an estate is built")
    pw, gap, x0, y0 = 250, 30, 40, 64
    cycle = 6.0
    for i, (ic, name, a, b) in enumerate(PHASES):
        x = x0 + i * (pw + gap)
        tip = 22
        d = (f"M{x},{y0} H{x + pw - tip} L{x + pw},{y0 + 55} L{x + pw - tip},{y0 + 110} H{x} "
             + (f"L{x + tip},{y0 + 55} Z" if i else "Z"))
        body += (f'<path d="{d}" fill="{c["card"]}" stroke="{c["stroke"]}" stroke-width="1.5"/>'
                 f'<path d="{d}" fill="none" stroke="url(#shine)" stroke-width="2.5" opacity="0">'
                 f'<animate attributeName="opacity" values="0;1;0;0" keyTimes="0;0.12;0.25;1" dur="{cycle}s" begin="{i * cycle / 4:.2f}s" repeatCount="indefinite"/></path>'
                 + icon(ic, x + 34, y0 + 18, 22, c["accent2"])
                 + text(x + 64, y0 + 36, f"{i + 1}. {name}", c, 16, weight=800)
                 + text(x + 34, y0 + 70, a, c, 12.5, "muted") + text(x + 34, y0 + 88, b, c, 12.5, "muted"))
    by = 205
    body += (box(40, by, 1120, 62, c, rx=31, fill="bg1") + orbit(40, by, 1120, 62, 31, seconds=8)
             + text(600, by + 26, "Govern  ·  Secure  ·  Manage", c, 16, "accent2", 800, "middle")
             + text(600, by + 46, "run continuously, from the first landing zone onwards", c, 12.5, "muted", anchor="middle"))
    for i in range(4):
        x = x0 + i * (pw + gap) + pw / 2 - 10
        body += f'<path d="M{x},{y0 + 116} V{by - 6}" stroke="{c["grid"]}" stroke-width="2" stroke-dasharray="3 5"/>'
    return frame(W, h, c, "Cloud Adoption Framework: Strategy, Plan, Ready, Adopt in sequence; Govern, Secure and Manage run "
                 "continuously alongside them", body)


# ---------------------------------------------------------------- landing zone hierarchy
def landing(cfg: dict, c: dict) -> str:
    h = 470
    body = heading(c, "Landing zone hierarchy: policy is set once and inherited")
    nodes = {
        "root": (600, 62, 190, "Tenant root group", "grid"),
        "org": (600, 132, 190, "Organisation root", "accent"),
        "platform": (330, 212, 160, "Platform", "accent"),
        "lz": (820, 212, 170, "Landing zones", "accent"),
        "sandbox": (1010, 212, 110, "Sandbox", "grid"),
        "decom": (1125, 212, 110, "Retired", "grid"),
        "identity": (100, 292, 140, "Identity", "stroke"),
        "mgmt": (255, 292, 150, "Management", "stroke"),
        "conn": (410, 292, 150, "Connectivity", "stroke"),
        "sec": (560, 292, 130, "Security", "stroke"),
        "corp": (745, 292, 140, "Corp", "stroke"),
        "online": (900, 292, 140, "Online", "stroke"),
        "appa": (745, 382, 180, "App A", "stroke"),
        "appb": (930, 382, 180, "App B", "stroke"),
    }
    edges = [("root", "org"), ("org", "platform"), ("org", "lz"), ("org", "sandbox"), ("org", "decom"),
             ("platform", "identity"), ("platform", "mgmt"), ("platform", "conn"), ("platform", "sec"),
             ("lz", "corp"), ("lz", "online"), ("corp", "appa"), ("online", "appb")]
    depth = {"root": 0, "org": 1}
    for a, b in edges:
        depth[b] = depth[a] + 1
    paths = ""
    for a, b in edges:
        ax, ay = nodes[a][0], nodes[a][1] + 18
        bx, by = nodes[b][0], nodes[b][1] - 18
        mid = (ay + by) / 2
        d = f"M{ax},{ay} V{mid} H{bx} V{by}"
        paths += f'<path d="{d}" fill="none" stroke="{c["grid"]}" stroke-width="2"/>'
        if depth[a] >= 1:  # policy pulses start at the organisation root
            paths += packet(d, c, 1.4, begin=(depth[a] - 1) * 1.4, color="accent2", r=4)
    body += paths
    for key, (x, y, w, label, edge) in nodes.items():
        sub = {"appa": "dev · test · prod", "appb": "dev · test · prod"}.get(key)
        hh = 52 if sub else 36
        body += box(x - w / 2, y - 18, w, hh, c, rx=9, stroke=edge,
                    extra=' stroke-width="2"' if edge == "accent" else "")
        body += text(x, y + 5, label, c, 13.5 if edge != "stroke" else 12.5, weight=700 if edge == "accent" else 600, anchor="middle")
        if sub:
            body += text(x, y + 23, sub, c, 11.5, "muted", anchor="middle")
    # policy badge on the organisation root
    ox, oy = nodes["org"][0] + 95, nodes["org"][1]
    body += (f'<circle cx="{ox + 22}" cy="{oy}" r="15" fill="{c["bg1"]}" stroke="{c["ok"]}" stroke-width="1.5"/>'
             + icon("shield", ox + 12, oy - 10, 20, c["ok"])
             + text(ox + 44, oy - 2, "Azure Policy + RBAC", c, 12.5, "ok", 700)
             + text(ox + 44, oy + 14, "assigned here, inherited below", c, 11.5, "muted"))
    # notes
    nx, ny = 40, 370
    notes = [("Environments are subscriptions,", "not management groups"),
             ("Policy audits first, denies once clean;", "exceptions are documented and expire"),
             ("Access through Entra ID groups;", "admin rights just-in-time with PIM")]
    for i, (a, b) in enumerate(notes):
        y = ny + i * 30
        body += (f'<circle cx="{nx + 6}" cy="{y - 4}" r="4" fill="{c["accent2"]}"/>'
                 + f'<text x="{nx + 18}" y="{y}" font-family="{FONT}" font-size="12.5" fill="{c["muted"]}">'
                 f'<tspan font-weight="600" fill="{c["text"]}">{escape(a)}</tspan> {escape(b)}</text>')
    return frame(W, h, c, "Landing zone hierarchy: tenant root, organisation root, then Platform (identity, management, "
                 "connectivity, security), Landing zones (corp, online, each app with dev, test and prod subscriptions), "
                 "Sandbox and Retired; Azure Policy and RBAC assigned at the organisation root are inherited below", body)


# ---------------------------------------------------------------- hub and spoke
def network(cfg: dict, c: dict) -> str:
    h = 450
    body = heading(c, "Hub-and-spoke network: every route is deliberate")
    # boxes
    onp = (40, 170, 170, 110)
    hub = (330, 90, 400, 270)
    inet = (850, 56, 170, 62)
    spokes = [(880, 150, 280, 62, "Spoke · App A (prod)"), (880, 232, 280, 62, "Spoke · App B (prod)"),
              (880, 314, 280, 62, "Spoke · Dev / test")]
    paas = (330, 384, 400, 52)
    body += (box(*onp, c, rx=14) + icon("server", onp[0] + 16, onp[1] + 16, 22, c["accent2"])
             + text(onp[0] + 46, onp[1] + 33, "On-premises", c, 14, weight=700)
             + text(onp[0] + 16, onp[1] + 62, "offices and plants", c, 12, "muted")
             + text(onp[0] + 16, onp[1] + 80, "10.0.0.0/16 (no overlap)", c, 12, "muted"))
    body += (box(*hub, c, rx=16, stroke="accent", extra=' stroke-width="2"') + orbit(*hub, 16, seconds=7)
             + text(hub[0] + 20, hub[1] + 30, "Hub VNet", c, 16, "accent2", 800)
             + text(hub[0] + 110, hub[1] + 30, "shared, owned by the platform team", c, 12, "muted"))
    parts = [("lock", "VPN / ExpressRoute gateway", 0), ("shield", "Azure Firewall", 1), ("search", "Private DNS zones", 2),
             ("key", "Bastion (no public IPs)", 3)]
    for ic, name, i in parts:
        y = hub[1] + 50 + i * 52
        body += (box(hub[0] + 20, y, hub[2] - 40, 40, c, fill="bg1", rx=9) + icon(ic, hub[0] + 34, y + 9, 22, c["accent"])
                 + text(hub[0] + 66, y + 26, name, c, 13.5, weight=600))
    body += (box(*inet, c, rx=14) + icon("cloud", inet[0] + 14, inet[1] + 18, 22, c["muted"])
             + text(inet[0] + 44, inet[1] + 36, "Internet", c, 14, weight=700))
    for x, y, w, hh, name in spokes:
        body += (box(x, y, w, hh, c, rx=12) + icon("layers", x + 14, y + 19, 22, c["accent2"])
                 + text(x + 46, y + 36, name, c, 13.5, weight=600))
    body += (box(*paas, c, rx=12, fill="bg1", stroke="ok")
             + icon("lock", paas[0] + 14, paas[1] + 15, 22, c["ok"])
             + text(paas[0] + 46, paas[1] + 32, "Key Vault · SQL · Storage via private endpoints", c, 13, weight=600))
    # links (peering and routes)
    gw = (hub[0] + 20, hub[1] + 70)
    fw_r = (hub[0] + hub[2], hub[1] + 122)
    links = {
        "onprem": f"M{onp[0] + onp[2]},{onp[1] + 45} C{280},{onp[1] + 45} {280},{gw[1]} {gw[0]},{gw[1]}",
        "a": f"M{fw_r[0]},{fw_r[1]} C{810},{fw_r[1]} {810},{181} {880},{181}",
        "b": f"M{fw_r[0]},{fw_r[1] + 20} C{810},{fw_r[1] + 20} {810},{263} {880},{263}",
        "dev": f"M{fw_r[0]},{fw_r[1] + 40} C{810},{fw_r[1] + 40} {810},{345} {880},{345}",
        "inet": f"M{hub[0] + hub[2] - 60},{hub[1]} C{hub[0] + hub[2] - 60},{70} {800},{87} {850},{87}",
        "pe": f"M{hub[0] + 200},{hub[1] + hub[3]} V{paas[1]}",
    }
    for d in links.values():
        body += f'<path d="{d}" fill="none" stroke="{c["grid"]}" stroke-width="2.5" stroke-dasharray="6 6"/>'
    # traffic: on-prem to App A through the gateway and firewall; App B out to the internet through the firewall;
    # dev/test to SQL through a private endpoint
    body += (packet(links["onprem"], c, 2.2, 0, "accent2") + packet(links["a"], c, 2.2, 1.1, "accent2")
             + packet(links["b"], c, 2.6, 0.4, "warn") + packet(links["inet"], c, 2.6, 1.7, "warn")
             + packet(links["dev"], c, 2.4, 0.8, "ok") + packet(links["pe"], c, 1.6, 0.2, "ok"))
    # legend
    lx, ly = 40, 330
    for i, (col, label) in enumerate([("accent2", "on-premises to apps: gateway, then firewall"),
                                      ("warn", "outbound: only through the firewall"),
                                      ("ok", "PaaS: private endpoints only")]):
        body += (f'<circle cx="{lx + 6}" cy="{ly + i * 24 - 4}" r="5" fill="{c[col]}"/>'
                 + text(lx + 18, ly + i * 24, label, c, 11.5, "muted"))
    return frame(W, h, c, "Hub-and-spoke network: on-premises connects through the hub gateway; spokes for App A, App B and "
                 "dev/test peer to the hub; all outbound traffic goes through Azure Firewall; Key Vault, SQL and Storage "
                 "are reached only through private endpoints", body)


# ---------------------------------------------------------------- well-architected
PILLARS = [
    ("heart", "Reliability", ("zones, backup, DR", "restores tested")),
    ("shield", "Security", ("identity first", "no pipeline secrets")),
    ("money", "Cost", ("budgets, rightsizing", "non-prod shuts down")),
    ("code", "Operations", ("all as code", "drift checks, runbooks")),
    ("gauge", "Performance", ("autoscale", "sized to demand")),
]


def waf(cfg: dict, c: dict) -> str:
    h = 300
    body = heading(c, "Well-Architected review: what I check before go-live")
    n = len(PILLARS)
    gap, x0 = 24, 70
    pw = (W - 2 * x0 - gap * (n - 1)) / n
    # roof and base
    body += (f'<path d="M{x0 - 20},96 L600,54 L{W - x0 + 20},96 Z" fill="{c["card"]}" stroke="{c["stroke"]}"/>'
             + text(600, 86, "Azure Well-Architected Framework", c, 13, "accent2", 700, "middle")
             + f'<rect x="{x0 - 20}" y="262" width="{W - 2 * x0 + 40}" height="12" rx="4" fill="{c["card"]}" stroke="{c["stroke"]}"/>')
    for i, (ic, name, checks) in enumerate(PILLARS):
        x = x0 + i * (pw + gap)
        body += (box(x, 104, pw, 150, c, rx=10) + orbit(x, 104, pw, 150, 10, offset=i * 1.4, seconds=7)
                 + icon(ic, x + pw / 2 - 12, 118, 24, c["accent2"])
                 + text(x + pw / 2, 164, name, c, 14.5, weight=800, anchor="middle"))
        for k, chk in enumerate(checks):
            y = 192 + k * 26
            d = 0.4 + i * 0.25 + k * 0.15
            body += (f'<g class="tick" style="animation-delay:{d:.2f}s">'
                     f'<circle cx="{x + 20}" cy="{y - 4}" r="7" fill="{c["ok"]}"/>'
                     f'<path d="M{x + 16.5},{y - 4} l2.2,2.2 l4.6,-4.8" stroke="{c["bg1"]}" stroke-width="1.8" fill="none" stroke-linecap="round"/>'
                     + text(x + 34, y, chk, c, 12, "muted") + '</g>')
    style = """
  .tick { animation: tick .5s ease-out both; }
  @keyframes tick { from { opacity: .2; transform: translateX(-6px); } to { opacity: 1; transform: translateX(0); } }"""
    return frame(W, h, c, "Well-Architected review: " + "; ".join(f"{n}: {', '.join(k)}" for _, n, k in PILLARS), body, style)


DIAGRAMS = {"gates": gates, "capability": capability, "caf": caf, "landing": landing, "network": network, "waf": waf}

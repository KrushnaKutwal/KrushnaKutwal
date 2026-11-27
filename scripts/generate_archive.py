#!/usr/bin/env python3
"""
MISSION ARCHIVE generator
-------------------------
Renders assets/archive.svg: a star chart of the last 52 weeks of public GitHub
contributions for the profile owner.

* Data source : GitHub GraphQL API (contribution calendar). Nothing is invented.
* Dependencies: Python 3 standard library only.
* Usage       : GITHUB_TOKEN=... python3 scripts/generate_archive.py
                python3 scripts/generate_archive.py --placeholder   (no network)
"""
import datetime
import json
import os
import sys
import urllib.request
from html import escape

LOGIN = os.environ.get("GH_LOGIN", "KrushnaKutwal")
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "assets", "archive.svg"))

FONT = "'Courier New', Courier, 'Liberation Mono', 'DejaVu Sans Mono', monospace"
BG, PANEL = "#05070a", "#060a0f"
G, GD, GDD = "#66d9a0", "#3b8f68", "#1c4634"
AM, TX, DIM = "#e6a23c", "#b7d3c3", "#6a8a7b"

QUERY = (
    "query($login:String!){user(login:$login){contributionsCollection{"
    "contributionCalendar{totalContributions weeks{contributionDays{"
    "date contributionCount weekday}}}}}}"
)

W, H = 720, 238
COLS, ROWS = 53, 7
PITCH, X0, Y0 = 12.6, 31, 78


def fetch(token, login):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={
            "Authorization": "bearer " + token,
            "Content-Type": "application/json",
            "User-Agent": "mission-archive-generator",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.load(resp)
    user = (payload.get("data") or {}).get("user")
    if payload.get("errors") or not user:
        raise SystemExit("GitHub API returned no data: %s" % json.dumps(payload)[:400])
    cal = user["contributionsCollection"]["contributionCalendar"]
    return cal["weeks"], cal["totalContributions"]


def level(count, peak):
    if count <= 0 or peak <= 0:
        return 0
    ratio = count / peak
    return 1 if ratio <= 0.25 else 2 if ratio <= 0.5 else 3 if ratio <= 0.75 else 4


def star(cx, cy, lv):
    if lv == 0:
        return '<circle cx="%.1f" cy="%.1f" r="1.3" fill="%s" opacity=".75"/>' % (cx, cy, GDD)
    if lv == 1:
        return '<circle cx="%.1f" cy="%.1f" r="2" fill="#2f7a58"/>' % (cx, cy)
    if lv == 2:
        return '<circle cx="%.1f" cy="%.1f" r="2.8" fill="#4cbf86"/>' % (cx, cy)
    if lv == 3:
        return (
            '<circle cx="%.1f" cy="%.1f" r="6" fill="%s" opacity=".14"/>'
            '<circle cx="%.1f" cy="%.1f" r="3.5" fill="%s"/>' % (cx, cy, G, cx, cy, G)
        )
    return (
        '<circle cx="%.1f" cy="%.1f" r="7.5" fill="%s" opacity=".18"/>'
        '<circle cx="%.1f" cy="%.1f" r="3.9" fill="%s"/>'
        '<path d="M%.1f,%.1f h8 M%.1f,%.1f v8" stroke="%s" stroke-width=".8" opacity=".7"/>'
        % (cx, cy, AM, cx, cy, AM, cx - 4, cy, cx, cy - 4, AM)
    )


def render(weeks=None, total=None, synced=None):
    placeholder = weeks is None
    grid = [[0] * ROWS for _ in range(COLS)]
    if not placeholder:
        weeks = weeks[-COLS:]
        peak = max(
            (d["contributionCount"] for w in weeks for d in w["contributionDays"]),
            default=0,
        )
        offset = COLS - len(weeks)
        for ci, w in enumerate(weeks):
            for d in w["contributionDays"]:
                grid[offset + ci][d["weekday"]] = level(d["contributionCount"], peak)

    dots = []
    for c in range(COLS):
        for r in range(ROWS):
            dots.append(star(X0 + c * PITCH, Y0 + r * PITCH, grid[c][r]))

    gy = Y0 + ROWS * PITCH + 22  # legend baseline
    legend = ['<text x="31" y="%d" font-size="13" fill="%s" letter-spacing="1">QUIET</text>' % (gy, DIM)]
    for i in range(5):
        legend.append(star(100 + i * 16, gy - 4.5, i))
    legend.append('<text x="182" y="%d" font-size="13" fill="%s" letter-spacing="1">BRIGHT</text>' % (gy, DIM))

    total_txt = "--" if placeholder else "{:,}".format(total)
    sync_txt = "SYNC PENDING" if placeholder else "LAST SYNC %s UTC" % synced

    overlay = ""
    if placeholder:
        overlay = (
            '<rect x="140" y="92" width="440" height="66" rx="4" fill="%s" opacity=".9" stroke="%s"/>'
            '<text x="360" y="123" font-size="22" font-weight="700" letter-spacing="2" fill="%s" '
            'text-anchor="middle" class="soft">AWAITING FIRST SYNC</text>'
            '<text x="360" y="146" font-size="15" fill="%s" text-anchor="middle">'
            "no transmissions logged yet</text>" % (BG, GDD, AM, DIM)
        )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="t d">
<title id="t">Mission archive</title>
<desc id="d">A star chart of the last 52 weeks of GitHub contributions. Brighter stars mean more activity. Signals logged: {escape(total_txt)}.</desc>
<style>
text{{font-family:{FONT}}}
.soft{{animation:soft 3.2s ease-in-out infinite}}
@keyframes soft{{0%,100%{{opacity:1}}50%{{opacity:.45}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>
<defs>
<pattern id="sl" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="1.3" fill="#000" opacity=".38"/></pattern>
<linearGradient id="sw" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{G}" stop-opacity="0"/><stop offset=".85" stop-color="{G}" stop-opacity=".09"/><stop offset="1" stop-color="{G}" stop-opacity=".25"/></linearGradient>
<clipPath id="fr"><rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="10"/></clipPath>
</defs>
<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="10" fill="{PANEL}" stroke="{GDD}" stroke-width="1.5"/>
<text x="31" y="40" font-size="19" font-weight="700" letter-spacing="2" fill="{AM}">MISSION ARCHIVE // 52-WEEK SIGNAL LOG</text>
<text x="689" y="40" font-size="13" fill="{DIM}" text-anchor="end">{escape(sync_txt)}</text>
<path d="M31,54 H689" stroke="{GDD}" stroke-width="1" stroke-dasharray="2 5"/>
<g>{''.join(dots)}</g>
<g clip-path="url(#fr)"><rect x="-70" y="56" width="70" height="{ROWS * PITCH + 34}" fill="url(#sw)"><animateTransform attributeName="transform" type="translate" from="0 0" to="800 0" dur="9s" repeatCount="indefinite"/></rect></g>
{overlay}
<g>{''.join(legend)}</g>
<text x="689" y="{gy}" font-size="16" fill="{G}" text-anchor="end" letter-spacing="1">SIGNALS LOGGED: {escape(total_txt)}</text>
<g clip-path="url(#fr)"><rect width="{W}" height="{H}" fill="url(#sl)"/></g>
</svg>
"""
    return svg


def main():
    if "--placeholder" in sys.argv:
        svg = render()
    else:
        token = os.environ.get("GITHUB_TOKEN")
        if not token:
            raise SystemExit("GITHUB_TOKEN is not set (use --placeholder for an offline build).")
        weeks, total = fetch(token, LOGIN)
        stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
        svg = render(weeks, total, stamp)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write(svg)
    print("wrote", OUT)


if __name__ == "__main__":
    main()

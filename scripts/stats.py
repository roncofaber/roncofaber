"""Render assets/stats.svg from public GitHub data for the profile owner."""

import json
import os
import sys
import urllib.request
from collections import Counter
from html import escape

USER = os.environ.get("GH_USER", "roncofaber")
TOKEN = os.environ["GITHUB_TOKEN"]
OUT = sys.argv[1] if len(sys.argv) > 1 else "assets/stats.svg"
IGNORED = {"HTML", "CSS", "Jupyter Notebook", "Makefile", "Dockerfile", "TeX"}
COLORS = {
    "Python": "#3572A5", "Shell": "#89e051", "Kotlin": "#A97BFF", "Rust": "#dea584",
    "Go": "#00ADD8", "JavaScript": "#f1e05a", "TypeScript": "#3178c6", "C": "#555555",
    "Fortran": "#4d41b1", "Swift": "#F05138",
}


def api(path, body=None):
    req = urllib.request.Request(
        "https://api.github.com" + path,
        data=json.dumps(body).encode() if body else None,
        headers={"Authorization": f"Bearer {TOKEN}", "Accept": "application/vnd.github+json"},
    )
    with urllib.request.urlopen(req) as r:
        return json.load(r)


QUERY = "{user(login:\"%s\"){contributionsCollection{totalCommitContributions totalPullRequestContributions totalIssueContributions totalPullRequestReviewContributions contributionCalendar{totalContributions weeks{contributionDays{contributionLevel weekday}}}}}}"
collection = api("/graphql", {"query": QUERY % USER})["data"]["user"]["contributionsCollection"]
calendar = collection["contributionCalendar"]
total = calendar["totalContributions"]

repos = [r for r in api(f"/users/{USER}/repos?per_page=100&type=owner") if not r["fork"] and not r["archived"]]
langs = Counter()
for r in repos:
    for lang, size in api(f"/repos/{USER}/{r['name']}/languages").items():
        if lang not in IGNORED:
            langs[lang] += size
top = langs.most_common(6)
whole = sum(size for _, size in top) or 1

W, PAD = 300, 16
bar, x = [], PAD
for i, (lang, size) in enumerate(top):
    w = (W - 2 * PAD) * size / whole if i < len(top) - 1 else W - PAD - x
    bar.append(f'<rect x="{x:.1f}" y="92" width="{w:.1f}" height="8" fill="{COLORS.get(lang, "#9198a1")}"/>')
    x += w
legend = []
for i, (lang, _) in enumerate(top):
    lx, ly = PAD + (i % 3) * 92, 126 + (i // 3) * 20
    legend.append(
        f'<circle cx="{lx + 4}" cy="{ly - 4}" r="4" fill="{COLORS.get(lang, "#9198a1")}"/>'
        f'<text x="{lx + 13}" y="{ly}" class="m">{escape(lang)}</text>'
    )

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="176" viewBox="0 0 {W} 176" role="img" aria-label="{total:,} contributions in the past year across {len(repos)} public repositories">
<style>text{{font:12px ui-monospace,SFMono-Regular,Menlo,monospace}}.h{{fill:#e6edf3;font-weight:600}}.m{{fill:#9198a1}}.v{{fill:#3fb950}}.w{{fill:#e6edf3}}</style>
<rect x="0.5" y="0.5" width="{W - 1}" height="175" rx="6" fill="#010409" stroke="#3d444d"/>
<text x="{PAD}" y="28" class="h">Past year on GitHub</text>
<text x="{PAD}" y="54" class="m">contributions</text><text x="{W - PAD}" y="54" class="v" text-anchor="end">{total:,}</text>
<text x="{PAD}" y="76" class="m">public repos</text><text x="{W - PAD}" y="76" class="w" text-anchor="end">{len(repos)}</text>
{"".join(bar)}
{"".join(legend)}
</svg>
'''
with open(OUT, "w") as f:
    f.write(svg)

LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
THEMES = {
    "dark": ["#151b23", "#033a16", "#196c2e", "#2ea043", "#56d364"],
    "light": ["#eff2f5", "#aceebb", "#4ac26b", "#2da44e", "#116329"],
}
weeks = calendar["weeks"]
for theme, shades in THEMES.items():
    cells = "".join(
        f'<rect x="{w * 15}" y="{d["weekday"] * 15}" width="11" height="11" rx="2" fill="{shades[LEVELS.index(d["contributionLevel"])]}"/>'
        for w, week in enumerate(weeks)
        for d in week["contributionDays"]
    )
    width = len(weeks) * 15 - 4
    with open(os.path.join(os.path.dirname(OUT), f"calendar-{theme}.svg"), "w") as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="101" viewBox="0 0 {width} 101" role="img" aria-label="Contribution calendar for the past year">{cells}</svg>\n')
print(f"{total} contributions, {len(repos)} repos, languages: {', '.join(l for l, _ in top)}")

AXES = [
    ("Code review", "totalPullRequestReviewContributions", 0, -1),
    ("Issues", "totalIssueContributions", 1, 0),
    ("Pull requests", "totalPullRequestContributions", 0, 1),
    ("Commits", "totalCommitContributions", -1, 0),
]
SPIDER = {"dark": ("#e6edf3", "#9198a1", "#3d444d", "#56d364"), "light": ("#1f2328", "#59636e", "#d1d9e0", "#2da44e")}
counts = {key: collection[key] for _, key, _, _ in AXES}
everything = sum(counts.values()) or 1
CX, CY, R = 150, 112, 58
for theme, (fg, muted, line, green) in SPIDER.items():
    parts, points = [], []
    for label, key, dx, dy in AXES:
        share = counts[key] / everything
        reach = R * max(share, 0.06)
        points.append(f"{CX + dx * reach:.1f},{CY + dy * reach:.1f}")
        parts.append(f'<line x1="{CX}" y1="{CY}" x2="{CX + dx * R}" y2="{CY + dy * R}" stroke="{line}" stroke-width="2"/>')
        tx, ty = CX + dx * (R + 14), CY + dy * (R + 14)
        anchor = "middle" if dx == 0 else "start" if dx > 0 else "end"
        ty += -8 if dy < 0 else 16 if dy > 0 else 0
        parts.append(
            f'<text x="{tx}" y="{ty}" text-anchor="{anchor}" fill="{muted}">{label}</text>'
            f'<text x="{tx}" y="{ty + 15}" text-anchor="{anchor}" fill="{fg}" font-weight="600">{round(100 * share)}%</text>'
            if dy >= 0 or dx != 0 else
            f'<text x="{tx}" y="{ty - 15}" text-anchor="{anchor}" fill="{fg}" font-weight="600">{round(100 * share)}%</text>'
            f'<text x="{tx}" y="{ty}" text-anchor="{anchor}" fill="{muted}">{label}</text>'
        )
    poly = f'<polygon points="{" ".join(points)}" fill="{green}" fill-opacity="0.35" stroke="{green}" stroke-width="2" stroke-linejoin="round"/>'
    with open(os.path.join(os.path.dirname(OUT), f"activity-{theme}.svg"), "w") as f:
        f.write(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="300" height="224" viewBox="0 0 300 224" role="img" '
            f'aria-label="Activity overview: {", ".join(f"{l} {round(100 * counts[k] / everything)}%" for l, k, _, _ in AXES)}">'
            f'<style>text{{font:13px -apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif}}</style>'
            f'{"".join(parts)}{poly}</svg>\n'
        )

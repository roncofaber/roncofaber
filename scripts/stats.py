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


calendar = api("/graphql", {"query": f'{{user(login:"{USER}"){{contributionsCollection{{contributionCalendar{{totalContributions}}}}}}}}'})
total = calendar["data"]["user"]["contributionsCollection"]["contributionCalendar"]["totalContributions"]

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
print(f"{total} contributions, {len(repos)} repos, languages: {', '.join(l for l, _ in top)}")

"""Rewrite the activity section of README.md from public GitHub data."""

import json
import os
import re
import urllib.request
from datetime import date
from html import escape

USER = os.environ.get("GH_USER", "roncofaber")
TOKEN = os.environ["GITHUB_TOKEN"]
EXTRA_RELEASE_REPOS = ["MolecularFoundryCrucible/nano-crucible"]
README = "README.md"
N = 6


def api(path):
    req = urllib.request.Request(
        "https://api.github.com" + path,
        headers={"Authorization": f"Bearer {TOKEN}", "Accept": "application/vnd.github+json"},
    )
    with urllib.request.urlopen(req) as r:
        return json.load(r)


def short(repo):
    return repo.split("/", 1)[1]


def pull_requests():
    seen, rows = set(), []
    for e in api(f"/users/{USER}/events/public?per_page=100"):
        if e["type"] != "PullRequestEvent" or e["payload"].get("action") not in ("opened", "merged"):
            continue
        key = (e["repo"]["name"], e["payload"]["number"])
        if key in seen:
            continue
        seen.add(key)
        pr = api(f"/repos/{key[0]}/pulls/{key[1]}")
        verb = "Merged" if pr.get("merged_at") else "Opened" if pr["state"] == "open" else "Closed"
        rows.append((verb, pr["title"], pr["html_url"], key[0], e["created_at"][:10]))
        if len(rows) == N:
            break
    return rows


def releases():
    repos = [r["full_name"] for r in api(f"/users/{USER}/repos?per_page=100&type=owner") if not r["fork"]]
    rows = []
    for repo in repos + EXTRA_RELEASE_REPOS:
        for rel in api(f"/repos/{repo}/releases?per_page=1"):
            if rel.get("published_at"):
                rows.append((rel["published_at"][:10], repo, rel["tag_name"], rel["html_url"]))
    return sorted(rows, reverse=True)[:N]


def cell(title, lines):
    body = "\n\n".join(lines) if lines else "Nothing yet."
    return f'<td valign="top" width="50%">\n\n#### {title}\n\n{body}\n\n</td>'


def when(day):
    d = date.fromisoformat(day)
    return f"{d:%b} {d.day}" if d.year == date.today().year else f"{d:%b} {d.day}, {d.year}"


def icon(name, title):
    return f'<img src="assets/icons/{name}.svg" width="16" height="16" align="top" alt="{title}" title="{title}">'


prs = [
    f'{icon("pr-" + verb.lower().replace("opened", "open"), verb)} <a href="{url}">{escape(t)}</a><br>'
    f'<sub><code>{escape(short(repo))}</code> · {when(day)}</sub>'
    for verb, t, url, repo, day in pull_requests()
]
rels = [
    f'{icon("tag", "Release")} <a href="{url}"><b>{escape(short(repo))}</b> {escape(tag)}</a><br><sub>{when(day)}</sub>'
    for day, repo, tag, url in releases()
]
section = f'<table><tr>\n{cell("Recent pull requests", prs)}\n{cell("Latest releases", rels)}\n</tr></table>'

text = open(README).read()
new, found = re.subn(r"(<!-- activity:start -->).*?(<!-- activity:end -->)", lambda m: f"{m[1]}\n{section}\n{m[2]}", text, flags=re.S)
if not found:
    raise SystemExit("activity markers not found in README.md")
open(README, "w").write(new)
print(f"{len(prs)} pull requests, {len(rels)} releases")

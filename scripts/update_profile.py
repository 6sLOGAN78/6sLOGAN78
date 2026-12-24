#!/usr/bin/env python3
"""Regenerate assets/*.svg from live GitHub data and refresh the Substack post
list in README.md. Run daily by .github/workflows/profile.yml.

Needs GITHUB_TOKEN. Pillow is optional: without it the portrait in
scripts/avatar.json is reused as is."""
import io
import json
import math
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime
from html import escape
from pathlib import Path

import cards

USER = os.environ.get("PROFILE_USER", "6sLOGAN78")
FEED = "https://thelearningcurvenjack.substack.com/feed"
AUTHOR = "ayush maurya"
ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
AVATAR = ROOT / "scripts" / "avatar.json"

# Projects to show off, in order; the first is the center of the constellation.
# Adding one here also needs a matching <a><img></a> in README.md.
FEATURED = {
    "devRAG": "Enterprise RAG with hybrid BM25 + dense retrieval, reranking, tenant isolation and RBAC",
    "sipSup": "Personal AI assistant with fast streaming, persistent SQLite memory, web search and workflows",
    "TopFit": "LLM job matching: hybrid search and multi-stage ranking over live job listings, with honest reasons",
    "Flux": "Production-ready Go backend service on Echo and PostgreSQL, with migrations and container-based tests",
    "Aegis": "Zero-trust access gateway in Go with OPA/Rego policies, workload mTLS and durable audit streaming",
    "Sentinel": "Real-time threat detection: Go services, Kafka, event-time rules, ClickHouse and a live React dashboard",
}
# Markup/notebook bytes swamp real source code, so they are left out.
EXCLUDE = {"Jupyter Notebook", "HTML", "CSS", "SCSS", "TeX", "Makefile", "Dockerfile", "Procfile"}

# privacy: PUBLIC matters: a personal token run locally could otherwise put
# private repo names and commit messages on a public page.
QUERY = """
query($login: String!) {
  user(login: $login) {
    name login avatarUrl(size: 256)
    followers { totalCount }
    pullRequests { totalCount }
    contributionsCollection {
      totalCommitContributions
      contributionCalendar { totalContributions weeks { contributionDays { weekday contributionCount } } }
    }
    repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false, orderBy: {field: PUSHED_AT, direction: DESC}) {
      nodes {
        name createdAt pushedAt stargazerCount
        primaryLanguage { name color }
        languages(first: 20) { edges { size node { name color } } }
        defaultBranchRef { target { ... on Commit { history(first: 6) { nodes {
          messageHeadline committedDate author { user { login } }
        } } } } }
      }
    }
  }
}"""


def get(url, headers=None, data=None):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": "profile-readme", **(headers or {})})
    with urllib.request.urlopen(req, timeout=60) as res:
        return res.read()


def fetch_user():
    token = os.environ.get("GITHUB_TOKEN") or sys.exit("GITHUB_TOKEN is required")
    body = json.dumps({"query": QUERY, "variables": {"login": USER}}).encode()
    reply = json.loads(get("https://api.github.com/graphql", {"Authorization": f"Bearer {token}"}, body))
    if reply.get("errors"):
        sys.exit(f"GitHub API error: {reply['errors']}")
    return reply["data"]["user"]


def language_shares(repos):
    totals, colors = {}, {}
    for repo in repos:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            if name not in EXCLUDE:
                # Square root per repo so one vendored SDK dump cannot dominate.
                totals[name] = totals.get(name, 0) + math.sqrt(edge["size"])
                colors[name] = edge["node"]["color"] or "#8b949e"
    whole = sum(totals.values())
    return [(n, colors[n], t / whole * 100) for n, t in sorted(totals.items(), key=lambda kv: -kv[1])]


def streaks(counts):
    """(current, best) runs of active days; a quiet today does not end a streak."""
    best = run = 0
    for n in counts:
        run = run + 1 if n else 0
        best = max(best, run)
    if counts and not counts[-1]:
        counts = counts[:-1]
    current = 0
    for n in reversed(counts):
        if not n:
            break
        current += 1
    return current, best


def latest_commits(repos):
    found = []
    for repo in repos:
        if repo["name"] == USER or not repo["defaultBranchRef"]:
            continue
        for c in repo["defaultBranchRef"]["target"]["history"]["nodes"]:
            if ((c["author"] or {}).get("user") or {}).get("login") == USER:
                found.append((c["committedDate"], repo["name"], c["messageHeadline"]))
    return [(repo, message) for _, repo, message in sorted(found, reverse=True)]


def load_avatar(url):
    """Sample the avatar into a grid of colors, with the flat background as None."""
    try:
        from PIL import Image

        size = 44
        img = Image.open(io.BytesIO(get(url))).convert("RGB")
        back = img.getpixel((2, 2))
        small = img.resize((size, size), Image.LANCZOS)
        grid = []
        for y in range(size):
            row = [small.getpixel((x, y)) for x in range(size)]
            grid.append(["#%02x%02x%02x" % p if sum(abs(a - b) for a, b in zip(p, back)) > 60 else None for p in row])
        AVATAR.write_text(json.dumps({"ascii": grid}))
    except Exception as err:
        print(f"avatar refresh skipped: {err}", file=sys.stderr)
    return json.loads(AVATAR.read_text())


def slim(repo):
    lang = repo["primaryLanguage"] or {}
    return {
        "name": repo["name"],
        "lang": lang.get("name", "Docs"),
        "color": lang.get("color") or "#8b949e",
        "created": datetime.strptime(repo["createdAt"], "%Y-%m-%dT%H:%M:%SZ"),
        "pushed": datetime.strptime(repo["pushedAt"], "%Y-%m-%dT%H:%M:%SZ"),
        "about": FEATURED.get(repo["name"], ""),
    }


def build(user):
    raw = user["repositories"]["nodes"]
    repos = [slim(r) for r in raw if r["name"] != USER]
    by_name = {r["name"]: r for r in repos}
    calendar = user["contributionsCollection"]["contributionCalendar"]
    weeks = [[(day["weekday"], day["contributionCount"]) for day in w["contributionDays"]] for w in calendar["weeks"]]
    counts = [n for week in weeks for _, n in week]
    current, best = streaks(counts)
    newest = sorted((r for r in repos if r["name"] not in FEATURED), key=lambda r: r["created"])
    return {
        "name": user["name"] or USER,
        "login": user["login"],
        "avatar": load_avatar(user["avatarUrl"]),
        "followers": user["followers"]["totalCount"],
        "prs": user["pullRequests"]["totalCount"],
        "repos": len(raw),
        "stars": sum(r["stargazerCount"] for r in raw),
        "contributions": calendar["totalContributions"],
        "commits_year": user["contributionsCollection"]["totalCommitContributions"],
        "weeks": weeks,
        "active_days": sum(1 for n in counts if n),
        "streak": current,
        "best_streak": best,
        "languages": language_shares(raw),
        "commits": latest_commits(raw),
        "active": repos,
        "featured": [by_name[n] for n in FEATURED if n in by_name],
        "launches": newest[-6:],
    }


def substack_posts():
    ns = {"dc": "http://purl.org/dc/elements/1.1/"}
    posts = []
    for item in ET.fromstring(get(FEED)).iter("item"):
        if AUTHOR in (item.findtext("dc:creator", "", ns) or "").lower():
            posts.append((item.findtext("title", "").strip(), item.findtext("link", "").strip()))
    return posts


def update_readme(posts):
    readme = ROOT / "README.md"
    block = "\n".join(f'- <a href="{escape(link)}"><b>{escape(title)}</b></a>' for title, link in posts)
    old = readme.read_text()
    new = re.sub(
        r"(<!-- SUBSTACK:START -->).*?(<!-- SUBSTACK:END -->)",
        lambda m: f"{m.group(1)}\n{block}\n{m.group(2)}",
        old,
        flags=re.S,
    )
    if new != old:
        readme.write_text(new)


def main():
    data = build(fetch_user())
    ASSETS.mkdir(exist_ok=True)
    for card in (cards.hero, cards.studio, cards.stats, cards.motion, cards.spectrum, cards.constellation, cards.timeline, cards.energy):
        (ASSETS / f"{card.__name__}.svg").write_text(card(data))
    for repo in data["featured"]:
        (ASSETS / f"project-{repo['name']}.svg").write_text(cards.project(repo))

    # The feed only carries recent posts and may be unreachable from CI;
    # in either case keep whatever the README already lists.
    try:
        posts = substack_posts()
    except Exception as err:
        print(f"substack feed skipped: {err}", file=sys.stderr)
        posts = []
    if posts:
        update_readme(posts)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Regenerate assets/*.svg from live GitHub data and refresh the open source
links and Substack post list in README.md. Run daily by .github/workflows/profile.yml.

Needs GITHUB_TOKEN. Standard library only."""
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
# Pull requests to repos below this many stars (classmates' projects, course
# assignments) are not listed as open source contributions.
MIN_STARS = 100
# Pull requests opened by someone else that merged with my commit in them; the
# search below only finds my own.
CO_AUTHORED = (("txtai", 2062, "https://github.com/neuml/txtai/pull/2062"),)
# Markup/notebook bytes swamp real source code, so they are left out.
EXCLUDE = {"Jupyter Notebook", "HTML", "CSS", "SCSS", "TeX", "Makefile", "Dockerfile", "Procfile"}

# privacy: PUBLIC matters: a personal token run locally could otherwise put
# private repo names on a public page.
QUERY = """
query($login: String!, $prs: String!) {
  search(query: $prs, type: ISSUE, first: 100) {
    nodes { ... on PullRequest {
      number title url state mergedAt repository { name nameWithOwner stargazerCount }
    } }
  }
  user(login: $login) {
    name
    pullRequests { totalCount }
    contributionsCollection {
      totalCommitContributions
      contributionCalendar { totalContributions weeks { contributionDays { weekday contributionCount } } }
    }
    repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false, orderBy: {field: PUSHED_AT, direction: DESC}) {
      nodes {
        name createdAt pushedAt
        primaryLanguage { name color }
        languages(first: 20) { edges { size node { name color } } }
      }
    }
  }
}"""


def get(url, headers=None, data=None):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": "profile-readme", **(headers or {})})
    with urllib.request.urlopen(req, timeout=60) as res:
        return res.read()


def fetch():
    token = os.environ.get("GITHUB_TOKEN") or sys.exit("GITHUB_TOKEN is required")
    body = json.dumps({"query": QUERY, "variables": {"login": USER, "prs": f"author:{USER} -user:{USER} type:pr is:public sort:created-desc"}}).encode()
    reply = json.loads(get("https://api.github.com/graphql", {"Authorization": f"Bearer {token}"}, body))
    if reply.get("errors"):
        sys.exit(f"GitHub API error: {reply['errors']}")
    return reply["data"]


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


def contributions(prs):
    """(merged, in review) pull requests to established repos, most starred first."""
    prs = [p for p in prs if p["repository"]["stargazerCount"] >= MIN_STARS]
    prs.sort(key=lambda p: -p["repository"]["stargazerCount"])
    return [p for p in prs if p["state"] == "MERGED"], [p for p in prs if p["state"] == "OPEN"]


def contribution_links(merged, in_review):
    lines = []
    for label, prs in (("Merged", merged), ("In review", in_review)):
        if prs:
            links = " · ".join(f'<a href="{escape(p["url"])}">{escape(p["repository"]["name"])} #{p["number"]}</a>' for p in prs)
            lines.append(f"**{label}:** {links}")
    if CO_AUTHORED:
        links = " · ".join(f'<a href="{escape(url)}">{escape(name)} #{number}</a>' for name, number, url in CO_AUTHORED)
        lines.insert(1 if merged else 0, f"**Co-authored:** {links}")
    return "\n\n".join(lines)


def build(data):
    user = data["user"]
    merged, in_review = contributions(data["search"]["nodes"])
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
        "prs": user["pullRequests"]["totalCount"],
        "contributions": calendar["totalContributions"],
        "commits_year": user["contributionsCollection"]["totalCommitContributions"],
        "weeks": weeks,
        "active_days": sum(1 for n in counts if n),
        "streak": current,
        "best_streak": best,
        "languages": language_shares(raw),
        "active": repos,
        "featured": [by_name[n] for n in FEATURED if n in by_name],
        "launches": newest[-6:],
        "merged": merged,
        "in_review": in_review,
    }


def substack_posts():
    ns = {"dc": "http://purl.org/dc/elements/1.1/"}
    posts = []
    for item in ET.fromstring(get(FEED)).iter("item"):
        if AUTHOR in (item.findtext("dc:creator", "", ns) or "").lower():
            posts.append((item.findtext("title", "").strip(), item.findtext("link", "").strip()))
    return posts


def update_readme(marker, block):
    readme = ROOT / "README.md"
    old = readme.read_text()
    new = re.sub(
        rf"(<!-- {marker}:START -->).*?(<!-- {marker}:END -->)",
        lambda m: f"{m.group(1)}\n{block}\n{m.group(2)}",
        old,
        flags=re.S,
    )
    if new != old:
        readme.write_text(new)


def main():
    data = build(fetch())
    ASSETS.mkdir(exist_ok=True)
    for card in (cards.studio, cards.stats, cards.motion, cards.spectrum, cards.constellation, cards.opensource, cards.timeline, cards.energy):
        (ASSETS / f"{card.__name__}.svg").write_text(card(data))
    for repo in data["featured"]:
        (ASSETS / f"project-{repo['name']}.svg").write_text(cards.project(repo))

    update_readme("OPENSOURCE", contribution_links(data["merged"], data["in_review"]))

    # The feed only carries recent posts and may be unreachable from CI;
    # in either case keep whatever the README already lists.
    try:
        posts = substack_posts()
    except Exception as err:
        print(f"substack feed skipped: {err}", file=sys.stderr)
        posts = []
    if posts:
        update_readme("SUBSTACK", "\n".join(f'- <a href="{escape(link)}"><b>{escape(title)}</b></a>' for title, link in posts))


if __name__ == "__main__":
    main()

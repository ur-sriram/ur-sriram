#!/usr/bin/env python3
"""
Fetch ALL live public GitHub stats for ur-sriram (Python stdlib only).

Updates:
  - assets/stats.json            (full stats, language breakdown, streaks, peak day)
  - docs/data/stats.json         (synced when docs/data exists)
  - assets/contributions.json    (53x7 calendar consumed by build_snake.py)
  - docs/data/contributions.json (synced when docs/data exists)
  - profile.json                 (ONLY `stats`, `archive`, and `projects.items[*].stars`)

Preserves all user-editable `_edit_me` copy in profile.json verbatim.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
DOCS_DATA = ROOT / "docs" / "data"
PROFILE_PATH = ROOT / "profile.json"
STATS_PATH = ASSETS_DIR / "stats.json"
CONTRIB_PATH = ASSETS_DIR / "contributions.json"

USERNAME = "ur-sriram"
GRAPHQL_URL = "https://api.github.com/graphql"
QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    repositories(first: 100, privacy: PUBLIC, ownerAffiliations: OWNER, orderBy: {field: PUSHED_AT, direction: DESC}) {
      totalCount
      nodes {
        name
        isFork
        stargazerCount
        description
        homepageUrl
        pushedAt
        primaryLanguage { name }
      }
    }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
            contributionLevel
          }
        }
      }
    }
  }
}
""".strip()


def get_token() -> str | None:
    tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if tok:
        return tok.strip()
    try:
        out = subprocess.check_output(["gh", "auth", "token"], text=True, stderr=subprocess.DEVNULL).strip()
        return out or None
    except Exception:
        return None


def fetch_all(username: str) -> dict:
    token = get_token()
    if not token:
        raise RuntimeError("No GITHUB_TOKEN/GH_TOKEN available and `gh auth token` returned empty.")
    payload = json.dumps({"query": QUERY, "variables": {"login": username}}).encode("utf-8")
    req = urllib.request.Request(
        GRAPHQL_URL,
        data=payload,
        method="POST",
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": f"{username}-profile-stats",
        },
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    if body.get("errors"):
        raise RuntimeError(f"GraphQL errors: {body['errors']}")
    return body["data"]["user"]


def compute_streaks(days: list[dict]) -> tuple[int, int]:
    longest = 0
    cur = 0
    for d in days:
        if d.get("contributionCount", 0) > 0:
            cur += 1
            if cur > longest:
                longest = cur
        else:
            cur = 0

    # Current streak walks backwards from today (allow today=0 if yesterday>0)
    idx = len(days) - 1
    if idx >= 0 and days[idx].get("contributionCount", 0) == 0:
        idx -= 1
    current = 0
    while idx >= 0 and days[idx].get("contributionCount", 0) > 0:
        current += 1
        idx -= 1
    return current, longest


def process_and_write(user_data: dict) -> tuple[dict, dict]:
    repos_node = user_data["repositories"]
    nodes = repos_node["nodes"]
    non_forks = [r for r in nodes if not r.get("isFork")]
    forks = [r for r in nodes if r.get("isFork")]

    total_stars = sum(int(r.get("stargazerCount", 0)) for r in nodes)
    followers = int(user_data["followers"]["totalCount"])
    public_repos = int(repos_node["totalCount"])

    cc = user_data["contributionsCollection"]
    cal = cc["contributionCalendar"]
    weeks = cal["weeks"]
    days = [d for w in weeks for d in w.get("contributionDays", [])]
    active_days = sum(1 for d in days if d.get("contributionCount", 0) > 0)
    peak_day = max(days, key=lambda d: d.get("contributionCount", 0)) if days else {"date": "", "contributionCount": 0}
    cur_streak, long_streak = compute_streaks(days)

    lang_counts = Counter(
        (r.get("primaryLanguage") or {}).get("name")
        for r in non_forks
        if (r.get("primaryLanguage") or {}).get("name")
    )
    top_langs = [{"name": k, "count": v} for k, v in lang_counts.most_common(6)]

    now_utc = datetime.now(timezone.utc)
    updated_iso = now_utc.strftime("%Y-%m-%d")
    as_of = now_utc.strftime("%b %Y").upper()

    stars_by_repo = {r["name"]: int(r.get("stargazerCount", 0)) for r in nodes}

    archive = [
        {
            "name": r["name"],
            "lang": (r.get("primaryLanguage") or {}).get("name") or "-",
            "stars": int(r.get("stargazerCount", 0)),
            "url": f"https://github.com/{USERNAME}/{r['name']}",
            "homepage": r.get("homepageUrl") or "",
            "desc": r.get("description") or "",
        }
        for r in non_forks
    ]

    stats_out = {
        "username": USERNAME,
        "updatedAt": updated_iso,
        "asOf": as_of,
        "stars": total_stars,
        "contribs": int(cal["totalContributions"]),
        "repos": public_repos,
        "originalRepos": len(non_forks),
        "forkRepos": len(forks),
        "followers": followers,
        "commits": int(cc["totalCommitContributions"]),
        "prs": int(cc["totalPullRequestContributions"]),
        "issues": int(cc["totalIssueContributions"]),
        "activeDays": active_days,
        "peakDay": {"date": peak_day["date"], "count": int(peak_day.get("contributionCount", 0))},
        "currentStreak": cur_streak,
        "longestStreak": long_streak,
        "languages": top_langs,
        "starsByRepo": stars_by_repo,
    }

    contrib_out = {
        "username": USERNAME,
        "totalContributions": int(cal["totalContributions"]),
        "updatedAt": updated_iso,
        "weeks": weeks,
    }

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    STATS_PATH.write_text(json.dumps(stats_out, indent=2), encoding="utf-8")
    CONTRIB_PATH.write_text(json.dumps(contrib_out, indent=2), encoding="utf-8")

    if DOCS_DATA.exists():
        (DOCS_DATA / "stats.json").write_text(json.dumps(stats_out, indent=2), encoding="utf-8")
        (DOCS_DATA / "contributions.json").write_text(json.dumps(contrib_out, indent=2), encoding="utf-8")

    # Update ONLY dynamic fields inside profile.json (never overwrite user copy)
    if PROFILE_PATH.exists():
        prof = json.loads(PROFILE_PATH.read_text(encoding="utf-8"))
        prof["stats"] = {
            "stars": total_stars,
            "repos": public_repos,
            "originalRepos": len(non_forks),
            "forkRepos": len(forks),
            "followers": followers,
            "contribs": int(cal["totalContributions"]),
            "commits": int(cc["totalCommitContributions"]),
            "prs": int(cc["totalPullRequestContributions"]),
            "issues": int(cc["totalIssueContributions"]),
            "as_of": as_of,
            "updatedAt": updated_iso,
        }
        prof["archive"] = archive
        for item in prof.get("projects", {}).get("items", []):
            repo_name = item.get("repo")
            if repo_name in stars_by_repo:
                item["stars"] = stars_by_repo[repo_name]
        PROFILE_PATH.write_text(json.dumps(prof, indent=2), encoding="utf-8")
        if DOCS_DATA.exists():
            (DOCS_DATA / "profile.json").write_text(json.dumps(prof, indent=2), encoding="utf-8")

    return stats_out, contrib_out


def main() -> None:
    ap = argparse.ArgumentParser(description="Fetch all live public GitHub stats for ur-sriram.")
    ap.add_argument("--fetch", action="store_true", help="Fetch fresh metrics from GitHub GraphQL API.")
    args = ap.parse_args()

    if not args.fetch:
        if STATS_PATH.exists():
            s = json.loads(STATS_PATH.read_text(encoding="utf-8"))
            print(f"[OK] Cached stats: stars={s['stars']} contribs={s['contribs']} repos={s['repos']} followers={s['followers']}")
        else:
            raise SystemExit("assets/stats.json not found — run with --fetch first.")
        return

    user_data = fetch_all(USERNAME)
    stats_out, _ = process_and_write(user_data)
    print(
        f"[OK] Live stats updated: stars={stats_out['stars']} contribs={stats_out['contribs']} "
        f"repos={stats_out['repos']} ({stats_out['originalRepos']}+{stats_out['forkRepos']} forks) "
        f"followers={stats_out['followers']} prs={stats_out['prs']} issues={stats_out['issues']}"
    )


if __name__ == "__main__":
    main()

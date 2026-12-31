"""Fetch GitHub contribution stats via GraphQL and write data/stats.json."""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

import requests

from stats_utils import compute_ist_window, compute_stats

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
CONTENT_PATH = DATA_DIR / "content.json"
OUT_PATH = DATA_DIR / "stats.json"

GRAPHQL_URL = "https://api.github.com/graphql"
QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
          }
        }
      }
    }
    repositories(privacy: PUBLIC, isFork: false) {
      totalCount
    }
  }
}
"""


def get_username() -> str:
    data = json.loads(CONTENT_PATH.read_text(encoding="utf-8"))
    username = data.get("profile", {}).get("username")
    if not username:
        raise ValueError("content.json is missing required key: 'profile.username'")
    return username


def fetch_graphql(token: str, login: str, from_iso: str, to_iso: str) -> dict:
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }
    payload = {
        "query": QUERY,
        "variables": {"login": login, "from": from_iso, "to": to_iso},
    }

    last_error: Exception | None = None
    for attempt in range(1, 4):
        try:
            resp = requests.post(GRAPHQL_URL, headers=headers, json=payload, timeout=20)
            if resp.status_code >= 500:
                raise RuntimeError(f"GitHub API returned HTTP {resp.status_code}")
            if resp.status_code == 401:
                raise RuntimeError("GH_STATS_TOKEN was rejected (HTTP 401 Unauthorized).")
            resp.raise_for_status()
            body = resp.json()
            if body.get("errors"):
                raise RuntimeError(f"GraphQL errors: {body['errors']}")
            user = (body.get("data") or {}).get("user")
            if not user:
                raise RuntimeError(f"GitHub user '{login}' not found in API response.")
            return user
        except Exception as exc:
            last_error = exc
            if attempt < 3:
                wait = attempt * 2
                print(f"Attempt {attempt} failed ({exc}). Retrying in {wait}s...", file=sys.stderr)
                time.sleep(wait)
    raise RuntimeError(f"Failed to fetch stats after 3 attempts: {last_error}")


def main() -> int:
    token = os.environ.get("GH_STATS_TOKEN", "").strip()
    if not token:
        print(
            "Error: GH_STATS_TOKEN environment variable is missing. "
            "Provide a GitHub personal access token with 'read:user' scope "
            "to include private contributions.",
            file=sys.stderr,
        )
        return 1

    try:
        login = get_username()
        from_iso, to_iso, today_str = compute_ist_window()
        user = fetch_graphql(token, login, from_iso, to_iso)
        calendar = user["contributionsCollection"]["contributionCalendar"]
        repo_count = user["repositories"]["totalCount"]
        stats = compute_stats(calendar, repo_count, today_str=today_str)

        OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = OUT_PATH.with_suffix(".json.tmp")
        tmp_path.write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
        tmp_path.replace(OUT_PATH)

        print(
            f"Wrote {OUT_PATH.relative_to(ROOT)} "
            f"(total={stats['total_contributions']}, "
            f"streak={stats['current_streak']}, "
            f"longest={stats['longest_streak']}, "
            f"repos={stats['public_repo_count']})"
        )
        return 0
    except Exception as exc:
        print(f"Error fetching stats: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

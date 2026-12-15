"""Self-hosted GitHub GraphQL telemetry fetcher and CRT SVG renderer."""

from __future__ import annotations

import argparse
import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

from crt_theme import PALETTE, WIDTH, crt_overlay, crt_shell, esc

ROOT = Path(__file__).resolve().parent.parent
OUT_FILE = ROOT / "assets" / "stats-terminal.svg"

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    followers {
      totalCount
    }
    repositories(
      first: 100
      ownerAffiliations: OWNER
      isFork: false
      privacy: PUBLIC
      orderBy: { field: STARGAZERS, direction: DESC }
    ) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10, orderBy: { field: SIZE, direction: DESC }) {
          edges {
            size
            node {
              name
              color
            }
          }
        }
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
            contributionCount
            date
          }
        }
      }
    }
  }
}
"""


def fetch_github_stats(username: str, token: str) -> dict:
    """Fetch public profile telemetry via GitHub GraphQL API."""
    payload = json.dumps({"query": GRAPHQL_QUERY, "variables": {"login": username}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "eshwarchandrams07-dev-profile-telemetry",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if "errors" in data:
        raise RuntimeError(f"GraphQL errors: {data['errors']}")
    user = data.get("data", {}).get("user")
    if not user:
        raise RuntimeError(f"User {username!r} not found in GraphQL response")
    return user


def compute_streak(weeks: list[dict]) -> int:
    """Compute current consecutive daily public contribution streak."""
    days: dict[str, int] = {}
    for week in weeks:
        for day in week.get("contributionDays", []):
            days[day["date"]] = int(day["contributionCount"])
    if not days:
        return 0

    today = datetime.now(timezone.utc).date()
    # Allow streak to continue if today has 0 commits so far, checking from yesterday.
    cursor = today if days.get(today.isoformat(), 0) > 0 else today - timedelta(days=1)
    streak = 0
    while days.get(cursor.isoformat(), 0) > 0:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


def parse_metrics(user: dict) -> dict:
    """Aggregate raw GraphQL user data into display metrics and language shares."""
    repos_conn = user.get("repositories", {})
    repo_nodes = repos_conn.get("nodes", [])
    total_stars = sum(int(node.get("stargazerCount", 0)) for node in repo_nodes)

    lang_bytes: dict[str, dict] = {}
    for node in repo_nodes:
        for edge in node.get("languages", {}).get("edges", []):
            size = int(edge.get("size", 0))
            lang_node = edge.get("node", {})
            name = lang_node.get("name")
            if not name or size <= 0:
                continue
            entry = lang_bytes.setdefault(name, {"bytes": 0, "color": lang_node.get("color") or PALETTE["phosphor"]})
            entry["bytes"] += size

    total_lang_bytes = sum(v["bytes"] for v in lang_bytes.values())
    top_langs = sorted(lang_bytes.items(), key=lambda kv: kv[1]["bytes"], reverse=True)[:5]
    languages = [
        {
            "name": name,
            "pct": (info["bytes"] / total_lang_bytes) * 100.0 if total_lang_bytes else 0.0,
            "color": info["color"],
        }
        for name, info in top_langs
    ]

    contrib = user.get("contributionsCollection", {})
    calendar = contrib.get("contributionCalendar", {})
    streak = compute_streak(calendar.get("weeks", []))

    return {
        "synced": True,
        "repos": int(repos_conn.get("totalCount", 0)),
        "stars": total_stars,
        "contributions": int(calendar.get("totalContributions", 0)),
        "commits": int(contrib.get("totalCommitContributions", 0)),
        "prs_issues": int(contrib.get("totalPullRequestContributions", 0))
        + int(contrib.get("totalIssueContributions", 0)),
        "followers": int(user.get("followers", {}).get("totalCount", 0)),
        "streak": streak,
        "languages": languages,
        "updated": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    }


def standby_metrics() -> dict:
    """Return an honest standby state when no GitHub token is available."""
    return {
        "synced": False,
        "repos": "--",
        "stars": "--",
        "contributions": "--",
        "commits": "--",
        "prs_issues": "--",
        "followers": "--",
        "streak": "--",
        "languages": [],
        "updated": "STANDBY",
    }


def render_stats_svg(username: str, metrics: dict) -> str:
    """Render the self-hosted telemetry CRT terminal SVG."""
    height = 224
    synced = bool(metrics["synced"])
    status_text = f"SYNCED // {metrics['updated']}" if synced else "STANDBY // AWAITING ACTION"
    status_color = PALETTE["phosphor"] if synced else PALETTE["amber"]

    shell = crt_shell(
        prefix="stats",
        width=WIDTH,
        height=height,
        title=f"eshwar@crt-os: ~/telemetry.sh — @{username}",
        status_text=status_text,
        status_color=status_color,
    )

    parts: list[str] = [shell]

    # Left pane: system metrics
    left_x = 28
    parts.append(
        f'  <text x="{left_x}" y="66" class="mono" font-size="11.5" font-weight="700" '
        f'fill="{PALETTE["phosphor"]}">SYSTEM_TELEMETRY</text>'
    )
    streak_val = f"{metrics['streak']}d" if synced else "--"
    rows = [
        ("PUBLIC REPOS", metrics["repos"], PALETTE["cyan"]),
        ("TOTAL STARS", metrics["stars"], PALETTE["amber"]),
        ("CONTRIBS (1Y)", metrics["contributions"], PALETTE["phosphor"]),
        ("CURRENT STREAK", streak_val, PALETTE["magenta"]),
        ("PRS & ISSUES", metrics["prs_issues"], PALETTE["white"]),
        ("FOLLOWERS", metrics["followers"], PALETTE["white"]),
    ]

    row_y = 92
    for label, value, val_color in rows:
        parts.append(
            f'  <text x="{left_x}" y="{row_y}" class="mono" font-size="11.5" '
            f'fill="{PALETTE["muted"]}">{esc(label):<15} :</text>'
        )
        parts.append(
            f'  <text x="348" y="{row_y}" text-anchor="end" class="mono" font-size="12" '
            f'font-weight="700" fill="{esc(val_color)}">{esc(value)}</text>'
        )
        row_y += 21

    # Divider
    parts.append(f'  <line x1="380" y1="50" x2="380" y2="206" stroke="{PALETTE["border"]}"/>')

    # Right pane: top languages bar meter
    right_x = 404
    parts.append(
        f'  <text x="{right_x}" y="66" class="mono" font-size="11.5" font-weight="700" '
        f'fill="{PALETTE["cyan"]}">TOP_LANGUAGES.BIN</text>'
    )

    languages = metrics.get("languages", [])
    bar_max_w = 220
    if languages:
        ly = 94
        for lang in languages:
            name = str(lang["name"])[:14]
            pct = float(lang["pct"])
            color = str(lang["color"])
            fill_w = max(4, int(round((pct / 100.0) * bar_max_w)))
            parts.append(
                f'  <circle cx="{right_x + 5}" cy="{ly - 4}" r="4" fill="{esc(color)}"/>'
            )
            parts.append(
                f'  <text x="{right_x + 16}" y="{ly}" class="mono" font-size="11.5" '
                f'fill="{PALETTE["white"]}">{esc(name)}</text>'
            )
            parts.append(
                f'  <rect x="{right_x + 132}" y="{ly - 9}" width="{bar_max_w}" height="10" '
                f'rx="3" fill="{PALETTE["bg_panel"]}" stroke="{PALETTE["border"]}"/>'
            )
            parts.append(
                f'  <rect x="{right_x + 132}" y="{ly - 9}" width="{fill_w}" height="10" '
                f'rx="3" fill="{esc(color)}"/>'
            )
            parts.append(
                f'  <text x="812" y="{ly}" text-anchor="end" class="mono" font-size="11" '
                f'fill="{PALETTE["muted"]}">{pct:4.1f}%</text>'
            )
            ly += 24
    else:
        msg = (
            "No public language bytes detected yet."
            if synced
            else 'Run "Update Telemetry & Snake" workflow to sync live stats.'
        )
        parts.append(
            f'  <rect x="{right_x}" y="88" width="408" height="68" rx="8" '
            f'fill="{PALETTE["bg_panel"]}" stroke="{PALETTE["border"]}" stroke-dasharray="4 4"/>'
        )
        parts.append(
            f'  <text x="{right_x + 16}" y="116" class="mono" font-size="11.5" '
            f'fill="{PALETTE["amber"]}">&gt; STATUS: {("EMPTY" if synced else "STANDBY")}</text>'
        )
        parts.append(
            f'  <text x="{right_x + 16}" y="138" class="mono" font-size="10.5" '
            f'fill="{PALETTE["muted"]}">{esc(msg)}</text>'
        )

    parts.append(crt_overlay("stats", WIDTH, height))
    return "\n".join(parts) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate self-hosted GitHub telemetry CRT SVG.")
    parser.add_argument(
        "--user",
        default=os.environ.get("GITHUB_REPOSITORY_OWNER", "eshwarchandrams07-dev"),
        help="GitHub username to query.",
    )
    parser.add_argument(
        "--standby",
        action="store_true",
        help="Render standby SVG without calling GitHub API.",
    )
    args = parser.parse_args()

    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if args.standby or not token:
        metrics = standby_metrics()
    else:
        try:
            user_data = fetch_github_stats(args.user, token)
            metrics = parse_metrics(user_data)
        except (urllib.error.URLError, RuntimeError, TimeoutError) as exc:
            print(f"Warning: failed to fetch GitHub telemetry ({exc}); rendering standby card.")
            metrics = standby_metrics()

    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUT_FILE.write_text(render_stats_svg(args.user, metrics), encoding="utf-8")
    print(f"Wrote {OUT_FILE} (synced={metrics['synced']}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

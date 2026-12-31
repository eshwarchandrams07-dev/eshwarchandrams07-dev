"""Self-hosted GitHub GraphQL telemetry fetcher and Noir Ember Neovim SVG renderer."""

from __future__ import annotations

import argparse
import json
import math
import os
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from crt_theme import (
    FONT_MONO,
    PALETTE,
    WIDTH,
    esc,
    render_gradient_waves_bg,
    render_gradient_waves_defs,
)

ROOT = Path(__file__).resolve().parent.parent
PROFILE_FILE = ROOT / "profile.json"
STATS_OUT_FILE = ROOT / "assets" / "stats-terminal.svg"
DASHBOARD_OUT_FILE = ROOT / "assets" / "nvim-dashboard.svg"

ASCII_LOGO = [
    "███████╗███████╗██╗  ██╗██╗    ██╗ █████╗ ██████╗ ",
    "██╔════╝██╔════╝██║  ██║██║    ██║██╔══██╗██╔══██╗",
    "█████╗  ███████╗███████║██║ █╗ ██║███████║██████╔╝",
    "██╔══╝  ╚════██║██╔══██║██║███╗██║██╔══██║██╔══██╗",
    "███████╗███████║██║  ██║╚███╔███╔╝██║  ██║██║  ██║",
    "╚══════╝╚══════╝╚═╝  ╚═╝ ╚══╝╚══╝ ╚═╝  ╚═╝╚═╝  ╚═╝",
]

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


def load_profile() -> dict:
    """Load profile.json with safe defaults."""
    defaults = {
        "identity": {
            "user": "Eshwar",
            "handle": "eshwarchandrams07-dev",
            "role": "Developer // Builder",
            "location": "Earth / Terminal",
        },
        "currently": {
            "building": "Cool projects & interactive tools",
            "learning": "Systems, AI & creative engineering",
            "focus": "High-craft developer tooling",
            "status": "ONLINE // SHIPPING",
        },
        "stack": {
            "languages": ["TypeScript", "Python", "Go"],
            "tools": ["Git", "Docker", "Terminal"],
            "editor": "Neovim (LazyVim)",
            "lsp": ["tsserver", "pyright", "gopls"],
        },
        "ask_me": {
            "topics": [
                "Code & system architecture",
                "Interactive CLI & web tools",
                "AI engineering & side quests",
            ],
            "github": "@eshwarchandrams07-dev",
        },
    }
    if not PROFILE_FILE.exists():
        return defaults
    loaded = json.loads(PROFILE_FILE.read_text(encoding="utf-8"))
    for key, val in defaults.items():
        if key not in loaded or not isinstance(loaded[key], dict):
            loaded[key] = val
    return loaded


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


def compute_streaks(weeks: list[dict]) -> tuple[int, int]:
    """Compute (current_streak, longest_streak) in consecutive daily contributions."""
    days: dict[date, int] = {}
    for week in weeks:
        for day in week.get("contributionDays", []):
            days[date.fromisoformat(day["date"])] = int(day["contributionCount"])
    if not days:
        return 0, 0

    today = datetime.now(timezone.utc).date()
    cursor = today if days.get(today, 0) > 0 else today - timedelta(days=1)
    current = 0
    while days.get(cursor, 0) > 0:
        current += 1
        cursor -= timedelta(days=1)

    longest = 0
    run = 0
    prev_day: date | None = None
    for day_dt, count in sorted(days.items()):
        if count > 0:
            if prev_day is not None and day_dt == prev_day + timedelta(days=1):
                run += 1
            else:
                run = 1
            if run > longest:
                longest = run
        else:
            run = 0
        prev_day = day_dt

    return current, max(longest, current)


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
            entry = lang_bytes.setdefault(name, {"bytes": 0, "color": lang_node.get("color") or PALETTE["gold"]})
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
    streak, longest_streak = compute_streaks(calendar.get("weeks", []))
    now = datetime.now(timezone.utc)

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
        "longest_streak": longest_streak,
        "languages": languages,
        "updated": now.strftime("%Y-%m-%d %H:%M UTC"),
        "clock": now.strftime("%H:%M UTC"),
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
        "longest_streak": "--",
        "languages": [],
        "updated": "STANDBY",
        "clock": "STANDBY",
    }


def build_wave_path(origin_x: int, center_y: int, period: int, cycles: int, amp: float, mod_cycles: int, use_cos: bool) -> str:
    """Generate a smooth periodic SVG polyline path that loops seamlessly across `period`."""
    total_w = period * 2
    pts: list[str] = []
    for dx in range(0, total_w + 1, 4):
        phase = 2.0 * math.pi * cycles * (dx / period)
        if use_cos:
            y = center_y + math.cos(phase) * amp
        else:
            mod = math.cos(2.0 * math.pi * mod_cycles * (dx / period))
            y = center_y + math.sin(phase) * amp * mod
        cmd = "M" if dx == 0 else "L"
        pts.append(f"{cmd} {origin_x + dx} {y:.1f}")
    return " ".join(pts)


def render_bufferline(active_tab: str, handle: str, diff_label: str) -> str:
    """Render the translucent glass Neovim top bufferline tab bar."""
    tabs = [
        ("identity.lua", PALETTE["gold"], 124),
        ("currently.lua", PALETTE["sage"], 130),
        ("stack.lua", PALETTE["ember"], 108),
        ("telemetry.sh", PALETTE["amber"], 122),
    ]
    parts: list[str] = [
        f'  <path d="M 1 10 A 9 9 0 0 1 10 1 L {WIDTH - 10} 1 A 9 9 0 0 1 {WIDTH - 1} 10 L {WIDTH - 1} 35 L 1 35 Z" fill="{PALETTE["glass"]}" fill-opacity="0.80"/>',
        f'  <line x1="1" y1="35" x2="{WIDTH - 1}" y2="35" stroke="{PALETTE["glass_border"]}" stroke-opacity="0.18"/>',
    ]
    cx = 1
    for name, dot_color, tab_w in tabs:
        is_active = name == active_tab
        if is_active:
            parts.append(
                f'  <rect x="{cx}" y="1" width="{tab_w}" height="34" fill="{PALETTE["bg_main"]}" fill-opacity="0.66"/>'
            )
            parts.append(f'  <rect x="{cx}" y="1" width="{tab_w}" height="2.5" fill="{PALETTE["gold"]}"/>')
        parts.append(f'  <circle cx="{cx + 16}" cy="18" r="3.5" fill="{dot_color}"/>')
        txt_fill = PALETTE["fg"] if is_active else PALETTE["fg_dim"]
        txt_op = "" if is_active else ' fill-opacity="0.68"'
        parts.append(
            f'  <text x="{cx + 28}" y="22" class="mono" font-size="11.5" fill="{txt_fill}"{txt_op}>{esc(name)}</text>'
        )
        cx += tab_w
        parts.append(
            f'  <line x1="{cx}" y1="1" x2="{cx}" y2="35" stroke="{PALETTE["glass_border"]}" stroke-opacity="0.14"/>'
        )

    parts.append(
        f'  <text x="{WIDTH - 242}" y="22" text-anchor="end" class="mono" font-size="11" '
        f'fill="{PALETTE["sage"]}">{esc(diff_label)}</text>'
    )
    parts.append(
        f'  <text x="{WIDTH - 14}" y="22" text-anchor="end" class="mono" font-size="11" '
        f'fill="{PALETTE["gold"]}">LazyVim // {esc(handle)}</text>'
    )
    return "\n".join(parts)


def render_lualine(height: int, active_file: str, lsp_text: str, tools_text: str, clock_text: str) -> str:
    """Render the translucent glass Neovim bottom lualine bar."""
    top_y = height - 31
    text_y = height - 11
    return f"""  <path d="M 1 {top_y} L {WIDTH - 1} {top_y} L {WIDTH - 1} {height - 10} A 9 9 0 0 1 {WIDTH - 10} {height - 1} L 10 {height - 1} A 9 9 0 0 1 1 {height - 10} Z" fill="{PALETTE['glass']}" fill-opacity="0.84"/>
  <line x1="1" y1="{top_y}" x2="{WIDTH - 1}" y2="{top_y}" stroke="{PALETTE['glass_border']}" stroke-opacity="0.18"/>
  <path d="M 1 {top_y + 1} L 70 {top_y + 1} L 70 {height - 1} L 10 {height - 1} A 9 9 0 0 1 1 {height - 10} Z" fill="{PALETTE['gold']}" fill-opacity="0.94"/>
  <text x="35" y="{text_y}" text-anchor="middle" class="mono" font-size="11" font-weight="700" fill="{PALETTE['dark_ink']}">NORMAL</text>
  <rect x="70" y="{top_y + 1}" width="76" height="30" fill="{PALETTE['border']}" fill-opacity="0.78"/>
  <text x="108" y="{text_y}" text-anchor="middle" class="mono" font-size="11" fill="{PALETTE['ember']}">&#9095; main</text>
  <text x="160" y="{text_y}" class="mono" font-size="11" fill="{PALETTE['fg_dim']}">{esc(active_file)}</text>
  <text x="548" y="{text_y}" text-anchor="end" class="mono" font-size="11" fill="{PALETTE['silver']}">{esc(lsp_text)}</text>
  <text x="750" y="{text_y}" text-anchor="end" class="mono" font-size="11" fill="{PALETTE['sage']}">{esc(tools_text)}</text>
  <path d="M 766 {top_y + 1} L {WIDTH - 1} {top_y + 1} L {WIDTH - 1} {height - 10} A 9 9 0 0 1 {WIDTH - 10} {height - 1} L 766 {height - 1} Z" fill="{PALETTE['gold']}" fill-opacity="0.94"/>
  <text x="813" y="{text_y}" text-anchor="middle" class="mono" font-size="11" font-weight="700" fill="{PALETTE['dark_ink']}">{esc(clock_text)}</text>"""


def render_ansi_shadow_logo(origin_x: int, origin_y: int) -> str:
    """Render the exact ANSI Shadow ASCII art cleanly in SVG without font fallback stripes."""
    cw = 7.0
    ch = 13.0
    d = 1.4
    fill_color = "url(#logo-amber-ember)"
    shadow_color = "#5c2012"

    blocks: list[str] = []
    shadows: list[str] = []

    for r_idx, row in enumerate(ASCII_LOGO):
        y = origin_y + r_idx * ch
        c_idx = 0
        n = len(row)
        while c_idx < n:
            ch_val = row[c_idx]
            if ch_val == "█":
                start = c_idx
                while c_idx < n and row[c_idx] == "█":
                    c_idx += 1
                bx = origin_x + start * cw
                bw = (c_idx - start) * cw
                blocks.append(
                    f'    <rect x="{bx:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{ch:.1f}" fill="{fill_color}"/>'
                )
                continue

            x = origin_x + c_idx * cw
            mx = x + cw / 2.0
            my = y + ch / 2.0
            if ch_val == "═":
                shadows.append(f"M {x:.1f} {my - d:.1f} H {x + cw:.1f} M {x:.1f} {my + d:.1f} H {x + cw:.1f}")
            elif ch_val == "║":
                shadows.append(f"M {mx - d:.1f} {y:.1f} V {y + ch:.1f} M {mx + d:.1f} {y:.1f} V {y + ch:.1f}")
            elif ch_val == "╔":
                shadows.append(
                    f"M {mx - d:.1f} {y + ch:.1f} V {my - d:.1f} H {x + cw:.1f} "
                    f"M {mx + d:.1f} {y + ch:.1f} V {my + d:.1f} H {x + cw:.1f}"
                )
            elif ch_val == "╗":
                shadows.append(
                    f"M {x:.1f} {my - d:.1f} H {mx + d:.1f} V {y + ch:.1f} "
                    f"M {x:.1f} {my + d:.1f} H {mx - d:.1f} V {y + ch:.1f}"
                )
            elif ch_val == "╚":
                shadows.append(
                    f"M {mx - d:.1f} {y:.1f} V {my + d:.1f} H {x + cw:.1f} "
                    f"M {mx + d:.1f} {y:.1f} V {my - d:.1f} H {x + cw:.1f}"
                )
            elif ch_val == "╝":
                shadows.append(
                    f"M {x:.1f} {my + d:.1f} H {mx + d:.1f} V {y:.1f} "
                    f"M {x:.1f} {my - d:.1f} H {mx - d:.1f} V {y:.1f}"
                )
            c_idx += 1

    shadow_path = " ".join(shadows)
    return (
        "  <g>\n"
        f'    <path d="{shadow_path}" fill="none" stroke="{shadow_color}" stroke-width="1" stroke-linecap="square"/>\n'
        + "\n".join(blocks)
        + "\n  </g>"
    )


def render_dashboard_svg(username: str, metrics: dict, profile: dict) -> str:
    """Render Noir Ember Neovim Dashboard SVG with crisp vector wordmark & live waveform."""
    height = 376
    identity = profile["identity"]
    currently = profile["currently"]
    stack = profile["stack"]
    user_name = str(identity.get("user", "Eshwar"))[:28]
    handle = str(identity.get("handle", username))[:28]
    role = str(identity.get("role", "Developer // Builder"))[:34]
    location = str(identity.get("location", "Earth / Terminal"))[:34]
    status_str = str(currently.get("status", "ONLINE // SHIPPING"))[:28]
    editor_str = str(stack.get("editor", "Neovim (LazyVim)"))[:28]
    lsp_list = ", ".join(str(x) for x in stack.get("lsp", ["tsserver", "pyright", "gopls"]))[:28]
    tools_list = " • ".join(str(x) for x in stack.get("tools", ["Git", "Docker", "Terminal"]))[:24]

    synced = bool(metrics["synced"])
    if synced:
        wave_meta = f"{metrics['contributions']:,} commits • {metrics['streak']}d • {metrics['longest_streak']}d best"
        diff_label = f"+{metrics['commits']} ~{metrics['prs_issues']} -0"
    else:
        wave_meta = "STANDBY // RUN WORKFLOW"
        diff_label = "+12 ~3 -0"

    wave1 = build_wave_path(446, 300, period=376, cycles=4, amp=11.0, mod_cycles=1, use_cos=False)
    wave2 = build_wave_path(446, 300, period=376, cycles=3, amp=7.5, mod_cycles=1, use_cos=True)

    parts: list[str] = [
        f"""<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" viewBox="0 0 {WIDTH} {height}" role="img" aria-label="Neovim Dashboard — {esc(handle)}">
  <defs>
{render_gradient_waves_defs(height)}
    <linearGradient id="logo-amber-ember" gradientUnits="userSpaceOnUse" x1="0" y1="86" x2="0" y2="164">
      <stop offset="0%" stop-color="#f3d9a8"/>
      <stop offset="52%" stop-color="#e08e45"/>
      <stop offset="100%" stop-color="#b84426"/>
    </linearGradient>
    <clipPath id="wave-clip">
      <rect x="446" y="276" width="376" height="48"/>
    </clipPath>
    <style>
      .mono {{ font-family: {FONT_MONO}; }}
      @keyframes nvim-blink {{
        0%, 49% {{ opacity: 1; }}
        50%, 100% {{ opacity: 0; }}
      }}
      @keyframes wave-scroll-a {{
        0% {{ transform: translateX(0px); }}
        100% {{ transform: translateX(-376px); }}
      }}
      @keyframes wave-scroll-b {{
        0% {{ transform: translateX(-376px); }}
        100% {{ transform: translateX(0px); }}
      }}
      .nvim-cursor {{ animation: nvim-blink 1s steps(1, end) infinite; }}
      .wave-a {{ animation: wave-scroll-a 5.5s linear infinite; }}
      .wave-b {{ animation: wave-scroll-b 4.4s linear infinite; }}
    </style>
  </defs>
{render_gradient_waves_bg(height, phase_shift=0.0)}""",
        render_bufferline("identity.lua", handle, diff_label),
    ]

    # Left Pane: Translucent glass card + crisp vector wordmark + Telescope prompt + session metadata
    parts.append(
        f'  <rect x="22" y="52" width="388" height="278" rx="8" fill="{PALETTE["glass"]}" fill-opacity="0.84" stroke="{PALETTE["glass_border"]}" stroke-opacity="0.22"/>'
    )
    parts.append(
        '  <rect x="22.5" y="52.5" width="387" height="277" rx="7.5" fill="url(#gw-glass-sheen)"/>'
    )
    parts.append(
        f'  <text x="42" y="75" class="mono" font-size="10.5" font-weight="700" fill="{PALETTE["muted"]}">NVIM v0.10 // LAZYVIM PROFILE</text>'
    )
    parts.append(render_ansi_shadow_logo(origin_x=41, origin_y=86))
    parts.append(
        f'  <text x="42" y="182" class="mono" font-size="11.5" fill="{PALETTE["sage"]}">:Telescope</text>'
    )
    parts.append(
        f'  <text x="118" y="182" class="mono" font-size="11.5" fill="{PALETTE["fg"]}">find_files --profile={esc(user_name.lower())}</text>'
    )
    cursor_x = 118 + int((21 + len(user_name)) * 6.9) + 4
    parts.append(
        f'  <rect x="{min(cursor_x, 392)}" y="171" width="7" height="13" fill="{PALETTE["gold"]}" class="nvim-cursor"/>'
    )
    parts.append(
        f'  <line x1="42" y1="202" x2="390" y2="202" stroke="{PALETTE["glass_border"]}" stroke-opacity="0.16" stroke-dasharray="4 4"/>'
    )

    session_rows = [
        ("USER", user_name, PALETTE["gold"]),
        ("EDITOR", editor_str, PALETTE["ember"]),
        ("STATUS", status_str, PALETTE["sage"]),
        ("NAV", "Use interactive buttons below", PALETTE["silver"]),
    ]
    sy = 226
    for skey, sval, scolor in session_rows:
        parts.append(
            f'  <text x="42" y="{sy}" class="mono" font-size="11" fill="{PALETTE["muted"]}">{esc(skey):<7} :</text>'
        )
        parts.append(
            f'  <text x="116" y="{sy}" class="mono" font-size="11.5" fill="{scolor}">{esc(sval)}</text>'
        )
        sy += 24

    # Right Pane: Translucent glass code buffer card
    parts.append(
        f'  <rect x="430" y="52" width="408" height="182" rx="8" fill="{PALETTE["glass"]}" fill-opacity="0.84" stroke="{PALETTE["glass_border"]}" stroke-opacity="0.22"/>'
    )
    parts.append(
        '  <rect x="430.5" y="52.5" width="407" height="181" rx="7.5" fill="url(#gw-glass-sheen)"/>'
    )
    parts.append(
        f'  <text x="446" y="72" class="mono" font-size="11" fill="{PALETTE["silver"]}">~/{esc(handle)}/identity.lua</text>'
    )
    parts.append(
        f'  <text x="822" y="72" text-anchor="end" class="mono" font-size="11" fill="{PALETTE["muted"]}">lua &#8226; utf-8</text>'
    )
    parts.append(
        f'  <line x1="446" y1="82" x2="822" y2="82" stroke="{PALETTE["glass_border"]}" stroke-opacity="0.16"/>'
    )

    # Highlighted line 2 background
    parts.append(
        f'  <rect x="440" y="108" width="388" height="19" rx="4" fill="{PALETTE["gold"]}" fill-opacity="0.11"/>'
    )

    code_rows = [
        (
            1,
            False,
            f'<tspan fill="{PALETTE["ember"]}">local</tspan> <tspan fill="{PALETTE["gold"]}">profile</tspan> <tspan fill="{PALETTE["operator"]}">=</tspan> <tspan fill="{PALETTE["fg"]}">{{</tspan>',
        ),
        (
            2,
            True,
            f'  <tspan fill="{PALETTE["ember"]}">user</tspan> <tspan fill="{PALETTE["operator"]}">=</tspan> <tspan fill="{PALETTE["sage"]}">"{esc(user_name)}"</tspan><tspan fill="{PALETTE["fg"]}">,</tspan>',
        ),
        (
            3,
            False,
            f'  <tspan fill="{PALETTE["ember"]}">handle</tspan> <tspan fill="{PALETTE["operator"]}">=</tspan> <tspan fill="{PALETTE["sage"]}">"{esc(handle)}"</tspan><tspan fill="{PALETTE["fg"]}">,</tspan>',
        ),
        (
            4,
            False,
            f'  <tspan fill="{PALETTE["ember"]}">role</tspan> <tspan fill="{PALETTE["operator"]}">=</tspan> <tspan fill="{PALETTE["sage"]}">"{esc(role)}"</tspan><tspan fill="{PALETTE["fg"]}">,</tspan>',
        ),
        (
            5,
            False,
            f'  <tspan fill="{PALETTE["ember"]}">location</tspan> <tspan fill="{PALETTE["operator"]}">=</tspan> <tspan fill="{PALETTE["sage"]}">"{esc(location)}"</tspan><tspan fill="{PALETTE["fg"]}">,</tspan>',
        ),
        (
            6,
            False,
            f'<tspan fill="{PALETTE["fg"]}">}}</tspan>',
        ),
        (
            7,
            False,
            f'<tspan fill="{PALETTE["muted"]}" font-style="italic">-- Shipping tools &amp; systems in public</tspan>',
        ),
    ]
    cy = 101
    for ln, is_hl, content_svg in code_rows:
        ln_color = PALETTE["gold"] if is_hl else PALETTE["line_nr"]
        ln_weight = ' font-weight="700"' if is_hl else ""
        parts.append(
            f'  <text x="462" y="{cy}" text-anchor="end" class="mono" font-size="11"{ln_weight} fill="{ln_color}">{ln}</text>'
        )
        parts.append(
            f'  <text x="474" y="{cy}" class="mono" font-size="11.5" xml:space="preserve">{content_svg}</text>'
        )
        cy += 20

    # Right Pane: Translucent glass commit waveform card
    parts.append(
        f'  <rect x="430" y="246" width="408" height="84" rx="8" fill="{PALETTE["glass"]}" fill-opacity="0.84" stroke="{PALETTE["glass_border"]}" stroke-opacity="0.22"/>'
    )
    parts.append(
        '  <rect x="430.5" y="246.5" width="407" height="83" rx="7.5" fill="url(#gw-glass-sheen)"/>'
    )
    parts.append(
        f'  <text x="446" y="266" class="mono" font-size="10.5" fill="{PALETTE["muted"]}">COMMIT_WAVEFORM // '
        f'<tspan fill="{PALETTE["sage"]}" font-weight="700">{"LIVE" if synced else "READY"}</tspan></text>'
    )
    parts.append(
        f'  <text x="822" y="266" text-anchor="end" class="mono" font-size="10.5" fill="{PALETTE["muted"]}">{esc(wave_meta)}</text>'
    )
    parts.append('  <g clip-path="url(#wave-clip)">')
    parts.append(
        f'    <path d="{wave1}" fill="none" stroke="{PALETTE["gold"]}" stroke-width="1.8" class="wave-a"/>'
    )
    parts.append(
        f'    <path d="{wave2}" fill="none" stroke="{PALETTE["silver"]}" stroke-opacity="0.62" stroke-width="1.3" class="wave-b"/>'
    )
    parts.append("  </g>")

    parts.append(render_lualine(height, "identity.lua", f"LSP: {lsp_list}", tools_list, str(metrics["clock"])))
    parts.append(
        f'  <rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{height - 1}" rx="10" fill="none" stroke="url(#gw-frame-stroke)"/>'
    )
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def render_stats_svg(username: str, metrics: dict, profile: dict) -> str:
    """Render the detailed Noir Ember Neovim telemetry buffer SVG over Noir Ember waves."""
    height = 282
    stack = profile["stack"]
    lsp_list = ", ".join(str(x) for x in stack.get("lsp", ["tsserver", "pyright", "gopls"]))[:28]
    tools_list = " • ".join(str(x) for x in stack.get("tools", ["Git", "Docker", "Terminal"]))[:24]
    synced = bool(metrics["synced"])
    diff_label = f"+{metrics['commits']} ~{metrics['prs_issues']} -0" if synced else "STANDBY"

    parts: list[str] = [
        f"""<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" viewBox="0 0 {WIDTH} {height}" role="img" aria-label="Neovim Telemetry — {esc(username)}">
  <defs>
{render_gradient_waves_defs(height)}
    <style>
      .mono {{ font-family: {FONT_MONO}; }}
    </style>
  </defs>
{render_gradient_waves_bg(height, phase_shift=1.35)}""",
        render_bufferline("telemetry.sh", username, diff_label),
    ]

    # Left translucent glass pane card
    parts.append(
        f'  <rect x="22" y="50" width="376" height="186" rx="8" fill="{PALETTE["glass"]}" fill-opacity="0.84" stroke="{PALETTE["glass_border"]}" stroke-opacity="0.22"/>'
    )
    parts.append(
        '  <rect x="22.5" y="50.5" width="375" height="185" rx="7.5" fill="url(#gw-glass-sheen)"/>'
    )
    parts.append(
        f'  <text x="38" y="72" class="mono" font-size="11.5" font-weight="700" '
        f'fill="{PALETTE["gold"]}">SYSTEM_TELEMETRY</text>'
    )
    parts.append(
        f'  <text x="382" y="72" text-anchor="end" class="mono" font-size="10.5" '
        f'fill="{PALETTE["sage"] if synced else PALETTE["amber"]}">{"SYNCED" if synced else "STANDBY"}</text>'
    )
    parts.append(
        f'  <line x1="38" y1="82" x2="382" y2="82" stroke="{PALETTE["glass_border"]}" stroke-opacity="0.16"/>'
    )

    streak_val = f"{metrics['streak']}d" if synced else "--"
    longest_val = f"{metrics['longest_streak']}d" if synced else "--"
    rows = [
        ("PUBLIC REPOS", metrics["repos"], PALETTE["silver"]),
        ("TOTAL STARS", metrics["stars"], PALETTE["amber"]),
        ("CONTRIBS (1Y)", metrics["contributions"], PALETTE["sage"]),
        ("CURRENT STREAK", streak_val, PALETTE["ember"]),
        ("LONGEST STREAK", longest_val, PALETTE["gold"]),
        ("PRS & ISSUES", metrics["prs_issues"], PALETTE["fg"]),
        ("FOLLOWERS", metrics["followers"], PALETTE["fg"]),
    ]
    ry = 104
    for label, value, val_color in rows:
        parts.append(
            f'  <text x="38" y="{ry}" class="mono" font-size="11.5" fill="{PALETTE["muted"]}">{esc(label):<15} :</text>'
        )
        parts.append(
            f'  <text x="380" y="{ry}" text-anchor="end" class="mono" font-size="12" '
            f'font-weight="700" fill="{esc(val_color)}">{esc(value)}</text>'
        )
        ry += 20

    # Right translucent glass pane card
    parts.append(
        f'  <rect x="414" y="50" width="424" height="186" rx="8" fill="{PALETTE["glass"]}" fill-opacity="0.84" stroke="{PALETTE["glass_border"]}" stroke-opacity="0.22"/>'
    )
    parts.append(
        '  <rect x="414.5" y="50.5" width="423" height="185" rx="7.5" fill="url(#gw-glass-sheen)"/>'
    )
    parts.append(
        f'  <text x="430" y="72" class="mono" font-size="11.5" font-weight="700" '
        f'fill="{PALETTE["silver"]}">TOP_LANGUAGES.LUA</text>'
    )
    parts.append(
        f'  <text x="822" y="72" text-anchor="end" class="mono" font-size="10.5" '
        f'fill="{PALETTE["muted"]}">{esc(metrics["updated"])}</text>'
    )
    parts.append(
        f'  <line x1="430" y1="82" x2="822" y2="82" stroke="{PALETTE["glass_border"]}" stroke-opacity="0.16"/>'
    )

    languages = metrics.get("languages", [])
    bar_max_w = 216
    if languages:
        ly = 108
        for lang in languages:
            name = str(lang["name"])[:14]
            pct = float(lang["pct"])
            color = str(lang["color"])
            fill_w = max(4, int(round((pct / 100.0) * bar_max_w)))
            parts.append(f'  <circle cx="436" cy="{ly - 4}" r="4" fill="{esc(color)}"/>')
            parts.append(
                f'  <text x="448" y="{ly}" class="mono" font-size="11.5" fill="{PALETTE["fg"]}">{esc(name)}</text>'
            )
            parts.append(
                f'  <rect x="558" y="{ly - 9}" width="{bar_max_w}" height="10" rx="3" '
                f'fill="{PALETTE["bg_main"]}" fill-opacity="0.72" stroke="{PALETTE["glass_border"]}" stroke-opacity="0.18"/>'
            )
            parts.append(
                f'  <rect x="558" y="{ly - 9}" width="{fill_w}" height="10" rx="3" fill="{esc(color)}"/>'
            )
            parts.append(
                f'  <text x="822" y="{ly}" text-anchor="end" class="mono" font-size="11" '
                f'fill="{PALETTE["fg_dim"]}">{pct:4.1f}%</text>'
            )
            ly += 26
    else:
        msg = (
            "No public language bytes detected yet."
            if synced
            else 'Push or run "Update Telemetry & Snake" to sync stats.'
        )
        parts.append(
            f'  <rect x="432" y="106" width="388" height="74" rx="8" '
            f'fill="{PALETTE["bg_main"]}" fill-opacity="0.6" stroke="{PALETTE["glass_border"]}" stroke-opacity="0.24" stroke-dasharray="4 4"/>'
        )
        parts.append(
            f'  <text x="448" y="136" class="mono" font-size="11.5" '
            f'fill="{PALETTE["amber"]}">-- STATUS: {("EMPTY" if synced else "STANDBY")}</text>'
        )
        parts.append(
            f'  <text x="448" y="158" class="mono" font-size="10.5" fill="{PALETTE["muted"]}">{esc(msg)}</text>'
        )

    parts.append(render_lualine(height, "telemetry.sh", f"LSP: {lsp_list}", tools_list, str(metrics["clock"])))
    parts.append(
        f'  <rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{height - 1}" rx="10" fill="none" stroke="url(#gw-frame-stroke)"/>'
    )
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate Noir Ember Neovim dashboard and telemetry SVGs.")
    parser.add_argument(
        "--user",
        default=os.environ.get("GITHUB_REPOSITORY_OWNER", "eshwarchandrams07-dev"),
        help="GitHub username to query.",
    )
    parser.add_argument(
        "--standby",
        action="store_true",
        help="Render standby SVGs without calling GitHub API.",
    )
    args = parser.parse_args()

    profile = load_profile()
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if args.standby or not token:
        metrics = standby_metrics()
    else:
        try:
            user_data = fetch_github_stats(args.user, token)
            metrics = parse_metrics(user_data)
        except (urllib.error.URLError, RuntimeError, TimeoutError) as exc:
            print(f"Warning: failed to fetch GitHub telemetry ({exc}); rendering standby cards.")
            metrics = standby_metrics()

    STATS_OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    DASHBOARD_OUT_FILE.write_text(render_dashboard_svg(args.user, metrics, profile), encoding="utf-8")
    STATS_OUT_FILE.write_text(render_stats_svg(args.user, metrics, profile), encoding="utf-8")
    print(f"Wrote {DASHBOARD_OUT_FILE.name} and {STATS_OUT_FILE.name} (synced={metrics['synced']}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

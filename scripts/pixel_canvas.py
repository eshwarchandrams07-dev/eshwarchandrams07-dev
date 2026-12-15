"""Collaborative 16x8 CRT Pixel Canvas engine and SVG renderer."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from crt_theme import CANVAS_COLORS, PALETTE, WIDTH, crt_overlay, crt_shell, esc

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "data" / "canvas.json"
SVG_FILE = ROOT / "assets" / "pixel-canvas.svg"

COLS = "ABCDEFGHIJKLMNOP"
ROWS = 8
MAX_PIXELS_PER_ISSUE = 3
MAX_HISTORY = 30

COORD_RE = re.compile(r"\b([A-Pa-p])([0-7])\b")
NUM_COORD_RE = re.compile(r"\b(1[0-5]|[0-9])\s*,\s*([0-7])\b")
HEX_COLOR_RE = re.compile(r"^#([0-9a-fA-F]{6})$")
PAIR_RE = re.compile(
    r"\b([A-Pa-p][0-7])\s*[:=]\s*(#[0-9a-fA-F]{6}|[a-zA-Z]+)\b"
)


def default_starter_state() -> dict:
    """Return initial retro CRT pixel-art state on a 16x8 grid."""
    pixels: dict[str, str] = {}
    green = CANVAS_COLORS["phosphor"]["hex"]
    cyan = CANVAS_COLORS["cyan"]["hex"]
    amber = CANVAS_COLORS["amber"]["hex"]
    magenta = CANVAS_COLORS["magenta"]["hex"]

    invader_green = [
        "F1", "K1",
        "G2", "J2",
        "F3", "G3", "H3", "I3", "J3", "K3",
        "E4", "F4", "H4", "I4", "K4", "L4",
        "D5", "E5", "F5", "G5", "H5", "I5", "J5", "K5", "L5", "M5",
        "D6", "F6", "G6", "H6", "I6", "J6", "K6", "M6",
        "F7", "G7", "J7", "K7",
    ]
    for coord in invader_green:
        pixels[coord] = green
    for coord in ("G4", "J4"):
        pixels[coord] = cyan
    pixels["B1"] = amber
    pixels["O2"] = magenta
    pixels["B6"] = cyan
    pixels["O6"] = amber

    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {
        "width": len(COLS),
        "height": ROWS,
        "total_edits": 1,
        "last_updated": now,
        "pixels": pixels,
        "history": [
            {
                "user": "eshwarchandrams07-dev",
                "coord": "G4",
                "color": cyan,
                "label": "CYAN",
                "issue": 0,
                "at": now,
            },
            {
                "user": "eshwarchandrams07-dev",
                "coord": "H5",
                "color": green,
                "label": "PHOSPHOR",
                "issue": 0,
                "at": now,
            },
        ],
    }


def load_state() -> dict:
    """Load canvas JSON state or initialize starter art if absent."""
    if not DATA_FILE.exists():
        state = default_starter_state()
        save_state(state)
        return state
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))


def save_state(state: dict) -> None:
    """Persist canvas state cleanly sorted to JSON."""
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    ordered_pixels = dict(sorted(state.get("pixels", {}).items()))
    state["pixels"] = ordered_pixels
    DATA_FILE.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")


def resolve_color(raw: str) -> tuple[str, str] | None:
    """Normalize a named palette color or #RRGGBB hex string."""
    token = raw.strip().lower()
    if token in CANVAS_COLORS:
        meta = CANVAS_COLORS[token]
        return meta["hex"], meta["label"]
    match = HEX_COLOR_RE.match(token)
    if match:
        hex_val = f"#{match.group(1).lower()}"
        return hex_val, hex_val.upper()
    return None


def extract_form_sections(body: str) -> dict[str, str]:
    """Parse GitHub YAML Issue Form markdown headings into field map."""
    sections: dict[str, str] = {}
    current_key: str | None = None
    buffer: list[str] = []
    for line in body.splitlines():
        if line.startswith("### "):
            if current_key is not None:
                val = "\n".join(buffer).strip()
                if val and val != "_No response_":
                    sections[current_key] = val
            current_key = line[4:].strip().lower()
            buffer = []
        elif current_key is not None:
            buffer.append(line)
    if current_key is not None:
        val = "\n".join(buffer).strip()
        if val and val != "_No response_":
            sections[current_key] = val
    return sections


def parse_coordinates(text: str) -> list[str]:
    """Extract unique valid A0-P7 coordinates (or x,y pairs) preserving order."""
    found: list[str] = []
    seen: set[str] = set()
    for col_ch, row_ch in COORD_RE.findall(text):
        coord = f"{col_ch.upper()}{row_ch}"
        if coord not in seen:
            seen.add(coord)
            found.append(coord)
    for x_str, y_str in NUM_COORD_RE.findall(text):
        coord = f"{COLS[int(x_str)]}{y_str}"
        if coord not in seen:
            seen.add(coord)
            found.append(coord)
    return found


def find_color_in_text(text: str) -> tuple[str, str] | None:
    """Find first explicit color name or hex code in freeform text."""
    for token in re.split(r"[\s,;:=]+", text.strip()):
        resolved = resolve_color(token)
        if resolved is not None:
            return resolved
    return None


def parse_paint_commands(title: str, body: str) -> list[tuple[str, str, str]]:
    """Parse up to MAX_PIXELS_PER_ISSUE (coord, hex, label) commands."""
    sections = extract_form_sections(body)
    coord_text = sections.get("coordinate(s)", "")
    color_text = sections.get("color", "")

    combined = f"{title}\n{coord_text}\n{body}"
    explicit_pairs: list[tuple[str, str, str]] = []
    seen_coords: set[str] = set()
    for raw_coord, raw_color in PAIR_RE.findall(combined):
        coord = raw_coord.upper()
        resolved = resolve_color(raw_color)
        if resolved is not None and coord not in seen_coords:
            seen_coords.add(coord)
            explicit_pairs.append((coord, resolved[0], resolved[1]))

    if explicit_pairs:
        return explicit_pairs[:MAX_PIXELS_PER_ISSUE]

    coords = parse_coordinates(coord_text or f"{title}\n{body}")
    if not coords:
        return []

    color_choice = resolve_color(color_text) if color_text else None
    if color_choice is None:
        color_choice = find_color_in_text(f"{title} {body}")
    if color_choice is None:
        color_choice = (CANVAS_COLORS["phosphor"]["hex"], CANVAS_COLORS["phosphor"]["label"])

    hex_val, label = color_choice
    return [(coord, hex_val, label) for coord in coords[:MAX_PIXELS_PER_ISSUE]]


def render_svg(state: dict) -> str:
    """Render the 16x8 Collaborative CRT Pixel Canvas SVG."""
    height = 366
    pixels: dict[str, str] = state.get("pixels", {})
    total_edits = int(state.get("total_edits", 0))
    history: list[dict] = state.get("history", [])

    shell = crt_shell(
        prefix="canvas",
        width=WIDTH,
        height=height,
        title="eshwar@crt-os: ~/pixel_matrix.exe — 16x8 shared canvas",
        status_text="LIVE // VIA ISSUES",
        status_color=PALETTE["cyan"],
    )

    cell_size = 28
    gap = 5
    pitch = cell_size + gap
    grid_x = 48
    grid_y = 70

    parts: list[str] = [shell]

    # Column labels A..P
    for col_idx, col_char in enumerate(COLS):
        cx = grid_x + col_idx * pitch + cell_size // 2
        parts.append(
            f'  <text x="{cx}" y="{grid_y - 10}" text-anchor="middle" '
            f'class="mono" font-size="11" font-weight="700" fill="{PALETTE["muted"]}">{col_char}</text>'
        )

    # Row labels 0..7 and LED cells
    for row_idx in range(ROWS):
        cy = grid_y + row_idx * pitch + 19
        parts.append(
            f'  <text x="{grid_x - 16}" y="{cy}" text-anchor="middle" '
            f'class="mono" font-size="11" font-weight="700" fill="{PALETTE["muted"]}">{row_idx}</text>'
        )
        for col_idx, col_char in enumerate(COLS):
            coord = f"{col_char}{row_idx}"
            x = grid_x + col_idx * pitch
            y = grid_y + row_idx * pitch
            color = pixels.get(coord)
            if color:
                parts.append(
                    f'  <rect x="{x}" y="{y}" width="{cell_size}" height="{cell_size}" '
                    f'rx="4" fill="{esc(color)}" stroke="#ffffff" stroke-opacity="0.22"/>'
                )
            else:
                parts.append(
                    f'  <rect x="{x}" y="{y}" width="{cell_size}" height="{cell_size}" '
                    f'rx="4" fill="#131a23" stroke="{PALETTE["border"]}" stroke-width="1"/>'
                )

    parts.append(
        f'  <text x="{grid_x}" y="350" class="mono" font-size="10.5" fill="{PALETTE["muted"]}">'
        f'Click any color keycap or coordinate cell below to paint (max {MAX_PIXELS_PER_ISSUE} pixels/issue)</text>'
    )

    # Right inspector panel
    panel_x = 602
    parts.append(f'  <line x1="588" y1="48" x2="588" y2="348" stroke="{PALETTE["border"]}"/>')
    parts.append(
        f'  <text x="{panel_x}" y="68" class="mono" font-size="11.5" font-weight="700" '
        f'fill="{PALETTE["phosphor"]}">MATRIX_TELEMETRY</text>'
    )
    parts.append(
        f'  <text x="{panel_x}" y="92" class="mono" font-size="11" fill="{PALETTE["muted"]}">'
        f'ACTIVE PIXELS : <tspan fill="{PALETTE["white"]}" font-weight="700">{len(pixels)}</tspan> / {len(COLS) * ROWS}</text>'
    )
    parts.append(
        f'  <text x="{panel_x}" y="112" class="mono" font-size="11" fill="{PALETTE["muted"]}">'
        f'TOTAL EDITS   : <tspan fill="{PALETTE["white"]}" font-weight="700">{total_edits}</tspan></text>'
    )
    parts.append(
        f'  <text x="{panel_x}" y="132" class="mono" font-size="11" fill="{PALETTE["muted"]}">'
        f'DIMENSIONS    : <tspan fill="{PALETTE["white"]}" font-weight="700">16 x 8</tspan></text>'
    )
    parts.append(
        f'  <line x1="{panel_x}" y1="148" x2="820" y2="148" stroke="{PALETTE["border"]}" stroke-dasharray="3 3"/>'
    )
    parts.append(
        f'  <text x="{panel_x}" y="170" class="mono" font-size="11.5" font-weight="700" '
        f'fill="{PALETTE["cyan"]}">RECENT_PAINTS.LOG</text>'
    )

    log_y = 194
    for entry in history[:6]:
        user = str(entry.get("user", "anon"))
        short_user = user[:12] + (".." if len(user) > 12 else "")
        coord = str(entry.get("coord", "??"))
        swatch = str(entry.get("color", PALETTE["phosphor"]))
        parts.append(
            f'  <rect x="{panel_x}" y="{log_y - 10}" width="11" height="11" rx="2.5" '
            f'fill="{esc(swatch)}" stroke="{PALETTE["border"]}"/>'
        )
        parts.append(
            f'  <text x="{panel_x + 18}" y="{log_y}" class="mono" font-size="11" fill="{PALETTE["white"]}">'
            f'@{esc(short_user)}</text>'
        )
        parts.append(
            f'  <text x="818" y="{log_y}" text-anchor="end" class="mono" font-size="11" '
            f'font-weight="700" fill="{PALETTE["amber"]}">[{esc(coord)}]</text>'
        )
        log_y += 24

    parts.append(crt_overlay("canvas", WIDTH, height))
    return "\n".join(parts) + "\n"


def write_gh_output(status: str, message: str) -> None:
    """Write step outputs for GitHub Actions if GITHUB_OUTPUT is set."""
    gh_output = os.environ.get("GITHUB_OUTPUT")
    if not gh_output:
        return
    with open(gh_output, "a", encoding="utf-8") as fh:
        fh.write(f"status={status}\n")
        fh.write("message<<__CRT_EOF__\n")
        fh.write(message.rstrip() + "\n")
        fh.write("__CRT_EOF__\n")


def apply_commands(
    state: dict,
    commands: list[tuple[str, str, str]],
    user: str,
    issue_num: int,
) -> str:
    """Apply validated pixel edits to canvas state and return summary message."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    pixels: dict[str, str] = state.setdefault("pixels", {})
    history: list[dict] = state.setdefault("history", [])
    clean_user = re.sub(r"[^a-zA-Z0-9_-]", "", user.lstrip("@")) or "anonymous"

    void_hex = CANVAS_COLORS["void"]["hex"]
    applied: list[str] = []
    for coord, hex_val, label in commands:
        if hex_val == void_hex:
            pixels.pop(coord, None)
            applied.append(f"`{coord}` (cleared)")
        else:
            pixels[coord] = hex_val
            applied.append(f"`{coord}` ({label} `{hex_val}`)")
        history.insert(
            0,
            {
                "user": clean_user,
                "coord": coord,
                "color": hex_val,
                "label": label,
                "issue": issue_num,
                "at": now,
            },
        )

    state["history"] = history[:MAX_HISTORY]
    state["total_edits"] = int(state.get("total_edits", 0)) + 1
    state["last_updated"] = now
    return f"Painted {', '.join(applied)} for @{clean_user}."


def handle_issue_event() -> int:
    """Process a GitHub Issue event from environment variables."""
    title = os.environ.get("ISSUE_TITLE", "")
    body = os.environ.get("ISSUE_BODY", "")
    user = os.environ.get("ISSUE_USER", "anonymous")
    labels_raw = os.environ.get("ISSUE_LABELS", "")
    issue_num = int(os.environ.get("ISSUE_NUMBER", "0") or "0")

    labels = {lbl.strip().lower() for lbl in labels_raw.split(",") if lbl.strip()}
    is_paint_issue = "pixel-canvas" in labels or title.strip().lower().startswith("paint:")
    if not is_paint_issue:
        msg = "Issue is not targeted at the pixel canvas; skipping."
        print(msg)
        write_gh_output("ignored", msg)
        return 0

    commands = parse_paint_commands(title, body)
    if not commands:
        msg = (
            "Could not find a valid coordinate (`A0`–`P7`).\n\n"
            "Try an issue title like `paint: H4 cyan` or fill out **Coordinate(s)** (e.g. `H4, H5`) "
            "and **Color** (`phosphor`, `cyan`, `amber`, `magenta`, `crimson`, `cobalt`, `white`, `void`, or `#RRGGBB`)."
        )
        print(msg)
        write_gh_output("error", msg)
        return 0

    state = load_state()
    summary = apply_commands(state, commands, user, issue_num)
    save_state(state)
    SVG_FILE.parent.mkdir(parents=True, exist_ok=True)
    SVG_FILE.write_text(render_svg(state), encoding="utf-8")

    msg = f"[OK] {summary} Refresh the profile README in a few seconds to see the updated CRT matrix!"
    print(msg)
    write_gh_output("ok", msg)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Manage the 16x8 CRT pixel canvas.")
    parser.add_argument("--render-only", action="store_true", help="Render SVG from data/canvas.json.")
    parser.add_argument("--from-issue", action="store_true", help="Parse and apply ISSUE_* env vars.")
    parser.add_argument("--paint", nargs="+", metavar="COORD=COLOR", help="Locally test painting pixels.")
    parser.add_argument("--user", default="eshwar", help="Username for --paint.")
    args = parser.parse_args()

    if args.from_issue:
        return handle_issue_event()

    state = load_state()
    if args.paint:
        commands = parse_paint_commands("paint: " + " ".join(args.paint), "")
        if not commands:
            print("No valid coordinates found.", file=sys.stderr)
            return 1
        print(apply_commands(state, commands, args.user, 0))
        save_state(state)

    SVG_FILE.parent.mkdir(parents=True, exist_ok=True)
    SVG_FILE.write_text(render_svg(state), encoding="utf-8")
    print(f"Rendered {SVG_FILE} ({len(state.get('pixels', {}))} active pixels).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

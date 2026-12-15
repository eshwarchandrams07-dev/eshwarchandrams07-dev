"""Generate Tokyo Night standby contribution snake SVGs."""

from __future__ import annotations

import sys
from pathlib import Path

from crt_theme import FONT_MONO, PALETTE, WIDTH

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"


def build_snake_placeholder_svg(dark: bool) -> str:
    """Build an animated Tokyo Night standby snake grid until Platane/snk syncs live commits."""
    h = 172
    bg = PALETTE["bg_main"] if dark else "#ffffff"
    panel = PALETTE["bg_dark"] if dark else "#f6f8fa"
    border = PALETTE["border"] if dark else "#d0d7de"
    cell_empty = "#24283b" if dark else "#ebedf0"
    snake_head = PALETTE["blue"] if dark else "#2e7de9"
    snake_body = "#3d59a1" if dark else "#7aa2f7"
    muted = PALETTE["muted"] if dark else "#57606a"
    text_main = PALETTE["fg"] if dark else "#24292f"

    cols = 43
    rows = 7
    pitch = 18
    grid_x = 42
    grid_y = 50
    cells: list[str] = []
    food_coords = {(18, 2), (24, 4), (31, 1), (36, 5)}

    for r in range(rows):
        for c in range(cols):
            x = grid_x + c * pitch
            y = grid_y + r * pitch
            fill = (PALETTE["green"] if dark else "#587539") if (c, r) in food_coords else cell_empty
            cells.append(f'  <rect x="{x}" y="{y}" width="13" height="13" rx="2.5" fill="{fill}"/>')

    snake_rects: list[str] = []
    for idx in range(7):
        sx = grid_x + (3 + idx) * pitch
        sy = grid_y + 2 * pitch
        sfill = snake_head if idx == 6 else snake_body
        snake_rects.append(f'    <rect x="{sx}" y="{sy}" width="13" height="13" rx="2.5" fill="{sfill}"/>')

    cells_svg = "\n".join(cells)
    snake_svg = "\n".join(snake_rects)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{h}" viewBox="0 0 {WIDTH} {h}" role="img" aria-label="Contribution Snake">
  <defs>
    <style>
      @keyframes snake-glide {{
        0%, 100% {{ transform: translateX(0px); }}
        50% {{ transform: translateX(486px); }}
      }}
      .snake-mover {{ animation: snake-glide 6s ease-in-out infinite; }}
    </style>
  </defs>
  <rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{h - 1}" rx="10" fill="{bg}" stroke="{border}"/>
  <path d="M 1 10 A 9 9 0 0 1 10 1 L {WIDTH - 10} 1 A 9 9 0 0 1 {WIDTH - 1} 10 L {WIDTH - 1} 34 L 1 34 Z" fill="{panel}"/>
  <line x1="1" y1="34" x2="{WIDTH - 1}" y2="34" stroke="{border}"/>
  <text x="18" y="22" font-family="{FONT_MONO}" font-size="11.5" fill="{muted}">snake.sh — contribution graph crawler</text>
  <text x="{WIDTH - 18}" y="22" text-anchor="end" font-family="{FONT_MONO}" font-size="11" font-weight="700" fill="{snake_head}">STANDBY // RUN ACTION TO SYNC</text>
{cells_svg}
  <g class="snake-mover">
{snake_svg}
  </g>
  <rect x="182" y="132" width="496" height="24" rx="6" fill="{panel}" stroke="{border}"/>
  <text x="430" y="148" text-anchor="middle" font-family="{FONT_MONO}" font-size="10.5" fill="{text_main}">Push this update to sync "Update Telemetry &amp; Snake" with live commits</text>
</svg>
"""


def main() -> None:
    force_snake = "--force-snake" in sys.argv
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    dark_snake = ASSETS_DIR / "snake-dark.svg"
    light_snake = ASSETS_DIR / "snake-light.svg"
    if force_snake or not dark_snake.exists():
        dark_snake.write_text(build_snake_placeholder_svg(dark=True), encoding="utf-8")
    if force_snake or not light_snake.exists():
        light_snake.write_text(build_snake_placeholder_svg(dark=False), encoding="utf-8")


if __name__ == "__main__":
    main()

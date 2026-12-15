"""Generate static and initial Retro Terminal / CRT OS SVG assets."""

from __future__ import annotations

from pathlib import Path

from crt_theme import CANVAS_COLORS, FONT_MONO, PALETTE, WIDTH, crt_overlay, crt_shell, esc

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"

PIXEL_FONT: dict[str, list[str]] = {
    "E": [
        "11111",
        "10000",
        "10000",
        "11110",
        "10000",
        "10000",
        "11111",
    ],
    "S": [
        "01111",
        "10000",
        "10000",
        "01110",
        "00001",
        "00001",
        "11110",
    ],
    "H": [
        "10001",
        "10001",
        "10001",
        "11111",
        "10001",
        "10001",
        "10001",
    ],
    "W": [
        "10001",
        "10001",
        "10001",
        "10101",
        "10101",
        "11011",
        "10001",
    ],
    "A": [
        "01110",
        "10001",
        "10001",
        "11111",
        "10001",
        "10001",
        "10001",
    ],
    "R": [
        "11110",
        "10001",
        "10001",
        "11110",
        "10100",
        "10010",
        "10001",
    ],
}


def render_pixel_word(word: str, start_x: int, start_y: int, pitch: int = 7) -> str:
    """Render a crisp pixel-block wordmark using 5x7 glyphs."""
    rects: list[str] = []
    cursor_x = start_x
    for idx, ch in enumerate(word):
        glyph = PIXEL_FONT[ch]
        fill = PALETTE["phosphor"] if idx % 2 == 0 else "#29ff9c"
        for row_i, row in enumerate(glyph):
            for col_i, bit in enumerate(row):
                if bit == "1":
                    x = cursor_x + col_i * pitch
                    y = start_y + row_i * pitch
                    rects.append(
                        f'    <rect x="{x}" y="{y}" width="{pitch - 1}" height="{pitch - 1}" rx="1.2" fill="{fill}"/>'
                    )
        cursor_x += 5 * pitch + 12
    return "\n".join(rects)


def render_mini_invader(origin_x: int, origin_y: int, pitch: int = 9) -> str:
    """Render a glowing mini CRT arcade sprite on the right side of the hero."""
    sprite = [
        "..1.....1..",
        "...1...1...",
        "..1111111..",
        ".11.111.11.",
        "11111111111",
        "1.1111111.1",
        "1.1.....1.1",
        "...11.11...",
    ]
    rects: list[str] = []
    for row_i, row in enumerate(sprite):
        for col_i, ch in enumerate(row):
            if ch != "1":
                continue
            x = origin_x + col_i * pitch
            y = origin_y + row_i * pitch
            is_eye_adjacent = row_i == 3 and col_i in (2, 8)
            color = PALETTE["cyan"] if is_eye_adjacent else PALETTE["phosphor"]
            rects.append(
                f'    <rect x="{x}" y="{y}" width="{pitch - 2}" height="{pitch - 2}" rx="1.5" fill="{color}"/>'
            )
    return "\n".join(rects)


def build_hero_svg() -> str:
    """Build the animated CRT OS hero banner SVG."""
    height = 242
    shell = crt_shell(
        prefix="hero",
        width=WIDTH,
        height=height,
        title="eshwar@crt-os: ~/eshwarchandrams07-dev — zsh",
        status_text="CRT_OS // ONLINE",
        status_color=PALETTE["phosphor"],
    )
    wordmark = render_pixel_word("ESHWAR", start_x=34, start_y=64, pitch=7)
    invader = render_mini_invader(origin_x=694, origin_y=70, pitch=9)
    overlay = crt_overlay("hero", WIDTH, height)

    body = f"""
  <text x="34" y="54" class="mono" font-size="11" fill="{PALETTE['cyan']}">[BOOT] ESHWAR_OS v2.6 // INTERACTIVE PROFILE KERNEL</text>
  <g filter="url(#hero-glow)">
{wordmark}
  </g>
  <rect x="318" y="88" width="56" height="24" rx="5" fill="{PALETTE['bg_panel']}" stroke="{PALETTE['cyan']}" stroke-opacity="0.7"/>
  <text x="346" y="104" text-anchor="middle" class="mono" font-size="13" font-weight="700" fill="{PALETTE['cyan']}">.dev</text>

  <rect x="676" y="54" width="134" height="108" rx="8" fill="{PALETTE['bg_panel']}" stroke="{PALETTE['border']}"/>
  <g filter="url(#hero-glow)" class="hero-pulse">
{invader}
  </g>
  <text x="743" y="152" text-anchor="middle" class="mono" font-size="9.5" fill="{PALETTE['muted']}">PLAYER_01 READY</text>

  <line x1="34" y1="132" x2="652" y2="132" stroke="{PALETTE['border']}" stroke-dasharray="4 4"/>
  <text x="34" y="156" class="mono" font-size="13" fill="{PALETTE['white']}">$ cat ./motd.txt</text>
  <text x="34" y="180" class="mono" font-size="13" fill="{PALETTE['amber']}">&gt; Welcome to my live GitHub playground — paint the matrix below,</text>
  <text x="34" y="200" class="mono" font-size="13" fill="{PALETTE['amber']}">&gt; inspect real-time telemetry, or watch the commit snake roam.</text>
  <text x="34" y="226" class="mono" font-size="13" font-weight="700" fill="{PALETTE['phosphor']}">eshwar@github:~$</text>
  <text x="172" y="226" class="mono" font-size="13" fill="{PALETTE['white']}">./playground --interactive --crt</text>
  <rect x="438" y="214" width="9" height="15" fill="{PALETTE['phosphor']}" class="hero-cursor"/>
{overlay}"""
    return shell + body


def build_palette_button_svg(name: str, hex_color: str, label: str) -> str:
    """Build a crisp CRT mechanical keycap button SVG for a canvas color."""
    w, h = 98, 30
    stroke = PALETTE["border"] if name != "void" else "#30363d"
    swatch_stroke = "#484f58" if name == "void" else hex_color
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(label)}">
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="6" fill="{PALETTE['bg_panel']}" stroke="{stroke}"/>
  <rect x="1" y="1" width="{w - 2}" height="{h - 4}" rx="5" fill="{PALETTE['bg_screen']}"/>
  <rect x="9" y="8" width="12" height="12" rx="2.5" fill="{hex_color}" stroke="{swatch_stroke}" stroke-width="1"/>
  <text x="27" y="18" font-family="{FONT_MONO}" font-size="10.5" font-weight="700" fill="{PALETTE['white']}">{esc(label)}</text>
</svg>
"""


def build_snake_placeholder_svg(dark: bool) -> str:
    """Build a clean placeholder snake grid until Platane/snk populates real commits."""
    h = 172
    bg = PALETTE["bg_screen"] if dark else "#ffffff"
    panel = PALETTE["bg_panel"] if dark else "#f6f8fa"
    border = PALETTE["border"] if dark else "#d0d7de"
    cell_empty = "#161b22" if dark else "#ebedf0"
    snake_head = "#00ff88" if dark else "#16a34a"
    snake_body = "#26a641" if dark else "#40c463"
    muted = PALETTE["muted"] if dark else "#57606a"
    text_main = PALETTE["white"] if dark else "#24292f"

    cols = 42
    rows = 7
    pitch = 18
    grid_x = 42
    grid_y = 50
    cells: list[str] = []
    snake_coords = {
        (8, 3): snake_body,
        (9, 3): snake_body,
        (10, 3): snake_body,
        (11, 3): snake_body,
        (11, 2): snake_body,
        (12, 2): snake_body,
        (13, 2): snake_head,
    }
    food_coords = {(18, 2), (24, 4), (31, 1), (36, 5)}

    for r in range(rows):
        for c in range(cols):
            x = grid_x + c * pitch
            y = grid_y + r * pitch
            fill = cell_empty
            if (c, r) in snake_coords:
                fill = snake_coords[(c, r)]
            elif (c, r) in food_coords:
                fill = "#39d353" if dark else "#216e39"
            cells.append(f'  <rect x="{x}" y="{y}" width="13" height="13" rx="2.5" fill="{fill}"/>')

    cells_svg = "\n".join(cells)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{h}" viewBox="0 0 {WIDTH} {h}" role="img" aria-label="Contribution Snake">
  <rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{h - 1}" rx="12" fill="{bg}" stroke="{border}"/>
  <path d="M 1 12 A 11 11 0 0 1 12 1 L {WIDTH - 12} 1 A 11 11 0 0 1 {WIDTH - 1} 12 L {WIDTH - 1} 34 L 1 34 Z" fill="{panel}"/>
  <line x1="1" y1="34" x2="{WIDTH - 1}" y2="34" stroke="{border}"/>
  <text x="18" y="22" font-family="{FONT_MONO}" font-size="11.5" fill="{muted}">snake.sh — contribution graph crawler</text>
  <text x="{WIDTH - 18}" y="22" text-anchor="end" font-family="{FONT_MONO}" font-size="11" font-weight="700" fill="{snake_head}">STANDBY // RUN ACTION TO SYNC</text>
{cells_svg}
  <rect x="172" y="132" width="496" height="24" rx="6" fill="{panel}" stroke="{border}"/>
  <text x="420" y="148" text-anchor="middle" font-family="{FONT_MONO}" font-size="10.5" fill="{text_main}">Push to GitHub or trigger "Update Telemetry &amp; Snake" to generate live graph</text>
</svg>
"""


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    (ASSETS_DIR / "hero-terminal.svg").write_text(build_hero_svg(), encoding="utf-8")

    for name, meta in CANVAS_COLORS.items():
        svg = build_palette_button_svg(name, meta["hex"], meta["label"])
        (ASSETS_DIR / f"btn-{name}.svg").write_text(svg, encoding="utf-8")

    dark_snake = ASSETS_DIR / "snake-dark.svg"
    light_snake = ASSETS_DIR / "snake-light.svg"
    if not dark_snake.exists():
        dark_snake.write_text(build_snake_placeholder_svg(dark=True), encoding="utf-8")
    if not light_snake.exists():
        light_snake.write_text(build_snake_placeholder_svg(dark=False), encoding="utf-8")


if __name__ == "__main__":
    main()

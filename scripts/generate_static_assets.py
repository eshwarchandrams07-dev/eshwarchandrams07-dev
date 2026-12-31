"""Generate Noir Ember clickable Neovim dock button SVGs."""

from __future__ import annotations

from pathlib import Path

from crt_theme import FONT_MONO, PALETTE, esc

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"

DOCK_BUTTONS: list[tuple[str, str, str, str]] = [
    ("currently", "Currently", "[b]", PALETTE["sage"]),
    ("stack", "Stack", "[s]", PALETTE["ember"]),
    ("telemetry", "Telemetry", "[t]", PALETTE["amber"]),
    ("snake", "Snake", "[g]", PALETTE["silver"]),
    ("ask", "Ask Me", "[?]", PALETTE["gold"]),
]


def build_dock_button_svg(label: str, key: str, accent: str) -> str:
    """Build a crisp Noir Ember clickable Neovim menu button SVG."""
    w, h = 166, 36
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(label)} {esc(key)}">
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="6" fill="{PALETTE['bg_dark']}" stroke="{PALETTE['border']}"/>
  <rect x="1" y="1" width="3" height="{h - 2}" rx="1.5" fill="{accent}"/>
  <text x="15" y="22" font-family="{FONT_MONO}" font-size="11.5" fill="{PALETTE['silver']}">&#9670;</text>
  <text x="30" y="22" font-family="{FONT_MONO}" font-size="12" font-weight="600" fill="{PALETTE['fg']}">{esc(label)}</text>
  <rect x="126" y="9" width="28" height="18" rx="4" fill="{PALETTE['gold']}" fill-opacity="0.14"/>
  <text x="140" y="22" text-anchor="middle" font-family="{FONT_MONO}" font-size="11" font-weight="700" fill="{PALETTE['gold']}">{esc(key)}</text>
</svg>
"""


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    for slug, label, key, accent in DOCK_BUTTONS:
        (ASSETS_DIR / f"btn-{slug}.svg").write_text(
            build_dock_button_svg(label, key, accent),
            encoding="utf-8",
        )


if __name__ == "__main__":
    main()

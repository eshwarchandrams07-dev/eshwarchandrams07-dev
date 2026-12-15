"""Shared Retro Terminal / CRT OS SVG theme constants and helpers."""

from __future__ import annotations

import html

WIDTH = 840

PALETTE = {
    "bg_outer": "#070b10",
    "bg_screen": "#0c1118",
    "bg_panel": "#111822",
    "border": "#1f2a38",
    "border_glow": "#00ff88",
    "phosphor": "#00ff88",
    "phosphor_dim": "#0f5132",
    "cyan": "#00e5ff",
    "amber": "#ffb000",
    "magenta": "#ff2a85",
    "crimson": "#ff4d4d",
    "cobalt": "#3b82f6",
    "white": "#e6edf3",
    "muted": "#7d8590",
    "void": "#161b22",
}

FONT_MONO = (
    "'JetBrains Mono', 'Fira Code', 'Cascadia Code', "
    "ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace"
)

CANVAS_COLORS: dict[str, dict[str, str]] = {
    "phosphor": {"hex": "#00ff88", "label": "PHOSPHOR"},
    "cyan": {"hex": "#00e5ff", "label": "CYAN"},
    "amber": {"hex": "#ffb000", "label": "AMBER"},
    "magenta": {"hex": "#ff2a85", "label": "MAGENTA"},
    "crimson": {"hex": "#ff4d4d", "label": "CRIMSON"},
    "cobalt": {"hex": "#3b82f6", "label": "COBALT"},
    "white": {"hex": "#e6edf3", "label": "WHITE"},
    "void": {"hex": "#161b22", "label": "VOID"},
}


def esc(value: object) -> str:
    """Escape text safely for XML/SVG attribute and text nodes."""
    return html.escape(str(value), quote=True)


def crt_defs(prefix: str, extra_defs: str = "", extra_css: str = "") -> str:
    """Return shared CRT SVG defs (scanlines, glow filter, keyframe CSS)."""
    return f"""  <defs>
    <pattern id="{prefix}-scanlines" width="4" height="4" patternUnits="userSpaceOnUse">
      <rect width="4" height="2" fill="#000000" fill-opacity="0.16"/>
    </pattern>
    <pattern id="{prefix}-grid" width="24" height="24" patternUnits="userSpaceOnUse">
      <path d="M 24 0 L 0 0 0 24" fill="none" stroke="{PALETTE['phosphor']}" stroke-opacity="0.04" stroke-width="1"/>
    </pattern>
    <filter id="{prefix}-glow" x="-20%" y="-20%" width="140%" height="140%">
      <feGaussianBlur stdDeviation="2.5" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
    <linearGradient id="{prefix}-beam" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{PALETTE['phosphor']}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{PALETTE['phosphor']}" stop-opacity="0.05"/>
      <stop offset="100%" stop-color="{PALETTE['phosphor']}" stop-opacity="0"/>
    </linearGradient>
{extra_defs}    <style>
      .mono {{ font-family: {FONT_MONO}; }}
      @keyframes {prefix}-blink {{
        0%, 49% {{ opacity: 1; }}
        50%, 100% {{ opacity: 0; }}
      }}
      @keyframes {prefix}-pulse {{
        0%, 100% {{ opacity: 1; }}
        50% {{ opacity: 0.35; }}
      }}
      @keyframes {prefix}-scan {{
        0% {{ transform: translateY(-40px); }}
        100% {{ transform: translateY(380px); }}
      }}
      .{prefix}-cursor {{ animation: {prefix}-blink 1.05s steps(1, end) infinite; }}
      .{prefix}-pulse {{ animation: {prefix}-pulse 2.2s ease-in-out infinite; }}
      .{prefix}-beam {{ animation: {prefix}-scan 7s linear infinite; }}
{extra_css}    </style>
  </defs>"""


def crt_shell(
    prefix: str,
    width: int,
    height: int,
    title: str,
    status_text: str,
    status_color: str = PALETTE["phosphor"],
    extra_defs: str = "",
    extra_css: str = "",
) -> str:
    """Return opening SVG elements for a Retro CRT OS window frame."""
    text_x = width - 18
    dot_x = text_x - int(len(status_text) * 6.7) - 10
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{esc(title)}">
{crt_defs(prefix, extra_defs=extra_defs, extra_css=extra_css)}
  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="12" fill="{PALETTE['bg_screen']}" stroke="{PALETTE['border']}"/>
  <rect x="1" y="36" width="{width - 2}" height="{height - 37}" rx="10" fill="url(#{prefix}-grid)"/>
  <path d="M 1 12 A 11 11 0 0 1 12 1 L {width - 12} 1 A 11 11 0 0 1 {width - 1} 12 L {width - 1} 36 L 1 36 Z" fill="{PALETTE['bg_panel']}"/>
  <line x1="1" y1="36" x2="{width - 1}" y2="36" stroke="{PALETTE['border']}"/>
  <circle cx="20" cy="18" r="5" fill="#ff5f56"/>
  <circle cx="38" cy="18" r="5" fill="#ffbd2e"/>
  <circle cx="56" cy="18" r="5" fill="#27c93f"/>
  <text x="76" y="22" class="mono" font-size="12" fill="{PALETTE['muted']}">{esc(title)}</text>
  <circle cx="{dot_x}" cy="18" r="3.5" fill="{esc(status_color)}" class="{prefix}-pulse"/>
  <text x="{text_x}" y="22" text-anchor="end" class="mono" font-size="11" font-weight="700" fill="{esc(status_color)}">{esc(status_text)}</text>"""


def crt_overlay(prefix: str, width: int, height: int) -> str:
    """Return non-intrusive scanline and beam overlay plus closing SVG tag."""
    return f"""  <rect x="1" y="37" width="{width - 2}" height="32" fill="url(#{prefix}-beam)" class="{prefix}-beam" pointer-events="none"/>
  <rect x="1" y="37" width="{width - 2}" height="{height - 38}" rx="10" fill="url(#{prefix}-scanlines)" pointer-events="none"/>
</svg>"""

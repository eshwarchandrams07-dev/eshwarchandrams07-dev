"""Shared Tokyo Night Neovim / LazyVim SVG theme constants and helpers."""

from __future__ import annotations

import html

WIDTH = 860

PALETTE = {
    "bg_main": "#1a1b26",
    "bg_dark": "#16161e",
    "bg_highlight": "#1f2335",
    "bg_active": "#24283b",
    "border": "#292e42",
    "border_active": "#3b4261",
    "fg": "#c0caf5",
    "fg_dim": "#a9b1d6",
    "muted": "#565f89",
    "line_nr": "#3b4261",
    "blue": "#7aa2f7",
    "cyan": "#7dcfff",
    "green": "#9ece6a",
    "purple": "#bb9af7",
    "orange": "#ff9e64",
    "teal": "#89ddff",
    "red": "#f7768e",
    "dark_ink": "#15161e",
}

FONT_MONO = (
    "'JetBrains Mono', 'Fira Code', 'Cascadia Code', "
    "ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace"
)


def esc(value: object) -> str:
    """Escape text safely for XML/SVG attribute and text nodes."""
    return html.escape(str(value), quote=True)

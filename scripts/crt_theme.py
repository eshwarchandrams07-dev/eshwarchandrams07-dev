"""Shared Noir Ember Neovim / LazyVim SVG theme constants and helpers."""

from __future__ import annotations

import html
import math

WIDTH = 860

GRADIENT_WAVES_CONFIG = {
    "preset": "Noir Ember",
    "horizon_color": "#9c3518",
    "wave_color": "#e0b882",
    "crest_color": "#f5e8d3",
    "amplitude": 2.5,
    "swell": 35,
    "light_angle": 120,
    "speed": 0.4,
}

# Tuned to the profile avatar: night-obsidian hoodie, burnt-ember taillight bokeh,
# champagne-gold chains & amber streetlight glow, and cool gunmetal-silver rim light.
PALETTE = {
    "bg_main": "#141112",
    "bg_dark": "#0d0a0c",
    "bg_highlight": "#1d1718",
    "bg_active": "#271f20",
    "glass": "#0c090a",
    "glass_border": "#e0c89e",
    "border": "#332826",
    "border_active": "#59453c",
    "fg": "#efe5d6",
    "fg_dim": "#c2b6a6",
    "muted": "#8b7d70",
    "line_nr": "#5e524a",
    "gold": "#e6c38d",
    "amber": "#e8924d",
    "ember": "#d96245",
    "silver": "#9eb0c4",
    "sage": "#8fbe86",
    "operator": "#d4b996",
    "dark_ink": "#120c0a",
}

FONT_MONO = (
    "'JetBrains Mono', 'Fira Code', 'Cascadia Code', "
    "ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace"
)


def esc(value: object) -> str:
    """Escape text safely for XML/SVG attribute and text nodes."""
    return html.escape(str(value), quote=True)


def _wave_y_and_slope(
    x: float,
    period: float,
    base_y: float,
    harmonics: list[tuple[int, float, float]],
) -> tuple[float, float]:
    """Evaluate a strictly periodic sum of sine harmonics and its slope dy/dx."""
    y = base_y
    dy = 0.0
    omega0 = 2.0 * math.pi / period
    for cycles, amp, phase in harmonics:
        w = omega0 * cycles
        arg = w * x + phase
        y += math.sin(arg) * amp
        dy += math.cos(arg) * amp * w
    return y, dy


def _periodic_cubic_curve(
    x_start: float,
    x_end: float,
    step: float,
    period: float,
    base_y: float,
    harmonics: list[tuple[int, float, float]],
    move_to: bool = True,
) -> tuple[str, float, float]:
    """Build a C1-smooth cubic Hermite SVG curve over [x_start, x_end]."""
    xs: list[float] = []
    x = x_start
    while x < x_end - 1e-6:
        xs.append(x)
        x += step
    xs.append(x_end)

    pts = [_wave_y_and_slope(px, period, base_y, harmonics) for px in xs]
    segs: list[str] = []
    if move_to:
        segs.append(f"M {xs[0]:.1f} {pts[0][0]:.1f}")
    for i in range(len(xs) - 1):
        x0, x1 = xs[i], xs[i + 1]
        y0, dy0 = pts[i]
        y1, dy1 = pts[i + 1]
        dx = x1 - x0
        cx1 = x0 + dx / 3.0
        cy1 = y0 + dy0 * dx / 3.0
        cx2 = x1 - dx / 3.0
        cy2 = y1 - dy1 * dx / 3.0
        segs.append(f"C {cx1:.1f} {cy1:.1f} {cx2:.1f} {cy2:.1f} {x1:.1f} {y1:.1f}")
    return " ".join(segs), pts[0][0], pts[-1][0]


def _periodic_wave_ribbon(
    x_start: float,
    x_end: float,
    step: float,
    period: float,
    base_y: float,
    harmonics: list[tuple[int, float, float]],
    bottom_y: float,
) -> tuple[str, str]:
    """Return (closed_fill_path, open_crest_path) for one sculpted satin wave fold."""
    curve, _, _ = _periodic_cubic_curve(x_start, x_end, step, period, base_y, harmonics, move_to=True)
    filled = f"{curve} L {x_end:.1f} {bottom_y:.1f} L {x_start:.1f} {bottom_y:.1f} Z"
    return filled, curve


def _periodic_satin_band(
    x_start: float,
    x_end: float,
    step: float,
    period: float,
    base_y: float,
    harmonics: list[tuple[int, float, float]],
    offset_y: float,
    thickness: float,
) -> str:
    """Return a closed ribbon hugging a wave fold for smooth directional satin sheen."""
    upper, _, _ = _periodic_cubic_curve(
        x_start, x_end, step, period, base_y + offset_y, harmonics, move_to=True
    )
    xs: list[float] = []
    x = x_end
    while x > x_start + 1e-6:
        xs.append(x)
        x -= step
    xs.append(x_start)

    lower_pts = [_wave_y_and_slope(px, period, base_y + offset_y + thickness, harmonics) for px in xs]
    lower_segs = [f"L {xs[0]:.1f} {lower_pts[0][0]:.1f}"]
    for i in range(len(xs) - 1):
        x0, x1 = xs[i], xs[i + 1]
        y0, dy0 = lower_pts[i]
        y1, dy1 = lower_pts[i + 1]
        dx = x1 - x0  # negative going right-to-left
        cx1 = x0 + dx / 3.0
        cy1 = y0 + dy0 * dx / 3.0
        cx2 = x1 - dx / 3.0
        cy2 = y1 - dy1 * dx / 3.0
        lower_segs.append(f"C {cx1:.1f} {cy1:.1f} {cx2:.1f} {cy2:.1f} {x1:.1f} {y1:.1f}")
    return f"{upper} {' '.join(lower_segs)} Z"


def render_gradient_waves_defs(height: int) -> str:
    """Render SVG <defs> and CSS keyframes for the Noir Ember Gradient Waves backdrop."""
    cfg = GRADIENT_WAVES_CONFIG
    horizon = cfg["horizon_color"]
    wave = cfg["wave_color"]
    crest = cfg["crest_color"]
    angle_rad = math.radians(cfg["light_angle"])
    # Gradient vector matching lightAngle (120deg -> lit from upper-left toward lower-right)
    lx = 0.5 - 0.5 * math.cos(angle_rad)
    ly = 0.5 - 0.5 * math.sin(angle_rad)
    x1 = max(0.0, min(1.0, lx))
    y1 = max(0.0, min(1.0, ly))
    x2 = 1.0 - x1
    y2 = 1.0 - y1

    speed = max(0.1, float(cfg["speed"]))
    # Calm rolling cadence tuned from speed=0.4
    d_back = 10.4 / speed   # 26s
    d_mid = 7.6 / speed     # 19s
    d_front = 6.0 / speed   # 15s
    d_swell = 4.4 / speed   # 11s
    period = WIDTH

    return f"""    <clipPath id="gw-frame-clip">
      <rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{height - 1}" rx="10"/>
    </clipPath>
    <linearGradient id="gw-base" x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}">
      <stop offset="0%" stop-color="#09060b"/>
      <stop offset="28%" stop-color="#220c0b"/>
      <stop offset="56%" stop-color="#38140e"/>
      <stop offset="82%" stop-color="#190e18"/>
      <stop offset="100%" stop-color="#08060a"/>
    </linearGradient>
    <linearGradient id="gw-frame-stroke" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{wave}" stop-opacity="0.48"/>
      <stop offset="50%" stop-color="{horizon}" stop-opacity="0.52"/>
      <stop offset="100%" stop-color="#8a9bb0" stop-opacity="0.44"/>
    </linearGradient>
    <radialGradient id="gw-haze-horizon" cx="0.24" cy="0.12" r="0.72">
      <stop offset="0%" stop-color="{horizon}" stop-opacity="0.92"/>
      <stop offset="42%" stop-color="#631a0f" stop-opacity="0.62"/>
      <stop offset="100%" stop-color="#0e0809" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="gw-haze-ember" cx="0.80" cy="0.58" r="0.62">
      <stop offset="0%" stop-color="#b53319" stop-opacity="0.78"/>
      <stop offset="40%" stop-color="#6b1a10" stop-opacity="0.50"/>
      <stop offset="100%" stop-color="#14090a" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="gw-haze-left" cx="0.10" cy="0.86" r="0.58">
      <stop offset="0%" stop-color="#536685" stop-opacity="0.52"/>
      <stop offset="40%" stop-color="#1f2338" stop-opacity="0.40"/>
      <stop offset="100%" stop-color="#0a080c" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="gw-haze-center" cx="0.56" cy="0.34" r="0.48">
      <stop offset="0%" stop-color="{crest}" stop-opacity="0.18"/>
      <stop offset="32%" stop-color="{wave}" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="{horizon}" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="gw-fold-1" x1="0" y1="0" x2="0.18" y2="1">
      <stop offset="0%" stop-color="#e59a5c" stop-opacity="0"/>
      <stop offset="8%" stop-color="#c4622d" stop-opacity="0.78"/>
      <stop offset="22%" stop-color="{horizon}" stop-opacity="0.92"/>
      <stop offset="52%" stop-color="#4a160e" stop-opacity="0.98"/>
      <stop offset="100%" stop-color="#100809" stop-opacity="1"/>
    </linearGradient>
    <linearGradient id="gw-fold-2" x1="0.12" y1="0" x2="0.04" y2="1">
      <stop offset="0%" stop-color="{wave}" stop-opacity="0"/>
      <stop offset="7%" stop-color="{wave}" stop-opacity="0.68"/>
      <stop offset="18%" stop-color="#c47a3e" stop-opacity="0.88"/>
      <stop offset="38%" stop-color="#7a2512" stop-opacity="0.94"/>
      <stop offset="70%" stop-color="#33110d" stop-opacity="0.98"/>
      <stop offset="100%" stop-color="#0d0709" stop-opacity="1"/>
    </linearGradient>
    <linearGradient id="gw-fold-3" x1="0.15" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{crest}" stop-opacity="0"/>
      <stop offset="7%" stop-color="{wave}" stop-opacity="0.72"/>
      <stop offset="18%" stop-color="#b85928" stop-opacity="0.90"/>
      <stop offset="46%" stop-color="#6e2112" stop-opacity="0.95"/>
      <stop offset="80%" stop-color="#220e0d" stop-opacity="0.99"/>
      <stop offset="100%" stop-color="#0b0709" stop-opacity="1"/>
    </linearGradient>
    <linearGradient id="gw-fold-4" x1="0" y1="0" x2="0.14" y2="1">
      <stop offset="0%" stop-color="#d4955a" stop-opacity="0"/>
      <stop offset="8%" stop-color="#9e391b" stop-opacity="0.80"/>
      <stop offset="26%" stop-color="#541911" stop-opacity="0.92"/>
      <stop offset="58%" stop-color="#221118" stop-opacity="0.98"/>
      <stop offset="100%" stop-color="#0b080d" stop-opacity="1"/>
    </linearGradient>
    <linearGradient id="gw-fold-5" x1="0.08" y1="0" x2="0.04" y2="1">
      <stop offset="0%" stop-color="{crest}" stop-opacity="0"/>
      <stop offset="10%" stop-color="{wave}" stop-opacity="0.66"/>
      <stop offset="26%" stop-color="#9f411e" stop-opacity="0.86"/>
      <stop offset="58%" stop-color="#43150e" stop-opacity="0.96"/>
      <stop offset="100%" stop-color="#0f090c" stop-opacity="1"/>
    </linearGradient>
    <linearGradient id="gw-sheen-band" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{crest}" stop-opacity="0"/>
      <stop offset="34%" stop-color="{crest}" stop-opacity="0.34"/>
      <stop offset="54%" stop-color="{wave}" stop-opacity="0.40"/>
      <stop offset="100%" stop-color="{horizon}" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="gw-ao-shadow" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#070506" stop-opacity="0"/>
      <stop offset="100%" stop-color="#070506" stop-opacity="0.86"/>
    </linearGradient>
    <linearGradient id="gw-vignette" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#080607" stop-opacity="0.28"/>
      <stop offset="22%" stop-color="#080607" stop-opacity="0"/>
      <stop offset="78%" stop-color="#080607" stop-opacity="0"/>
      <stop offset="100%" stop-color="#080607" stop-opacity="0.28"/>
    </linearGradient>
    <linearGradient id="gw-glass-sheen" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#f5e8d3" stop-opacity="0.06"/>
      <stop offset="28%" stop-color="#f5e8d3" stop-opacity="0.015"/>
      <stop offset="100%" stop-color="#090709" stop-opacity="0.06"/>
    </linearGradient>
    <filter id="gw-soft" x="-10%" y="-60%" width="120%" height="220%">
      <feGaussianBlur stdDeviation="14"/>
    </filter>
    <filter id="gw-satin-blur" x="-10%" y="-60%" width="120%" height="220%">
      <feGaussianBlur stdDeviation="20"/>
    </filter>
    <style>
      @keyframes gw-drift-left {{
        0% {{ transform: translateX(0px); }}
        100% {{ transform: translateX(-{period}px); }}
      }}
      @keyframes gw-drift-right {{
        0% {{ transform: translateX(-{period}px); }}
        100% {{ transform: translateX(0px); }}
      }}
      @keyframes gw-swell-a {{
        0%, 100% {{ transform: translateY(-5px); }}
        50% {{ transform: translateY(6px); }}
      }}
      @keyframes gw-swell-b {{
        0%, 100% {{ transform: translateY(6px); }}
        50% {{ transform: translateY(-5px); }}
      }}
      @keyframes gw-aura-drift {{
        0%, 100% {{ transform: translate(0px, 0px) scale(1); opacity: 0.92; }}
        50% {{ transform: translate(26px, -10px) scale(1.06); opacity: 1; }}
      }}
      .gw-layer-1 {{ animation: gw-drift-left {d_back:.1f}s linear infinite; }}
      .gw-layer-2 {{ animation: gw-drift-right {d_mid:.1f}s linear infinite; }}
      .gw-layer-3 {{ animation: gw-drift-left {d_front:.1f}s linear infinite; }}
      .gw-layer-4 {{ animation: gw-drift-right {d_back * 0.85:.1f}s linear infinite; }}
      .gw-layer-5 {{ animation: gw-drift-left {d_mid * 0.9:.1f}s linear infinite; }}
      .gw-sw-a {{ animation: gw-swell-a {d_swell:.1f}s ease-in-out infinite; }}
      .gw-sw-b {{ animation: gw-swell-b {d_swell * 1.25:.1f}s ease-in-out infinite; }}
      .gw-aura {{ transform-box: view-box; transform-origin: {WIDTH // 2}px {height // 2}px; animation: gw-aura-drift {d_swell * 1.4:.1f}s ease-in-out infinite; }}
    </style>"""


def render_gradient_waves_bg(height: int, phase_shift: float = 0.0) -> str:
    """Render rolling sculpted satin Noir Ember Gradient Waves layers inside the clipped frame."""
    cfg = GRADIENT_WAVES_CONFIG
    period = float(WIDTH)
    # Scale wave height from amplitude (2.5) and swell (35) relative to canvas height
    amp_scale = (cfg["amplitude"] / 2.5) * (height / 376.0)
    swell_ratio = cfg["swell"] / 35.0
    x_start = -period - 120.0
    x_end = period * 2.0 + 120.0
    step = 86.0
    bottom_y = height + 110.0

    # Each fold: (base_y_frac, harmonics[(cycles, amp_px, phase)], fill_url, css_layer, css_swell, sheen_thick, crest_op)
    folds = [
        (
            0.14,
            [
                (1, 34.0 * amp_scale * swell_ratio, 0.3 + phase_shift),
                (2, 18.0 * amp_scale, 1.4 + phase_shift * 1.3),
            ],
            "gw-fold-1",
            "gw-layer-1",
            "gw-sw-a",
            44.0 * (height / 376.0),
            0.34,
        ),
        (
            0.34,
            [
                (1, 38.0 * amp_scale * swell_ratio, 2.2 + phase_shift),
                (2, 20.0 * amp_scale, 0.2 + phase_shift * 0.8),
            ],
            "gw-fold-2",
            "gw-layer-2",
            "gw-sw-b",
            52.0 * (height / 376.0),
            0.40,
        ),
        (
            0.54,
            [
                (1, 42.0 * amp_scale * swell_ratio, 4.3 + phase_shift),
                (2, 22.0 * amp_scale, 2.8 + phase_shift * 1.5),
            ],
            "gw-fold-3",
            "gw-layer-3",
            "gw-sw-a",
            58.0 * (height / 376.0),
            0.48,
        ),
        (
            0.72,
            [
                (1, 36.0 * amp_scale * swell_ratio, 1.1 + phase_shift),
                (2, 18.0 * amp_scale, 3.9 + phase_shift * 1.2),
            ],
            "gw-fold-4",
            "gw-layer-4",
            "gw-sw-b",
            48.0 * (height / 376.0),
            0.38,
        ),
        (
            0.89,
            [
                (1, 34.0 * amp_scale * swell_ratio, 5.4 + phase_shift),
                (2, 16.0 * amp_scale, 0.8 + phase_shift * 0.9),
            ],
            "gw-fold-5",
            "gw-layer-5",
            "gw-sw-a",
            54.0 * (height / 376.0),
            0.50,
        ),
    ]

    wave = cfg["wave_color"]
    crest = cfg["crest_color"]
    parts: list[str] = [
        '  <g clip-path="url(#gw-frame-clip)">',
        f'    <rect x="0" y="0" width="{WIDTH}" height="{height}" fill="url(#gw-base)"/>',
        '    <g class="gw-aura">',
        f'      <ellipse cx="{WIDTH * 0.28:.0f}" cy="{height * 0.14:.0f}" rx="{WIDTH * 0.56:.0f}" ry="{height * 0.62:.0f}" fill="url(#gw-haze-horizon)"/>',
        f'      <ellipse cx="{WIDTH * 0.82:.0f}" cy="{height * 0.66:.0f}" rx="{WIDTH * 0.46:.0f}" ry="{height * 0.58:.0f}" fill="url(#gw-haze-ember)"/>',
        f'      <ellipse cx="{WIDTH * 0.14:.0f}" cy="{height * 0.88:.0f}" rx="{WIDTH * 0.44:.0f}" ry="{height * 0.50:.0f}" fill="url(#gw-haze-left)"/>',
        f'      <ellipse cx="{WIDTH * 0.52:.0f}" cy="{height * 0.34:.0f}" rx="{WIDTH * 0.42:.0f}" ry="{height * 0.40:.0f}" fill="url(#gw-haze-center)"/>',
        "    </g>",
    ]

    # Tilted slightly for diagonal sculpted satin sheen matching the night-street lighting
    tilt_deg = -4.5
    for idx, (y_frac, harmonics, grad_id, layer_cls, swell_cls, sheen_thick, crest_op) in enumerate(folds):
        base_y = height * y_frac
        filled, crest_curve = _periodic_wave_ribbon(x_start, x_end, step, period, base_y, harmonics, bottom_y)
        ao_band = _periodic_satin_band(x_start, x_end, step, period, base_y, harmonics, -34.0, 38.0)
        sheen_band = _periodic_satin_band(x_start, x_end, step, period, base_y, harmonics, -10.0, sheen_thick)
        # Rotate gently around center; alternate subtle angles for organic intersecting satin folds
        angle = tilt_deg * (1.0 if idx % 2 == 0 else -0.75)
        parts.append(f'    <g transform="rotate({angle:.1f} {WIDTH / 2:.0f} {height / 2:.0f})">')
        parts.append(f'      <g class="{swell_cls}">')
        parts.append(f'        <g class="{layer_cls}">')
        parts.append(f'          <path d="{ao_band}" fill="url(#gw-ao-shadow)" filter="url(#gw-soft)"/>')
        parts.append(f'          <path d="{filled}" fill="url(#{grad_id})"/>')
        parts.append(f'          <path d="{sheen_band}" fill="url(#gw-sheen-band)" filter="url(#gw-satin-blur)"/>')
        parts.append(
            f'          <path d="{crest_curve}" fill="none" stroke="{wave}" stroke-opacity="{crest_op * 0.80:.2f}" '
            f'stroke-width="18" filter="url(#gw-soft)"/>'
        )
        parts.append(
            f'          <path d="{crest_curve}" fill="none" stroke="{crest}" stroke-opacity="{crest_op * 0.55:.2f}" '
            f'stroke-width="6" filter="url(#gw-soft)"/>'
        )
        parts.append("        </g>")
        parts.append("      </g>")
        parts.append("    </g>")

    # Soft vignette so edges ground the glass cards and center waves stay luminous
    parts.append(f'    <rect x="0" y="0" width="{WIDTH}" height="{height}" fill="url(#gw-vignette)"/>')
    parts.append("  </g>")
    return "\n".join(parts)

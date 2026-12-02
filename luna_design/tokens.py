"""LUNA design tokens — single source of truth for the visual language.

Pure Python: no Qt imports, so tokens can be unit-tested without a display.
Every theme and every stylesheet is derived from these primitives; components
must never hard-code colours, sizes or radii.
"""

# ---- colour primitives ------------------------------------------------
def relative_luminance(color: str) -> float:
    """WCAG 2.x relative luminance of a #rrggbb colour (0.0 - 1.0)."""
    rgb = color.lstrip('#')
    r, g, b = (int(rgb[i:i + 2], 16) / 255 for i in (0, 2, 4))
    lin = tuple(c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in (r, g, b))
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast_ratio(a: str, b: str) -> float:
    """WCAG contrast ratio between two #rrggbb colours (1.0 - 21.0)."""
    la, lb = relative_luminance(a), relative_luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def mix_hex(base: str, blend: str, ratio: float) -> str:
    """Blend two #rrggbb colours; ratio=0 returns base, ratio=1 returns blend."""
    base = base.lstrip('#')
    blend = blend.lstrip('#')
    r1, g1, b1 = (int(base[i:i + 2], 16) for i in (0, 2, 4))
    r2, g2, b2 = (int(blend[i:i + 2], 16) for i in (0, 2, 4))
    r = round(r1 + (r2 - r1) * ratio)
    g = round(g1 + (g2 - g1) * ratio)
    b = round(b1 + (b2 - b1) * ratio)
    return f'#{r:02x}{g:02x}{b:02x}'


def readable_text(background: str, dark_text: str, light_text: str) -> str:
    """Pick the text colour with the higher WCAG contrast against `background`."""
    return dark_text if contrast_ratio(background, dark_text) >= contrast_ratio(background, light_text) else light_text


# ---- spacing scale (px) -----------------------------------------------
SPACING = {
    'xs': 4,
    'sm': 8,
    'md': 12,
    'lg': 16,
    'xl': 24,
    'xxl': 32,
}

# ---- radius scale (px) -------------------------------------------------
# Editorial scale (Concept 2): soft cards (16), floating composer (20),
# comfortable controls (12) and subtle chips (8).
RADIUS = {
    'sm': 8,
    'md': 12,
    'lg': 16,
    'xl': 20,
    'pill': 17,
    'full': 22,
}

# ---- typography scale (px) --------------------------------------------
FONT_SIZES = {
    'caption': 12,
    'body-sm': 13,
    'body': 14,
    'body-lg': 15,
    'card-title': 18,
    'title-sm': 17,
    'title': 20,
    'title-lg': 24,
    'display': 30,
}

# Editorial font stack (Concept 2). Bundled fonts are registered at startup
# from assets/fonts; system fonts act as graceful fallbacks when missing.
FONT_FAMILY = ("'Plus Jakarta Sans', 'IBM Plex Sans Arabic', 'Segoe UI Variable', "
               "'Segoe UI', 'Cairo', 'Noto Kufi Arabic', sans-serif")
FONT_FAMILY_SERIF = ("'Newsreader', 'IBM Plex Sans Arabic', 'Cairo', "
                     "'Noto Kufi Arabic', serif")
FONT_FAMILY_MONO = "'JetBrains Mono', Consolas, 'Cascadia Mono', monospace"

# Families registered from assets/fonts (name -> expected files). Kept in
# tokens so tests can verify the bundle without Qt.
BUNDLED_FONTS = {
    'Plus Jakarta Sans': (
        'PlusJakartaSans-Regular.ttf', 'PlusJakartaSans-Medium.ttf',
        'PlusJakartaSans-SemiBold.ttf', 'PlusJakartaSans-Bold.ttf',
    ),
    'IBM Plex Sans Arabic': (
        'IBMPlexSansArabic-Regular.ttf', 'IBMPlexSansArabic-Medium.ttf',
        'IBMPlexSansArabic-SemiBold.ttf', 'IBMPlexSansArabic-Bold.ttf',
    ),
    'Newsreader': (
        'Newsreader-Medium.ttf', 'Newsreader-SemiBold.ttf',
        'Newsreader-MediumItalic.ttf',
    ),
    'JetBrains Mono': (
        'JetBrainsMono-Regular.ttf', 'JetBrainsMono-Medium.ttf',
    ),
}

# ---- motion language (ms) ---------------------------------------------
# UI animations stay under 300ms; enter eases out (instant feedback),
# on-screen movement eases in-out, exits finish faster than entrances.
MOTION = {
    'press': 120,
    'fast': 120,
    'base': 180,
    'slow': 260,
    'page': 280,
}

EASINGS = {
    'enter': 'OutCubic',
    'move': 'InOutCubic',
    'exit': 'OutQuad',
}
EASING = EASINGS['enter']

# ---- semantic role names shared by every theme -------------------------
COLOR_ROLES = (
    'bg', 'bg_elevated', 'surface', 'surface_alt', 'border', 'border_strong',
    'text', 'text_secondary', 'muted',
    'accent', 'accent_strong', 'accent_dim', 'on_accent',
    'success', 'success_dim', 'warn', 'warn_dim', 'danger', 'danger_dim',
    'code_bg', 'code_head', 'hover', 'selected',
)

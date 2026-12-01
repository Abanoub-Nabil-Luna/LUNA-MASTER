"""LUNA design tokens: the non-colour scales shared by every screen.

Pure data, no Qt. Colours live in ``themes.py``; this file owns spacing,
radius, type, elevation and motion so a single edit re-tunes the whole app.
"""

# 4-px grid. Layout code should pick from this scale instead of ad-hoc numbers.
SPACE = {0: 0, 1: 4, 2: 8, 3: 12, 4: 16, 5: 20, 6: 24, 7: 32, 8: 40, 9: 48}

# Corner radii (px). Controls use md, cards lg/xl, canvases 2xl.
RADIUS = {'xs': 6, 'sm': 9, 'md': 13, 'lg': 18, 'xl': 24, '2xl': 30, 'pill': 999}

# Arabic-first stack: Segoe UI Variable renders Arabic well on Windows 10/11.
FONT_FAMILY = "'Segoe UI Variable Text','Segoe UI Variable','Segoe UI',Tahoma,'Noto Sans Arabic',Arial"
FONT_FAMILY_DISPLAY = "'Segoe UI Variable Display','Segoe UI Variable','Segoe UI',Tahoma,'Noto Sans Arabic',Arial"
FONT_FAMILY_MONO = "'Cascadia Code','Cascadia Mono',Consolas,'Courier New',monospace"

# Type scale in px (QSS uses px so sizes stay stable across DPI settings).
FONT_SIZE = {
    'micro': 9, 'caption': 11, 'small': 12, 'body': 14, 'body_lg': 15,
    'title': 18, 'h2': 21, 'h1': 26, 'display': 34,
}
FONT_WEIGHT = {'regular': 400, 'medium': 600, 'bold': 700, 'heavy': 800}

# Elevation: (blur radius, y offset, shadow alpha 0-255). Level 0 = flat.
ELEVATION = {
    0: (0, 0, 0),
    1: (16, 3, 18),   # chips, small controls
    2: (22, 5, 24),   # cards
    3: (32, 8, 30),   # canvases, rail
    4: (44, 12, 38),  # hero elements, dialogs
}

# Motion (ms). Keep interactions under 200 ms so the app always feels immediate.
MOTION = {'instant': 80, 'fast': 120, 'base': 170, 'slow': 260}
EASING = {'standard': 'OutCubic', 'emphasized': 'OutQuint', 'exit': 'InCubic'}

# Fixed control sizes.
SIZE = {
    'control': 38,        # buttons, inputs
    'control_sm': 32,
    'icon_btn': 36,
    'rail_width': 68,
    'rail_btn': (48, 46),
    'sidebar_min': 236,
    'sidebar_max': 320,
    'chat_column': 880,
    'page_pad': 30,
}


def token_vars():
    """Flatten the scales into ``@name@`` template variables for QSS."""
    out = {}
    for key, value in RADIUS.items():
        out['r_' + key.replace('2xl', 'xxl')] = '%dpx' % value
    for key, value in FONT_SIZE.items():
        out['fs_' + key] = '%dpx' % value
    for key, value in SPACE.items():
        out['sp_%d' % key] = '%dpx' % value
    out['font'] = FONT_FAMILY
    out['font_display'] = FONT_FAMILY_DISPLAY
    out['font_mono'] = FONT_FAMILY_MONO
    return out

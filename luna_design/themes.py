"""LUNA themes — the Jade identity plus accent presets.

Dark and light are designed separately (the light theme is not an inversion);
each exposes the full role set from tokens.COLOR_ROLES. Accent presets replace
the accent family only, so brand identity stays coherent across themes.

Identity — LUNA Jade: a calm nocturnal workspace. Cool graphite surfaces with
a faint green undertone in the dark, a cool mist ground in the light, and a
single jade signal colour. No paper, no editorial serif, no warm-clay accents.

Identity — Mono Ink (default): paper and ink. The light theme is white paper
with black lines; the dark theme is black ink ground with white lines. Pure
monochrome with no hue signal: status roles become ink weights, hard 2px
rules replace soft coloured borders, and depth comes from shadows and motion
instead of colour.
"""
from .tokens import contrast_ratio, mix_hex, readable_text

# ---- accent presets ----------------------------------------------------
ACCENT_PRESETS = {
    'jade': {'base': '#2ebd94', 'strong': '#26a37f', 'dim_bg': '#0f2b22'},
    'ice': {'base': '#48d8f2', 'strong': '#0b8aa6', 'dim_bg': '#0e3d49'},
    'azure': {'base': '#3d8bff', 'strong': '#2f74dd', 'dim_bg': '#12233c'},
    'violet': {'base': '#8b7cf6', 'strong': '#6f5fd6', 'dim_bg': '#211a3d'},
    'periwinkle': {'base': '#a99dff', 'strong': '#8d80f0', 'dim_bg': '#29264f'},
    'sky': {'base': '#2f8fdd', 'strong': '#1f74bd', 'dim_bg': '#cfe6fa'},
    'rose': {'base': '#e85577', 'strong': '#c23d5d', 'dim_bg': '#331521'},
    'amber': {'base': '#d99a2b', 'strong': '#b37c1c', 'dim_bg': '#33260f'},
    'ink': {'base': '#141414', 'strong': '#000000', 'dim_bg': '#ececec'},
    'paper': {'base': '#fafafa', 'strong': '#ffffff', 'dim_bg': '#1a1a1a'},
}

DEFAULT_ACCENT = 'periwinkle'

# ---- theme presets ------------------------------------------------------
DARK = {
    'bg': '#0f1312',
    'bg_elevated': '#131917',
    'surface': '#19211e',
    'surface_alt': '#202a26',
    'border': '#2b3631',
    'border_strong': '#3b4842',
    'text': '#e9edeb',
    'text_secondary': '#b3bfba',
    'muted': '#7d8c85',
    'hover': '#242f2a',
    'selected': '#1d332b',
    'success': '#3fd69b', 'success_dim': '#0e2c20',
    'warn': '#e8b44c', 'warn_dim': '#30270e',
    'danger': '#f0796f', 'danger_dim': '#381b17',
    'code_bg': '#161d1a',
    'code_head': '#202a26',
}

LIGHT = {
    'bg': '#f1f4f3',
    'bg_elevated': '#ffffff',
    'surface': '#ffffff',
    'surface_alt': '#e7ece9',
    'border': '#d7ded9',
    'border_strong': '#c1ccc5',
    'text': '#151b18',
    'text_secondary': '#3e4a44',
    'muted': '#67766e',
    'hover': '#e2e9e5',
    'selected': '#d3e9df',
    'success': '#157f54', 'success_dim': '#dcf2e6',
    'warn': '#96660a', 'warn_dim': '#faf0d6',
    'danger': '#c23b33', 'danger_dim': '#fae2e0',
    'code_bg': '#edf1ef',
    'code_head': '#e1e8e4',
}

# ---- AYO Frost / Ice Glass (extracted from the approved reference design) ----
FROST = {
    'bg': '#eefdfb',
    'bg_elevated': '#f7fefd',
    'surface': '#fbfefd',
    'surface_alt': '#e4fbfa',
    'border': '#d6e2dd',
    'border_strong': '#bfd6cf',
    'text': '#45555c',
    'text_secondary': '#56686f',
    'muted': '#62767d',
    'hover': '#ddf6f4',
    'selected': '#c9f4f2',
    'success': '#1f9d82', 'success_dim': '#d8f3ea',
    'warn': '#b7791f', 'warn_dim': '#f7ecd4',
    'danger': '#d9534f', 'danger_dim': '#fae2e1',
    'code_bg': '#e9f9f7',
    'code_head': '#dff4f2',
}

FROST_DARK = {
    'bg': '#0a1417',
    'bg_elevated': '#0d1a1d',
    'surface': '#102124',
    'surface_alt': '#142a2e',
    'border': '#1e3438',
    'border_strong': '#2a464b',
    'text': '#e6f6f4',
    'text_secondary': '#aec6cb',
    'muted': '#8fa7ad',
    'hover': '#142b2f',
    'selected': '#12333a',
    'success': '#89ffea', 'success_dim': '#0d2e2b',
    'warn': '#fbbf24', 'warn_dim': '#2e2410',
    'danger': '#fb7185', 'danger_dim': '#34141f',
    'code_bg': '#0e2023',
    'code_head': '#142a2e',
}

# ---- VEIO Night: luminous navy, periwinkle, mint and warm gold ----------------
# A softer, more expressive default for the VEIO desktop workspace. The palette
# keeps deep contrast while using warm semantic accents to feel less clinical.
VEIO_NIGHT = {
    'bg': '#090f1f',
    'bg_elevated': '#0f1930',
    'surface': '#14213d',
    'surface_alt': '#1a2a4a',
    'border': '#2a3d62',
    'border_strong': '#3c537d',
    'text': '#f2f5ff',
    'text_secondary': '#c0cce5',
    'muted': '#91a0be',
    'hover': '#203357',
    'selected': '#2a2b59',
    'success': '#68e1c5', 'success_dim': '#12382f',
    'warn': '#f4c978', 'warn_dim': '#3e321c',
    'danger': '#ff899b', 'danger_dim': '#411f2b',
    'code_bg': '#0c1730',
    'code_head': '#192947',
}


# ---- Frosted Glass family from the supplied interface -----------------------
VIOLET_GLASS = {
    'bg': '#0b1030', 'bg_elevated': '#11183f', 'surface': '#1a1f4d',
    'surface_alt': '#232a5e', 'border': '#3a4180', 'border_strong': '#5560a8',
    'text': '#eef0ff', 'text_secondary': '#c3c8ee', 'muted': '#9aa2d6',
    'hover': '#262d63', 'selected': '#303878',
    'success': '#6fe0b4', 'success_dim': '#12304a',
    'warn': '#f0c46a', 'warn_dim': '#33291a',
    'danger': '#ff8a9a', 'danger_dim': '#3a1a2e',
    'code_bg': '#0e1438', 'code_head': '#1a2152',
}
SKY_GLASS = {
    'bg': '#dcecfb', 'bg_elevated': '#eaf4fd', 'surface': '#f3f9ff',
    'surface_alt': '#d3e6f8', 'border': '#b4d0ea', 'border_strong': '#8fb6da',
    'text': '#10253d', 'text_secondary': '#2c4560', 'muted': '#455f7b',
    'hover': '#cfe3f6', 'selected': '#bcd9f2',
    'success': '#12795a', 'success_dim': '#d6f1e7',
    'warn': '#8a5b06', 'warn_dim': '#f8edd2',
    'danger': '#b83a3a', 'danger_dim': '#f9dede',
    'code_bg': '#e4f0fb', 'code_head': '#d3e6f8',
}
GLASS_LIGHT = {
    'bg': '#f4f5f8', 'bg_elevated': '#ffffff', 'surface': '#ffffff',
    'surface_alt': '#eceef3', 'border': '#d9dce4', 'border_strong': '#bfc4d0',
    'text': '#171a24', 'text_secondary': '#3d4352', 'muted': '#656c7e',
    'hover': '#e8eaf0', 'selected': '#dde1f5',
    'success': '#157f54', 'success_dim': '#dcf2e6',
    'warn': '#96660a', 'warn_dim': '#faf0d6',
    'danger': '#c23b33', 'danger_dim': '#fae2e0',
    'code_bg': '#eff1f6', 'code_head': '#e4e7ee',
}
CLASSIC_GLASS = dict(DARK)
CLASSIC_GLASS['muted'] = '#9aa8a0'  # keep secondary labels readable on the elevated glass surface

# ---- Mono Ink identity: paper-and-ink (light) and ink-and-paper (dark) ----
# Pure monochrome: white ground with black lines, black ground with white
# lines. No hue signal; status roles become ink weights.
MONO_LIGHT = {
    'bg': '#ffffff',
    'bg_elevated': '#ffffff',
    'surface': '#ffffff',
    'surface_alt': '#f4f4f4',
    'border': '#141414',
    'border_strong': '#000000',
    'text': '#0a0a0a',
    'text_secondary': '#3f3f3f',
    'muted': '#6b6b6b',
    'hover': '#f2f2f2',
    'selected': '#e9e9e9',
    'success': '#1a1a1a', 'success_dim': '#ececec',
    'warn': '#3d3d3d', 'warn_dim': '#f2f2f2',
    'danger': '#000000', 'danger_dim': '#e6e6e6',
    'code_bg': '#f7f7f7',
    'code_head': '#ededed',
}

MONO_DARK = {
    'bg': '#0a0a0a',
    'bg_elevated': '#111111',
    'surface': '#151515',
    'surface_alt': '#1d1d1d',
    'border': '#5c5c5c',
    'border_strong': '#f5f5f5',
    'text': '#fafafa',
    'text_secondary': '#c4c4c4',
    'muted': '#8f8f8f',
    'hover': '#1f1f1f',
    'selected': '#282828',
    'success': '#fafafa', 'success_dim': '#1f1f1f',
    'warn': '#bfbfbf', 'warn_dim': '#242424',
    'danger': '#ffffff', 'danger_dim': '#2a2a2a',
    'code_bg': '#131313',
    'code_head': '#1d1d1d',
}

GLASS_THEME_NAMES = frozenset({
    'violet_glass', 'sky_glass', 'glass_light', 'classic_glass',
})
THEME_NAMES = ('violet_glass', 'sky_glass', 'glass_light', 'classic_glass',
               'veio_night', 'mono_dark', 'mono_light', 'dark', 'light', 'system',
               'frost', 'frost_dark')
THEME_LABELS = {
    'violet_glass': 'زجاج بنفسجي داكن', 'sky_glass': 'زجاج سماوي',
    'glass_light': 'زجاج فاتح', 'classic_glass': 'زجاج كلاسيكي',
    'veio_night': 'التصميم السابق — VEIO Night', 'mono_dark': 'Mono Ink — داكن',
    'mono_light': 'Mono Ink — فاتح', 'dark': 'داكن', 'light': 'فاتح',
    'system': 'حسب النظام', 'frost': 'ثلجي فاتح', 'frost_dark': 'ثلجي داكن',
}
ACCENT_LABELS = {'ink': 'حبر', 'paper': 'ورق', 'jade': 'ياقوتي', 'ice': 'ثلجي',
                 'azure': 'أزرق ليلي', 'sky': 'سماوي', 'violet': 'بنفسجي', 'periwinkle': 'ليلكي', 'rose': 'وردي', 'amber': 'عنبري'}

# Each frost theme defaults to the ice-cyan accent of the reference design.
THEME_DEFAULT_ACCENT = {
    'violet_glass': 'periwinkle', 'sky_glass': 'sky', 'glass_light': 'periwinkle',
    'classic_glass': 'jade', 'veio_night': 'periwinkle', 'dark': 'jade',
    'light': 'jade', 'system': 'periwinkle', 'frost': 'ice', 'frost_dark': 'ice',
    'mono_light': 'ink', 'mono_dark': 'paper',
}
LIGHT_THEMES = frozenset({'sky_glass', 'glass_light', 'light', 'frost', 'mono_light'})
DEFAULT_THEME = 'violet_glass'
ALL_THEME_KEYS = THEME_NAMES


def normalize_theme(name: str | None) -> str:
    """Keep saved legacy choices valid while exposing the new glass family."""
    value = str(name or '')
    return value if value in THEME_NAMES else DEFAULT_THEME


def build_theme(name: str = DEFAULT_THEME, accent: str | None = None) -> dict:
    """Materialise a full role palette for `name` and `accent`."""
    name = normalize_theme(name)
    base = {
        'violet_glass': VIOLET_GLASS, 'sky_glass': SKY_GLASS,
        'glass_light': GLASS_LIGHT, 'classic_glass': CLASSIC_GLASS,
        'veio_night': VEIO_NIGHT, 'dark': DARK, 'light': LIGHT,
        'frost': FROST, 'frost_dark': FROST_DARK,
        'mono_light': MONO_LIGHT, 'mono_dark': MONO_DARK,
    }.get(name, VIOLET_GLASS)
    if accent is None or accent not in ACCENT_PRESETS:
        accent = THEME_DEFAULT_ACCENT.get(name, DEFAULT_ACCENT)
    accent_def = ACCENT_PRESETS[accent]
    theme = dict(base)

    dark = name not in LIGHT_THEMES
    ink = VIOLET_GLASS['bg'] if dark and name in ('violet_glass', 'sky_glass', 'glass_light', 'classic_glass') else (DARK['bg'] if dark else LIGHT['text'])
    if dark:
        theme['accent'] = accent_def['base']
        theme['accent_strong'] = accent_def['strong']
        theme['accent_dim'] = accent_def['dim_bg']
    else:
        # Frost keeps the reference's electric cyan untouched; other light themes
        # get the usual darkening for legibility on bright surfaces.
        keep_pure = (name in ('frost', 'mono_light', 'sky_glass'))
        theme['accent'] = accent_def['base'] if keep_pure else mix_hex(accent_def['base'], '#000000', 0.12)
        theme['accent_strong'] = accent_def['strong']
        theme['accent_dim'] = accent_def['dim_bg'] if keep_pure else mix_hex(accent_def['dim_bg'], '#ffffff', 0.82)
    theme['on_accent'] = readable_text(theme['accent'], ink, '#ffffff')
    if contrast_ratio(theme['accent'], theme['on_accent']) < 4.5:
        theme['accent'] = mix_hex(theme['accent'], '#000000', 0.18 if not dark else 0.10)
        theme['on_accent'] = readable_text(theme['accent'], ink, '#ffffff')

    theme['link'] = theme['accent']
    return theme


def palette(name: str = DEFAULT_THEME, accent: str | None = None) -> dict:
    """Flat palette used by lok_ui_kit message HTML and widget painters."""
    return build_theme(name, accent)


def system_theme_name(app=None) -> str:
    """Resolve the OS colour scheme ('light' or 'dark'); falls back to dark.

    `app` may be a QApplication/QGuiApplication instance; safe to call without Qt.
    """
    try:
        from PySide6.QtGui import QGuiApplication
        instance = app if app is not None else QGuiApplication.instance()
        scheme = instance.styleHints().colorScheme()
        return 'glass_light' if 'Light' in str(scheme) else 'violet_glass'
    except Exception:
        return 'violet_glass'

"""LUNA themes — the Jade identity plus accent presets.

Dark and light are designed separately (the light theme is not an inversion);
each exposes the full role set from tokens.COLOR_ROLES. Accent presets replace
the accent family only, so brand identity stays coherent across themes.

Identity — LUNA Jade: a calm nocturnal workspace. Cool graphite surfaces with
a faint green undertone in the dark, a cool mist ground in the light, and a
single jade signal colour. No paper, no editorial serif, no warm-clay accents.
"""
from .tokens import contrast_ratio, mix_hex, readable_text

# ---- accent presets ----------------------------------------------------
ACCENT_PRESETS = {
    'jade': {'base': '#2ebd94', 'strong': '#26a37f', 'dim_bg': '#0f2b22'},
    'azure': {'base': '#3d8bff', 'strong': '#2f74dd', 'dim_bg': '#12233c'},
    'violet': {'base': '#8b7cf6', 'strong': '#6f5fd6', 'dim_bg': '#211a3d'},
    'rose': {'base': '#e85577', 'strong': '#c23d5d', 'dim_bg': '#331521'},
    'amber': {'base': '#d99a2b', 'strong': '#b37c1c', 'dim_bg': '#33260f'},
}

DEFAULT_ACCENT = 'jade'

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

THEME_NAMES = ('dark', 'light', 'system')
THEME_LABELS = {'dark': 'داكن', 'light': 'فاتح', 'system': 'حسب النظام'}
ACCENT_LABELS = {'jade': 'ياقوتي', 'azure': 'أزرق ليلي', 'violet': 'بنفسجي',
                 'rose': 'وردي', 'amber': 'عنبري'}

DEFAULT_THEME = 'dark'
ALL_THEME_KEYS = THEME_NAMES


def build_theme(name: str = DEFAULT_THEME, accent: str = DEFAULT_ACCENT) -> dict:
    """Materialise a full role palette for `name` (system resolves elsewhere) and `accent`."""
    base = LIGHT if name == 'light' else DARK
    if accent not in ACCENT_PRESETS:
        accent = DEFAULT_ACCENT
    accent_def = ACCENT_PRESETS[accent]
    theme = dict(base)

    dark = name != 'light'
    ink = DARK['bg'] if dark else LIGHT['text']
    if dark:
        theme['accent'] = accent_def['base']
        theme['accent_strong'] = accent_def['strong']
        theme['accent_dim'] = accent_def['dim_bg']
    else:
        theme['accent'] = mix_hex(accent_def['base'], '#000000', 0.12)
        theme['accent_strong'] = accent_def['strong']
        theme['accent_dim'] = mix_hex(accent_def['dim_bg'], '#ffffff', 0.82)
    theme['on_accent'] = readable_text(theme['accent'], ink, '#ffffff')
    if contrast_ratio(theme['accent'], theme['on_accent']) < 4.5:
        theme['accent'] = mix_hex(theme['accent'], '#000000', 0.18 if not dark else 0.10)
        theme['on_accent'] = readable_text(theme['accent'], ink, '#ffffff')

    theme['link'] = theme['accent']
    return theme


def palette(name: str = DEFAULT_THEME, accent: str = DEFAULT_ACCENT) -> dict:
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
        return 'light' if 'Light' in str(scheme) else 'dark'
    except Exception:
        return 'dark'

"""LUNA themes — independently designed themes plus accent presets.

Dark and light are designed separately (the light theme is not an inversion);
each exposes the full role set from tokens.COLOR_ROLES. Accent presets replace
the accent family only, so brand identity stays coherent across themes.
"""
from .tokens import contrast_ratio, mix_hex, readable_text

# ---- accent presets ----------------------------------------------------
ACCENT_PRESETS = {
    'azure': {'base': '#3d8bff', 'strong': '#2f74dd', 'dim_bg': '#12233c'},
    'teal':  {'base': '#22b8a8', 'strong': '#17958a', 'dim_bg': '#0e2a28'},
    'violet': {'base': '#8b7cf6', 'strong': '#6f5fd6', 'dim_bg': '#211a3d'},
    'rose':  {'base': '#e85577', 'strong': '#c23d5d', 'dim_bg': '#331521'},
    'amber': {'base': '#d99a2b', 'strong': '#b37c1c', 'dim_bg': '#33260f'},
    'terra': {'base': '#a8431f', 'strong': '#8f3517', 'dim_bg': '#33150a'},
}

DEFAULT_ACCENT = 'azure'

# ---- theme presets ------------------------------------------------------
DARK = {
    'bg': '#0c121d',
    'bg_elevated': '#111a29',
    'surface': '#16202f',
    'surface_alt': '#1b2739',
    'border': '#253449',
    'border_strong': '#32445f',
    'text': '#e9eff7',
    'text_secondary': '#c2cfdd',
    'muted': '#8b9cb1',
    'hover': '#1d2a3d',
    'selected': '#223147',
    'success': '#3ddc97', 'success_dim': '#12301f',
    'warn': '#f5c34b', 'warn_dim': '#33290f',
    'danger': '#f87171', 'danger_dim': '#371a1a',
    'code_bg': '#0f1826',
    'code_head': '#1a2536',
}

LIGHT = {
    'bg': '#f5f7fa',
    'bg_elevated': '#ffffff',
    'surface': '#ffffff',
    'surface_alt': '#edf1f6',
    'border': '#d9e0e9',
    'border_strong': '#c2cddb',
    'text': '#16212d',
    'text_secondary': '#3b4a5a',
    'muted': '#5f6f80',
    'hover': '#e8edf3',
    'selected': '#dde7f3',
    'success': '#128f62', 'success_dim': '#ddf3e9',
    'warn': '#a8700e', 'warn_dim': '#fdf0d7',
    'danger': '#d23b3b', 'danger_dim': '#fce3e3',
    'code_bg': '#eef2f6',
    'code_head': '#e2e8ef',
}

# Alabaster Editorial Atelier (Concept 2): warm paper surfaces with espresso
# ink. Designed independently — not a tint of the cool light theme. The atelier
# accent family (terracotta) is the default brand voice of this theme.
ALABASTER = {
    'bg': '#f8f6f1',
    'bg_elevated': '#ffffff',
    'surface': '#ffffff',
    'surface_alt': '#f1eee6',
    'border': '#dfd9cc',
    'border_strong': '#cbc3b2',
    'text': '#1c1917',
    'text_secondary': '#44403c',
    'muted': '#57534e',
    'hover': '#e6e1d6',
    'selected': '#f3e2d8',
    'success': '#2d6a4f', 'success_dim': '#e6f2ec',
    'warn': '#92400e', 'warn_dim': '#fef3c7',
    'danger': '#b91c1c', 'danger_dim': '#fee2e2',
    'code_bg': '#f1eee6',
    'code_head': '#e6e1d6',
}

# Dark Atelier: the nocturnal voice of the Alabaster Editorial Atelier.
# Warm espresso grounds with paper-cream ink — independently designed, not an
# inversion of the light atelier or a tint of the cool dark theme. Terracotta
# remains the default accent so the brand voice carries over in the dark.
ATELIER_DARK = {
    'bg': '#171310',
    'bg_elevated': '#1f1a15',
    'surface': '#231d17',
    'surface_alt': '#2b241d',
    'border': '#3a3128',
    'border_strong': '#4b4034',
    'text': '#f1eae0',
    'text_secondary': '#cbbfb0',
    'muted': '#9d9083',
    'hover': '#2f2820',
    'selected': '#3d2f25',
    'success': '#6fbe95', 'success_dim': '#1d2f24',
    'warn': '#d9a648', 'warn_dim': '#332a12',
    'danger': '#e0705f', 'danger_dim': '#391d17',
    'code_bg': '#2b241d',
    'code_head': '#332b23',
}

THEME_NAMES = ('dark', 'light', 'system', 'alabaster', 'dark_atelier')
THEME_LABELS = {'dark': 'داكن', 'light': 'فاتح', 'system': 'حسب النظام',
                'alabaster': 'ألباستر ورقي', 'dark_atelier': 'أتيليه داكن'}
ACCENT_LABELS = {'azure': 'أزرق ليلي', 'teal': 'فيروزي', 'violet': 'بنفسجي',
                 'rose': 'وردي', 'amber': 'عنبري', 'terra': 'تيراكوتا'}

DEFAULT_THEME = 'dark'
ALL_THEME_KEYS = THEME_NAMES


def build_theme(name: str = DEFAULT_THEME, accent: str = DEFAULT_ACCENT) -> dict:
    """Materialise a full role palette for `name` (system resolves elsewhere) and `accent`."""
    if name == 'alabaster':
        base = ALABASTER
    elif name == 'dark_atelier':
        base = ATELIER_DARK
    else:
        base = DARK if name != 'light' else LIGHT
    # The alabaster editorial identity speaks terracotta by default; other
    # accents stay opt-in so brand identity remains coherent.
    if accent not in ACCENT_PRESETS:
        accent = 'terra' if name in ('alabaster', 'dark_atelier') else DEFAULT_ACCENT
    elif name in ('alabaster', 'dark_atelier') and accent == DEFAULT_ACCENT:
        accent = 'terra'
    accent_def = ACCENT_PRESETS[accent]
    theme = dict(base)

    dark = name not in ('light', 'alabaster')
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

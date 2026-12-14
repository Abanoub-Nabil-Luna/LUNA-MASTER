"""VEIO themes — four frosted-glass themes.

  violet_glass (default): navy ground, violet surfaces, periwinkle interaction.
  sky_glass:              frosted sky blue, cool translucent whites.
  glass_light:            white frosted surfaces, light-grey hairlines.
  classic_glass:          graphite surfaces with a jade undertone, carried over from the
                          removed dark theme (jade accent; ice-cyan optional).

Older themes (mono, dark, light, frost) were removed. Saved settings that still
name them are mapped to the closest glass theme by LEGACY_THEME_ALIASES, so no
user setting breaks. A few older accent hues (jade, rose, amber, violet) remain
as optional accents.
"""
from .tokens import contrast_ratio, mix_hex, readable_text

ACCENT_PRESETS = {
    'periwinkle': {'base': '#8f9bff', 'strong': '#6f7ce8', 'dim_bg': '#1d2250'},
    'ice': {'base': '#48d8f2', 'strong': '#0b8aa6', 'dim_bg': '#0e3d49'},
    'sky': {'base': '#2f8fdd', 'strong': '#1f74bd', 'dim_bg': '#cfe6fa'},
    'violet': {'base': '#8b7cf6', 'strong': '#6f5fd6', 'dim_bg': '#211a3d'},
    'jade': {'base': '#2ebd94', 'strong': '#26a37f', 'dim_bg': '#0f2b22'},
    'rose': {'base': '#e85577', 'strong': '#c23d5d', 'dim_bg': '#331521'},
    'amber': {'base': '#d99a2b', 'strong': '#b37c1c', 'dim_bg': '#33260f'},
}
DEFAULT_ACCENT = 'periwinkle'

# Dark Violet Glass: navy ground, violet surfaces, periwinkle interaction.
VIOLET_GLASS = {
    'bg': '#0b1030',
    'bg_elevated': '#11183f',
    'surface': '#1a1f4d',
    'surface_alt': '#232a5e',
    'border': '#3a4180',
    'border_strong': '#5560a8',
    'text': '#eef0ff',
    'text_secondary': '#c3c8ee',
    'muted': '#9aa2d6',
    'hover': '#262d63',
    'selected': '#303878',
    'success': '#6fe0b4', 'success_dim': '#12304a',
    'warn': '#f0c46a', 'warn_dim': '#33291a',
    'danger': '#ff8a9a', 'danger_dim': '#3a1a2e',
    'code_bg': '#0e1438',
    'code_head': '#1a2152',
}

# Sky Cyan Glass: frosted sky, cool translucent whites, soft blue shadows.
SKY_GLASS = {
    'bg': '#dcecfb',
    'bg_elevated': '#eaf4fd',
    'surface': '#f3f9ff',
    'surface_alt': '#d3e6f8',
    'border': '#b4d0ea',
    'border_strong': '#8fb6da',
    'text': '#10253d',
    'text_secondary': '#2c4560',
    'muted': '#455f7b',
    'hover': '#cfe3f6',
    'selected': '#bcd9f2',
    'success': '#12795a', 'success_dim': '#d6f1e7',
    'warn': '#8a5b06', 'warn_dim': '#f8edd2',
    'danger': '#b83a3a', 'danger_dim': '#f9dede',
    'code_bg': '#e4f0fb',
    'code_head': '#d3e6f8',
}

# Glass Light: white frosted surfaces, light-grey hairlines, quiet shadows.
GLASS_LIGHT = {
    'bg': '#f4f5f8',
    'bg_elevated': '#ffffff',
    'surface': '#ffffff',
    'surface_alt': '#eceef3',
    'border': '#d9dce4',
    'border_strong': '#bfc4d0',
    'text': '#171a24',
    'text_secondary': '#3d4352',
    'muted': '#656c7e',
    'hover': '#e8eaf0',
    'selected': '#dde1f5',
    'success': '#157f54', 'success_dim': '#dcf2e6',
    'warn': '#96660a', 'warn_dim': '#faf0d6',
    'danger': '#c23b33', 'danger_dim': '#fae2e0',
    'code_bg': '#eff1f6',
    'code_head': '#e4e7ee',
}

# Classic Glass: colours carried over from the removed dark theme (graphite
# surfaces with a faint green undertone) and its jade accent.
CLASSIC_GLASS = {
    'bg': '#0f1312',
    'bg_elevated': '#131917',
    'surface': '#19211e',
    'surface_alt': '#202a26',
    'border': '#2b3631',
    'border_strong': '#3b4842',
    'text': '#e9edeb',
    'text_secondary': '#b3bfba',
    'muted': '#8a9992',
    'hover': '#242f2a',
    'selected': '#1d332b',
    'success': '#3fd69b', 'success_dim': '#0e2c20',
    'warn': '#e8b44c', 'warn_dim': '#30270e',
    'danger': '#f0796f', 'danger_dim': '#381b17',
    'code_bg': '#161d1a',
    'code_head': '#202a26',
}

LIGHT_THEMES = frozenset({'sky_glass', 'glass_light'})

THEME_NAMES = ('violet_glass', 'sky_glass', 'glass_light', 'classic_glass', 'system')
THEME_LABELS = {'violet_glass': 'زجاج بنفسجي داكن', 'sky_glass': 'زجاج سماوي',
                'glass_light': 'زجاج فاتح', 'classic_glass': 'زجاج كلاسيكي', 'system': 'حسب النظام'}
ACCENT_LABELS = {'periwinkle': 'بنفسجي مزرق', 'sky': 'سماوي', 'violet': 'بنفسجي',
                 'jade': 'ياقوتي', 'ice': 'ثلجي', 'rose': 'وردي', 'amber': 'عنبري'}
THEME_DEFAULT_ACCENT = {'violet_glass': 'periwinkle', 'sky_glass': 'sky',
                        'glass_light': 'periwinkle', 'classic_glass': 'jade'}

DEFAULT_THEME = 'violet_glass'
ALL_THEME_KEYS = THEME_NAMES

LEGACY_THEME_ALIASES = {
    'dark': 'classic_glass', 'frost_dark': 'classic_glass', 'mono_dark': 'violet_glass',
    'light': 'glass_light', 'mono_light': 'glass_light',
    'frost': 'sky_glass',
}


def normalize_theme(name: str | None) -> str:
    """Map any (possibly legacy or unknown) theme name to a valid glass theme."""
    name = str(name or '')
    if name in THEME_DEFAULT_ACCENT:
        return name
    return LEGACY_THEME_ALIASES.get(name, DEFAULT_THEME)


def build_theme(name: str = DEFAULT_THEME, accent: str | None = None) -> dict:
    """Materialise a full role palette for `name` and `accent`."""
    name = normalize_theme(name)
    base = {'violet_glass': VIOLET_GLASS, 'sky_glass': SKY_GLASS,
            'glass_light': GLASS_LIGHT, 'classic_glass': CLASSIC_GLASS}[name]
    if accent is None or accent not in ACCENT_PRESETS:
        accent = THEME_DEFAULT_ACCENT[name]
    accent_def = ACCENT_PRESETS[accent]
    theme = dict(base)

    dark = name not in LIGHT_THEMES
    ink = VIOLET_GLASS['bg'] if dark else GLASS_LIGHT['text']
    if dark:
        theme['accent'] = accent_def['base']
        theme['accent_strong'] = accent_def['strong']
        theme['accent_dim'] = accent_def['dim_bg']
    else:
        keep_pure = (name == 'sky_glass' and accent == 'sky')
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
    """Resolve the OS colour scheme to a glass theme; falls back to violet_glass."""
    try:
        from PySide6.QtGui import QGuiApplication
        instance = app if app is not None else QGuiApplication.instance()
        scheme = instance.styleHints().colorScheme()
        return 'glass_light' if 'Light' in str(scheme) else 'violet_glass'
    except Exception:
        return 'violet_glass'

"""LUNA design system — tokens, themes and stylesheet generation.

Public API used by main.py and lok_ui_kit:
  set_theme(name, accent) -> str (window stylesheet)
  palette()               -> dict of colour roles for the active theme
  window_qss / menu_qss / composer_qss
  THEME_NAMES, THEME_LABELS, ACCENT_LABELS, DEFAULT_THEME, system_theme_name
"""
from . import tokens
from .qss import (FONT_SCALE_MAX, FONT_SCALE_MIN, clamp_font_scale,
                  command_palette_qss, composer_qss, menu_qss, window_qss)
from .themes import (ACCENT_LABELS, ACCENT_PRESETS, ALL_THEME_KEYS,
                     DEFAULT_ACCENT, DEFAULT_THEME, GLASS_THEME_NAMES,
                     LIGHT_THEMES, THEME_DEFAULT_ACCENT, THEME_LABELS,
                     THEME_NAMES)
from .themes import build_theme, palette as _theme_palette
from .themes import system_theme_name  # re-exported convenience

_active = {'name': DEFAULT_THEME, 'accent': DEFAULT_ACCENT, 'font_scale': 1.0,
           'direction': 'rtl'}
_PALETTE = build_theme(_active['name'], _active['accent'])
WINDOW_QSS = ''
MENU_QSS = ''


def _refresh() -> None:
    global _PALETTE, WINDOW_QSS, MENU_QSS
    _PALETTE = build_theme(_active['name'], _active['accent'])
    WINDOW_QSS = window_qss(_active['name'], _active['accent'], _active['font_scale'],
                            _active['direction'])
    MENU_QSS = menu_qss(_active['name'], _active['accent'], _active['font_scale'],
                        _active['direction'])


def set_layout_direction(direction: str = 'rtl') -> str:
    """Set the app-wide text/layout direction ('rtl' or 'ltr') and rebuild stylesheets."""
    _active['direction'] = 'ltr' if direction == 'ltr' else 'rtl'
    _refresh()
    return WINDOW_QSS


def layout_direction() -> str:
    return _active['direction']


def set_theme(name: str = DEFAULT_THEME, accent: str | None = None,
              font_scale: float | None = None) -> str:
    """Switch the active theme (system resolves to dark/light) and return the window QSS.

    `font_scale=None` keeps the current text-size scale (1.0 = default size).
    """
    if name not in THEME_NAMES:
        name = DEFAULT_THEME
    if accent not in ACCENT_PRESETS:
        accent = THEME_DEFAULT_ACCENT.get(name, DEFAULT_ACCENT)
    if font_scale is not None:
        _active['font_scale'] = clamp_font_scale(font_scale)
    _active['name'] = name
    _active['accent'] = accent
    _refresh()
    return WINDOW_QSS


def palette() -> dict:
    """Colour roles of the active theme (copy — callers must not mutate)."""
    return dict(_PALETTE)


def theme_name() -> str:
    return _active['name']


def accent_name() -> str:
    return _active['accent']


def font_scale() -> float:
    """Current text-size scale (1.0 = default)."""
    return _active['font_scale']

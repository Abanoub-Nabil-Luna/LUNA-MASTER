"""Active-theme state (pure Python, no Qt).

``lok_ui_kit`` and the Qt components both read the palette from here, so the
whole application switches theme from a single call to ``set_theme``.
"""
from . import qss
from .themes import DEFAULT_THEME, ALL_THEME_KEYS, build_palette

_state = {'name': DEFAULT_THEME, 'glass': 'medium', 'palette': build_palette(DEFAULT_THEME)}


def set_theme(name=DEFAULT_THEME, glass=None):
    """Activate ``name`` and return the new complete window style sheet."""
    key = str(name or DEFAULT_THEME).strip().lower()
    if key not in ALL_THEME_KEYS:
        key = DEFAULT_THEME
    if glass:
        _state['glass'] = glass
    _state['name'] = key
    _state['palette'] = build_palette(key, _state['glass'])
    return window_qss()


def theme_name():
    return _state['name']


def palette():
    """The live palette dict (shared object; mutate only through set_theme)."""
    return _state['palette']


def window_qss():
    return qss.build_window_qss(_state['palette'])


def menu_qss():
    return qss.build_menu_qss(_state['palette'])


def composer_qss(focused=False):
    return qss.build_composer_qss(_state['palette'], focused)

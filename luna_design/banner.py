"""Soft state banners — editorial Alabaster styling for status feedback.

States: loading / empty / error / success / confirm. Pure QSS generation on
top of the design-system palette, so every theme (dark/light/system/alabaster)
restyles banners automatically with no duplicated colours.
"""
from __future__ import annotations

from .tokens import FONT_SIZES, RADIUS, SPACING

BANNER_STATES = ('loading', 'empty', 'error', 'success', 'confirm')

_BANNER_GLYPHS = {'loading': '◌', 'empty': '✦', 'error': '✕', 'success': '✓', 'confirm': '?'}


def normalize_state(state) -> str:
    return state if state in BANNER_STATES else 'empty'


def banner_glyph(state) -> str:
    return _BANNER_GLYPHS[normalize_state(state)]


def state_roles(state, t) -> tuple:
    """Map a banner state to (text colour, dim background, border) from palette `t`."""
    state = normalize_state(state)
    if state == 'error':
        return t['danger'], t['danger_dim'], t['danger']
    if state == 'success':
        return t['success'], t['success_dim'], t['success']
    if state == 'confirm':
        return t['warn'], t['warn_dim'], t['warn']
    if state == 'loading':
        return t['accent'], t['accent_dim'], t['border']
    return t['muted'], t['surface_alt'], t['border']


def banner_qss(name: str = 'dark', accent: str | None = None) -> str:
    from .themes import build_theme
    t = build_theme(name, accent or 'azure')
    r, sp, fs = RADIUS, SPACING, FONT_SIZES
    rules = [
        f"QFrame#stateBanner {{ border-radius: {r['lg']}px; }}",
        f"QLabel#stateBannerIcon {{ font-size: {fs['title']}px; }}",
        f"QLabel#stateBannerTitle {{ font-weight: 700; font-size: {fs['body']}px; }}",
        f"QLabel#stateBannerMessage {{ color: {t['text_secondary']}; font-size: {fs['body-sm']}px; }}",
        f"QToolButton#stateBannerClose {{ border: none; background: transparent; "
        f"color: {t['muted']}; font-size: {fs['body-sm']}px; border-radius: {r['pill']}px; }}",
        f"QToolButton#stateBannerClose:hover {{ background: {t['hover']}; color: {t['text']}; }}",
    ]
    for state in BANNER_STATES:
        ink, dim, edge = state_roles(state, t)
        rules.append(
            f"QFrame#stateBanner[bannerState=\"{state}\"] {{ background: {dim}; border: 1px solid {edge}; }}\n"
            f"QFrame#stateBanner[bannerState=\"{state}\"] QLabel#stateBannerIcon {{ color: {ink}; }}\n"
            f"QFrame#stateBanner[bannerState=\"{state}\"] QLabel#stateBannerTitle {{ color: {ink}; }}"
        )
    return "\n".join(rules) + "\n"

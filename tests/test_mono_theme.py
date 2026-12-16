"""Mono Ink themes: complete roles, AA contrast, grayscale identity."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import luna_design as D  # noqa: E402
from luna_design.tokens import COLOR_ROLES, contrast_ratio  # noqa: E402


def test_mono_themes_expose_all_roles():
    for name in ('mono_light', 'mono_dark'):
        t = D.build_theme(name)
        missing = [role for role in COLOR_ROLES if role not in t]
        assert not missing, f'{name} missing roles: {missing}'


def test_mono_themes_are_listed_and_default_theme_is_glass():
    assert D.DEFAULT_THEME == 'violet_glass'
    assert 'mono_light' in D.THEME_NAMES and 'mono_dark' in D.THEME_NAMES
    assert D.THEME_LABELS['mono_light'] and D.THEME_LABELS['mono_dark']


def test_mono_default_accents_are_grayscale():
    for name in ('mono_light', 'mono_dark'):
        t = D.build_theme(name)
        for role in ('accent', 'accent_strong'):
            rgb = t[role].lstrip('#')
            channels = {rgb[i:i + 2] for i in (0, 2, 4)}
            assert len(channels) == 1, f'{name}/{role} not grayscale: {t[role]}'


def test_mono_text_contrast_aa():
    for name in ('mono_light', 'mono_dark'):
        t = D.build_theme(name)
        for fg, bg in (('text', 'bg'), ('text', 'surface'), ('text', 'surface_alt'),
                       ('text_secondary', 'bg'), ('text_secondary', 'surface')):
            ratio = contrast_ratio(t[fg], t[bg])
            assert ratio >= 4.5, f'{name}: {fg} on {bg} = {ratio:.2f}'


def test_mono_on_accent_aa():
    for name in ('mono_light', 'mono_dark'):
        t = D.build_theme(name)
        ratio = contrast_ratio(t['on_accent'], t['accent'])
        assert ratio >= 4.5, f'{name}: on_accent = {ratio:.2f}'


def test_mono_window_qss_appends_strong_lines():
    qss = D.window_qss('mono_dark')
    assert 'border: 2px solid' in qss
    assert qss.count('{') == qss.count('}')
    plain = D.window_qss('dark')
    assert 'border: 2px solid' not in plain


def test_mono_composer_qss_still_valid():
    focused = D.composer_qss(True, 'mono_dark')
    idle = D.composer_qss(False, 'mono_dark')
    assert focused != idle
    assert focused.count('{') == focused.count('}')

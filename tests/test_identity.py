# -*- coding: utf-8 -*-
"""حراسة هوية LUNA Jade — الثيمات الثلاثة، الـaccent الافتراضي، وتغطية أدوار QSS."""
from __future__ import annotations

from pathlib import Path

from luna_design.qss import menu_qss, window_qss
from luna_design.themes import (
    ACCENT_LABELS,
    ACCENT_PRESETS,
    DEFAULT_ACCENT,
    DEFAULT_THEME,
    THEME_NAMES,
    build_theme,
    palette,
)

BASE = Path(__file__).resolve().parent.parent


def test_theme_names_are_the_official_themes():
    assert THEME_NAMES == (
        'violet_glass', 'sky_glass', 'glass_light', 'classic_glass',
        'veio_night', 'mono_dark', 'mono_light', 'dark', 'light', 'system',
        'frost', 'frost_dark',
    )


def test_default_theme_and_accent_follow_the_glass_design():
    assert DEFAULT_THEME == 'violet_glass'
    assert DEFAULT_ACCENT == 'periwinkle'
    assert 'jade' in ACCENT_PRESETS
    assert set(ACCENT_LABELS) == set(ACCENT_PRESETS)


def test_old_theme_names_are_gone_from_the_design_system():
    themes_src = (BASE / 'luna_design' / 'themes.py').read_text(encoding='utf-8')
    assert 'alabaster' not in themes_src.lower()
    assert 'atelier' not in themes_src.lower()
    for name in ('alabaster', 'dark_atelier'):
        assert name not in THEME_NAMES


def test_no_stitch_paper_palette_remains_in_luna_design():
    for rel in ('themes.py', 'qss.py', 'banner.py', 'glass.py', 'tokens.py'):
        src = (BASE / 'luna_design' / rel).read_text(encoding='utf-8')
        for legacy in ('#f8f6f1', '#efece4', '#e6e1d6', '#dfd9cc', '#a8431f'):
            assert legacy not in src, (rel, legacy)


def test_build_theme_covers_all_names_and_falls_back_to_the_default_theme():
    for name in THEME_NAMES:
        t = build_theme(name)
        assert t['bg'] and t['text'] and t['accent']
    assert build_theme('nonexistent') == build_theme(DEFAULT_THEME)


def test_all_accents_produce_complete_palettes():
    for accent in ACCENT_PRESETS:
        t = build_theme('dark', accent)
        for role in ('accent', 'accent_dim', 'success', 'warn', 'danger'):
            assert t[role], (accent, role)


def test_window_qss_covers_core_roles_for_every_theme():
    for name in THEME_NAMES:
        css = window_qss(name)
        assert 'QFrame#card' in css, name
        assert 'QLabel#pageTitle' in css, name
        assert 'stateBanner' in css, name


def test_menu_qss_covers_every_theme():
    for name in THEME_NAMES:
        css = menu_qss(name)
        assert 'QMenu' in css, name


def test_window_qss_mirrors_for_ltr_and_rtl():
    for name in THEME_NAMES:
        rtl = window_qss(name, direction='rtl')
        ltr = window_qss(name, direction='ltr')
        assert 'border-right: 1px solid' in rtl and 'border-left: 1px solid' in ltr, name
        assert 'text-align: right;' in rtl and 'text-align: left;' in ltr, name


def test_menu_qss_mirrors_for_ltr_and_rtl():
    for name in THEME_NAMES:
        rtl = menu_qss(name, direction='rtl')
        ltr = menu_qss(name, direction='ltr')
        assert 'padding: 7px 24px 7px 16px;' in rtl, name
        assert 'padding: 7px 16px 7px 24px;' in ltr, name


def test_default_direction_stays_rtl():
    assert window_qss('dark') == window_qss('dark', direction='rtl')
    assert menu_qss('dark') == menu_qss('dark', direction='rtl')


def test_palette_and_build_theme_stay_consistent():
    for name in THEME_NAMES:
        assert palette(name) == build_theme(name)


def test_main_no_longer_references_old_identity():
    src = (BASE / 'main.py').read_text(encoding='utf-8')
    for legacy in ('alabaster', 'dark_atelier', 'ATELIER', 'atelier_label', 'eyebrow_text', 'hero_eyebrow'):
        assert legacy not in src, legacy


def test_kit_theme_presets_match_theme_names():
    import lok_ui_kit as kit
    assert tuple(kit.THEME_PRESETS) == THEME_NAMES
    kit.set_theme('light')
    assert kit.theme_name() == 'light'
    kit.set_theme('dark')

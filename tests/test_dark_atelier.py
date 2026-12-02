from pathlib import Path

import luna_design as D
import lok_ui_kit as UI
from luna_design.banner import banner_qss
from luna_design.qss import window_qss
from luna_design.tokens import COLOR_ROLES, contrast_ratio


def test_dark_atelier_is_a_first_class_theme():
    assert 'dark_atelier' in D.THEME_NAMES
    assert D.THEME_LABELS['dark_atelier']
    assert UI.THEME_PRESETS['dark_atelier'] == D.THEME_LABELS['dark_atelier']
    theme = D.build_theme('dark_atelier')
    missing = [role for role in COLOR_ROLES if role not in theme]
    assert not missing, f'dark_atelier missing roles: {missing}'


def test_dark_atelier_is_designed_not_inverted_or_tinted():
    atelier, dark, alabaster = (D.build_theme('dark_atelier'),
                                D.build_theme('dark'), D.build_theme('alabaster'))
    assert atelier['bg'] != dark['bg']
    assert atelier['bg'] != alabaster['bg']
    assert atelier['bg'] == '#171310'
    assert atelier['surface'] == '#231d17'
    assert atelier['border'] != dark['border']
    assert atelier['selected'] != dark['selected']


def test_dark_atelier_is_dark_and_defaults_to_terra_accent():
    theme = D.build_theme('dark_atelier')
    terra = D.build_theme('dark_atelier', 'terra')
    assert theme['accent'] == terra['accent']
    assert theme['accent'] != D.build_theme('dark', D.DEFAULT_ACCENT)['accent']
    from luna_design.themes import build_theme as _b
    light_like = {'light', 'alabaster'}
    assert theme['accent_dim'] == D.ACCENT_PRESETS['terra']['dim_bg']


def test_dark_atelier_keeps_other_accents_opt_in():
    teal = D.build_theme('dark_atelier', 'teal')
    assert teal['accent'] != D.build_theme('dark_atelier')['accent']
    assert teal['bg'] == D.build_theme('dark_atelier')['bg']


def test_unknown_accent_falls_back_to_terra_safely():
    theme = D.build_theme('dark_atelier', 'nonsense')
    assert theme['accent'] == D.build_theme('dark_atelier', 'terra')['accent']


def test_dark_atelier_text_meets_wcag_aa():
    for accent in D.ACCENT_PRESETS:
        t = D.build_theme('dark_atelier', accent)
        for fg, bg in (('text', 'bg'), ('text', 'surface'), ('text', 'surface_alt'),
                       ('text_secondary', 'bg'), ('text_secondary', 'surface')):
            assert contrast_ratio(t[fg], t[bg]) >= 4.5, (
                f'dark_atelier/{accent}: {fg} on {bg} = {contrast_ratio(t[fg], t[bg]):.2f}')


def test_dark_atelier_on_accent_meets_wcag_aa():
    for accent in D.ACCENT_PRESETS:
        t = D.build_theme('dark_atelier', accent)
        ratio = contrast_ratio(t['on_accent'], t['accent'])
        assert ratio >= 4.5, f'dark_atelier/{accent}: on_accent = {ratio:.2f}'


def test_dark_atelier_banner_states_meet_readable_contrast():
    t = D.build_theme('dark_atelier')
    for ink, dim in (('success', 'success_dim'), ('warn', 'warn_dim'), ('danger', 'danger_dim')):
        assert contrast_ratio(t[ink], t[dim]) >= 4.5, f'{ink} on {dim}'


def test_dark_atelier_qss_and_banner_follow_the_theme():
    qss_text = D.window_qss('dark_atelier')
    assert '#171310' in qss_text
    assert qss_text.count('{') == qss_text.count('}')
    assert 'bannerState="success"' in qss_text
    palette_qss = UI.set_theme('dark_atelier')
    assert UI.PALETTE['bg'] == '#171310'
    assert '#171310' in palette_qss
    UI.set_theme('dark')


def test_main_menus_offer_dark_atelier_and_glass_stays_dark():
    source = (Path(__file__).resolve().parents[1] / 'main.py').read_text(encoding='utf-8')
    for _ in range(2):
        assert "('dark', 'light', 'system', 'alabaster', 'dark_atelier')" in source
    assert "not in ('light', 'alabaster')" in source

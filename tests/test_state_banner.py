from pathlib import Path

from luna_design import banner
from luna_design.qss import window_qss
from luna_design.themes import build_theme


def test_banner_states_and_glyphs_are_complete():
    assert banner.BANNER_STATES == ('loading', 'empty', 'error', 'success', 'confirm')
    for state in banner.BANNER_STATES:
        assert banner.banner_glyph(state)
    assert banner.banner_glyph('unknown-state') == banner.banner_glyph('empty')


def test_state_roles_map_every_state_to_palette_roles():
    t = build_theme('light')
    for state in banner.BANNER_STATES:
        ink, dim, edge = banner.state_roles(state, t)
        assert ink in t.values()
        assert dim in t.values()
    assert banner.state_roles('error', t) == (t['danger'], t['danger_dim'], t['danger'])
    assert banner.state_roles('success', t) == (t['success'], t['success_dim'], t['success'])
    assert banner.state_roles('confirm', t) == (t['warn'], t['warn_dim'], t['warn'])
    assert banner.state_roles('loading', t) == (t['accent'], t['accent_dim'], t['border'])


def test_banner_qss_covers_all_states_and_object_names():
    css = banner.banner_qss('light')
    for state in banner.BANNER_STATES:
        assert f'QFrame#stateBanner[bannerState="{state}"]' in css
    for object_name in ('stateBannerIcon', 'stateBannerTitle', 'stateBannerMessage', 'stateBannerClose'):
        assert object_name in css
    t = build_theme('light')
    assert t['success'] in css
    assert t['danger'] in css
    assert '#a8431f' in css or t['accent'] in css


def test_window_qss_includes_banner_rules_for_every_theme():
    for name in ('dark', 'light', 'system'):
        css = window_qss(name)
        assert 'QFrame#stateBanner' in css, name
        assert 'bannerState="success"' in css, name


def test_main_wires_state_banner_and_feedback_paths():
    source = (Path(__file__).resolve().parents[1] / 'main.py').read_text(encoding='utf-8')
    ui_src = (Path(__file__).resolve().parents[1] / 'modules' / 'ui' / 'widgets.py').read_text(encoding='utf-8')
    assert 'class StateBanner(QFrame)' in ui_src
    assert "state_banner = StateBanner()" in source
    assert 'column_layout.addWidget(state_banner)' in source
    assert 'def show_state_banner(' in source
    assert "show_state_banner('success' if str(text).startswith(" in source
    assert "if sender == '\\u062e\\u0637\\u0623':" in source
    assert "show_state_banner('confirm' if enabled else 'empty'" in source


def test_banner_qss_stays_rtl_neutral():
    css = banner.banner_qss('dark')
    assert 'padding-left' not in css and 'padding-right' not in css
    assert 'margin-left' not in css and 'margin-right' not in css
    qss_source = (Path(__file__).resolve().parents[1] / 'luna_design' / 'qss.py').read_text(encoding='utf-8')
    assert 'padding-left' not in qss_source and 'padding-right' not in qss_source

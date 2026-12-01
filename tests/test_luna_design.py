"""Tests for the LUNA design system (pure Python: no Qt required)."""
import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UI_DIR = ROOT / 'modules' / 'ui'
sys.path.insert(0, str(UI_DIR))

import luna_design as D  # noqa: E402
from luna_design import colors, qss, themes, tokens  # noqa: E402

MAIN = (ROOT / 'main.py').read_text(encoding='utf-8')
THEMES = ('luna', 'frost', 'blue', 'light', 'dark')
UNSUPPORTED = ('box-shadow', 'backdrop-filter', 'transition', 'animation', 'gap:', 'var(')


def _lint(sheet):
    assert '@' not in re.sub(r'rgba\([^)]*\)', '', sheet).replace('@2x', ''), 'unresolved placeholder'
    assert sheet.count('{') == sheet.count('}')
    assert sheet.count('[') == sheet.count(']')
    assert sheet.count('(') == sheet.count(')')
    for bad in UNSUPPORTED:
        assert bad not in sheet, bad
    for body in re.findall(r'\{([^{}]*)\}', sheet):
        for decl in [d for d in body.split(';') if d.strip()]:
            assert ':' in decl, 'bad declaration: %r' % decl.strip()[:60]


def test_all_themes_build_valid_stylesheets():
    for name in THEMES:
        _lint(qss.build_window_qss(themes.build_palette(name)))
        _lint(qss.build_menu_qss(themes.build_palette(name)))
        _lint(qss.build_composer_qss(themes.build_palette(name), True))


def test_legacy_palette_keys_are_preserved():
    legacy = ('bg', 'sidebar', 'surface', 'surface_alt', 'hover', 'border', 'text', 'muted', 'accent',
              'accent_dim', 'code_bg', 'code_head', 'danger', 'warn', 'ok', 'glass', 'glass_strong',
              'glass_soft', 'selection', 'scroll')
    for name in THEMES:
        palette = themes.build_palette(name)
        for key in legacy:
            assert key in palette, (name, key)


def test_text_contrast_meets_wcag_aa():
    for name in ('luna', 'frost', 'blue', 'light'):
        p = themes.build_palette(name)
        assert colors.contrast_ratio(p['text'], p['bg']) >= 7, name
        assert colors.contrast_ratio(p['text'], p['surface']) >= 7, name
        assert colors.contrast_ratio(p['muted'], p['bg']) >= 4.5, name
        assert colors.contrast_ratio(p['muted'], p['surface']) >= 4.5, name
        assert colors.contrast_ratio(p['accent'], p['surface']) >= 4.5, name
        assert colors.contrast_ratio(p['on_accent'], p['accent']) >= 4.5, name
        for tone in ('danger', 'ok', 'warn'):
            assert colors.contrast_ratio(p[tone], p['surface']) >= 4.5, (name, tone)


def test_stylesheet_templates_contain_no_literal_colours():
    for section in qss.SECTIONS:
        assert not re.search(r'#[0-9A-Fa-f]{3,8}\b', section), 'literal hex in QSS template'
        assert 'rgba(' not in section, 'literal rgba in QSS template'


def test_theme_switch_changes_the_whole_sheet():
    dark = D.set_theme('frost')
    light = D.set_theme('light')
    assert dark != light and D.theme_name() == 'light'
    assert D.palette()['mode'] == 'light'
    D.set_theme('nonexistent')
    assert D.theme_name() == themes.DEFAULT_THEME


def test_glass_transparency_levels_are_ordered():
    def alpha(value):
        return float(value.rsplit(',', 1)[1].rstrip(')'))
    p = themes.build_palette('frost')
    assert alpha(p['glass_soft']) < alpha(p['glass']) < alpha(p['glass_strong'])
    low, high = themes.build_palette('frost', 'low'), themes.build_palette('frost', 'high')
    assert alpha(low['glass']) > alpha(p['glass']) > alpha(high['glass'])


def test_tokens_are_consistent():
    assert list(tokens.SPACE.values()) == sorted(tokens.SPACE.values())
    assert all(v % 2 == 0 for v in tokens.SPACE.values())
    assert tokens.RADIUS['xs'] < tokens.RADIUS['md'] < tokens.RADIUS['xl'] < tokens.RADIUS['2xl']
    assert tokens.MOTION['fast'] < tokens.MOTION['base'] < tokens.MOTION['slow'] <= 300
    blur = [tokens.ELEVATION[k][0] for k in sorted(tokens.ELEVATION)]
    assert blur == sorted(blur)
    assert 'Segoe UI' in tokens.FONT_FAMILY and 'Arabic' in tokens.FONT_FAMILY


def test_ui_glyph_assets_exist_for_every_theme_mode():
    for mode in ('dark', 'light'):
        assert qss.asset_url('check_%s.png' % mode)
        assert qss.asset_url('chevron_down_%s.png' % mode)
    assert qss.asset_url('knob_on.png') and qss.asset_url('knob_off.png')


def test_every_theme_object_name_used_in_main_is_styled():
    sheet = qss.build_window_qss(themes.build_palette('frost'))
    for name in ('appWindow', 'chatView', 'focusClock', 'focusTitle', 'emptyNote', 'infoText',
                 'sectionTitle', 'statusOk', 'workspaceCard', 'workspaceCanvas', 'transparentBody'):
        assert '#' + name in sheet, name
    assert 'QMenu' in sheet  # menus follow the theme everywhere, not only where set explicitly


def test_main_has_no_hardcoded_inline_colours_and_uses_design_components():
    for match in re.finditer(r'setStyleSheet\((.*)\)', MAIN):
        call = match.group(1)
        assert not re.search(r'#[0-9A-Fa-f]{6}', call), call[:80]
    assert 'from luna_design import components as D' in MAIN
    assert 'D.build_page(' in MAIN and 'D.build_card(' in MAIN
    assert 'D.install_page_transitions(pages)' in MAIN
    assert "window.setObjectName('appWindow')" in MAIN


def test_design_components_module_is_valid_python_and_exports_the_api():
    tree = ast.parse((UI_DIR / 'luna_design' / 'components.py').read_text(encoding='utf-8'))
    names = {n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    for expected in ('build_page', 'build_card', 'elevate', 'refresh_elevations', 'fade_in',
                     'install_page_transitions', 'StatusPill', 'EmptyState', 'repolish'):
        assert expected in names, expected


def test_luna_is_the_signature_default_with_distinct_gold_on_indigo_identity():
    assert themes.DEFAULT_THEME == 'luna' and themes.THEME_NAMES[0] == 'luna'
    p, frost = themes.build_palette('luna'), themes.build_palette('frost')
    assert p['accent'] != frost['accent'] and p['mode'] == 'dark'
    r, g, b = colors.hex_to_rgb(p['accent'])
    assert r > b > 0 and r > 200            # warm halo gold, not the generic cyan/purple AI look
    assert colors.contrast_ratio(p['accent_strong'], p['bg']) >= 9
    assert p['ambient_core'] != frost['ambient_core']


def test_moon_mark_and_theme_list_are_wired_in_main():
    assert "QLabel('☾')" in MAIN and 'disc.subtracted(shade)' in MAIN
    assert 'for _theme_key, _theme_text in UI.THEME_LABELS.items():' in MAIN
    assert ".get('theme', 'frost')" not in MAIN  # the default comes from UI.DEFAULT_THEME

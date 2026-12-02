"""Alabaster theme (Concept 2) and bundled editorial fonts guard tests."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'modules' / 'core'))

import luna_design as D  # noqa: E402
from luna_design.tokens import COLOR_ROLES, BUNDLED_FONTS, contrast_ratio  # noqa: E402
import lok_ui_kit as UI  # noqa: E402


def test_alabaster_is_a_first_class_theme():
    assert 'alabaster' in D.THEME_NAMES
    assert D.THEME_LABELS['alabaster']
    assert UI.THEME_PRESETS['alabaster'] == D.THEME_LABELS['alabaster']
    theme = D.build_theme('alabaster')
    missing = [role for role in COLOR_ROLES if role not in theme]
    assert not missing, f'alabaster missing roles: {missing}'


def test_alabaster_is_designed_not_inverted():
    alabaster, light = D.build_theme('alabaster'), D.build_theme('light')
    assert alabaster['bg'] != light['bg']
    assert alabaster["bg"] == "#f8f6f1"
    assert alabaster['surface'] == '#ffffff'
    assert alabaster['border'] != light['border']
    assert alabaster['selected'] != light['selected']


def test_alabaster_defaults_to_terra_accent():
    theme = D.build_theme('alabaster')
    terra = D.build_theme('alabaster', 'terra')
    assert theme['accent'] == terra['accent']
    assert theme['accent'] != D.build_theme('dark', D.DEFAULT_ACCENT)['accent']


def test_alabaster_keeps_other_accents_opt_in():
    teal = D.build_theme('alabaster', 'teal')
    assert teal['accent'] != D.build_theme('alabaster')['accent']
    assert teal['bg'] == D.build_theme('alabaster')['bg']


def test_unknown_accent_still_falls_back_safely():
    theme = D.build_theme('alabaster', 'nonsense')
    expected = D.build_theme('alabaster', D.DEFAULT_ACCENT)
    assert theme['accent'] == expected['accent']


def test_alabaster_text_meets_wcag_aa():
    for accent in D.ACCENT_PRESETS:
        t = D.build_theme('alabaster', accent)
        for fg, bg in (('text', 'bg'), ('text', 'surface'), ('text', 'surface_alt'),
                       ('text_secondary', 'bg'), ('text_secondary', 'surface')):
            assert contrast_ratio(t[fg], t[bg]) >= 4.5, (
                f'alabaster/{accent}: {fg} on {bg} = {contrast_ratio(t[fg], t[bg]):.2f}')


def test_alabaster_on_accent_meets_wcag_aa():
    for accent in D.ACCENT_PRESETS:
        t = D.build_theme('alabaster', accent)
        ratio = contrast_ratio(t['on_accent'], t['accent'])
        assert ratio >= 4.5, f'alabaster/{accent}: on_accent = {ratio:.2f}'


def test_alabaster_window_qss_uses_paper_ground():
    qss_text = D.window_qss('alabaster')
    assert "#f8f6f1" in qss_text
    assert qss_text.count('{') == qss_text.count('}')
    palette_qss = UI.set_theme('alabaster')
    assert UI.PALETTE["bg"] == "#f8f6f1"
    assert "#f8f6f1" in palette_qss
    UI.set_theme('dark')


def test_terra_accent_exists_for_all_themes():
    assert 'terra' in D.ACCENT_PRESETS
    assert D.ACCENT_LABELS['terra']
    for theme in D.THEME_NAMES:
        t = D.build_theme(theme, 'terra')
        assert contrast_ratio(t['on_accent'], t['accent']) >= 4.5, theme


def test_bundled_fonts_are_complete_and_licensed():
    fonts_dir = ROOT / 'assets' / 'fonts'
    for family, files in BUNDLED_FONTS.items():
        for name in files:
            path = fonts_dir / name
            assert path.is_file(), f'missing bundled font: {name}'
            assert path.read_bytes()[:4] in (b'\x00\x01\x00\x00', b'true', b'OTTO'), name
    licenses = list(fonts_dir.glob('OFL-*.txt'))
    assert len(licenses) >= len(BUNDLED_FONTS), 'each bundled family needs its OFL license'


def test_editorial_font_stacks_prefer_bundled_families():
    from luna_design.tokens import FONT_FAMILY, FONT_FAMILY_SERIF, FONT_FAMILY_MONO
    assert FONT_FAMILY.startswith("'Plus Jakarta Sans', 'IBM Plex Sans Arabic'")
    assert FONT_FAMILY_SERIF.startswith("'Newsreader'")
    assert FONT_FAMILY_MONO.startswith("'JetBrains Mono'")
    assert 'IBM Plex Sans Arabic' in FONT_FAMILY_SERIF


def test_main_registers_bundled_fonts_and_theme_choices():
    source = (ROOT / 'main.py').read_text(encoding='utf-8')
    assert "QFontDatabase.addApplicationFont" in source
    assert "BUNDLED_FONTS" in source
    for _ in range(2):
        assert "('dark', 'light', 'system', 'alabaster', 'dark_atelier')" in source

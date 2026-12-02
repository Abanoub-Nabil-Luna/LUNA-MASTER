"""دفعة 4 — حراسة نهائية لهوية Stitch (Alabaster Editorial Atelier).

تمنع الرجوع للتصميم القديم: تغطية كل أدوار الألوان في كل ثيم، منع ألوان حرفية
خارج Tokens، بقاء مكونات Stitch في كل الثيمات، وانعكاس الـQSS عند تبديل RTL/LTR.
"""
import re
from pathlib import Path

import luna_design
from luna_design import qss as design_qss
from luna_design.themes import THEME_NAMES, build_theme

QSS_SOURCE = Path(design_qss.__file__).read_text(encoding='utf-8')
_ROLE_RE = re.compile(r"t\['([a-z_]+)'\]")
_STITCH_SELECTORS = (
    'QFrame#headerNav',
    'QPushButton#headerNavLink',
    'QPushButton#langToggle',
    'QFrame#sourcesPanel',
    'QLabel#sourcesBody',
    'QLabel#stateBadge',
    'QLabel#eyebrow',
    'QPushButton#chip',
)
_REAL_THEMES = ('dark', 'light', 'alabaster', 'dark_atelier')


def test_every_theme_defines_every_role_used_by_qss():
    roles = set(_ROLE_RE.findall(QSS_SOURCE))
    assert roles, 'لم يُعثر على أدوار ألوان في qss.py'
    for name in _REAL_THEMES:
        palette = build_theme(name)
        missing = roles - set(palette)
        assert not missing, f'الثيم {name} ينقصه أدوار: {sorted(missing)}'


def test_qss_has_no_literal_colors_outside_tokens():
    assert not re.search(r'#[0-9a-fA-F]{6}\b', QSS_SOURCE), \
        'ألوان حرفية خارج Tokens في qss.py — أضِفها إلى tokens/themes أولًا'


def test_new_stitch_components_styled_in_all_themes():
    for name in _REAL_THEMES:
        css = design_qss.window_qss(name)
        for selector in _STITCH_SELECTORS:
            assert selector in css, f'{selector} مفقود من ثيم {name}'


def test_state_badge_tones_exist_in_every_theme_palette():
    for name in _REAL_THEMES:
        palette = build_theme(name)
        for key in ('success', 'success_dim', 'warn', 'warn_dim', 'danger', 'danger_dim'):
            assert palette.get(key), f'{key} مفقود من ثيم {name}'


def test_qss_mirrors_for_ltr():
    rtl = design_qss.window_qss('alabaster', direction='rtl')
    ltr = design_qss.window_qss('alabaster', direction='ltr')
    assert 'border-right: 1px solid' in rtl and 'border-left: 1px solid' in ltr
    assert 'text-align: right;' in rtl and 'text-align: left;' in ltr
    assert 'subcontrol-origin: margin; right:' in rtl
    assert 'subcontrol-origin: margin; left:' in ltr


def test_menu_qss_mirrors_for_ltr():
    rtl = design_qss.menu_qss('alabaster', direction='rtl')
    ltr = design_qss.menu_qss('alabaster', direction='ltr')
    assert 'padding: 7px 24px 7px 16px;' in rtl
    assert 'padding: 7px 16px 7px 24px;' in ltr


def test_default_direction_stays_rtl():
    assert design_qss.window_qss('alabaster') == design_qss.window_qss('alabaster', direction='rtl')
    assert design_qss.menu_qss('alabaster') == design_qss.menu_qss('alabaster', direction='rtl')


def test_design_system_direction_state_roundtrip():
    start = luna_design.layout_direction()
    try:
        ltr_qss = luna_design.set_layout_direction('ltr')
        assert luna_design.layout_direction() == 'ltr'
        assert 'border-left: 1px solid' in ltr_qss
        assert 'border-right: 1px solid' not in ltr_qss
        rtl_qss = luna_design.set_layout_direction('rtl')
        assert 'border-right: 1px solid' in rtl_qss
    finally:
        luna_design.set_layout_direction(start)


def test_lok_ui_kit_mirrors_design_direction():
    import lok_ui_kit

    start = lok_ui_kit.layout_direction()
    try:
        ltr_qss = lok_ui_kit.set_layout_direction('ltr')
        assert lok_ui_kit.layout_direction() == 'ltr'
        assert lok_ui_kit.WINDOW_QSS == ltr_qss
        assert 'padding: 7px 16px 7px 24px;' in lok_ui_kit.MENU_QSS
        lok_ui_kit.set_layout_direction('rtl')
        assert 'padding: 7px 24px 7px 16px;' in lok_ui_kit.MENU_QSS
    finally:
        lok_ui_kit.set_layout_direction(start)


def test_theme_names_catalog_unchanged():
    assert THEME_NAMES == ('dark', 'light', 'system', 'alabaster', 'dark_atelier')

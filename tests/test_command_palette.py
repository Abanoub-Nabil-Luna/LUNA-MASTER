# -*- coding: utf-8 -*-
"""اختبارات لوحة الأوامر السريعة (Ctrl+K) — دوال نقية + حماية مصدر بلا QApplication."""
import ast
import pathlib

import pytest

from command_palette import COMMAND_ROLE, filter_commands, normalize_query

MAIN = pathlib.Path(__file__).resolve().parents[1] / 'main.py'
PALETTE = pathlib.Path(__file__).resolve().parents[1] / 'modules' / 'ui' / 'command_palette.py'

COMMANDS = [
    dict(section='التنقل', label='المحادثة', hint='Ctrl+L',
         run=lambda: None),
    dict(section='أوامر', label='محادثة جديدة', hint='Ctrl+N',
         run=lambda: None),
    dict(section='المظهر', label='لون التمييز: Jade', keywords='accent jade',
         run=lambda: None),
]


def test_normalize_query_folds_arabic_diacritics():
    assert normalize_query('محادثة') == normalize_query('مُحادثة')
    assert normalize_query('أب إبراهيم') == 'اب ابراهيم'
    assert normalize_query('ةهىي') == 'ههيي'


def test_normalize_query_strips_and_lowers():
    assert normalize_query('  New CHAT ') == 'new chat'
    assert normalize_query(None) == ''
    assert normalize_query('') == ''


def test_filter_commands_empty_query_returns_all():
    assert filter_commands(COMMANDS, '') == COMMANDS
    assert filter_commands(COMMANDS, '   ') == COMMANDS
    assert filter_commands(COMMANDS, None) == COMMANDS


def test_filter_commands_matches_label_tokens():
    matched = filter_commands(COMMANDS, 'محادثة')
    assert len(matched) == 2
    assert all(c['section'] in ('التنقل', 'أوامر') for c in matched)


def test_filter_commands_multi_token_and_keywords():
    assert filter_commands(COMMANDS, 'جديد محادثة') == [COMMANDS[1]]
    assert filter_commands(COMMANDS, 'accent jade') == [COMMANDS[2]]
    assert filter_commands(COMMANDS, 'لا يوجد شيء') == []


def test_command_role_constant_exposed():
    assert COMMAND_ROLE is not None


def test_main_imports_and_wires_palette_shortcut():
    source = MAIN.read_text(encoding='utf-8')
    assert 'from command_palette import CommandPalette' in source
    assert "_shortcut('Ctrl+K', _open_command_palette)" in source
    assert 'def _build_palette_commands():' in source
    assert 'def _open_command_palette():' in source
    assert 'palette_button.clicked.connect' in source


def test_main_palette_sections_and_real_bindings():
    source = MAIN.read_text(encoding='utf-8')
    for section in ('التنقل', 'أوامر', 'المظهر'):
        assert section in source
    for binding in (
        'pages.setCurrentWidget(settings_page)',
        'apply_luna_theme(mode=',
        'apply_luna_theme(accent=',
        'apply_layout_direction()',
        'bump_font_scale(',
        'run=new_chat',
    ):
        assert binding in source


def test_palette_module_has_no_hardcoded_colors():
    source = PALETTE.read_text(encoding='utf-8')
    import re
    assert not re.search(r'#[0-9a-fA-F]{3,8}\b', source)


def test_palette_module_compiles():
    ast.parse(PALETTE.read_text(encoding='utf-8'))


def test_main_compiles():
    ast.parse(MAIN.read_text(encoding='utf-8'))


@pytest.mark.parametrize('direction,expected', [
    ('rtl', '6px 24px 6px 16px'),
    ('ltr', '6px 16px 6px 24px'),
])
def test_palette_qss_direction_aware_padding(direction, expected):
    from luna_design import qss
    css = qss.command_palette_qss('dark', direction=direction)
    assert expected in css
    assert 'QDialog#commandPalette' in css
    assert 'QListWidget#commandPaletteList::item:selected' in css
    assert 'commandPaletteEmpty' in css


@pytest.mark.parametrize('theme', ['dark', 'light', 'system'])
def test_palette_qss_all_themes_cover_tokens(theme):
    from luna_design import qss
    css = qss.command_palette_qss(theme)
    assert 'QDialog#commandPalette' in css
    assert 'QLineEdit#commandPaletteInput' in css
    assert 'QListWidget#commandPaletteList' in css
    assert 'commandRowLabel' in css
    assert 'commandRowHint' in css
    assert 'commandSectionLabel' in css
    assert 'commandPaletteEmpty' in css


def test_ui_kit_palette_wrapper_exposed():
    import lok_ui_kit as UI
    css = UI.command_palette_qss()
    assert 'QDialog#commandPalette' in css



def test_command_palette_has_accessible_search_results_and_empty_state():
    source = PALETTE.read_text(encoding='utf-8')
    assert 'from .accessibility import AccessibilityContract, apply_accessibility_contract' in source
    assert 'name="البحث عن أمر"' in source
    assert 'name="نتائج لوحة الأوامر"' in source
    assert 'name="لا توجد نتائج"' in source
    assert 'item.setText(command_label)' in source
    assert 'role="command"' in source

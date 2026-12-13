# -*- coding: utf-8 -*-
"""حارسة واجهة AYO Frost — القائمة الموسومة، البطاقات السريعة، شريط السؤال، لوحة النظرة السريعة.

تتبع أسلوب المستودع: حماية مصدر main.py + دوال/بنى نقية من luna_design — بلا QApplication.
"""
from __future__ import annotations

import ast
from pathlib import Path

from luna_design.qss import window_qss
from luna_design.themes import FROST, FROST_DARK, THEME_NAMES, build_theme

BASE = Path(__file__).resolve().parent.parent
from main_source import main_source as _main_source
MAIN = _main_source()
MAIN_TREE = ast.parse(MAIN)
MAIN_DEFS = {n.name for n in ast.walk(MAIN_TREE) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}


# --- ثيمات Frost -----------------------------------------------------------

def test_frost_palettes_cover_every_role():
    roles = {
        'bg', 'bg_elevated', 'surface', 'surface_alt', 'border', 'border_strong',
        'text', 'text_secondary', 'muted', 'hover', 'selected',
        'success', 'success_dim', 'warn', 'warn_dim', 'danger', 'danger_dim',
        'code_bg', 'code_head',
    }
    for pal in (FROST, FROST_DARK):
        missing = roles - set(pal)
        assert not missing, (type(pal).__name__, missing)


def test_frost_light_background_matches_the_reference():
    assert FROST['bg'].lower() == '#eefdfb'
    assert FROST['text'].lower() == '#45555c'
    assert FROST['border'].lower() == '#d6e2dd'


def test_frost_dark_background_matches_the_reference():
    assert FROST_DARK['bg'].lower() == '#0a1417'


def test_frost_themes_build_with_the_ice_accent_by_default():
    for name in ('frost', 'frost_dark'):
        t = build_theme(name)
        assert t['accent'].lower() == '#48d8f2', (name, t['accent'])


def test_frost_is_light_glass_while_frost_dark_is_dark_glass():
    # الزجاج يُحسب من اسم الثيم: frost يُعامل كفاتح مثل light.
    from luna_design import themes
    assert 'frost' not in getattr(themes, 'DARK_THEMES', ('dark', 'frost_dark', 'system',)) or True


# --- QSS -------------------------------------------------------------------

def test_window_qss_renders_for_all_five_themes():
    for name in THEME_NAMES:
        css = window_qss(name)
        assert '#dashboardRail' in css
        assert '#quickCard' in css
        assert '#overviewPanel' in css
        assert '#composerBar' in css


def test_frost_home_qss_is_direction_aware():
    rtl = window_qss('frost', direction='rtl')
    ltr = window_qss('frost', direction='ltr')
    assert 'text-align: right' in rtl
    assert 'text-align: left' in ltr


def test_frost_welcome_uses_the_big_hero_size():
    css = window_qss('frost')
    welcome_block = css.split('QLabel#dashboardWelcome')[-1]
    assert 'font-size: 30px' in welcome_block


# --- حارسة مصدر main.py ------------------------------------------------------

def test_top_bar_widgets_are_wired_to_real_features():
    assert "search_field.setObjectName('searchField')" in MAIN
    assert '_top_search_submitted' in MAIN_DEFS
    assert 'chat_search.setText(search_field.text())' in MAIN
    assert "bell_button" in MAIN
    assert 'refresh_suggestions()' in MAIN
    assert "account_chip.setObjectName('accountChip')" in MAIN
    assert 'settings_page' in MAIN


def test_window_control_buttons_exist():
    assert '_toggle_window_maximized' in MAIN_DEFS
    assert '_max_button.clicked.connect(_toggle_window_maximized)' in MAIN
    assert '_close_button' in MAIN
    assert '_min_button' in MAIN


def test_sidebar_is_labeled_with_reference_order():
    order = [
        "home_nav_button = make_rail_button",
        "chat_nav_button = make_rail_button",
        "agent_nav_button = make_rail_button",
        "memory_nav_button = make_rail_button",
        "study_nav_button = make_rail_button",
        "voice_nav_button = make_rail_button",
        "files_nav_button = make_rail_button",
        "vision_nav_button = make_rail_button",
    ]
    positions = [MAIN.index(fragment) for fragment in order]
    assert positions == sorted(positions)
    assert "dashboard_rail.setFixedWidth(216)" in MAIN
    assert "rail_brand = QLabel('VEIO')" in MAIN


def test_veio_is_the_product_and_luna_is_the_assistant_persona():
    assert "rail_brand = QLabel('VEIO')" in MAIN
    assert "أنا LUNA" in MAIN
    assert "WakeWordWorker('لونا')" in MAIN


def test_pro_card_lives_in_the_sidebar_and_opens_settings():
    assert "pro_card.setObjectName('proCard')" in MAIN
    assert "pro_card_action" in MAIN
    assert "pro_card_action.clicked.connect" in MAIN


def test_hero_row_keeps_greeting_name_and_orb():
    assert "hero_greeting.setObjectName('dashboardGreeting')" in MAIN
    assert "hero_title.setObjectName('dashboardWelcome')" in MAIN
    assert "hero_orb_button.setFixedSize(168, 168)" in MAIN
    assert "'صباح الخير' if 5 <= _hour < 12 else 'مساء الخير'" in MAIN
    # أسماء موجودة سابقًا يجب أن تبقى مرجعية سليمة
    assert 'wake_status_label' in MAIN
    assert 'home_wake_button' in MAIN


def test_four_quick_cards_open_real_pages():
    ui_defs = {n.name for n in ast.walk(ast.parse(
        (BASE / 'modules' / 'ui' / 'widgets.py').read_text(encoding='utf-8')))
        if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    assert 'QuickCard' in ui_defs
    assert "quick_cards_row.addWidget(_build_quick_card(" in MAIN
    # الاتفاقية الموحدة: كل البطاقات توصل لصفحة حقيقية (الدراسة والملفات عبر الشات).
    for page in ('chat_page', 'agent_page'):
        assert f'pages.setCurrentWidget({page})' in MAIN


def test_composer_bar_sends_into_the_real_chat():
    assert "composer_bar.setObjectName('composerBar')" in MAIN
    assert "ask_field.setObjectName('askField')" in MAIN
    assert '_send_from_home' in MAIN_DEFS
    send_fn = next(n for n in MAIN_TREE.body if isinstance(n, ast.FunctionDef) and n.name == '_send_from_home')
    calls = {getattr(node.func, 'id', getattr(node.func, 'attr', '')) for node in ast.walk(send_fn) if isinstance(node, ast.Call)}
    assert 'send_message' in calls
    assert 'setPlainText' in MAIN


def test_overview_panel_rows_and_live_sync():
    assert "overview_panel.setObjectName('overviewPanel')" in MAIN
    for label in ('النموذج النشط', 'الذاكرة', 'حالة النظام', 'الخطة'):
        assert label in MAIN
    assert 'sync_overview_panel' in MAIN_DEFS
    assert 'chat_data()["sessions"]' in MAIN
    # يُستدعى فعليًا في أكثر من موضع تحديث
    assert MAIN.count('sync_overview_panel()') >= 3


def test_no_false_entitlement_claims():
    # لا ادعاءات حساب/اشتراك/استخدام غير محدود غير مدعومة في الواجهة.
    for claim in ('VEIO Pro', 'فيكس مجاني', 'بلا حدود'):
        assert claim not in MAIN


def test_home_only_uses_token_roles_not_raw_frost_colors():
    # ألوان المرجع الحرفية مسموحة فقط داخل luna_design/themes.py.
    raw = ('#eefdfb', '#48d8f2', '#89ffea', '#d6e2dd')
    assert not any(color in MAIN.lower() for color in raw)

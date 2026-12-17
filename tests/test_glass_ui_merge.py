"""Regression coverage for the Violet Glass UI integration on the current VEIO shell.

These tests are deliberately Qt-free: the desktop app can still be checked in
headless CI without opening a Windows window or needing a display server.
"""
from __future__ import annotations

import ast
from pathlib import Path

from luna_design.themes import (
    DEFAULT_ACCENT, DEFAULT_THEME, LIGHT_THEMES,
    THEME_NAMES, build_theme,
)
from luna_design.tokens import COLOR_ROLES, contrast_ratio
from luna_design.qss import composer_qss, glass_extras_qss, rail_glass_qss, window_qss

BASE = Path(__file__).resolve().parents[1]
GLASS_THEMES = ("violet_glass", "sky_glass", "glass_light", "classic_glass")


def _source(path: str) -> str:
    return (BASE / path).read_text(encoding="utf-8")


def test_glass_themes_are_complete_and_keep_legacy_theme_choices():
    assert DEFAULT_THEME == "violet_glass"
    assert DEFAULT_ACCENT == "periwinkle"
    assert all(name in THEME_NAMES for name in GLASS_THEMES)
    # Retain the previous design variants as user-selectable rollback choices.
    assert all(name in THEME_NAMES for name in ("veio_night", "mono_dark", "mono_light", "dark", "light", "frost", "frost_dark"))
    for name in GLASS_THEMES:
        palette = build_theme(name)
        assert all(palette.get(role) for role in COLOR_ROLES), name
        assert all(palette.get(role) for role in ("bg", "surface", "surface_alt", "text", "text_secondary", "muted"))
        assert contrast_ratio(palette["on_accent"], palette["accent"]) >= 4.5, name


def test_glass_palette_text_remains_readable_on_elevated_surfaces():
    for name in GLASS_THEMES:
        palette = build_theme(name)
        for foreground in ("text", "text_secondary", "muted"):
            for background in ("bg", "surface", "surface_alt"):
                assert contrast_ratio(palette[foreground], palette[background]) >= 4.5, (
                    name, foreground, background,
                    contrast_ratio(palette[foreground], palette[background]),
                )
        is_light = contrast_ratio(palette["bg"], "#ffffff") < contrast_ratio(palette["bg"], "#000000")
        assert (name in LIGHT_THEMES) == is_light, name


def test_glass_styles_cover_the_shell_composer_rail_and_projects():
    for name in GLASS_THEMES:
        css = window_qss(name)
        for selector in ("#lunaStatus", "#composerPlus", "#composerMenu", "#topbarHolder",
                         "#projectCard", "#projectPanel", "#assistantMessageBubble"):
            assert selector in css, (name, selector)
        assert "border-radius: 26px" in composer_qss(False, name)
        assert "rgba(" in rail_glass_qss(name, None, 60, 50)
    assert "#dashboardRail" in rail_glass_qss("sky_glass", None, 30, 0)


def test_main_switches_to_glass_without_replacing_the_current_chat_or_projects_runtime():
    main = _source("main.py")
    assert "state['theme'] = 'violet_glass'" in main
    assert "theme_before_glass_ui" in main
    assert "topbar_holder" in main and "topbar.setFixedHeight(52)" in main
    assert "header.insertWidget(header.indexOf(model_chip) + 1, provider_selector)" in main
    assert "input_row.addWidget(provider_selector" not in main
    assert "plus_button.clicked.connect" in main
    assert "message_input.textChanged.connect(sync_composer_action)" in main
    assert "_plus_menu.reset()" in main
    assert "header_share.clicked.connect(_share_conversation)" in main
    assert "header_extensions.clicked.connect" in main and "header_settings.clicked.connect" in main
    assert "_rail_controller = RailController(" in main
    assert "settings_rail_opacity.valueChanged.connect" in main
    assert "register_shortcut(\n    window, 'Ctrl+B', _rail_controller.toggle, context=Qt.WindowShortcut" in main
    # Keep the better current implementations instead of downgrading to the ZIP's older pages.
    assert "chat = ChatTranscript()" in main
    assert "ProjectsWorkspacePage(" in main
    assert "luna_status.hint('searching')" in main
    assert "luna_status.hint('planning')" in main
    assert "luna_status.hint('executing')" in main


def test_language_aware_suggestions_are_stable_per_seed():
    kit = _source("lok_ui_kit.py")
    main = _source("main.py")
    assert "SUGGESTION_POOL" in kit and "def pick_suggestions(" in kit
    assert "'ar': [" in kit and "'en': [" in kit
    assert "def roll_suggestions():" in main
    assert "roll_suggestions()" in main
    assert "luna_status.set_rtl(direction == 'rtl')" in main


def test_new_ui_modules_are_syntax_valid_and_do_not_need_a_gui_at_import_time():
    paths = (
        "main.py", "lok_ui_kit.py", "modules/ui/glass_chat.py",
        "modules/ui/line_icons.py", "luna_design/blur.py",
        "luna_design/motion.py", "luna_design/qss.py", "luna_design/themes.py",
    )
    for path in paths:
        ast.parse(_source(path), filename=path)
    glass_chat = _source("modules/ui/glass_chat.py")
    assert "class LunaStatusPill" in glass_chat
    assert "class PlusMenu" in glass_chat
    assert "class AttachmentChips" in glass_chat
    assert "class RailController" in glass_chat


def test_first_run_migration_preserves_the_real_previous_default_and_offers_restore():
    main = _source("main.py")
    assert "PARTIAL_FEATURES.state.get('theme') or 'veio_night'" in main
    assert "theme_before_glass_ui" in main and "accent_before_glass_ui" in main
    assert "_RESOLVED_INITIAL_THEME = (" in main
    assert "UI.system_theme_name(app) if _INITIAL_THEME == 'system' else _INITIAL_THEME" in main
    assert "settings_restore_previous_theme_button = QPushButton('استعادة التصميم السابق')" in main
    assert "def restore_previous_glass_theme():" in main
    assert "apply_luna_theme(mode=previous_theme, accent=previous_accent)" in main


def test_legacy_veio_night_keeps_its_previous_non_glass_styles():
    legacy = window_qss("veio_night")
    assert "QPushButton#composerPlus" not in legacy
    assert "QLabel#lunaStatus" not in legacy
    assert "التصميم السابق — VEIO Night" in _source("luna_design/themes.py")


def test_light_mono_theme_is_not_given_a_dark_windows_glass_tint():
    main = _source("main.py")
    kit = _source("lok_ui_kit.py")
    assert "UI.theme_name() not in UI.LIGHT_THEMES" in main
    assert "LIGHT_THEMES = frozenset(_design.LIGHT_THEMES)" in kit


def test_english_suggestions_send_english_prompts_and_arabic_reminder_is_well_formed():
    from lok_ui_kit import SUGGESTION_POOL

    assert all(
        not any(chr(0x0600) <= char <= chr(0x06FF) for char in prompt)
        for _label, prompt in SUGGESTION_POOL["en"]
    )
    arabic_prompts = [prompt for _label, prompt in SUGGESTION_POOL["ar"]]
    assert "ذكّرني أراجع مهامي الساعة 8" in arabic_prompts
    assert "اذكر أرجع المهام الساعة 8" not in arabic_prompts


def test_rail_hover_disable_closes_overlay_and_glass_sliders_refresh_it():
    glass = _source("modules/ui/glass_chat.py")
    assert "if not enabled and (self._hover_open or self._floating):" in glass
    assert "self._float_close()" in glass
    assert "def _refresh_backdrop(self)" in glass
    assert glass.count("self._refresh_backdrop()") >= 2
    assert "self._backdrop.deleteLater()" in glass



def test_topbar_model_selector_uses_the_existing_model_catalog_and_router():
    main = _source("main.py")
    assert "from modules.ui.veio_apps_center import MODEL_CATALOG, open_apps_center" in main
    assert "model_chip = QToolButton()" in main
    assert "model_menu = QMenu(model_chip)" in main
    assert "def populate_model_selector():" in main
    assert "for _item in entries:" in main
    assert "select_chat_provider(p, m, e, k, r or None)" in main
    assert "def refresh_model_selector():" in main
    assert "populate_model_selector()" in main


def test_settings_routes_follow_the_actual_nested_tab_order():
    main = _source("main.py")
    assert "settings_manage_tabs.addTab(settings_manage_apps_page, 'التطبيقات وSkills')" in main
    assert "settings_manage_tabs.addTab(settings_manage_integrations_page, 'التكاملات وMCP')" in main
    assert "settings_manage_tabs.addTab(agent_page, 'الوكلاء')" in main
    assert "settings_manage_tabs.addTab(memory_page, 'الذاكرة')" in main
    route_start = main.index("def open_settings_section(")
    route_end = main.index("def open_settings_feature_group(", route_start)
    route = main[route_start:route_end]
    assert "elif normalized_section in ('plugins', 'apps', 'models', 'skills'):" in route
    assert "settings_manage_tabs.setCurrentIndex(1)" in route
    assert "findChild(QTabWidget, 'appsCenterTabs')" in route
    assert "_apps_tab_index = 2 if normalized_section in ('plugins', 'skills')" in route
    assert "else 1 if normalized_section == 'models' else 0" in route
    assert "elif normalized_section == 'integrations':\n        settings_manage_tabs.setCurrentIndex(2)" in route
    assert "elif normalized_section == 'agents':\n        settings_manage_tabs.setCurrentIndex(4)" in route
    assert "elif normalized_section == 'memory':\n        settings_manage_tabs.setCurrentIndex(5)" in route
    assert "pages.removeWidget(agent_page)" in main


def test_layout_direction_reaches_search_composer_menus_and_projects():
    main = _source("main.py")
    assert "for _widget_name in ('search_field', 'chat_search', 'message_input')" in main
    assert "for _menu_name in ('hamburger_menu', 'nav_more_menu', 'provider_menu', 'model_menu')" in main
    assert "rtl=lambda: _active_layout_direction() == 'rtl'" in main
    assert "chat_search.setLayoutDirection(Qt.RightToLeft if _active_layout_direction() == 'rtl' else Qt.LeftToRight)" in main
    assert "message_input.setLayoutDirection(Qt.RightToLeft if _active_layout_direction() == 'rtl' else Qt.LeftToRight)" in main



def test_apps_center_exposes_apps_models_and_skills_tabs_to_navigation():
    apps = _source("modules/ui/veio_apps_center.py")
    assert 'tabs.setObjectName("appsCenterTabs")' in apps
    assert 'tabs.addTab(apps_page, "التطبيقات")' in apps
    assert 'tabs.addTab(models_page, "نماذج الذكاء")' in apps
    assert 'tabs.addTab(skills_page, "Skills وPlugins")' in apps


def test_extension_shortcut_opens_the_skills_and_plugins_subtab():
    main = _source("main.py")
    assert "header_extensions.clicked.connect(lambda: open_settings_section('plugins'))" in main
    route_start = main.index("def open_settings_section(")
    route_end = main.index("def open_settings_feature_group(", route_start)
    route = main[route_start:route_end]
    assert "_apps_tab_index = 2 if normalized_section in ('plugins', 'skills')" in route



def test_topbar_model_picker_includes_registered_models_without_saving_secrets():
    main = _source("main.py")
    group_one = _source("modules/core/features/loky_group1.py")
    assert "for _record in GROUP_ONE.list_models():" in main
    assert "'registered_model_id': str(_record.get('id') or '')" in main
    assert "select_chat_provider(p, m, e, k, r or None)" in main
    assert "endpoint=endpoint or None" in main
    assert "api_key_env=api_key_env or None" in main
    assert "_selection['registered_model_id'] = _registered_model_id" in main
    assert "clear_active_model()" in main
    assert "if not isinstance(saved_selection, dict):" in main
    assert "_matches_current_router = bool(" in main
    assert "or _matches_current_router" in main
    assert "def clear_active_model(self)" in group_one
    assert "normalize_provider(" in group_one
    assert "from modules.core.providers.provider_registry import (" in group_one
    assert "    PROVIDER_LABELS," in group_one
    assert "    normalize_provider," in group_one
    restore_start = main.index("_saved_registered_model_id =")
    restore_end = main.index("MODEL = MODEL_ROUTER.model", restore_start)
    restore = main[restore_start:restore_end]
    assert "registered_model_id" in restore
    assert "(_saved_registered_model or {}).get('endpoint')" in restore
    assert "(_saved_registered_model or {}).get('api_key_env')" in restore



def test_registered_model_manager_updates_and_deletion_keep_the_topbar_picker_consistent():
    main = _source("main.py")
    start = main.index("    def add_model():")
    end = main.index("    # 2 — compound task runner", start)
    manager = main[start:end]
    assert "GROUP_ONE.add_model(" in manager
    assert "populate_model_selector()" in manager
    assert "selected_id == str(item.get('id') or '')" in manager
    assert "was_active = bool(item.get('active')) or selected_id" in manager
    assert "GROUP_ONE.remove_model(item['id'])" in manager
    assert "select_chat_provider(str(item.get('provider') or MODEL_ROUTER.provider))" in manager
    assert "def activate_selected_model():" in manager
    assert "select_chat_provider(" in manager
    assert "registered_model_id" in main


def test_selecting_a_catalog_model_clears_the_custom_active_record():
    main = _source("main.py")
    start = main.index("def select_chat_provider(")
    end = main.index("def refresh_model_selector(", start)
    selector = main[start:end]
    assert "GROUP_ONE.clear_active_model()" in selector
    assert "registered_model_id" in selector
    assert "endpoint=endpoint or None" in selector
    assert "api_key_env=api_key_env or None" in selector
    assert "WEB.llm = web_llm if _luna_model_is_ready('research') else None" in selector
    assert "refresh_system_prompt()" in selector



def test_glass_chat_controls_apply_accessibility_contracts():
    source = _source("modules/ui/glass_chat.py")
    assert "from .accessibility import AccessibilityContract, apply_accessibility_contract" in source
    assert 'name="حالة LUNA: " + labels[state]' in source
    assert 'role="menu_item"' in source
    assert 'name=f"إزالة المرفق: {name[:140]}"' in source
    assert '"الانتقال إلى صفحة " + str(label)' in source

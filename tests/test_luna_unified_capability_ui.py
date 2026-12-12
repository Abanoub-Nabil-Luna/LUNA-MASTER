from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAIN = (ROOT / "main.py").read_text(encoding="utf-8")
# أدوات الوكيل مستخرجة إلى modules/services/agent_tools.py (المرحلة الثالثة)؛
# مصدرها الحرفي يُلحق هنا حتى تبقى اختبارات العقد على نفس النص.
MAIN = MAIN + '\n' + (ROOT / 'modules' / 'services' / 'agent_tools.py').read_text(encoding='utf-8')
# دفعة 24: وحدات الواجهة المستخرجة؛ مصدرها الحرفي يُلحق هنا حتى تبقى اختبارات العقد على نفس النص.
for _extracted_ui in ("study_menu", "feature_centers", "integrations_center", "semantic_memory_page"):
    MAIN = MAIN + '\n' + (ROOT / 'modules' / 'ui' / (_extracted_ui + '.py')).read_text(encoding='utf-8')


def test_vision_files_and_study_are_not_stack_pages():
    for legacy_page in ("vision_page", "study_page", "files_page", "voice_page"):
        assert f"pages.addWidget({legacy_page})" not in MAIN
        assert f"pages.setCurrentWidget({legacy_page})" not in MAIN

    assert "vision_nav_button.hide()" in MAIN or "vision_nav_button," in MAIN
    assert "study_nav_button," in MAIN
    assert "files_nav_button," in MAIN


def test_voice_controls_are_available_from_settings_not_hamburger_submenu():
    assert "settings_tabs.addTab(settings_audio_tab, 'الصوت')" in MAIN
    assert "hamburger_menu.removeAction(voice_menu.menuAction())" in MAIN
    assert "audio_settings_action.triggered.connect" in MAIN


def test_improve_features_integrations_plugins_control_room_and_luna_are_grouped_in_settings():
    assert "settings_tabs.addTab(improvement_page, 'التطوير الذاتي')" in MAIN
    assert "settings_tabs.addTab(settings_management_tab, 'إدارة VEIO')" in MAIN
    for embedded in (
        "settings_manage_features_page = open_features_center(embedded=True)",
        "settings_manage_integrations_page = open_integrations_center(embedded=True)",
        "settings_manage_plugins_page = open_extensions_dialog(",
        "settings_manage_tabs.addTab(settings_manage_features_page, 'المهارات والميزات')",
        "settings_manage_tabs.addTab(settings_manage_integrations_page, 'التكاملات وMCP')",
        "settings_manage_tabs.addTab(settings_manage_plugins_page, 'الإضافات والمتجر')",
        "settings_manage_tabs.addTab(settings_manage_runtime_page, 'غرفة التحكم وLUNA')",
    ):
        assert embedded in MAIN
    assert "def open_integrations_center(embedded=False):" in MAIN
    assert "def open_features_center(embedded=False):" in MAIN
    assert "def open_extensions_dialog(parent, manager, plugin_runtime=None, authorize_plugin_execution=None, embedded=False):" in (ROOT / "modules" / "ui" / "veio_extensions_center.py").read_text(encoding="utf-8")
    assert "settings_manage_runtime_button.clicked.connect(open_control_room)" in MAIN
    assert "companion_controller.show_floating(hide_main=False)" in MAIN
    assert "settings_management_action.triggered.connect" in MAIN


def test_old_management_shortcuts_are_removed_from_hamburger_and_redirected_to_settings():
    assert "for _settings_only_action in (features_action, improvement_action, integrations_action, extensions_action):" in MAIN
    assert "hamburger_menu.removeAction(_settings_only_action)" in MAIN
    assert "settings_management_action.triggered.connect" in MAIN
    assert "features_action.triggered.connect(lambda checked=False: open_settings_section('features'))" in MAIN
    assert "improvement_action.triggered.connect(lambda checked=False: open_settings_section('improve'))" in MAIN
    assert "integrations_action.triggered.connect(lambda checked=False: open_settings_section('integrations'))" in MAIN
    assert "extensions_action.triggered.connect(lambda checked=False: open_settings_section('plugins'))" in MAIN


def test_file_search_and_study_sources_are_registered_as_luna_tools():
    assert "Tool(\n        'search_user_files'" in MAIN
    assert "Tool(\n        'ask_study_sources'" in MAIN
    assert "_search_user_files(query, _luna_file_search_roots(), limit=12)" in MAIN
    assert "STUDY_SUITE.ask_sources(question, limit=6)" in MAIN


def test_course_browser_tools_and_progress_resume_are_available_to_luna():
    for tool in (
        "browser_collect_lectures",
        "browser_scan_course",
        "browser_get_course_progress",
        "browser_mark_course_progress",
    ):
        assert f"'{tool}'" in MAIN
    assert "resume_url=resume_url" in MAIN
    assert "كملي فحص الكورس" in MAIN


def test_control_room_vision_shortcut_uses_luna_chat_not_a_hidden_legacy_page():
    assert "'vision': lambda: _control_room_open_page(chat_page)" in MAIN

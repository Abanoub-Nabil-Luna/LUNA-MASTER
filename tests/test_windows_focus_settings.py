from __future__ import annotations

import importlib.util
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MAIN = (ROOT / "main.py").read_text(encoding="utf-8")
# أدوات الوكيل مستخرجة إلى modules/services/agent_tools.py (المرحلة الثالثة)؛
# مصدرها الحرفي يُلحق هنا حتى تبقى اختبارات العقد على نفس النص.
MAIN = MAIN + '\n' + (ROOT / 'modules' / 'services' / 'agent_tools.py').read_text(encoding='utf-8')
# دفعة 24: وحدات الواجهة المستخرجة؛ مصدرها الحرفي يُلحق هنا حتى تبقى اختبارات العقد على نفس النص.
for _extracted_ui in ("study_menu", "feature_centers", "integrations_center", "semantic_memory_page"):
    MAIN = MAIN + '\n' + (ROOT / 'modules' / 'ui' / (_extracted_ui + '.py')).read_text(encoding='utf-8')


def _module_source(dotted: str) -> str:
    """مصدر الوحدة الحقيقي — يتبع الملف أينما نُقل داخل مجالات core."""
    spec = importlib.util.find_spec(dotted)
    if spec and spec.origin:
        return Path(spec.origin).read_text(encoding="utf-8")
    raise AssertionError(f"module not found: {dotted}")


WINDOWS = _module_source("agents.loky_windows_native")
FOCUS_UI = (ROOT / "modules" / "ui" / "veio_windows_focus_settings.py").read_text(encoding="utf-8")


def test_windows_control_tools_are_local_consent_and_confirmation_gated():
    for name in ("screen_activate_window", "screen_focus_control", "screen_window_action"):
        assert f"def {name}(args):" in MAIN
        assert f"Tool('{name}'" in MAIN
        registration = MAIN.split(f"Tool('{name}'", 1)[1].split("),", 1)[0]
        assert "always_confirm=True" in registration
        assert "risk='write'" in registration

    # The tool handlers share the same local-vision guard before reaching UIA.
    for function in ("screen_activate_window", "screen_focus_control", "screen_window_action"):
        block = MAIN.split(f"def {function}(args):", 1)[1].split("\n            tools.extend([", 1)[0]
        assert "_require_screen_local()" in block


def test_window_native_actions_use_the_central_permission_gate_and_safe_allowlist():
    assert "def activate_window(self)" in WINDOWS
    assert "def focus_element(self, steps: list)" in WINDOWS
    assert "def set_window_state(self, action: str)" in WINDOWS
    assert "_require_gate('app_control'" in WINDOWS
    assert "methods = {'minimize': 'minimize', 'maximize': 'maximize', 'restore': 'restore'}" in WINDOWS
    assert "عنوان النافذة غير فريد" in WINDOWS
    assert "العنوان يطابق أكثر من نافذة" in WINDOWS


def test_windows_settings_page_reuses_consent_and_checks_runtime_privacy_and_skill():
    assert "settings_actions_layout.removeWidget(settings_screen_local_toggle)" in MAIN
    assert "settings_windows_page = build_windows_settings_tab(" in MAIN
    assert "settings_tabs.addTab(settings_windows_page, 'Windows')" in MAIN
    assert "CAPABILITIES.enabled('screen_understanding')" in MAIN
    assert "screen_local_view_enabled" in MAIN
    assert "privacy_ok" in MAIN
    assert "not LOK.emergency_stopped" in MAIN
    assert "settings_tabs.addTab(settings_windows_page, 'Windows')" in MAIN


def test_veio_focus_page_and_commands_are_connected_to_persisted_focus_sessions():
    assert "settings_focus_page = build_focus_settings_tab(" in MAIN
    assert "settings_tabs.addTab(settings_focus_page, 'التركيز')" in MAIN
    assert "'windows': 4, 'focus': 5" in MAIN
    assert "def start_focus_session(minutes=25, allow_reminders=False):" in MAIN
    assert "def stop_focus_session():" in MAIN
    assert "FOCUS.is_active(state, now)" in MAIN
    assert "focus_start_match = re.match" in MAIN
    assert "stop_focus_session()" in MAIN
    assert "ابدأ|شغل|فعل|فعّل" in MAIN


def test_pomodoro_also_starts_and_stops_the_focus_notification_policy():
    timer_block = MAIN.split("def show_study_focus_timer(minutes=25):", 1)[1].split("\n\nSTUDY_MENU_ANCHOR", 1)[0]
    assert "start_focus_session(max(1, (remaining + 59) // 60))" in timer_block
    assert "stop_focus_session()" in timer_block
    assert "dialog.finished.connect(lambda _result: stop_focus_session())" in timer_block


def test_focus_ui_refreshes_window_consent_and_focus_state():
    assert "screen_consent_toggle.toggled.connect" in FOCUS_UI
    assert "status_timer.timeout.connect(refresh_status)" in FOCUS_UI
    assert "refresh_timer.timeout.connect(refresh)" in FOCUS_UI
    assert "allow_reminders" in FOCUS_UI
    assert "open_windows_focus_settings()" in FOCUS_UI
    assert "Priority only" in FOCUS_UI and "Alarms only" in FOCUS_UI

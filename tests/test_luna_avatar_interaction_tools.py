from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MAIN = (ROOT / "main.py").read_text(encoding="utf-8")
# أدوات الوكيل مستخرجة إلى modules/services/agent_tools.py (المرحلة الثالثة)؛
# مصدرها الحرفي يُلحق هنا حتى تبقى اختبارات العقد على نفس النص.
MAIN = MAIN + '\n' + (ROOT / 'modules' / 'services' / 'agent_tools.py').read_text(encoding='utf-8')
HOST = (ROOT / "modules" / "core" / "ui_support" / "luna_avatar_host.py").read_text(encoding="utf-8")
DISPLAY = (ROOT / "modules" / "core" / "core_vision" / "luna_avatar_display.py").read_text(encoding="utf-8")


def test_luna_avatar_gesture_tool_uses_the_existing_shared_gesture_catalog():
    assert '"luna_avatar_gesture"' in MAIN
    assert 'getattr(ev_avatar, "available_gestures", ())' in MAIN
    assert "ev_avatar.play_gesture(gesture)" in MAIN
    assert 'risk="read"' in MAIN
    assert "if not allowed:" in MAIN
    assert "المتاح: " in MAIN
    assert 'if self._active_renderer == "vrm":' in DISPLAY


def test_virtual_prop_tool_is_opt_in_and_requires_a_central_one_use_approval():
    start = MAIN.index('if bool(PARTIAL_FEATURES.state.get("virtual_props_enabled", False)):')
    block = MAIN[start:MAIN.index("def manage_luna_side_notification", start)]
    assert "_require_agent_tool_permission(" in block
    assert '"app_control"' in block
    assert 'permission="app_control"' in block
    assert "always_confirm=True" in block
    for prop in ("phone", "tablet", "cup", "stylus", "laser", "card"):
        assert f'"{prop}"' in block
    for action in ("show", "transfer", "clear"):
        assert f'"{action}"' in block
    assert "ev_avatar.transfer_virtual_prop(target)" in block
    assert "ev_avatar.get_virtual_prop_status()" in block
    assert "LOK.emergency_stopped" in block


def test_avatar_capability_tool_reports_the_active_renderer_and_available_features():
    assert '"luna_avatar_capabilities"' in MAIN
    block = MAIN[MAIN.index("def inspect_luna_avatar_interactions"):MAIN.index('tools.append(Tool(\n        "luna_avatar_capabilities"')]
    for field in (
        '"renderer"', '"manual_gestures"', '"virtual_props_enabled"',
        '"virtual_props_ready"', '"side_notifications_supported"', '"virtual_prop_ids"',
    ):
        assert field in block
    assert "list(ev_avatar.available_gestures)" in block
    assert "ev_avatar.get_virtual_prop_status()" in block
    assert 'risk="read"' in MAIN


def test_avatar_notification_tool_is_local_bounded_and_clearable():
    start = MAIN.index("def manage_luna_side_notification")
    block = MAIN[start:MAIN.index("return tools", start)]
    assert "ev_avatar.notify_side_panel(title, body, tone, ttl_ms)" in block
    assert "ev_avatar.clear_side_notifications()" in block
    assert 'risk="read"' in block
    assert "[:48]" in block and "[:180]" in block


def test_renderer_switch_clears_hidden_virtual_extensions():
    assert "def _clear_active_visual_extensions(self)" in HOST
    assert "self._clear_active_visual_extensions()" in HOST
    assert "clearVirtualProp();" in HOST
    assert "clearSideNotifications();" in HOST
    assert "def transfer_virtual_prop(" in HOST
    assert "def notify_side_panel(" in HOST
    assert "def get_virtual_prop_status(" in DISPLAY
    assert "def available_gestures(" in DISPLAY

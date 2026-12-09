from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules" / "core"))

from loky_windows_uia import LUNAWindowsUIInspector, WindowsUIAError  # noqa: E402


class FakeRect:
    left = 10
    top = 20
    right = 210
    bottom = 60


class FakeInfo:
    def __init__(self, *, name, control_type, automation_id="", class_name=""):
        self.name = name
        self.control_type = control_type
        self.automation_id = automation_id
        self.class_name = class_name
        self.process_id = 1234


class FakeControl:
    def __init__(self, info):
        self.element_info = info
        self.invoked = False

    def rectangle(self):
        return FakeRect()

    def is_enabled(self):
        return True


class FakeWindow(FakeControl):
    def __init__(self, title, controls=None):
        super().__init__(FakeInfo(name=title, control_type="Window", class_name="TestWindow"))
        self._title = title
        self._controls = list(controls or [])

    def window_text(self):
        return self._title

    def descendants(self):
        return self._controls

    def exists(self, timeout=0):
        return True


class FakeDesktop:
    def __init__(self, windows):
        self._windows = windows
        self.window_calls = []

    def windows(self, visible_only=True):
        return self._windows

    def window(self, **kwargs):
        self.window_calls.append(kwargs)
        title = kwargs.get("title")
        return next((w for w in self._windows if w.window_text() == title), FakeWindow(title or ""))


@pytest.fixture
def ui():
    controls = [
        FakeControl(FakeInfo(
            name="Save", control_type="Button", automation_id="saveButton",
            class_name="Button",
        )),
        FakeControl(FakeInfo(
            name="customer@example.com", control_type="Edit",
            automation_id="emailInput", class_name="Edit",
        )),
        FakeControl(FakeInfo(
            name="My private document text", control_type="Text",
            automation_id="contentText", class_name="Text",
        )),
        FakeControl(FakeInfo(
            name="Password", control_type="Button", automation_id="passwordButton",
        )),
    ]
    window = FakeWindow("LUNA Settings", controls)
    desktop = FakeDesktop([window])
    approvals = []
    inspector = LUNAWindowsUIInspector(
        authorize=lambda tool_name, description: approvals.append((tool_name, description)),
        desktop_factory=lambda: desktop,
    )
    return inspector, desktop, approvals, controls


def test_list_windows_requires_privacy_approval_and_returns_metadata_only(ui):
    inspector, _desktop, approvals, _controls = ui
    result = json.loads(inspector.list_windows())
    assert result["count"] == 1
    assert result["windows"][0]["title"] == "LUNA Settings"
    assert result["windows"][0]["process_id"] == 1234
    assert approvals[0][0] == "windows_ui_list"


def test_inspect_window_omits_edit_and_text_values_and_never_invokes_controls(ui):
    inspector, desktop, approvals, controls = ui
    result = json.loads(inspector.inspect_window("LUNA Settings"))
    assert result["window"]["title"] == "LUNA Settings"
    assert result["controls_count"] == 4
    assert result["controls"][0]["name"] == "Save"
    assert result["controls"][0]["automation_id"] == "saveButton"
    assert result["controls"][1]["name"] == ""
    assert result["controls"][2]["name"] == ""
    assert result["controls"][3]["name"] == "[redacted sensitive label]"
    serialized = json.dumps(result)
    assert "customer@example.com" not in serialized
    assert "My private document text" not in serialized
    assert approvals[0][0] == "windows_ui_inspect"
    assert desktop.window_calls == [{"title": "LUNA Settings", "visible_only": True}]
    assert all(not control.invoked for control in controls)


def test_authorization_denial_happens_before_desktop_access():
    calls = []
    inspector = LUNAWindowsUIInspector(
        authorize=lambda *_: (_ for _ in ()).throw(PermissionError("denied")),
        desktop_factory=lambda: calls.append("desktop"),
    )
    with pytest.raises(PermissionError):
        inspector.list_windows()
    assert calls == []


def test_inspection_requires_exact_unique_title(ui):
    inspector, _desktop, _approvals, _controls = ui
    assert "لم أجد نافذة ظاهرة" in inspector.inspect_window("Other Window")

    # Two visible windows with the same title must be disambiguated, not guessed.
    inspector._desktop_factory = lambda: FakeDesktop([
        FakeWindow("Duplicate"), FakeWindow("Duplicate")
    ])
    result = json.loads(inspector.inspect_window("Duplicate"))
    assert result["error"] == "ambiguous_title"
    assert len(result["matches"]) == 2


def test_input_validation_limits_window_title(ui):
    inspector, _desktop, _approvals, _controls = ui
    with pytest.raises(WindowsUIAError):
        inspector.inspect_window("")
    with pytest.raises(WindowsUIAError):
        inspector.inspect_window("x" * 181)


def test_tools_are_local_only_and_require_privacy_read(ui):
    inspector, _desktop, _approvals, _controls = ui
    specs = {item["name"]: item for item in inspector.tool_specs()}
    assert set(specs) == {
        "windows_ui_list",
        "windows_ui_inspect",
        "windows_ui_focus",
    }
    assert all(item["permission"] == "privacy_read" for item in specs.values())
    assert all(item["always_confirm"] is True for item in specs.values())
    assert all(item["local_only"] is True for item in specs.values())


def test_authorization_description_is_passed_unchanged_for_exact_gate_binding():
    seen = []
    inspector = LUNAWindowsUIInspector(
        authorize=lambda name, description: seen.append((name, description)),
        desktop_factory=lambda: FakeDesktop([]),
    )
    inspector._approve("windows_ui_list", "Read visible windows only.")
    assert seen == [("windows_ui_list", "Read visible windows only.")]



def test_focus_control_uses_only_safe_bounds_and_moves_luna_gaze(ui):
    inspector, desktop, approvals, controls = ui
    focused = []
    inspector.set_avatar_focus_callback(
        lambda x, y, duration: focused.append((x, y, duration)) or True
    )

    result = inspector.focus_control("LUNA Settings", 1)
    assert "وجّهت نظر LUNA" in result
    assert focused == [(110, 40, 1100)]
    assert approvals[-1][0] == "windows_ui_focus"
    assert desktop.window_calls[-1] == {
        "title": "LUNA Settings",
        "visible_only": True,
    }
    assert all(not control.invoked for control in controls)
    assert "screenshot" in approvals[-1][1].lower()


def test_focus_control_refuses_text_fields_and_sensitive_controls(ui):
    inspector, _desktop, approvals, _controls = ui
    focused = []
    inspector.set_avatar_focus_callback(
        lambda x, y, duration: focused.append((x, y, duration)) or True
    )

    private_field = inspector.focus_control("LUNA Settings", 2)
    sensitive = inspector.focus_control("LUNA Settings", 4)

    assert "حقل" in private_field
    assert "حساسة" in sensitive
    assert focused == []
    assert [name for name, _ in approvals] == [
        "windows_ui_focus",
        "windows_ui_focus",
    ]


def test_focus_control_requires_unique_window_and_existing_control(ui):
    inspector, _desktop, _approvals, _controls = ui
    focused = []
    inspector.set_avatar_focus_callback(
        lambda x, y, duration: focused.append((x, y, duration)) or True
    )

    inspector._desktop_factory = lambda: FakeDesktop([
        FakeWindow("Duplicate"), FakeWindow("Duplicate")
    ])
    ambiguous = inspector.focus_control("Duplicate", 1)
    assert json.loads(ambiguous)["error"] == "ambiguous_title"

    inspector._desktop_factory = lambda: FakeDesktop([FakeWindow("LUNA Settings", [])])
    missing = inspector.focus_control("LUNA Settings", 1)
    assert "لم يعد موجودًا" in missing
    assert focused == []


def test_focus_control_fails_closed_without_avatar_callback(ui):
    inspector, _desktop, _approvals, _controls = ui
    result = inspector.focus_control("LUNA Settings", 1)
    assert "جسر نظر LUNA غير متصل" in result


def test_focus_tool_is_local_confirmed_and_uses_privacy_read(ui):
    inspector, _desktop, _approvals, _controls = ui
    specs = {item["name"]: item for item in inspector.tool_specs()}
    assert set(specs) == {
        "windows_ui_list",
        "windows_ui_inspect",
        "windows_ui_focus",
    }
    focus = specs["windows_ui_focus"]
    assert focus["permission"] == "privacy_read"
    assert focus["always_confirm"] is True
    assert focus["local_only"] is True
    assert set(focus["params"]) == {"title", "control_id", "duration_ms"}

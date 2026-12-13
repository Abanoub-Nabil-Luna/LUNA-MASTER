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

    def children(self):
        return []


class FakeWindow(FakeControl):
    def __init__(self, title, controls=None):
        super().__init__(FakeInfo(name=title, control_type="Window", class_name="TestWindow"))
        self._title = title
        self._controls = list(controls or [])

    def window_text(self):
        return self._title

    def children(self):
        return self._controls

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
    assert result["controls"][3]["name"] == "[نص حساس محجوب]"
    serialized = json.dumps(result)
    assert "customer@example.com" not in serialized
    assert "My private document text" not in serialized
    assert approvals[0][0] == "windows_ui_inspect"
    assert desktop.window_calls == []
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
    assert set(specs) == {"windows_ui_list", "windows_ui_inspect"}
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

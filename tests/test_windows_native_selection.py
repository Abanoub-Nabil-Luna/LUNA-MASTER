from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "modules" / "core"
sys.path.insert(0, str(CORE))
sys.path.insert(0, str(CORE / "agents"))

import luna_gate  # noqa: E402
import loky_windows_native as W  # noqa: E402


class FakeTextRange:
    def __init__(self, text):
        self.text = text
        self.max_chars = None

    def GetText(self, max_chars):
        self.max_chars = max_chars
        return self.text[:max_chars]


class FakeTextRangeArray:
    def __init__(self, text):
        self.range = FakeTextRange(text)

    def GetElement(self, index):
        if index != 0 or not self.range.text:
            raise IndexError("no selected text")
        return self.range


class FakeTextPattern:
    def __init__(self, text, before_read=None):
        self.text = text
        self.before_read = before_read
        self.range_array = FakeTextRangeArray(text)

    def GetSelection(self):
        if self.before_read:
            self.before_read()
        return self.range_array


class FakeFocusedNode:
    def __init__(self, text="selected words", control_type="Document", name="Document body"):
        self.element_info = SimpleNamespace(
            control_type=control_type,
            name=name,
            automation_id="focusedDocument",
            class_name="DocumentHost",
        )
        self._text = text
        self._is_password = False
        self.iface_text = FakeTextPattern(text)
        self.read_full_value = False

    def has_keyboard_focus(self):
        return True

    def is_visible(self):
        return True

    def is_password(self):
        return self._is_password

    def children(self):
        return []

    def get_value(self):
        self.read_full_value = True
        raise AssertionError("full control values must not be read")


class FakeWindow:
    def __init__(self, children):
        self._children = children

    def has_keyboard_focus(self):
        return False

    def children(self):
        return self._children


def _control(window):
    control = W.WindowsNativeControl.__new__(W.WindowsNativeControl)
    control._title = "Test document"
    control._window = lambda: window
    return control


def test_read_selection_uses_text_pattern_and_privacy_gate_before_content(monkeypatch):
    approvals = []
    node = FakeFocusedNode("Only the highlighted sentence")

    def require_permission(permission, description, origin="agent"):
        approvals.append((permission, description, origin))

    def ensure_gate_was_called():
        assert approvals, "TextPattern.GetSelection ran before privacy_read approval"

    node.iface_text = FakeTextPattern(node._text, before_read=ensure_gate_was_called)
    monkeypatch.setattr(luna_gate, "require", require_permission)

    result = json.loads(_control(FakeWindow([node])).read_focused_selection())

    assert approvals and approvals[0][0] == "privacy_read"
    assert approvals[0][2] == "agent"
    assert result["selected_text"] == "Only the highlighted sentence"
    assert result["source_is_untrusted"] is True
    assert result["clipboard_used"] is False
    assert node.read_full_value is False
    assert node.iface_text.range_array.range.max_chars == 4001


def test_read_selection_redacts_secret_like_selected_text(monkeypatch):
    secret = "api_key=sk-abcdefghijklmnop123456"
    monkeypatch.setattr(luna_gate, "require", lambda *args, **kwargs: None)
    node = FakeFocusedNode(secret)

    result = json.loads(_control(FakeWindow([node])).read_focused_selection())

    assert result["selected_text"] == "[نص حساس محجوب]"
    assert secret not in json.dumps(result, ensure_ascii=False)
    assert node.read_full_value is False


def test_read_selection_refuses_sensitive_control_before_gate(monkeypatch):
    approvals = []
    node = FakeFocusedNode("secret", name="Password field")
    monkeypatch.setattr(
        luna_gate,
        "require",
        lambda *args, **kwargs: approvals.append(args),
    )

    with pytest.raises(W.WindowsNativeError, match="حقل حساس"):
        _control(FakeWindow([node])).read_focused_selection()

    assert approvals == []


def test_read_selection_requires_one_focused_control(monkeypatch):
    approvals = []
    node = FakeFocusedNode()
    node.has_keyboard_focus = lambda: False
    monkeypatch.setattr(
        luna_gate,
        "require",
        lambda *args, **kwargs: approvals.append(args),
    )

    with pytest.raises(W.WindowsNativeError, match="عنصر نص واحد"):
        _control(FakeWindow([node])).read_focused_selection()

    assert approvals == []


def test_read_selection_does_not_fall_back_to_clipboard_when_text_pattern_missing(monkeypatch):
    monkeypatch.setattr(luna_gate, "require", lambda *args, **kwargs: None)
    node = FakeFocusedNode()
    node.iface_text = None

    with pytest.raises(W.WindowsNativeError, match="لم أستخدم الحافظة"):
        _control(FakeWindow([node])).read_focused_selection()

    assert node.read_full_value is False


def test_read_selection_only_accepts_text_controls(monkeypatch):
    monkeypatch.setattr(luna_gate, "require", lambda *args, **kwargs: pytest.fail("gate must not run"))
    node = FakeFocusedNode(control_type="Button")

    with pytest.raises(W.WindowsNativeError, match="ليس عنصر نص"):
        _control(FakeWindow([node])).read_focused_selection()


def test_screen_read_selection_is_registered_as_explicit_privacy_read_tool():
    source = (ROOT / "modules" / "services" / "agent_tools.py").read_text(encoding="utf-8")
    native = (ROOT / "modules" / "core" / "agents" / "loky_windows_native.py").read_text(encoding="utf-8")

    assert "def screen_read_selection(args):" in source
    assert "Tool('screen_read_selection'" in source
    assert "always_confirm=True" in source[source.index("Tool('screen_read_selection'"):]
    assert "read_focused_selection" in source
    assert "privacy_read" in native
    assert "GetSelection()" in native
    assert "clipboard_used" in native

# -*- coding: utf-8 -*-
"""Tests for the bounded VEIO Windows UIA tree adapter."""
from __future__ import annotations

import pytest

from modules.core.agents.veio_windows_tree import WindowsAccessibilityTree, WindowsTreeError


class FakeControl:
    def __init__(self, name, control_type, children=None, *, password=False, automation_id=""):
        self._children = list(children or [])
        self.element_info = type("Info", (), {
            "name": name, "control_type": control_type, "process_id": 42,
            "automation_id": automation_id, "class_name": "FakeControl",
            "is_password": password,
        })()
        self._name = name
        self._bounds = type("Rect", (), {"left": 1, "top": 2, "right": 101, "bottom": 42})()

    def children(self):
        return self._children

    def window_text(self):
        return self._name

    def rectangle(self):
        return self._bounds

    def is_enabled(self):
        return True

    def is_visible(self):
        return True

    def get_value(self):
        raise AssertionError("UIA tree adapter must never read element values")


class FakeDesktop:
    def __init__(self, windows):
        self._windows = windows

    def windows(self, visible_only=True):
        return self._windows


def make_adapter(windows, authorizations=None):
    seen = authorizations if authorizations is not None else []
    return WindowsAccessibilityTree(
        authorize=lambda permission, description: seen.append((permission, description)),
        desktop_factory=lambda: FakeDesktop(windows),
    )


def test_capture_requires_authorization_before_snapshot():
    button = FakeControl("Save", "Button")
    window = FakeControl("Editor", "Window", [button])
    seen = []
    tree = WindowsAccessibilityTree(
        authorize=lambda permission, description: seen.append(permission),
        desktop_factory=lambda: FakeDesktop([window]),
    )
    snapshot = tree.capture_window("Editor")
    assert seen == ["windows_ui_inspect"]
    assert snapshot["tree"]["children"][0]["name"] == "Save"


def test_edit_document_and_text_controls_never_expose_content():
    edit = FakeControl("private message body", "Edit")
    document = FakeControl("private document contents", "Document")
    text = FakeControl("one-time token abc123", "Text")
    window = FakeControl("Editor", "Window", [edit, document, text])
    snapshot = make_adapter([window]).capture_window("Editor")
    rendered = str(snapshot)
    assert "private message body" not in rendered
    assert "private document contents" not in rendered
    assert "one-time token abc123" not in rendered


def test_password_controls_are_redacted():
    field = FakeControl("account-password", "Edit", password=True)
    window = FakeControl("Login", "Window", [field])
    snapshot = make_adapter([window]).capture_window("Login")
    assert snapshot["tree"]["children"][0]["name"] == "[حقل كلمة مرور محجوب]"
    assert snapshot["tree"]["children"][0]["is_password"] is True


def test_capture_is_bounded_and_reports_truncation():
    children = [FakeControl(f"Button {index}", "Button") for index in range(8)]
    window = FakeControl("Editor", "Window", children)
    snapshot = make_adapter([window]).capture_window("Editor", max_nodes=3, max_children=8)
    assert snapshot["nodes_captured"] == 3
    assert snapshot["truncated"] is True
    assert len(snapshot["tree"]["children"]) == 2


def test_capture_rejects_ambiguous_window_titles():
    window_a = FakeControl("Duplicate", "Window")
    window_b = FakeControl("Duplicate", "Window")
    with pytest.raises(WindowsTreeError, match="غير فريد"):
        make_adapter([window_a, window_b]).capture_window("Duplicate")


def test_find_targets_uses_safe_metadata():
    button = FakeControl("Save document", "Button", automation_id="saveButton")
    window = FakeControl("Editor", "Window", [button])
    snapshot = make_adapter([window]).capture_window("Editor")
    matches = WindowsAccessibilityTree.find_targets(snapshot, "save")
    assert len(matches) == 1
    assert matches[0]["path"] == "0/0"
    assert matches[0]["automation_id"] == "saveButton"


def test_invalid_or_empty_target_queries_return_no_matches():
    snapshot = {"tree": {"children": []}}
    assert WindowsAccessibilityTree.find_targets(snapshot, "") == []
    assert WindowsAccessibilityTree.find_targets(snapshot, "x" * 121) == []


def test_existing_windows_inspector_uses_the_bounded_tree_adapter():
    import json
    from modules.core.agents.loky_windows_uia import LUNAWindowsUIInspector

    button = FakeControl("Save", "Button", automation_id="saveButton")
    window = FakeControl("Editor", "Window", [button])
    seen = []
    inspector = LUNAWindowsUIInspector(
        authorize=lambda permission, description: seen.append(permission),
        desktop_factory=lambda: FakeDesktop([window]),
    )
    result = json.loads(inspector.inspect_window("Editor"))
    assert seen == ["windows_ui_inspect"]
    assert result["controls_count"] == 1
    assert result["controls"][0]["name"] == "Save"
    assert "tree" not in result

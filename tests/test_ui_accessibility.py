"""Headless regression coverage for the VEIO desktop accessibility layer."""
from __future__ import annotations

import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

from modules.ui.accessibility import (
    AccessibilityContract,
    AccessibilityError,
    AccessibilityIssue,
    apply_accessibility_contract,
    apply_fallback_accessibility,
    apply_label_buddy_accessibility,
    infer_accessible_name,
    audit_widget_tree,
    normalize_shortcut,
    summarize_issues,
    validate_contract,
    widget_metadata,
    register_shortcut,
    shortcut_snapshot,
    unregister_shortcut,
)


class FakeMeta:
    def __init__(self, name, parent=None):
        self._name = name
        self._parent = parent

    def className(self):
        return self._name

    def superClass(self):
        return self._parent


class FakeGeometry:
    def __init__(self, width=40, height=40):
        self._width = width
        self._height = height

    def width(self):
        return self._width

    def height(self):
        return self._height


class FakeWidget:
    def __init__(self, name="", width=40, height=40, children=None):
        self._name = name
        self._width = width
        self._height = height
        self._children = list(children or [])
        self.values = {}
        self._meta = FakeMeta(type(self).__name__, FakeMeta("QWidget"))

    def metaObject(self):
        return self._meta

    def children(self):
        return list(self._children)

    def objectName(self):
        return self._name

    def accessibleName(self):
        return self.values.get("name", "")

    def accessibleDescription(self):
        return self.values.get("description", "")

    def toolTip(self):
        return self.values.get("tooltip", "")

    def statusTip(self):
        return self.values.get("status", "")

    def isVisible(self):
        return True

    def isEnabled(self):
        return True

    def geometry(self):
        return FakeGeometry(self._width, self._height)

    def setAccessibleName(self, value):
        self.values["name"] = value

    def setAccessibleDescription(self, value):
        self.values["description"] = value

    def setToolTip(self, value):
        self.values["tooltip"] = value

    def setStatusTip(self, value):
        self.values["status"] = value

    def setFocusPolicy(self, value):
        self.values["focus"] = value

    def setMinimumSize(self, width, height):
        self.values["minimum"] = (width, height)


class QPushButton(FakeWidget):
    pass


class QLineEdit(FakeWidget):
    pass


class QLabel(FakeWidget):
    pass


def test_contract_normalizes_and_validates_user_facing_metadata():
    contract = AccessibilityContract(
        name="  Send message  ",
        description="Send the current message",
        tooltip="Send",
        shortcut="Ctrl+Return",
        tags=("chat", "chat", "composer"),
    )
    assert contract.name == "Send message"
    assert contract.tags == ("chat", "composer")
    assert validate_contract({"name": "Open", "role": "navigation"}).role == "navigation"


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"name": ""},
        {"name": "x" * 161},
        {"name": "Open", "unknown": True},
        {"name": "Open", "minimum_width": -1},
        {"name": "Open", "role": "Invalid Role"},
        {"name": "Open", "tags": ["x" * 41]},
    ],
)
def test_invalid_contracts_fail_closed(payload):
    with pytest.raises(AccessibilityError):
        validate_contract(payload)


def test_apply_contract_sets_metadata_without_changing_visible_text():
    widget = QPushButton("send", width=20, height=20)
    contract = AccessibilityContract(
        name="Send message",
        description="Sends the current message",
        tooltip="Send",
        status_tip="Send the current message",
        minimum_width=44,
        minimum_height=44,
    )
    assert apply_accessibility_contract(widget, contract) is widget
    assert widget.values["name"] == "Send message"
    assert widget.values["description"] == "Sends the current message"
    assert widget.values["tooltip"] == "Send"
    assert widget.values["status"] == "Send the current message"
    assert widget.values["minimum"] == (44, 44)
    assert "focus" in widget.values


def test_widget_metadata_never_reads_visible_text_or_editor_values():
    widget = QLineEdit("emailInput")
    widget.secret_text = "private@example.com"
    widget.values["name"] = "Email address"
    data = widget_metadata(widget)
    assert data["accessible_name"] == "Email address"
    assert "secret_text" not in data
    assert "private@example.com" not in repr(data)


def test_audit_walks_nested_widgets_and_flags_missing_name_help_and_small_target():
    button = QPushButton("iconAction", width=20, height=24)
    editor = QLineEdit("searchField", width=220, height=36)
    editor.values["name"] = "Search"
    editor.values["tooltip"] = "Search conversations"
    label = QLabel("decorativeLabel")
    root = FakeWidget("root", children=[FakeWidget("container", children=[button, editor, label])])
    issues = audit_widget_tree(root)
    codes = [issue.code for issue in issues]
    assert codes.count("missing_accessible_name") == 1
    assert codes.count("missing_help_text") == 1
    assert codes.count("small_target") == 1
    assert all(issue.widget != "decorativeLabel" for issue in issues)


def test_audit_rejects_invalid_target_threshold_and_handles_missing_root():
    assert audit_widget_tree(None)[0].code == "missing_root"
    with pytest.raises(AccessibilityError):
        audit_widget_tree(FakeWidget(), minimum_target=201)


def test_issue_summary_is_stable_and_json_ready():
    issues = [
        AccessibilityIssue("missing_name", "warning", "saveButton", "No name"),
        AccessibilityIssue("missing_help", "info", "searchField", "No help"),
    ]
    report = summarize_issues(issues)
    assert report["schema_version"] == 1
    assert report["issue_count"] == 2
    assert report["counts_by_severity"] == {"info": 1, "warning": 1}
    assert report["issues"][0]["code"] == "missing_name"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (" Ctrl + K ", "Ctrl + K"),
        ("Alt+Shift+P", "Alt+Shift+P"),
        ("Ctrl+Return", "Ctrl+Return"),
    ],
)
def test_shortcut_normalization_preserves_platform_key_tokens(raw, expected):
    assert normalize_shortcut(raw) == expected


@pytest.mark.parametrize("raw", ["", "  ", "x" * 65, "Ctrl+\nK"])
def test_invalid_shortcuts_are_rejected(raw):
    with pytest.raises(AccessibilityError):
        normalize_shortcut(raw)



def test_projects_workspace_applies_accessible_names_to_primary_actions_and_fields():
    source = (ROOT / "modules" / "ui" / "projects_workspace_page.py").read_text(encoding="utf-8")
    assert "from .accessibility import AccessibilityContract, apply_accessibility_contract" in source
    for expected in (
        "name=\"البحث في المشاريع\"",
        "name=\"مشروع جديد\"",
        "name=\"العودة إلى المشاريع\"",
        "name=\"حذف المشروع\"",
        "name=\"حفظ تعديلات المشروع\"",
        "name=\"ملفات المشروع\"",
        "name=\"روابط المشروع\"",
        "name=\"تعليمات المشروع\"",
        "name=\"رسالة التحقق من بيانات المشروع\"",
    ):
        assert expected in source



def test_main_uses_one_shortcut_registry_for_global_window_actions():
    source = (ROOT / "main.py").read_text(encoding="utf-8")
    assert "from modules.ui.accessibility import register_shortcut" in source
    assert "window, 'Ctrl+B', _rail_controller.toggle" in source
    assert "window, 'Ctrl+Shift+H', open_control_room" in source
    assert "window, key, callback, context=Qt.WindowShortcut" in source
    assert "QShortcut(QKeySequence(key), window)" not in source



def test_shortcut_registry_rejects_duplicates_and_supports_safe_replacement(monkeypatch):
    class FakeSignal:
        def __init__(self):
            self.callbacks = []

        def connect(self, callback):
            self.callbacks.append(callback)

    class FakeShortcut:
        def __init__(self, sequence, owner):
            self.sequence = sequence.value
            self.owner = owner
            self.activated = FakeSignal()
            self.enabled = True
            self.deleted = False

        def setContext(self, context):
            self.context = context

        def setEnabled(self, value):
            self.enabled = bool(value)

        def deleteLater(self):
            self.deleted = True

    class FakeKeySequence:
        def __init__(self, value):
            self.value = value

    core = types.ModuleType("PySide6.QtCore")
    core.Qt = types.SimpleNamespace(ShortcutContext=types.SimpleNamespace(WindowShortcut="window"))
    gui = types.ModuleType("PySide6.QtGui")
    gui.QKeySequence = FakeKeySequence
    gui.QShortcut = FakeShortcut
    package = types.ModuleType("PySide6")
    package.__path__ = []
    monkeypatch.setitem(sys.modules, "PySide6", package)
    monkeypatch.setitem(sys.modules, "PySide6.QtCore", core)
    monkeypatch.setitem(sys.modules, "PySide6.QtGui", gui)

    owner = FakeWidget("mainWindow")
    first_callback = lambda: "first"
    second_callback = lambda: "second"
    first = register_shortcut(owner, "Ctrl+K", first_callback)
    assert first.shortcut.activated.callbacks == [first_callback]
    with pytest.raises(AccessibilityError, match="already registered"):
        register_shortcut(owner, "Ctrl+K", second_callback)
    second = register_shortcut(owner, "Ctrl+K", second_callback, replace=True)
    assert first.shortcut.enabled is False and first.shortcut.deleted is True
    assert second.shortcut.activated.callbacks == [second_callback]
    assert shortcut_snapshot(owner) == [{"sequence": "Ctrl+K", "callback": "<lambda>"}]
    assert unregister_shortcut(owner, "Ctrl+K") is True
    assert second.shortcut.enabled is False and second.shortcut.deleted is True
    assert unregister_shortcut(owner, "Ctrl+K") is False



def test_fallback_name_prefers_visible_text_then_tooltip_then_object_name():
    button = QPushButton("sendButton")
    button.text = lambda: "إرسال الرسالة"
    button.toolTip = lambda: "إرسال"
    assert infer_accessible_name(button) == "إرسال الرسالة"
    del button.text
    assert infer_accessible_name(button) == "إرسال"
    del button.toolTip
    assert infer_accessible_name(button) == "send Button"
    assert infer_accessible_name(FakeWidget("button")) == ""


def test_fallback_accessibility_never_overwrites_explicit_names():
    explicit = FakeWidget("saveButton")
    explicit.values["name"] = "حفظ التغييرات"
    assert apply_fallback_accessibility(explicit) is False
    assert explicit.accessibleName() == "حفظ التغييرات"

    fallback = FakeWidget("searchField")
    fallback.placeholderText = lambda: "ابحث هنا"
    fallback.toolTip = lambda: "البحث في المحادثات"
    assert apply_fallback_accessibility(fallback) is True
    assert fallback.accessibleName() == "ابحث هنا"
    assert fallback.accessibleDescription() == "البحث في المحادثات"


def test_main_installs_dynamic_accessibility_labeler_before_showing_window():
    source = (ROOT / "main.py").read_text(encoding="utf-8")
    assert "from modules.ui.accessibility import install_accessibility_autolabeler" in source
    assert "from modules.ui.accessibility import register_shortcut" in source
    assert "_accessibility_labeler = install_accessibility_autolabeler(window)" in source



def test_fallback_never_uses_private_text_entered_in_line_edits():
    editor = QLineEdit("emailField")
    editor.text = lambda: "private@example.com"
    editor.placeholderText = lambda: "البريد الإلكتروني"
    assert infer_accessible_name(editor) == "البريد الإلكتروني"
    assert "private@example.com" not in infer_accessible_name(editor)



def test_form_label_buddy_supplies_field_accessible_name_without_reading_value():
    field = QLineEdit("emailInput")
    field.text = lambda: "private@example.com"
    label = QLabel("emailLabel")
    label.text = lambda: "البريد الإلكتروني"
    label.buddy = lambda: field
    assert apply_label_buddy_accessibility(label) is True
    assert field.accessibleName() == "البريد الإلكتروني"
    assert "private@example.com" not in field.accessibleName()


def test_form_label_buddy_does_not_overwrite_explicit_field_name():
    field = QLineEdit("emailInput")
    field.values["name"] = "عنوان البريد"
    label = QLabel("emailLabel")
    label.text = lambda: "البريد الإلكتروني"
    label.buddy = lambda: field
    assert apply_label_buddy_accessibility(label) is False
    assert field.accessibleName() == "عنوان البريد"

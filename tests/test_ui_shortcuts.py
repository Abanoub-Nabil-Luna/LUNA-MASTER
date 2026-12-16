"""Offscreen tests for keyboard shortcut management and settings."""
from __future__ import annotations

import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import QApplication, QWidget

from modules.ui.shortcuts import (
    ShortcutCaptureDialog, ShortcutConflictError, ShortcutProfile,
    ShortcutProfiles, ShortcutRegistry, ShortcutScope, ShortcutSettingsWidget,
    ShortcutSpec,
)


@pytest.fixture(scope="module")
def app():
    instance = QApplication.instance() or QApplication([])
    yield instance


def spec(key, sequence, callback=None, **kwargs):
    return ShortcutSpec(
        key, kwargs.pop("title", key), sequence,
        callback or (lambda: None),
        default_sequence=kwargs.pop("default_sequence", sequence),
        **kwargs,
    )


def test_shortcut_spec_normalizes_sequence_and_scope():
    item = spec("chat.new", " Ctrl + N ", scope=ShortcutScope.WINDOW)
    assert item.sequence == "Ctrl + N"
    assert item.default_sequence == "Ctrl + N"
    assert item.scope is ShortcutScope.WINDOW
    with pytest.raises(ValueError):
        ShortcutSpec("", "New chat", "Ctrl+N", lambda: None)


def test_registry_registers_and_activates_a_window_shortcut(app):
    owner = QWidget()
    registry = ShortcutRegistry(owner)
    called, activated = [], []
    registry.activated.connect(activated.append)
    registry.register(spec("chat.new", "Ctrl+N", lambda: called.append(True)))
    binding = registry._bindings["chat.new"]
    assert binding.sequence == "Ctrl+N"
    registry._activate("chat.new")
    assert called == [True]
    assert activated == ["chat.new"]
    registry.close()


def test_registry_rejects_duplicate_ids_and_shortcut_sequences(app):
    registry = ShortcutRegistry(QWidget())
    registry.register(spec("chat.new", "Ctrl+N"))
    with pytest.raises(ValueError):
        registry.register(spec("chat.new", "Ctrl+Shift+N"))
    with pytest.raises(ShortcutConflictError):
        registry.register(spec("projects.new", "Ctrl+N"))
    assert len(registry.list()) == 1
    registry.close()


def test_registry_rebind_detects_conflicts_without_losing_old_binding(app):
    registry = ShortcutRegistry(QWidget())
    registry.register_many((spec("chat.new", "Ctrl+N"), spec("projects.new", "Ctrl+Shift+N")))
    with pytest.raises(ShortcutConflictError):
        registry.rebind("projects.new", "Ctrl+N")
    assert registry.get("projects.new").sequence == "Ctrl+Shift+N"
    assert "projects.new" in registry._bindings
    registry.close()


def test_registry_can_disable_enable_suspend_and_resume(app):
    registry = ShortcutRegistry(QWidget())
    registry.register(spec("chat.new", "Ctrl+N"))
    registry.set_enabled("chat.new", False)
    assert "chat.new" not in registry._bindings
    registry.set_enabled("chat.new", True)
    assert "chat.new" in registry._bindings
    registry.suspend()
    assert registry.snapshot()["suspended"] is True
    assert not registry._bindings
    registry.resume()
    assert "chat.new" in registry._bindings
    registry.close()


def test_registry_reset_restores_defaults_and_close_removes_all(app):
    registry = ShortcutRegistry(QWidget())
    registry.register(spec("chat.new", "Ctrl+Shift+N", default_sequence="Ctrl+N"))
    registry.rebind("chat.new", "Ctrl+Alt+N")
    registry.reset("chat.new")
    assert registry.get("chat.new").sequence == "Ctrl+N"
    registry.close()
    assert registry.list() == []
    assert registry.snapshot()["shortcuts"] == []


def test_registry_snapshot_never_exposes_callbacks(app):
    registry = ShortcutRegistry(QWidget())
    registry.register(spec("chat.new", "Ctrl+N"))
    snapshot = registry.snapshot()
    assert snapshot["shortcuts"][0]["active"] is True
    assert "callback" not in snapshot["shortcuts"][0]
    registry.close()


def test_registry_batch_registration_is_atomic_for_duplicate_sequences(app):
    registry = ShortcutRegistry(QWidget())
    with pytest.raises(ShortcutConflictError):
        registry.register_many((spec("one", "Ctrl+1"), spec("two", "Ctrl+1")))
    assert registry.list() == []
    registry.close()


def test_profiles_apply_validated_shortcut_layouts(app):
    registry = ShortcutRegistry(QWidget())
    registry.register_many((
        spec("chat.new", "Ctrl+N"),
        spec("projects.new", "Ctrl+Shift+N"),
    ))
    profiles = ShortcutProfiles()
    profiles.register(ShortcutProfile(
        "compact", "Compact", {"chat.new": "Alt+N", "projects.new": "Alt+Shift+N"},
    ))
    profiles.apply(registry, "compact")
    assert registry.get("chat.new").sequence == "Alt+N"
    assert registry.get("projects.new").sequence == "Alt+Shift+N"
    with pytest.raises(KeyError):
        profiles.register(ShortcutProfile("bad", "Bad", {"missing": "Ctrl+M"}))
        profiles.apply(registry, "bad")
    registry.close()


def test_profile_conflicts_are_rejected_before_registry_changes(app):
    registry = ShortcutRegistry(QWidget())
    registry.register_many((spec("one", "Ctrl+1"), spec("two", "Ctrl+2")))
    profiles = ShortcutProfiles()
    profiles.register(ShortcutProfile("conflict", "Conflict", {"one": "Ctrl+X", "two": "Ctrl+X"}))
    with pytest.raises(ShortcutConflictError):
        profiles.apply(registry, "conflict")
    assert registry.get("one").sequence == "Ctrl+1"
    registry.close()


def test_capture_dialog_emits_valid_portable_sequence(app):
    dialog = ShortcutCaptureDialog("تخصيص اختصار")
    captured = []
    dialog.sequence_accepted.connect(captured.append)
    dialog.editor.setKeySequence(QKeySequence("Ctrl+Alt+K"))
    dialog._accept_sequence()
    assert captured == ["Ctrl+Alt+K"]


def test_capture_dialog_rejects_empty_sequence(app):
    dialog = ShortcutCaptureDialog("تخصيص اختصار")
    dialog._accept_sequence()
    assert dialog.error_label.text()


def test_settings_widget_builds_searchable_rows_and_rebinds(app):
    registry = ShortcutRegistry(QWidget())
    registry.register_many((
        spec("chat.new", "Ctrl+N", title="محادثة جديدة", category="Chat"),
        spec("projects.open", "Ctrl+P", title="فتح المشاريع", category="Projects"),
    ))
    widget = ShortcutSettingsWidget(registry)
    assert set(widget.rows) == {"chat.new", "projects.open"}
    widget.search.setText("محادثة")
    widget.search.flush()
    assert set(widget.rows) == {"chat.new"}
    widget._rebind("chat.new", "Alt+N")
    assert registry.get("chat.new").sequence == "Alt+N"
    widget._reset("chat.new")
    assert registry.get("chat.new").sequence == "Ctrl+N"
    registry.close()


def test_settings_widget_reports_conflict_and_restores_editor(app):
    registry = ShortcutRegistry(QWidget())
    registry.register_many((spec("one", "Ctrl+1"), spec("two", "Ctrl+2")))
    widget = ShortcutSettingsWidget(registry)
    errors = []
    widget.error.connect(errors.append)
    widget._rebind("two", "Ctrl+1")
    assert errors
    assert registry.get("two").sequence == "Ctrl+2"
    assert widget.rows["two"].sequence_editor.keySequence().toString() == "Ctrl+2"
    registry.close()

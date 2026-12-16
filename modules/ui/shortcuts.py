"""Shortcut profiles, conflict checks and editable keyboard shortcut settings."""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from enum import Enum
import re
from types import MappingProxyType
from typing import Any, Callable, Iterable, Mapping

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import (
    QCheckBox, QDialog, QDialogButtonBox, QFrame, QHBoxLayout, QLabel,
    QPushButton, QKeySequenceEdit, QVBoxLayout,
    QWidget,
)

from .accessibility import (
    AccessibilityContract, AccessibilityError, apply_accessibility_contract,
    normalize_shortcut, register_shortcut, unregister_shortcut,
)
from .controls import SearchField, StatusBadge


class ShortcutError(RuntimeError):
    """Base error for shortcut registration and profile operations."""


class ShortcutConflictError(ShortcutError):
    """Raised when two enabled commands claim the same shortcut."""


class ShortcutScope(str, Enum):
    WINDOW = "window"
    APPLICATION = "application"
    WIDGET = "widget"


def _normalize_sequence(value: str) -> str:
    raw = normalize_shortcut(value) if str(value or "").strip() else ""
    return re.sub(r"\\s*\\+\\s*", "+", raw)


@dataclass(frozen=True, slots=True)
class ShortcutSpec:
    shortcut_id: str
    title: str
    sequence: str
    callback: Callable[[], Any] = field(compare=False, repr=False)
    description: str = ""
    category: str = "عام"
    default_sequence: str = ""
    scope: ShortcutScope = ShortcutScope.WINDOW
    enabled: bool = True
    metadata: Mapping[str, Any] = field(default_factory=dict, compare=False)

    def __post_init__(self) -> None:
        key = str(self.shortcut_id or "").strip()
        if not key or len(key) > 120:
            raise ValueError("shortcut id must contain 1..120 characters")
        if not str(self.title or "").strip():
            raise ValueError("shortcut title is required")
        if not callable(self.callback):
            raise TypeError("shortcut callback must be callable")
        sequence = _normalize_sequence(self.sequence)
        default = _normalize_sequence(self.default_sequence) if self.default_sequence else sequence
        object.__setattr__(self, "shortcut_id", key)
        object.__setattr__(self, "title", str(self.title).strip())
        object.__setattr__(self, "sequence", sequence)
        object.__setattr__(self, "default_sequence", default)
        object.__setattr__(self, "scope", ShortcutScope(self.scope))
        object.__setattr__(self, "category", str(self.category or "عام").strip())
        object.__setattr__(self, "description", str(self.description or "").strip())
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata or {})))


@dataclass(frozen=True, slots=True)
class ShortcutConflict:
    sequence: str
    first_id: str
    second_id: str
    reason: str = "duplicate sequence"


@dataclass(frozen=True, slots=True)
class ShortcutProfile:
    profile_id: str
    title: str
    bindings: Mapping[str, str]
    description: str = ""

    def __post_init__(self) -> None:
        key = str(self.profile_id or "").strip()
        if not key:
            raise ValueError("profile id is required")
        normalized = {
            str(action): _normalize_sequence(sequence)
            for action, sequence in dict(self.bindings or {}).items()
            if str(sequence or "").strip()
        }
        object.__setattr__(self, "profile_id", key)
        object.__setattr__(self, "title", str(self.title or key).strip())
        object.__setattr__(self, "bindings", MappingProxyType(normalized))


class ShortcutRegistry(QObject):
    """Owns shortcut registrations for one window and detects collisions."""

    changed = Signal(int)
    activated = Signal(str)
    conflict_detected = Signal(object)
    registration_failed = Signal(str, str)

    def __init__(self, owner: QWidget, parent=None) -> None:
        super().__init__(parent or owner)
        if owner is None:
            raise ValueError("shortcut owner is required")
        self.owner = owner
        self._specs: dict[str, ShortcutSpec] = {}
        self._bindings: dict[str, Any] = {}
        self._suspended = False
        self._revision = 0

    @property
    def revision(self) -> int:
        return self._revision

    def register(self, spec: ShortcutSpec, *, replace_existing: bool = False) -> ShortcutSpec:
        if not isinstance(spec, ShortcutSpec):
            raise TypeError("register expects ShortcutSpec")
        if spec.shortcut_id in self._specs and not replace_existing:
            raise ValueError("shortcut id already registered")
        candidate = dict(self._specs)
        candidate[spec.shortcut_id] = spec
        conflicts = self.find_conflicts(candidate.values())
        if conflicts:
            self.conflict_detected.emit(conflicts[0])
            raise ShortcutConflictError(conflicts[0].sequence)
        previous = self._specs.get(spec.shortcut_id)
        if previous is not None:
            self._uninstall(spec.shortcut_id, previous.sequence)
        self._specs[spec.shortcut_id] = spec
        try:
            if spec.enabled and spec.sequence and not self._suspended:
                self._install(spec)
        except Exception:
            self._specs.pop(spec.shortcut_id, None)
            if previous is not None:
                self._specs[spec.shortcut_id] = previous
                if previous.enabled and previous.sequence and not self._suspended:
                    self._install(previous)
            raise
        self._changed()
        return spec

    def register_many(self, specs: Iterable[ShortcutSpec]) -> tuple[ShortcutSpec, ...]:
        batch = tuple(specs)
        ids = [item.shortcut_id for item in batch]
        if len(ids) != len(set(ids)) or set(ids).intersection(self._specs):
            raise ValueError("duplicate shortcut IDs")
        conflicts = self.find_conflicts((*self._specs.values(), *batch))
        if conflicts:
            self.conflict_detected.emit(conflicts[0])
            raise ShortcutConflictError(conflicts[0].sequence)
        installed: list[str] = []
        try:
            for item in batch:
                self._specs[item.shortcut_id] = item
                if item.enabled and item.sequence and not self._suspended:
                    self._install(item)
                    installed.append(item.shortcut_id)
        except Exception:
            for key in installed:
                current = self._specs.pop(key, None)
                if current:
                    self._uninstall(key, current.sequence)
            for item in batch:
                self._specs.pop(item.shortcut_id, None)
            raise
        if batch:
            self._changed()
        return batch

    def get(self, shortcut_id: str) -> ShortcutSpec:
        try:
            return self._specs[str(shortcut_id)]
        except KeyError as error:
            raise KeyError(f"unknown shortcut: {shortcut_id}") from error

    def list(self, query: str = "") -> list[ShortcutSpec]:
        needle = str(query or "").casefold().strip()
        items = list(self._specs.values())
        if needle:
            items = [
                item for item in items
                if needle in " ".join((
                    item.shortcut_id, item.title, item.description,
                    item.category, item.sequence,
                )).casefold()
            ]
        return sorted(items, key=lambda item: (item.category.casefold(), item.title.casefold()))

    def rebind(self, shortcut_id: str, sequence: str) -> ShortcutSpec:
        current = self.get(shortcut_id)
        normalized = _normalize_sequence(sequence)
        updated = replace(current, sequence=normalized)
        candidate = dict(self._specs)
        candidate[current.shortcut_id] = updated
        conflicts = self.find_conflicts(candidate.values())
        if conflicts:
            self.conflict_detected.emit(conflicts[0])
            raise ShortcutConflictError(conflicts[0].sequence)
        self._uninstall(current.shortcut_id, current.sequence)
        self._specs[current.shortcut_id] = updated
        try:
            if updated.enabled and updated.sequence and not self._suspended:
                self._install(updated)
        except Exception:
            self._specs[current.shortcut_id] = current
            if current.enabled and current.sequence and not self._suspended:
                self._install(current)
            raise
        self._changed()
        return updated

    def set_enabled(self, shortcut_id: str, enabled: bool) -> ShortcutSpec:
        current = self.get(shortcut_id)
        updated = replace(current, enabled=bool(enabled))
        self._uninstall(current.shortcut_id, current.sequence)
        self._specs[current.shortcut_id] = updated
        try:
            if updated.enabled and updated.sequence and not self._suspended:
                self._install(updated)
        except Exception:
            self._specs[current.shortcut_id] = current
            if current.enabled and current.sequence and not self._suspended:
                self._install(current)
            raise
        self._changed()
        return updated

    def reset(self, shortcut_id: str) -> ShortcutSpec:
        current = self.get(shortcut_id)
        return self.rebind(shortcut_id, current.default_sequence)

    def reset_all(self) -> int:
        defaults = {
            key: replace(item, sequence=item.default_sequence)
            for key, item in self._specs.items()
        }
        conflicts = self.find_conflicts(defaults.values())
        if conflicts:
            raise ShortcutConflictError(conflicts[0].sequence)
        self.apply(defaults)
        return len(defaults)

    def apply(self, mapping: Mapping[str, ShortcutSpec]) -> None:
        candidate = dict(mapping)
        if any(key != item.shortcut_id for key, item in candidate.items()):
            raise ValueError("shortcut mapping keys must match shortcut IDs")
        conflicts = self.find_conflicts(candidate.values())
        if conflicts:
            raise ShortcutConflictError(conflicts[0].sequence)
        old = dict(self._specs)
        for key, item in old.items():
            self._uninstall(key, item.sequence)
        self._specs = candidate
        installed: list[str] = []
        try:
            if not self._suspended:
                for item in candidate.values():
                    if item.enabled and item.sequence:
                        self._install(item)
                        installed.append(item.shortcut_id)
        except Exception:
            for key, item in candidate.items():
                self._uninstall(key, item.sequence)
            self._specs = old
            for item in old.values():
                if item.enabled and item.sequence and not self._suspended:
                    self._install(item)
            raise
        self._changed()

    def suspend(self) -> None:
        if self._suspended:
            return
        self._suspended = True
        for item in self._specs.values():
            self._uninstall(item.shortcut_id, item.sequence)
        self._changed()

    def resume(self) -> None:
        if not self._suspended:
            return
        self._suspended = False
        installed: list[ShortcutSpec] = []
        try:
            for item in self._specs.values():
                if item.enabled and item.sequence:
                    self._install(item)
                    installed.append(item)
        except Exception:
            for item in installed:
                self._uninstall(item.shortcut_id, item.sequence)
            self._suspended = True
            raise
        self._changed()

    def remove(self, shortcut_id: str) -> bool:
        key = str(shortcut_id)
        current = self._specs.pop(key, None)
        if current is None:
            return False
        self._uninstall(key, current.sequence)
        self._changed()
        return True

    def find_conflicts(self, specs: Iterable[ShortcutSpec] | None = None) -> list[ShortcutConflict]:
        items = tuple(specs if specs is not None else self._specs.values())
        by_sequence: dict[str, list[ShortcutSpec]] = {}
        for item in items:
            if item.enabled and item.sequence:
                by_sequence.setdefault(item.sequence.casefold(), []).append(item)
        conflicts = []
        for group in by_sequence.values():
            for index, first in enumerate(group):
                for second in group[index + 1:]:
                    conflicts.append(ShortcutConflict(
                        first.sequence, first.shortcut_id, second.shortcut_id,
                    ))
        return conflicts

    def snapshot(self) -> dict[str, Any]:
        return {
            "revision": self._revision,
            "suspended": self._suspended,
            "shortcuts": [
                {
                    "shortcut_id": item.shortcut_id,
                    "title": item.title,
                    "description": item.description,
                    "category": item.category,
                    "sequence": item.sequence,
                    "default_sequence": item.default_sequence,
                    "enabled": item.enabled,
                    "scope": item.scope.value,
                    "active": item.shortcut_id in self._bindings,
                }
                for item in self.list()
            ],
        }

    def close(self) -> None:
        for item in tuple(self._specs.values()):
            self._uninstall(item.shortcut_id, item.sequence)
        self._specs.clear()
        self._changed()

    def _install(self, spec: ShortcutSpec) -> None:
        context = {
            ShortcutScope.WINDOW: Qt.ShortcutContext.WindowShortcut,
            ShortcutScope.APPLICATION: Qt.ShortcutContext.ApplicationShortcut,
            ShortcutScope.WIDGET: Qt.ShortcutContext.WidgetShortcut,
        }[spec.scope]
        callback = lambda key=spec.shortcut_id: self._activate(key)
        try:
            binding = register_shortcut(
                self.owner, spec.sequence, callback,
                context=context, replace=False,
            )
        except AccessibilityError as error:
            self.registration_failed.emit(spec.shortcut_id, str(error))
            raise ShortcutError(str(error)) from error
        self._bindings[spec.shortcut_id] = binding

    def _uninstall(self, shortcut_id: str, sequence: str) -> None:
        self._bindings.pop(str(shortcut_id), None)
        if sequence:
            try:
                unregister_shortcut(self.owner, sequence)
            except AccessibilityError:
                pass

    def _activate(self, shortcut_id: str) -> None:
        item = self._specs.get(str(shortcut_id))
        if item is None or not item.enabled or self._suspended:
            return
        self.activated.emit(item.shortcut_id)
        try:
            item.callback()
        except Exception as error:
            self.registration_failed.emit(item.shortcut_id, type(error).__name__ + ": " + str(error))

    def _changed(self) -> None:
        self._revision += 1
        self.changed.emit(self._revision)


class ShortcutProfiles:
    """Named shortcut layouts with validation before registry mutation."""

    def __init__(self) -> None:
        self._profiles: dict[str, ShortcutProfile] = {}

    def register(self, profile: ShortcutProfile, *, replace_existing: bool = False) -> None:
        if profile.profile_id in self._profiles and not replace_existing:
            raise ValueError("shortcut profile already exists")
        self._profiles[profile.profile_id] = profile

    def get(self, profile_id: str) -> ShortcutProfile:
        try:
            return self._profiles[str(profile_id)]
        except KeyError as error:
            raise KeyError(f"unknown shortcut profile: {profile_id}") from error

    def list(self) -> tuple[ShortcutProfile, ...]:
        return tuple(sorted(self._profiles.values(), key=lambda item: item.title.casefold()))

    def apply(self, registry: ShortcutRegistry, profile_id: str) -> None:
        profile = self.get(profile_id)
        candidate = dict(registry._specs)
        unknown = set(profile.bindings).difference(candidate)
        if unknown:
            raise KeyError("profile contains unknown shortcuts: " + ", ".join(sorted(unknown)))
        for key, sequence in profile.bindings.items():
            candidate[key] = replace(candidate[key], sequence=sequence)
        registry.apply(candidate)

    def snapshot(self) -> list[dict[str, Any]]:
        return [
            {
                "profile_id": item.profile_id,
                "title": item.title,
                "description": item.description,
                "bindings": dict(item.bindings),
            }
            for item in self.list()
        ]


class ShortcutCaptureDialog(QDialog):
    """Small key-sequence capture dialog with empty-sequence validation."""

    sequence_accepted = Signal(str)

    def __init__(self, title: str, current: str = "", parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("veioShortcutCapture")
        self.setWindowTitle(str(title))
        self.editor = QKeySequenceEdit(QKeySequence(current), self)
        self.editor.setObjectName("veioShortcutSequenceEditor")
        self.error_label = QLabel("", self)
        self.error_label.setObjectName("veioShortcutCaptureError")
        self.buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            parent=self,
        )
        self.accept_button = self.buttons.button(QDialogButtonBox.StandardButton.Ok)
        self.buttons.accepted.connect(self._accept_sequence)
        self.buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("اضغط مجموعة المفاتيح المطلوبة", self))
        layout.addWidget(self.editor)
        layout.addWidget(self.error_label)
        layout.addWidget(self.buttons)
        apply_accessibility_contract(
            self.editor,
            AccessibilityContract(
                name="اختصار لوحة المفاتيح",
                description="اضغط المفاتيح التي تريد تخصيصها",
                role="input",
            ),
        )

    def sequence(self) -> str:
        return self.editor.keySequence().toString(QKeySequence.SequenceFormat.PortableText)

    def _accept_sequence(self) -> None:
        value = self.sequence()
        if not value:
            self.error_label.setText("يجب اختيار اختصار صالح.")
            return
        try:
            normalized = normalize_shortcut(value)
        except AccessibilityError as error:
            self.error_label.setText(str(error))
            return
        self.sequence_accepted.emit(normalized)
        self.accept()


class ShortcutRow(QFrame):
    """One editable row in the shortcut settings page."""

    changed = Signal(str, str)
    enabled_changed = Signal(str, bool)
    reset_requested = Signal(str)

    def __init__(self, spec: ShortcutSpec, parent=None) -> None:
        super().__init__(parent)
        self.spec = spec
        self.setObjectName("veioShortcutRow")
        self.title_label = QLabel(spec.title, self)
        self.title_label.setObjectName("veioShortcutTitle")
        self.description_label = QLabel(spec.description, self)
        self.description_label.setObjectName("veioShortcutDescription")
        self.description_label.setWordWrap(True)
        self.sequence_editor = QKeySequenceEdit(QKeySequence(spec.sequence), self)
        self.sequence_editor.setObjectName("veioShortcutEditor")
        self.enabled_toggle = QCheckBox("مفعّل", self)
        self.enabled_toggle.setChecked(spec.enabled)
        self.reset_button = QPushButton("استعادة", self)
        self.reset_button.setObjectName("veioShortcutReset")
        self.status = StatusBadge("افتراضي" if spec.sequence == spec.default_sequence else "مخصص", self)
        text = QVBoxLayout()
        text.setContentsMargins(0, 0, 0, 0)
        text.addWidget(self.title_label)
        text.addWidget(self.description_label)
        right = QVBoxLayout()
        right.addWidget(self.sequence_editor)
        right.addWidget(self.status)
        right_layout = QHBoxLayout()
        right_layout.addWidget(self.enabled_toggle)
        right_layout.addWidget(self.reset_button)
        right.addLayout(right)
        layout = QHBoxLayout(self)
        layout.addLayout(text, 1)
        layout.addLayout(right_layout)
        self.sequence_editor.keySequenceChanged.connect(self._sequence_changed)
        self.enabled_toggle.toggled.connect(
            lambda value: self.enabled_changed.emit(spec.shortcut_id, value)
        )
        self.reset_button.clicked.connect(lambda: self.reset_requested.emit(spec.shortcut_id))
        apply_accessibility_contract(
            self.sequence_editor,
            AccessibilityContract(
                name="اختصار " + spec.title,
                description=spec.description,
                role="input",
            ),
        )

    def set_spec(self, spec: ShortcutSpec) -> None:
        self.spec = spec
        self.sequence_editor.blockSignals(True)
        self.sequence_editor.setKeySequence(QKeySequence(spec.sequence))
        self.sequence_editor.blockSignals(False)
        self.enabled_toggle.blockSignals(True)
        self.enabled_toggle.setChecked(spec.enabled)
        self.enabled_toggle.blockSignals(False)
        self.status.set_status(
            "neutral" if spec.sequence == spec.default_sequence else "info",
            "افتراضي" if spec.sequence == spec.default_sequence else "مخصص",
        )

    def _sequence_changed(self, sequence: QKeySequence) -> None:
        value = sequence.toString(QKeySequence.SequenceFormat.PortableText)
        self.changed.emit(self.spec.shortcut_id, value)


class ShortcutSettingsWidget(QWidget):
    """Searchable shortcut settings surface connected to a registry."""

    error = Signal(str)
    changed = Signal()

    def __init__(self, registry: ShortcutRegistry, parent=None) -> None:
        super().__init__(parent)
        self.registry = registry
        self.setObjectName("veioShortcutSettings")
        self.search = SearchField(
            "ابحث عن اختصار أو أمر…", self, delay_ms=150,
            accessible_name="البحث في اختصارات لوحة المفاتيح",
        )
        self.search.query_changed.connect(lambda _query: self.refresh())
        self.rows: dict[str, ShortcutRow] = {}
        self.list_widget = QWidget(self)
        self.list_layout = QVBoxLayout(self.list_widget)
        self.list_layout.setContentsMargins(0, 0, 0, 0)
        self.list_layout.setSpacing(6)
        self.reset_all_button = QPushButton("استعادة كل الاختصارات", self)
        self.reset_all_button.clicked.connect(self._reset_all)
        layout = QVBoxLayout(self)
        layout.addWidget(self.search)
        layout.addWidget(self.reset_all_button)
        layout.addWidget(self.list_widget)
        self.refresh()

    def refresh(self) -> None:
        while self.list_layout.count():
            item = self.list_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        self.rows.clear()
        for spec in self.registry.list(self.search.text()):
            row = ShortcutRow(spec, self.list_widget)
            row.changed.connect(self._rebind)
            row.enabled_changed.connect(self._set_enabled)
            row.reset_requested.connect(self._reset)
            self.rows[spec.shortcut_id] = row
            self.list_layout.addWidget(row)
        self.list_layout.addStretch(1)

    def _rebind(self, key: str, sequence: str) -> None:
        try:
            self.registry.rebind(key, sequence)
            self.changed.emit()
        except Exception as error:
            self.error.emit(str(error))
            if key in self.rows:
                self.rows[key].set_spec(self.registry.get(key))

    def _set_enabled(self, key: str, enabled: bool) -> None:
        try:
            self.registry.set_enabled(key, enabled)
            self.changed.emit()
        except Exception as error:
            self.error.emit(str(error))

    def _reset(self, key: str) -> None:
        try:
            updated = self.registry.reset(key)
            self.rows[key].set_spec(updated)
            self.changed.emit()
        except Exception as error:
            self.error.emit(str(error))

    def _reset_all(self) -> None:
        try:
            self.registry.reset_all()
            self.refresh()
            self.changed.emit()
        except Exception as error:
            self.error.emit(str(error))


__all__ = [
    "ShortcutCaptureDialog", "ShortcutConflict", "ShortcutConflictError",
    "ShortcutError", "ShortcutProfile", "ShortcutProfiles", "ShortcutRegistry",
    "ShortcutRow", "ShortcutScope", "ShortcutSettingsWidget", "ShortcutSpec",
]

"""Typed settings model, optimistic drafts and searchable desktop settings UI."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from threading import RLock
from types import MappingProxyType
from typing import Any, Callable, Iterable, Mapping
from uuid import uuid4
from weakref import ref as weakref_ref

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDoubleSpinBox, QFrame, QHBoxLayout, QLabel,
    QLineEdit, QListWidget, QListWidgetItem, QPushButton, QScrollArea,
    QSlider, QSpinBox, QStackedWidget, QVBoxLayout, QWidget,
)

from .accessibility import AccessibilityContract, apply_accessibility_contract
from .controls import ActionButton, SearchField, StatusBadge


class SettingsError(RuntimeError):
    """Base settings failure."""


class SettingsConflictError(SettingsError):
    """A concurrent edit changed a setting modified by this draft."""


class SettingValidationError(SettingsError):
    """A setting value failed its declared validation rule."""


class SettingKind(str, Enum):
    BOOLEAN = "boolean"
    TEXT = "text"
    PASSWORD = "password"
    CHOICE = "choice"
    INTEGER = "integer"
    DECIMAL = "decimal"
    RANGE = "range"


@dataclass(frozen=True, slots=True)
class SettingCategory:
    category_id: str
    title: str
    description: str = ""
    icon: str = ""
    order: int = 100

    def __post_init__(self) -> None:
        key = str(self.category_id or "").strip()
        if not key or not str(self.title or "").strip():
            raise ValueError("setting category id and title are required")
        object.__setattr__(self, "category_id", key)
        object.__setattr__(self, "title", str(self.title).strip())


@dataclass(frozen=True, slots=True)
class SettingSpec:
    key: str
    title: str
    category: str
    kind: SettingKind
    default: Any
    description: str = ""
    placeholder: str = ""
    choices: tuple[tuple[Any, str], ...] = ()
    minimum: float = 0
    maximum: float = 100
    step: float = 1
    decimals: int = 2
    sensitive: bool = False
    restart_required: bool = False
    enabled: bool = True
    validator: Callable[[Any], str | None] | None = field(default=None, compare=False, repr=False)
    visible_when: Callable[[Mapping[str, Any]], bool] | None = field(default=None, compare=False, repr=False)
    enabled_when: Callable[[Mapping[str, Any]], bool] | None = field(default=None, compare=False, repr=False)
    sort_order: int = 100
    metadata: Mapping[str, Any] = field(default_factory=dict, compare=False)

    def __post_init__(self) -> None:
        key = str(self.key or "").strip()
        if not key or len(key) > 160 or any(ord(char) < 32 for char in key):
            raise ValueError("setting key must contain 1..160 printable characters")
        if not str(self.title or "").strip() or not str(self.category or "").strip():
            raise ValueError("setting title and category are required")
        kind = SettingKind(self.kind)
        choices = tuple((value, str(label)) for value, label in self.choices)
        if kind is SettingKind.CHOICE and not choices:
            raise ValueError(f"choice setting requires options: {key}")
        if len({value for value, _label in choices}) != len(choices):
            raise ValueError(f"duplicate choices for setting: {key}")
        if self.maximum < self.minimum:
            raise ValueError(f"invalid range for setting: {key}")
        object.__setattr__(self, "key", key)
        object.__setattr__(self, "title", str(self.title).strip())
        object.__setattr__(self, "category", str(self.category).strip())
        object.__setattr__(self, "kind", kind)
        object.__setattr__(self, "choices", choices)
        object.__setattr__(self, "sensitive", bool(self.sensitive or kind is SettingKind.PASSWORD))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata or {})))


@dataclass(frozen=True, slots=True)
class SettingsEvent:
    event_id: str
    revision: int
    changed_keys: tuple[str, ...]
    source: str = "user"


class SettingsSchema:
    """Validates settings identities, categories, defaults and typed values."""

    def __init__(
        self, settings: Iterable[SettingSpec],
        categories: Iterable[SettingCategory] = (),
    ) -> None:
        items = tuple(settings)
        keys = [item.key for item in items]
        if len(keys) != len(set(keys)):
            raise ValueError("duplicate setting keys")
        category_items = tuple(categories)
        category_map = {item.category_id: item for item in category_items}
        for item in items:
            if item.category not in category_map:
                category_map[item.category] = SettingCategory(item.category, item.category)
        self.settings = MappingProxyType({item.key: item for item in items})
        self.categories = MappingProxyType(category_map)
        self._validate_dependencies()
        for item in items:
            self.validate_value(item.key, item.default, {})

    def validate_value(self, key: str, value: Any, values: Mapping[str, Any]) -> Any:
        spec = self.settings[str(key)]
        normalized = value
        try:
            if spec.kind is SettingKind.BOOLEAN:
                if not isinstance(value, bool):
                    raise ValueError("القيمة يجب أن تكون تشغيل أو إيقاف.")
            elif spec.kind is SettingKind.TEXT:
                normalized = str(value)
            elif spec.kind is SettingKind.PASSWORD:
                normalized = str(value)
            elif spec.kind is SettingKind.CHOICE:
                if value not in {choice for choice, _label in spec.choices}:
                    raise ValueError("القيمة المختارة غير متاحة.")
            elif spec.kind is SettingKind.INTEGER:
                if isinstance(value, bool):
                    raise ValueError("القيمة يجب أن تكون رقمًا صحيحًا.")
                normalized = int(value)
                if normalized < spec.minimum or normalized > spec.maximum:
                    raise ValueError("القيمة خارج النطاق المسموح.")
            elif spec.kind is SettingKind.DECIMAL:
                if isinstance(value, bool):
                    raise ValueError("القيمة يجب أن تكون رقمًا.")
                normalized = float(value)
                if not spec.minimum <= normalized <= spec.maximum:
                    raise ValueError("القيمة خارج النطاق المسموح.")
            elif spec.kind is SettingKind.RANGE:
                normalized = int(value)
                if not spec.minimum <= normalized <= spec.maximum:
                    raise ValueError("القيمة خارج النطاق المسموح.")
            if spec.validator:
                message = spec.validator(normalized)
                if message:
                    raise ValueError(str(message))
            return normalized
        except (TypeError, ValueError, OverflowError) as error:
            raise SettingValidationError(f"{spec.title}: {error}") from error

    def validate_values(
        self, values: Mapping[str, Any], *, strict: bool = True,
    ) -> dict[str, Any]:
        unknown = set(values).difference(self.settings)
        if strict and unknown:
            raise KeyError("unknown settings: " + ", ".join(sorted(unknown)))
        candidate = self.defaults()
        candidate.update({key: value for key, value in values.items() if key in self.settings})
        normalized = dict(candidate)
        for key in values:
            if key in self.settings:
                normalized[key] = self.validate_value(key, candidate[key], normalized)
        return normalized

    def defaults(self) -> dict[str, Any]:
        return {key: item.default for key, item in self.settings.items()}

    def visible(self, values: Mapping[str, Any]) -> tuple[str, ...]:
        return tuple(
            key for key, item in self.settings.items()
            if item.visible_when is None or bool(item.visible_when(values))
        )

    def enabled(self, key: str, values: Mapping[str, Any]) -> bool:
        item = self.settings[str(key)]
        return item.enabled and (item.enabled_when is None or bool(item.enabled_when(values)))

    def by_category(self, category_id: str) -> tuple[SettingSpec, ...]:
        return tuple(sorted(
            (item for item in self.settings.values() if item.category == str(category_id)),
            key=lambda item: (item.sort_order, item.title.casefold()),
        ))

    def _validate_dependencies(self) -> None:
        for item in self.settings.values():
            for dependency in item.metadata.get("depends_on", ()):
                if dependency not in self.settings:
                    raise ValueError(f"{item.key} depends on unknown setting {dependency}")


class SettingsStore:
    """Thread-safe settings source with atomic multi-key writes and observers."""

    def __init__(
        self, schema: SettingsSchema, initial: Mapping[str, Any] | None = None,
    ) -> None:
        self.schema = schema
        self._values = schema.validate_values(initial or {}, strict=False)
        self._revision = 0
        self._listeners: dict[str, Callable[[SettingsEvent], Any]] = {}
        self._lock = RLock()

    @property
    def revision(self) -> int:
        with self._lock:
            return self._revision

    def get(self, key: str, default: Any = None) -> Any:
        with self._lock:
            return self._values.get(str(key), default)

    def values(self) -> dict[str, Any]:
        with self._lock:
            return dict(self._values)

    def set(self, key: str, value: Any, *, source: str = "user") -> int:
        return self.set_many({str(key): value}, source=source)

    def set_many(
        self, changes: Mapping[str, Any], *,
        expected_revision: int | None = None, source: str = "user",
    ) -> int:
        if not changes:
            return self.revision
        with self._lock:
            if expected_revision is not None and self._revision != expected_revision:
                raise SettingsConflictError("settings changed since this transaction began")
            candidate = dict(self._values)
            candidate.update(dict(changes))
            normalized = {}
            for key, value in changes.items():
                normalized[key] = self.schema.validate_value(key, value, {
                    **candidate, **normalized,
                })
            changed = tuple(
                key for key, value in normalized.items()
                if self._values.get(key) != value
            )
            if not changed:
                return self._revision
            self._values.update(normalized)
            self._revision += 1
            event = SettingsEvent(uuid4().hex, self._revision, changed, str(source))
        self._publish(event)
        return event.revision

    def reset(self, keys: Iterable[str] | None = None, *, source: str = "reset") -> int:
        defaults = self.schema.defaults()
        selected = defaults if keys is None else {
            key: defaults[key] for key in keys if key in defaults
        }
        return self.set_many(selected, source=source)

    def subscribe(self, callback: Callable[[SettingsEvent], Any]) -> str:
        if not callable(callback):
            raise TypeError("settings listener must be callable")
        token = uuid4().hex
        with self._lock:
            self._listeners[token] = callback
        return token

    def unsubscribe(self, token: str) -> bool:
        with self._lock:
            return self._listeners.pop(str(token), None) is not None

    def snapshot(self, *, include_sensitive: bool = False) -> dict[str, Any]:
        with self._lock:
            values = dict(self._values)
            revision = self._revision
        safe = {
            key: (
                value if include_sensitive or not self.schema.settings[key].sensitive
                else "[REDACTED]"
            )
            for key, value in values.items()
        }
        return {"revision": revision, "values": safe}

    def export_profile(self, *, include_sensitive: bool = False) -> dict[str, Any]:
        snapshot = self.snapshot(include_sensitive=include_sensitive)
        return {
            "schema_version": 1,
            "revision": snapshot["revision"],
            "values": snapshot["values"],
        }

    def import_profile(
        self, profile: Mapping[str, Any], *, include_sensitive: bool = False,
        source: str = "profile-import",
    ) -> int:
        if int(profile.get("schema_version", 0)) != 1:
            raise SettingsError("unsupported settings profile version")
        values = dict(profile.get("values") or {})
        if not include_sensitive:
            values = {
                key: value for key, value in values.items()
                if key in self.schema.settings and not self.schema.settings[key].sensitive
            }
        return self.set_many(values, source=source)

    def _publish(self, event: SettingsEvent) -> None:
        with self._lock:
            listeners = tuple(self._listeners.values())
        for callback in listeners:
            try:
                callback(event)
            except Exception:
                continue


class SettingsDraft:
    """Optimistic settings transaction with field-level conflict detection."""

    def __init__(self, store: SettingsStore) -> None:
        self.store = store
        self.base_revision = store.revision
        self._original = store.values()
        self._values = dict(self._original)
        self._touched: set[str] = set()

    def get(self, key: str) -> Any:
        return self._values[str(key)]

    def set(self, key: str, value: Any) -> None:
        identity = str(key)
        candidate = dict(self._values)
        candidate[identity] = value
        normalized = self.store.schema.validate_value(identity, value, candidate)
        self._values[identity] = normalized
        self._touched.add(identity)

    def dirty_keys(self) -> tuple[str, ...]:
        return tuple(sorted(
            key for key, value in self._values.items()
            if self._original.get(key) != value
        ))

    def is_dirty(self) -> bool:
        return bool(self.dirty_keys())

    def validate(self) -> dict[str, Any]:
        return self.store.schema.validate_values(self._values)

    def commit(self, *, merge_non_conflicting: bool = False) -> int:
        dirty = self.dirty_keys()
        if not dirty:
            self.base_revision = self.store.revision
            return self.base_revision
        current = self.store.values()
        if self.store.revision != self.base_revision:
            conflicts = [
                key for key in dirty
                if current.get(key) != self._original.get(key)
            ]
            if conflicts or not merge_non_conflicting:
                raise SettingsConflictError(
                    "concurrent settings conflict: " + ", ".join(conflicts or dirty)
                )
        revision = self.store.set_many(
            {key: self._values[key] for key in dirty},
            expected_revision=self.store.revision,
            source="settings-draft",
        )
        self._original = self.store.values()
        self._values = dict(self._original)
        self.base_revision = revision
        self._touched.clear()
        return revision

    def rollback(self) -> None:
        self._values = dict(self._original)
        self._touched.clear()

    def snapshot(self, *, include_sensitive: bool = False) -> dict[str, Any]:
        return {
            "base_revision": self.base_revision,
            "dirty_keys": list(self.dirty_keys()),
            "values": {
                key: (
                    value if include_sensitive or not self.store.schema.settings[key].sensitive
                    else "[REDACTED]"
                )
                for key, value in self._values.items()
            },
        }


class SettingsController(QObject):
    """Qt facade for a settings draft and optimistic commit lifecycle."""

    changed = Signal(str, object)
    dirty_changed = Signal(bool, object)
    committed = Signal(int)
    failed = Signal(str)
    rolled_back = Signal()

    def __init__(self, store: SettingsStore, parent=None) -> None:
        super().__init__(parent)
        self.store = store
        self.draft = SettingsDraft(store)

    def set(self, key: str, value: Any) -> None:
        try:
            self.draft.set(key, value)
            self.changed.emit(key, value)
            self.dirty_changed.emit(self.draft.is_dirty(), self.draft.dirty_keys())
        except Exception as error:
            self.failed.emit(str(error))
            raise

    def commit(self, *, merge_non_conflicting: bool = False) -> bool:
        try:
            revision = self.draft.commit(merge_non_conflicting=merge_non_conflicting)
        except Exception as error:
            self.failed.emit(str(error))
            return False
        self.committed.emit(revision)
        self.dirty_changed.emit(False, ())
        return True

    def rollback(self) -> None:
        self.draft.rollback()
        self.rolled_back.emit()
        self.dirty_changed.emit(False, ())

    def reset(self, keys: Iterable[str] | None = None) -> None:
        selected = tuple(keys) if keys is not None else tuple(self.store.schema.settings)
        for key in selected:
            if key in self.store.schema.settings:
                value = self.store.schema.settings[key].default
                self.draft.set(key, value)
                self.changed.emit(key, value)
        self.dirty_changed.emit(self.draft.is_dirty(), self.draft.dirty_keys())


class SettingsRow(QFrame):
    """Typed editor for one setting with reset and dependency presentation."""

    value_changed = Signal(str, object)
    reset_requested = Signal(str)

    def __init__(self, spec: SettingSpec, value: Any, parent=None) -> None:
        super().__init__(parent)
        self.spec = spec
        self.setObjectName("veioSettingRow")
        self.title_label = QLabel(spec.title, self)
        self.title_label.setObjectName("veioSettingTitle")
        self.description_label = QLabel(spec.description, self)
        self.description_label.setWordWrap(True)
        self.description_label.setObjectName("veioSettingDescription")
        self.restart_badge = StatusBadge("يتطلب إعادة تشغيل", self, status="warning")
        self.restart_badge.setVisible(spec.restart_required)
        self.reset_button = QPushButton("استعادة", self)
        self.reset_button.clicked.connect(lambda: self.reset_requested.emit(spec.key))
        self.editor = self._create_editor(spec, value)
        self.editor.setObjectName("veioSettingEditor_" + spec.key.replace(".", "_"))
        self.editor_value = value
        text = QVBoxLayout()
        text.setContentsMargins(0, 0, 0, 0)
        text.addWidget(self.title_label)
        if spec.description:
            text.addWidget(self.description_label)
        text.addWidget(self.restart_badge)
        controls = QHBoxLayout()
        controls.addWidget(self.editor, 1)
        controls.addWidget(self.reset_button)
        layout = QHBoxLayout(self)
        layout.addLayout(text, 1)
        layout.addLayout(controls, 1)
        self._connect_editor()
        apply_accessibility_contract(
            self.editor,
            AccessibilityContract(
                name=spec.title, description=spec.description or spec.placeholder,
                role="input", focusable=spec.enabled,
            ),
        )

    def set_value(self, value: Any) -> None:
        self.editor.blockSignals(True)
        if isinstance(self.editor, QCheckBox):
            self.editor.setChecked(bool(value))
        elif isinstance(self.editor, QLineEdit):
            self.editor.setText(str(value or ""))
        elif isinstance(self.editor, QComboBox):
            index = self.editor.findData(value)
            self.editor.setCurrentIndex(index)
        elif isinstance(self.editor, (QSpinBox, QDoubleSpinBox, QSlider)):
            self.editor.setValue(value)
        self.editor.blockSignals(False)
        self.editor_value = value

    def set_enabled(self, enabled: bool) -> None:
        self.editor.setEnabled(bool(enabled))
        self.setProperty("settingEnabled", bool(enabled))

    def _create_editor(self, spec: SettingSpec, value: Any) -> QWidget:
        if spec.kind is SettingKind.BOOLEAN:
            editor = QCheckBox(self)
            editor.setChecked(bool(value))
        elif spec.kind in (SettingKind.TEXT, SettingKind.PASSWORD):
            editor = QLineEdit(self)
            editor.setText(str(value or ""))
            editor.setPlaceholderText(spec.placeholder)
            if spec.kind is SettingKind.PASSWORD:
                editor.setEchoMode(QLineEdit.EchoMode.Password)
        elif spec.kind is SettingKind.CHOICE:
            editor = QComboBox(self)
            for key, label in spec.choices:
                editor.addItem(label, key)
            editor.setCurrentIndex(editor.findData(value))
        elif spec.kind is SettingKind.INTEGER:
            editor = QSpinBox(self)
            editor.setRange(int(spec.minimum), int(spec.maximum))
            editor.setSingleStep(max(1, int(spec.step)))
            editor.setValue(int(value))
        elif spec.kind is SettingKind.DECIMAL:
            editor = QDoubleSpinBox(self)
            editor.setDecimals(max(0, min(8, int(spec.decimals))))
            editor.setRange(float(spec.minimum), float(spec.maximum))
            editor.setSingleStep(float(spec.step))
            editor.setValue(float(value))
        elif spec.kind is SettingKind.RANGE:
            editor = QSlider(Qt.Orientation.Horizontal, self)
            editor.setRange(int(spec.minimum), int(spec.maximum))
            editor.setSingleStep(max(1, int(spec.step)))
            editor.setValue(int(value))
        else:
            raise ValueError(f"unsupported setting kind: {spec.kind}")
        return editor

    def _connect_editor(self) -> None:
        key = self.spec.key
        if isinstance(self.editor, QCheckBox):
            self.editor.toggled.connect(lambda value: self.value_changed.emit(key, value))
        elif isinstance(self.editor, QLineEdit):
            self.editor.editingFinished.connect(
                lambda: self.value_changed.emit(key, self.editor.text())
            )
        elif isinstance(self.editor, QComboBox):
            self.editor.currentIndexChanged.connect(
                lambda _index: self.value_changed.emit(key, self.editor.currentData())
            )
        elif isinstance(self.editor, (QSpinBox, QDoubleSpinBox, QSlider)):
            self.editor.valueChanged.connect(
                lambda value: self.value_changed.emit(key, value)
            )


class SettingsCategoryPage(QWidget):
    """Scrollable collection of settings for one category."""

    def __init__(self, category: SettingCategory, parent=None) -> None:
        super().__init__(parent)
        self.category = category
        self.setObjectName("veioSettingsCategory_" + category.category_id)
        self.title_label = QLabel(category.title, self)
        self.title_label.setObjectName("veioSettingsCategoryTitle")
        self.description_label = QLabel(category.description, self)
        self.description_label.setWordWrap(True)
        self.rows: dict[str, SettingsRow] = {}
        self.body = QWidget(self)
        self.body_layout = QVBoxLayout(self.body)
        self.body_layout.setContentsMargins(0, 0, 0, 0)
        self.body_layout.setSpacing(8)
        self.scroll = QScrollArea(self)
        self.scroll.setWidgetResizable(True)
        self.scroll.setWidget(self.body)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        layout = QVBoxLayout(self)
        layout.addWidget(self.title_label)
        layout.addWidget(self.description_label)
        layout.addWidget(self.scroll, 1)

    def add_row(self, row: SettingsRow) -> None:
        self.rows[row.spec.key] = row
        self.body_layout.addWidget(row)

    def set_search(self, query: str) -> int:
        needle = str(query or "").casefold().strip()
        visible = 0
        for row in self.rows.values():
            matched = not needle or needle in " ".join((
                row.spec.key, row.spec.title, row.spec.description,
                row.spec.category,
            )).casefold()
            row.setVisible(matched)
            if matched:
                visible += 1
        return visible


class SettingsPageWidget(QWidget):
    """Searchable category settings page with draft/save/reset controls."""

    settings_saved = Signal(int)
    navigation_requested = Signal(str)
    external_event = Signal(object)

    def __init__(self, controller: SettingsController, parent=None) -> None:
        super().__init__(parent)
        self.controller = controller
        self.store = controller.store
        self.setObjectName("veioSettingsPage")
        self.search = SearchField(
            "ابحث في الإعدادات…", self, delay_ms=160,
            accessible_name="البحث في الإعدادات",
        )
        self.search.query_changed.connect(self._apply_search)
        self.category_list = QListWidget(self)
        self.category_list.setObjectName("veioSettingsCategories")
        self.stack = QStackedWidget(self)
        self.pages: dict[str, SettingsCategoryPage] = {}
        self.rows: dict[str, SettingsRow] = {}
        self.status_label = QLabel("", self)
        self.status_badge = StatusBadge("محفوظ", self, status="success")
        self.save_button = ActionButton("حفظ التغييرات", self)
        self.discard_button = QPushButton("تراجع", self)
        self.reset_button = QPushButton("استعادة الافتراضي", self)
        self.save_button.clicked.connect(self._save)
        self.discard_button.clicked.connect(self._discard)
        self.reset_button.clicked.connect(self._reset_category)
        self.category_list.currentRowChanged.connect(self._select_category)
        self.controller.changed.connect(self._on_value_changed)
        self.controller.dirty_changed.connect(self._on_dirty_changed)
        self.controller.failed.connect(self.status_label.setText)
        self._build()
        self._sync_dependencies()
        page_ref = weakref_ref(self)
        def _notify_external(event: SettingsEvent) -> None:
            page = page_ref()
            if page is not None:
                page.external_event.emit(event)
        self._subscription = self.store.subscribe(_notify_external)
        subscription = self._subscription
        self.external_event.connect(self._apply_external_change)
        self.destroyed.connect(
            lambda *_args, source=self.store, token=subscription: source.unsubscribe(token)
        )
        self._on_dirty_changed(self.controller.draft.is_dirty(), self.controller.draft.dirty_keys())
        apply_accessibility_contract(
            self,
            AccessibilityContract(
                name="إعدادات VEIO",
                description="إدارة إعدادات التطبيق حسب الفئات",
                role="region",
            ),
        )

    def _build(self) -> None:
        categories = sorted(
            self.store.schema.categories.values(),
            key=lambda item: (item.order, item.title.casefold()),
        )
        for category in categories:
            page = SettingsCategoryPage(category, self.stack)
            for spec in self.store.schema.by_category(category.category_id):
                row = SettingsRow(spec, self.controller.draft.get(spec.key), page.body)
                row.value_changed.connect(self.controller.set)
                row.reset_requested.connect(self._reset_one)
                page.add_row(row)
                self.rows[spec.key] = row
            self.pages[category.category_id] = page
            self.stack.addWidget(page)
            item = QListWidgetItem(category.title)
            item.setData(Qt.ItemDataRole.UserRole, category.category_id)
            item.setToolTip(category.description)
            self.category_list.addItem(item)
        if self.category_list.count():
            self.category_list.setCurrentRow(0)
        buttons = QHBoxLayout()
        buttons.addWidget(self.status_badge)
        buttons.addWidget(self.status_label, 1)
        buttons.addWidget(self.reset_button)
        buttons.addWidget(self.discard_button)
        buttons.addWidget(self.save_button)
        header = QHBoxLayout()
        header.addWidget(self.search, 1)
        layout = QVBoxLayout(self)
        layout.addLayout(header)
        body = QHBoxLayout()
        body.addWidget(self.category_list)
        body.addWidget(self.stack, 1)
        layout.addLayout(body, 1)
        layout.addLayout(buttons)

    def _select_category(self, index: int) -> None:
        if 0 <= index < self.stack.count():
            self.stack.setCurrentIndex(index)
            category = self.category_list.item(index).data(Qt.ItemDataRole.UserRole)
            self.navigation_requested.emit(str(category))

    def _apply_search(self, query: str) -> None:
        visible_categories = []
        for index, category_id in enumerate(self.pages):
            count = self.pages[category_id].set_search(query)
            item = self.category_list.item(index)
            item.setHidden(bool(query) and count == 0)
            if count:
                visible_categories.append(index)
        if query and visible_categories:
            current = self.category_list.currentRow()
            if current not in visible_categories:
                self.category_list.setCurrentRow(visible_categories[0])
        elif query and not visible_categories:
            self.status_label.setText("لا توجد إعدادات مطابقة.")
        self._sync_dependencies()

    def _on_value_changed(self, key: str, value: Any) -> None:
        self.rows[key].set_value(value)
        self.rows[key].set_enabled(self.store.schema.enabled(key, self.controller.draft._values))
        self._sync_dependencies()
        self.status_label.setText("توجد تغييرات غير محفوظة")

    def _on_dirty_changed(self, dirty: bool, keys: object) -> None:
        self.status_badge.set_status(
            "warning" if dirty else "success",
            "تغييرات غير محفوظة" if dirty else "محفوظ",
        )
        self.save_button.setEnabled(bool(dirty))
        self.discard_button.setEnabled(bool(dirty))
        self.status_label.setText(
            f"{len(keys)} إعدادات معدّلة" if dirty else "كل الإعدادات محفوظة"
        )

    def _save(self) -> None:
        if self.controller.commit():
            self.settings_saved.emit(self.store.revision)
            for key, row in self.rows.items():
                row.set_value(self.store.get(key))
            self._sync_dependencies()

    def _discard(self) -> None:
        self.controller.rollback()
        for key, row in self.rows.items():
            row.set_value(self.controller.draft.get(key))
        self._sync_dependencies()

    def _reset_one(self, key: str) -> None:
        self.controller.set(key, self.store.schema.settings[key].default)

    def _reset_category(self) -> None:
        current = self.category_list.currentItem()
        if current is None:
            return
        category_id = current.data(Qt.ItemDataRole.UserRole)
        for spec in self.store.schema.by_category(category_id):
            self.controller.set(spec.key, spec.default)

    def _sync_dependencies(self) -> None:
        values = self.controller.draft._values
        for key, row in self.rows.items():
            spec = self.store.schema.settings[key]
            row.set_enabled(self.store.schema.enabled(key, values))
            visible = spec.visible_when is None or bool(spec.visible_when(values))
            row.setVisible(visible)

    def _apply_external_change(self, event: SettingsEvent) -> None:
        # External updates are reflected only for untouched fields; dirty drafts
        # remain intact and the optimistic commit reports conflicts explicitly.
        dirty = set(self.controller.draft.dirty_keys())
        conflicts = dirty.intersection(event.changed_keys)
        for key in event.changed_keys:
            if key not in self.rows or key in dirty:
                continue
            value = self.store.get(key)
            self.controller.draft._original[key] = value
            self.controller.draft._values[key] = value
            self.rows[key].set_value(value)
        if not conflicts:
            self.controller.draft.base_revision = event.revision
        self._sync_dependencies()


class SettingsResetDialog(QWidget):
    """Small reset summary surface; caller decides when to show it."""

    reset_confirmed = Signal()

    def __init__(self, category_title: str, count: int, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("veioSettingsResetSummary")
        self.message = QLabel(
            f"سيتم استعادة {int(count)} إعدادات في قسم {category_title}.",
            self,
        )
        self.confirm = ActionButton("استعادة الإعدادات", self)
        self.cancel = QPushButton("إلغاء", self)
        self.confirm.clicked.connect(self.reset_confirmed)
        layout = QHBoxLayout(self)
        layout.addWidget(self.message, 1)
        layout.addWidget(self.cancel)
        layout.addWidget(self.confirm)
        apply_accessibility_contract(
            self,
            AccessibilityContract(
                name="تأكيد استعادة الإعدادات",
                description=self.message.text(),
                role="group",
            ),
        )


__all__ = [
    "SettingCategory", "SettingKind", "SettingSpec", "SettingValidationError",
    "SettingsConflictError", "SettingsController", "SettingsDraft", "SettingsError",
    "SettingsEvent", "SettingsPageWidget", "SettingsRow", "SettingsSchema",
    "SettingsStore", "SettingsResetDialog", "SettingsCategoryPage",
]

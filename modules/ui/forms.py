"""Declarative form definitions, dynamic Qt rendering and reusable form dialogs.

The module builds on the headless FormSchema/FormState primitives. It does not
persist data or bypass the service layer; submit handlers receive validated
values and remain responsible for permissions and writes.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from types import MappingProxyType
from typing import Any, Callable, Iterable, Mapping, Sequence

from PySide6.QtCore import Qt, Signal, QObject
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDateEdit, QDateTimeEdit, QDialog, QDialogButtonBox,
    QDoubleSpinBox, QFrame, QGroupBox, QHBoxLayout, QLabel,
    QLineEdit, QPlainTextEdit, QPushButton, QScrollArea, QSpinBox,
    QTimeEdit, QVBoxLayout, QWidget,
)

from .accessibility import AccessibilityContract, apply_accessibility_contract
from .controls import ActionButton, FieldRow, StatusBadge
from .form_validation import (
    FieldRule, FormSchema, FormState, ValidationIssue,
    bind_combo_field, bind_text_field, validate_http_url,
)


class FormError(RuntimeError):
    """Base error for declarative form construction and submission."""


class FormKind(str, Enum):
    TEXT = "text"
    MULTILINE = "multiline"
    PASSWORD = "password"
    EMAIL = "email"
    URL = "url"
    INTEGER = "integer"
    DECIMAL = "decimal"
    BOOLEAN = "boolean"
    CHOICE = "choice"
    DATE = "date"
    TIME = "time"
    DATETIME = "datetime"


VisibilityRule = Callable[[Mapping[str, Any]], bool]
ValueNormalizer = Callable[[Any], Any]
FieldValidator = Callable[[Any], str | None]


def _validate_email(value: Any) -> str | None:
    text = str(value or "").strip()
    if not text:
        return None
    import re
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", text):
        return "أدخل عنوان بريد إلكتروني صالحًا."
    return None


@dataclass(frozen=True, slots=True)
class FormFieldSpec:
    name: str
    label: str
    kind: FormKind = FormKind.TEXT
    default: Any = ""
    required: bool = False
    placeholder: str = ""
    help_text: str = ""
    min_length: int = 0
    max_length: int | None = None
    pattern: str | None = None
    choices: tuple[tuple[Any, str], ...] = ()
    minimum: float | int | None = None
    maximum: float | int | None = None
    step: float = 1
    decimals: int = 2
    sensitive: bool = False
    read_only: bool = False
    visible_when: VisibilityRule | None = field(default=None, compare=False, repr=False)
    enabled_when: VisibilityRule | None = field(default=None, compare=False, repr=False)
    depends_on: tuple[str, ...] = ()
    normalizer: ValueNormalizer | None = field(default=None, compare=False, repr=False)
    validator: FieldValidator | None = field(default=None, compare=False, repr=False)
    metadata: Mapping[str, Any] = field(default_factory=dict, compare=False)

    def __post_init__(self) -> None:
        key = str(self.name or "").strip()
        if not key or len(key) > 100:
            raise ValueError("form field name must contain 1..100 characters")
        if not str(self.label or "").strip():
            raise ValueError(f"field label is required: {key}")
        object.__setattr__(self, "name", key)
        object.__setattr__(self, "label", str(self.label).strip())
        object.__setattr__(self, "kind", FormKind(self.kind))
        object.__setattr__(self, "depends_on", tuple(str(x) for x in self.depends_on))
        choices = tuple((value, str(label)) for value, label in self.choices)
        if len({value for value, _label in choices}) != len(choices):
            raise ValueError(f"duplicate choices for field: {key}")
        object.__setattr__(self, "choices", choices)
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata or {})))
        if self.min_length < 0:
            raise ValueError("min_length cannot be negative")
        if self.max_length is not None and self.max_length < self.min_length:
            raise ValueError("max_length cannot be smaller than min_length")
        if self.minimum is not None and self.maximum is not None and self.maximum < self.minimum:
            raise ValueError("maximum cannot be smaller than minimum")
        if self.kind is FormKind.CHOICE and not self.choices:
            raise ValueError(f"choice field needs options: {key}")
        if self.kind is FormKind.PASSWORD and not self.sensitive:
            object.__setattr__(self, "sensitive", True)


@dataclass(frozen=True, slots=True)
class FormSectionSpec:
    section_id: str
    title: str
    fields: tuple[str, ...]
    description: str = ""
    collapsible: bool = False
    expanded: bool = True

    def __post_init__(self) -> None:
        key = str(self.section_id or "").strip()
        if not key:
            raise ValueError("section id is required")
        if not str(self.title or "").strip():
            raise ValueError("section title is required")
        object.__setattr__(self, "section_id", key)
        object.__setattr__(self, "title", str(self.title).strip())
        object.__setattr__(self, "fields", tuple(str(x) for x in self.fields))


class FormDefinition:
    """Immutable form schema with sections, dependency validation and defaults."""

    def __init__(
        self, fields: Iterable[FormFieldSpec],
        sections: Iterable[FormSectionSpec] = (),
        *, strict_unknown: bool = False,
    ) -> None:
        items = tuple(fields)
        names = [item.name for item in items]
        if len(names) != len(set(names)):
            raise ValueError("duplicate form field names")
        self.fields = MappingProxyType({item.name: item for item in items})
        self.strict_unknown = bool(strict_unknown)
        section_items = tuple(sections)
        if not section_items and items:
            section_items = (FormSectionSpec("general", "البيانات", tuple(names)),)
        assigned: list[str] = []
        for section in section_items:
            unknown = set(section.fields).difference(self.fields)
            if unknown:
                raise ValueError("section references unknown fields: " + ", ".join(sorted(unknown)))
            assigned.extend(section.fields)
        if set(assigned) != set(names) or len(assigned) != len(set(assigned)):
            raise ValueError("every form field must appear in exactly one section")
        self.sections = section_items
        self._validate_dependencies()
        self.schema = FormSchema({
            item.name: FieldRule(
                required=item.required,
                min_length=item.min_length,
                max_length=item.max_length,
                pattern=item.pattern,
                choices=tuple(value for value, _label in item.choices),
                normalizer=item.normalizer,
                validator=(
                    item.validator
                    or (validate_http_url if item.kind is FormKind.URL else None)
                    or (_validate_email if item.kind is FormKind.EMAIL else None)
                ),
                label=item.label,
            )
            for item in items
        }, strict_unknown=self.strict_unknown)

    def defaults(self) -> dict[str, Any]:
        return {name: item.default for name, item in self.fields.items()}

    def visible(self, values: Mapping[str, Any]) -> tuple[str, ...]:
        return tuple(
            name for name, item in self.fields.items()
            if item.visible_when is None or bool(item.visible_when(values))
        )

    def enabled(self, name: str, values: Mapping[str, Any]) -> bool:
        item = self.fields[str(name)]
        return item.enabled_when is None or bool(item.enabled_when(values))

    def validate(
        self, values: Mapping[str, Any], *,
        include_fields: Iterable[str] | None = None,
    ) -> tuple[dict[str, Any], list[ValidationIssue]]:
        unknown = set(values).difference(self.fields)
        if unknown and self.strict_unknown:
            raise ValueError("unknown form fields: " + ", ".join(sorted(unknown)))
        normalized: dict[str, Any] = {}
        issues: list[ValidationIssue] = []
        active = set(self.fields) if include_fields is None else set(include_fields)
        unknown_active = active.difference(self.fields)
        if unknown_active:
            raise KeyError(", ".join(sorted(unknown_active)))
        visible = set(self.visible(values)).intersection(active)
        for name, item in self.fields.items():
            raw = values.get(name, item.default)
            if name not in visible:
                normalized[name] = item.default
                continue
            result = self.schema.validate_field(name, raw)
            normalized[name] = result.normalized_value
            issues.extend(result.issues)
        return normalized, issues

    def field_order(self) -> tuple[str, ...]:
        return tuple(name for section in self.sections for name in section.fields)

    def _validate_dependencies(self) -> None:
        for item in self.fields.values():
            unknown = set(item.depends_on).difference(self.fields)
            if unknown:
                raise ValueError(
                    f"{item.name} depends on unknown fields: " + ", ".join(sorted(unknown))
                )
        visiting: set[str] = set()
        visited: set[str] = set()

        def visit(name: str) -> None:
            if name in visiting:
                raise ValueError("form field dependency cycle detected")
            if name in visited:
                return
            visiting.add(name)
            for dependency in self.fields[name].depends_on:
                visit(dependency)
            visiting.remove(name)
            visited.add(name)

        for name in self.fields:
            visit(name)


class FormDraft:
    """Tracks original/current values and provides redacted diagnostic snapshots."""

    def __init__(self, definition: FormDefinition, initial: Mapping[str, Any] | None = None) -> None:
        self.definition = definition
        self._original = definition.defaults()
        supplied = dict(initial or {})
        unknown = set(supplied).difference(definition.fields)
        if unknown and definition.strict_unknown:
            raise ValueError("unknown initial form fields: " + ", ".join(sorted(unknown)))
        self._original.update({key: value for key, value in supplied.items() if key in definition.fields})
        self._values = dict(self._original)
        self._revision = 0
        self._touched: set[str] = set()

    @property
    def revision(self) -> int:
        return self._revision

    def value(self, name: str, default: Any = None) -> Any:
        return self._values.get(str(name), default)

    def values(self) -> dict[str, Any]:
        return dict(self._values)

    def update(self, name: str, value: Any, *, touched: bool = True) -> bool:
        key = str(name)
        if key not in self.definition.fields:
            raise KeyError(key)
        if self._values.get(key) == value:
            if touched:
                self._touched.add(key)
            return False
        self._values[key] = value
        self._revision += 1
        if touched:
            self._touched.add(key)
        return True

    def is_dirty(self, name: str | None = None) -> bool:
        if name is not None:
            key = str(name)
            return self._values.get(key) != self._original.get(key)
        return self._values != self._original

    def dirty_fields(self) -> tuple[str, ...]:
        return tuple(
            name for name in self.definition.field_order()
            if self._values.get(name) != self._original.get(name)
        )

    def touched_fields(self) -> tuple[str, ...]:
        return tuple(name for name in self.definition.field_order() if name in self._touched)

    def reset(self, values: Mapping[str, Any] | None = None) -> None:
        if values is None:
            self._values = dict(self._original)
        else:
            supplied = dict(values)
            unknown = set(supplied).difference(self.definition.fields)
            if unknown and self.definition.strict_unknown:
                raise ValueError("unknown reset form fields: " + ", ".join(sorted(unknown)))
            reset_values = self.definition.defaults()
            reset_values.update({
                key: value for key, value in supplied.items()
                if key in self.definition.fields
            })
            self._original = dict(reset_values)
            self._values = dict(reset_values)
        self._revision += 1
        self._touched.clear()

    def commit(self) -> None:
        self._original = dict(self._values)
        self._touched.clear()
        self._revision += 1

    def snapshot(self, *, include_sensitive: bool = False) -> dict[str, Any]:
        safe_values = {}
        for name, value in self._values.items():
            field_spec = self.definition.fields[name]
            safe_values[name] = (
                value if include_sensitive or not field_spec.sensitive else "[REDACTED]"
            )
        return {
            "revision": self._revision,
            "dirty": self.is_dirty(),
            "dirty_fields": list(self.dirty_fields()),
            "touched_fields": list(self.touched_fields()),
            "values": safe_values,
        }


class FormController(QObject):
    """Headless form state facade with Qt signals for pages and dialogs."""

    field_changed = Signal(str, object)
    validity_changed = Signal(bool, object)
    submitted = Signal(object)
    reset_done = Signal()

    def __init__(
        self, definition: FormDefinition, initial: Mapping[str, Any] | None = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.definition = definition
        self.draft = FormDraft(definition, initial)
        self.state = FormState(definition.schema, self.draft.values())
        self._last_validity: bool | None = None

    def update(self, name: str, value: Any) -> None:
        self.draft.update(name, value)
        self.state.update(name, value)
        self.field_changed.emit(str(name), value)
        self._emit_validity()

    def values(self, *, normalized: bool = False) -> dict[str, Any]:
        if normalized:
            return self.definition.validate(self.draft.values())[0]
        return self.draft.values()

    def validate(self) -> list[ValidationIssue]:
        _values, issues = self.definition.validate(self.draft.values())
        self._emit_validity(issues)
        return issues

    def submit(self) -> bool:
        normalized, issues = self.definition.validate(self.draft.values())
        self._emit_validity(issues)
        if issues:
            return False
        self.submitted.emit(normalized)
        self.draft.commit()
        return True

    def reset(self, values: Mapping[str, Any] | None = None) -> None:
        self.draft.reset(values)
        self.state.reset(self.draft.values())
        self._last_validity = None
        self.reset_done.emit()
        self._emit_validity()

    def snapshot(self, *, include_sensitive: bool = False) -> dict[str, Any]:
        return self.draft.snapshot(include_sensitive=include_sensitive)

    def _emit_validity(self, issues: Sequence[ValidationIssue] | None = None) -> None:
        current_issues = list(issues) if issues is not None else self.validate_without_signal()
        valid = not current_issues
        if valid != self._last_validity:
            self._last_validity = valid
            self.validity_changed.emit(valid, current_issues)

    def validate_without_signal(self) -> list[ValidationIssue]:
        return self.definition.validate(self.draft.values())[1]


class FormWidgetFactory:
    """Creates supported Qt editor types from field metadata."""

    @staticmethod
    def create(spec: FormFieldSpec, parent: QWidget | None = None) -> QWidget:
        kind = spec.kind
        if kind in (FormKind.TEXT, FormKind.EMAIL, FormKind.URL, FormKind.PASSWORD):
            widget = QLineEdit(parent)
            widget.setText(str(spec.default or ""))
            widget.setPlaceholderText(spec.placeholder)
            if kind is FormKind.PASSWORD:
                widget.setEchoMode(QLineEdit.EchoMode.Password)
            elif kind is FormKind.EMAIL:
                widget.setInputMethodHints(Qt.InputMethodHint.EmailAddress)
            if spec.max_length is not None:
                widget.setMaxLength(spec.max_length)
        elif kind is FormKind.MULTILINE:
            widget = QPlainTextEdit(parent)
            widget.setPlainText(str(spec.default or ""))
            widget.setPlaceholderText(spec.placeholder)
        elif kind is FormKind.BOOLEAN:
            widget = QCheckBox(parent)
            widget.setChecked(bool(spec.default))
            widget.setText(spec.placeholder)
        elif kind is FormKind.CHOICE:
            widget = QComboBox(parent)
            for value, label in spec.choices:
                widget.addItem(label, value)
            index = widget.findData(spec.default)
            if index >= 0:
                widget.setCurrentIndex(index)
        elif kind is FormKind.INTEGER:
            widget = QSpinBox(parent)
            widget.setRange(
                int(spec.minimum if spec.minimum is not None else -2147483647),
                int(spec.maximum if spec.maximum is not None else 2147483647),
            )
            widget.setSingleStep(max(1, int(spec.step)))
            widget.setValue(int(spec.default or 0))
        elif kind is FormKind.DECIMAL:
            widget = QDoubleSpinBox(parent)
            widget.setDecimals(max(0, min(8, int(spec.decimals))))
            widget.setRange(
                float(spec.minimum if spec.minimum is not None else -1e12),
                float(spec.maximum if spec.maximum is not None else 1e12),
            )
            widget.setSingleStep(float(spec.step))
            widget.setValue(float(spec.default or 0))
        elif kind is FormKind.DATE:
            widget = QDateEdit(parent)
            widget.setCalendarPopup(True)
            if spec.default:
                widget.setDate(spec.default)
        elif kind is FormKind.TIME:
            widget = QTimeEdit(parent)
            if spec.default:
                widget.setTime(spec.default)
        elif kind is FormKind.DATETIME:
            widget = QDateTimeEdit(parent)
            widget.setCalendarPopup(True)
            if spec.default:
                widget.setDateTime(spec.default)
        else:
            raise ValueError(f"unsupported form field kind: {kind}")
        widget.setObjectName("veioFormField_" + spec.name)
        if spec.read_only:
            if hasattr(widget, "setReadOnly"):
                widget.setReadOnly(True)
            widget.setEnabled(False)
        apply_accessibility_contract(
            widget,
            AccessibilityContract(
                name=spec.label,
                description=spec.help_text or spec.placeholder,
                role="input",
                focusable=not spec.read_only,
            ),
        )
        return widget

    @staticmethod
    def read(widget: QWidget, spec: FormFieldSpec) -> Any:
        if isinstance(widget, QLineEdit):
            return widget.text()
        if isinstance(widget, QPlainTextEdit):
            return widget.toPlainText()
        if isinstance(widget, QCheckBox):
            return widget.isChecked()
        if isinstance(widget, QComboBox):
            return widget.currentData()
        if isinstance(widget, (QSpinBox, QDoubleSpinBox)):
            return widget.value()
        if isinstance(widget, QDateEdit):
            return widget.date()
        if isinstance(widget, QTimeEdit):
            return widget.time()
        if isinstance(widget, QDateTimeEdit):
            return widget.dateTime()
        raise TypeError(f"unsupported form widget: {type(widget).__name__}")


class DynamicFormWidget(QWidget):
    """Builds a multi-section form with live validation and conditional fields."""

    validity_changed = Signal(bool, object)
    values_changed = Signal(str, object)
    submit_requested = Signal(object)

    def __init__(
        self, definition: FormDefinition, parent: QWidget | None = None, *,
        initial: Mapping[str, Any] | None = None,
        visible_fields: Iterable[str] | None = None,
    ) -> None:
        super().__init__(parent)
        if not isinstance(definition, FormDefinition):
            raise TypeError("DynamicFormWidget requires FormDefinition")
        self.definition = definition
        self.controller = FormController(definition, initial, self)
        self.setObjectName("veioDynamicForm")
        self.fields: dict[str, QWidget] = {}
        self.rows: dict[str, FieldRow] = {}
        self._bindings: list[Any] = []
        self._explicit_fields = set(visible_fields) if visible_fields is not None else None
        if self._explicit_fields is not None:
            unknown = self._explicit_fields.difference(definition.fields)
            if unknown:
                raise KeyError(", ".join(sorted(unknown)))
        self._section_layouts: dict[str, QVBoxLayout] = {}
        self._root = QVBoxLayout(self)
        self._root.setContentsMargins(0, 0, 0, 0)
        self._root.setSpacing(12)
        self._build()
        self.controller.field_changed.connect(self._on_controller_change)
        self._sync_conditions()
        self._emit_validity()
        apply_accessibility_contract(
            self,
            AccessibilityContract(name="نموذج إدخال", description="نموذج تفاعلي مع تحقق مباشر من البيانات", role="form"),
        )

    def value(self, name: str) -> Any:
        return self.controller.draft.value(name)

    def values(self, *, normalized: bool = False) -> dict[str, Any]:
        return self.controller.values(normalized=normalized)

    def is_dirty(self) -> bool:
        return self.controller.draft.is_dirty()

    def validate(self) -> list[ValidationIssue]:
        _values, issues = self.definition.validate(
            self.values(), include_fields=self._explicit_fields,
        )
        for name, row in self.rows.items():
            issue = next((item for item in issues if item.field == name), None)
            row.set_error(issue.message if issue else "")
        if issues:
            first = issues[0]
            field = self.fields.get(first.field)
            if field is not None:
                field.setFocus()
        return issues

    def submit(self) -> bool:
        issues = self.validate()
        if issues:
            self.validity_changed.emit(False, issues)
            return False
        values = self.values(normalized=True)
        self.submit_requested.emit(values)
        self.controller.draft.commit()
        return True

    def reset(self, values: Mapping[str, Any] | None = None) -> None:
        self.controller.reset(values)
        for name, widget in self.fields.items():
            spec = self.definition.fields[name]
            widget.blockSignals(True)
            self._set_widget_value(widget, spec, self.controller.draft.value(name))
            widget.blockSignals(False)
            self.rows[name].set_error("")
        self._sync_conditions()

    def set_field_enabled(self, name: str, enabled: bool) -> None:
        self.fields[str(name)].setEnabled(bool(enabled))

    def field_widget(self, name: str) -> QWidget:
        return self.fields[str(name)]

    def dispose(self) -> None:
        for binding in self._bindings:
            signal = getattr(binding, "signal", None)
            if signal is not None:
                try:
                    signal.disconnect()
                except (RuntimeError, TypeError):
                    pass
        self._bindings.clear()

    def _build(self) -> None:
        for section in self.definition.sections:
            selected = [
                name for name in section.fields
                if self._explicit_fields is None or name in self._explicit_fields
            ]
            if not selected:
                continue
            container = QGroupBox(section.title, self) if section.title else QFrame(self)
            container.setObjectName("veioFormSection_" + section.section_id)
            section_layout = QVBoxLayout(container)
            section_layout.setContentsMargins(12, 10, 12, 12)
            section_layout.setSpacing(10)
            if section.description:
                description = QLabel(section.description, container)
                description.setWordWrap(True)
                description.setObjectName("veioFormSectionDescription")
                section_layout.addWidget(description)
            for name in selected:
                spec = self.definition.fields[name]
                widget = FormWidgetFactory.create(spec, container)
                row = FieldRow(
                    spec.label, widget, container, hint=spec.help_text,
                    required=spec.required,
                )
                self.fields[name] = widget
                self.rows[name] = row
                section_layout.addWidget(row)
                self._bind_field(spec, widget, row)
            self._root.addWidget(container)
            self._section_layouts[section.section_id] = section_layout
        self._root.addStretch(1)

    def _bind_field(self, spec: FormFieldSpec, widget: QWidget, row: FieldRow) -> None:
        name = spec.name
        if isinstance(widget, (QLineEdit, QPlainTextEdit)):
            binding = bind_text_field(widget, self.controller.state, name, row.error_label)
            self._bindings.append(binding)
            widget.textChanged.connect(lambda _value=None, key=name: self._sync_from_widget(key))
        elif isinstance(widget, QComboBox):
            binding = bind_combo_field(widget, self.controller.state, name, row.error_label)
            self._bindings.append(binding)
            widget.currentIndexChanged.connect(lambda _index, key=name: self._sync_from_widget(key))
        elif isinstance(widget, QCheckBox):
            widget.toggled.connect(lambda value, key=name: self._sync_from_widget(key))
        elif isinstance(widget, (QSpinBox, QDoubleSpinBox)):
            widget.valueChanged.connect(lambda value, key=name: self._sync_from_widget(key))
        elif isinstance(widget, (QDateEdit, QTimeEdit, QDateTimeEdit)):
            widget.dateTimeChanged.connect(lambda _value, key=name: self._sync_from_widget(key))
        else:
            raise TypeError(f"no field binding for {spec.kind.value}")

    def _sync_from_widget(self, name: str) -> None:
        spec = self.definition.fields[name]
        value = FormWidgetFactory.read(self.fields[name], spec)
        self.controller.update(name, value)
        issues = self.controller.state.validate_field(name)
        self.rows[name].set_error(issues[0].message if issues else "")
        self.values_changed.emit(name, value)

    def _on_controller_change(self, _name: str, _value: Any) -> None:
        self._sync_conditions()
        self._emit_validity()

    def _emit_validity(self) -> None:
        _values, issues = self.definition.validate(
            self.controller.draft.values(), include_fields=self._explicit_fields,
        )
        self.validity_changed.emit(not issues, issues)

    def _sync_conditions(self) -> None:
        values = self.controller.draft.values()
        visible_fields = set(self.definition.visible(values))
        if self._explicit_fields is not None:
            visible_fields.intersection_update(self._explicit_fields)
        for name, spec in self.definition.fields.items():
            widget = self.fields.get(name)
            if widget is None:
                continue
            visible = name in visible_fields
            enabled = self.definition.enabled(name, values) and not spec.read_only
            widget.setVisible(visible)
            self.rows[name].setVisible(visible)
            widget.setEnabled(enabled)
            self.rows[name].setProperty("conditional", spec.visible_when is not None)

    @staticmethod
    def _set_widget_value(widget: QWidget, spec: FormFieldSpec, value: Any) -> None:
        if isinstance(widget, QLineEdit):
            widget.setText(str(value or ""))
        elif isinstance(widget, QPlainTextEdit):
            widget.setPlainText(str(value or ""))
        elif isinstance(widget, QCheckBox):
            widget.setChecked(bool(value))
        elif isinstance(widget, QComboBox):
            index = widget.findData(value)
            widget.setCurrentIndex(index if index >= 0 else -1)
        elif isinstance(widget, (QSpinBox, QDoubleSpinBox)):
            widget.setValue(value or 0)
        elif isinstance(widget, QDateEdit) and value:
            widget.setDate(value)
        elif isinstance(widget, QTimeEdit) and value:
            widget.setTime(value)
        elif isinstance(widget, QDateTimeEdit) and value:
            widget.setDateTime(value)


class FormDialog(QDialog):
    """Validated form dialog that returns values but never performs persistence."""

    values_accepted = Signal(object)

    def __init__(
        self, title: str, definition: FormDefinition,
        parent: QWidget | None = None, *,
        initial: Mapping[str, Any] | None = None,
        confirm_text: str = "حفظ",
        cancel_text: str = "إلغاء",
        destructive: bool = False,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("veioFormDialog")
        self.setWindowTitle(str(title))
        self.setModal(True)
        self.form = DynamicFormWidget(definition, self, initial=initial)
        self.error_label = QLabel("", self)
        self.error_label.setObjectName("veioFormDialogError")
        self.buttons = QDialogButtonBox(self)
        self.confirm_button = ActionButton(confirm_text, self)
        self.cancel_button = QPushButton(cancel_text, self)
        if destructive:
            self.confirm_button.setProperty("destructive", True)
        self.buttons.addButton(self.confirm_button, QDialogButtonBox.ButtonRole.AcceptRole)
        self.buttons.addButton(self.cancel_button, QDialogButtonBox.ButtonRole.RejectRole)
        self.confirm_button.clicked.connect(self._submit)
        self.buttons.rejected.connect(self.reject)
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setWidget(self.form)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.addWidget(scroll, 1)
        layout.addWidget(self.error_label)
        layout.addWidget(self.buttons)
        apply_accessibility_contract(
            self,
            AccessibilityContract(name=title, description="أكمل الحقول المطلوبة ثم أكد الحفظ", role="dialog"),
        )

    def values(self) -> dict[str, Any]:
        return self.form.values(normalized=True)

    def _submit(self) -> None:
        issues = self.form.validate()
        if issues:
            self.error_label.setText(issues[0].message)
            self.confirm_button.set_phase("failed", "راجع البيانات")
            return
        values = self.values()
        self.values_accepted.emit(values)
        self.form.controller.draft.commit()
        self.accept()


class FormWizard(QDialog):
    """Multi-step form that validates each step before allowing progression."""

    step_changed = Signal(int, int)
    values_accepted = Signal(object)

    def __init__(
        self, title: str, steps: Sequence[tuple[str, FormDefinition]],
        parent: QWidget | None = None, *, initial: Mapping[str, Any] | None = None,
    ) -> None:
        super().__init__(parent)
        if not steps:
            raise ValueError("wizard needs at least one step")
        self.setObjectName("veioFormWizard")
        self.setWindowTitle(str(title))
        self._steps = tuple((str(label), definition) for label, definition in steps)
        self._index = 0
        self._values = dict(initial or {})
        self._forms: list[DynamicFormWidget] = []
        self.title_label = QLabel("", self)
        self.title_label.setObjectName("veioWizardStepTitle")
        self.counter = StatusBadge("", self)
        self.step_host = QWidget(self)
        self.step_layout = QVBoxLayout(self.step_host)
        self.step_layout.setContentsMargins(0, 0, 0, 0)
        self._build_steps()
        self.previous_button = QPushButton("السابق", self)
        self.next_button = ActionButton("التالي", self)
        self.cancel_button = QPushButton("إلغاء", self)
        self.previous_button.clicked.connect(self.previous_step)
        self.next_button.clicked.connect(self.next_step)
        self.cancel_button.clicked.connect(self.reject)
        footer = QHBoxLayout()
        footer.addWidget(self.cancel_button)
        footer.addStretch(1)
        footer.addWidget(self.previous_button)
        footer.addWidget(self.next_button)
        layout = QVBoxLayout(self)
        layout.addWidget(self.title_label)
        layout.addWidget(self.counter)
        layout.addWidget(self.step_host, 1)
        layout.addLayout(footer)
        self._show_step()

    def _build_steps(self) -> None:
        for _label, definition in self._steps:
            initial = {
                key: value for key, value in self._values.items()
                if key in definition.fields
            }
            form = DynamicFormWidget(definition, self.step_host, initial=initial)
            self._forms.append(form)

    def current_form(self) -> DynamicFormWidget:
        return self._forms[self._index]

    def next_step(self) -> bool:
        form = self.current_form()
        issues = form.validate()
        if issues:
            return False
        self._values.update(form.values(normalized=True))
        if self._index >= len(self._steps) - 1:
            self.values_accepted.emit(dict(self._values))
            self.accept()
            return True
        previous = self._index
        self._index += 1
        self._show_step()
        self.step_changed.emit(previous, self._index)
        return True

    def previous_step(self) -> bool:
        if self._index <= 0:
            return False
        previous = self._index
        self._values.update(self.current_form().values())
        self._index -= 1
        self._show_step()
        self.step_changed.emit(previous, self._index)
        return True

    def _show_step(self) -> None:
        form = self.current_form()
        step_values = {
            key: value for key, value in self._values.items()
            if key in form.definition.fields
        }
        form.reset(step_values)
        while self.step_layout.count():
            item = self.step_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.setParent(None)
        self.step_layout.addWidget(form)
        label = self._steps[self._index][0]
        self.title_label.setText(label)
        self.counter.setText(f"{self._index + 1} / {len(self._steps)}")
        self.previous_button.setEnabled(self._index > 0)
        self.next_button.setText("إنهاء" if self._index == len(self._steps) - 1 else "التالي")


__all__ = [
    "DynamicFormWidget", "FieldValidator", "FormController", "FormDefinition",
    "FormDialog", "FormDraft", "FormError", "FormFieldSpec", "FormKind",
    "FormSectionSpec", "FormWizard", "FormWidgetFactory", "VisibilityRule",
]

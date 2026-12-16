"""Reusable, headless form validation and field-state management for VEIO UI.

Validation rules are pure Python and can be tested without Qt. Optional
bindings connect existing Qt editors to the same state model while keeping
form values out of diagnostic snapshots by default.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Mapping, Sequence
import re
from types import MappingProxyType
from urllib.parse import urlsplit


Normalizer = Callable[[Any], Any]
Validator = Callable[[Any], str | None]


@dataclass(frozen=True, slots=True)
class FieldRule:
    required: bool = False
    min_length: int = 0
    max_length: int | None = None
    pattern: str | None = None
    choices: tuple[Any, ...] = ()
    normalizer: Normalizer | None = None
    validator: Validator | None = None
    label: str = ""

    def __post_init__(self) -> None:
        if self.min_length < 0:
            raise ValueError("min_length cannot be negative")
        if self.max_length is not None and self.max_length < self.min_length:
            raise ValueError("max_length cannot be smaller than min_length")
        if self.pattern is not None:
            re.compile(self.pattern)


@dataclass(frozen=True, slots=True)
class ValidationIssue:
    field: str
    code: str
    message: str

    def as_dict(self) -> dict[str, str]:
        return {"field": self.field, "code": self.code, "message": self.message}


@dataclass(frozen=True, slots=True)
class FieldValidation:
    field: str
    value: Any
    normalized_value: Any
    issues: tuple[ValidationIssue, ...]

    @property
    def valid(self) -> bool:
        return not self.issues


def validate_http_url(value: Any) -> str | None:
    """Validate a public HTTP(S) URL without accepting embedded credentials."""
    try:
        raw = str(value or "").strip()
        if any(char.isspace() for char in raw):
            return "الرابط لا يمكن أن يحتوي على مسافات."
        parsed = urlsplit(raw)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            return "أدخل رابطًا كاملًا يبدأ بـ http:// أو https://."
        if parsed.username or parsed.password:
            return "لا تضع بيانات تسجيل الدخول داخل الرابط."
        _ = parsed.port
        return None
    except Exception:
        return "صيغة الرابط غير صالحة."


class FormSchema:
    """Immutable field rules and deterministic validation."""

    def __init__(self, fields: Mapping[str, FieldRule], *, strict_unknown: bool = False):
        if not fields:
            raise ValueError("form schema requires at least one field")
        if any(not str(name).strip() for name in fields):
            raise ValueError("field names cannot be empty")
        if any(not isinstance(rule, FieldRule) for rule in fields.values()):
            raise TypeError("every schema entry must be a FieldRule")
        self.fields = MappingProxyType(dict(fields))
        self.strict_unknown = bool(strict_unknown)

    def normalize(self, name: str, value: Any) -> Any:
        rule = self.fields[name]
        if rule.normalizer is not None:
            return rule.normalizer(value)
        return value.strip() if isinstance(value, str) else value

    def validate_field(self, name: str, value: Any) -> FieldValidation:
        if name not in self.fields:
            raise KeyError(name)
        rule = self.fields[name]
        issues: list[ValidationIssue] = []
        try:
            normalized = self.normalize(name, value)
        except Exception:
            normalized = value
            issues.append(ValidationIssue(name, "normalization_failed", f"{rule.label or name}: تعذر تجهيز القيمة للتحقق."))
        label = rule.label or name
        empty = normalized is None or (isinstance(normalized, str) and not normalized.strip())
        if rule.required and empty:
            issues.append(ValidationIssue(name, "required", f"{label}: هذا الحقل مطلوب."))
        if not empty and isinstance(normalized, str):
            if len(normalized) < rule.min_length:
                issues.append(ValidationIssue(name, "too_short", f"{label}: الحد الأدنى {rule.min_length} حرفًا."))
            if rule.max_length is not None and len(normalized) > rule.max_length:
                issues.append(ValidationIssue(name, "too_long", f"{label}: الحد الأقصى {rule.max_length} حرفًا."))
            if rule.pattern is not None and re.fullmatch(rule.pattern, normalized) is None:
                issues.append(ValidationIssue(name, "invalid_format", f"{label}: التنسيق غير صالح."))
        if not empty and rule.choices and normalized not in rule.choices:
            issues.append(ValidationIssue(name, "invalid_choice", f"{label}: الاختيار غير متاح."))
        if not empty and rule.validator is not None:
            try:
                message = rule.validator(normalized)
            except Exception:
                message = "تعذر التحقق من القيمة."
            if message:
                issues.append(ValidationIssue(name, "custom", str(message)))
        return FieldValidation(name, value, normalized, tuple(issues))

    def validate(self, values: Mapping[str, Any]) -> tuple[dict[str, Any], list[ValidationIssue]]:
        normalized: dict[str, Any] = {}
        issues: list[ValidationIssue] = []
        for name in self.fields:
            result = self.validate_field(name, values.get(name))
            normalized[name] = result.normalized_value
            issues.extend(result.issues)
        if self.strict_unknown:
            for name in sorted(set(values) - set(self.fields)):
                issues.append(ValidationIssue(str(name), "unknown_field", "حقل غير معروف في النموذج."))
        return normalized, issues


class FormState:
    """Mutable form state with touched/dirty tracking and no value-bearing logs."""

    def __init__(self, schema: FormSchema, initial: Mapping[str, Any] | None = None):
        self.schema = schema
        self._initial = dict(initial or {})
        self._values = {name: self._initial.get(name) for name in schema.fields}
        self._touched: set[str] = set()
        self._dirty: set[str] = set()
        self._issues: dict[str, tuple[ValidationIssue, ...]] = {}
        self._submitted = False
        self._revision = 0

    @property
    def revision(self) -> int:
        return self._revision

    @property
    def submitted(self) -> bool:
        return self._submitted

    @property
    def valid(self) -> bool:
        _normalized, issues = self.schema.validate(self._values)
        return not issues

    @property
    def can_submit(self) -> bool:
        return self.valid

    def value(self, name: str, default: Any = None) -> Any:
        if name not in self.schema.fields:
            raise KeyError(name)
        return self._values.get(name, default)

    def values(self, *, normalized: bool = False) -> dict[str, Any]:
        if normalized:
            return self.schema.validate(self._values)[0]
        return dict(self._values)

    def update(self, name: str, value: Any, *, touched: bool = True) -> tuple[ValidationIssue, ...]:
        if name not in self.schema.fields:
            raise KeyError(name)
        self._values[name] = value
        if touched:
            self._touched.add(name)
        if value != self._initial.get(name):
            self._dirty.add(name)
        else:
            self._dirty.discard(name)
        self._revision += 1
        if touched or self._submitted:
            result = self.schema.validate_field(name, value)
            self._issues[name] = result.issues
        return self._issues.get(name, ())

    def validate_field(self, name: str) -> tuple[ValidationIssue, ...]:
        result = self.schema.validate_field(name, self._values.get(name))
        self._touched.add(name)
        self._issues[name] = result.issues
        return result.issues

    def validate_all(self) -> list[ValidationIssue]:
        self._submitted = True
        self._touched.update(self.schema.fields)
        _normalized, issues = self.schema.validate(self._values)
        grouped: dict[str, list[ValidationIssue]] = {}
        for issue in issues:
            grouped.setdefault(issue.field, []).append(issue)
        self._issues = {name: tuple(grouped.get(name, ())) for name in self.schema.fields}
        return issues

    def issues(self, name: str | None = None) -> tuple[ValidationIssue, ...]:
        if name is not None:
            return self._issues.get(name, ())
        return tuple(issue for rows in self._issues.values() for issue in rows)

    def first_issue(self) -> ValidationIssue | None:
        rows = self.issues()
        return rows[0] if rows else None

    def is_touched(self, name: str) -> bool:
        return name in self._touched

    def is_dirty(self, name: str) -> bool:
        return name in self._dirty

    def reset(self, values: Mapping[str, Any] | None = None) -> None:
        if values is not None:
            self._initial = dict(values)
        self._values = {name: self._initial.get(name) for name in self.schema.fields}
        self._touched.clear()
        self._dirty.clear()
        self._issues.clear()
        self._submitted = False
        self._revision += 1

    def snapshot(self, *, include_values: bool = False) -> dict[str, Any]:
        """Return diagnostics; user-entered values are excluded unless requested."""
        if self._submitted:
            visible_issues = self.issues()
        else:
            _normalized, visible_issues = self.schema.validate(self._values)
        result = {
            "revision": self._revision,
            "submitted": self._submitted,
            "valid": self.valid,
            "can_submit": self.can_submit,
            "touched": sorted(self._touched),
            "dirty": sorted(self._dirty),
            "issues": [issue.as_dict() for issue in visible_issues],
        }
        if include_values:
            result["values"] = self.values()
        return result


@dataclass(slots=True)
class FieldBinding:
    widget: Any
    state: FormState
    field: str
    error_label: Any = None
    signal: Any = None
    base_description: str = ""

    def refresh(self, issues: Sequence[ValidationIssue] | None = None) -> None:
        current = tuple(issues if issues is not None else self.state.issues(self.field))
        invalid = bool(current)
        try:
            self.widget.setProperty("invalid", invalid)
            self.widget.setProperty("validationState", "invalid" if invalid else "valid")
            description = current[0].message if current else self.base_description
            self.widget.setAccessibleDescription(description)
            if self.error_label is not None:
                self.error_label.setText(description)
                self.error_label.setVisible(invalid)
            style = self.widget.style()
            style.unpolish(self.widget)
            style.polish(self.widget)
        except Exception:
            pass


def bind_text_field(widget: Any, state: FormState, field_name: str, error_label: Any = None) -> FieldBinding:
    """Bind QLineEdit/QTextEdit-like widgets through their safe textChanged signal."""
    if widget is None or state is None:
        raise ValueError("widget and form state are required")
    signal = getattr(widget, "textChanged", None)
    connect = getattr(signal, "connect", None)
    if not callable(connect):
        raise TypeError("widget must expose a textChanged signal")
    binding = FieldBinding(
        widget, state, field_name, error_label,
        base_description=str(getattr(widget, "accessibleDescription", lambda: "")() or ""),
    )

    def changed(value: Any = None) -> None:
        if value is None:
            value = getattr(widget, "toPlainText", lambda: "")()
        issues = state.update(field_name, value)
        binding.refresh(issues)

    connect(changed)
    binding.signal = signal
    return binding


def bind_combo_field(widget: Any, state: FormState, field_name: str, error_label: Any = None) -> FieldBinding:
    """Bind QComboBox-like widgets using currentData when available."""
    if widget is None or state is None:
        raise ValueError("widget and form state are required")
    signal = getattr(widget, "currentIndexChanged", None)
    connect = getattr(signal, "connect", None)
    if not callable(connect):
        raise TypeError("widget must expose currentIndexChanged")
    binding = FieldBinding(
        widget, state, field_name, error_label,
        base_description=str(getattr(widget, "accessibleDescription", lambda: "")() or ""),
    )

    def changed(*_args: Any) -> None:
        current_data = getattr(widget, "currentData", None)
        value = current_data() if callable(current_data) else getattr(widget, "currentText", lambda: "")()
        issues = state.update(field_name, value)
        binding.refresh(issues)

    connect(changed)
    binding.signal = signal
    return binding


__all__ = [
    "FieldBinding", "FieldRule", "FieldValidation", "FormSchema", "FormState",
    "ValidationIssue", "bind_combo_field", "bind_text_field", "validate_http_url",
]

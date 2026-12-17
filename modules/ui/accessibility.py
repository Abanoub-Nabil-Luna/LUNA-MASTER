"""Reusable accessibility contracts for VEIO's desktop Qt interface.

The module is deliberately import-safe without PySide6. Pure validation,
metadata normalization and report generation can run in headless CI; Qt is
loaded lazily only by adapters that receive real widgets.

The contract layer does not own business actions. It only makes controls
discoverable to keyboard, screen-reader and automation users.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, Mapping, Sequence
import re
import weakref


class AccessibilityError(ValueError):
    """Raised when a UI accessibility contract is incomplete or invalid."""


@dataclass(frozen=True, slots=True)
class AccessibilityContract:
    """Describes the accessible identity and interaction expectations of a widget.

    Names and descriptions are user-facing strings. Do not put private state,
    file contents, user messages or account data in these fields.
    """

    name: str
    description: str = ""
    tooltip: str = ""
    shortcut: str = ""
    status_tip: str = ""
    focusable: bool = True
    minimum_width: int = 0
    minimum_height: int = 0
    role: str = "control"
    tags: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        name = str(self.name or "").strip()
        if not name:
            raise AccessibilityError("accessible name must not be empty")
        if len(name) > 160:
            raise AccessibilityError("accessible name exceeds 160 characters")
        if len(str(self.description)) > 500:
            raise AccessibilityError("accessible description exceeds 500 characters")
        if len(str(self.tooltip)) > 300:
            raise AccessibilityError("tooltip exceeds 300 characters")
        if len(str(self.shortcut)) > 64:
            raise AccessibilityError("shortcut exceeds 64 characters")
        if self.minimum_width < 0 or self.minimum_height < 0:
            raise AccessibilityError("minimum dimensions cannot be negative")
        if self.minimum_width > 2000 or self.minimum_height > 2000:
            raise AccessibilityError("minimum dimensions exceed the safe limit")
        if not re.fullmatch(r"[a-z][a-z0-9_-]{0,31}", str(self.role)):
            raise AccessibilityError("role must be a short lowercase identifier")
        normalized = tuple(dict.fromkeys(str(tag).strip() for tag in self.tags if str(tag).strip()))
        if any(len(tag) > 40 for tag in normalized):
            raise AccessibilityError("accessibility tags are limited to 40 characters")
        object.__setattr__(self, "name", name)
        object.__setattr__(self, "tags", normalized)


@dataclass(frozen=True, slots=True)
class AccessibilityIssue:
    """One deterministic issue found while reviewing a widget."""

    code: str
    severity: str
    widget: str
    message: str
    remediation: str = ""

    def as_dict(self) -> dict[str, str]:
        return {
            "code": self.code,
            "severity": self.severity,
            "widget": self.widget,
            "message": self.message,
            "remediation": self.remediation,
        }


@dataclass(slots=True)
class ShortcutBinding:
    """Owns a QShortcut and its normalized identity for the lifetime of a window."""

    sequence: str
    shortcut: Any
    callback: Callable[[], Any]


_SHORTCUTS: "weakref.WeakKeyDictionary[Any, dict[str, ShortcutBinding]]" = weakref.WeakKeyDictionary()


def normalize_shortcut(sequence: str) -> str:
    """Normalize whitespace without changing key names or platform modifiers."""
    raw = str(sequence or "").strip()
    if any(ord(char) < 32 for char in raw):
        raise AccessibilityError("shortcut contains control characters")
    value = " ".join(raw.split())
    if not value:
        raise AccessibilityError("shortcut cannot be empty")
    if len(value) > 64:
        raise AccessibilityError("shortcut exceeds 64 characters")
    return value


def validate_contract(data: Mapping[str, Any]) -> AccessibilityContract:
    """Build a contract from a mapping while rejecting unknown keys."""
    allowed = {
        "name", "description", "tooltip", "shortcut", "status_tip",
        "focusable", "minimum_width", "minimum_height", "role", "tags",
    }
    unknown = set(data) - allowed
    if unknown:
        raise AccessibilityError("unknown accessibility fields: " + ", ".join(sorted(unknown)))
    name = str(data.get("name") or "").strip()
    if not name:
        raise AccessibilityError("accessible name is required")
    return AccessibilityContract(**{**dict(data), "name": name})


def apply_accessibility_contract(widget: Any, contract: AccessibilityContract) -> Any:
    """Apply accessible metadata to a Qt-like widget and return the same widget.

    This adapter uses capability checks so small test doubles and optional Qt
    versions remain supported. It never changes the widget's visible text.
    """
    if widget is None:
        raise AccessibilityError("widget is required")
    setters = (
        ("setAccessibleName", contract.name),
        ("setAccessibleDescription", contract.description),
        ("setToolTip", contract.tooltip or contract.description),
        ("setStatusTip", contract.status_tip or contract.description),
    )
    for method_name, value in setters:
        method = getattr(widget, method_name, None)
        if callable(method) and value:
            method(value)
    if contract.focusable:
        setter = getattr(widget, "setFocusPolicy", None)
        if callable(setter):
            try:
                from PySide6.QtCore import Qt
                setter(Qt.FocusPolicy.StrongFocus)
            except ImportError:
                # A Qt-free test double can still record the requested policy.
                setter("strong")
    if contract.minimum_width or contract.minimum_height:
        setter = getattr(widget, "setMinimumSize", None)
        if callable(setter):
            setter(contract.minimum_width, contract.minimum_height)
    return widget


def register_shortcut(
    owner: Any,
    sequence: str,
    callback: Callable[[], Any],
    *,
    context: Any = None,
    replace: bool = False,
) -> ShortcutBinding:
    """Register a window-owned shortcut and reject accidental duplicates.

    A binding is retained by its owner in a WeakKeyDictionary. The caller may
    also retain the returned object when it needs to disconnect the shortcut.
    """
    if owner is None:
        raise AccessibilityError("shortcut owner is required")
    if not callable(callback):
        raise AccessibilityError("shortcut callback must be callable")
    normalized = normalize_shortcut(sequence)
    bindings = _SHORTCUTS.setdefault(owner, {})
    previous = bindings.get(normalized)
    if previous is not None and not replace:
        raise AccessibilityError(f"shortcut already registered: {normalized}")
    try:
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QKeySequence, QShortcut
    except ImportError as error:
        raise AccessibilityError("PySide6 is required to register a live shortcut") from error
    shortcut = QShortcut(QKeySequence(normalized), owner)
    shortcut.setContext(context if context is not None else Qt.ShortcutContext.WindowShortcut)
    shortcut.activated.connect(callback)
    binding = ShortcutBinding(normalized, shortcut, callback)
    bindings[normalized] = binding
    if previous is not None:
        try:
            previous.shortcut.setEnabled(False)
            previous.shortcut.deleteLater()
        except Exception:
            pass
    return binding


def unregister_shortcut(owner: Any, sequence: str) -> bool:
    """Remove one registered shortcut; returns False when it was not present."""
    if owner is None:
        return False
    normalized = normalize_shortcut(sequence)
    bindings = _SHORTCUTS.get(owner)
    if not bindings or normalized not in bindings:
        return False
    binding = bindings.pop(normalized)
    try:
        binding.shortcut.setEnabled(False)
        binding.shortcut.deleteLater()
    except Exception:
        pass
    if not bindings:
        try:
            del _SHORTCUTS[owner]
        except KeyError:
            pass
    return True


def shortcut_snapshot(owner: Any) -> list[dict[str, str]]:
    """Return shortcut metadata only; callback and widget internals are omitted."""
    bindings = _SHORTCUTS.get(owner, {})
    return [
        {"sequence": item.sequence, "callback": getattr(item.callback, "__name__", "callback")}
        for item in sorted(bindings.values(), key=lambda row: row.sequence.casefold())
    ]


def set_tab_order(widgets: Iterable[Any]) -> int:
    """Set deterministic Qt tab order for a sequence of live widgets."""
    ordered = [widget for widget in widgets if widget is not None]
    if len({id(widget) for widget in ordered}) != len(ordered):
        raise AccessibilityError("tab order contains the same widget more than once")
    try:
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QWidget
    except ImportError as error:
        raise AccessibilityError("PySide6 is required to set live tab order") from error
    for widget in ordered:
        if not isinstance(widget, QWidget):
            raise AccessibilityError("tab order entries must be QWidget instances")
        widget.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    for first, second in zip(ordered, ordered[1:]):
        QWidget.setTabOrder(first, second)
    return len(ordered)


def _safe_call(obj: Any, name: str, default: Any = None) -> Any:
    method = getattr(obj, name, None)
    if not callable(method):
        return default
    try:
        return method()
    except Exception:
        return default


def widget_metadata(widget: Any) -> dict[str, Any]:
    """Read safe accessibility metadata without collecting visible content."""
    if widget is None:
        return {}
    meta = _safe_call(widget, "metaObject")
    class_name = _safe_call(meta, "className", None) if meta is not None else None
    geometry = _safe_call(widget, "geometry")
    width = _safe_call(geometry, "width", 0) if geometry is not None else 0
    height = _safe_call(geometry, "height", 0) if geometry is not None else 0
    focus_policy = _safe_call(widget, "focusPolicy")
    return {
        "class": str(class_name or type(widget).__name__),
        "object_name": str(_safe_call(widget, "objectName", "") or ""),
        "accessible_name": str(_safe_call(widget, "accessibleName", "") or ""),
        "accessible_description": str(_safe_call(widget, "accessibleDescription", "") or ""),
        "tooltip_present": bool(_safe_call(widget, "toolTip", "") or ""),
        "status_tip_present": bool(_safe_call(widget, "statusTip", "") or ""),
        "visible": bool(_safe_call(widget, "isVisible", False)),
        "enabled": bool(_safe_call(widget, "isEnabled", True)),
        "width": max(0, int(width or 0)),
        "height": max(0, int(height or 0)),
        "focus_policy": str(focus_policy) if focus_policy is not None else "",
    }


_ACTIONABLE_CLASS_NAMES = frozenset({
    "QAbstractButton", "QAction", "QCheckBox", "QComboBox", "QDateEdit",
    "QDateTimeEdit", "QDialogButtonBox", "QDoubleSpinBox", "QKeySequenceEdit",
    "QLineEdit", "QListView", "QListWidget", "QMenu", "QPlainTextEdit",
    "QPushButton", "QRadioButton", "QSlider", "QSpinBox", "QTabBar",
    "QTabWidget", "QTableView", "QTableWidget", "QTextEdit", "QTimeEdit",
    "QToolButton", "QTreeView", "QTreeWidget",
})


def _class_chain(widget: Any) -> set[str]:
    names = {type(widget).__name__}
    meta = _safe_call(widget, "metaObject")
    while meta is not None:
        name = _safe_call(meta, "className")
        if name:
            names.add(str(name))
        meta = _safe_call(meta, "superClass")
    return names


def _children(widget: Any) -> list[Any]:
    """Return descendants recursively without requiring a Qt type argument."""
    result: list[Any] = []
    seen = {id(widget)}
    pending = list(_safe_call(widget, "children", []) or [])
    while pending:
        child = pending.pop(0)
        if child is None or id(child) in seen:
            continue
        seen.add(id(child))
        result.append(child)
        pending.extend(_safe_call(child, "children", []) or [])
    return result


def audit_widget_tree(root: Any, *, minimum_target: int = 28) -> list[AccessibilityIssue]:
    """Audit actionable widgets for discoverability and usable target geometry.

    The audit records metadata only. It never reads line-edit contents, text
    browser documents, labels or accessible values.
    """
    if root is None:
        return [AccessibilityIssue("missing_root", "error", "<root>", "No root widget supplied.")]
    if not isinstance(minimum_target, int) or minimum_target < 0 or minimum_target > 200:
        raise AccessibilityError("minimum_target must be an integer from 0 to 200")
    nodes = [root, *_children(root)]
    issues: list[AccessibilityIssue] = []
    for widget in nodes:
        meta = widget_metadata(widget)
        classes = _class_chain(widget)
        if not classes.intersection(_ACTIONABLE_CLASS_NAMES):
            continue
        identity = meta["object_name"] or meta["class"]
        if not meta["accessible_name"]:
            issues.append(AccessibilityIssue(
                "missing_accessible_name", "warning", identity,
                "Interactive control has no explicit accessible name.",
                "Set a concise accessible name; icon-only controls must never rely on the icon alone.",
            ))
        if not meta["tooltip_present"] and not meta["status_tip_present"]:
            issues.append(AccessibilityIssue(
                "missing_help_text", "info", identity,
                "Interactive control has no tooltip or status help text.",
                "Add a short tooltip or status tip when the action is not self-evident.",
            ))
        if meta["width"] and meta["height"] and (
            meta["width"] < minimum_target or meta["height"] < minimum_target
        ):
            issues.append(AccessibilityIssue(
                "small_target", "warning", identity,
                f"Interactive target is smaller than {minimum_target}px in at least one dimension.",
                "Increase the hit area or provide a larger parent hit target without shrinking the visual icon.",
            ))
    return issues


def summarize_issues(issues: Sequence[AccessibilityIssue]) -> dict[str, Any]:
    """Return a stable, JSON-ready summary suitable for CI artifacts."""
    counts: dict[str, int] = {}
    for issue in issues:
        counts[issue.severity] = counts.get(issue.severity, 0) + 1
    return {
        "schema_version": 1,
        "issue_count": len(issues),
        "counts_by_severity": dict(sorted(counts.items())),
        "issues": [issue.as_dict() for issue in issues],
    }


def infer_accessible_name(widget: Any) -> str:
    """Infer a safe fallback name from visible label/help metadata only.

    The function intentionally never reads text-editor contents, selected
    values, model data, file contents or application state.
    """
    if widget is None:
        return ""
    existing = str(_safe_call(widget, "accessibleName", "") or "").strip()
    if existing:
        return existing[:160]
    classes = _class_chain(widget)
    # text() is safe only for controls whose text is their visible label.
    # Never call it on QLineEdit/QTextEdit/QPlainTextEdit or combo boxes:
    # those methods can return private user-entered content.
    label_classes = {
        "QAbstractButton", "QAction", "QCheckBox", "QGroupBox",
        "QPushButton", "QRadioButton", "QToolButton",
    }
    if classes.intersection(label_classes):
        candidate = str(_safe_call(widget, "text", "") or "").strip()
        if candidate:
            return candidate[:160]
    for method_name in ("placeholderText", "toolTip", "statusTip"):
        candidate = str(_safe_call(widget, method_name, "") or "").strip()
        if candidate:
            return candidate[:160]
    object_name = str(_safe_call(widget, "objectName", "") or "").strip()
    if not object_name:
        return ""
    words = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", object_name)
    words = re.sub(r"[_-]+", " ", words)
    words = " ".join(words.split())
    if words.casefold() in {
        "button", "widget", "frame", "label", "container", "page",
        "dialog", "layout", "panel", "unknown",
    }:
        return ""
    return words[:160]


def apply_fallback_accessibility(widget: Any) -> bool:
    """Set a missing accessible name from safe labels; never overwrite a name."""
    if widget is None or str(_safe_call(widget, "accessibleName", "") or "").strip():
        return False
    name = infer_accessible_name(widget)
    setter = getattr(widget, "setAccessibleName", None)
    if not name or not callable(setter):
        return False
    setter(name)
    description = str(
        _safe_call(widget, "toolTip", "") or _safe_call(widget, "statusTip", "") or ""
    ).strip()
    if description and description != name:
        set_description = getattr(widget, "setAccessibleDescription", None)
        if callable(set_description):
            set_description(description[:500])
    return True


def apply_label_buddy_accessibility(label: Any) -> bool:
    """Use a static QLabel buddy caption as the accessible name of its field."""
    if label is None or "QLabel" not in _class_chain(label):
        return False
    buddy = _safe_call(label, "buddy")
    caption = str(_safe_call(label, "text", "") or "").strip()
    setter = getattr(buddy, "setAccessibleName", None) if buddy is not None else None
    existing = str(_safe_call(buddy, "accessibleName", "") or "").strip() if buddy is not None else ""
    if not caption or not callable(setter) or existing:
        return False
    setter(caption[:160])
    description = str(
        _safe_call(buddy, "toolTip", "") or _safe_call(buddy, "statusTip", "") or ""
    ).strip()
    set_description = getattr(buddy, "setAccessibleDescription", None)
    if description and callable(set_description):
        set_description(description[:500])
    return True


def install_accessibility_autolabeler(root: Any) -> Any:
    """Install a lightweight Qt event filter that labels existing and new controls.

    Explicit names always win. The event filter only supplies a fallback from
    visible text, tooltip, placeholder or a meaningful objectName. It does not
    modify geometry, styles, shortcuts, focus order or action callbacks.
    """
    if root is None:
        return None
    try:
        from PySide6.QtCore import QEvent, QObject, QTimer
    except ImportError:
        return None

    class _AutoLabeler(QObject):
        def __init__(self, target: Any):
            super().__init__(target)
            self._root = target
            self._watched: set[int] = set()
            self.scan(target)

        def scan(self, target: Any) -> int:
            changed = 0
            for widget in [target, *_children(target)]:
                try:
                    identity = id(widget)
                    if identity not in self._watched:
                        install = getattr(widget, "installEventFilter", None)
                        if callable(install):
                            install(self)
                            self._watched.add(identity)
                    changed += int(apply_fallback_accessibility(widget))
                    changed += int(apply_label_buddy_accessibility(widget))
                except Exception:
                    continue
            return changed

        def eventFilter(self, watched: Any, event: Any) -> bool:
            try:
                event_type = event.type()
                if event_type == QEvent.Type.ChildAdded:
                    candidate = event.child()
                elif event_type == QEvent.Type.Show:
                    candidate = watched
                else:
                    candidate = None
                if candidate is not None:
                    QTimer.singleShot(0, lambda item=candidate: self.scan(item))
            except Exception:
                pass
            return False

    try:
        existing = getattr(root, "_veio_accessibility_labeler", None)
        if existing is not None:
            existing.scan(root)
            return existing
        manager = _AutoLabeler(root)
        setattr(root, "_veio_accessibility_labeler", manager)
        return manager
    except Exception:
        return None


__all__ = [
    "AccessibilityContract", "AccessibilityError", "AccessibilityIssue",
    "ShortcutBinding", "apply_accessibility_contract", "audit_widget_tree",
    "apply_fallback_accessibility", "apply_label_buddy_accessibility",
    "infer_accessible_name", "install_accessibility_autolabeler", "normalize_shortcut",
    "register_shortcut", "set_tab_order", "shortcut_snapshot",
    "summarize_issues", "unregister_shortcut",
    "validate_contract", "widget_metadata",
]

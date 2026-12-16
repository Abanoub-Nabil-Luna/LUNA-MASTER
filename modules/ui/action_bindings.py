"""Safe bindings between visible Qt controls and registered UI actions."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable
from weakref import ref as weakref_ref

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QWidget

from .accessibility import AccessibilityContract, apply_accessibility_contract
from .interaction_core import ActionDispatcher, ActionRegistry


class ActionBindingError(RuntimeError):
    """Raised when a widget cannot be bound to a registered action."""


@dataclass(slots=True)
class BindingRecord:
    action_id: str
    widget_ref: Any
    signal_name: str
    handler: Any
    original_enabled: bool | None
    original_tooltip: str | None
    original_accessible_name: str | None
    original_accessible_description: str | None
    disable_while_running: bool = True

    @property
    def widget(self) -> Any | None:
        return self.widget_ref()


class ActionBinder(QObject):
    """Bind QPushButton/QToolButton/QAction-like controls to the shared dispatcher.

    The binder keeps the original enabled state and accessible metadata so
    detaching a control does not leave the host widget modified.
    """

    binding_added = Signal(str, object)
    binding_removed = Signal(str)
    action_completed = Signal(str, object)
    action_failed = Signal(str, str, str)
    action_blocked = Signal(str, str)

    _SIGNAL_CANDIDATES = ("clicked", "triggered", "activated")

    def __init__(
        self,
        registry: ActionRegistry,
        dispatcher: ActionDispatcher,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self.registry = registry
        self.dispatcher = dispatcher
        self._records: dict[int, BindingRecord] = {}
        self._by_action: dict[str, set[int]] = {}
        self._closed = False
        dispatcher.action_finished.connect(self._on_finished)
        dispatcher.action_failed.connect(self._on_failed)
        dispatcher.action_blocked.connect(self._on_blocked)

    def bind(
        self,
        widget: Any,
        action_id: str,
        *,
        signal_name: str | None = None,
        tooltip: str | None = None,
        accessible_name: str | None = None,
        accessible_description: str | None = None,
        pass_signal_args: bool = False,
        disable_while_running: bool = True,
    ) -> BindingRecord:
        self._ensure_open()
        if widget is None:
            raise ActionBindingError("a widget is required")
        spec = self.registry.get(action_id)
        key = id(widget)
        if key in self._records:
            self.unbind(widget)

        resolved_name, signal = self._resolve_signal(widget, signal_name)
        original_enabled = self._read_enabled(widget)
        original_tooltip = self._read_text(widget, "toolTip")
        original_name = self._read_text(widget, "accessibleName")
        original_description = self._read_text(widget, "accessibleDescription")

        def invoke(*args: Any) -> None:
            record = self._records.get(key)
            if record is None or self._closed:
                return
            if record.disable_while_running:
                self._set_busy(record, True)
            if pass_signal_args:
                self.dispatcher.dispatch(action_id, *args)
            else:
                self.dispatcher.dispatch(action_id)

        try:
            signal.connect(invoke)
            if hasattr(widget, "setEnabled"):
                widget.setEnabled(bool(spec.enabled) and original_enabled is not False)
            selected_tooltip = tooltip
            if selected_tooltip is None and spec.shortcut:
                selected_tooltip = f"{spec.title} — {spec.shortcut}"
            elif selected_tooltip is None:
                selected_tooltip = spec.description or spec.title
            if selected_tooltip is not None and hasattr(widget, "setToolTip"):
                widget.setToolTip(str(selected_tooltip))
            if isinstance(widget, QWidget):
                apply_accessibility_contract(
                    widget,
                    AccessibilityContract(
                        name=accessible_name or spec.title,
                        description=accessible_description or spec.description,
                        tooltip=str(selected_tooltip or ""),
                        role="button",
                    ),
                )
            elif accessible_name and hasattr(widget, "setText"):
                widget.setText(str(accessible_name))
        except Exception as error:
            try:
                signal.disconnect(invoke)
            except Exception:
                pass
            self._restore_widget(
                widget, original_enabled, original_tooltip,
                original_name, original_description,
            )
            raise ActionBindingError(f"could not bind action {action_id}: {type(error).__name__}") from error

        try:
            widget_ref = weakref_ref(widget, lambda _ref, k=key: self._forget_key(k))
        except TypeError:
            signal.disconnect(invoke)
            self._restore_widget(
                widget, original_enabled, original_tooltip,
                original_name, original_description,
            )
            raise ActionBindingError("bound widgets must support weak references")

        record = BindingRecord(
            action_id=action_id,
            widget_ref=widget_ref,
            signal_name=resolved_name,
            handler=invoke,
            original_enabled=original_enabled,
            original_tooltip=original_tooltip,
            original_accessible_name=original_name,
            original_accessible_description=original_description,
            disable_while_running=bool(disable_while_running),
        )
        self._records[key] = record
        self._by_action.setdefault(action_id, set()).add(key)
        destroyed = getattr(widget, "destroyed", None)
        if hasattr(destroyed, "connect"):
            destroyed.connect(lambda *_args, k=key: self._forget_key(k))
        self.binding_added.emit(action_id, widget)
        return record

    def bind_many(
        self,
        bindings: Iterable[tuple[Any, str]],
        **options: Any,
    ) -> tuple[BindingRecord, ...]:
        """Bind a group atomically from the caller's perspective; roll back on error."""
        created: list[BindingRecord] = []
        try:
            for widget, action_id in bindings:
                created.append(self.bind(widget, action_id, **options))
        except Exception:
            for record in reversed(created):
                widget = record.widget
                if widget is not None:
                    self.unbind(widget)
            raise
        return tuple(created)

    def unbind(self, widget: Any) -> bool:
        record = self._records.get(id(widget))
        if record is None:
            return False
        signal = getattr(widget, record.signal_name, None)
        if hasattr(signal, "disconnect"):
            try:
                signal.disconnect(record.handler)
            except (RuntimeError, TypeError):
                pass
        self._restore_widget(
            widget, record.original_enabled, record.original_tooltip,
            record.original_accessible_name, record.original_accessible_description,
        )
        self._forget_key(id(widget), emit=True)
        return True

    def unbind_action(self, action_id: str) -> int:
        keys = tuple(self._by_action.get(str(action_id), ()))
        removed = 0
        for key in keys:
            record = self._records.get(key)
            widget = record.widget if record else None
            if widget is not None and self.unbind(widget):
                removed += 1
            else:
                self._forget_key(key, emit=True)
                removed += 1
        return removed

    def set_action_enabled(self, action_id: str, enabled: bool) -> int:
        spec = self.registry.update(action_id, enabled=bool(enabled))
        changed = 0
        for key in tuple(self._by_action.get(spec.action_id, ())):
            record = self._records.get(key)
            widget = record.widget if record else None
            if widget is not None and hasattr(widget, "setEnabled"):
                widget.setEnabled(bool(enabled) and record.original_enabled is not False)
                changed += 1
        return changed

    def snapshot(self) -> dict[str, Any]:
        items = []
        for record in tuple(self._records.values()):
            widget = record.widget
            if widget is None:
                continue
            items.append({
                "action_id": record.action_id,
                "signal": record.signal_name,
                "enabled": self._read_enabled(widget),
                "disable_while_running": record.disable_while_running,
            })
        return {"closed": self._closed, "binding_count": len(items), "bindings": items}

    def close(self) -> int:
        if self._closed:
            return 0
        removed = 0
        for key in tuple(self._records):
            record = self._records.get(key)
            widget = record.widget if record else None
            if widget is not None and self.unbind(widget):
                removed += 1
            else:
                self._forget_key(key)
                removed += 1
        self._closed = True
        try:
            self.dispatcher.action_finished.disconnect(self._on_finished)
            self.dispatcher.action_failed.disconnect(self._on_failed)
            self.dispatcher.action_blocked.disconnect(self._on_blocked)
        except (RuntimeError, TypeError):
            pass
        return removed

    def _resolve_signal(self, widget: Any, requested: str | None) -> tuple[str, Any]:
        candidates = (requested,) if requested else self._SIGNAL_CANDIDATES
        for name in candidates:
            signal = getattr(widget, name, None)
            if hasattr(signal, "connect") and hasattr(signal, "disconnect"):
                return str(name), signal
        raise ActionBindingError(
            "control has no connectable signal; specify clicked, triggered or activated"
        )

    @staticmethod
    def _read_enabled(widget: Any) -> bool | None:
        getter = getattr(widget, "isEnabled", None)
        return bool(getter()) if callable(getter) else None

    @staticmethod
    def _read_text(widget: Any, method: str) -> str | None:
        getter = getattr(widget, method, None)
        if not callable(getter):
            return None
        try:
            value = getter()
            return str(value) if value is not None else ""
        except Exception:
            return None

    @staticmethod
    def _restore_widget(
        widget: Any,
        enabled: bool | None,
        tooltip: str | None,
        accessible_name: str | None,
        accessible_description: str | None,
    ) -> None:
        if enabled is not None and hasattr(widget, "setEnabled"):
            widget.setEnabled(enabled)
        if tooltip is not None and hasattr(widget, "setToolTip"):
            widget.setToolTip(tooltip)
        if accessible_name is not None and hasattr(widget, "setAccessibleName"):
            widget.setAccessibleName(accessible_name)
        if accessible_description is not None and hasattr(widget, "setAccessibleDescription"):
            widget.setAccessibleDescription(accessible_description)

    @staticmethod
    def _set_busy(record: BindingRecord, busy: bool) -> None:
        widget = record.widget
        if widget is None:
            return
        setter = getattr(widget, "set_busy", None)
        if callable(setter):
            setter(bool(busy))
            if not busy and record.original_enabled is not None and hasattr(widget, "setEnabled"):
                widget.setEnabled(record.original_enabled)
        elif hasattr(widget, "setEnabled"):
            if busy:
                widget.setEnabled(False)
            elif record.original_enabled is not None:
                widget.setEnabled(record.original_enabled)

    def _on_finished(self, action_id: str, result: Any) -> None:
        self._finish_action(action_id)
        self.action_completed.emit(action_id, result)

    def _on_failed(self, action_id: str, error_type: str, message: str) -> None:
        self._finish_action(action_id)
        self.action_failed.emit(action_id, error_type, message)

    def _on_blocked(self, action_id: str, reason: str) -> None:
        self._finish_action(action_id)
        self.action_blocked.emit(action_id, reason)

    def _finish_action(self, action_id: str) -> None:
        for key in tuple(self._by_action.get(str(action_id), ())):
            record = self._records.get(key)
            if record is not None and record.disable_while_running:
                self._set_busy(record, False)

    def _forget_key(self, key: int, *, emit: bool = False) -> None:
        record = self._records.pop(key, None)
        if record is None:
            return
        keys = self._by_action.get(record.action_id)
        if keys is not None:
            keys.discard(key)
            if not keys:
                self._by_action.pop(record.action_id, None)
        if emit:
            self.binding_removed.emit(record.action_id)

    def _ensure_open(self) -> None:
        if self._closed:
            raise ActionBindingError("action binder is closed")


__all__ = ["ActionBinder", "ActionBindingError", "BindingRecord"]

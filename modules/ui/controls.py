"""Reusable, accessible interaction controls for VEIO's desktop UI.

Controls use object names and dynamic properties as styling hooks. They do not
embed palette colors or perform business operations; callbacks remain owned by
the pages and services that construct them.
"""
from __future__ import annotations

from typing import Any, Callable, Iterable, Sequence

from PySide6.QtCore import Qt, QSize, Signal, QTimer
from PySide6.QtWidgets import (
    QCheckBox, QFrame, QGridLayout, QHBoxLayout, QLabel,
    QLineEdit, QProgressBar, QPushButton, QScrollArea,
    QToolButton, QVBoxLayout, QWidget,
)

from .accessibility import AccessibilityContract, apply_accessibility_contract
from .interaction_core import ActionPhase, DebouncedInvoker


def _text(value: Any) -> str:
    return str(value if value is not None else "")


def _set_role(widget: QWidget, name: str, description: str = "", role: str = "group") -> QWidget:
    apply_accessibility_contract(
        widget,
        AccessibilityContract(
            name=name or widget.objectName() or widget.__class__.__name__,
            description=description,
            role=role,
            focusable=bool(widget.focusPolicy() != Qt.FocusPolicy.NoFocus),
        ),
    )
    return widget


class ActionButton(QPushButton):
    """Button with one consistent busy/disabled/success/failure lifecycle."""

    state_changed = Signal(str)

    def __init__(
        self, text: str = "", parent: QWidget | None = None, *,
        action_id: str = "", accessible_name: str = "",
        description: str = "", busy_text: str = "جارٍ التنفيذ…",
        success_text: str = "تم", error_text: str = "تعذر التنفيذ",
        reset_delay_ms: int = 1800,
    ) -> None:
        super().__init__(text, parent)
        self.setObjectName("veioActionButton")
        self._action_id = str(action_id or "")
        self._idle_text = _text(text)
        self._idle_description = str(description or accessible_name or self._idle_text)
        self._busy_text = _text(busy_text)
        self._success_text = _text(success_text)
        self._error_text = _text(error_text)
        self._phase = ActionPhase.IDLE
        self._reset_delay = max(0, int(reset_delay_ms))
        self._was_enabled = True
        self._reset_timer = QTimer(self)
        self._reset_timer.setSingleShot(True)
        self._reset_timer.timeout.connect(self.reset_state)
        _set_role(self, accessible_name or self._idle_text, description, "action")
        self.setProperty("phase", self._phase.value)

    @property
    def action_id(self) -> str:
        return self._action_id

    def phase(self) -> ActionPhase:
        return self._phase

    def set_busy(self, busy: bool, text: str | None = None) -> None:
        if busy:
            self._enter_phase(ActionPhase.RUNNING, text or self._busy_text)
        elif self._phase is ActionPhase.RUNNING:
            self.reset_state()

    def set_phase(self, phase: ActionPhase | str, detail: str = "") -> None:
        phase = ActionPhase(phase)
        if phase is ActionPhase.IDLE:
            self.reset_state()
            return
        labels = {
            ActionPhase.QUEUED: detail or "في قائمة الانتظار…",
            ActionPhase.RUNNING: detail or self._busy_text,
            ActionPhase.SUCCEEDED: detail or self._success_text,
            ActionPhase.FAILED: detail or self._error_text,
            ActionPhase.CANCELLED: detail or "تم الإلغاء",
            ActionPhase.BLOCKED: detail or "غير متاح",
        }
        self._enter_phase(phase, labels[phase])
        if phase in (ActionPhase.SUCCEEDED, ActionPhase.FAILED, ActionPhase.CANCELLED):
            self._reset_timer.start(self._reset_delay)

    def _enter_phase(self, phase: ActionPhase, label: str) -> None:
        if self._phase is ActionPhase.IDLE and phase is not ActionPhase.IDLE:
            self._was_enabled = self.isEnabled()
        self._reset_timer.stop()
        self._phase = phase
        self.setText(label)
        self.setProperty("phase", phase.value)
        busy = phase in (ActionPhase.QUEUED, ActionPhase.RUNNING)
        self.setEnabled(False if busy or phase is ActionPhase.BLOCKED else self._was_enabled)
        self.setAccessibleDescription(label)
        self.style().unpolish(self)
        self.style().polish(self)
        self.state_changed.emit(phase.value)

    def reset_state(self) -> None:
        self._reset_timer.stop()
        self._phase = ActionPhase.IDLE
        self.setText(self._idle_text)
        self.setProperty("phase", ActionPhase.IDLE.value)
        self.setEnabled(self._was_enabled)
        self.setAccessibleDescription(self._idle_description)
        self.style().unpolish(self)
        self.style().polish(self)
        self.state_changed.emit(ActionPhase.IDLE.value)


class IconActionButton(QToolButton):
    """Compact icon-only action with explicit accessible naming."""

    def __init__(
        self, name: str, parent: QWidget | None = None, *,
        description: str = "", tooltip: str = "", checkable: bool = False,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("veioIconAction")
        self.setAutoRaise(True)
        self.setCheckable(bool(checkable))
        if tooltip:
            self.setToolTip(tooltip)
        _set_role(self, name, description or tooltip, "action")


class ToggleChip(QToolButton):
    """Pill-like checkable option for filters and composer preferences."""

    toggled_value = Signal(bool)

    def __init__(
        self, text: str, parent: QWidget | None = None, *,
        accessible_name: str = "", description: str = "",
        checked: bool = False,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("veioToggleChip")
        self.setText(_text(text))
        self.setCheckable(True)
        self.setChecked(bool(checked))
        self.setAutoRaise(True)
        self.setProperty("selected", bool(checked))
        self.toggled.connect(self._sync_selected)
        self.toggled.connect(self.toggled_value)
        _set_role(self, accessible_name or text, description, "toggle")

    def _sync_selected(self, checked: bool) -> None:
        self.setProperty("selected", bool(checked))
        self.style().unpolish(self)
        self.style().polish(self)


class SearchField(QFrame):
    """Search input with debounced query, clear and submit semantics."""

    query_changed = Signal(str)
    submitted = Signal(str)
    cleared = Signal()

    def __init__(
        self, placeholder: str = "ابحث…", parent: QWidget | None = None, *,
        delay_ms: int = 220, accessible_name: str = "بحث",
        description: str = "", clear_button: bool = True,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("veioSearchField")
        self.setFrameShape(QFrame.Shape.NoFrame)
        self._line = QLineEdit(self)
        self._line.setObjectName("veioSearchInput")
        self._line.setPlaceholderText(_text(placeholder))
        self._line.setClearButtonEnabled(bool(clear_button))
        _set_role(self._line, accessible_name, description or placeholder, "search")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._line, 1)
        self._debounce = DebouncedInvoker(self.query_changed.emit, delay_ms, self)
        self._line.textChanged.connect(self._on_text_changed)
        self._line.returnPressed.connect(self._submit)
        self._line.textChanged.connect(self._sync_empty)
        self._last_query = ""

    @property
    def input(self) -> QLineEdit:
        return self._line

    def text(self) -> str:
        return self._line.text()

    def setText(self, value: str) -> None:
        self._line.setText(_text(value))

    def set_placeholder(self, value: str) -> None:
        self._line.setPlaceholderText(_text(value))

    def set_focus(self) -> None:
        self._line.setFocus()

    def clear(self) -> None:
        had_text = bool(self._line.text())
        self._line.clear()
        self._debounce.cancel()
        if had_text:
            self.query_changed.emit("")

    def flush(self) -> None:
        self._debounce.flush()

    def _on_text_changed(self, value: str) -> None:
        previous, self._last_query = self._last_query, value
        if previous and not value:
            self.cleared.emit()
        self._debounce.submit(value)

    def _submit(self) -> None:
        self._debounce.flush()
        self.submitted.emit(self._line.text())

    def _sync_empty(self, value: str) -> None:
        self.setProperty("empty", not bool(value))
        self.style().unpolish(self)
        self.style().polish(self)


class FilterBar(QFrame):
    """A horizontally arranged set of mutually-exclusive or multi-select chips."""

    selection_changed = Signal(object)

    def __init__(
        self, options: Iterable[tuple[str, str]], parent: QWidget | None = None, *,
        exclusive: bool = False, selected: Iterable[str] = (),
        accessible_name: str = "عوامل التصفية",
    ) -> None:
        super().__init__(parent)
        self.setObjectName("veioFilterBar")
        self._exclusive = bool(exclusive)
        self._buttons: dict[str, ToggleChip] = {}
        self._selected = set(str(item) for item in selected)
        if self._exclusive and len(self._selected) > 1:
            raise ValueError("exclusive filter bar accepts one selection")
        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(6)
        for key, label in options:
            key = str(key)
            if key in self._buttons:
                raise ValueError(f"duplicate filter key: {key}")
            button = ToggleChip(label, self, checked=key in self._selected)
            button.setProperty("filterKey", key)
            button.toggled.connect(lambda checked, item=key: self._toggle(item, checked))
            self._buttons[key] = button
            self._layout.addWidget(button)
        self._layout.addStretch(1)
        unknown = self._selected.difference(self._buttons)
        if unknown:
            raise KeyError(", ".join(sorted(unknown)))
        _set_role(self, accessible_name, "اختيار مرشح واحد أو أكثر", "group")
        self._apply_exclusive_state()

    def selected(self) -> tuple[str, ...]:
        return tuple(key for key in self._buttons if key in self._selected)

    def set_selected(self, keys: Iterable[str], *, emit: bool = True) -> None:
        requested = set(str(key) for key in keys)
        unknown = requested.difference(self._buttons)
        if unknown:
            raise KeyError(", ".join(sorted(unknown)))
        if self._exclusive and len(requested) > 1:
            raise ValueError("exclusive filter bar accepts one selection")
        self._selected = requested
        for key, button in self._buttons.items():
            button.blockSignals(True)
            button.setChecked(key in requested)
            button.blockSignals(False)
        self._apply_exclusive_state()
        if emit:
            self.selection_changed.emit(self.selected())

    def clear(self) -> None:
        self.set_selected(())

    def _toggle(self, key: str, checked: bool) -> None:
        if checked:
            if self._exclusive:
                self._selected = {key}
            else:
                self._selected.add(key)
        else:
            self._selected.discard(key)
        self._apply_exclusive_state()
        self.selection_changed.emit(self.selected())

    def _apply_exclusive_state(self) -> None:
        if not self._exclusive:
            return
        for key, button in self._buttons.items():
            button.blockSignals(True)
            button.setChecked(key in self._selected)
            button.blockSignals(False)


class StatusBadge(QLabel):
    """Small status label with semantic state instead of embedded colors."""

    def __init__(
        self, text: str = "", parent: QWidget | None = None, *,
        status: str = "neutral", accessible_name: str = "",
    ) -> None:
        super().__init__(text, parent)
        self.setObjectName("veioStatusBadge")
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setProperty("status", str(status or "neutral"))
        _set_role(self, accessible_name or text or "الحالة", text, "status")

    def set_status(self, status: str, text: str | None = None) -> None:
        self.setProperty("status", str(status or "neutral"))
        if text is not None:
            self.setText(_text(text))
        self.setAccessibleName(self.text() or "الحالة")
        self.setAccessibleDescription(self.text())
        self.style().unpolish(self)
        self.style().polish(self)


class SectionHeader(QWidget):
    """Consistent title/subtitle/action row for workspace sections."""

    def __init__(
        self, title: str, subtitle: str = "", parent: QWidget | None = None, *,
        actions: Sequence[QWidget] = (),
    ) -> None:
        super().__init__(parent)
        self.setObjectName("veioSectionHeader")
        self.title_label = QLabel(_text(title), self)
        self.title_label.setObjectName("veioSectionTitle")
        self.subtitle_label = QLabel(_text(subtitle), self)
        self.subtitle_label.setObjectName("veioSectionSubtitle")
        self.subtitle_label.setWordWrap(True)
        self.subtitle_label.setVisible(bool(subtitle))
        text_layout = QVBoxLayout()
        text_layout.setContentsMargins(0, 0, 0, 0)
        text_layout.setSpacing(3)
        text_layout.addWidget(self.title_label)
        text_layout.addWidget(self.subtitle_label)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(text_layout, 1)
        for action in actions:
            layout.addWidget(action)
        _set_role(self, title, subtitle, "group")

    def set_title(self, title: str) -> None:
        self.title_label.setText(_text(title))
        self.setAccessibleName(_text(title))

    def set_subtitle(self, subtitle: str) -> None:
        self.subtitle_label.setText(_text(subtitle))
        self.subtitle_label.setVisible(bool(subtitle))


class EmptyState(QFrame):
    """Reusable empty-state surface with optional primary action."""

    action_requested = Signal()

    def __init__(
        self, title: str, message: str = "", parent: QWidget | None = None, *,
        icon_text: str = "", action_text: str = "",
        accessible_name: str = "",
    ) -> None:
        super().__init__(parent)
        self.setObjectName("veioEmptyState")
        self.title_label = QLabel(_text(title), self)
        self.title_label.setObjectName("veioEmptyStateTitle")
        self.message_label = QLabel(_text(message), self)
        self.message_label.setObjectName("veioEmptyStateMessage")
        self.message_label.setWordWrap(True)
        self.icon_label = QLabel(_text(icon_text), self)
        self.icon_label.setObjectName("veioEmptyStateIcon")
        self.icon_label.setVisible(bool(icon_text))
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(10)
        layout.addWidget(self.icon_label, 0, Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(self.title_label, 0, Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(self.message_label, 0, Qt.AlignmentFlag.AlignHCenter)
        self.action_button = ActionButton(action_text, self) if action_text else None
        if self.action_button is not None:
            self.action_button.clicked.connect(self.action_requested)
            layout.addWidget(self.action_button, 0, Qt.AlignmentFlag.AlignHCenter)
        _set_role(self, accessible_name or title, message, "group")

    def set_content(self, title: str, message: str = "") -> None:
        self.title_label.setText(_text(title))
        self.message_label.setText(_text(message))
        self.setAccessibleName(_text(title))
        self.setAccessibleDescription(_text(message))


class ErrorState(EmptyState):
    """Error surface with retry semantics and a non-sensitive diagnostic code."""

    retry_requested = Signal()

    def __init__(
        self, title: str = "تعذر تحميل المحتوى", message: str = "",
        parent: QWidget | None = None, *, retry_text: str = "إعادة المحاولة",
        error_code: str = "",
    ) -> None:
        super().__init__(title, message, parent, icon_text="!", action_text=retry_text)
        self.setObjectName("veioErrorState")
        self.error_code = str(error_code or "")
        if self.action_button is not None:
            try:
                self.action_requested.disconnect()
            except (RuntimeError, TypeError):
                pass
            self.action_button.clicked.disconnect()
            self.action_button.clicked.connect(self.retry_requested)

    def set_error(self, message: str, *, code: str = "") -> None:
        self.set_content("تعذر تحميل المحتوى", message)
        self.error_code = str(code or "")


class LoadingState(QFrame):
    """Accessible loading state that supports indeterminate and determinate work."""

    def __init__(
        self, message: str = "جارٍ التحميل…", parent: QWidget | None = None, *,
        accessible_name: str = "حالة التحميل",
    ) -> None:
        super().__init__(parent)
        self.setObjectName("veioLoadingState")
        self.label = QLabel(_text(message), self)
        self.label.setObjectName("veioLoadingMessage")
        self.progress = QProgressBar(self)
        self.progress.setObjectName("veioLoadingProgress")
        self.progress.setRange(0, 0)
        self.progress.setTextVisible(False)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.addWidget(self.label)
        layout.addWidget(self.progress)
        _set_role(self, accessible_name, message, "status")

    def set_progress(self, current: int, total: int, message: str = "") -> None:
        total = max(0, int(total))
        current = max(0, int(current))
        if total <= 0:
            self.progress.setRange(0, 0)
        else:
            self.progress.setRange(0, total)
            self.progress.setValue(min(current, total))
        if message:
            self.label.setText(_text(message))
            self.setAccessibleDescription(_text(message))


class MetricCard(QFrame):
    """One compact metric with a semantic trend state."""

    def __init__(
        self, title: str, value: Any, parent: QWidget | None = None, *,
        detail: str = "", trend: str = "neutral",
    ) -> None:
        super().__init__(parent)
        self.setObjectName("veioMetricCard")
        self.title_label = QLabel(_text(title), self)
        self.title_label.setObjectName("veioMetricTitle")
        self.value_label = QLabel(_text(value), self)
        self.value_label.setObjectName("veioMetricValue")
        self.detail_label = QLabel(_text(detail), self)
        self.detail_label.setObjectName("veioMetricDetail")
        self.detail_label.setWordWrap(True)
        self.detail_label.setVisible(bool(detail))
        self.setProperty("trend", str(trend))
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(5)
        layout.addWidget(self.title_label)
        layout.addWidget(self.value_label)
        layout.addWidget(self.detail_label)
        _set_role(self, title, f"{value}. {detail}", "group")

    def set_value(self, value: Any, detail: str | None = None, trend: str | None = None) -> None:
        self.value_label.setText(_text(value))
        if detail is not None:
            self.detail_label.setText(_text(detail))
            self.detail_label.setVisible(bool(detail))
        if trend is not None:
            self.setProperty("trend", str(trend))
        self.setAccessibleDescription(f"{value}. {detail or self.detail_label.text()}")
        self.style().unpolish(self)
        self.style().polish(self)


class InfoCard(QFrame):
    """Non-clickable information panel with optional footer widget."""

    def __init__(
        self, title: str, body: str = "", parent: QWidget | None = None, *,
        footer: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("veioInfoCard")
        self.title_label = QLabel(_text(title), self)
        self.title_label.setObjectName("veioInfoCardTitle")
        self.body_label = QLabel(_text(body), self)
        self.body_label.setObjectName("veioInfoCardBody")
        self.body_label.setWordWrap(True)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(8)
        layout.addWidget(self.title_label)
        layout.addWidget(self.body_label)
        if footer is not None:
            layout.addWidget(footer)
        _set_role(self, title, body, "group")

    def set_body(self, body: str) -> None:
        self.body_label.setText(_text(body))
        self.setAccessibleDescription(_text(body))


class ListRow(QFrame):
    """Keyboard-focusable row with primary/secondary text and optional actions."""

    activated = Signal()
    checked_changed = Signal(bool)

    def __init__(
        self, title: str, subtitle: str = "", parent: QWidget | None = None, *,
        checkable: bool = False, checked: bool = False,
        actions: Sequence[QWidget] = (),
    ) -> None:
        super().__init__(parent)
        self.setObjectName("veioListRow")
        self.setProperty("selected", bool(checked))
        self._checkable = bool(checkable)
        self.title_label = QLabel(_text(title), self)
        self.title_label.setObjectName("veioListRowTitle")
        self.subtitle_label = QLabel(_text(subtitle), self)
        self.subtitle_label.setObjectName("veioListRowSubtitle")
        self.subtitle_label.setWordWrap(True)
        self.subtitle_label.setVisible(bool(subtitle))
        self.check = QCheckBox(self) if checkable else None
        if self.check is not None:
            self.check.setChecked(bool(checked))
            self.check.toggled.connect(self._on_checked)
        text_layout = QVBoxLayout()
        text_layout.setContentsMargins(0, 0, 0, 0)
        text_layout.addWidget(self.title_label)
        text_layout.addWidget(self.subtitle_label)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 9, 12, 9)
        if self.check is not None:
            layout.addWidget(self.check)
        layout.addLayout(text_layout, 1)
        for action in actions:
            layout.addWidget(action)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        _set_role(self, title, subtitle, "listitem")

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self.rect().contains(event.position().toPoint()):
            self.activated.emit()
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event) -> None:
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self.activated.emit()
            event.accept()
            return
        super().keyPressEvent(event)

    def _on_checked(self, checked: bool) -> None:
        self.setProperty("selected", bool(checked))
        self.style().unpolish(self)
        self.style().polish(self)
        self.checked_changed.emit(bool(checked))


class SegmentedControl(QWidget):
    """Accessible single-choice segmented control with stable option IDs."""

    selection_changed = Signal(str)

    def __init__(
        self, options: Iterable[tuple[str, str]], parent: QWidget | None = None, *,
        selected: str = "", accessible_name: str = "اختيار",
    ) -> None:
        super().__init__(parent)
        self.setObjectName("veioSegmentedControl")
        self._buttons: dict[str, QToolButton] = {}
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)
        for key, label in options:
            key = str(key)
            if key in self._buttons:
                raise ValueError(f"duplicate segment id: {key}")
            button = QToolButton(self)
            button.setObjectName("veioSegment")
            button.setText(_text(label))
            button.setCheckable(True)
            button.setAutoRaise(True)
            button.setProperty("segmentId", key)
            button.toggled.connect(lambda checked, item=key: self._toggle(item, checked))
            self._buttons[key] = button
            layout.addWidget(button)
        if selected and selected not in self._buttons:
            raise KeyError(selected)
        self._selected = selected
        self._apply_selection()
        _set_role(self, accessible_name, "اختر قيمة واحدة", "group")

    def selected(self) -> str:
        return self._selected

    def set_selected(self, key: str, *, emit: bool = True) -> None:
        key = str(key)
        if key not in self._buttons:
            raise KeyError(key)
        changed = key != self._selected
        self._selected = key
        self._apply_selection()
        if emit and changed:
            self.selection_changed.emit(key)

    def _toggle(self, key: str, checked: bool) -> None:
        if checked:
            self.set_selected(key)

    def _apply_selection(self) -> None:
        for key, button in self._buttons.items():
            button.blockSignals(True)
            button.setChecked(key == self._selected)
            button.setProperty("selected", key == self._selected)
            button.blockSignals(False)
            button.style().unpolish(button)
            button.style().polish(button)


class ProgressMeter(QFrame):
    """Determinate progress with readable count and optional cancellation."""

    cancel_requested = Signal()

    def __init__(
        self, title: str = "", parent: QWidget | None = None, *,
        cancel_text: str = "إلغاء",
    ) -> None:
        super().__init__(parent)
        self.setObjectName("veioProgressMeter")
        self.title_label = QLabel(_text(title), self)
        self.title_label.setObjectName("veioProgressTitle")
        self.progress = QProgressBar(self)
        self.progress.setObjectName("veioProgressBar")
        self.detail_label = QLabel("", self)
        self.detail_label.setObjectName("veioProgressDetail")
        self.cancel_button = ActionButton(cancel_text, self)
        self.cancel_button.clicked.connect(self.cancel_requested)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        header = QHBoxLayout()
        header.addWidget(self.title_label, 1)
        header.addWidget(self.cancel_button)
        layout.addLayout(header)
        layout.addWidget(self.progress)
        layout.addWidget(self.detail_label)
        self.set_progress(0, 0)
        _set_role(self, title or "التقدم", "متابعة العملية وإمكانية إلغائها", "status")

    def set_progress(self, current: int, total: int, message: str = "") -> None:
        total = max(0, int(total))
        current = max(0, int(current))
        if total == 0:
            self.progress.setRange(0, 0)
            count = "جارٍ التنفيذ"
        else:
            current = min(current, total)
            self.progress.setRange(0, total)
            self.progress.setValue(current)
            count = f"{current} / {total}"
        self.detail_label.setText(" — ".join(x for x in (count, _text(message)) if x))
        self.setAccessibleDescription(self.detail_label.text())

    def set_cancellable(self, enabled: bool) -> None:
        self.cancel_button.setVisible(bool(enabled))


class CopyableValue(QFrame):
    """Read-only value with explicit copy action and accessible feedback."""

    copied = Signal(str)

    def __init__(
        self, value: str, parent: QWidget | None = None, *,
        label: str = "نسخ القيمة", mask: bool = False,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("veioCopyableValue")
        self._value = _text(value)
        self._masked = bool(mask)
        self.value_label = QLabel(self._display_value(), self)
        self.value_label.setObjectName("veioCopyableText")
        self.value_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.copy_button = ActionButton(label, self, success_text="تم النسخ")
        self.copy_button.clicked.connect(self._copy)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 6, 8, 6)
        layout.addWidget(self.value_label, 1)
        layout.addWidget(self.copy_button)
        _set_role(self, "قيمة قابلة للنسخ", "استخدم زر النسخ لنسخ القيمة", "group")

    def value(self) -> str:
        return self._value

    def set_value(self, value: str) -> None:
        self._value = _text(value)
        self.value_label.setText(self._display_value())

    def set_masked(self, masked: bool) -> None:
        self._masked = bool(masked)
        self.value_label.setText(self._display_value())

    def _display_value(self) -> str:
        return "•" * min(len(self._value), 48) if self._masked else self._value

    def _copy(self) -> None:
        from PySide6.QtWidgets import QApplication
        clipboard = QApplication.clipboard()
        clipboard.setText(self._value)
        self.copy_button.set_phase(ActionPhase.SUCCEEDED)
        self.copied.emit(self._value)


class DisclosureCard(QFrame):
    """Collapsible card that preserves content ownership and expanded state."""

    expanded_changed = Signal(bool)

    def __init__(
        self, title: str, content: QWidget, parent: QWidget | None = None, *,
        expanded: bool = False, description: str = "",
    ) -> None:
        super().__init__(parent)
        self.setObjectName("veioDisclosureCard")
        self._content = content
        self.header = QToolButton(self)
        self.header.setObjectName("veioDisclosureHeader")
        self.header.setText(_text(title))
        self.header.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.header.setArrowType(Qt.ArrowType.DownArrow if expanded else Qt.ArrowType.RightArrow)
        self.header.setCheckable(True)
        self.header.setChecked(bool(expanded))
        self.header.toggled.connect(self.set_expanded)
        self.body = QFrame(self)
        self.body.setObjectName("veioDisclosureBody")
        body_layout = QVBoxLayout(self.body)
        body_layout.setContentsMargins(12, 8, 12, 12)
        body_layout.addWidget(content)
        self.body.setVisible(bool(expanded))
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.header)
        layout.addWidget(self.body)
        _set_role(self, title, description, "group")

    def expanded(self) -> bool:
        return self.header.isChecked()

    def set_expanded(self, expanded: bool) -> None:
        expanded = bool(expanded)
        self.header.blockSignals(True)
        self.header.setChecked(expanded)
        self.header.setArrowType(Qt.ArrowType.DownArrow if expanded else Qt.ArrowType.RightArrow)
        self.header.blockSignals(False)
        self.body.setVisible(expanded)
        self.expanded_changed.emit(expanded)


class FieldRow(QFrame):
    """Field wrapper with persistent hint and separately announced validation."""

    def __init__(
        self, label: str, field: QWidget, parent: QWidget | None = None, *,
        hint: str = "", error: str = "", required: bool = False,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("veioFieldRow")
        self.label = QLabel(_text(label) + (" *" if required else ""), self)
        self.label.setObjectName("veioFieldLabel")
        self.hint_label = QLabel(_text(hint), self)
        self.hint_label.setObjectName("veioFieldHint")
        self.hint_label.setWordWrap(True)
        self.hint_label.setVisible(bool(hint))
        self.error_label = QLabel(_text(error), self)
        self.error_label.setObjectName("veioFieldError")
        self.error_label.setWordWrap(True)
        self.error_label.setVisible(bool(error))
        self.field = field
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        layout.addWidget(self.label)
        layout.addWidget(field)
        layout.addWidget(self.hint_label)
        layout.addWidget(self.error_label)
        if hasattr(field, "setAccessibleName") and not field.accessibleName():
            field.setAccessibleName(_text(label))
        if hasattr(field, "setAccessibleDescription"):
            field.setAccessibleDescription(_text(hint))
        self.label.setBuddy(field)
        _set_role(self, label, hint, "group")

    def set_error(self, message: str) -> None:
        value = _text(message)
        self.error_label.setText(value)
        self.error_label.setVisible(bool(value))
        self.field.setProperty("invalid", bool(value))
        if hasattr(self.field, "setAccessibleDescription"):
            base = self.hint_label.text()
            self.field.setAccessibleDescription(" — ".join(x for x in (base, value) if x))
        self.field.style().unpolish(self.field)
        self.field.style().polish(self.field)

    def set_hint(self, message: str) -> None:
        value = _text(message)
        self.hint_label.setText(value)
        self.hint_label.setVisible(bool(value))


class ScrollableChipGroup(QScrollArea):
    """Compact horizontal chip group with predictable scroll behavior."""

    def __init__(self, chips: Iterable[QWidget], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("veioScrollableChipGroup")
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._body = QWidget(self)
        self._layout = QHBoxLayout(self._body)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(6)
        for chip in chips:
            self._layout.addWidget(chip)
        self._layout.addStretch(1)
        self.setWidget(self._body)
        _set_role(self, "مجموعة خيارات", "مرّر أفقيًا للوصول إلى كل الخيارات", "group")

    def add_chip(self, chip: QWidget) -> None:
        self._layout.insertWidget(max(0, self._layout.count() - 1), chip)


class ResponsiveGrid(QWidget):
    """Grid helper that recomputes columns from available width and cell minimum."""

    def __init__(
        self, parent: QWidget | None = None, *,
        min_cell_width: int = 220, spacing: int = 12, max_columns: int = 4,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("veioResponsiveGrid")
        self._min_cell_width = max(80, int(min_cell_width))
        self._max_columns = max(1, int(max_columns))
        self._spacing = max(0, int(spacing))
        self._items: list[QWidget] = []
        self._grid = QGridLayout(self)
        self._grid.setContentsMargins(0, 0, 0, 0)
        self._grid.setHorizontalSpacing(self._spacing)
        self._grid.setVerticalSpacing(self._spacing)
        self._columns = 1
        _set_role(self, "شبكة عناصر", "تتكيف الأعمدة مع مساحة النافذة", "group")

    def add_item(self, widget: QWidget) -> None:
        if widget in self._items:
            return
        self._items.append(widget)
        self._relayout()

    def remove_item(self, widget: QWidget) -> bool:
        if widget not in self._items:
            return False
        self._items.remove(widget)
        self._grid.removeWidget(widget)
        widget.setParent(None)
        self._relayout()
        return True

    def clear_items(self, *, delete: bool = False) -> None:
        while self._grid.count():
            item = self._grid.takeAt(0)
            widget = item.widget()
            if widget is None:
                continue
            if delete:
                widget.deleteLater()
            else:
                widget.setParent(None)
        self._items.clear()

    def columns(self) -> int:
        return self._columns

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._relayout()

    def _relayout(self) -> None:
        width = max(1, self.contentsRect().width())
        columns = max(1, min(
            self._max_columns,
            (width + self._spacing) // (self._min_cell_width + self._spacing),
        ))
        if columns == self._columns and self._grid.count() == len(self._items):
            return
        self._columns = columns
        while self._grid.count():
            item = self._grid.takeAt(0)
            if item.widget() is not None:
                item.widget().setParent(self)
        for index, widget in enumerate(self._items):
            self._grid.addWidget(widget, index // columns, index % columns)


__all__ = [
    "ActionButton", "CopyableValue", "DisclosureCard", "EmptyState",
    "ErrorState", "FieldRow", "FilterBar", "IconActionButton", "InfoCard",
    "ListRow", "LoadingState", "MetricCard", "ProgressMeter",
    "ResponsiveGrid", "SearchField", "SectionHeader", "SegmentedControl",
    "ScrollableChipGroup", "StatusBadge", "ToggleChip",
]

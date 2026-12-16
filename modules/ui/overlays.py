"""Modal, toast and progress overlays shared by VEIO desktop pages.

These primitives own visual lifecycle only. Confirmations return a decision;
they never perform or authorize the underlying operation themselves.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from time import monotonic
from enum import Enum
from typing import Any

from PySide6.QtCore import Qt, QTimer, Signal, QObject, QEvent
from PySide6.QtWidgets import (
    QCheckBox, QDialog, QDialogButtonBox, QFrame, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QVBoxLayout, QWidget,
)

from .accessibility import AccessibilityContract, apply_accessibility_contract
from .controls import ActionButton, ProgressMeter, StatusBadge


class ToastLevel(str, Enum):
    INFO = "info"
    SUCCESS = "success"
    WARNING = "warning"
    ERROR = "error"


@dataclass(frozen=True, slots=True)
class ToastMessage:
    toast_id: str
    title: str
    message: str = ""
    level: ToastLevel = ToastLevel.INFO
    duration_ms: int = 4200
    action_label: str = ""
    created_at: float = field(default_factory=monotonic, compare=False)


class ToastCard(QFrame):
    """One transient message with pause-on-hover and optional action."""

    dismissed = Signal(str)
    action_triggered = Signal(str)

    def __init__(self, message: ToastMessage, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.message = message
        self.setObjectName("veioToastCard")
        self.setProperty("level", message.level.value)
        self.title_label = QLabel(message.title, self)
        self.title_label.setObjectName("veioToastTitle")
        self.body_label = QLabel(message.message, self)
        self.body_label.setObjectName("veioToastMessage")
        self.body_label.setWordWrap(True)
        self.body_label.setVisible(bool(message.message))
        self.level_badge = StatusBadge(message.level.value, self, status=message.level.value)
        self.close_button = QPushButton("×", self)
        self.close_button.setObjectName("veioToastDismiss")
        self.close_button.setFixedWidth(32)
        self.close_button.setToolTip("إغلاق الإشعار")
        self.close_button.clicked.connect(self.dismiss)
        self.action_button = ActionButton(message.action_label, self) if message.action_label else None
        if self.action_button is not None:
            self.action_button.clicked.connect(lambda: self.action_triggered.emit(message.toast_id))
        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        top.addWidget(self.level_badge)
        top.addWidget(self.title_label, 1)
        top.addWidget(self.close_button)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(6)
        layout.addLayout(top)
        layout.addWidget(self.body_label)
        if self.action_button is not None:
            layout.addWidget(self.action_button)
        self._remaining = max(0, int(message.duration_ms))
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.dismiss)
        if self._remaining:
            self._timer.start(self._remaining)
        self.installEventFilter(self)
        apply_accessibility_contract(
            self,
            AccessibilityContract(
                name=message.title,
                description=message.message,
                role="status",
                focusable=True,
            ),
        )

    def eventFilter(self, watched, event):
        if watched is self and event.type() == QEvent.Type.Enter:
            if self._timer.isActive():
                self._remaining = max(0, self._timer.remainingTime())
                self._timer.stop()
        elif watched is self and event.type() == QEvent.Type.Leave:
            if self._remaining:
                self._timer.start(self._remaining)
        return super().eventFilter(watched, event)

    def dismiss(self) -> None:
        self._timer.stop()
        self.dismissed.emit(self.message.toast_id)
        self.deleteLater()


class ToastCenter(QWidget):
    """Bounded toast stack that removes expired cards and deduplicates IDs."""

    action_requested = Signal(str)
    toast_added = Signal(str)
    toast_dismissed = Signal(str)

    def __init__(
        self, parent: QWidget | None = None, *,
        max_visible: int = 4, max_queue: int = 40,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("veioToastCenter")
        self._max_visible = max(1, int(max_visible))
        self._max_queue = max(self._max_visible, int(max_queue))
        self._messages: dict[str, ToastMessage] = {}
        self._cards: dict[str, ToastCard] = {}
        self._queue: list[str] = []
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(8)
        self._layout.addStretch(1)
        apply_accessibility_contract(
            self,
            AccessibilityContract(
                name="مركز الإشعارات المؤقتة",
                description="رسائل الحالة والتنبيه الخاصة بالواجهة",
                role="status",
            ),
        )

    def notify(
        self, title: str, message: str = "", *,
        level: ToastLevel | str = ToastLevel.INFO,
        duration_ms: int = 4200, action_label: str = "",
        toast_id: str | None = None,
    ) -> str:
        key = str(toast_id or f"toast-{id(title)}-{len(self._messages)}")
        if key in self._messages:
            self.dismiss(key)
        item = ToastMessage(
            key, str(title), str(message), ToastLevel(level),
            max(0, int(duration_ms)), str(action_label),
        )
        self._messages[key] = item
        self._queue.append(key)
        self._trim_queue()
        self._show_pending()
        self.toast_added.emit(key)
        return key

    def info(self, title: str, message: str = "", **kwargs) -> str:
        return self.notify(title, message, level=ToastLevel.INFO, **kwargs)

    def success(self, title: str, message: str = "", **kwargs) -> str:
        return self.notify(title, message, level=ToastLevel.SUCCESS, **kwargs)

    def warning(self, title: str, message: str = "", **kwargs) -> str:
        return self.notify(title, message, level=ToastLevel.WARNING, **kwargs)

    def error(self, title: str, message: str = "", **kwargs) -> str:
        return self.notify(title, message, level=ToastLevel.ERROR, **kwargs)

    def dismiss(self, toast_id: str) -> bool:
        key = str(toast_id)
        existed = self._messages.pop(key, None) is not None
        if key in self._queue:
            self._queue.remove(key)
        card = self._cards.pop(key, None)
        if card is not None:
            self._layout.removeWidget(card)
            card.blockSignals(True)
            card.deleteLater()
        if existed:
            self.toast_dismissed.emit(key)
            self._show_pending()
        return existed

    def clear(self) -> int:
        keys = tuple(self._messages)
        for key in keys:
            self.dismiss(key)
        return len(keys)

    def pending_ids(self) -> tuple[str, ...]:
        return tuple(self._queue)

    def visible_ids(self) -> tuple[str, ...]:
        return tuple(self._cards)

    def _show_pending(self) -> None:
        while len(self._cards) < self._max_visible and self._queue:
            key = self._queue.pop(0)
            message = self._messages.get(key)
            if message is None:
                continue
            card = ToastCard(message, self)
            card.dismissed.connect(self.dismiss)
            card.action_triggered.connect(self.action_requested)
            self._cards[key] = card
            self._layout.insertWidget(max(0, self._layout.count() - 1), card)
            card.show()

    def _trim_queue(self) -> None:
        while len(self._messages) > self._max_queue:
            candidate = next(iter(self._messages), None)
            if candidate is None:
                return
            self.dismiss(candidate)


class ConfirmDialog(QDialog):
    """Reusable confirmation dialog with optional exact-phrase guard."""

    confirmed = Signal()
    cancelled = Signal()

    def __init__(
        self, title: str, message: str, parent: QWidget | None = None, *,
        confirm_text: str = "تأكيد",
        cancel_text: str = "إلغاء",
        destructive: bool = False,
        required_phrase: str = "",
        details: str = "",
    ) -> None:
        super().__init__(parent)
        self.setObjectName("veioConfirmDialog")
        self.setWindowTitle(str(title))
        self.setModal(True)
        self.setMinimumWidth(420)
        self._required_phrase = str(required_phrase or "")
        self._confirmed = False
        self.title_label = QLabel(str(title), self)
        self.title_label.setObjectName("veioDialogTitle")
        self.message_label = QLabel(str(message), self)
        self.message_label.setObjectName("veioDialogMessage")
        self.message_label.setWordWrap(True)
        self.details_label = QLabel(str(details), self)
        self.details_label.setObjectName("veioDialogDetails")
        self.details_label.setWordWrap(True)
        self.details_label.setVisible(bool(details))
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 18)
        layout.setSpacing(12)
        layout.addWidget(self.title_label)
        layout.addWidget(self.message_label)
        layout.addWidget(self.details_label)
        self.phrase_input = None
        if self._required_phrase:
            self.phrase_input = QLineEdit(self)
            self.phrase_input.setPlaceholderText(f"اكتب: {self._required_phrase}")
            self.phrase_input.textChanged.connect(self._sync_confirm_enabled)
            apply_accessibility_contract(
                self.phrase_input,
                AccessibilityContract(
                    name="تأكيد نصي",
                    description="اكتب العبارة المطلوبة لتفعيل زر التأكيد",
                    role="input",
                ),
            )
            layout.addWidget(self.phrase_input)
        self.buttons = QDialogButtonBox(self)
        self.confirm_button = QPushButton(confirm_text, self.buttons)
        self.cancel_button = QPushButton(cancel_text, self.buttons)
        self.buttons.addButton(self.confirm_button, QDialogButtonBox.ButtonRole.AcceptRole)
        self.buttons.addButton(self.cancel_button, QDialogButtonBox.ButtonRole.RejectRole)
        self.confirm_button.setObjectName("veioConfirmAction")
        if destructive:
            self.confirm_button.setProperty("destructive", True)
        self.confirm_button.clicked.connect(self._confirm)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)
        apply_accessibility_contract(
            self,
            AccessibilityContract(
                name=str(title), description=str(message), role="dialog", focusable=True,
            ),
        )
        self._sync_confirm_enabled()

    @property
    def was_confirmed(self) -> bool:
        return self._confirmed

    def _sync_confirm_enabled(self, *_args) -> None:
        allowed = (
            not self._required_phrase
            or (self.phrase_input is not None and self.phrase_input.text() == self._required_phrase)
        )
        self.confirm_button.setEnabled(allowed)

    def _confirm(self) -> None:
        if not self.confirm_button.isEnabled():
            return
        self._confirmed = True
        self.confirmed.emit()
        self.accept()

    def reject(self) -> None:
        self._confirmed = False
        self.cancelled.emit()
        super().reject()


class ProgressDialog(QDialog):
    """Modal progress view with explicit cancel and completion semantics."""

    cancel_requested = Signal()
    closed_while_running = Signal()

    def __init__(
        self, title: str, parent: QWidget | None = None, *,
        message: str = "جارٍ التنفيذ…", cancellable: bool = True,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("veioProgressDialog")
        self.setWindowTitle(str(title))
        self.setModal(True)
        self._running = True
        self.meter = ProgressMeter(message, self)
        self.meter.set_cancellable(cancellable)
        self.meter.cancel_requested.connect(self.cancel_requested)
        self.meter.cancel_requested.connect(self._mark_cancelled)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.addWidget(self.meter)
        apply_accessibility_contract(
            self,
            AccessibilityContract(name=title, description=message, role="dialog"),
        )

    def update_progress(self, current: int, total: int, message: str = "") -> None:
        self.meter.set_progress(current, total, message)

    def finish(self, message: str = "اكتملت العملية") -> None:
        self._running = False
        self.meter.set_progress(1, 1, message)
        self.meter.set_cancellable(False)
        self.accept()

    def fail(self, message: str) -> None:
        self._running = False
        self.meter.set_progress(0, 1, message)
        self.meter.set_cancellable(False)
        self.setWindowTitle("تعذر إكمال العملية")

    def closeEvent(self, event) -> None:
        if self._running:
            self.closed_while_running.emit()
        super().closeEvent(event)

    def _mark_cancelled(self) -> None:
        self._running = False


class BusyOverlay(QFrame):
    """Overlay for a page-level busy state; optional input blocking."""

    cancel_requested = Signal()

    def __init__(
        self, parent: QWidget, message: str = "جارٍ التنفيذ…", *,
        block_input: bool = True, cancellable: bool = False,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("veioBusyOverlay")
        self.setProperty("blockInput", bool(block_input))
        self._block_input = bool(block_input)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, not self._block_input)
        self.label = QLabel(str(message), self)
        self.label.setObjectName("veioBusyOverlayMessage")
        self.progress = ProgressMeter("", self)
        self.progress.setVisible(False)
        self.progress.cancel_requested.connect(self.cancel_requested)
        self.progress.set_cancellable(cancellable)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 18, 22, 18)
        layout.addWidget(self.label)
        layout.addWidget(self.progress)
        self.hide()
        apply_accessibility_contract(
            self,
            AccessibilityContract(name="حالة تنفيذ", description=message, role="status"),
        )

    def show_message(self, message: str, *, current: int | None = None, total: int | None = None) -> None:
        self.label.setText(str(message))
        self.setAccessibleDescription(str(message))
        self.progress.setVisible(current is not None and total is not None)
        if current is not None and total is not None:
            self.progress.set_progress(current, total, message)
        self._place_over_parent()
        self.show()
        self.raise_()
        if self._block_input:
            self.setFocus(Qt.FocusReason.OtherFocusReason)

    def keyPressEvent(self, event) -> None:
        if self._block_input:
            event.accept()
            return
        super().keyPressEvent(event)

    def hide_overlay(self) -> None:
        self.hide()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._place_over_parent()

    def _place_over_parent(self) -> None:
        if self.parentWidget() is not None:
            self.setGeometry(self.parentWidget().rect())


class ModalCoordinator(QObject):
    """Tracks modal windows, prevents duplicate singleton dialogs and cleans up."""

    dialog_opened = Signal(str)
    dialog_closed = Signal(str)
    duplicate_rejected = Signal(str)

    def __init__(self, parent=None, *, max_open: int = 3) -> None:
        super().__init__(parent)
        self._max_open = max(1, int(max_open))
        self._dialogs: dict[str, QDialog] = {}
        self._connections: dict[str, Any] = {}

    def open(self, key: str, dialog: QDialog, *, singleton: bool = True) -> QDialog:
        identity = str(key).strip()
        if not identity:
            raise ValueError("dialog key is required")
        existing = self._dialogs.get(identity)
        if existing is not None:
            if singleton:
                existing.raise_()
                existing.activateWindow()
                self.duplicate_rejected.emit(identity)
                return existing
            identity = f"{identity}:{id(dialog)}"
        if len(self._dialogs) >= self._max_open:
            raise RuntimeError("maximum number of open dialogs reached")
        self._dialogs[identity] = dialog
        callback = lambda _result=0, item=identity: self._forget(item)
        destroyed = lambda _obj=None, item=identity: self._forget(item)
        dialog.finished.connect(callback)
        dialog.destroyed.connect(destroyed)
        self._connections[identity] = (callback, destroyed)
        self.dialog_opened.emit(identity)
        dialog.open()
        return dialog

    def close(self, key: str, *, reject: bool = True) -> bool:
        identity = str(key)
        dialog = self._dialogs.get(identity)
        if dialog is None:
            return False
        dialog.reject() if reject else dialog.accept()
        self._forget(identity)
        return True

    def get(self, key: str) -> QDialog | None:
        return self._dialogs.get(str(key))

    def keys(self) -> tuple[str, ...]:
        return tuple(self._dialogs)

    def close_all(self) -> int:
        dialogs = tuple(self._dialogs.items())
        for key, dialog in dialogs:
            dialog.reject()
            self._forget(key)
        return len(dialogs)

    def _forget(self, key: str) -> None:
        if self._dialogs.pop(key, None) is not None:
            self._connections.pop(key, None)
            self.dialog_closed.emit(key)


class OverlayRegistry(QObject):
    """Owns one overlay per stable key and repositions it with its host widget."""

    overlay_added = Signal(str)
    overlay_removed = Signal(str)

    def __init__(self, host: QWidget, parent=None) -> None:
        super().__init__(parent or host)
        self.host = host
        self._items: dict[str, QWidget] = {}
        self.host.installEventFilter(self)

    def register(self, key: str, overlay: QWidget) -> QWidget:
        identity = str(key).strip()
        if not identity:
            raise ValueError("overlay key is required")
        if identity in self._items:
            raise ValueError(f"overlay already registered: {identity}")
        if overlay.parentWidget() is not self.host:
            overlay.setParent(self.host)
        self._items[identity] = overlay
        self._place(overlay)
        self.overlay_added.emit(identity)
        return overlay

    def get(self, key: str) -> QWidget | None:
        return self._items.get(str(key))

    def remove(self, key: str, *, delete: bool = False) -> bool:
        identity = str(key)
        overlay = self._items.pop(identity, None)
        if overlay is None:
            return False
        overlay.hide()
        overlay.setParent(None)
        if delete:
            overlay.deleteLater()
        self.overlay_removed.emit(identity)
        return True

    def clear(self, *, delete: bool = False) -> int:
        keys = tuple(self._items)
        for key in keys:
            self.remove(key, delete=delete)
        return len(keys)

    def eventFilter(self, watched, event):
        if watched is self.host and event.type() in (
            QEvent.Type.Resize, QEvent.Type.Show, QEvent.Type.Move,
        ):
            for overlay in tuple(self._items.values()):
                self._place(overlay)
        return super().eventFilter(watched, event)

    def _place(self, overlay: QWidget) -> None:
        overlay.setGeometry(self.host.rect())


__all__ = [
    "BusyOverlay", "ConfirmDialog", "ModalCoordinator", "OverlayRegistry",
    "ProgressDialog", "ToastCard", "ToastCenter", "ToastLevel", "ToastMessage",
]

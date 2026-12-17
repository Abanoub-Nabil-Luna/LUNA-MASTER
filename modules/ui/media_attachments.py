"""Safe attachment collection, background preparation and drag/drop tray."""
from __future__ import annotations

import mimetypes
from dataclasses import dataclass, field, replace
from enum import Enum
from pathlib import Path
from threading import RLock
from types import MappingProxyType
from typing import Any, Callable, Iterable, Mapping
from uuid import uuid4

from PySide6.QtCore import QObject, Qt, Signal, QUrl
from PySide6.QtGui import QDesktopServices, QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import (
    QFileDialog, QFrame, QHBoxLayout, QLabel, QProgressBar, QPushButton,
    QToolButton, QVBoxLayout, QWidget,
)

from .accessibility import AccessibilityContract, apply_accessibility_contract
from .controls import EmptyState, StatusBadge
from .interaction_core import UiTaskRunner


class AttachmentError(RuntimeError):
    """Base attachment error."""


class AttachmentRejected(AttachmentError):
    """Attachment rejected by size, type or collection policy."""


class AttachmentKind(str, Enum):
    IMAGE = "image"
    AUDIO = "audio"
    VIDEO = "video"
    DOCUMENT = "document"
    ARCHIVE = "archive"
    OTHER = "other"


class AttachmentPhase(str, Enum):
    QUEUED = "queued"
    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass(frozen=True, slots=True)
class Attachment:
    attachment_id: str
    name: str
    path: str
    size_bytes: int
    mime_type: str = "application/octet-stream"
    kind: AttachmentKind = AttachmentKind.OTHER
    phase: AttachmentPhase = AttachmentPhase.QUEUED
    progress: int = 0
    error: str = ""
    checksum: str = ""
    sensitive: bool = False
    metadata: Mapping[str, Any] = field(default_factory=dict, compare=False)

    def __post_init__(self) -> None:
        identity = str(self.attachment_id or "").strip()
        name = Path(str(self.name or "")).name.strip()
        path = str(self.path or "")
        if not identity or not name or any(ord(char) < 32 for char in name):
            raise ValueError("attachment id and printable file name are required")
        if int(self.size_bytes) < 0:
            raise ValueError("attachment size cannot be negative")
        object.__setattr__(self, "attachment_id", identity)
        object.__setattr__(self, "name", name)
        object.__setattr__(self, "path", path)
        object.__setattr__(self, "size_bytes", int(self.size_bytes))
        object.__setattr__(self, "mime_type", str(self.mime_type or "application/octet-stream"))
        object.__setattr__(self, "kind", AttachmentKind(self.kind))
        object.__setattr__(self, "phase", AttachmentPhase(self.phase))
        object.__setattr__(self, "progress", max(0, min(100, int(self.progress))))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata or {})))


@dataclass(frozen=True, slots=True)
class AttachmentPolicy:
    max_files: int = 20
    max_file_size: int = 100 * 1024 * 1024
    max_total_size: int = 500 * 1024 * 1024
    allowed_extensions: frozenset[str] = frozenset()
    blocked_extensions: frozenset[str] = frozenset({
        ".exe", ".dll", ".com", ".bat", ".cmd", ".ps1", ".vbs", ".js",
    })
    allowed_mime_prefixes: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "max_files", max(1, int(self.max_files)))
        object.__setattr__(self, "max_file_size", max(1, int(self.max_file_size)))
        object.__setattr__(self, "max_total_size", max(1, int(self.max_total_size)))
        object.__setattr__(
            self, "allowed_extensions",
            frozenset(str(x).casefold() if str(x).startswith(".") else "." + str(x).casefold()
                      for x in self.allowed_extensions),
        )
        object.__setattr__(
            self, "blocked_extensions",
            frozenset(str(x).casefold() if str(x).startswith(".") else "." + str(x).casefold()
                      for x in self.blocked_extensions),
        )
        object.__setattr__(self, "allowed_mime_prefixes", tuple(self.allowed_mime_prefixes))

    def validate(
        self, attachment: Attachment, *,
        current_count: int = 0, current_total: int = 0,
    ) -> None:
        extension = Path(attachment.name).suffix.casefold()
        if extension in self.blocked_extensions:
            raise AttachmentRejected(f"امتداد الملف غير مسموح: {extension}")
        if self.allowed_extensions and extension not in self.allowed_extensions:
            raise AttachmentRejected(f"امتداد الملف غير مدعوم: {extension or 'بدون امتداد'}")
        if attachment.size_bytes > self.max_file_size:
            raise AttachmentRejected("حجم الملف يتجاوز الحد المسموح.")
        if current_count + 1 > self.max_files:
            raise AttachmentRejected("تم الوصول إلى الحد الأقصى لعدد المرفقات.")
        if current_total + attachment.size_bytes > self.max_total_size:
            raise AttachmentRejected("إجمالي أحجام المرفقات يتجاوز الحد المسموح.")
        if self.allowed_mime_prefixes and not any(
            attachment.mime_type.startswith(prefix) for prefix in self.allowed_mime_prefixes
        ):
            raise AttachmentRejected("نوع الملف غير مدعوم.")


class AttachmentCollection:
    """Thread-safe attachment state collection with atomic batch admission."""

    def __init__(self, policy: AttachmentPolicy | None = None) -> None:
        self.policy = policy or AttachmentPolicy()
        self._items: dict[str, Attachment] = {}
        self._order: list[str] = []
        self._selected: set[str] = set()
        self._revision = 0
        self._lock = RLock()

    @property
    def revision(self) -> int:
        with self._lock:
            return self._revision

    def add(self, attachment: Attachment) -> Attachment:
        return self.add_many((attachment,))[0]

    def add_many(self, attachments: Iterable[Attachment]) -> tuple[Attachment, ...]:
        incoming = tuple(attachments)
        if not incoming:
            return ()
        with self._lock:
            ids = [item.attachment_id for item in incoming]
            if len(ids) != len(set(ids)) or any(key in self._items for key in ids):
                raise AttachmentRejected("معرّف مرفق مكرر.")
            count = len(self._items)
            total = sum(item.size_bytes for item in self._items.values())
            for item in incoming:
                self.policy.validate(item, current_count=count, current_total=total)
                count += 1
                total += item.size_bytes
            for item in incoming:
                self._items[item.attachment_id] = item
                self._order.append(item.attachment_id)
            self._revision += 1
        return incoming

    def get(self, attachment_id: str) -> Attachment | None:
        with self._lock:
            return self._items.get(str(attachment_id))

    def list(self, *, phases: Iterable[AttachmentPhase | str] | None = None) -> tuple[Attachment, ...]:
        selected = {AttachmentPhase(value) for value in phases} if phases is not None else None
        with self._lock:
            items = tuple(self._items[key] for key in self._order if key in self._items)
        if selected is not None:
            items = tuple(item for item in items if item.phase in selected)
        return items

    def update(self, attachment_id: str, **changes: Any) -> Attachment:
        key = str(attachment_id)
        with self._lock:
            current = self._items[key]
            if "attachment_id" in changes and changes["attachment_id"] != key:
                raise ValueError("attachment id is immutable")
            updated = replace(current, **changes)
            self._items[key] = updated
            self._revision += 1
        return updated

    def remove(self, attachment_id: str) -> bool:
        key = str(attachment_id)
        with self._lock:
            if key not in self._items:
                return False
            self._items.pop(key)
            self._order.remove(key)
            self._selected.discard(key)
            self._revision += 1
            return True

    def clear(self) -> int:
        with self._lock:
            count = len(self._items)
            if count:
                self._items.clear()
                self._order.clear()
                self._selected.clear()
                self._revision += 1
            return count

    def select(self, attachment_id: str, selected: bool = True) -> None:
        key = str(attachment_id)
        with self._lock:
            if key not in self._items:
                raise KeyError(key)
            if selected:
                self._selected.add(key)
            else:
                self._selected.discard(key)

    def selected(self) -> tuple[str, ...]:
        with self._lock:
            return tuple(key for key in self._order if key in self._selected)

    def total_size(self) -> int:
        with self._lock:
            return sum(item.size_bytes for item in self._items.values())

    def snapshot(self, *, include_paths: bool = False) -> dict[str, Any]:
        with self._lock:
            items = tuple(self._items[key] for key in self._order if key in self._items)
            revision = self._revision
        return {
            "revision": revision,
            "count": len(items),
            "total_size": sum(item.size_bytes for item in items),
            "selected": list(self.selected()),
            "attachments": [
                {
                    "attachment_id": item.attachment_id,
                    "name": item.name,
                    "path": item.path if include_paths else "[LOCAL PATH]",
                    "size_bytes": item.size_bytes,
                    "mime_type": item.mime_type,
                    "kind": item.kind.value,
                    "phase": item.phase.value,
                    "progress": item.progress,
                    "error": item.error,
                    "sensitive": item.sensitive,
                }
                for item in items
            ],
        }


class AttachmentController(QObject):
    """Coordinates admission, background preparation and attachment lifecycle."""

    collection_changed = Signal(object)
    attachment_added = Signal(object)
    attachment_removed = Signal(str)
    attachment_updated = Signal(object)
    attachment_rejected = Signal(str, str)
    processing_finished = Signal(str, object)
    processing_failed = Signal(str, str, str)
    processing_cancelled = Signal(str)

    def __init__(
        self, collection: AttachmentCollection | None = None, parent=None, *,
        runner: UiTaskRunner | None = None,
    ) -> None:
        super().__init__(parent)
        self.collection = collection or AttachmentCollection()
        self.runner = runner or UiTaskRunner(self, max_concurrent=3)
        self._tasks: dict[str, str] = {}
        self.runner.task_progress.connect(self._on_progress)
        self.runner.task_succeeded.connect(self._on_success)
        self.runner.task_failed.connect(self._on_failure)
        self.runner.task_cancelled.connect(self._on_cancelled)

    def add(self, attachment: Attachment) -> bool:
        try:
            self.collection.add(attachment)
        except Exception as error:
            self.attachment_rejected.emit(attachment.name, str(error))
            return False
        self.attachment_added.emit(attachment)
        self.collection_changed.emit(self.collection.snapshot())
        return True

    def add_many(self, attachments: Iterable[Attachment]) -> bool:
        items = tuple(attachments)
        try:
            self.collection.add_many(items)
        except Exception as error:
            self.attachment_rejected.emit(", ".join(item.name for item in items), str(error))
            return False
        for item in items:
            self.attachment_added.emit(item)
        self.collection_changed.emit(self.collection.snapshot())
        return True

    def remove(self, attachment_id: str) -> bool:
        if not self.collection.remove(attachment_id):
            return False
        self.attachment_removed.emit(str(attachment_id))
        self.collection_changed.emit(self.collection.snapshot())
        return True

    def process(
        self, attachment_id: str,
        processor: Callable[..., Any],
    ) -> str:
        item = self.collection.get(attachment_id)
        if item is None:
            raise KeyError(attachment_id)
        if not callable(processor):
            raise TypeError("attachment processor must be callable")
        task_id = f"attachment:{item.attachment_id}:{uuid4().hex[:8]}"
        self.collection.update(item.attachment_id, phase=AttachmentPhase.PROCESSING, progress=0, error="")
        self._tasks[task_id] = item.attachment_id
        current = self.collection.get(item.attachment_id)

        def _work(*, cancellation, progress):
            cancellation.raise_if_cancelled()
            return processor(current, cancellation=cancellation, progress=progress)

        try:
            self.runner.submit(_work, task_id=task_id)
        except Exception:
            self._tasks.pop(task_id, None)
            self.collection.update(item.attachment_id, phase=AttachmentPhase.FAILED, error="تعذر بدء المعالجة")
            raise
        self.attachment_updated.emit(self.collection.get(item.attachment_id))
        self.collection_changed.emit(self.collection.snapshot())
        return task_id

    def cancel(self, task_id: str) -> bool:
        return self.runner.cancel(str(task_id), "attachment processing cancelled")

    def cancel_all(self) -> int:
        return self.runner.cancel_all("attachment tray closed")

    def _on_progress(self, task_id: str, current: int, total: int, message: str) -> None:
        attachment_id = self._tasks.get(str(task_id))
        if not attachment_id:
            return
        progress = 0 if total <= 0 else max(0, min(100, int(current * 100 / total)))
        item = self.collection.update(
            attachment_id, phase=AttachmentPhase.PROCESSING, progress=progress,
            metadata={**dict(self.collection.get(attachment_id).metadata), "progress_message": message},
        )
        self.attachment_updated.emit(item)
        self.collection_changed.emit(self.collection.snapshot())

    def _on_success(self, task_id: str, result: Any) -> None:
        attachment_id = self._tasks.pop(str(task_id), None)
        if not attachment_id:
            return
        item = self.collection.update(
            attachment_id, phase=AttachmentPhase.READY, progress=100,
            metadata={**dict(self.collection.get(attachment_id).metadata), "processor_result": str(result)[:500]},
        )
        self.processing_finished.emit(attachment_id, result)
        self.attachment_updated.emit(item)
        self.collection_changed.emit(self.collection.snapshot())

    def _on_failure(self, task_id: str, error_type: str, message: str) -> None:
        attachment_id = self._tasks.pop(str(task_id), None)
        if not attachment_id:
            return
        item = self.collection.update(
            attachment_id, phase=AttachmentPhase.FAILED,
            error=str(message)[:1000],
        )
        self.processing_failed.emit(attachment_id, error_type, message)
        self.attachment_updated.emit(item)
        self.collection_changed.emit(self.collection.snapshot())

    def _on_cancelled(self, task_id: str, reason: str) -> None:
        attachment_id = self._tasks.pop(str(task_id), None)
        if not attachment_id:
            return
        item = self.collection.update(
            attachment_id, phase=AttachmentPhase.CANCELLED, error=str(reason),
        )
        self.processing_cancelled.emit(attachment_id)
        self.attachment_updated.emit(item)
        self.collection_changed.emit(self.collection.snapshot())


def attachment_kind(path: str, mime_type: str = "") -> AttachmentKind:
    suffix = Path(path).suffix.casefold()
    mime = str(mime_type or "").casefold()
    if mime.startswith("image/") or suffix in {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".svg"}:
        return AttachmentKind.IMAGE
    if mime.startswith("audio/") or suffix in {".mp3", ".wav", ".ogg", ".m4a", ".flac"}:
        return AttachmentKind.AUDIO
    if mime.startswith("video/") or suffix in {".mp4", ".mov", ".mkv", ".webm", ".avi"}:
        return AttachmentKind.VIDEO
    if suffix in {".zip", ".7z", ".rar", ".tar", ".gz"}:
        return AttachmentKind.ARCHIVE
    if mime.startswith("text/") or suffix in {".pdf", ".doc", ".docx", ".txt", ".md", ".csv", ".xlsx", ".pptx"}:
        return AttachmentKind.DOCUMENT
    return AttachmentKind.OTHER


def format_file_size(size_bytes: int) -> str:
    value = max(0, int(size_bytes))
    units = ("B", "KB", "MB", "GB", "TB")
    amount = float(value)
    for unit in units:
        if amount < 1024 or unit == units[-1]:
            return f"{amount:.0f} {unit}" if unit == "B" else f"{amount:.1f} {unit}"
        amount /= 1024
    return f"{amount:.1f} TB"


class AttachmentCard(QFrame):
    """One attachment preview with state, progress and removal controls."""

    remove_requested = Signal(str)
    preview_requested = Signal(str)

    def __init__(self, attachment: Attachment, parent=None) -> None:
        super().__init__(parent)
        self.attachment = attachment
        self.setObjectName("veioAttachmentCard")
        self.icon_label = QLabel(self._icon(attachment.kind), self)
        self.name_label = QLabel(attachment.name, self)
        self.name_label.setObjectName("veioAttachmentName")
        self.size_label = QLabel(format_file_size(attachment.size_bytes), self)
        self.phase_badge = StatusBadge(attachment.phase.value, self)
        self.progress = QProgressBar(self)
        self.progress.setRange(0, 100)
        self.progress.setValue(attachment.progress)
        self.progress.setVisible(attachment.phase is AttachmentPhase.PROCESSING)
        self.preview_button = QToolButton(self)
        self.preview_button.setText("فتح")
        self.preview_button.setToolTip("فتح الملف")
        self.preview_button.clicked.connect(lambda: self.preview_requested.emit(attachment.attachment_id))
        self.remove_button = QToolButton(self)
        self.remove_button.setText("×")
        self.remove_button.setToolTip("إزالة المرفق")
        self.remove_button.clicked.connect(lambda: self.remove_requested.emit(attachment.attachment_id))
        text = QVBoxLayout()
        text.setContentsMargins(0, 0, 0, 0)
        text.addWidget(self.name_label)
        text.addWidget(self.size_label)
        text.addWidget(self.phase_badge)
        text.addWidget(self.progress)
        layout = QHBoxLayout(self)
        layout.addWidget(self.icon_label)
        layout.addLayout(text, 1)
        layout.addWidget(self.preview_button)
        layout.addWidget(self.remove_button)
        apply_accessibility_contract(
            self,
            AccessibilityContract(
                name=f"مرفق {attachment.name}",
                description=f"{format_file_size(attachment.size_bytes)} — {attachment.mime_type}",
                role="listitem",
            ),
        )

    @staticmethod
    def _icon(kind: AttachmentKind) -> str:
        return {
            AttachmentKind.IMAGE: "▧",
            AttachmentKind.AUDIO: "♫",
            AttachmentKind.VIDEO: "▶",
            AttachmentKind.DOCUMENT: "▤",
            AttachmentKind.ARCHIVE: "▣",
            AttachmentKind.OTHER: "📎",
        }[kind]


class AttachmentTray(QFrame):
    """Chat/file attachment tray with picker, drag/drop and safe preview opening."""

    files_added = Signal(object)
    file_rejected = Signal(str, str)
    preview_opened = Signal(str)

    def __init__(
        self, controller: AttachmentController, parent=None, *,
        allow_external_open: bool = True,
    ) -> None:
        super().__init__(parent)
        self.controller = controller
        self.allow_external_open = bool(allow_external_open)
        self.setObjectName("veioAttachmentTray")
        self.setAcceptDrops(True)
        self.title_label = QLabel("المرفقات", self)
        self.count_badge = StatusBadge("0 ملف", self)
        self.add_button = QPushButton("إضافة ملفات", self)
        self.add_button.clicked.connect(self.open_file_picker)
        self.empty = EmptyState("لا توجد مرفقات", "اسحب الملفات هنا أو اختر ملفات من جهازك", self)
        self.cards_host = QWidget(self)
        self.cards_layout = QVBoxLayout(self.cards_host)
        self.cards_layout.setContentsMargins(0, 0, 0, 0)
        self.cards_layout.setSpacing(6)
        self.total_label = QLabel("0 B", self)
        header = QHBoxLayout()
        header.addWidget(self.title_label)
        header.addWidget(self.count_badge)
        header.addStretch(1)
        header.addWidget(self.add_button)
        layout = QVBoxLayout(self)
        layout.addLayout(header)
        layout.addWidget(self.empty)
        layout.addWidget(self.cards_host)
        layout.addWidget(self.total_label)
        self.controller.collection_changed.connect(self.refresh)
        self.controller.attachment_rejected.connect(self.file_rejected)
        self.refresh(self.controller.collection.snapshot())
        apply_accessibility_contract(
            self,
            AccessibilityContract(
                name="منطقة المرفقات",
                description="إضافة الملفات وإدارتها قبل إرسالها أو معالجتها",
                role="region",
            ),
        )

    def open_file_picker(self) -> None:
        paths, _selected_filter = QFileDialog.getOpenFileNames(
            self, "اختيار الملفات", "", "كل الملفات (*)",
        )
        if paths:
            self.add_paths(paths)

    def add_paths(self, paths: Iterable[str]) -> tuple[Attachment, ...]:
        attachments: list[Attachment] = []
        for raw_path in paths:
            path = Path(str(raw_path))
            try:
                if not path.is_file():
                    raise AttachmentRejected("المسار ليس ملفًا عاديًا.")
                stat = path.stat()
                mime, _encoding = mimetypes.guess_type(path.name)
                attachments.append(Attachment(
                    uuid4().hex, path.name, str(path), stat.st_size,
                    mime or "application/octet-stream",
                    attachment_kind(str(path), mime or ""),
                ))
            except (OSError, AttachmentError, ValueError) as error:
                self.file_rejected.emit(path.name, str(error))
        if attachments and self.controller.add_many(attachments):
            self.files_added.emit(tuple(attachments))
            return tuple(attachments)
        return ()

    def remove(self, attachment_id: str) -> bool:
        return self.controller.remove(attachment_id)

    def refresh(self, _snapshot: Mapping[str, Any] | None = None) -> None:
        items = self.controller.collection.list()
        while self.cards_layout.count():
            layout_item = self.cards_layout.takeAt(0)
            widget = layout_item.widget()
            if widget is not None:
                widget.deleteLater()
        for attachment in items:
            card = AttachmentCard(attachment, self.cards_host)
            card.remove_requested.connect(self.remove)
            card.preview_requested.connect(self.open_preview)
            self.cards_layout.addWidget(card)
        self.cards_layout.addStretch(1)
        self.empty.setVisible(not items)
        self.cards_host.setVisible(bool(items))
        self.count_badge.setText(f"{len(items)} ملف")
        self.total_label.setText(format_file_size(self.controller.collection.total_size()))

    def open_preview(self, attachment_id: str) -> bool:
        attachment = self.controller.collection.get(attachment_id)
        if attachment is None or not attachment.path:
            return False
        if not self.allow_external_open:
            return False
        opened = QDesktopServices.openUrl(QUrl.fromLocalFile(attachment.path))
        if opened:
            self.preview_opened.emit(attachment_id)
        return bool(opened)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls() and any(url.isLocalFile() for url in event.mimeData().urls()):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event: QDropEvent) -> None:
        paths = [url.toLocalFile() for url in event.mimeData().urls() if url.isLocalFile()]
        if paths:
            self.add_paths(paths)
            event.acceptProposedAction()
        else:
            event.ignore()


__all__ = [
    "Attachment", "AttachmentCard", "AttachmentCollection", "AttachmentController",
    "AttachmentError", "AttachmentKind", "AttachmentPhase", "AttachmentPolicy",
    "AttachmentRejected", "AttachmentTray", "attachment_kind", "format_file_size",
]

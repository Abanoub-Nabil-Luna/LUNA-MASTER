"""محرك التذكيرات والإشعارات الاستباقية الخاص بـ LOK.

واجهة متوافقة مع main.py: ProactiveEngine, add_reminder,
list_reminders, cancel_reminder, send_notification, shutdown.
"""
from __future__ import annotations

import json
import os
import tempfile
import threading
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Optional

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtWidgets import QApplication, QSystemTrayIcon, QMessageBox


BASE_DIR = Path(__file__).resolve().parents[1]
REMINDERS_PATH = BASE_DIR / "reminders.json"
CHECK_INTERVAL_MS = 15_000
MAX_REMINDER_TEXT = 2_000


class ProactiveEngine(QObject):
    """إدارة تذكيرات محفوظة محليًا وفحصها دوريًا داخل خيط واجهة Qt."""

    notification = Signal(str, str)
    reminder_due = Signal(str)
    reminders_changed = Signal(list)
    error_occurred = Signal(str)

    def __init__(self, parent: Optional[QObject] = None,
                 reminders_path: Optional[str | Path] = None,
                 check_interval_ms: int = CHECK_INTERVAL_MS):
        super().__init__(parent)
        self.reminders_path = Path(reminders_path or REMINDERS_PATH).expanduser().resolve()
        self._lock = threading.RLock()
        self._closed = False
        self._tray: Optional[QSystemTrayIcon] = None
        self._reminders = self._load_reminders()

        self._timer = QTimer(self)
        self._timer.setInterval(max(1_000, int(check_interval_ms)))
        self._timer.timeout.connect(self.check_reminders)
        self._timer.start()
        # التحقق عند بدء المحرك حتى لا يفوت تذكير حل موعده أثناء إغلاق التطبيق.
        QTimer.singleShot(0, self.check_reminders)

    @staticmethod
    def _normalize_datetime(value: Any) -> datetime:
        if isinstance(value, datetime):
            parsed = value
        elif isinstance(value, str):
            parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        else:
            raise ValueError("موعد التذكير يجب أن يكون تاريخًا ووقتًا صالحين.")

        # توحيد المقارنة: إذا كان الموعد بلا منطقة زمنية نعتبره بالتوقيت المحلي.
        if parsed.tzinfo is None:
            parsed = parsed.astimezone()
        else:
            parsed = parsed.astimezone()
        return parsed

    @staticmethod
    def _now() -> datetime:
        return datetime.now().astimezone()

    def _load_reminders(self) -> list[dict[str, Any]]:
        try:
            if not self.reminders_path.exists():
                return []
            with self.reminders_path.open("r", encoding="utf-8") as file:
                data = json.load(file)
            if not isinstance(data, list):
                raise ValueError("ملف التذكيرات لا يحتوي على قائمة صحيحة.")
            valid = []
            for item in data:
                if not isinstance(item, dict):
                    continue
                text = str(item.get("message", item.get("text", ""))).strip()
                raw_time = item.get("date_time", item.get("time"))
                if not text or not raw_time:
                    continue
                try:
                    due = self._normalize_datetime(raw_time)
                except (TypeError, ValueError):
                    continue
                valid.append({
                    "id": str(item.get("id") or uuid.uuid4().hex),
                    "message": text[:MAX_REMINDER_TEXT],
                    "date_time": due.isoformat(),
                    "done": bool(item.get("done", False)),
                    "created_at": str(item.get("created_at") or self._now().isoformat()),
                })
            return valid
        except FileNotFoundError:
            return []
        except Exception as exc:
            self.error_occurred.emit(f"تعذر تحميل التذكيرات: {exc}")
            return []

    def _save_reminders(self) -> None:
        self.reminders_path.parent.mkdir(parents=True, exist_ok=True)
        fd, temp_name = tempfile.mkstemp(
            prefix=f".{self.reminders_path.stem}_",
            suffix=".tmp",
            dir=str(self.reminders_path.parent),
        )
        temp_path = Path(temp_name)
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="") as file:
                json.dump(self._reminders, file, ensure_ascii=False, indent=2)
                file.flush()
                os.fsync(file.fileno())
            os.replace(temp_path, self.reminders_path)
        finally:
            try:
                temp_path.unlink(missing_ok=True)
            except OSError:
                pass

    def _emit_changed(self) -> None:
        self.reminders_changed.emit(self.list_reminders())

    def add_reminder(self, message: str, date_time: datetime | str) -> str:
        """إضافة تذكير بموعد مطلق وإرجاع معرّفه."""
        text = str(message or "").strip()
        if not text:
            raise ValueError("اكتب محتوى التذكير أولًا.")
        if len(text) > MAX_REMINDER_TEXT:
            raise ValueError(f"محتوى التذكير أطول من {MAX_REMINDER_TEXT} حرف.")
        due = self._normalize_datetime(date_time)
        if due <= self._now():
            raise ValueError("موعد التذكير يجب أن يكون في المستقبل.")

        reminder = {
            "id": uuid.uuid4().hex,
            "message": text,
            "date_time": due.isoformat(),
            "done": False,
            "created_at": self._now().isoformat(),
        }
        with self._lock:
            self._reminders.append(reminder)
            try:
                self._save_reminders()
            except Exception:
                self._reminders.pop()
                raise
        self._emit_changed()
        return reminder["id"]

    def list_reminders(self, include_done: bool = False) -> list[dict[str, Any]]:
        with self._lock:
            items = [dict(item) for item in self._reminders
                     if include_done or not item.get("done", False)]
        items.sort(key=lambda item: item.get("date_time", ""))
        return items

    def cancel_reminder(self, reminder_id: str) -> bool:
        key = str(reminder_id or "").strip()
        if not key:
            return False
        with self._lock:
            index = next((i for i, item in enumerate(self._reminders)
                          if item.get("id") == key and not item.get("done")), None)
            if index is None:
                return False
            removed = self._reminders.pop(index)
            try:
                self._save_reminders()
            except Exception:
                self._reminders.insert(index, removed)
                raise
        self._emit_changed()
        return True

    def _ensure_tray(self) -> Optional[QSystemTrayIcon]:
        if self._tray is not None:
            return self._tray
        app = QApplication.instance()
        if app is None or not QSystemTrayIcon.isSystemTrayAvailable():
            return None
        tray = QSystemTrayIcon(self)
        tray.setToolTip("LOK - المساعد الشخصي")
        self._tray = tray
        return tray

    def send_notification(self, title: str, message: str) -> None:
        title = str(title or "LOK").strip()[:120]
        message = str(message or "").strip()[:MAX_REMINDER_TEXT]
        if not message:
            return
        self.notification.emit(title, message)
        tray = self._ensure_tray()
        if tray is not None:
            try:
                tray.show()
                tray.showMessage(title or "LOK", message,
                                 QSystemTrayIcon.MessageIcon.Information, 8_000)
            except Exception as exc:
                self.error_occurred.emit(f"تعذر عرض إشعار النظام: {exc}")

    def check_reminders(self) -> None:
        if self._closed:
            return
        now = self._now()
        due_items: list[dict[str, Any]] = []
        with self._lock:
            for item in self._reminders:
                if item.get("done"):
                    continue
                try:
                    due = self._normalize_datetime(item.get("date_time"))
                except (TypeError, ValueError):
                    continue
                if now >= due:
                    item["done"] = True
                    due_items.append(dict(item))
            if due_items:
                try:
                    self._save_reminders()
                except Exception as exc:
                    # لا نرسل التذكير كمكتمل إذا تعذر حفظ حالته؛ أعده لقائمة الانتظار.
                    due_ids = {item["id"] for item in due_items}
                    for item in self._reminders:
                        if item.get("id") in due_ids:
                            item["done"] = False
                    self.error_occurred.emit(f"تعذر حفظ حالة التذكير: {exc}")
                    return
        for item in due_items:
            message = str(item.get("message", "تذكير جديد"))
            self.send_notification("تذكير من LOK", message)
            self.reminder_due.emit(message)
        if due_items:
            self._emit_changed()

    def shutdown(self) -> None:
        if self._closed:
            return
        self._closed = True
        if self._timer.isActive():
            self._timer.stop()
        if self._tray is not None:
            self._tray.hide()
            self._tray.deleteLater()
            self._tray = None

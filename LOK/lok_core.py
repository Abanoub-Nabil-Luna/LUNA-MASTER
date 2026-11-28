"""Shared safety, audit, context and local utilities for LOK.

This module is intentionally local-first and conservative. It does not execute
arbitrary shell commands, install software, or access a camera/microphone.
Those capabilities must be wired through explicit, permission-aware adapters.
"""
from __future__ import annotations

import json
import os
import re
import threading
from datetime import datetime
from pathlib import Path
from typing import Any

try:
    import psutil
except Exception:  # optional on minimal installations
    psutil = None


DEFAULT_CONFIG = {
    "language": "ar-EG",
    "wake_word": "لوك",
    "voice_reply": True,
    "start_learning_automatically": False,
    "learning_interval_seconds": 600,
    "emergency_stop_on_start": False,
    "require_confirmation_for_sensitive_actions": True,
    "features": {
        "chat": True, "memory": True, "computer_control": True,
        "reminders": True, "system_monitor": True, "audit_log": True,
        "autonomous_learning": True, "self_improvement": True,
        "file_search": True, "offline_local_tasks": True,
        "wake_word_listener": False, "continuous_voice_conversation": False,
        "screen_understanding": False,
        "vscode_integration": False, "camera_recognition": False,
        "speaker_recognition": False, "media_control": False,
    },
}


class LOKCore:
    """Runtime coordinator for safety controls, audit events and local context."""

    SECRET_PATTERN = re.compile(
        r"(?i)(api[_-]?key|token|password|secret)\s*[:=]\s*[^\s,;]+"
    )
    # Bare credentials that appear without a "key=" label (e.g. pasted into chat).
    BARE_SECRET_PATTERN = re.compile(
        r"(?i)\b(?:gsk_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9_-]{20,}|bearer\s+[A-Za-z0-9._~+/=-]{20,})"
    )
    AUDIT_MAX_BYTES = 5 * 1024 * 1024  # rotate the audit log at 5 MB
    AUDIT_BACKUPS = 3

    def __init__(self, project_dir: str | Path):
        self.project_dir = Path(project_dir).resolve()
        self.config_path = self.project_dir / "lok_config.json"
        self.audit_path = self.project_dir / "audit_log.jsonl"
        self.tasks_path = self.project_dir / "tasks.json"
        self._lock = threading.RLock()
        self._emergency_stopped = False
        self.config = self._load_config()

    def _load_config(self) -> dict[str, Any]:
        try:
            data = json.loads(self.config_path.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                data = {}
        except (OSError, ValueError, TypeError):
            data = {}
        merged = dict(DEFAULT_CONFIG)
        merged["features"] = dict(DEFAULT_CONFIG["features"])
        merged.update({k: v for k, v in data.items() if k != "features"})
        if isinstance(data.get("features"), dict):
            merged["features"].update(data["features"])
        self._atomic_json(self.config_path, merged)
        return merged

    @staticmethod
    def _atomic_json(path: Path, data: Any) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        temp = path.with_name(path.name + ".tmp")
        with temp.open("w", encoding="utf-8") as stream:
            json.dump(data, stream, ensure_ascii=False, indent=2)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, path)

    @property
    def emergency_stopped(self) -> bool:
        with self._lock:
            return self._emergency_stopped

    def emergency_stop(self) -> None:
        with self._lock:
            self._emergency_stopped = True
        self.audit("emergency_stop", {"state": "enabled"})

    def resume(self) -> None:
        with self._lock:
            self._emergency_stopped = False
        self.audit("emergency_stop", {"state": "disabled"})

    def action_allowed(self, action: str = "computer_control") -> tuple[bool, str]:
        if self.emergency_stopped:
            return False, "وضع الطوارئ مفعّل؛ تم إيقاف تنفيذ الإجراءات الخارجية."
        if not self.config.get("features", {}).get(action, True):
            return False, f"الميزة {action} معطّلة من إعدادات LOK."
        return True, "مسموح"

    def audit(self, event: str, details: Any = None) -> None:
        """Append a bounded, secret-redacted JSONL audit record."""
        try:
            payload = json.dumps(details if details is not None else {}, ensure_ascii=False, default=str)
            payload = self.SECRET_PATTERN.sub(r"\1=[REDACTED]", payload)
            payload = self.BARE_SECRET_PATTERN.sub("[REDACTED]", payload)[:4000]
            record = {
                "time": datetime.now().astimezone().isoformat(timespec="seconds"),
                "event": str(event)[:100], "details": payload,
            }
            line = json.dumps(record, ensure_ascii=False) + "\n"
            with self._lock:
                self.audit_path.parent.mkdir(parents=True, exist_ok=True)
                self._rotate_audit_if_needed()
                with self.audit_path.open("a", encoding="utf-8") as stream:
                    stream.write(line)
        except OSError:
            # Auditing must never crash the assistant; the caller can still proceed.
            pass

    def _rotate_audit_if_needed(self) -> None:
        """Keep the audit log bounded: audit_log.jsonl -> .1 -> .2 -> .3 (oldest dropped)."""
        try:
            if self.audit_path.stat().st_size < self.AUDIT_MAX_BYTES:
                return
        except OSError:
            return
        try:
            for index in range(self.AUDIT_BACKUPS, 0, -1):
                older = self.audit_path.with_name(f"{self.audit_path.name}.{index}")
                newer = self.audit_path if index == 1 else self.audit_path.with_name(
                    f"{self.audit_path.name}.{index - 1}")
                if newer.exists():
                    os.replace(newer, older)
        except OSError:
            pass

    def system_status(self) -> dict[str, Any]:
        if psutil is None:
            return {"cpu": None, "ram": None, "disk": None, "process_count": None}
        try:
            disk_root = self.project_dir.anchor or str(self.project_dir)
            return {
                "cpu": psutil.cpu_percent(interval=None),
                "ram": psutil.virtual_memory().percent,
                "disk": psutil.disk_usage(disk_root).percent,
                "process_count": len(psutil.pids()),
            }
        except Exception:
            return {"cpu": None, "ram": None, "disk": None, "process_count": None}

    def active_window_context(self) -> str:
        """Return foreground-window title on Windows; gracefully unavailable elsewhere."""
        if os.name != "nt":
            return "غير متاح على نظام التشغيل الحالي."
        try:
            import ctypes
            user32 = ctypes.windll.user32
            hwnd = user32.GetForegroundWindow()
            length = user32.GetWindowTextLengthW(hwnd)
            buffer = ctypes.create_unicode_buffer(min(max(length + 1, 2), 1024))
            user32.GetWindowTextW(hwnd, buffer, len(buffer))
            title = buffer.value.strip()
            return title[:500] if title else "لا توجد نافذة نشطة معروفة."
        except Exception:
            return "تعذر قراءة عنوان النافذة النشطة."

    def search_local_files(self, query: str, roots: list[str | Path] | None = None,
                           limit: int = 30) -> list[str]:
        """Filename-only search within explicitly selected roots; no file contents read."""
        needle = str(query or "").strip().casefold()
        if not needle:
            return []
        allowed_roots = [Path(p).expanduser().resolve() for p in (roots or [self.project_dir])]
        results: list[str] = []
        ignored = {".git", "venv", ".venv", "node_modules", "__pycache__"}
        for root in allowed_roots:
            if not root.exists() or not root.is_dir():
                continue
            for current, dirs, files in os.walk(root):
                dirs[:] = [d for d in dirs if d not in ignored]
                for name in files:
                    if needle in name.casefold():
                        results.append(str(Path(current) / name))
                        if len(results) >= max(1, min(int(limit), 100)):
                            return results
        return results

    def load_tasks(self) -> list[dict[str, Any]]:
        try:
            data = json.loads(self.tasks_path.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except (OSError, ValueError, TypeError):
            return []

    def add_task(self, title: str, due: str | None = None) -> dict[str, Any]:
        title = str(title or "").strip()
        if not title or len(title) > 500:
            raise ValueError("عنوان المهمة غير صالح.")
        import uuid
        tasks = self.load_tasks()
        task = {"id": uuid.uuid4().hex, "title": title,
                "due": due, "done": False,
                "created_at": datetime.now().astimezone().isoformat(timespec="seconds")}
        tasks.append(task)
        self._atomic_json(self.tasks_path, tasks[-1000:])
        self.audit("task_created", {"id": task["id"], "title": title})
        return task

    def set_task_done(self, task_id: str, done: bool = True) -> bool:
        tasks = self.load_tasks()
        for item in tasks:
            if isinstance(item, dict) and item.get("id") == task_id:
                item["done"] = bool(done)
                self._atomic_json(self.tasks_path, tasks)
                self.audit("task_updated", {"id": task_id, "done": bool(done)})
                return True
        return False

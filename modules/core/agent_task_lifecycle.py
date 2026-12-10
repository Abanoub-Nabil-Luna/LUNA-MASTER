"""Local, privacy-preserving lifecycle summaries for VEIO agent tasks.

This tracker stores only task mode, lifecycle phase and counters. It never stores
the user's prompt, tool arguments, screenshots, UI text or raw progress messages.
"""
from __future__ import annotations

from dataclasses import dataclass
from threading import RLock
from time import monotonic
import re
from typing import Any


_ACTIVE_PHASES = {"planning", "awaiting_approval", "running", "verifying"}
_TERMINAL_PHASES = {"completed", "failed", "cancelled", "blocked"}
_ALLOWED_TRANSITIONS = {
    "planning": {"awaiting_approval", "running", "verifying", "completed", "failed", "cancelled", "blocked"},
    "awaiting_approval": {"running", "blocked", "cancelled", "failed"},
    "running": {"awaiting_approval", "verifying", "completed", "failed", "cancelled", "blocked"},
    "verifying": {"running", "awaiting_approval", "completed", "failed", "cancelled", "blocked"},
}

_PHASE_LABELS = {
    "planning": "بيجهّز المهمة",
    "awaiting_approval": "مستني موافقتك",
    "running": "بينفّذ المهمة",
    "verifying": "بيراجع النتيجة",
    "completed": "المهمة اكتملت",
    "failed": "المهمة فشلت",
    "cancelled": "المهمة اتلغت",
    "blocked": "المهمة اتوقفت",
}
_MODE_LABELS = {"tools": "وكيل الأدوات", "computer": "وكيل الكمبيوتر", "other": "وكيل VEIO"}
_TONES = {
    "planning": "warning",
    "awaiting_approval": "warning",
    "running": "online",
    "verifying": "warning",
    "completed": "online",
    "failed": "danger",
    "cancelled": "neutral",
    "blocked": "warning",
}
_VERIFICATION_LABELS = {
    "verified": "المراجعة الداخلية نجحت",
    "needs_review": "المراجعة الداخلية رصدت ملاحظات",
    "not_reported": "لا يوجد تقرير تحقق مستقل",
}


@dataclass
class _TaskRecord:
    task_id: int
    mode: str
    phase: str
    progress_events: int
    approval_requests: int
    verification: str
    screen_evidence: bool
    error_type: str
    updated_at: float


class AgentTaskLifecycle:
    """Thread-safe, bounded in-memory state for the holographic agent status card."""

    def __init__(self, max_history: int = 12):
        self._lock = RLock()
        self._max_history = max(2, min(50, int(max_history)))
        self._next_id = 1
        self._tasks: dict[int, _TaskRecord] = {}

    @staticmethod
    def _mode(value: Any) -> str:
        value = str(value or "").strip().lower()
        return value if value in {"tools", "computer"} else "other"

    def begin(self, mode: str = "other") -> int:
        """Start a task without accepting or retaining its prompt or private content."""
        with self._lock:
            task_id = self._next_id
            self._next_id += 1
            self._tasks[task_id] = _TaskRecord(
                task_id=task_id,
                mode=self._mode(mode),
                phase="planning",
                progress_events=0,
                approval_requests=0,
                verification="not_reported",
                screen_evidence=False,
                error_type="",
                updated_at=monotonic(),
            )
            self._prune()
            return task_id

    def _prune(self) -> None:
        while len(self._tasks) > self._max_history:
            removable = next(
                (key for key, record in self._tasks.items() if record.phase in _TERMINAL_PHASES),
                None,
            )
            if removable is None:
                break
            self._tasks.pop(removable, None)

    def _get_active(self, task_id: int) -> _TaskRecord | None:
        record = self._tasks.get(int(task_id))
        if record is None or record.phase not in _ACTIVE_PHASES:
            return None
        return record

    @staticmethod
    def _transition(record: _TaskRecord, phase: str) -> bool:
        if phase == record.phase:
            record.updated_at = monotonic()
            return True
        if phase not in _ALLOWED_TRANSITIONS.get(record.phase, set()):
            return False
        record.phase = phase
        record.updated_at = monotonic()
        return True

    def record_progress(self, task_id: int) -> bool:
        """Record that progress occurred; raw progress text is intentionally discarded."""
        with self._lock:
            record = self._get_active(task_id)
            if record is None:
                return False
            if record.phase in {"planning", "verifying"}:
                self._transition(record, "running")
            record.progress_events += 1
            record.updated_at = monotonic()
            return True

    def request_approval(self, task_id: int) -> bool:
        with self._lock:
            record = self._get_active(task_id)
            if record is None:
                return False
            if not self._transition(record, "awaiting_approval"):
                return False
            record.approval_requests += 1
            return True

    def answer_approval(self, task_id: int, approved: bool) -> bool:
        with self._lock:
            record = self._get_active(task_id)
            if record is None:
                return False
            return self._transition(record, "running" if approved else "blocked")

    def begin_verification(self, task_id: int) -> bool:
        with self._lock:
            record = self._get_active(task_id)
            return bool(record and self._transition(record, "verifying"))

    def complete(
        self,
        task_id: int,
        verified: bool | None = None,
        screen_evidence: bool = False,
    ) -> bool:
        with self._lock:
            record = self._get_active(task_id)
            if record is None or not self._transition(record, "completed"):
                return False
            if verified is True:
                record.verification = "verified"
            elif verified is False:
                record.verification = "needs_review"
            else:
                record.verification = "not_reported"
            record.screen_evidence = bool(screen_evidence)
            return True

    def block(self, task_id: int) -> bool:
        """Mark a task that needs more user input or was denied authorization."""
        with self._lock:
            record = self._get_active(task_id)
            return bool(record and self._transition(record, "blocked"))

    def fail(self, task_id: int, error_type: str = "Error") -> bool:
        """Retain only a sanitized exception class, never the exception message."""
        with self._lock:
            record = self._get_active(task_id)
            if record is None or not self._transition(record, "failed"):
                return False
            candidate = str(error_type or "Error").split(":", 1)[0]
            record.error_type = re.sub(r"[^A-Za-z0-9_.-]", "", candidate)[:48] or "Error"
            return True

    def cancel(self, task_id: int) -> bool:
        with self._lock:
            record = self._get_active(task_id)
            return bool(record and self._transition(record, "cancelled"))

    def cancel_if_active(self, task_id: int) -> bool:
        """Mark a worker that exited without a result/error as cancelled/stopped."""
        return self.cancel(task_id)

    def cancel_all(self) -> int:
        """Cancel every active lifecycle record and return the number changed."""
        with self._lock:
            cancelled = 0
            for record in self._tasks.values():
                if record.phase in _ACTIVE_PHASES and self._transition(record, "cancelled"):
                    cancelled += 1
            return cancelled

    def panel_status(self) -> dict[str, Any]:
        """Return safe Arabic UI data; no prompt, tool output or screen text is exposed."""
        with self._lock:
            if not self._tasks:
                return {
                    "value": "جاهز",
                    "detail": "لا توجد مهمة وكيل مسجلة حاليًا.",
                    "tone": "neutral",
                    "active_count": 0,
                }

            active = [record for record in self._tasks.values() if record.phase in _ACTIVE_PHASES]
            record = max(active or list(self._tasks.values()), key=lambda item: item.updated_at)
            label = _PHASE_LABELS[record.phase]
            mode_label = _MODE_LABELS[record.mode]
            detail_parts = [
                mode_label,
                f"تحديثات: {record.progress_events}",
                f"طلبات موافقة: {record.approval_requests}",
            ]
            if record.phase == "completed":
                if record.screen_evidence:
                    detail_parts.append("وكيل الكمبيوتر أبلغ عن دليل مرئي؛ لم يُجرَ تحقق مستقل")
                else:
                    detail_parts.append(_VERIFICATION_LABELS.get(record.verification, _VERIFICATION_LABELS["not_reported"]))
            elif record.phase == "failed" and record.error_type:
                detail_parts.append(f"نوع الخطأ: {record.error_type}")
            if len(active) > 1:
                detail_parts.append(f"مهام نشطة: {len(active)}")

            return {
                "value": f"{len(active)} مهام نشطة" if len(active) > 1 else label,
                "detail": " · ".join(detail_parts)[:220],
                "tone": _TONES[record.phase],
                "active_count": len(active),
            }


__all__ = ["AgentTaskLifecycle"]

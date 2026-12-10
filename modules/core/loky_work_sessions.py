"""Catalog feature: LOKY-084 (مدير جلسات العمل).

مدير جلسات عمل محلي: بدء/إيقاف مؤقت/استئناف/إنهاء، مع إجمالي اليوم —
منطق Python خالص بوقت محقون قابل للاختبار، بلا شبكة ولا ادعاء تتبع خفي.
"""
from __future__ import annotations

from datetime import datetime, timezone

FEATURE_ID = "LOKY-084"
FEATURE_NAME = "مدير جلسات العمل"


class WorkSessionManager:
    """دورة حياة جلسة صادقة: لا توجد جلسة = لا إيقاف مؤقت، ولا بدء مزدوج."""

    def __init__(self, now=None):
        self._now = now or (lambda: datetime.now(timezone.utc))
        self._active = None
        self._accumulated = 0.0
        self._paused = False
        self._history: list = []

    def start(self, name) -> dict:
        if self._active is not None:
            return {"status": "error_already_active", "name": self._active["name"]}
        self._active = {"name": str(name), "started_at": self._now().isoformat()}
        self._accumulated = 0.0
        self._paused = False
        return {"status": "ok", "name": str(name)}

    def pause(self) -> dict:
        if self._active is None:
            return {"status": "error_no_active_session"}
        if self._paused:
            return {"status": "error_already_paused"}
        self._accumulated += (self._now() - datetime.fromisoformat(self._active["started_at"])).total_seconds()
        self._paused = True
        return {"status": "ok"}

    def resume(self) -> dict:
        if self._active is None:
            return {"status": "error_no_active_session"}
        if not self._paused:
            return {"status": "error_not_paused"}
        self._active["started_at"] = self._now().isoformat()
        self._paused = False
        return {"status": "ok"}

    def stop(self) -> dict:
        if self._active is None:
            return {"status": "error_no_active_session"}
        if not self._paused:
            self._accumulated += (self._now() - datetime.fromisoformat(self._active["started_at"])).total_seconds()
        record = {
            "name": self._active["name"],
            "started_at": self._active["started_at"],
            "ended_at": self._now().isoformat(),
            "seconds": round(self._accumulated, 3),
        }
        self._history.append(record)
        self._active = None
        self._accumulated = 0.0
        self._paused = False
        return {"status": "ok", "session": record}

    def history(self) -> list:
        return list(self._history)

    def total_seconds(self) -> float:
        return round(sum(s["seconds"] for s in self._history), 3)


def _clock(times):
    it = iter(times)
    return lambda: next(it)


__all__ = ["FEATURE_ID", "FEATURE_NAME", "WorkSessionManager"]

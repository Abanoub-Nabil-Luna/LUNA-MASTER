# -*- coding: utf-8 -*-
"""سياسة نغمات التنبيه (S-ADJ) — أي حدث يستحق نغمة ومتى.

التنبيهات الصوتية تتحول لإزعاج؛ هذه السياسة تحدد أي حدث
مسموح بنغمة، وتطبق الوضع الصامت، وتهدئة لكل نوع نغمة
بعدّاد ممرر لا ساعة — حتمية بلا I/O.

العقد:
- الأحداث المعلنة: success/error/warning/info/queue_full — غير معلن ⇒ خطأ.
- الوضع الصامت: يمنع info وsuccess وwarning؛ error يمرر فقط
  إن كان critical=true؛ queue_full يمرر دائمًا (إزعاج ضروري).
- التهدئة: نفس النوع لا يتكرر قبل انقضاء فترته (دورات).
- القرار: {action: play|suppressed، reason، cooldown_left}.
"""
from __future__ import annotations

__all__ = ["SoundCuePolicy", "CueError", "KNOWN_EVENTS", "COOLDOWNS"]


KNOWN_EVENTS = ("success", "error", "warning", "info", "queue_full")
COOLDOWNS = {"success": 3, "error": 1, "warning": 5, "info": 10, "queue_full": 2}


class CueError(ValueError):
    """حدث نغمة تالف — رسائل عربية."""


class SoundCuePolicy:
    """سياسة نغمات: قواعد وتهدئة — حتمية."""

    def __init__(self, muted: object = False, cooldown_scale: object = 1) -> None:
        if not isinstance(muted, bool):
            raise CueError(f"الوضع الصامت منطقي: {muted!r}")
        if not isinstance(cooldown_scale, int) or isinstance(cooldown_scale, bool) \
                or not (1 <= cooldown_scale <= 10):
            raise CueError(f"مقياس التهدئة بين 1 و10: {cooldown_scale!r}")
        self._muted = muted
        self._scale = cooldown_scale
        self._last_played: "dict" = {}

    @property
    def muted(self) -> bool:
        return self._muted

    def decide(self, event: object, cycle: object, critical: object = False) -> "dict":
        """قرار نغمة لحدث في دورة — حتمي."""
        if not isinstance(event, str) or event not in KNOWN_EVENTS:
            raise CueError(f"حدث غير معلن: {event!r}")
        if not isinstance(cycle, int) or isinstance(cycle, bool) or cycle < 0:
            raise CueError(f"الدورة عدد غير سالب: {cycle!r}")
        if not isinstance(critical, bool):
            raise CueError(f"critical منطقي: {critical!r}")
        cooldown = COOLDOWNS[event] * self._scale
        key = event if event != "error" or not critical else "error_critical"
        last = self._last_played.get(key)
        if last is not None and cycle - last < cooldown:
            return {"action": "suppressed",
                    "reason": f"تهدئة لم تنته ({cooldown - (cycle - last)} دورة)",
                    "cooldown_left": cooldown - (cycle - last)}
        if self._muted:
            if event == "error" and critical:
                self._last_played[key] = cycle
                return {"action": "play", "reason": "خطأ حرج يمرر الصمت",
                        "cooldown_left": 0}
            return {"action": "suppressed", "reason": "الوضع الصامت مفعّل",
                    "cooldown_left": 0}
        self._last_played[key] = cycle
        return {"action": "play", "reason": "مسموح", "cooldown_left": 0}

    def set_muted(self, muted: object) -> "None":
        if not isinstance(muted, bool):
            raise CueError(f"الوضع الصامت منطقي: {muted!r}")
        self._muted = muted

    def stats(self) -> "dict":
        return {"muted": self._muted, "cooldown_scale": self._scale,
                "tracked_cues": len(self._last_played),
                "known_events": len(KNOWN_EVENTS)}

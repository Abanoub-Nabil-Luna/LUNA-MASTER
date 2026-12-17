# -*- coding: utf-8 -*-
"""نموذج مسجّل الاختصارات (S-ADJ) — أحداث ضغط إلى تركيبة.

تسجيل اختصار جديد يحتاج نموذجًا يلقط الأحداث المررة ويطبعها؛
هذا النموذج يستقبل أحداث (down/up بمفاتيح) مررة، يبني تركيبة
مطبّعة (معدلات بترتيب ثابت)، ويلغي عند Escape — حتمي بلا I/O.

العقد:
- الحدث: {type: down|up، key} — المفاتيح تُطبَّع صغيرة.
- المعدلات: ctrl/alt/shift/meta فقط؛ الرئيسي واحد غير معدل.
- التركيبة تُبنى عند down للرئيسي؛ up للمعدلات لا يكسر.
- Escape في down ⇒ إلغاء صريح (cancel)؛ تسلسل تالف ⇒ خطأ.
"""
from __future__ import annotations

__all__ = ["HotkeyRecorderModel", "RecorderError", "MODIFIERS", "normalize_key"]


MODIFIERS = ("ctrl", "alt", "shift", "meta")


class RecorderError(ValueError):
    """حدث تسجيل تالف — رسائل عربية."""


def normalize_key(key: object) -> str:
    """يطبّع مفتاحًا: نص غير فارغ صغير — غير ذلك ⇒ خطأ."""
    if not isinstance(key, str):
        raise RecorderError(f"المفتاح نص: {key!r}")
    text = key.strip().lower()
    if not text or len(text) > 30:
        raise RecorderError(f"مفتاح غير صالح: {key!r}")
    if any(ord(char) < 32 for char in text):
        raise RecorderError("المفتاح يحمل محارف تحكم")
    return text


class HotkeyRecorderModel:
    """مسجّل اختصارات: أحداث مررة → تركيبة — حتمي."""

    def __init__(self) -> None:
        self._modifiers: "list" = []
        self._primary: "str" = None
        self._done = False

    def feed(self, event: object) -> "dict":
        """يستهلك حدثًا: down/up — يعيد حالة المسجل."""
        if self._done:
            raise RecorderError("التسجيل انتهى — ابدأ مسجلًا جديدًا")
        if not isinstance(event, dict):
            raise RecorderError(f"الحدث قاموس: {event!r}")
        event_type = event.get("type")
        if event_type not in ("down", "up"):
            raise RecorderError(f"نوع الحدث down|up: {event_type!r}")
        key = normalize_key(event.get("key"))
        if key == "escape" and event_type == "down":
            self._done = True
            return {"status": "cancel", "combo": None}
        if event_type == "down":
            if key in MODIFIERS:
                if key not in self._modifiers:
                    self._modifiers.append(key)
                return {"status": "recording", "combo": None,
                        "held": self._modifiers + ([self._primary] if self._primary else [])}
            if key in self._modifiers:
                raise RecorderError(f"الرئيسي لا يكون معدلًا: {key}")
            if self._primary is not None:
                raise RecorderError(f"رئيسي واحد فقط (سبق {self._primary})")
            self._primary = key
            combo = "+".join(self._modifiers + [self._primary])
            self._done = True
            return {"status": "captured", "combo": combo}
        # up: المعدلات تُهمَّل أثناء التسجيل، الرئيسي بعد الالتقاط انتهى
        return {"status": "recording", "combo": None, "held": self._modifiers}

    @property
    def is_done(self) -> bool:
        return self._done

    def snapshot(self) -> "dict":
        return {"modifiers": list(self._modifiers),
                "primary": self._primary, "done": self._done}

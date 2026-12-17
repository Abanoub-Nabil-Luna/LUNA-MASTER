# -*- coding: utf-8 -*-
"""نموذج استعادة التبويبات (S-ADJ) — تاريخ MRU مع تثبيت.

إغلاق تبويب بالخطأ مزعج؛ هذا النموذج يحفظ التبويبات المغلقة
(الأحدث أولًا)، يستعيدها بالترتيب، يمنع تكرار المفتاح
المفتوح، ويحمي المثبت من الإغلاق — حتمي بلا I/O.

العقد:
- التبويب: مفتاح (≥1 محرف) — مثبت pinned لا يُغلق.
- الإغلاق: يدخل التاريخ بالقمة؛ الحد (افتراضي 10) يقص الأقدم.
- الاستعادة: تُخرج من التاريخ وتفتح — التاريخ الفارغ ⇒ خطأ صريح.
- فتح مفتاح مفتوح ⇒ خطأ؛ فتح مفتاح في التاريخ ⇒ استعادة.
"""
from __future__ import annotations

__all__ = ["TabRestoreModel", "TabError", "DEFAULT_HISTORY_LIMIT"]


DEFAULT_HISTORY_LIMIT = 10


class TabError(ValueError):
    """تبويب تالف — رسائل عربية."""


class TabRestoreModel:
    """نموذج تبويبات مع استعادة — حتمي."""

    def __init__(self, history_limit: object = DEFAULT_HISTORY_LIMIT) -> None:
        if not isinstance(history_limit, int) or isinstance(history_limit, bool) \
                or not (1 <= history_limit <= 100):
            raise TabError(f"حد التاريخ بين 1 و100: {history_limit!r}")
        self._limit = history_limit
        self._open: "list" = []
        self._pinned: "set" = set()
        self._history: "list" = []

    @staticmethod
    def _clean_key(key: object) -> str:
        if not isinstance(key, str):
            raise TabError(f"المفتاح نص: {key!r}")
        text = key.strip()
        if not text or len(text) > 120:
            raise TabError(f"مفتاح غير صالح: {key!r}")
        return text

    def open_tab(self, key: object, pinned: object = False) -> "None":
        """يفتح تبويبًا — المكرر المفتوح يرفض."""
        clean = self._clean_key(key)
        if not isinstance(pinned, bool):
            raise TabError(f"pinned منطقي: {pinned!r}")
        if clean in self._open:
            raise TabError(f"التبويب مفتوح بالفعل: {clean}")
        self._open.append(clean)
        if pinned:
            self._pinned.add(clean)

    def close_tab(self, key: object) -> "None":
        """يغلق تبويبًا — المثبت يرفض؛ يدخل التاريخ بالقمة."""
        clean = self._clean_key(key)
        if clean not in self._open:
            raise TabError(f"التبويب غير مفتوح: {clean}")
        if clean in self._pinned:
            raise TabError(f"التبويب مثبت — فُك التثبيت أولًا: {clean}")
        self._open.remove(clean)
        self._history.insert(0, clean)
        del self._history[self._limit:]

    def restore_last(self) -> str:
        """يستعيد آخر مُغلق — الفارغ يرفض."""
        if not self._history:
            raise TabError("لا تبويبات مغلقة للاستعادة")
        key = self._history.pop(0)
        self._open.append(key)
        return key

    def unpin(self, key: object) -> "None":
        """يفك تثبيت تبويب — الغائب يرفض."""
        clean = self._clean_key(key)
        if clean not in self._pinned:
            raise TabError(f"التبويب غير مثبت: {clean}")
        self._pinned.discard(clean)

    def is_pinned(self, key: object) -> bool:
        clean = self._clean_key(key)
        return clean in self._pinned

    def open_tabs(self) -> "list":
        return list(self._open)

    def history(self) -> "list":
        return list(self._history)

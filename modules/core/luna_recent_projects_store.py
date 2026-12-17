# -*- coding: utf-8 -*-
"""مخزن المشاريع الأخيرة (S-ADJ) — قائمة MRU مع تحقق مسارات.

فتح المشاريع السابقة سريع؛ هذا المخزن يحفظ آخر N مشروع
(MRU) مع منع التكرار (إعادة فتح تُرقّي للقمة)، تحقق شكل
مسار، وختم فتح مرر من الخارج — بلا ساعة ولا I/O.

العقد:
- المشروع: مسار (≥3 محارف، بلا محارف تحكم)، ختم (عدد صحيح مرر).
- MRU: الأحدث أولًا؛ حد أقصى N (افتراضي 10) — الفائض الأقدم يُقص.
- إعادة إدراج مشروع موجود ⇒ يرقّى للقمة بختم جديد.
- البحث بالمسار مطبّعًا (شرطات/مسافات طرفية).
"""
from __future__ import annotations

__all__ = ["RecentProjectsStore", "RecentProject", "StoreError", "DEFAULT_LIMIT",
           "CONTROL_CHARS"]


DEFAULT_LIMIT = 10
CONTROL_CHARS = set("\u0000\u0001\u0002\u0003\u0004\u0005\u0006\u0007\u0008"
                    "\u000b\u000c\u000e\u000f\u0010\u0011\u0012\u0013"
                    "\u0014\u0015\u0016\u0017\u0018\u0019\u001a\u001b"
                    "\u001c\u001d\u001e\u001f\u007f")


class StoreError(ValueError):
    """مخزن مشاريع تالف — رسائل عربية."""


class RecentProject:
    """مشروع أخير: مسار مطبّع وختم فتح وعدد مرات."""

    __slots__ = ("path", "stamp", "open_count")

    def __init__(self, path: str, stamp: int) -> None:
        self.path = path
        self.stamp = stamp
        self.open_count = 1

    def to_dict(self) -> "dict":
        return {"path": self.path, "stamp": self.stamp, "open_count": self.open_count}


class RecentProjectsStore:
    """مخزن MRU: إدراج وترقية وبحث — حتمي."""

    def __init__(self, limit: object = DEFAULT_LIMIT) -> None:
        if not isinstance(limit, int) or isinstance(limit, bool) or not (1 <= limit <= 100):
            raise StoreError(f"الحد بين 1 و100: {limit!r}")
        self._limit = limit
        self._items: "list" = []
        self._skipped = 0

    @staticmethod
    def normalize_path(path: object) -> str:
        """يطبّع مسارًا: محارف طرفية تُقص، فواصل موحدة، بلا تحكم."""
        if not isinstance(path, str):
            raise StoreError(f"المسار سلسلة: {path!r}")
        text = path.strip().replace("\\", "/")
        if any(char in CONTROL_CHARS for char in text):
            raise StoreError("المسار يحمل محارف تحكم")
        if len(text) < 3:
            raise StoreError(f"المسار قصير جدًا: {text!r}")
        if len(text) > 260:
            raise StoreError(f"المسار أطول من 260: {len(text)}")
        return text

    def open(self, path: object, stamp: object) -> "None":
        """يسجل فتح مشروع: إدراج بالقمة أو ترقية — الفائض يُقص."""
        if not isinstance(stamp, int) or isinstance(stamp, bool) or stamp < 0:
            raise StoreError(f"الختم عدد غير سالب: {stamp!r}")
        try:
            path_text = self.normalize_path(path)
        except StoreError:
            self._skipped += 1
            raise
        for index, item in enumerate(self._items):
            if item.path.lower() == path_text.lower():
                existing = self._items.pop(index)
                existing.stamp = stamp
                existing.open_count += 1
                self._items.insert(0, existing)
                break
        else:
            self._items.insert(0, RecentProject(path_text, stamp))
        del self._items[self._limit:]

    def items(self) -> "list":
        """القائمة بالترتيب: الأحدث أولًا."""
        return [item.to_dict() for item in self._items]

    def find(self, path: object) -> "dict":
        """بحث بالمسار — غير حساس لحالة الأحرف."""
        try:
            path_text = self.normalize_path(path)
        except StoreError:
            return None
        for item in self._items:
            if item.path.lower() == path_text.lower():
                return item.to_dict()
        return None

    def clear(self) -> int:
        cleared = len(self._items)
        self._items.clear()
        return cleared

    def skipped(self) -> int:
        return self._skipped

    def count(self) -> int:
        return len(self._items)

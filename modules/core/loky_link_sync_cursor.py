# -*- coding: utf-8 -*-
"""مؤشر مزامنة تزايدي محلي — النظام #21 (محلي فقط).

مؤشرات لكل نوع بيانات (رسائل/مرفقات/إعدادات)، تقدّم
للأمام فقط، وحد أعلى، وتصدير حالة للاستئناف.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

CURSOR_KINDS = ("messages", "attachments", "settings")
MAX_CURSOR = 10 ** 12


class SyncCursorError(ValueError):
    """خطأ تحقق في مؤشر المزامنة."""


class SyncCursors:
    """حاوية مؤشرات بلا رجوع لكل نوع."""

    def __init__(self) -> None:
        self._cursors: Dict[str, int] = {k: 0 for k in CURSOR_KINDS}

    def get(self, kind: str) -> int:
        """قيمة المؤشر الحالية."""
        self._check_kind(kind)
        return self._cursors[kind]

    def advance(self, kind: str, new_value: int) -> int:
        """تقديم المؤشر للأمام فقط؛ يعيد القيمة بعد التعديل."""
        self._check_kind(kind)
        if not isinstance(new_value, int):
            raise SyncCursorError("قيمة غير رقمية")
        if new_value < 0 or new_value > MAX_CURSOR:
            raise SyncCursorError("قيمة خارج النطاق")
        if new_value < self._cursors[kind]:
            raise SyncCursorError("المؤشر لا يتراجع")
        self._cursors[kind] = new_value
        return new_value

    def reset(self, kind: str) -> int:
        """تصفير نوع بعينه (إعادة مزامنة كاملة)."""
        self._check_kind(kind)
        self._cursors[kind] = 0
        return 0

    @staticmethod
    def _check_kind(kind: str) -> None:
        if kind not in CURSOR_KINDS:
            raise SyncCursorError("نوع غير معروف: " + str(kind))

    def snapshot(self) -> Dict[str, int]:
        """نسخة كاملة للاستئناف بعد إعادة تشغيل."""
        return dict(self._cursors)

    def restore(self, snap: Dict[str, int]) -> None:
        """استعادة من نسخة؛ القيم غير الصالحة ترفض الكل."""
        cleaned = {}
        for k, v in snap.items():
            if k not in CURSOR_KINDS:
                continue
            if not isinstance(v, int) or v < 0 or v > MAX_CURSOR:
                raise SyncCursorError("نسخة غير صالحة")
            cleaned[k] = v
        for k in CURSOR_KINDS:
            self._cursors[k] = cleaned.get(k, 0)

    def pending_kinds(self, server_positions: Dict[str, int]) -> Optional[list]:
        """أنواع تحتاج مزامنة (سيرفر أمام المؤشر المحلي)."""
        out = []
        for kind in CURSOR_KINDS:
            if server_positions.get(kind, 0) > self._cursors[kind]:
                out.append(kind)
        return out or None

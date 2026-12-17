# -*- coding: utf-8 -*-
"""شريط تحذير التخزين (جانب الخادم المحلي): من نسبة استخدام
ممررة يحسب المستوى ويقرر عرض الشريط مرة لكل تغير مستوى،
مع اقتراح تنظيف للمرفقات القديمة — قرارات محلية 127.0.0.1
فقط، لا قراءة قرص فعلية من هنا. نظام #21.
"""
from __future__ import annotations

from typing import Optional, Tuple


class StorageBannerState:
    """حالة شريط تحذير التخزين."""

    def __init__(self, warn_percent: int = 85, critical_percent: int = 95):
        if not (0 < warn_percent < critical_percent <= 100):
            raise ValueError("عتبات متزايدة")
        self._warn = warn_percent
        self._crit = critical_percent
        self._last_shown: Optional[str] = None

    def level(self, used_percent: int) -> str:
        """ok / warn / critical."""
        if not (0 <= used_percent <= 100):
            raise ValueError("نسبة بين 0 و100")
        if used_percent >= self._crit:
            return "critical"
        if used_percent >= self._warn:
            return "warn"
        return "ok"

    def should_show(self, used_percent: int) -> bool:
        """عرض مرة واحدة لكل تغيّر مستوى؛ ok يُخفي ويعيد الضبط."""
        lvl = self.level(used_percent)
        if lvl == "ok":
            self._last_shown = None
            return False
        if lvl != self._last_shown:
            self._last_shown = lvl
            return True
        return False

    def text(self, used_percent: int) -> str:
        """نص الشريط حسب المستوى."""
        lvl = self.level(used_percent)
        if lvl == "ok":
            return ""
        if lvl == "warn":
            return "مساحة التخزين تنخفض — راجع المرفقات"
        return "التخزين ممتلئ تقريبًا — نظّف الآن"

    def cleanup_suggestion(self, oldest_attachment_days: int) -> Optional[str]:
        """اقتراح تنظيف للمرفقات الأقدم من شهر."""
        if oldest_attachment_days < 0:
            raise ValueError("أيام غير سالبة")
        if oldest_attachment_days >= 30:
            return "مرفقات أقدم من " + str(oldest_attachment_days) + " يومًا قابلة للحذف"
        return None

    def snapshot(self, used_percent: int) -> Tuple[str, bool, str]:
        """(المستوى، هل يُعرض، النص) في استدعاء واحد."""
        return (self.level(used_percent),
                self.should_show(used_percent),
                self.text(used_percent))

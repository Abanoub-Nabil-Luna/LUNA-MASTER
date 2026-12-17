# -*- coding: utf-8 -*-
"""اختصارات التطبيق الديناميكية محليًا: اختيار أربعة إجراءات
كحد أقصى حسب الاستخدام الأخير، مع ثوابت محصورة وأقلمة عربية
— قرارات محلية 127.0.0.1 فقط، لا شبكة ولا أسرار. نظام #21.
"""
from __future__ import annotations

from collections import OrderedDict
from typing import Dict, List, Optional, Tuple


ACTIONS = {
    "new_message": "رسالة جديدة",
    "attach_photo": "إرفاق صورة",
    "voice_note": "رسالة صوتية",
    "search": "بحث",
    "scan_doc": "مسح مستند",
    "pair_device": "إقران جهاز",
}


class AppShortcutsPlanner:
    """مخطط الاختصارات الديناميكية الأربعة."""

    def __init__(self, max_shortcuts: int = 4):
        if max_shortcuts < 1 or max_shortcuts > len(ACTIONS):
            raise ValueError("حد الاختصارات ضمن الإجراءات")
        self._max = max_shortcuts
        self._usage: "OrderedDict[str, int]" = OrderedDict()
        self._tick = 0

    def record_use(self, action: str) -> None:
        """تسجيل استخدام إجراء (يرفع ترتيبه)."""
        if action not in ACTIONS:
            raise KeyError("إجراء غير معروف: " + action)
        self._tick += 1
        self._usage.pop(action, None)
        self._usage[action] = self._tick

    def shortcuts(self) -> List[Tuple[str, str]]:
        """الاختصارات المعروضة: الأحدث استخدامًا، ثم افتراضية."""
        picked: List[str] = list(self._usage.keys())
        for action in ["new_message", "search", "voice_note", "attach_photo"]:
            if action not in picked:
                picked.append(action)
        chosen = picked[: self._max]
        return [(a, ACTIONS[a]) for a in chosen]

    def label_of(self, action: str) -> Optional[str]:
        return ACTIONS.get(action)

    def reset(self) -> int:
        """عودة للافتراضي — يعيد عدد سجلات الاستخدام المحذوفة."""
        n = len(self._usage)
        self._usage.clear()
        return n

    def usage_count(self) -> int:
        return len(self._usage)

    def describe(self) -> str:
        """سطر وصف: «4 اختصارات، أحدثها: رسالة صوتية»."""
        s = self.shortcuts()
        latest = s[0][1] if s else ""
        return str(len(s)) + " اختصارات، أحدثها: " + latest

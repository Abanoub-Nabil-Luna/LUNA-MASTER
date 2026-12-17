# -*- coding: utf-8 -*-
"""باني قائمة الدرج (S-ADJ) — عناصر وفواصل بحدود معلنة.

قائمة الدرج السريعة تحتاج بنية نظيفة؛ هذا الباني يبني
عناصر وفواصل بترتيب ممرر، مع حدود ظهور وقواعد فواصل
(لا في البداية/النهاية/تصاعد) — حتمي بلا I/O.

العقد:
- العنصر: {id، label، enabled} — المعرف فريد؛ الفاصل مرر كـ None.
- الحد: أقصى 15 عنصرًا ظاهرًا (فواصل لا تُحسب) — الزائد يُسقط بعدّه.
- الفواصل: تُسقط من البداية والنهاية، وتنضغط المتتالية إلى واحدة.
- إدخال تالف ⇒ خطأ صريح.
"""
from __future__ import annotations

from dataclasses import dataclass

__all__ = ["TrayMenuBuilder", "TrayItem", "TrayError", "MAX_VISIBLE_ITEMS"]


MAX_VISIBLE_ITEMS = 15


class TrayError(ValueError):
    """عنصر قائمة درج تالف — رسائل عربية."""


@dataclass(frozen=True)
class TrayItem:
    """عنصر قائمة: معرف وملصق وحالة تفعيل."""

    item_id: str
    label: str
    enabled: bool

    def to_dict(self) -> "dict":
        return {"id": self.item_id, "label": self.label, "enabled": self.enabled}


class TrayMenuBuilder:
    """باني قائمة درج: عناصر وفواصل — حتمي."""

    def __init__(self, max_items: object = MAX_VISIBLE_ITEMS) -> None:
        if not isinstance(max_items, int) or isinstance(max_items, bool) \
                or not (1 <= max_items <= 30):
            raise TrayError(f"حد العناصر بين 1 و30: {max_items!r}")
        self._max_items = max_items
        self._entries: "list" = []
        self._dropped = 0

    def add_item(self, item_id: object, label: object, enabled: object = True) -> "None":
        """يضيف عنصرًا — التالف/المكرر يرفض صراحة."""
        if not isinstance(item_id, str) or not item_id.strip():
            raise TrayError(f"معرف العنصر مطلوب: {item_id!r}")
        if not isinstance(label, str) or not label.strip():
            raise TrayError(f"ملصق العنصر مطلوب: {label!r}")
        if len(label) > 40:
            raise TrayError(f"الملصق أطول من 40: {len(label)}")
        if not isinstance(enabled, bool):
            raise TrayError(f"حالة التفعيل منطقية: {enabled!r}")
        if any(isinstance(entry, TrayItem) and entry.item_id == item_id
               for entry in self._entries):
            raise TrayError(f"معرف مكرر: {item_id}")
        self._entries.append(TrayItem(item_id.strip(), label.strip(), enabled))

    def add_separator(self) -> "None":
        """يضيف فاصلًا (None)."""
        self._entries.append(None)

    def build(self) -> "dict":
        """يبني القائمة: حد العناصر، تنظيف الفواصل، إحصاء."""
        visible_items = 0
        trimmed: "list" = []
        for entry in self._entries:
            if entry is None:
                trimmed.append(None)
                continue
            if visible_items >= self._max_items:
                self._dropped += 1
                continue
            trimmed.append(entry)
            visible_items += 1
        cleaned = self._clean_separators(trimmed)
        return {"items": [entry.to_dict() for entry in cleaned if entry is not None],
                "separators": sum(1 for entry in cleaned if entry is None),
                "dropped": self._dropped,
                "visible_items": sum(1 for entry in cleaned if entry is not None)}

    @staticmethod
    def _clean_separators(entries: "list") -> "list":
        """يسقط فواصل البداية/النهاية ويضغط المتتالية."""
        result: "list" = []
        for entry in entries:
            if entry is None and (not result or result[-1] is None):
                continue
            result.append(entry)
        while result and result[-1] is None:
            result.pop()
        return result

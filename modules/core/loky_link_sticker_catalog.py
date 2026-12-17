# -*- coding: utf-8 -*-
"""فهرس الملصقات المحلي: فئات محصورة ومعرفات ثابتة بلا أصول
شبكية، بحث بالاسم، وسجل «الأحدث استخدامًا» بسقف — محلي
127.0.0.1 فقط، لا شبكة ولا أسرار. نظام #21.
"""
from __future__ import annotations

from collections import OrderedDict
from typing import Dict, List, Optional, Tuple

_CATEGORIES: Dict[str, str] = {
    "ابتسامات": "smile",
    "تحية": "hello",
    "عمل": "work",
    "أفكار": "idea",
    "حواديث": "gossip",
}


class StickerCatalog:
    """فهرس ملصقات ثابت مع سجل أحدث استخدام."""

    def __init__(self, recents_cap: int = 24, per_category: int = 12):
        if recents_cap < 1 or per_category < 1:
            raise ValueError("السقوف موجبة")
        self._recents_cap = recents_cap
        self._per_category = per_category
        self._recents: "OrderedDict[str, int]" = OrderedDict()
        self._tick = 0

    # ——— الفهرس الثابت ———

    def categories(self) -> List[str]:
        return list(_CATEGORIES.keys())

    def grid(self, category: str) -> List[str]:
        """معرفات الفئة: base_01..base_N ثابتة."""
        if category not in _CATEGORIES:
            raise KeyError("فئة غير معروفة: " + category)
        base = _CATEGORIES[category]
        return [base + "_" + str(i).zfill(2) for i in range(1, self._per_category + 1)]

    def category_of(self, sticker_id: str) -> Optional[str]:
        """الفئة من المعرف، أو None لمعرف غريب."""
        if not sticker_id or "_" not in sticker_id:
            return None
        base = sticker_id.split("_", 1)[0]
        for cat, b in _CATEGORIES.items():
            if b == base:
                return cat
        return None

    def search(self, query: str) -> List[Tuple[str, str]]:
        """بحث بالاسم/الفئة: (معرف، فئة) مرتبة بالفئة ثم الرقم."""
        q = query.strip()
        if not q:
            return []
        out: List[Tuple[str, str]] = []
        for cat in self.categories():
            if q in cat:
                for sid in self.grid(cat):
                    out.append((sid, cat))
            else:
                for sid in self.grid(cat):
                    if q.lower() in sid.lower():
                        out.append((sid, cat))
        return out

    # ——— الأحدث استخدامًا ———

    def mark_used(self, sticker_id: str) -> List[str]:
        """تسجيل استخدام: يتصدر الأحدث مع التزام السقف."""
        if self.category_of(sticker_id) is None:
            raise KeyError("معرف ملصق غير معروف: " + sticker_id)
        self._tick += 1
        self._recents.pop(sticker_id, None)
        self._recents[sticker_id] = self._tick
        while len(self._recents) > self._recents_cap:
            self._recents.popitem(last=False)
        return list(self._recents.keys())

    def recents(self) -> List[str]:
        return list(self._recents.keys())

    def clear_recents(self) -> int:
        """مسح السجل — يعيد عدد المحذوف (خصوصية)."""
        n = len(self._recents)
        self._recents.clear()
        return n

# -*- coding: utf-8 -*-
"""سجل الإيموجي الحديثة (جانب الخادم المحلي): أحدث الإيموجي
المستخدمة بسقف مع عدّادات، وتصفية مجموعة كاملة بلا تكرار —
محلي 127.0.0.1 فقط، بلا شبكة ولا أسرار. نظام #21.
"""
from __future__ import annotations

from collections import OrderedDict
from typing import List


class EmojiRecentsLedger:
    """سجل إيموجي حديثة بترتيب LRU وعدّاد استخدام."""

    def __init__(self, recents_cap: int = 8, max_len: int = 8):
        if not (1 <= recents_cap <= 30):
            raise ValueError("سقف معقول")
        if max_len < 1:
            raise ValueError("طول إيموجي موجب")
        self._cap = recents_cap
        self._max_len = max_len
        self._items: "OrderedDict[str, int]" = OrderedDict()

    def on_picked(self, emoji: str) -> List[str]:
        """اختيار إيموجي: يتصدر الأحدث ويلتزم السقف."""
        e = emoji.strip()
        if not e or len(e) > self._max_len:
            raise ValueError("إيموجي غير صالح")
        self._items.pop(e, None)
        self._items[e] = self._items.get(e, 0) + 1
        while len(self._items) > self._cap:
            self._items.popitem(last=False)
        return list(self._items.keys())

    def recents(self) -> List[str]:
        return list(self._items.keys())

    def usage_of(self, emoji: str) -> int:
        """عدد مرات الاختيار (0 إن غير موجودة)."""
        return self._items.get(emoji.strip(), 0)

    def full_set_minus_recents(self, full_set: List[str]) -> List[str]:
        """المجموعة الكاملة بلا الحديثة (عرض بلا تكرار)."""
        r = set(self._items.keys())
        return [e for e in full_set if e not in r]

    def clear(self) -> int:
        n = len(self._items)
        self._items.clear()
        return n
